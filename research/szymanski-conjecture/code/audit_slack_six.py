"""Independent stdlib audit of ``slack_six.py`` output.

This checker deliberately does not import the routing solver.  It reconstructs
the exhaustive Q_3 Delta=6 population, recomputes cube-automorphism orbits,
checks the four structured Q_5 cases, and validates every stored path
certificate directly from cube adjacency.
"""

from __future__ import annotations

import argparse
import itertools
import json
import os
from collections import Counter
from pathlib import Path
from typing import Sequence


STRUCTURED_Q5 = {
    "three_edge_transpositions_three_fibers": [[0, 1], [2, 3], [4, 5]],
    "edge_plus_distance_two_transposition": [[8, 9], [0, 6]],
    "edge_plus_length_two_path_three_cycle": [[8, 9], [0, 2, 6]],
    "edge_plus_square": [[8, 9], [0, 2, 6, 4]],
}


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate JSON key {key!r}")
        obj[key] = value
    return obj


def field(record, key, kind):
    if not isinstance(record, dict):
        raise ValueError(f"expected a JSON object containing {key!r}")
    if key not in record:
        raise ValueError(f"missing field {key!r}")
    if not isinstance(record[key], kind):
        raise ValueError(f"expected {kind.__name__} for {key!r}")
    return record[key]


def vertices(values: list[int], dimension: int) -> tuple[int, ...]:
    if not isinstance(values, list) or any(
        type(vertex) is not int or not 0 <= vertex < 1 << dimension
        for vertex in values
    ):
        raise ValueError(f"invalid vertex list for Q{dimension}")
    return tuple(values)


def distance(left: int, right: int) -> int:
    return (left ^ right).bit_count()


def displacement(permutation: Sequence[int]) -> int:
    return sum(distance(source, target)
               for source, target in enumerate(permutation))


def complement_after(permutation: Sequence[int], dimension: int) -> tuple[int, ...]:
    mask = (1 << dimension) - 1
    return tuple(mask ^ target for target in permutation)


def check_cycles(permutation: Sequence[int], cycles: list[list[int]]) -> None:
    moved = {source: target for source, target in enumerate(permutation)
             if source != target}
    for cycle in cycles:
        if not isinstance(cycle, list) or len(cycle) < 2:
            raise ValueError("expected a nontrivial cycle")
        for source, target in zip(cycle, cycle[1:] + cycle[:1]):
            if type(source) is not int or moved.pop(source, None) != target:
                raise ValueError("cycle does not match permutation")
    if moved:
        raise ValueError("missing cycles for permutation")


def check_paths(
    dimension: int,
    permutation: Sequence[int],
    paths: dict[str, list[int]],
) -> int:
    order = 1 << dimension
    if sorted(permutation) != list(range(order)):
        raise ValueError("target list is not a permutation")
    if set(paths) != {str(source) for source in range(order)}:
        raise ValueError("path keys are not exactly the cube vertices")
    used: set[tuple[int, int]] = set()
    for source, target in enumerate(permutation):
        path = vertices(paths[str(source)], dimension)
        if not path or path[0] != source or path[-1] != target:
            raise ValueError("wrong or missing path endpoint")
        if len(set(path)) != len(path):
            raise ValueError("path repeats a vertex")
        if len(path) - 1 != distance(source, target):
            raise ValueError("path is not shortest")
        for arc in zip(path, path[1:]):
            if distance(*arc) != 1:
                raise ValueError("path uses a non-cube arc")
            if arc in used:
                raise ValueError("directed arc is used twice")
            used.add(arc)
    return len(used)


def map_vertex(
    vertex: int,
    coordinate_permutation: Sequence[int],
    translation: int,
) -> int:
    mapped = translation
    for source_coordinate, target_coordinate in enumerate(
        coordinate_permutation
    ):
        if vertex & (1 << source_coordinate):
            mapped ^= 1 << target_coordinate
    return mapped


def canonical_conjugate(permutation: Sequence[int], dimension: int) -> tuple[int, ...]:
    order = 1 << dimension
    candidates: list[tuple[int, ...]] = []
    for coordinate_permutation in itertools.permutations(range(dimension)):
        for translation in range(order):
            vertex_map = tuple(
                map_vertex(vertex, coordinate_permutation, translation)
                for vertex in range(order)
            )
            conjugate = [0] * order
            for source, target in enumerate(permutation):
                conjugate[vertex_map[source]] = vertex_map[target]
            candidates.append(tuple(conjugate))
    return min(candidates)


def lift(
    local_permutation: Sequence[int],
    ambient_dimension: int,
) -> tuple[int, ...]:
    result = list(range(1 << ambient_dimension))
    result[:8] = local_permutation
    return tuple(result)


def audit(payload):
    records = field(payload, "q3_all_delta_six_certificates", list)
    recorded = {vertices(field(record, "tau", list), 3) for record in records}
    expected = {
        tuple(permutation)
        for permutation in itertools.permutations(range(8))
        if displacement(permutation) == 6
    }
    if len(records) != len(recorded):
        raise ValueError("duplicate exhaustive Q3 certificate")
    if recorded != expected:
        raise ValueError("stored Q3 population is not exactly Delta=6")

    certificates_checked = 0
    arcs_checked = 0
    for record in records:
        tau = tuple(record["tau"])
        sigma = complement_after(tau, 3)
        if record.get("status") != "sat" or vertices(record.get("sigma"), 3) != sigma:
            raise ValueError("bad Q3 solver record")
        arcs_checked += check_paths(3, sigma, field(record, "paths", dict))
        certificates_checked += 1

    orbit_sizes = Counter(canonical_conjugate(tau, 3) for tau in expected)
    stored_orbits = field(payload, "orbits", list)
    stored_representatives = {
        vertices(field(record, "representative", list), 3) for record in stored_orbits
    }
    if (len(stored_orbits) != len(orbit_sizes) or
            stored_representatives != orbit_sizes.keys()):
        raise ValueError("missing, duplicate, or noncanonical Q3 orbit")

    signatures: Counter[str] = Counter()
    for orbit in stored_orbits:
        representative = tuple(orbit["representative"])
        size = orbit.get("orbit_size_within_delta_six")
        if type(size) is not int or size != orbit_sizes[representative]:
            raise ValueError(f"wrong Q3 orbit size for {representative}")
        check_cycles(representative, field(orbit, "cycles", list))
        sides = [tuple(distance(v, representative[v]) for v in cycle)
                 for cycle in orbit["cycles"]]
        signature = tuple(sorted(
            (len(side), min(side[i:] + side[:i] for i in range(len(side))))
            for side in sides
        ))
        if (orbit.get("cycle_costs") != [sum(side) for side in sides] or
                orbit.get("metric_signature") != [[n, list(s)] for n, s in signature]):
            raise ValueError(f"wrong Q3 cycle metadata for {representative}")
        signatures[repr(signature)] += size
        for dimension, path_key in (
            (3, "q3_example_paths"),
            (4, "q4_lift_example_paths"),
            (5, "q5_lift_example_paths"),
        ):
            tau = representative if dimension == 3 else lift(
                representative, dimension
            )
            sigma = complement_after(tau, dimension)
            arcs_checked += check_paths(dimension, sigma, field(orbit, path_key, dict))
            certificates_checked += 1

    structured = field(payload, "structured_q5_multifiber", list)
    if (len(structured) != len(STRUCTURED_Q5) or
            {field(record, "name", str) for record in structured} != STRUCTURED_Q5.keys()):
        raise ValueError("missing, duplicate, or unexpected structured Q5 case")
    for record in structured:
        tau = vertices(record.get("tau"), 5)
        check_cycles(tau, STRUCTURED_Q5[record["name"]])
        check_cycles(tau, field(record, "cycles", list))
        if displacement(tau) != 6:
            raise ValueError("structured Q5 tau does not have Delta=6")
        sigma = complement_after(tau, 5)
        if record.get("status") != "sat" or vertices(record.get("sigma"), 5) != sigma:
            raise ValueError("bad structured Q5 record")
        arcs_checked += check_paths(5, sigma, field(record, "paths", dict))
        certificates_checked += 1

    counts = field(payload, "counts", dict)
    if (counts.get("q3_delta_six_permutations") != len(expected) or
            counts.get("q3_cube_automorphism_orbits") != len(orbit_sizes) or
            counts.get("q3_metric_signatures") != dict(signatures)):
        raise ValueError("wrong Q3 population counts")
    solver_results = field(payload, "solver_results", dict)
    for group, count in (
        ("q3_all_delta_six", len(expected)),
        ("q4", len(orbit_sizes)),
        ("q5", len(orbit_sizes)),
        ("q5_structured_multifiber", len(STRUCTURED_Q5)),
    ):
        if solver_results.get(group) != {"sat": count}:
            raise ValueError(f"wrong solver totals for {group}")

    return {
        "checker": "audit_slack_six.py (stdlib only; no routing import)",
        "q3_delta_six_population": len(expected),
        "q3_cube_automorphism_orbits": len(orbit_sizes),
        "certificates_checked": certificates_checked,
        "directed_arc_occurrences_checked": arcs_checked,
        "all_checks_passed": True,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists() or args.output.is_symlink():
        parser.error(f"output already exists: {args.output}")
    for parent in args.output.parents:
        if parent.exists() or parent.is_symlink():
            if not parent.is_dir() or not os.access(parent, os.W_OK | os.X_OK):
                parser.error(f"cannot write to directory: {parent}")
            break
    try:
        result = audit(json.loads(args.input.read_text(), object_pairs_hook=unique_object))
    except ValueError as exc:
        raise ValueError(f"{args.input}: {exc}") from exc
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x") as output:
        output.write(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as exc:
        raise SystemExit(f"audit_slack_six.py: error: {exc}") from None
