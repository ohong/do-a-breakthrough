"""Constructive and differential checks for the n=3 research reductions."""

from collections import defaultdict
from copy import deepcopy
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

import z3

from screen_alphabets import CONTROLS, alphabet, block_load, controls, integer_rates
from search_n3 import SearchConfig, parse_matrix, vertices
from search_n3_alphabet import AlphabetSearch
from verify_n3 import Edge, find_colouring, two_packable, verify


def incidence(edges):
    result = defaultdict(list)
    for i, edge in enumerate(edges):
        result[edge.left].append(i)
        result[edge.right].append(i)
    return result


def loads_fit(edges, assignment):
    loads = defaultdict(F)
    for edge, colour in zip(edges, assignment):
        for v in (edge.left, edge.right):
            loads[v, colour] += edge.weight
    return all(load <= 1 for load in loads.values())


def konig(edges, subset, colours):
    """Insert each edge by swapping two colours along one alternating path."""
    at = defaultdict(dict)
    assigned = {}
    for i in subset:
        u, v = edges[i].left, edges[i].right
        a = next(c for c in range(colours) if c not in at[u])
        b = next(c for c in range(colours) if c not in at[v])
        if a != b:
            path = []
            current, colour = u, b
            while colour in at[current]:
                j = at[current][colour]
                path.append(j)
                edge = edges[j]
                current = edge.right if edge.left == current else edge.left
                colour = a if colour == b else b
            assert current != v
            for j in path:
                edge = edges[j]
                for endpoint in (edge.left, edge.right):
                    del at[endpoint][assigned[j]]
            for j in path:
                edge = edges[j]
                assigned[j] = a if assigned[j] == b else b
                for endpoint in (edge.left, edge.right):
                    at[endpoint][assigned[j]] = j
        assigned[i] = b
        at[u][b] = at[v][b] = i
    return assigned


def mixed_colouring(edges, a, b):
    k, r = 1 // b, (1 - a) // b
    heavy = [i for i, edge in enumerate(edges) if edge.weight == a]
    light = [i for i, edge in enumerate(edges) if edge.weight == b]
    assigned = konig(edges, heavy, 3)
    heavy_at = defaultdict(set)
    for i in heavy:
        for v in (edges[i].left, edges[i].right):
            heavy_at[v].add(assigned[i])

    peeled = []
    for degree in range(3*k, 2*k + 3*r, -1):
        at = defaultdict(int)
        for i in light:
            for v in (edges[i].left, edges[i].right):
                at[v] += 1
        assert max(at.values(), default=0) <= degree
        saturated = {v for v, d in at.items() if d == degree}
        matching = konig(edges, light, degree)
        removed = [i for i in light if matching[i] == 0 and
                   (edges[i].left in saturated or edges[i].right in saturated)]
        peeled.extend(removed)
        removed_set = set(removed)
        light = [i for i in light if i not in removed_set]

    palette = [3]*k + [4]*k + [c for c in range(3) for _ in range(r)]
    assigned.update({i: palette[c] for i, c in konig(edges, light, len(palette)).items()})
    used = defaultdict(int)
    for i in light:
        for v in (edges[i].left, edges[i].right):
            used[v, assigned[i]] += 1
    for i in peeled:
        u, v = edges[i].left, edges[i].right
        assert not heavy_at[u] or not heavy_at[v]
        constrained = u if heavy_at[u] else v
        colour = next(c for c in range(3) if
                      used[constrained, c] < (r if c in heavy_at[constrained] else k))
        assigned[i] = colour
        used[u, colour] += 1
        used[v, colour] += 1
    return [assigned[i] for i in range(len(edges))], len(peeled)


def block_five(edges):
    copies = {}
    for v, incident in incidence(edges).items():
        for rank, i in enumerate(sorted(incident, key=lambda i: -edges[i].weight)):
            copies[v, i] = (v, rank // 5)
    split = [Edge(edge.identifier, copies[edge.left, i], copies[edge.right, i], edge.weight)
             for i, edge in enumerate(edges)]
    assignment = konig(split, range(len(edges)), 5)
    return [assignment[i] for i in range(len(edges))]


def naive_pack(weights, count):
    return any(all(sum(w for w, b in zip(weights, bins) if b == j) <= 1 for j in range(count))
               for bins in product(range(count), repeat=len(weights)))


def smt_colourable(edges, count):
    solver = z3.Solver()
    variables = [[z3.Bool(f"e{i}_c{c}") for c in range(count)] for i in range(len(edges))]
    for row in variables:
        solver.add(z3.Sum([z3.If(var, 1, 0) for var in row]) == 1)
    for ids in incidence(edges).values():
        for c in range(count):
            solver.add(z3.Sum([z3.If(variables[i][c], z3.RealVal(str(edges[i].weight)), z3.RealVal(0))
                               for i in ids]) <= 1)
    outcome = solver.check()
    assert outcome in (z3.sat, z3.unsat)
    return outcome == z3.sat


def random_packed(weights, generator):
    edges = []
    for _ in range(3):
        budget = {f"{side}{i}": F(1) for side in ("l", "r") for i in range(4)}
        for _ in range(50):
            weight = generator.choice(weights)
            left, right = f"l{generator.randrange(4)}", f"r{generator.randrange(4)}"
            if min(budget[left], budget[right]) >= weight:
                edges.append(Edge(len(edges), left, right, weight))
                budget[left] -= weight
                budget[right] -= weight
    generator.shuffle(edges)
    return edges


def fixture(weights, colours=2):
    bins = [[i] for i in range(3)]
    return dict(schema="weighted-clos-n3-v1", global_colours=colours,
                left_vertices=["l"], right_vertices=["r"], local_three_bins={"l": bins, "r": bins},
                edges=[dict(id=i, left="l", right="r", weight=weight)
                       for i, weight in enumerate(weights)])


class VerifierTests(unittest.TestCase):
    def test_calibration_and_cli(self):
        self.assertFalse(two_packable([F(3, 5)] * 3))
        witness = fixture(["3/5"] * 3)
        with tempfile.TemporaryDirectory() as scratch:
            path = Path(scratch) / "instance.json"
            path.write_text(json.dumps({"witness": witness}))
            command = [sys.executable, str(Path(__file__).with_name("verify_n3.py")), str(path)]
            for options, code, verdict in [
                ([], 1, False),
                (["--allow-synthetic-colours"], 0, True),
                (["--allow-synthetic-colours", "--max-nodes", "1"], 2, None),
            ]:
                with self.subTest(options=options):
                    result = subprocess.run(command + options, capture_output=True, text=True)
                    self.assertEqual(result.returncode, code)
                    self.assertIs(json.loads(result.stdout)["valid_counterexample"], verdict)
        self.assertFalse(verify(fixture(["3/5"] * 3, 5))["valid_counterexample"])
        edges = [Edge(i, "l", "r", F(1)) for i in range(6)]
        self.assertFalse(find_colouring(edges, 5)[0])
        overloaded = fixture([1]*6, 5)
        overloaded["local_three_bins"] = {v: [[0, 1], [2, 3], [4, 5]] for v in ("l", "r")}
        with self.assertRaisesRegex(ValueError, "overload"):
            verify(overloaded)

    def test_equality_and_relabelling(self):
        witness = fixture(["3/5"]*3 + ["2/5"]*3)
        witness["local_three_bins"] = {v: [[0, 3], [1, 4], [2, 5]] for v in ("l", "r")}
        witness["vertices_not_two_bin_packable"] = ["l", "r"]
        self.assertTrue(verify(witness, True)["valid_counterexample"])
        relabelled = deepcopy(witness)
        relabelled.update(left_vertices=["left"], right_vertices=["right"],
                          vertices_not_two_bin_packable=["right", "left"])
        relabelled["local_three_bins"] = {
            v: [[str(i) for i in group] for group in witness["local_three_bins"]["l"]]
            for v in ("right", "left")
        }
        relabelled["edges"] = [dict(e, id=str(e["id"]), left="left", right="right")
                               for e in reversed(witness["edges"])]
        self.assertTrue(verify(relabelled, True)["valid_counterexample"])

    def test_invalid_witnesses(self):
        for field, value, error in [
            ("left_vertices", ["l", "isolated"], "isolated vertex"),
            ("local_three_bins", {"l": [[0], [0], [2]], "r": [[0], [1], [2]]}, "exactly once"),
            ("vertices_not_two_bin_packable", ["l"], "disagrees"),
            ("left_vertices", ["r"], "disjoint"),
        ]:
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, error):
                verify(dict(fixture(["3/5"]*3), **{field: value}), True)
        for weight in (0.6, True, "0/1", "1/0", "4/3"):
            with self.subTest(weight=weight), self.assertRaises((ValueError, ZeroDivisionError)):
                verify(fixture([weight, "3/5", "3/5"]), True)
        witness = fixture(["3/5"]*3)
        witness["edges"][1]["id"] = 0
        with self.assertRaisesRegex(ValueError, "duplicate edge"):
            verify(witness, True)


class ConstructionTests(unittest.TestCase):
    def test_two_weight_regimes(self):
        generator = random.Random(42)
        for a, b in [(F(1), F(1, 2)), (F(3, 4), F(1, 5)), (F(3, 5), F(1, 3)),
                     (F(3, 5), F(1, 5)), (F(7, 10), F(1, 2)), (F(1), F(1, 7))]:
            with self.subTest(a=a, b=b):
                for _ in range(20):
                    edges = random_packed((a, b), generator)
                    self.assertTrue(loads_fit(edges, mixed_colouring(edges, a, b)[0]))
        a, b = F(3, 4), F(1, 5)
        edges = [Edge(i, "centre", f"r{i // 3}", b) for i in range(15)]
        edges.extend(Edge(15+i, f"heavy{i}", f"r{i // 3}", a) for i in range(15))
        colours, peeled = mixed_colouring(edges, a, b)
        self.assertEqual(peeled, 2)
        self.assertTrue(loads_fit(edges, colours))
        self.assertEqual(mixed_colouring([], a, b), ([], 0))

    def test_block_five_alphabets(self):
        generator = random.Random(20261209)
        self.assertTrue(controls()["passed"])
        for name in ("A1", "A2", "A3", "A4", "A5"):
            weights = alphabet(CONTROLS[name])
            for _ in range(20):
                edges = random_packed(weights, generator)
                self.assertTrue(loads_fit(edges, block_five(edges)))


class DifferentialTests(unittest.TestCase):
    def test_three_colourability_implementations(self):
        generator = random.Random(27)
        for name in ("F1", "F2"):
            weights = alphabet(CONTROLS[name])
            for edge_count in range(1, 7):
                cases = [[Edge(i, f"l{generator.randrange(2)}", f"r{generator.randrange(3)}",
                               generator.choice(weights)) for i in range(edge_count)] for _ in range(4)]
                cases.append([Edge(i, "l", "r", weights[0]) for i in range(edge_count)])
                for edges in cases:
                    for count in (2, 5):
                        naive = any(loads_fit(edges, a)
                                    for a in product(range(count), repeat=edge_count))
                        self.assertEqual(smt_colourable(edges, count), naive)
                        self.assertEqual(find_colouring(edges, count)[0], naive)

    def test_master_and_block_truth_tables(self):
        config = SearchConfig(5, 27, 5000, 10, 10000, 0)
        for topology in (parse_matrix("2,1,1;0,1,1"), parse_matrix("2,2,2")):
            weights = alphabet(CONTROLS["F1"])
            rates, capacity = integer_rates(weights)
            incidents = [topology.incident_edges(s, v) for s, v in vertices(topology)]
            for require_s in (False, True):
                search = AlphabetSearch(topology, config, weights, require_s)
                colouring = tuple(i % 2 for i in range(topology.edge_count))
                block = search.block_clause(colouring)
                blocks = [block, search.block_clause(tuple(1-c for c in colouring))]
                cache = {}
                for vector in product(range(len(weights)), repeat=topology.edge_count):
                    if any(vector[a.edge_id] > vector[b.edge_id]
                           for a, b in zip(topology.edges, topology.edges[1:])
                           if (a.left, a.right) == (b.left, b.right)):
                        continue
                    local = [tuple(sorted(vector[i] for i in incident)) for incident in incidents]
                    for profile in local:
                        if profile not in cache:
                            rates_here = [weights[i] for i in profile]
                            cache[profile] = (naive_pack(rates_here, 2), naive_pack(rates_here, 3))
                    expected = all(cache[p][1] for p in local) and any(not cache[p][0] for p in local)
                    if require_s:
                        expected &= any(sum(rates[i] for i in p[::5]) > capacity for p in local)
                    assignments = [(index, z3.IntVal(value)) for index, value in zip(search.indices, vector)]
                    edges = [Edge(e.edge_id, f"l{e.left}", f"r{e.right}", weights[vector[e.edge_id]])
                             for e in topology.edges]
                    for clause in blocks:
                        self.assertEqual(z3.is_true(z3.simplify(z3.substitute(clause, *assignments))),
                                         not loads_fit(edges, colouring))
                    search.master.push()
                    search.master.add(*(a == b for a, b in assignments))
                    self.assertEqual(search.master.check(), z3.sat if expected else z3.unsat)
                    search.master.pop()


if __name__ == "__main__":
    unittest.main()
