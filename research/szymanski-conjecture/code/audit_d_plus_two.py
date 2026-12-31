#!/usr/bin/env python3
"""Audit the saved single-cycle evidence using only the Python standard library."""

import argparse
import hashlib
import json
from collections import Counter
from contextlib import contextmanager
from itertools import combinations, permutations, product
from math import comb
from pathlib import Path

FILES = {"base-q2.json", "base-q3.json", "fixed-pair-q3.json",
         "residual-q4.json", "stress.json"}


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate JSON key {key!r}")
        obj[key] = value
    return obj


def require(condition, message):
    if not condition:
        raise ValueError(message)


def require_fields(record, *fields):
    require(isinstance(record, dict), "expected a JSON object")
    for field in fields:
        require(field in record, f"missing field {field!r}")


def adjacent(u, v):
    return (u ^ v).bit_count() == 1


def verify_route(d, record):
    require_fields(record, "cycle")
    cycle = record["cycle"]
    vertices = set(range(1 << d))
    require(isinstance(cycle, list) and len(cycle) == d + 2
            and all(type(u) is int and u in vertices for u in cycle)
            and len(set(cycle)) == len(cycle), f"invalid Q{d} cycle")
    paths = record.get("paths")
    require(isinstance(paths, list) and len(paths) == len(vertices), "wrong path count")
    successors = dict(zip(cycle, cycle[1:] + cycle[:1]))
    used = set()
    for u, path in enumerate(paths):
        require(isinstance(path, list) and path
                and all(type(v) is int and v in vertices for v in path),
                f"invalid path from {u}")
        require(path[0] == u and path[-1] == successors.get(u, u), f"wrong endpoints for {u}")
        require(len(path) == len(set(path)), f"repeated vertex in path from {u}")
        for a, b in zip(path, path[1:]):
            require(adjacent(a, b), f"non-cube arc {(a, b)}")
            require((a, b) not in used, f"reused directed arc {(a, b)}")
            used.add((a, b))


def verify_checksums(directory):
    seen = set()
    for line in (directory / "manifest.sha256").read_text().splitlines():
        digest, name = line.split()
        require(name in FILES and name not in seen, f"unexpected checksum entry {name}")
        actual = hashlib.sha256((directory / name).read_bytes()).hexdigest()
        require(digest == actual, f"SHA-256 mismatch for {name}")
        seen.add(name)
    require(seen == FILES, "incomplete checksum manifest")


def check_population(d, records):
    require(isinstance(records, list), f"expected a list of Q{d} routes")
    expected = {(0, *rest) for rest in permutations(range(1, 1 << d), d + 1)}
    for record in records:
        verify_route(d, record)
        cycle = tuple(record["cycle"])
        require(cycle in expected, f"duplicate or unexpected Q{d} cycle {cycle}")
        expected.remove(cycle)
    require(not expected, f"incomplete Q{d} population")


def edges(d):
    return {(u, v) for u, v in combinations(range(1 << d), 2) if adjacent(u, v)}


def chain_edges(path):
    return {tuple(sorted(pair)) for pair in zip(path, path[1:])}


def is_induced(path):
    return len(set(path)) == len(path) and all(
        adjacent(path[i], path[j]) == (j == i + 1)
        for i, j in combinations(range(len(path)), 2)
    )


def q3_avoiding(order, induced):
    u, v = order[:2]
    free = sorted(set(range(8)) - set(order))
    for length in range(len(free) + 1):
        for interior in permutations(free, length):
            path = (u, *interior, v)
            if not all(adjacent(a, b) for a, b in zip(path, path[1:])):
                continue
            if not induced or is_induced(path):
                yield path


def q3_rotation_counts(records):
    cube_edges = edges(3)
    sides = [{u for u in range(8) if mask & (1 << u)} for mask in range(256)]
    root_cuts = {
        root: [
            (side, {edge for edge in cube_edges if (edge[0] in side) != (edge[1] in side)})
            for side in sides if root in side
        ]
        for root in range(8)
    }
    histogram = Counter()
    for record in records:
        cycle = record["cycle"]
        successes = 0
        for i in range(5):
            order = cycle[i:] + cycle[:i]
            for path in q3_avoiding(order, induced=True):
                deleted = chain_edges(path)
                if all(len(crossing - deleted) + len(side.intersection(order[2:4]))
                       + bool(side.intersection(path)) >= 3
                       for side, crossing in root_cuts[order[-1]]):
                    successes += 1
                    break
        require(successes == record.get("successful_rotations"), f"wrong rotation count for {cycle}")
        histogram[successes] += 1
    require(histogram == {3: 60, 4: 180, 5: 600}, "wrong Q3 rotation distribution")
    return histogram


def check_obstruction(record):
    require_fields(record, "cycle", "path", "side", "crossing")
    cycle = [2, 4, 6, 0, 1]
    path = [2, 3, 7, 5, 4]
    side = {1, 3, 5}
    require(record["cycle"] == cycle and record["path"] == path
            and record["side"] == sorted(side), "wrong prescribed-pair obstruction")
    require(list(q3_avoiding(cycle, induced=False)) == [tuple(path)],
            "prescribed pair lacks its unique avoiding path")
    crossing = [
        [u, v] for u, v in sorted(edges(3) - chain_edges(path))
        if (u in side) != (v in side)
    ]
    require(crossing == record["crossing"] == [[0, 1]], "wrong obstruction cut")
    require(cycle[-1] in side and not side.intersection(cycle[2:-1]),
            "cut fails to separate the root from two targets")


def check_q4(records):
    require(isinstance(records, list), "expected a list of Q4 paths")
    expected = set()
    for length in range(1, 6):
        for coordinates in product((1, 2, 4, 8), repeat=length):
            path = [0]
            for coordinate in coordinates:
                path.append(path[-1] ^ coordinate)
            if is_induced(path):
                expected.add(tuple(path))
    require(len(expected) == 160, "wrong reconstructed Q4 path count")
    cube_edges = sorted(edges(4))
    edge_bits = {edge: 1 << i for i, edge in enumerate(cube_edges)}
    # Vertex 0 lies on every tested path. Use the side containing it.
    boundaries = [
        (side, sum(edge_bits[u, v] for u, v in cube_edges
                   if ((side >> u) ^ (side >> v)) & 1))
        for side in range(1, 1 << 16, 2)
    ]
    pairs = 0
    for record in records:
        require_fields(record, "path", "min_cut", "pairs")
        raw_path = record["path"]
        require(isinstance(raw_path, list) and all(type(v) is int for v in raw_path),
                f"non-integer vertex label in Q4 path {raw_path}")
        path = tuple(raw_path)
        require(path in expected, f"duplicate or unexpected Q4 path {path}")
        expected.remove(path)
        residual = ~sum(edge_bits[edge] for edge in chain_edges(path))
        outside = 65535 ^ sum(1 << u for u in path)
        minimum = min((boundary & residual).bit_count() for side, boundary in boundaries
                      if side & outside and outside & ~side)
        require(type(record["min_cut"]) is int and minimum == record["min_cut"] >= 4,
                f"invalid Q4 cut minimum for {path}")
        count = comb(outside.bit_count(), 2)
        require(type(record["pairs"]) is int and count == record["pairs"],
                f"wrong Q4 pair count for {path}")
        pairs += count
    require(not expected and pairs == 8764, "incomplete Q4 residual population")
    return pairs


def check_stress(stress):
    require(isinstance(stress, dict) and set(stress) == {"4", "5", "6"}, "wrong stress dimensions")
    for d, groups in stress.items():
        require(isinstance(groups, dict) and all(isinstance(v, list) for v in groups.values())
                and {key: len(value) for key, value in groups.items()}
                == {"random": 128, "antipodal": 1, "same_parity": 16}, "wrong stress population")
        for kind, records in groups.items():
            for record in records:
                verify_route(int(d), record)
                cycle = record["cycle"]
                if kind == "antipodal":
                    require(all((u ^ v).bit_count() == int(d)
                                for u, v in zip(cycle[::2], cycle[1::2])), "wrong antipodal case")
                if kind == "same_parity":
                    require(len({u.bit_count() % 2 for u in cycle}) == 1, "wrong parity case")


@contextmanager
def evidence(path):
    try:
        yield json.loads(path.read_text(), object_pairs_hook=unique_object)
    except ValueError as exc:
        raise ValueError(f"{path}: {exc}") from exc


def audit(directory):
    verify_checksums(directory)
    with evidence(directory / "base-q2.json") as q2:
        check_population(2, q2)
    with evidence(directory / "base-q3.json") as q3:
        check_population(3, q3)
        histogram = q3_rotation_counts(q3)
    with evidence(directory / "fixed-pair-q3.json") as obstruction:
        check_obstruction(obstruction)
    with evidence(directory / "residual-q4.json") as q4:
        pairs = check_q4(q4)
    with evidence(directory / "stress.json") as stress:
        check_stress(stress)
    return {
        "q2_routings": len(q2), "q3_routings": len(q3), "q3_rotations": dict(histogram),
        "fixed_pair_obstruction": "verified", "q4_induced_paths": len(q4),
        "q4_residual_pairs": pairs, "stress_routings_per_dimension": 145,
        "stress_dimensions": [4, 5, 6], "sha256": len(FILES),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    try:
        print(json.dumps(audit(parser.parse_args().directory), sort_keys=True))
    except (OSError, ValueError) as exc:
        raise SystemExit(f"audit_d_plus_two.py: error: {exc}") from None
