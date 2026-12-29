#!/usr/bin/env python3
"""Build reproducible single-(d+2)-cycle routing certificates."""

import argparse
import hashlib
import json
from collections import Counter, deque
from functools import lru_cache
from itertools import combinations, permutations
from random import Random

from evidence import fresh_output
from independent_verify import verify_certificate


@lru_cache(maxsize=None)
def cube(d):
    return tuple(tuple(u ^ (1 << i) for i in range(d)) for u in range(1 << d))


def path_edges(path):
    return {tuple(sorted(edge)) for edge in zip(path, path[1:])}


def follow(u, flips):
    path = [u]
    for bit in flips:
        path.append(path[-1] ^ bit)
    return path


def avoiding_family(d, u, v, w):
    """Construct Lemma 1's d short disjoint paths for a common nonneighbor."""
    span = u ^ v
    active = [1 << i for i in range(d) if span & (1 << i)]
    if len(active) < 2 or w in (u, v) or w in cube(d)[u] or w in cube(d)[v]:
        raise ValueError("expected nonadjacent endpoints and a common nonneighbor")

    for order in permutations(active):
        geodesics = [follow(u, order[i:] + order[:i]) for i in range(len(order))]
        if all(w not in path for path in geodesics):
            break
    else:
        raise RuntimeError("no cyclic coordinate order avoids the third vertex")

    for i in range(d):
        detour = 1 << i
        if span & detour:
            continue
        for order in permutations(active):
            path = follow(u, (detour, *order, detour))
            if w not in path:
                geodesics.append(path)
                break
        else:
            raise RuntimeError("no detour order avoids the third vertex")
    return geodesics


def shortest_path(graph, source, sink, allowed=lambda u, v: True):
    parents = {source: None}
    pending = deque([source])
    while pending and sink not in parents:
        u = pending.popleft()
        for v in graph[u]:
            if v not in parents and allowed(u, v):
                parents[v] = u
                pending.append(v)
    if sink not in parents:
        return None
    path = [sink]
    while path[-1] != source:
        path.append(parents[path[-1]])
    return path[::-1]


def avoiding_path(d, order):
    blocked = set(order[2:])
    return shortest_path(cube(d), *order[:2], lambda u, v: v not in blocked)


def induced_paths(d, start, limit, blocked=()):
    graph = cube(d)
    blocked = set(blocked)

    def extend(path):
        if len(path) > 1:
            yield path
        if len(path) <= limit:
            for neighbor in graph[path[-1]]:
                if neighbor not in blocked and neighbor not in path and not (
                    set(graph[neighbor]).intersection(path[:-1])
                ):
                    yield from extend((*path, neighbor))

    return extend((start,))


def residual_graph(d, path):
    deleted = path_edges(path)
    return [
        {v: 1 for v in neighbors if tuple(sorted((u, v))) not in deleted}
        for u, neighbors in enumerate(cube(d))
    ]


def augment(graph, source, sink, limit):
    remaining = [neighbors.copy() for neighbors in graph]
    graph = [neighbors.copy() for neighbors in graph]
    for u, neighbors in enumerate(remaining):
        for v in list(neighbors):
            remaining[v].setdefault(u, 0)

    value = 0
    while value < limit:
        path = shortest_path(remaining, source, sink, lambda u, v: remaining[u][v] > 0)
        if path is None:
            break
        for u, v in zip(path, path[1:]):
            remaining[u][v] -= 1
            remaining[v][u] += 1
        value += 1

    # Residual differences give net flow, canceling opposing uses of an edge.
    for u, neighbors in enumerate(graph):
        graph[u] = {v for v, cap in neighbors.items() if cap > remaining[u][v]}
    return value, graph


def branches(d, order, path):
    graph = residual_graph(d, path)
    q, sink = len(graph), len(graph) + 1
    graph.extend([{sink: 1}, {}])
    for u in path:
        graph[u][q] = 1
    for u in order[2:-1]:
        graph[u][sink] = 1
    root = order[-1]
    value, used = augment(graph, root, sink, d)
    if value != d:
        return None
    result = {}
    for _ in range(d):
        branch = shortest_path(used, root, sink)
        for u, v in zip(branch, branch[1:]):
            used[u].remove(v)
        result[branch[-2]] = branch[:-1]
    to_q = result.pop(q)[:-1]
    return result, to_q[:next(i + 1 for i, u in enumerate(to_q) if u in path)]


def simplify(walk):
    path = []
    positions = {}
    for u in walk:
        if u in positions:
            for vertex in path[positions[u] + 1:]:
                del positions[vertex]
            del path[positions[u] + 1:]
        else:
            positions[u] = len(path)
            path.append(u)
    return path


def paired_walks(order, path, terminal_branches, to_q):
    split = path.index(to_q[-1])
    return [
        [*to_q, *path[:split][::-1]],
        list(path),
        [*path[split:][::-1], *to_q[-2::-1], *terminal_branches[order[2]][1:]],
        *(
            [*terminal_branches[u][::-1], *terminal_branches[v][1:]]
            for u, v in zip(order[2:-2], order[3:-1])
        ),
        terminal_branches[order[-2]][::-1],
    ]


def certificate(d, order, walks):
    paths = {str(u): [u] for u in range(1 << d)}
    for walk in walks:
        paths[str(walk[0])] = simplify(walk)
    permutation = list(range(1 << d))
    for u, v in zip(order, (*order[1:], order[0])):
        permutation[u] = v
    verify_certificate({"dimension": d, "permutation": permutation, "paths": paths})
    return {"cycle": list(order), "paths": list(paths.values())}


def rotations(order):
    for i in range(len(order)):
        yield order[i:] + order[:i]


def construct(d, order):
    for rotation in rotations(order):
        path = avoiding_path(d, rotation)
        if path is not None and len(path) <= d + 2:
            fan = branches(d, rotation, path)
            if fan is not None:
                return certificate(d, order, paired_walks(rotation, path, *fan))
    raise RuntimeError(f"no routing for Q{d} order {order}")


def q2_certificates():
    result = []
    for order in permutations(range(1, 4)):
        cycle = (0, *order)
        u, v, w, z = cycle
        if w == 3:
            walks = [[a, b] for a, b in zip(cycle, (*cycle[1:], 0))]
        elif v == 3:
            walks = [[0, w, 3], [3, w], [w, 0, z], [z, 0]]
        else:
            walks = [[0, v], [v, 0, w], [w, 3], [3, w, 0]]
        result.append(certificate(2, cycle, walks))
    return result


@lru_cache(maxsize=None)
def cut_masks(d):
    edges = [(u, v) for u, neighbors in enumerate(cube(d)) for v in neighbors if u < v]
    incidence = [0] * (1 << d)
    for i, (u, v) in enumerate(edges):
        incidence[u] |= 1 << i
        incidence[v] |= 1 << i
    boundaries = [0]
    for star in incidence[:-1]:
        boundaries.extend([boundary ^ star for boundary in boundaries])
    return dict(zip(edges, (1 << i for i in range(len(edges))))), boundaries


def branch_cut(d, order, path):
    edge_bits, boundaries = cut_masks(d)
    deleted = sum(edge_bits[edge] for edge in path_edges(path))
    root = 1 << order[-1]
    terminals = sum(1 << u for u in order[2:-1])
    on_path = sum(1 << u for u in path)
    full = (1 << (1 << d)) - 1
    return min(
        (boundary & ~deleted).bit_count() + (side & terminals).bit_count()
        + bool(side & on_path)
        for mask, boundary in enumerate(boundaries)
        for side in (mask if mask & root else full ^ mask,)
    )


def q3_rotation(order):
    walks = None
    for path in induced_paths(3, order[0], 4, order[2:]):
        if path[-1] != order[1]:
            continue
        feasible = branch_cut(3, order, path) >= 3
        fan = branches(3, order, path)
        if feasible != (fan is not None):
            raise RuntimeError(f"cut and flow disagree for {order}, {path}")
        if feasible and walks is None:
            walks = paired_walks(order, path, *fan)
    return walks


def q3_certificates():
    histogram = Counter()
    records = []
    for rest in permutations(range(1, 8), 4):
        order = (0, *rest)
        successes = [walks for rotation in rotations(order) if (walks := q3_rotation(rotation))]
        if not successes:
            raise RuntimeError(f"no Q3 routing for {order}")
        records.append(certificate(3, order, successes[0]))
        records[-1]["successful_rotations"] = len(successes)
        histogram[len(successes)] += 1
    if histogram != {3: 60, 4: 180, 5: 600}:
        raise RuntimeError(f"unexpected Q3 rotation counts {histogram}")
    return records


def fixed_pair():
    order = (2, 4, 6, 0, 1)
    paths = [
        path for path in induced_paths(3, 2, 4, order[2:]) if path[-1] == 4
    ]
    if paths != [(2, 3, 7, 5, 4)] or q3_rotation(order) is not None:
        raise RuntimeError("Q3 prescribed-pair obstruction changed")
    side = {1, 3, 5}
    graph = residual_graph(3, paths[0])
    crossing = sorted(tuple(sorted((u, v))) for u in side for v in graph[u] if v not in side)
    if crossing != [(0, 1)]:
        raise RuntimeError(f"Q3 prescribed-pair cut changed: {crossing}")
    return {"cycle": order, "path": paths[0], "side": sorted(side), "crossing": crossing}


def q4_residual():
    edge_bits, boundaries = cut_masks(4)
    records = []
    for path in induced_paths(4, 0, 5):
        outside = set(range(16)) - set(path)
        outside_bits = sum(1 << u for u in outside)
        graph = residual_graph(4, path)
        deleted = sum(edge_bits[edge] for edge in path_edges(path))
        minimum = min(
            (boundary & ~deleted).bit_count()
            for mask, boundary in enumerate(boundaries)
            if mask & outside_bits and outside_bits & ~mask
        )
        pairs = list(combinations(sorted(outside), 2))
        if minimum < 4 or any(augment(graph, u, v, 4)[0] != 4 for u, v in pairs):
            raise RuntimeError(f"Q4 residual cut or flow failed for {path}")
        records.append({"path": path, "min_cut": minimum, "pairs": len(pairs)})
    if len(records) != 160 or sum(record["pairs"] for record in records) != 8764:
        raise RuntimeError("unexpected Q4 population")
    return records


def stress(d):
    rng = Random(1989 + d)
    size = d + 2
    full = (1 << d) - 1
    parity = [u for u in range(full + 1) if u.bit_count() % 2 == 0]
    # Distance-d pairs stress geodesic length, and parity classes remove adjacent pairs.
    cases = {
        "random": [tuple(rng.sample(range(full + 1), size)) for _ in range(128)],
        "antipodal": [tuple(u for pair in zip(range(size // 2),
                                             (full ^ u for u in range(size // 2)))
                            for u in pair) + ((size // 2,) if size % 2 else ())],
        "same_parity": [tuple(rng.sample(parity, size)) for _ in range(16)],
    }
    return {
        kind: [construct(d, order) for order in orders] for kind, orders in cases.items()
    }


def build(output):
    if output.exists():
        raise FileExistsError(f"evidence directory already exists: {output}")
    payloads = {
        "base-q2.json": q2_certificates(),
        "base-q3.json": q3_certificates(),
        "fixed-pair-q3.json": fixed_pair(),
        "residual-q4.json": q4_residual(),
        "stress.json": {str(d): stress(d) for d in (4, 5, 6)},
    }
    output.mkdir(parents=True)
    entries = []
    for name, payload in payloads.items():
        serialized = json.dumps(payload, sort_keys=True) + "\n"
        if isinstance(payload, list):
            serialized = "[\n" + ",\n".join(
                json.dumps(entry, sort_keys=True) for entry in payload
            ) + "\n]\n"
        (output / name).write_text(serialized)
        entries.append(f"{hashlib.sha256(serialized.encode()).hexdigest()}  {name}\n")
    (output / "manifest.sha256").write_text("".join(entries))
    (output / "manifest.md").write_text(
        "# Single-(d+2)-cycle evidence\n\n"
        "Rebuild in a new directory with `python3 code/single_d_plus_two.py DIRECTORY`. "
        "Audit with `python3 code/audit_d_plus_two.py DIRECTORY`.\n\n"
        "The five hashed JSON files contain six Q2 routings, 840 Q3 routings "
        "and their rotation counts, the prescribed-pair Q3 obstruction, all "
        "160 Q4 residual cut minima with per-path outside-pair counts summarizing "
        "8,764 flow checks, and 145 stress routings each in Q4, Q5, and Q6. "
        "Each stress population includes "
        "128 seeded random cases, one antipodal-pair case, and 16 same-parity cases.\n"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=fresh_output, help="directory to create (must not exist)")
    build(parser.parse_args().output)
