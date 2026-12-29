"""Exact discrete-alphabet CEGAR over fixed bipartite multigraphs."""

import argparse
from collections import Counter, defaultdict
from dataclasses import replace
from itertools import permutations
import json
from math import inf, isfinite
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import time

import z3

from screen_alphabets import (alphabet, block_load, check_deadline, integer_rates,
                              normalize_alphabet, one_bin, packings)
from search_cegar import Edge, Topology, permuted_matrix, solver_timeout_ms
from search_n3 import (Candidate, N3CegarSearch, SearchConfig, canonical_key, parse_matrix,
                       random_connected_topology, vertices)


class BudgetExceeded(TimeoutError):
    pass


def check_total_budget(deadline):
    if time.monotonic() >= deadline:
        raise BudgetExceeded


def topology_from_multiplicities_bounded(left_count, right_count, multiplicities, deadline):
    multiplicities = tuple(multiplicities)
    edges = []
    check_total_budget(deadline)
    for cell, count in enumerate(multiplicities):
        left, right = divmod(cell, right_count)
        for _ in range(count):
            if len(edges) % 4096 == 0:
                check_total_budget(deadline)
            edges.append(Edge(len(edges), left, right))
    check_total_budget(deadline)
    return Topology(left_count, right_count, multiplicities, tuple(edges))


def parse_matrix_bounded(text, deadline):
    check_total_budget(deadline)
    rows = [tuple(int(token) for token in row.split(",")) for row in text.split(";")]
    columns = len(rows[0])
    if not columns or any(len(row) != columns for row in rows):
        raise ValueError("matrix rows must be nonempty and equal length")
    multiplicities = tuple(value for row in rows for value in row)
    if any(value < 0 for value in multiplicities):
        raise ValueError("multiplicities must be non-negative")
    return topology_from_multiplicities_bounded(len(rows), columns, multiplicities, deadline)


def random_connected_topology_bounded(left_count, right_count, edge_count,
                                      max_multiplicity, generator, deadline):
    check_total_budget(deadline)
    cell_count = left_count * right_count
    if cell_count * max_multiplicity <= 50_000:
        return random_connected_topology(left_count, right_count, edge_count,
                                         max_multiplicity, generator)
    cells = [(left, right) for left in range(left_count) for right in range(right_count)]
    generator.shuffle(cells)
    parent = list(range(left_count + right_count))

    def find(vertex):
        while parent[vertex] != vertex:
            parent[vertex] = parent[parent[vertex]]
            vertex = parent[vertex]
        return vertex

    chosen = []
    for index, (left, right) in enumerate(cells):
        if index % 256 == 0:
            check_total_budget(deadline)
        left_root = find(left)
        right_root = find(left_count + right)
        if left_root == right_root:
            continue
        parent[right_root] = left_root
        chosen.append(left * right_count + right)
        if len(chosen) == left_count + right_count - 1:
            break
    multiplicities = [0] * cell_count
    for cell in chosen:
        multiplicities[cell] = 1
    remaining = edge_count - len(chosen)
    capacities = [max_multiplicity - mult for mult in multiplicities]
    total_capacity = sum(capacities)
    if remaining < 0 or remaining > total_capacity:
        raise ValueError("edge count incompatible with connected bounded multiplicities")
    for step in range(remaining):
        if step % 256 == 0:
            check_total_budget(deadline)
        pick = generator.randrange(total_capacity)
        acc = 0
        for cell, cap in enumerate(capacities):
            acc += cap
            if pick < acc:
                multiplicities[cell] += 1
                capacities[cell] -= 1
                total_capacity -= 1
                break
    return topology_from_multiplicities_bounded(left_count, right_count, multiplicities, deadline)


def canonical_key_bounded(topology, deadline):
    best = topology.multiplicities
    visited = 0
    for left in permutations(range(topology.left_count)):
        for right in permutations(range(topology.right_count)):
            if visited % 1024 == 0:
                check_total_budget(deadline)
            candidate = permuted_matrix(topology.multiplicities, topology.left_count,
                                        topology.right_count, left, right)
            best = min(best, candidate)
            visited += 1
    check_total_budget(deadline)
    return best


class AlphabetSearch(N3CegarSearch):
    def __init__(self, topology, config, weights, require_s=None, *, deadline=inf):
        check_deadline(deadline)
        if require_s and config.colour_count != 5:
            raise ValueError("the block-of-five constraint requires five colours")
        self.topology = topology
        self.config = config
        self.alphabet = normalize_alphabet(weights, deadline=deadline)
        self.rates, self.capacity = integer_rates(self.alphabet, deadline=deadline)
        self.require_s = config.colour_count == 5 if require_s is None else require_s
        self.master = z3.Solver()
        self.master.set("random_seed", config.seed)
        indices = []
        weights_by_edge = []
        for i in range(topology.edge_count):
            check_deadline(deadline)
            index = z3.Int(f"rate_{i}")
            indices.append(index)
            terms = []
            for j, rate in enumerate(self.rates):
                if j % 256 == 0:
                    check_deadline(deadline)
                terms.append(z3.If(index == j, rate, 0))
            weights_by_edge.append(z3.Sum(terms))
            self.master.add(index >= 0, index < len(self.alphabet))
        self.indices = tuple(indices)
        self.weights = tuple(weights_by_edge)
        bins = one_bin(self.rates, self.capacity, deadline=deadline)
        self.tables = (packings(bins, 2, deadline=deadline), packings(bins, 3, deadline=deadline))
        self._add_master_constraints(deadline)
        check_deadline(deadline)

    def _add_master_constraints(self, deadline):
        two, three = self.tables
        rows = defaultdict(list)
        for profile in three:
            check_deadline(deadline)
            rows[sum(profile)].append(profile)
        parallel = defaultdict(list)
        for edge in self.topology.edges:
            check_deadline(deadline)
            parallel[edge.left, edge.right].append(self.indices[edge.edge_id])
        for copies in parallel.values():
            check_deadline(deadline)
            self.master.add(*(a <= b for a, b in zip(copies, copies[1:])))

        exact = []
        overloaded = []
        self.local_bin_offsets = {}
        for side, vertex in vertices(self.topology):
            check_deadline(deadline)
            incident = self.topology.incident_edges(side, vertex)
            if not incident:
                continue
            for edge in incident:
                self.local_bin_offsets[side, vertex, edge] = len(self.local_bin_offsets)
            counts = []
            for i in range(len(self.alphabet)):
                check_deadline(deadline)
                counts.append(z3.Sum([z3.If(self.indices[edge] == i, 1, 0) for edge in incident]))
            matches = []
            for profile in sorted(rows[len(incident)]):
                check_deadline(deadline)
                match = z3.And(*(count == value for count, value in zip(counts, profile)))
                matches.append(match)
                if profile not in two:
                    exact.append(match)
                if self.require_s and block_load(profile, self.rates) > self.capacity:
                    overloaded.append(match)
            self.master.add(z3.Or(*matches))
        self.master.add(z3.Or(*exact))
        if self.require_s:
            self.master.add(z3.Or(*overloaded))

    def _candidate(self, model):
        indices = tuple(model.eval(index).as_long() for index in self.indices)
        local_bins = []
        for side, vertex in vertices(self.topology):
            incident = self.topology.incident_edges(side, vertex)
            by_rate = [[edge for edge in incident if indices[edge] == i]
                       for i in range(len(self.alphabet))]
            profile = tuple(map(len, by_rate))
            chosen = {}
            for bin_number, bin_profile in enumerate(self.tables[1][profile]):
                for copies, count in zip(by_rate, bin_profile):
                    for edge in copies[:count]:
                        chosen[edge] = bin_number
                    del copies[:count]
            local_bins.extend(chosen[edge] for edge in incident)
        return Candidate(tuple(self.alphabet[i] for i in indices), tuple(local_bins))

    def _self_check_local(self, candidate):
        two, _ = self.tables
        exact = []
        for side, vertex in vertices(self.topology):
            incident = self.topology.incident_edges(side, vertex)
            weights = [candidate.weights[edge] for edge in incident]
            loads = [0] * 3
            for edge, weight in zip(incident, weights):
                loads[candidate.local_bins[self.local_bin_offsets[side, vertex, edge]]] += weight
            if max(loads) > 1:
                return False, [], "local three-bin overload"
            if tuple(weights.count(weight) for weight in self.alphabet) not in two:
                exact.append(f"{side}{vertex}")
        return bool(exact), exact, "every vertex is two-bin-packable" if not exact else ""

    def block_clause(self, colouring):
        groups = defaultdict(list)
        for side, vertex in vertices(self.topology):
            for edge in self.topology.incident_edges(side, vertex):
                groups[side, vertex, colouring[edge]].append(edge)
        subsets = {tuple(group) for group in groups.values() if len(group) > 1}
        return z3.Or(*(z3.Sum([self.weights[edge] for edge in group]) > self.capacity
                       for group in sorted(subsets)))

    def _block_colouring(self, colouring):
        self.master.add(self.block_clause(colouring))

    def run(self, deadline=None):
        if deadline is None:
            deadline = time.monotonic() + self.config.topology_seconds
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return dict(status="UNKNOWN", reason="total/topology time limit during profile/master construction")
        self.config = replace(self.config, topology_seconds=remaining)
        result = super().run().to_json()
        if result["status"] == "UNSAT_TOPOLOGY":
            result["reason"] = "exact alphabet master exhausted its constrained weight space"
        if result["status"] != "SAT_WITNESS":
            return result
        witness = result.pop("witness")
        with tempfile.TemporaryDirectory() as scratch:
            path = Path(scratch) / "witness.json"
            path.write_text(json.dumps(witness))
            command = [sys.executable, str(Path(__file__).with_name("verify_n3.py")), str(path)]
            if self.config.colour_count != 5:
                command.append("--allow-synthetic-colours")
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                return dict(result, status="UNKNOWN", reason="topology time limit before standalone verification")
            try:
                check = subprocess.run(command, capture_output=True, text=True, timeout=remaining)
            except subprocess.TimeoutExpired:
                return dict(result, status="UNKNOWN", reason="standalone verifier timed out")
        if check.returncode == 2:
            return dict(result, status="UNKNOWN", reason=check.stdout.strip())
        if check.returncode or json.loads(check.stdout).get("valid_counterexample") is not True:
            raise RuntimeError(f"standalone verifier rejected candidate: {check.stdout}{check.stderr}")
        return dict(result, witness=witness, independent_verification=json.loads(check.stdout))


def solve(topology, config, weights, require_s, deadline):
    start = time.monotonic()
    deadline = min(deadline, start + config.topology_seconds)
    try:
        search = AlphabetSearch(topology, config, weights, require_s, deadline=deadline)
    except TimeoutError as error:
        result = dict(status="UNKNOWN", reason=str(error))
    else:
        result = search.run(deadline)
    if result["status"] == "INTERNAL_ERROR":
        raise RuntimeError(result["reason"])
    columns = topology.right_count
    return dict(result, matrix=[topology.multiplicities[i:i + columns]
                                for i in range(0, len(topology.multiplicities), columns)],
                elapsed_seconds=round(time.monotonic() - start, 6))


def controls(config, deadline):
    cases = [
        ("3", "3/5", 2, None, "SAT_WITNESS"),
        ("3", "3/5", 5, None, "UNSAT_TOPOLOGY"),
        ("3", "3/5", 5, False, "UNSAT_TOPOLOGY"),
        ("2,2,2;1,1,1", "9/12,6/12,4/12", 5, None, "UNSAT_TOPOLOGY"),
        ("2,2,2;1,1,1", "9/12,6/12,4/12", 5, False, "UNSAT_TOPOLOGY"),
    ]
    results = []
    for matrix, raw, colours, required, expected in cases:
        if time.monotonic() >= deadline:
            return dict(passed=False, reason="total time limit before controls finished",
                        results=results)
        weights = alphabet(raw)
        results.append(dict(
            solve(parse_matrix(matrix), replace(config, colour_count=colours),
                  weights, required, deadline),
            expected=expected, alphabet=list(map(str, weights)), colour_count=colours,
            require_s_gt_1=colours == 5 if required is None else required,
        ))
    if time.monotonic() >= deadline:
        return dict(passed=False, reason="total time limit before controls finished",
                    results=results)
    return dict(passed=all(r["status"] == r["expected"] for r in results), results=results)


def survey(args, config, weights, deadline):
    generator = random.Random(args.seed)
    shapes = [tuple(map(int, shape.split("x"))) for shape in args.shapes.split(",")]
    buckets = []
    selected = []
    max_degree = 3 * (1 // min(weights))
    stop_reason = None
    try:
        for edge_count in args.edges:
            for left, right in shapes:
                pool = {}
                attempts = 0
                eligible = 0
                for _ in range(args.pool):
                    check_total_budget(deadline)
                    topology = random_connected_topology_bounded(left, right, edge_count,
                                                                 args.max_multiplicity, generator,
                                                                 deadline)
                    attempts += 1
                    degrees = [len(topology.incident_edges(side, v)) for side, v in vertices(topology)]
                    if args.min_degree <= max(degrees) <= max_degree:
                        eligible += 1
                        pool[topology.multiplicities] = (sum(d >= args.min_degree for d in degrees),
                                                         topology)
                check_total_budget(deadline)
                ranked = sorted(pool.values(), key=lambda item: (-item[0], item[1].multiplicities))
                unique = {}
                for score, topology in ranked:
                    key = canonical_key_bounded(topology, deadline)
                    unique.setdefault(key, (score, topology))
                bucket = dict(shape=f"{left}x{right}", edges=edge_count, sample_attempts=attempts,
                              eligible_attempts=eligible, eligible_unique_labelled=len(pool),
                              eligible_sample_isomorphism_classes=len(unique), selected=0)
                for score, topology in list(unique.values())[:args.per_bucket]:
                    selected.append((score, topology))
                    bucket["selected"] += 1
                buckets.append(bucket)
    except BudgetExceeded:
        stop_reason = "total time limit during survey sampling"
    results = []
    for score, topology in selected:
        if stop_reason is not None or time.monotonic() >= deadline:
            stop_reason = stop_reason or "total time limit during survey search"
            break
        results.append(dict(solve(topology, config, weights, args.require_s_gt_1, deadline),
                            vertices_meeting_degree_threshold=score))
        if results[-1]["status"] == "SAT_WITNESS":
            break
    if stop_reason is None and time.monotonic() >= deadline:
        stop_reason = "total time limit during survey search"
    payload = dict(topology_sampling_is_exhaustive=False, buckets=buckets,
                   selected=len(selected), unsearched=len(selected)-len(results), results=results)
    if stop_reason is not None:
        payload["stop_reason"] = stop_reason
    return payload


def main():
    started = time.monotonic()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", required=True, choices=("controls", "fixed", "survey"))
    parser.add_argument("--alphabet", default="9/12,6/12,4/12")
    parser.add_argument("--matrix")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--seed", type=int, default=20261209)
    parser.add_argument("--require-s-gt-1", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--topology-seconds", type=float, default=5)
    parser.add_argument("--total-seconds", type=float, default=100)
    parser.add_argument("--solver-timeout-ms", type=solver_timeout_ms, default=5000)
    parser.add_argument("--max-iterations", type=int, default=100000)
    parser.add_argument("--shapes", default="2x3,2x4,3x3,3x4,4x4")
    parser.add_argument("--edges", type=int, nargs="+", default=[12, 17, 22])
    parser.add_argument("--min-degree", type=int, default=6)
    parser.add_argument("--pool", type=int, default=80)
    parser.add_argument("--per-bucket", type=int, default=1)
    parser.add_argument("--max-multiplicity", type=int, default=9)
    args = parser.parse_args()
    deadline = started + args.total_seconds
    if not all(isfinite(limit) for limit in (args.topology_seconds, args.total_seconds)):
        parser.error("time limits must be finite")
    if min(args.topology_seconds, args.total_seconds, args.max_iterations,
           args.pool, args.per_bucket, args.max_multiplicity) <= 0:
        parser.error("limits must be positive")
    if args.mode == "fixed" and not args.matrix:
        parser.error("--matrix is required in fixed mode")
    if args.output is not None and (args.output.exists() or args.output.is_symlink()):
        parser.error(f"--output already exists: {args.output}")
    config = SearchConfig(5, args.seed, args.solver_timeout_ms, args.topology_seconds,
                          args.max_iterations, 0)
    if args.mode == "controls":
        payload = controls(config, deadline)
    else:
        try:
            weights = alphabet(args.alphabet, deadline=deadline)
        except (BudgetExceeded, TimeoutError):
            if args.mode == "fixed":
                payload = dict(results=[dict(status="UNKNOWN",
                                             reason="total time limit during alphabet parsing")])
            else:
                payload = dict(topology_sampling_is_exhaustive=False, buckets=[],
                               selected=0, unsearched=0, results=[],
                               stop_reason="total time limit during alphabet parsing")
            payload.update(require_s_gt_1=args.require_s_gt_1, global_colours=5)
        else:
            if args.mode == "fixed":
                try:
                    topology = parse_matrix_bounded(args.matrix, deadline)
                except BudgetExceeded:
                    result = dict(status="UNKNOWN",
                                  reason="total time limit during topology construction")
                else:
                    result = solve(topology, config, weights, args.require_s_gt_1, deadline)
                payload = dict(results=[result])
            else:
                payload = survey(args, config, weights, deadline)
            payload.update(alphabet=list(map(str, weights)), require_s_gt_1=args.require_s_gt_1,
                           global_colours=5)
    counts = Counter(result["status"] for result in payload["results"])
    payload.update(mode=args.mode, seed=args.seed,
                   z3_version=z3.get_version_string(), searched=len(payload["results"]),
                   elapsed_seconds=round(time.monotonic() - started, 6),
                   status_counts={s: counts[s] for s in ("SAT_WITNESS", "UNSAT_TOPOLOGY", "UNKNOWN")})
    output = json.dumps(payload, indent=2, sort_keys=True)
    if args.output:
        with args.output.open("x") as file:
            file.write(output + "\n")
    else:
        print(output)
    return 0 if payload.get("passed", True) else 1


if __name__ == "__main__":
    raise SystemExit(main())
