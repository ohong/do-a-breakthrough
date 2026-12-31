#!/usr/bin/env python3
"""Audit the slack-eight orbit population and path witnesses using only stdlib."""

from __future__ import annotations

import argparse
from collections import Counter
from functools import cache
from itertools import permutations
import json
import os
from pathlib import Path


COSTS = (0, 2, 4, 6, 8)
EXPECTED_LABELED = (
    (1, 1, 0, 0, 0), (1, 4, 14, 4, 1), (1, 12, 114, 876, 3855),
    (1, 32, 688, 12512, 201240),
)
EXPECTED_ORBITS = (
    (1, 1, 0, 0, 0), (1, 1, 4, 1, 1), (1, 1, 6, 27, 100),
    (1, 1, 8, 50, 637),
)


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate JSON key {key!r}")
        obj[key] = value
    return obj


def symmetries(dimension):
    coordinates = tuple(1 << index for index in range(dimension))
    for axes in permutations(coordinates):
        linear = [0]
        for axis in axes:
            linear += [vertex | axis for vertex in linear]
        for image_of_zero in range(len(linear)):
            yield tuple(image_of_zero ^ vertex for vertex in linear)


def fixed_permutations(symmetry):
    """Enumerate bounded-cost permutations commuting with one vertex map."""
    remaining = set(range(len(symmetry)))
    cycles = []
    while remaining:
        start = min(remaining)
        cycle = []
        vertex = start
        while vertex in remaining:
            remaining.remove(vertex)
            cycle.append(vertex)
            vertex = symmetry[vertex]
        cycles.append(cycle)
    cycles.sort(key=len, reverse=True)

    # An equivariant bijection maps a whole cycle to an equal-length cycle.
    # The image of its first vertex chooses the rotation of the target cycle.
    choices = []
    for sources in cycles:
        row = []
        for index, targets in enumerate(cycles):
            if len(sources) != len(targets):
                continue
            for shift in range(len(targets)):
                rotated = targets[shift:] + targets[:shift]
                cost = sum((source ^ target).bit_count()
                           for source, target in zip(sources, rotated))
                if cost <= COSTS[-1]:
                    row.append((cost, 1 << index, rotated))
        choices.append(sorted(row))

    images = [0] * len(symmetry)

    def visit(index, occupied, budget):
        if index == len(cycles):
            yield tuple(images), COSTS[-1] - budget
            return
        # Each already occupied target cycle in the suffix forces a moved source cycle.
        if (occupied >> index).bit_count() > budget:
            return
        for cost, mask, targets in choices[index]:
            if cost > budget:
                break
            if not occupied & mask:
                for source, target in zip(cycles[index], targets):
                    images[source] = target
                yield from visit(index + 1, occupied | mask, budget - cost)

    yield from visit(0, 0, COSTS[-1])


def active_count(tau):
    changed = 0
    for source, target in enumerate(tau):
        changed |= source ^ target
    return changed.bit_count()


@cache
def reconstruct(dimension):
    group = tuple(symmetries(dimension))
    identity, *others = group
    population = dict(fixed_permutations(identity))
    labeled = Counter(population.values())
    fixed_sum = labeled.copy()
    for symmetry in others:
        fixed_sum.update(cost for _, cost in fixed_permutations(symmetry))
    if any(value % len(group) for value in fixed_sum.values()):
        raise ValueError(f"Q{dimension}: nonintegral Burnside count")
    burnside = Counter({cost: value // len(group) for cost, value in fixed_sum.items()})

    inverse_maps = [
        sorted(range(len(symmetry)), key=symmetry.__getitem__) for symmetry in group
    ]
    representatives = {}
    unassigned = set(population)
    orbit_counts = Counter()
    for tau in sorted(population):
        if tau not in unassigned:
            continue
        orbit = {
            tuple(symmetry[tau[source]] for source in inverse)
            for symmetry, inverse in zip(group, inverse_maps)
        }
        if not orbit <= unassigned or any(population[member] != population[tau] for member in orbit):
            raise ValueError(f"Q{dimension}: invalid orbit partition")
        unassigned.difference_update(orbit)
        cost = population[tau]
        representatives[tau] = (cost, len(orbit))
        orbit_counts[cost] += 1

    if orbit_counts != burnside:
        raise ValueError(f"Q{dimension}: direct orbit count disagrees with Burnside")
    if tuple(labeled[cost] for cost in COSTS) != EXPECTED_LABELED[dimension - 1]:
        raise ValueError(f"Q{dimension}: unexpected labeled counts")
    if tuple(orbit_counts[cost] for cost in COSTS) != EXPECTED_ORBITS[dimension - 1]:
        raise ValueError(f"Q{dimension}: unexpected orbit counts")
    return representatives, labeled, orbit_counts, fixed_sum


def check_paths(dimension, sigma, paths, *, shortest_only):
    order = 1 << dimension
    if sorted(sigma) != list(range(order)):
        raise ValueError("sigma is not a cube permutation")
    if not isinstance(paths, list) or len(paths) != order:
        raise ValueError("expected one path per source")
    used = set()
    for source, (target, path) in enumerate(zip(sigma, paths)):
        if not isinstance(path, list) or not path:
            raise ValueError(f"source {source}: missing path")
        if any(type(vertex) is not int or not 0 <= vertex < order for vertex in path):
            raise ValueError(f"source {source}: vertex outside cube")
        if (path[0], path[-1]) != (source, target):
            raise ValueError(f"source {source}: wrong endpoint")
        if source == target and path != [source]:
            raise ValueError(f"source {source}: fixed point uses an arc")
        if len(set(path)) != len(path):
            raise ValueError(f"source {source}: repeated vertex")
        if shortest_only and len(path) - 1 != (source ^ target).bit_count():
            raise ValueError(f"source {source}: path is not shortest")
        for arc in zip(path, path[1:]):
            if (arc[0] ^ arc[1]).bit_count() != 1:
                raise ValueError(f"source {source}: non-cube arc")
            if arc in used:
                raise ValueError(f"source {source}: directed arc collision {arc}")
            used.add(arc)
    return len(used)


def shortest_exists(dimension, sigma):
    """Recheck a negative claim by exploring distance-decreasing unused arcs."""
    sources = sorted(range(len(sigma)), key=lambda x: (x ^ sigma[x]).bit_count())
    used = set()

    def visit(index, vertex):
        target = sigma[sources[index]]
        if vertex == target:
            next_index = index + 1
            return next_index == len(sources) or visit(next_index, sources[next_index])
        for bit in range(dimension):
            head = vertex ^ (1 << bit)
            arc = vertex, head
            if (vertex ^ target) & (1 << bit) and arc not in used:
                used.add(arc)
                if visit(index, head):
                    return True
                used.remove(arc)
        return False

    return visit(0, sources[0])


def audit(payload):
    if not isinstance(payload, dict):
        raise ValueError("expected a JSON object containing 'orbits'")
    if "orbits" not in payload:
        raise ValueError("missing field 'orbits'")
    if not isinstance(payload["orbits"], list):
        raise ValueError("expected a list for 'orbits'")
    records_by_dimension = {dimension: [] for dimension in range(1, 5)}
    for index, record in enumerate(payload["orbits"]):
        if not isinstance(record, dict):
            raise ValueError(f"orbits[{index}]: expected an object")
        for key in ("dimension", "tau", "sigma", "displacement", "orbit_size",
                    "shortest_status", "shortest_only", "shortest_detail", "paths"):
            if key not in record:
                raise ValueError(f"orbits[{index}]: missing field {key!r}")
        dimension = record["dimension"]
        if type(dimension) is not int or dimension not in records_by_dimension:
            raise ValueError("unexpected dimension")
        if not isinstance(record["tau"], list):
            raise ValueError(f"orbits[{index}]: expected a list for 'tau'")
        records_by_dimension[dimension].append(record)
    if "summary" not in payload:
        raise ValueError("missing field 'summary'")

    arc_count = 0
    summaries = []
    fixed_sums = {}
    statuses = Counter({"sat": 0, "unsat": 0, "unknown": 0})
    for dimension, records in records_by_dimension.items():
        expected, labeled, orbits, fixed_sum = reconstruct(dimension)
        keys = []
        for record in records:
            tau = tuple(record["tau"])
            if any(type(target) is not int for target in tau):
                raise ValueError("tau contains a noninteger vertex")
            keys.append(tau)
        if len(keys) != len(expected) or set(keys) != expected.keys():
            raise ValueError(f"Q{dimension}: missing, duplicate, or noncanonical orbit")

        local_statuses = Counter()
        mask = (1 << dimension) - 1
        for record, tau in zip(records, keys):
            if (type(record["displacement"]) is not int or type(record["orbit_size"]) is not int
                    or (record["displacement"], record["orbit_size"]) != expected[tau]):
                raise ValueError(f"Q{dimension} tau={tau}: wrong displacement or orbit size")
            sigma = [mask - target for target in tau]
            if record["sigma"] != sigma or any(type(target) is not int for target in record["sigma"]):
                raise ValueError(f"Q{dimension} tau={tau}: A_p composed with tau mismatch")
            status = record["shortest_status"]
            mode = record["shortest_only"]
            detail = record["shortest_detail"]
            if not isinstance(status, str) or status not in statuses or mode is not (status == "sat"):
                raise ValueError(f"Q{dimension} tau={tau}: inconsistent shortest status")
            if status == "sat" and detail is not None:
                raise ValueError(f"Q{dimension} tau={tau}: unexpected shortest detail")
            if status != "sat" and (not isinstance(detail, str) or not detail):
                raise ValueError(f"Q{dimension} tau={tau}: missing shortest detail")
            if status == "unsat" and shortest_exists(dimension, sigma):
                raise ValueError(f"Q{dimension} tau={tau}: false shortest UNSAT")
            try:
                arc_count += check_paths(dimension, sigma, record["paths"], shortest_only=mode)
            except ValueError as error:
                raise ValueError(f"Q{dimension} tau={tau}: {error}") from error
            local_statuses[status] += 1
        statuses.update(local_statuses)
        summaries.append({
            "dimension": dimension,
            "labeled_by_displacement": {str(k): v for k, v in labeled.items()},
            "orbits_by_displacement": {str(k): v for k, v in orbits.items()},
            "shortest_status": dict(local_statuses),
        })
        fixed_sums[str(dimension)] = {str(k): v for k, v in fixed_sum.items()}

    if summaries != payload["summary"]:
        raise ValueError("recorded summary differs from the independent audit")
    q4_representatives, _, _, _ = reconstruct(4)
    q4_active = Counter(
        active_count(tau) for tau, (cost, _) in q4_representatives.items() if cost == 8
    )
    if dict(q4_active) != {1: 6, 2: 106, 3: 330, 4: 195}:
        raise ValueError("unexpected Q4 displacement-eight active coordinate split")
    return {
        "all_checks_passed": True,
        "burnside_fixed_point_sums_by_dimension_and_displacement": fixed_sums,
        "certificates_checked": sum(statuses.values()),
        "directed_arc_occurrences_checked": arc_count,
        "q4_displacement_eight_orbits_by_active_coordinates": dict(q4_active),
        "shortest_status": dict(statuses),
        "unrestricted_witnesses": statuses["unsat"] + statuses["unknown"],
        "summary": summaries,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--require-all-shortest", action="store_true")
    args = parser.parse_args()
    if args.output.exists() or args.output.is_symlink():
        parser.error(f"output already exists: {args.output}")
    for parent in args.output.parents:
        if parent.exists() or parent.is_symlink():
            if not parent.is_dir() or not os.access(parent, os.W_OK | os.X_OK):
                parser.error(f"cannot write to directory: {parent}")
            break
    try:
        report = audit(json.loads(args.input.read_text(), object_pairs_hook=unique_object))
        if args.require_all_shortest and report["unrestricted_witnesses"] != 0:
            raise ValueError(
                f"expected zero unrestricted witnesses, found {report['unrestricted_witnesses']}"
            )
    except ValueError as error:
        raise ValueError(f"{args.input}: {error}") from error
    rendered = json.dumps(report, indent=2, sort_keys=True)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x") as output:
        output.write(rendered + "\n")
    print(rendered)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as exc:
        raise SystemExit(f"audit_slack_eight.py: error: {exc}") from None
