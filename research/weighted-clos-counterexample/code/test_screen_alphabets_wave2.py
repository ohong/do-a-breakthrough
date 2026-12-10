"""Replay Wave 2 certificates and exercise both constructive reductions."""

from collections import Counter, defaultdict
from fractions import Fraction as F
from itertools import combinations, combinations_with_replacement, product
import json
from math import gcd, lcm
from pathlib import Path
from random import Random
import subprocess
import sys
import unittest
from unittest.mock import patch

from screen_alphabets import expand_profile, packings, rescreen_families, scan, three_bin_profiles
from test_weighted_clos_n3 import incidence, konig
from verify_n3 import Edge

ROOT = Path(__file__).resolve().parents[1]
WAVE1 = ROOT / "results/2026-12-09-three-weight-cegar/alphabet-scan.json"
CATALOG = ROOT / "results/2026-12-09-wave2-screening"


def bin_vectors(raw):
    weights = tuple(map(F, raw))
    return {
        counts for counts in product(*(range(1 + 1 // w) for w in weights))
        if sum(w * c for w, c in zip(weights, counts)) <= 1
    }


def local_profiles(bins):
    return {tuple(map(sum, zip(a, b, c)))
            for a, b, c in combinations_with_replacement(bins, 3)}


def independent_four_rate_scan():
    outcomes = Counter()
    survivor_families = set()
    for capacity in range(4, 13):
        for rates in combinations(range(capacity, 0, -1), 4):
            if gcd(capacity, *rates) != 1 or not 2 * rates[0] > capacity >= 2 * rates[-1]:
                continue
            bins, maximal = set(), []
            for counts in product(*(range(capacity // r + 1) for r in rates)):
                load = sum(r * n for r, n in zip(rates, counts))
                if load <= capacity:
                    bins.add(counts)
                    if load + rates[-1] > capacity:
                        maximal.append(counts)
            # Extending each bin to a maximal bin cannot decrease a block maximum.
            block = True
            for counts in local_profiles(maximal):
                edges = [r for r, n in zip(rates, counts) for _ in range(n)]
                if sum(edges[::5]) > capacity:
                    block = False
                    break
            light = [r for r in rates if 2 * r <= capacity]
            divisible = all(a % b == 0 for a, b in zip(light, light[1:]))
            outcomes[block, divisible] += 1
            if not block and not divisible:
                survivor_families.add(frozenset(bins))
    return outcomes, len(survivor_families)


def independent_saturated(edges, target, capacity):
    remaining = list(edges)
    remaining.remove(target)
    states = {(0,) * 5}
    for weight in remaining:
        next_states = states.copy()
        for state in states:
            for i, load in enumerate(state):
                # In descending order a colour's first edge can serve as its anchor.
                if load + weight <= capacity and (load > 0 or weight >= target):
                    next_states.add(tuple(sorted(state[:i] + (load + weight,) + state[i + 1:])))
        states = next_states
    return max(sum(load + target > capacity for load in state) for state in states if state[0] > 0)


def replay_split(test, raw, certificate):
    weights = tuple(map(F, raw))
    capacity = lcm(*(w.denominator for w in weights))
    rates = certificate["rates"]
    test.assertTrue(rates and all(type(r) is int and 0 < r <= capacity for r in rates)
                    and all(a > b for a, b in zip(rates, rates[1:])),
                    "certificate rates must be strictly descending positive integers")
    test.assertEqual(certificate["capacity"], capacity)
    test.assertEqual(rates, [int(w * capacity) for w in weights])
    intact = {}
    for counts in local_profiles(bin_vectors(raw)):
        edges = tuple(w for w, count in zip(weights, counts) for _ in range(count))
        if sum(edges[::4]) > 1:
            intact[counts] = edges

    test.assertEqual(certificate["intact_profiles"],
                     [list(p) for p in sorted(intact) if sum(p) >= 6])
    bounds = {}
    for weight in weights:
        possible = [edges for edges in intact.values()
                    if weight in edges and sum(edge >= weight for edge in edges) >= 6]
        if not possible:
            continue
        blocked = max(independent_saturated(tuple(int(w * capacity) for w in edges),
                                            int(weight * capacity), capacity)
                      for edges in possible)
        minimum = 1 - weight + F(1, capacity)
        opposite = max(3, max((sum(edges) - weight) // minimum for edges in intact.values()))
        bounds[str(int(weight * capacity))] = {"saturated": blocked, "opposite": opposite}
    test.assertEqual(certificate["bounds"], bounds)
    test.assertEqual(certificate["possible_rejected_weights"], list(map(int, bounds)))
    test.assertIs(certificate["certified"],
                  all(sum(pair.values()) <= 4 for pair in bounds.values()))


def two_row_colour(edges, rows):
    totals = []
    for bins in rows:
        columns = []
        for edge_ids in bins:
            by_column = defaultdict(F)
            for i in edge_ids:
                by_column[edges[i].right] += edges[i].weight
            columns.append(by_column)
        totals.append(columns)

    n = len(rows[0])
    for base in range(2):
        for k, candidate in enumerate(totals[1 - base]):
            compatible = {
                v: next((i for i, a in enumerate(totals[base]) if a[v] + w <= 1), None)
                for v, w in candidate.items()
            }
            if None in compatible.values():
                continue
            colours = {edge: i for i, bucket in enumerate(rows[base]) for edge in bucket}
            for i, bucket in enumerate(rows[1 - base]):
                for edge in bucket:
                    colours[edge] = (compatible[edges[edge].right] if i == k
                                     else n + i - (i > k))
            return colours
    raise AssertionError("no absorbable bin")


def split_colour(edges):
    copies, split = {}, set()
    for vertex, ids in incidence(edges).items():
        ordered = sorted(ids, key=lambda i: -edges[i].weight)
        blockable = sum(edges[i].weight for i in ordered[::4]) <= 1
        for rank, i in enumerate(ordered):
            copy = (vertex, rank // 4 if blockable else 0)
            copies[vertex, i] = copy
            if blockable:
                split.add(copy)
    graph = [Edge(i, copies[edge.left, i], copies[edge.right, i], edge.weight)
             for i, edge in enumerate(edges)]
    degree = defaultdict(int)
    accepted, rejected = [], []
    for i in sorted(range(len(graph)), key=lambda j: -graph[j].weight):
        u, v = graph[i].left, graph[i].right
        if degree[u] < 5 and degree[v] < 5:
            accepted.append(i)
            degree[u] += 1
            degree[v] += 1
        else:
            rejected.append(i)
    assignment = konig(graph, accepted, 5)
    loads = defaultdict(F)
    for i in accepted:
        edge = graph[i]
        for v in (edge.left, edge.right):
            loads[v, assignment[i]] += edge.weight
    for i in rejected:
        edge = graph[i]
        endpoints = (edge.left, edge.right)
        colour = next(c for c in range(5) if all(
            (not loads[v, c] if v in split else loads[v, c] + edge.weight <= 1)
            for v in endpoints))
        assignment[i] = colour
        for v in endpoints:
            loads[v, colour] += edge.weight
    return assignment, len(rejected)


def packed_graph(rng, left_count, right_count, n, weights):
    loads, ids = defaultdict(F), defaultdict(list)
    edges = []
    for _ in range(120):
        u, v = ("L", rng.randrange(left_count)), ("R", rng.randrange(right_count))
        a, b = (u, rng.randrange(n)), (v, rng.randrange(n))
        weight = rng.choice(weights)
        if loads[a] + weight <= 1 and loads[b] + weight <= 1:
            i = len(edges)
            edges.append(Edge(i, u, v, weight))
            for slot in (a, b):
                loads[slot] += weight
                ids[slot].append(i)
    return edges, [[ids[("L", u), j] for j in range(n)] for u in range(left_count)]


class Wave2Tests(unittest.TestCase):
    def assert_colouring(self, edges, colours, count):
        self.assertEqual(set(colours), set(range(len(edges))))
        loads = defaultdict(F)
        for i, edge in enumerate(edges):
            self.assertIn(colours[i], range(count))
            for v in (edge.left, edge.right):
                loads[v, colours[i]] += edge.weight
        self.assertTrue(all(load <= 1 for load in loads.values()), loads)

    def test_two_row_constructive(self):
        rng = Random(114)
        for n in (2, 3, 4):
            for q in range(3, 13):
                for _ in range(8):
                    edges, rows = packed_graph(rng, 2, q, n, [F(7, 9), F(2, 9), F(1, 2), F(1, 3)])
                    self.assert_colouring(edges, two_row_colour(edges, rows), 2*n - 1)
                edges, rows = [], [[], []]
                for row, pair in enumerate(((F(2, 3), F(1, 3)), (F(3, 5), F(2, 5)))):
                    for j in range(n):
                        rows[row].append(list(range(len(edges), len(edges) + 2)))
                        for w in pair:
                            edges.append(Edge(len(edges), ("L", row), ("R", j % q), w))
                self.assert_colouring(edges, two_row_colour(edges, rows), 2*n - 1)

        examples = [
            # Each B bin fails in a different column, so an A bin must be absorbed.
            ([(0, 0, "1/2"), (0, 1, "1/2"), (0, 0, "1/2"), (0, 1, "1/2"),
              (1, 0, "3/5"), (1, 1, "3/5")], [[[0, 1], [2, 3]], [[4], [5]]]),
            # The absorbed B bin needs different colours in its two columns.
            ([(0, 0, "3/4"), (0, 1, "3/4"), (1, 0, "1/2"), (1, 1, "1/2"),
              (1, 2, "1")], [[[0], [1]], [[2, 3], [4]]]),
            # Empty bin and equality at column capacity.
            ([(0, 0, "1"), (1, 0, "1/2"), (1, 0, "1/2")],
             [[[0], []], [[1], [2]]]),
        ]
        for raw, rows in examples:
            edges = [Edge(i, ("L", u), ("R", v), F(w))
                     for i, (u, v, w) in enumerate(raw)]
            self.assert_colouring(edges, two_row_colour(edges, rows), 3)

    def test_split_constructive(self):
        rng = Random(662)
        for raw in ("3/4,7/12,1/2,1/3", "3/4,1/2,1/3", "1,4/11,3/11"):
            weights = tuple(map(F, raw.split(",")))
            for _ in range(48):
                graph, _ = packed_graph(rng, 5, 5, 3, weights)
                assignment, _ = split_colour(graph)
                self.assert_colouring(graph, assignment, 5)
            for degree in (6, 7):
                rates = [weights[0]] + [weights[-1]] * (degree - 1)
                graph = [Edge(i, ("L", 0), ("R", i % 3), w) for i, w in enumerate(rates)]
                assignment, rejected = split_colour(graph)
                self.assertEqual(rejected, degree - 5)
                self.assert_colouring(graph, assignment, 5)

    def test_wave1_regression(self):
        self.assertEqual(json.loads(json.dumps(scan(16))), json.loads(WAVE1.read_text()))

    def test_replay_rejects_unsorted_forgery(self):
        certificate = {
            "capacity": 15,
            "rates": [11, 4, 5],
            "intact_profiles": [
                [1, 0, 5], [1, 0, 6], [1, 1, 4], [1, 1, 5], [1, 1, 6],
                [1, 2, 3], [1, 2, 4], [1, 2, 5], [1, 3, 2], [1, 3, 3], [1, 3, 4],
                [2, 1, 3], [2, 2, 2], [2, 2, 3],
            ],
            "bounds": {"4": {"saturated": 1, "opposite": 3},
                       "5": {"saturated": 1, "opposite": 3}},
            "possible_rejected_weights": [4, 5],
            "certified": True,
        }
        with self.assertRaisesRegex(AssertionError, "strictly descending positive integers"):
            replay_split(self, ("11/15", "4/15", "5/15"), certificate)

    def test_rescreen_rejects_invalid_families(self):
        bins = sorted(bin_vectors(("1", "1/2", "1/4")))
        for members in ([], [["13/16", "7/16", "3/16"]],
                        [["1", "1/2", "1/4"], ["13/16", "7/16", "3/16"]]):
            with self.subTest(members=members), self.assertRaises(ValueError):
                rescreen_families({"survivor_families": [{"one_bin": bins, "alphabets": members}]})

    def test_direct_call_helpers(self):
        bins = ((0, 0), (1, 0), (0, 1))
        self.assertEqual(three_bin_profiles(iter(bins)), three_bin_profiles(bins))
        with self.assertRaisesRegex(ValueError, "same length"):
            expand_profile((1, 2), (4,))
        for size in (0, 1, 2.0, True):
            with self.subTest(size=size), self.assertRaises(ValueError):
                scan(4, size=size)
        self.assertEqual(scan(2, size=2)["alphabets"], 1)
        with patch("screen_alphabets.time.monotonic", side_effect=[0, 2]):
            with self.assertRaises(TimeoutError):
                packings(iter(()), 3, deadline=1)

    def test_wave2_controls_and_named_certificates(self):
        raw = subprocess.check_output([sys.executable, ROOT / "code/screen_alphabets.py",
                                       "--mode", "wave2-controls"])
        controls = json.loads(raw)
        self.assertIs(controls["passed"], True)
        targets = json.loads((CATALOG / "four-weight-targets.json").read_text())
        self.assertEqual(controls["targets"], targets["targets"])
        for name, report in targets["targets"].items():
            with self.subTest(name=name):
                weights = report["screen"]["alphabet"]
                replay_split(self, weights, report["split"])
                bins = bin_vectors(weights)
                representative = report["divisible_equivalent"]
                if representative is not None:
                    self.assert_divisible_equivalent(representative, bins)
                rates = tuple(map(F, weights))
                violating_degrees = []
                for counts in local_profiles(bins):
                    expanded = [w for w, c in zip(rates, counts) for _ in range(c)]
                    if sum(expanded[::5]) > 1:
                        violating_degrees.append(len(expanded))
                self.assertEqual(report["screen"]["min_violation_degree"],
                                 min(violating_degrees, default=None))
        self.assertEqual(json.loads(json.dumps(scan(12, size=4))), targets["bounded_scan"])

    def test_independent_four_rate_summary(self):
        outcomes, families = independent_four_rate_scan()
        self.assertEqual(outcomes, {(True, False): 122, (False, True): 554,
                                    (True, True): 142, (False, False): 378})
        self.assertEqual(sum(outcomes.values()), 1196)
        self.assertEqual(families, 217)
        bounded = json.loads((CATALOG / "four-weight-targets.json").read_text())["bounded_scan"]
        self.assertEqual(bounded["alphabets"], sum(outcomes.values()))
        self.assertEqual(bounded["counts"], {
            "ELIMINATED_BLOCK5": outcomes[True, False],
            "ELIMINATED_DIVISIBLE_LIGHT": outcomes[False, True],
            "ELIMINATED_BOTH": outcomes[True, True],
            "SURVIVES": outcomes[False, False],
        })
        self.assertEqual(len(bounded["survivor_families"]), families)

    def assert_divisible_equivalent(self, representative, bins):
        self.assertEqual(bin_vectors(representative), bins)
        light = [w for w in map(F, representative) if w <= F(1, 2)]
        self.assertTrue(all((a / b).denominator == 1 for a, b in zip(light, light[1:])))
        self.assertLessEqual(lcm(*(F(w).denominator for w in representative)), 16)

    def test_rescreen_certificates(self):
        catalog = json.loads((CATALOG / "wave1-families-rescreen.json").read_text())
        wave1 = json.loads(WAVE1.read_text())
        original = wave1["survivor_families"]
        self.assertEqual(json.loads(json.dumps(rescreen_families(wave1))), catalog)
        self.assertEqual(expand_profile(iter((1, 2)), iter((3, 2))), (3, 2, 2))
        self.assertEqual(len(original), 88)
        self.assertEqual(len(catalog["families"]), len(original))
        counts = defaultdict(lambda: {"families": 0, "alphabets": 0})
        eliminated = {}
        for entry, family in zip(catalog["families"], original, strict=True):
            self.assertEqual(family, {key: entry[key] for key in family})
            bins = set(map(tuple, entry["one_bin"]))
            for member in entry["alphabets"]:
                self.assertEqual(bin_vectors(member), bins)
            method = entry["method"]
            counts[method]["families"] += 1
            counts[method]["alphabets"] += len(entry["alphabets"])
            if method == "divisible_light":
                self.assert_divisible_equivalent(entry["representative"], bins)
            elif method == "split_greedy":
                self.assertEqual(bin_vectors(entry["representative"]), bins)
                replay_split(self, entry["representative"], entry["certificate"])
                self.assertIs(entry["certificate"]["certified"], True)
            else:
                self.assertEqual(method, "survives")
                continue
            eliminated[tuple(entry["alphabets"][0])] = (
                method, len(entry["alphabets"]), tuple(entry["representative"]),
            )
        self.assertEqual(eliminated, {
            ("1", "1/2", "1/3"): ("split_greedy", 42, ("1", "1/2", "1/3")),
            ("1", "4/11", "3/11"): ("split_greedy", 7, ("1", "4/11", "3/11")),
            ("1", "1/3", "4/15"): ("split_greedy", 4, ("1", "1/3", "4/15")),
            ("1", "5/12", "1/4"): ("divisible_light", 10, ("1", "1/2", "1/4")),
        })
        self.assertEqual(dict(counts), {
            "split_greedy": {"families": 3, "alphabets": 53},
            "divisible_light": {"families": 1, "alphabets": 10},
            "survives": {"families": 84, "alphabets": 195},
        })
        self.assertEqual(dict(counts), catalog["counts"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
