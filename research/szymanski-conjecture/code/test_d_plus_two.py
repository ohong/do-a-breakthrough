"""Deterministic theorem-construction and standalone-audit regressions."""

import json
import tempfile
import unittest
from collections import Counter
from pathlib import Path

import audit_d_plus_two as audit
import single_d_plus_two as builder


RESULTS = Path(__file__).resolve().parents[1] / "results/2026-12-09-d-plus-two"


class ConstructionTests(unittest.TestCase):
    def test_avoiding_family_all_layer_cases(self):
        for distance in range(2, 6):
            target = (1 << distance) - 1
            for w in range(64):
                if w in (0, target) or audit.adjacent(0, w) or audit.adjacent(target, w):
                    continue
                with self.subTest(distance=distance, vertex=w):
                    paths = builder.avoiding_family(6, 0, target, w)
                    self.assertEqual(len(paths), 6)
                    seen = set()
                    for path in paths:
                        self.assertEqual((path[0], path[-1]), (0, target))
                        self.assertLessEqual(len(path) - 1, 7)
                        self.assertEqual(len(path), len(set(path)))
                        self.assertNotIn(w, path)
                        self.assertTrue(all(audit.adjacent(u, v) for u, v in zip(path, path[1:])))
                        self.assertTrue(seen.isdisjoint(path[1:-1]))
                        seen.update(path[1:-1])

    def test_tour_uses_both_orientations_and_deletes_cycles(self):
        order = (2, 4, 6, 0, 1)
        for rotation in builder.rotations(order):
            walks = builder.q3_rotation(rotation)
            if walks is not None:
                arcs = [(u, v) for path in walks for u, v in zip(path, path[1:])]
                self.assertEqual(len(arcs), len(set(arcs)))
                self.assertEqual(set(arcs), {(v, u) for u, v in arcs})
                audit.verify_route(3, builder.certificate(3, order, walks))
        walk = [0, 1, 3, 2, 0, 2, 6]
        path = builder.simplify(walk)
        self.assertEqual(path, [0, 2, 6])
        self.assertTrue(set(zip(path, path[1:])) <= set(zip(walk, walk[1:])))

    def test_fixed_pair_and_q2_q3_bases(self):
        order = (2, 4, 6, 0, 1)
        self.assertIsNone(builder.q3_rotation(order))
        audit.verify_route(3, builder.construct(3, order))
        audit.check_population(2, builder.q2_certificates())
        q3 = json.loads((RESULTS / "base-q3.json").read_text())
        witnesses = {record["successful_rotations"]: record for record in q3}
        self.assertEqual(set(witnesses), {3, 4, 5})
        for count, record in witnesses.items():
            rotations = builder.rotations(tuple(record["cycle"]))
            self.assertEqual(sum(builder.q3_rotation(cycle) is not None for cycle in rotations),
                             count)

    def test_q4_base_populations_and_flows(self):
        paths = list(builder.induced_paths(4, 0, 5))
        self.assertEqual(Counter(len(path) - 1 for path in paths),
                         {1: 4, 2: 12, 3: 24, 4: 48, 5: 72})
        representatives = {len(path): path for path in paths}
        for path in representatives.values():
            outside = sorted(set(range(16)) - set(path))
            graph = builder.residual_graph(4, path)
            self.assertEqual(builder.augment(graph, outside[0], outside[-1], 4)[0], 4)

    def test_constructive_stress(self):
        for d in (4, 5, 6):
            saved = json.loads((RESULTS / "stress.json").read_text())[str(d)]
            for records in saved.values():
                cycle = tuple(records[0]["cycle"])
                audit.verify_route(d, builder.construct(d, cycle))



class AuditRejectionTests(unittest.TestCase):
    def test_invalid_routes(self):
        record = {"cycle": [0, 1, 3, 2], "paths": [[0, 1], [1, 3], [2, 0], [3, 2]]}
        bad_paths = [
            (0, [0, 3], "wrong endpoints"),
            (0, [0, 3, 1], "non-cube arc"),
            (0, [0, 2, 0, 1], "repeated vertex"),
        ]
        for source, path, error in bad_paths:
            with self.subTest(error=error):
                paths = record["paths"].copy()
                paths[source] = path
                with self.assertRaisesRegex(ValueError, error):
                    audit.verify_route(2, {**record, "paths": paths})
        with self.assertRaisesRegex(ValueError, "reused directed arc"):
            audit.verify_route(2, {**record, "paths": [[0, 2, 3, 1], [1, 0, 2, 3],
                                                     [2, 0], [3, 2]]})
        record = json.loads((RESULTS / "base-q3.json").read_text())[0]
        fixed = next(u for u in range(8) if u not in record["cycle"])
        record["paths"][fixed] = [fixed, fixed ^ 1, fixed]
        with self.assertRaisesRegex(ValueError, "repeated vertex"):
            audit.verify_route(3, record)

    def test_populations_and_obstruction(self):
        records = builder.q2_certificates()
        with self.assertRaisesRegex(ValueError, "incomplete"):
            audit.check_population(2, records[:-1])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            audit.check_population(2, records + records[:1])
        obstruction = json.loads((RESULTS / "fixed-pair-q3.json").read_text())
        with self.assertRaisesRegex(ValueError, "obstruction cut"):
            audit.check_obstruction({**obstruction, "crossing": []})

    def test_checksum_rejects_corruption_and_duplicate_entry(self):
        with tempfile.TemporaryDirectory() as directory:
            copy = Path(directory)
            for name in (*audit.FILES, "manifest.sha256"):
                (copy / name).write_bytes((RESULTS / name).read_bytes())
            audit.verify_checksums(copy)
            manifest = copy / "manifest.sha256"
            original = manifest.read_text()
            manifest.write_text(original + original.splitlines()[0] + "\n")
            with self.assertRaisesRegex(ValueError, "unexpected checksum entry"):
                audit.verify_checksums(copy)
            manifest.write_text(original)
            (copy / "base-q2.json").write_text("[]")
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                audit.verify_checksums(copy)


if __name__ == "__main__":
    unittest.main()
