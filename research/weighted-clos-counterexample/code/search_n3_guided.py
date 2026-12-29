"""Matched discrete CEGAR and endpoint-slack experiments for weighted Clos."""

import argparse
from collections import Counter, deque
from contextlib import redirect_stdout
from dataclasses import dataclass
from fractions import Fraction
from io import StringIO
from itertools import islice
import json
import math
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import time

import z3

from screen_alphabets import block_load, one_bin, packings
from search_cegar import bounded_compositions, is_connected, is_row_column_canonical
from search_cegar import Topology, solver_timeout_ms, topology_from_multiplicities
from search_n3 import Candidate, SearchConfig, canonical_key, parse_matrix
from search_n3 import random_connected_topology, vertices
from search_n3_alphabet import AlphabetSearch, solve


ALPHABETS = {
    "D15_3": ((11, 5, 4), 15),
    "D15_4": ((11, 8, 5, 4), 15),
    "G1": ((13, 9, 7, 3), 16),
}
LIMIT = "total time limit"
SCRIPT = Path(__file__).resolve()


def check_time(deadline):
    if time.monotonic() >= deadline:
        raise TimeoutError(LIMIT)


class Profiles:
    def __init__(self, name, deadline):
        self.rates, self.capacity = ALPHABETS[name]
        self.weights = tuple(Fraction(rate, self.capacity) for rate in self.rates)
        bins = one_bin(self.rates, self.capacity, deadline=deadline)
        self.two = packings(bins, 2, deadline=deadline)
        self.three = packings(bins, 3, deadline=deadline)
        self.overloaded = {
            counts for counts in self.three if block_load(counts, self.rates) > self.capacity
        }
        self.min_degree = min(map(sum, self.overloaded))
        self.max_degree = max(map(sum, self.three))

    def local_profiles(self, incident, rates):
        return [tuple(sum(rates[edge] == rate for edge in edges) for rate in self.rates)
                for edges in incident]

    def valid(self, incident, rates):
        if any(rate not in self.rates for rate in rates):
            return False
        local = self.local_profiles(incident, rates)
        return (all(counts in self.three for counts in local)
                and any(counts not in self.two for counts in local)
                and any(counts in self.overloaded for counts in local))

    def candidate(self, incident, rates):
        local_bins = []
        for edges, counts in zip(incident, self.local_profiles(incident, rates)):
            copies = [deque(edge for edge in edges if rates[edge] == rate)
                      for rate in self.rates]
            assignment = {}
            for colour, group in enumerate(self.three[counts]):
                for queue, count in zip(copies, group):
                    for _ in range(count):
                        assignment[queue.popleft()] = colour
            local_bins.extend(assignment[edge] for edge in edges)
        return Candidate(tuple(Fraction(rate, self.capacity) for rate in rates), tuple(local_bins))


def incidents(topology):
    return tuple(topology.incident_edges(*vertex) for vertex in vertices(topology))


def anchored_seeds(topology, profiles, generator):
    incident = incidents(topology)
    options = sorted(profiles.overloaded)
    for edges in incident:
        for counts in options:
            if len(edges) != sum(counts):
                continue
            values = [rate for rate, count in zip(profiles.rates, counts) for _ in range(count)]
            generator.shuffle(values)
            rates = [profiles.rates[-1]] * topology.edge_count
            for edge, rate in zip(edges, values):
                rates[edge] = rate
            rates = tuple(rates)
            if profiles.valid(incident, rates):
                yield rates


@dataclass(frozen=True)
class Selection:
    topology: Topology
    stratum: str
    observed_overloaded_vertices: int


def select_topologies(profiles, baseline, args, deadline):
    selected = []
    generator = random.Random(args.seed)
    if args.mode != "guided-compare" and profiles.rates != ALPHABETS["G1"][0]:
        # Eight edges is the first connected stratum that can reach degree six.
        for cells in bounded_compositions(8, 9, 8):
            check_time(deadline)
            topology = topology_from_multiplicities(3, 3, cells)
            if (max(map(len, incidents(topology))) >= 6
                    and is_connected(topology) and is_row_column_canonical(topology)):
                selected.append(Selection(topology, "exhaustive-3x3-8", 0))
    shapes = [(3, 3), (3, 4)]
    high_degree = profiles.min_degree == 11
    if not high_degree:
        shapes.append((4, 4))
    for shape in shapes:
        ranked = []
        seen = set()
        for draw in range(160 if high_degree else 96):
            check_time(deadline)
            size = (17 + draw % 8) if high_degree else (12 + draw % 13)
            graph = random_connected_topology(*shape, size, 6 if high_degree else 4, generator)
            degrees = tuple(map(len, incidents(graph)))
            if not profiles.min_degree <= max(degrees) <= profiles.max_degree:
                continue
            key = canonical_key(graph)
            if key in seen:
                continue
            seen.add(key)
            graph = topology_from_multiplicities(*shape, key)
            incident = incidents(graph)
            seeds = list(anchored_seeds(graph, profiles, generator))
            if not seeds or (baseline is not profiles and
                             next(anchored_seeds(graph, baseline, random.Random(args.seed)), None) is None):
                continue
            # Try combining compatible anchored profiles to observe multi-vertex violations.
            combined = seeds[0]
            observed = 0
            for seed in seeds:
                merged = tuple(map(max, zip(combined, seed)))
                if profiles.valid(incident, merged):
                    combined = merged
                observed = max(observed, *(sum(p in profiles.overloaded for p in
                                              profiles.local_profiles(incident, rates))
                                           for rates in (seed, combined)))
            capacity = sum(degree >= profiles.min_degree for degree in degrees)
            ranked.append((-observed, -capacity, key, graph))
        for observed, _, _, graph in sorted(ranked)[:args.samples_per_shape]:
            selected.append(Selection(graph, "ranked-sample", -observed))
    return selected


def reinsertion_slack(topology, weights, omitted, colouring):
    """Score a proper colouring of G minus one edge and construct its extension."""
    edge = topology.edges[omitted]
    left = [Fraction(0)] * 5
    right = [Fraction(0)] * 5
    for other, weight, colour in zip(topology.edges, weights, colouring):
        if other.edge_id == omitted:
            continue
        if other.left == edge.left:
            left[colour] += weight
        if other.right == edge.right:
            right[colour] += weight
    scores = tuple(1 - max(a, b) - weights[omitted] for a, b in zip(left, right))
    colour = max(range(5), key=scores.__getitem__)
    if scores[colour] < 0:
        return scores[colour], None
    extension = list(colouring)
    extension[omitted] = colour
    return scores[colour], tuple(extension)


def sample_colourings(topology, rates, capacity, omitted, order, count, deadline):
    endpoints = [(edge.left, topology.left_count + edge.right) for edge in topology.edges]
    order = sorted((edge for edge in order if edge != omitted), key=lambda edge: -rates[edge])
    assignment = [-1] * len(rates)
    loads = [[0] * 5 for _ in range(topology.left_count + topology.right_count)]

    def visit(position, used):
        check_time(deadline)
        if position == len(order):
            yield tuple(assignment)
            return
        edge = order[position]
        u, v = endpoints[edge]
        rate = rates[edge]
        for colour in range(min(used + 1, 5)):
            if max(loads[u][colour], loads[v][colour]) + rate <= capacity:
                assignment[edge] = colour
                loads[u][colour] += rate
                loads[v][colour] += rate
                yield from visit(position + 1, max(used, colour + 1))
                loads[u][colour] -= rate
                loads[v][colour] -= rate

    return list(islice(visit(0, 0), count))


def propose(rates, profiles, incident, generator):
    a, b = generator.sample(range(len(rates)), 2)
    changed = list(rates)
    if generator.randrange(3) == 0:
        changed[a], changed[b] = changed[b], changed[a]
    else:
        changed[a] = generator.choice(profiles.rates)
    changed = tuple(changed)
    return changed if changed != rates and profiles.valid(incident, changed) else None


def check_candidate(search, candidate, deadline):
    check_time(deadline)
    status, _, reason = search._find_colouring(
        candidate, max(1, int((deadline - time.monotonic()) * 1000))
    )
    if status == "SAT":
        return "HEURISTIC_COLOURABLE", "Z3 found a five-colouring", {}
    if status == "UNKNOWN":
        return "UNKNOWN", f"colour checker: {reason}", {}
    local_ok, exact_vertices, reason = search._self_check_local(candidate)
    if not local_ok:
        raise RuntimeError(reason)
    found, nodes, _ = search._exhaustive_colouring(candidate, deadline)
    if found is None:
        return "UNKNOWN", "exhaustive exact checker timed out after SMT UNSAT", {}
    if found:
        raise RuntimeError("exact verifier found a colouring after Z3 UNSAT")
    witness = search._witness(candidate, exact_vertices, 0, 0, nodes)
    with tempfile.TemporaryDirectory() as scratch:
        path = Path(scratch) / "witness.json"
        path.write_text(json.dumps(witness))
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return "UNKNOWN", "topology time limit before standalone verification", {}
        try:
            check = subprocess.run(
                [sys.executable, str(SCRIPT.with_name("verify_n3.py")), str(path)],
                capture_output=True, text=True, timeout=remaining,
            )
        except subprocess.TimeoutExpired:
            return "UNKNOWN", "standalone verifier timed out", {}
    if check.returncode == 2 and check.stdout.strip():
        return "UNKNOWN", check.stdout.strip(), {}
    if check.returncode:
        raise RuntimeError(f"standalone verifier exited {check.returncode}: "
                           f"{check.stdout}{check.stderr}")
    verification = json.loads(check.stdout)
    if verification.get("colouring") is not None:
        raise RuntimeError("exact verifier found a colouring after Z3 UNSAT")
    if verification.get("valid_counterexample") is not True:
        raise RuntimeError("standalone verifier did not confirm non-colourability")
    return "SAT_WITNESS", "both exact verifiers confirmed Z3 UNSAT", dict(
        witness=witness, independent_verification=verification
    )


def guided_arm(topology, profiles, initial, omitted, guided, args, config,
               nominal_seconds, total_deadline):
    started = time.monotonic()
    arm_deadline = started + nominal_seconds
    deadline = min(arm_deadline, total_deadline)
    generator = random.Random(args.seed)
    incident = incidents(topology)
    current = initial
    current_score = None
    best = None
    history = deque(maxlen=16)
    visited = set()
    slack_counts, rate_counts = Counter(), Counter()
    oracle, unknown, outcomes = Counter(), Counter(), Counter()
    search = None
    hits = []
    proposals = 0
    empty_samples = 0
    scores_with_common_empty_colour = 0
    candidate_pending = False
    stop = "exhausted"
    limit_detail = None
    try:
        for index in range(args.max_proposals):
            check_time(deadline)
            proposals += 1
            rates = initial if index == 0 else propose(current, profiles, incident, generator)
            order = list(range(topology.edge_count))
            generator.shuffle(order)
            if rates is None or rates in visited:
                continue
            visited.add(rates)
            candidate_pending = True
            rate_counts[len(set(rates))] += 1
            weights = tuple(Fraction(rate, profiles.capacity) for rate in rates)
            samples = sample_colourings(topology, rates, profiles.capacity, omitted, order,
                                        args.colouring_samples, deadline)
            empty_samples += not samples
            score = max((reinsertion_slack(topology, weights, omitted, colours)[0]
                         for colours in samples), default=None)
            best_so_far = best is None or (score is not None and score < best)
            if score is not None:
                slack_counts[score] += 1
                scores_with_common_empty_colour += score == 1 - weights[omitted]
                if best_so_far:
                    best = score
                if score >= 0:
                    outcomes["HEURISTIC_COLOURABLE"] += 1
                    candidate_pending = False
            if score is None or score < 0 or best_so_far:
                if search is None:
                    search = AlphabetSearch(topology, config, profiles.weights, deadline=deadline)
                status, reason, details = check_candidate(
                    search, profiles.candidate(incident, rates), deadline
                )
                oracle[status] += 1
                if score is None or score < 0:
                    outcomes[status] += 1
                    candidate_pending = False
                if status == "UNKNOWN":
                    unknown[reason] += 1
                if status == "SAT_WITNESS":
                    hits.append(dict(reason=reason, **details))
                    stop = "verified_witness"
                    break
            if not guided or current_score is None or (score is not None and score <= current_score):
                current, current_score = rates, score
                history.append(rates)
            elif index % 17 == 0:
                current = generator.choice(tuple(history))
                current_score = None
        if stop == "exhausted" and (
            time.monotonic() >= total_deadline
            or (total_deadline < arm_deadline and oracle["UNKNOWN"])
        ):
            stop = "total_time_limit"
            limit_detail = LIMIT
    except TimeoutError as error:
        limit_detail = str(error)
        stop = "total_time_limit" if total_deadline < arm_deadline else "arm_time_limit"
        if candidate_pending:
            outcomes["UNKNOWN"] += 1
            unknown[limit_detail] += 1
    return dict(arm="guided" if guided else "unguided", proposals=proposals,
                distinct_candidates=len(visited), empty_samples=empty_samples,
                rate_usage=dict(sorted(rate_counts.items())),
                sampled_slack={str(k): v for k, v in sorted(slack_counts.items())},
                completed_scores=sum(slack_counts.values()),
                scores_with_common_empty_colour=scores_with_common_empty_colour,
                min_slack=None if best is None else str(best), oracle_calls=sum(oracle.values()),
                oracle_statuses=dict(oracle), candidate_statuses=dict(outcomes),
                unknown_reasons=dict(unknown), witnesses=hits, arm_stop_reason=stop,
                arm_limit_detail=limit_detail, nominal_seconds=nominal_seconds,
                elapsed_seconds=round(time.monotonic() - started, 6))


def experiment(args, started):
    deadline = started + args.total_seconds
    names = ["G1"] if args.target == "g1" else ["D15_3", "D15_4"]
    config = SearchConfig(5, args.seed, args.solver_timeout_ms, args.topology_seconds,
                          args.max_iterations, 0)
    result = dict(mode=args.mode, target=args.target, seed=args.seed,
                  budget_seconds=args.total_seconds, z3_version=z3.get_version_string(),
                  alphabets={name: dict(numerators=ALPHABETS[name][0],
                                        denominator=ALPHABETS[name][1]) for name in names},
                  parameters={key: value for key, value in vars(args).items() if key != "output"},
                  topologies=[], results=[])
    try:
        profiles = {name: Profiles(name, deadline) for name in names}
        selected = select_topologies(profiles[names[-1]], profiles[names[0]], args, deadline)
    except TimeoutError as error:
        return dict(result, status="UNKNOWN", stop_reason=str(error))
    exact = args.mode in ("matched-cegar", "g1-probe")
    guided = args.mode in ("guided-compare", "g1-probe")
    slots = len(selected) * len(names) * (int(exact) + 2 * int(guided))
    available = max(0, deadline - time.monotonic() - 0.01)
    slot = available * (0.9 if guided else 1) / max(1, slots)
    result["seconds_per_slot"] = slot
    for topology_index, selection in enumerate(selected):
        topology = selection.topology
        tag = topology.topology_id
        result["topologies"].append(dict(topology_id=tag, stratum=selection.stratum,
                                         edges=topology.edge_count,
                                         delta=max(map(len, incidents(topology))),
                                         observed_overloaded_vertices=(
                                             selection.observed_overloaded_vertices
                                             if selection.stratum == "ranked-sample" else None)))
        for name, profile in profiles.items():
            if exact:
                end = min(deadline, time.monotonic() + slot)
                entry = (solve(topology, config, profile.weights, True, end)
                         if time.monotonic() < end else dict(status="UNKNOWN", reason=LIMIT))
                result["results"].append(dict(entry, alphabet=name, phase="cegar", topology_id=tag))
            if guided:
                run_order = (["guided", "unguided"] if topology_index % 2 == 0
                             else ["unguided", "guided"])
                pair = dict(phase="comparison", alphabet=name, topology_id=tag,
                            run_order=run_order, incomplete_due_to_total_budget=False)
                result["results"].append(pair)
                seeds = anchored_seeds(topology, profile, random.Random(args.seed))
                initial = next(seeds, None) if time.monotonic() < deadline else None
                if initial is None:
                    expired = time.monotonic() >= deadline
                    pair.update(status="UNKNOWN", reason=LIMIT if expired else "no valid anchored seed",
                                incomplete_due_to_total_budget=expired)
                    continue
                omitted = max(range(topology.edge_count), key=initial.__getitem__)
                pair.update(initial_rates=initial, omitted_edge=omitted)
                for arm_name in run_order:
                    if time.monotonic() >= deadline:
                        pair["incomplete_due_to_total_budget"] = True
                        break
                    arm = guided_arm(topology, profile, initial, omitted, arm_name == "guided",
                                     args, config, slot, deadline)
                    pair[arm_name] = arm
                    if arm["arm_stop_reason"] == "total_time_limit":
                        pair["incomplete_due_to_total_budget"] = True
    return result


def proper(topology, weights, colouring):
    return all(sum(weights[edge] for edge in edges if colouring[edge] == colour) <= 1
               for edges in incidents(topology) for colour in range(5))


def slack_controls():
    topology = parse_matrix("6")
    phi = (0, 1, 2, 3, 4, -1)
    for last, expected in ((4, 1), (8, -3)):
        weights = tuple(Fraction(rate, 15) for rate in (11, 10, 10, 10, 10, last))
        score, extension = reinsertion_slack(topology, weights, 5, phi)
        if score != Fraction(expected, 15):
            return False
        legal = [proper(topology, weights, phi[:-1] + (colour,)) for colour in range(5)]
        if expected > 0:
            if extension is None or not proper(topology, weights, extension):
                return False
        elif extension is not None or any(legal):
            return False
    return True


def controls(args, deadline):
    config = SearchConfig(2, args.seed, 250, 1.25, 10, 0)
    synthetic = solve(parse_matrix("3"), config, (Fraction(3, 5),), False, deadline)
    deadlines = {}
    for mode in ("matched-cegar", "guided-compare"):
        budget = 0.035
        remaining = deadline - time.monotonic()
        if remaining <= budget:
            raise TimeoutError(LIMIT)
        start = time.monotonic()
        output = StringIO()
        with redirect_stdout(output):
            returncode = main(["--mode", mode, "--total-seconds", str(budget)])
        payload = json.loads(output.getvalue())
        deadlines[mode] = dict(returncode=returncode,
                               elapsed_seconds=payload["elapsed_seconds"],
                               wall_seconds=round(time.monotonic() - start, 6),
                               stop_reason=payload.get("stop_reason"))
    slack = slack_controls()
    return dict(passed=slack and synthetic["status"] == "SAT_WITNESS"
                and all(d["returncode"] == 0 and d["elapsed_seconds"] <= budget + 0.35
                        for d in deadlines.values()),
                slack_checks_passed=slack, synthetic=synthetic, deadlines=deadlines)


def main(argv=None):
    started = time.monotonic()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("matched-cegar", "guided-compare", "g1-probe", "controls"),
                        required=True)
    parser.add_argument("--target", choices=("denom15", "g1"), default="denom15")
    parser.add_argument("--total-seconds", type=float, default=2.5)
    parser.add_argument("--topology-seconds", type=float, default=3.0)
    parser.add_argument("--solver-timeout-ms", type=solver_timeout_ms, default=500)
    parser.add_argument("--seed", type=int, default=20261209)
    parser.add_argument("--samples-per-shape", type=int, default=3)
    parser.add_argument("--max-iterations", type=int, default=100)
    parser.add_argument("--max-proposals", type=int, default=10000)
    parser.add_argument("--colouring-samples", type=int, default=8)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    if args.mode == "g1-probe":
        args.target = "g1"
    if not all(math.isfinite(value) for value in (args.total_seconds, args.topology_seconds)):
        parser.error("time limits must be finite")
    if min(args.total_seconds, args.topology_seconds, args.samples_per_shape,
           args.max_iterations, args.max_proposals, args.colouring_samples) <= 0:
        parser.error("budgets, sample sizes and limits must be positive")
    if args.output is not None and (args.output.exists() or args.output.is_symlink()):
        parser.error(f"--output already exists: {args.output}")
    if args.mode == "controls":
        try:
            payload = controls(args, started + args.total_seconds)
        except TimeoutError as error:
            payload = dict(passed=False, reason=str(error))
    else:
        payload = experiment(args, started)
    payload["elapsed_seconds"] = round(time.monotonic() - started, 6)
    output = json.dumps(payload, indent=2, sort_keys=True) + "\n"
    if args.output is None:
        print(output, end="")
    else:
        with args.output.open("x") as file:
            file.write(output)
    return 0 if payload.get("passed", True) else 1


if __name__ == "__main__":
    raise SystemExit(main())
