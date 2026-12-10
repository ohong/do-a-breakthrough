"""Independently verify exact n=3 weighted Clos witnesses.

The standalone schema uses left_vertices, right_vertices, edges (id, left,
right, weight), local_three_bins keyed by vertex, and global_colours.
The search schema derives vertex names from its topology matrix instead.
Either can be passed directly or inside a witness object.
"""

import argparse
import json
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path


@dataclass(frozen=True)
class Edge:
    identifier: str | int
    left: str
    right: str
    weight: Fraction


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique_list(values, types):
    return (isinstance(values, list) and all(type(value) in types for value in values)
            and len(set(values)) == len(values))


def parse_weight(value):
    require(type(value) in (int, str), "weight must be an integer or exact rational string")
    weight = Fraction(value)
    require(0 < weight <= 1, "weight outside (0, 1]")
    return weight


def two_packable(weights):
    total = sum(weights)
    if total > 2:
        return False
    if total <= 1:
        return True
    loads = {Fraction(0)}
    for weight in weights:
        loads.update(load + weight for load in tuple(loads) if load + weight <= 1)
        if any(load >= total - 1 for load in loads):
            return True
    return False


def checked_instance(raw, allow_synthetic):
    require(isinstance(raw, dict), "expected a witness object")
    if "witness" in raw and raw.get("schema") not in (
            "weighted-clos-n3-v1", "weighted-clos-counterexample-n3-v1"):
        raw = raw["witness"]
    require(isinstance(raw, dict), "expected a witness object")
    schema = raw.get("schema")
    require(schema in ("weighted-clos-n3-v1", "weighted-clos-counterexample-n3-v1"),
            "unsupported witness schema")
    require(type(raw.get("target_n", 3)) is int and raw.get("target_n", 3) == 3,
            "target_n must be 3")
    colours = raw.get("global_colours")
    require(type(colours) is int and colours > 0 and (colours == 5 or allow_synthetic),
            "global_colours must be 5 unless --allow-synthetic-colours is passed")
    matrix = None
    if schema == "weighted-clos-counterexample-n3-v1":
        topology = raw["topology"]
        rows, columns = topology["left_count"], topology["right_count"]
        require(type(rows) is int and rows > 0 and type(columns) is int and columns > 0,
                "invalid bipartition sizes")
        matrix = topology["multiplicity_matrix"]
        require(isinstance(matrix, list) and len(matrix) == rows and
                all(isinstance(row, list) and len(row) == columns and
                    all(type(item) is int and item >= 0 for item in row) for row in matrix),
                "invalid multiplicity matrix")
        left = [f"L{i}" for i in range(rows)]
        right = [f"R{i}" for i in range(columns)]
    else:
        left, right = raw["left_vertices"], raw["right_vertices"]
    require(unique_list(left, (str,)) and unique_list(right, (str,)) and
            left and right and all(left + right) and not set(left).intersection(right),
            "expected non-empty disjoint bipartitions with unique vertex names")
    incident = {vertex: {} for vertex in left + right}
    require(isinstance(raw["edges"], list) and raw["edges"], "expected non-empty edges")
    edges = []
    ids = set()
    for item in raw["edges"]:
        identifier, u, v = item["id"], item["left"], item["right"]
        require(type(identifier) in (str, int) and identifier != "" and identifier not in ids,
                "invalid or duplicate edge ID")
        require(type(u) is str and type(v) is str and u in left and v in right,
                "edge endpoint outside its declared side")
        edge = Edge(identifier, u, v, parse_weight(item["weight"]))
        ids.add(identifier)
        edges.append(edge)
        incident[u][identifier] = incident[v][identifier] = edge.weight
    if matrix is not None:
        actual = [[0] * columns for _ in range(rows)]
        for edge in edges:
            actual[left.index(edge.left)][right.index(edge.right)] += 1
        require(actual == matrix, "multiplicity matrix disagrees with edges")
    require(all(incident.values()), "isolated vertex")
    bins = raw["local_three_bins"]
    require(isinstance(bins, dict) and bins.keys() == incident.keys(),
            "local partitions must cover exactly the declared vertices")
    exact = []
    for vertex, weights in incident.items():
        partition = bins[vertex]
        require(isinstance(partition, list) and len(partition) == 3 and
                all(unique_list(group, (int, str)) for group in partition),
                f"invalid three-bin partition at {vertex}")
        flattened = [edge for group in partition for edge in group]
        require(len(flattened) == len(weights) and set(flattened) == weights.keys(),
                f"partition does not cover each incident edge at {vertex} exactly once")
        require(all(sum(weights[edge] for edge in group) <= 1 for group in partition),
                f"local three-bin overload at {vertex}")
        if not two_packable(weights.values()):
            exact.append(vertex)
    require(exact, "every vertex is two-bin-packable")
    if "vertices_not_two_bin_packable" in raw:
        declared = raw["vertices_not_two_bin_packable"]
        require(unique_list(declared, (str,)) and set(declared) == set(exact),
                "vertices_not_two_bin_packable disagrees with exact check")
    return edges, colours, sorted(exact)


class NodeLimit(Exception):
    pass


def find_colouring(edges, colours, max_nodes=None):
    """Return (colourable or None, visited nodes, assignment or None)."""
    indices = {vertex: i for i, vertex in enumerate(
        sorted({v for edge in edges for v in (edge.left, edge.right)}))}
    loads = [[Fraction(0)] * len(indices) for _ in range(min(colours, len(edges)))]
    order = sorted(range(len(edges)), key=lambda i: -edges[i].weight)
    assignment = [-1] * len(edges)
    failed = set()
    nodes = 0

    def visit(position, used):
        nonlocal nodes
        if max_nodes is not None and nodes >= max_nodes:
            raise NodeLimit
        nodes += 1
        if position == len(order):
            return True
        # Permute entire colour columns together across all vertices.
        state = position, tuple(sorted(map(tuple, loads)))
        if state in failed:
            return False
        edge_index = order[position]
        edge = edges[edge_index]
        u, v = indices[edge.left], indices[edge.right]
        for colour in range(min(len(loads), used + 1)):
            column = loads[colour]
            if max(column[u], column[v]) + edge.weight <= 1:
                column[u] += edge.weight
                column[v] += edge.weight
                assignment[edge_index] = colour
                if visit(position + 1, max(used, colour + 1)):
                    return True
                column[u] -= edge.weight
                column[v] -= edge.weight
        failed.add(state)
        return False

    try:
        found = visit(0, 0)
    except (NodeLimit, RecursionError):
        return None, nodes, None
    return found, nodes, tuple(assignment) if found else None


def verify(raw, allow_synthetic=False, max_nodes=None):
    edges, colours, exact = checked_instance(raw, allow_synthetic)
    found, nodes, assignment = find_colouring(edges, colours, max_nodes)
    return dict(valid_counterexample=None if found is None else not found,
                production_target=colours == 5, global_colours=colours,
                vertices_not_two_bin_packable=exact, nodes=nodes, colouring=assignment,
                reason="exhaustive check hit node or recursion limit" if found is None else None)


def unique_object(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "duplicate JSON object key")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("witness", type=Path)
    parser.add_argument("--allow-synthetic-colours", action="store_true")
    parser.add_argument("--max-nodes", type=int)
    args = parser.parse_args()
    if args.max_nodes is not None and args.max_nodes < 0:
        parser.error("--max-nodes must be nonnegative")
    try:
        raw = json.loads(args.witness.read_text(), object_pairs_hook=unique_object)
        result = verify(raw, args.allow_synthetic_colours, args.max_nodes)
    except (OSError, ValueError, TypeError, KeyError, ZeroDivisionError) as error:
        result = dict(valid_counterexample=False, reason=str(error))
    print(json.dumps(result, sort_keys=True))
    verdict = result["valid_counterexample"]
    return 2 if verdict is None else int(not verdict)


if __name__ == "__main__":
    raise SystemExit(main())
