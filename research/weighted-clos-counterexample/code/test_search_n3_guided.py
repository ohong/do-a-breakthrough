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
from unittest.mock import Mock, patch

from search_n3 import SearchConfig
from search_n3_guided import Profiles, anchored_seeds, guided_arm, incidents, parse_matrix, proper, propose
from search_n3_guided import check_candidate, experiment, reinsertion_slack, sample_colourings
from verify_n3 import two_packable


SCRIPT = Path(__file__).with_name("search_n3_guided.py")
EVIDENCE = SCRIPT.parent.parent / "results" / "2026-12-09-wave2-denom15"


def run(*args):
    process = subprocess.run([sys.executable, str(SCRIPT), *args],
                             capture_output=True, text=True, timeout=6)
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
            self.assertFalse(profile.valid(incident, rates[:-1] + (30,)))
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
                                 args, config, 1, time.monotonic() + 2)
                self.assertEqual(arm["proposals"], 20)
                self.assertGreater(arm["distinct_candidates"], 0)
                self.assertEqual(arm["arm_stop_reason"], "exhausted")
                self.assertEqual(sum(arm["candidate_statuses"].values()), arm["distinct_candidates"])
                del arm["elapsed_seconds"]
                arms.append(arm)
            return arms

        self.assertEqual(comparison(), comparison())

    def test_expiry_counts_only_candidates_without_a_verdict(self):
        topology = parse_matrix("1,1,4;0,0,1;0,0,1")
        initial = (11, 5, 5, 5, 5, 5, 4, 4)
        args = Namespace(seed=20261209, max_proposals=2, colouring_samples=4)
        config = SearchConfig(5, args.seed, 250, 1, 10, 0)
        profile = Profiles("D15_4", time.monotonic() + 1)
        samples = sample_colourings(topology, initial, 15, 0, range(8), 4, time.monotonic() + 1)
        self.assertTrue(samples)
        for stage in ("between candidates", "during sampling", "after valid extension"):
            with self.subTest(stage=stage):
                with (
                    patch("search_n3_guided.check_time",
                          side_effect=[None, TimeoutError("between proposals")]),
                    patch("search_n3_guided.sample_colourings", return_value=samples) as sample,
                    patch("search_n3_guided.AlphabetSearch"),
                    patch("search_n3_guided.check_candidate",
                          return_value=("HEURISTIC_COLOURABLE", "", {})) as oracle,
                ):
                    if stage == "during sampling":
                        sample.side_effect = TimeoutError("sampling expired")
                    if stage == "after valid extension":
                        oracle.side_effect = TimeoutError("oracle expired")
                    arm = guided_arm(topology, profile, initial, 0, True, args, config,
                                     1, time.monotonic() + 2)
                self.assertEqual(arm["arm_stop_reason"], "arm_time_limit")
                self.assertEqual(arm["distinct_candidates"], 1)
                expected = ("UNKNOWN" if stage == "during sampling" else "HEURISTIC_COLOURABLE")
                self.assertEqual(arm["candidate_statuses"], {expected: 1})

    def test_global_cutoff_marks_partial_pair(self):
        args = Namespace(mode="guided-compare", target="denom15", seed=20261209,
                         total_seconds=30, topology_seconds=3, solver_timeout_ms=500,
                         max_iterations=100, samples_per_shape=1)
        clock = [0]

        def interrupted(*_):
            clock[0] = 30
            return dict(arm_stop_reason="total_time_limit")

        with (patch("search_n3_guided.time.monotonic", side_effect=lambda: clock[0]),
              patch("search_n3_guided.guided_arm", side_effect=interrupted)):
            payload = experiment(args, started=0)
        first = payload["results"][0]
        self.assertTrue(first["incomplete_due_to_total_budget"])
        self.assertIn("guided", first)
        self.assertNotIn("unguided", first)

    def test_backtracking_timeout_skips_standalone_verifier(self):
        search = Mock()
        search._find_colouring.return_value = ("UNSAT", None, "")
        search._self_check_local.return_value = (True, ["L0"], "")
        search._exhaustive_colouring.return_value = (None, 123, None)
        with patch("search_n3_guided.subprocess.run") as verifier:
            status, reason, _ = check_candidate(search, object(), time.monotonic() + 1)
        self.assertEqual(status, "UNKNOWN")
        self.assertEqual(reason, "exhaustive exact checker timed out after SMT UNSAT")
        verifier.assert_not_called()

    def test_final_proposal_unknown_at_global_deadline_marks_total_time_limit(self):
        topology = parse_matrix("2,2,2;1,1,1;1,1,1")
        profiles = Profiles("D15_3", float("inf"))
        seed = next(anchored_seeds(topology, profiles, random.Random(20261209)))
        omitted = max(range(topology.edge_count), key=seed.__getitem__)
        args = Namespace(seed=20261209, max_proposals=1, colouring_samples=1)
        config = SearchConfig(5, 20261209, 1000, 1, 100, 0)
        with (patch("search_n3_guided.time.monotonic", side_effect=(10.0, 10.0, 10.1, 10.2, 13.0, 13.0)),
              patch("search_n3_guided.sample_colourings", return_value=[]),
              patch("search_n3_guided.AlphabetSearch"),
              patch("search_n3_guided.check_candidate", return_value=("UNKNOWN", "colour checker: timeout", {}))):
            arm = guided_arm(topology, profiles, seed, omitted, False, args, config, 10.0, 12.5)
        self.assertEqual(arm["arm_stop_reason"], "total_time_limit")
        self.assertEqual(sum(arm["candidate_statuses"].values()), arm["distinct_candidates"])

    def test_failed_verifier_with_empty_stdout_reports_its_exit(self):
        search = Mock()
        search._find_colouring.return_value = ("UNSAT", None, "")
        search._self_check_local.return_value = (True, ["L0"], "")
        search._exhaustive_colouring.return_value = (False, 123, None)
        search._witness.return_value = {}
        for exit_code in (1, 2):
            with self.subTest(exit_code=exit_code):
                result = subprocess.CompletedProcess([], exit_code, "", "verifier failed")
                with patch("search_n3_guided.subprocess.run", return_value=result):
                    with self.assertRaisesRegex(RuntimeError, f"exited {exit_code}: verifier failed"):
                        check_candidate(search, object(), time.monotonic() + 1)

    def test_recorded_pairs_alternate_and_have_balanced_budgets(self):
        for filename, expected in (
            ("guided-compare-d15.json", {"D15_3": 9, "D15_4": 9}),
            ("g1-probe.json", {"G1": 4}),
        ):
            payload = json.loads((EVIDENCE / filename).read_text())
            for name, pair_count in expected.items():
                pairs = [row for row in payload["results"]
                         if row["phase"] == "comparison" and row["alphabet"] == name]
                self.assertEqual(len(pairs), pair_count)
                for index, pair in enumerate(pairs):
                    order = ["guided", "unguided"] if index % 2 == 0 else ["unguided", "guided"]
                    self.assertEqual(pair["run_order"], order)
                    self.assertFalse(pair["incomplete_due_to_total_budget"])
                    guided, unguided = pair["guided"], pair["unguided"]
                    nominal = guided["nominal_seconds"]
                    self.assertEqual(nominal, unguided["nominal_seconds"])
                    for arm in (guided, unguided):
                        self.assertEqual(arm["arm_stop_reason"], "arm_time_limit")
                        self.assertAlmostEqual(arm["elapsed_seconds"], nominal, delta=0.06 * nominal)
                        self.assertEqual(sum(arm["candidate_statuses"].values()), arm["distinct_candidates"])
                        self.assertEqual(sum(arm["sampled_slack"].values()), arm["completed_scores"])
                        self.assertEqual(arm["scores_with_common_empty_colour"], arm["completed_scores"])
                    self.assertAlmostEqual(guided["elapsed_seconds"], unguided["elapsed_seconds"],
                                           delta=0.05 * nominal)

    def test_controls_and_deadlines(self):
        report = run("--mode", "controls")
        self.assertTrue(report["passed"])
        self.assertTrue(report["slack_checks_passed"])
        verification = report["synthetic"]["independent_verification"]
        self.assertTrue(verification["valid_counterexample"])
        self.assertFalse(verification["production_target"])
        for mode in ("matched-cegar", "guided-compare"):
            report = run("--mode", mode, "--total-seconds", "0.001")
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
