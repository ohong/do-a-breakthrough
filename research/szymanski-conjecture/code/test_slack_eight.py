"""Replay the skew product and reject corrupted slack-eight certificates."""

from copy import deepcopy
import json
from pathlib import Path
import unittest

from audit_slack_eight import audit, check_paths, reconstruct
from slack_eight import orbit_representatives
from slack_six import conjugate, cube_automorphisms, total_displacement


RESULTS = Path(__file__).resolve().parent.parent / "results" / "2026-12-09-slack-eight"


def lift_paths(payload, dimension, active_dimension, tau):
    local_order = 1 << active_dimension
    local_mask = local_order - 1
    records = {tuple(record["tau"]): record["paths"] for record in payload["orbits"]
               if record["dimension"] == active_dimension}
    symmetries = tuple(cube_automorphisms(active_dimension))
    paths = []
    for offset in range(0, len(tau), local_order):
        fiber = tuple(target - offset for target in tau[offset:offset + local_order])
        for transform in symmetries:
            rep = conjugate(fiber, transform)
            if rep in records:
                break
        else:
            raise ValueError("fiber orbit is missing")
        inverse = sorted(range(local_order), key=transform.__getitem__)
        for source in range(local_order):
            witness = records[rep][transform[source]]
            path = [offset | inverse[vertex] for vertex in witness]
            for bit in range(active_dimension, dimension):
                path.append(path[-1] ^ (1 << bit))
            paths.append(path)
            if path[-1] & local_mask != local_mask ^ fiber[source]:
                raise ValueError("fiber transport reached the wrong local target")
    return paths


class SlackEightTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payload = json.loads((RESULTS / "orbits-and-certificates.json").read_text())

    def test_small_burnside_counts_match_both_direct_enumerations(self):
        for dimension, expected in enumerate((2, 8, 135), 1):
            with self.subTest(dimension=dimension):
                reps, _, counts, fixed_sum = reconstruct(dimension)
                self.assertEqual(dict(orbit_representatives(dimension)), {
                    tau: size for tau, (_, size) in reps.items()
                })
                self.assertEqual(sum(counts.values()), expected)
                self.assertEqual(sum(fixed_sum.values()), expected * len(
                    tuple(cube_automorphisms(dimension))
                ))

    def test_q4_burnside_replayed_in_saved_audit(self):
        report = json.loads((RESULTS / "independent-audit.json").read_text())
        counts = report["summary"][3]["orbits_by_displacement"]
        self.assertEqual(counts, {"0": 1, "2": 1, "4": 8, "6": 50, "8": 637})
        sums = report["burnside_fixed_point_sums_by_dimension_and_displacement"]["4"]
        self.assertEqual(sums, {cost: 384 * count for cost, count in counts.items()})

    def test_lifts_in_q5_and_q6(self):
        for dimension in (5, 6):
            for active, swaps in (
                (3, ((0, 1), (8, 10), (16, 20), (24, 25))),
                (4, ((17, 30),)),
            ):
                with self.subTest(dimension=dimension, swaps=swaps):
                    self.check_lift(dimension, active, swaps)
        self.check_lift(6, 4, ((0, 1), (16, 18), (32, 36), (48, 56)))

    def check_lift(self, dimension, active, swaps):
        tau = list(range(1 << dimension))
        for left, right in swaps:
            tau[left], tau[right] = tau[right], tau[left]
        self.assertEqual(total_displacement(tau), 8)
        sigma = [(len(tau) - 1) ^ target for target in tau]
        paths = lift_paths(self.payload, dimension, active, tau)
        self.assertEqual(check_paths(dimension, sigma, paths, shortest_only=True),
                         dimension * len(tau) - 8)

    def test_missing_orbit(self):
        corrupt = deepcopy(self.payload)
        del corrupt["orbits"][0]
        with self.assertRaisesRegex(ValueError, "missing, duplicate, or noncanonical orbit"):
            audit(corrupt)

    def test_wrong_sigma(self):
        corrupt = deepcopy(self.payload)
        corrupt["orbits"][0]["sigma"].reverse()
        with self.assertRaisesRegex(ValueError, "A_p composed with tau mismatch"):
            audit(corrupt)

    def test_wrong_endpoint(self):
        corrupt = deepcopy(self.payload)
        corrupt["orbits"][0]["paths"][0] = [0]
        with self.assertRaisesRegex(ValueError, "wrong endpoint"):
            audit(corrupt)

    def test_directed_arc_collision(self):
        with self.assertRaisesRegex(ValueError, "directed arc collision"):
            check_paths(2, [3, 2, 1, 0], [[0, 2, 3], [1, 0, 2], [2, 3, 1], [3, 2, 0]],
                        shortest_only=True)

    def test_nonshortest_path_allowed_only_in_ordinary_mode(self):
        sigma = [1, 0, 2, 3]
        paths = [[0, 2, 3, 1], [1, 0], [2], [3]]
        self.assertEqual(check_paths(2, sigma, paths, shortest_only=False), 4)
        with self.assertRaisesRegex(ValueError, "path is not shortest"):
            check_paths(2, sigma, paths, shortest_only=True)


if __name__ == "__main__":
    unittest.main()
