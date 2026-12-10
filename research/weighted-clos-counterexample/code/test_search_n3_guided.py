from argparse import Namespace
import hashlib
import json
from fractions import Fraction
from pathlib import Path
import random
import subprocess
import sys
import time
import unittest

from search_n3 import SearchConfig
from search_n3_guided import Profiles, guided_arm, incidents, parse_matrix, proper, propose
from search_n3_guided import reinsertion_slack
from verify_n3 import two_packable


SCRIPT = Path(__file__).with_name("search_n3_guided.py")
EVIDENCE = SCRIPT.parent.parent / "results" / "2026-12-09-wave2-denom15"


def run(*args, timeout=3):
    process = subprocess.run([sys.executable, str(SCRIPT), *args],
                             capture_output=True, text=True, timeout=timeout)
    if process.returncode:
        raise AssertionError(process.stdout + process.stderr)
    return json.loads(process.stdout)


class GuidedSearchTests(unittest.TestCase):
    def test_reinsertion_uses_both_endpoints(self):
        topology = parse_matrix("2,2;2,0")
        phi = (-1, 0, 1, 2, 3, 4)
        for omitted_rate, expected in ((7, 0), (8, -1), (4, 3)):
            weights = tuple(Fraction(rate, 15) for rate in (omitted_rate, 8, 9, 9, 9, 9))
            score, extension = reinsertion_slack(topology, weights, 0, phi)
            self.assertIs(type(score), Fraction)
            self.assertEqual(score, Fraction(expected, 15))
            if expected >= 0:
                self.assertEqual(extension, (0, *phi[1:]))
                self.assertTrue(proper(topology, weights, extension))
            else:
                self.assertIsNone(extension)
                self.assertFalse(any(proper(topology, weights, (c, *phi[1:])) for c in range(5)))

    def test_moves_preserve_exact_constraints(self):
        topology = parse_matrix("2,2,2;1,1,1;1,1,1")
        incident = incidents(topology)
        for name in ("D15_3", "D15_4"):
            profile = Profiles(name, time.monotonic() + 1)
            rates = (11, 5, 5, 5, 5, 5, 4, 4, 4, 4, 4, 4)
            self.assertTrue(profile.valid(incident, rates))
            self.assertFalse(profile.valid(incident, (11,) * 12))
            self.assertFalse(profile.valid(incident, (4,) * 12))
            generator = random.Random(20261209)
            accepted = 0
            for _ in range(200):
                move = propose(rates, profile, incident, generator)
                if move is None:
                    continue
                accepted += 1
                rates = move
                candidate = profile.candidate(incident, rates)
                blocks = []
                exact = []
                offset = 0
                for edges in incident:
                    local_weights = [candidate.weights[edge] for edge in edges]
                    local_bins = candidate.local_bins[offset:offset + len(edges)]
                    offset += len(edges)
                    for bin_id in range(3):
                        load = sum(w for w, b in zip(local_weights, local_bins) if b == bin_id)
                        self.assertLessEqual(load, 1)
                    blocks.append(sum(sorted(local_weights, reverse=True)[::5]))
                    exact.append(not two_packable(local_weights))
                self.assertTrue(any(exact))
                self.assertGreater(max(blocks), 1)
            self.assertGreater(accepted, 0)

    def test_comparison_is_matched_and_deterministic(self):
        topology = parse_matrix("1,1,4;0,0,1;0,0,1")
        initial = (11, 5, 5, 5, 5, 5, 4, 4)
        args = Namespace(seed=20261209, max_proposals=20, colouring_samples=4)
        config = SearchConfig(5, args.seed, 250, 1, 10, 0)
        profile = Profiles("D15_4", time.monotonic() + 1)

        def comparison():
            arms = []
            for guided in (True, False):
                arm = guided_arm(topology, profile, initial, 0, guided,
                                 args, config, time.monotonic() + 1)
                self.assertEqual(arm["proposals"], 20)
                self.assertGreater(arm["distinct_candidates"], 0)
                self.assertEqual(arm["stop_reason"], "proposal limit")
                del arm["elapsed_seconds"]
                arms.append(arm)
            return arms

        self.assertEqual(comparison(), comparison())

    def test_controls_and_deadlines(self):
        report = run("--mode", "controls")
        self.assertTrue(report["passed"])
        self.assertTrue(report["slack_checks_passed"])
        verification = report["synthetic"]["independent_verification"]
        self.assertTrue(verification["valid_counterexample"])
        self.assertFalse(verification["production_target"])
        for mode in ("matched-cegar", "guided-compare"):
            report = run("--mode", mode, "--total-seconds", "0.001", timeout=1)
            self.assertEqual(report["status"], "UNKNOWN")
            self.assertTrue(report["stop_reason"])
            self.assertLess(report["elapsed_seconds"], 0.06)

    def test_experiment_checksums(self):
        entries = [line.split() for line in (EVIDENCE / "manifest.sha256").read_text().splitlines()]
        names = {"matched-cegar-d15.json", "guided-compare-d15.json", "g1-probe.json", "manifest.md"}
        self.assertEqual(len(entries), len(names))
        self.assertEqual({name for _, name in entries}, names)
        for expected, name in entries:
            self.assertEqual(hashlib.sha256((EVIDENCE / name).read_bytes()).hexdigest(), expected)


if __name__ == "__main__":
    unittest.main()
