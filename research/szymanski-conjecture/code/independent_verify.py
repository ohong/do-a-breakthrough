#!/usr/bin/env python3
"""Independent audit helpers for saved hypercube-routing experiments.

This module deliberately does not import ``routing``.  Its certificate checker
uses only the JSON witness data and the definition of a bidirected hypercube.
The optional alternate solver uses a Boolean degree formulation (pure
cardinality constraints) instead of the original arithmetic-flow encoding.
"""

from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import os
import random
import re
from collections import Counter
from pathlib import Path
from time import monotonic
from typing import Any


def _validate_permutation(dimension: int, permutation: object) -> list[int]:
    if type(dimension) is not int or dimension < 0:
        raise ValueError("dimension must be a nonnegative integer")
    if not isinstance(permutation, list):
        raise ValueError("permutation must be a JSON list")
    order = len(permutation)
    if dimension >= order.bit_length() or order != 1 << dimension:
        raise ValueError("permutation length must be 2**dimension")
    if any(type(value) is not int for value in permutation):
        raise ValueError("permutation entries must be integers")
    if sorted(permutation) != list(range(order)):
        raise ValueError("not a permutation of the cube vertices")
    return permutation


def _distance(left: int, right: int) -> int:
    return (left ^ right).bit_count()


def _instance(record: dict[str, Any]) -> tuple[int, list[int]]:
    dimension = record.get("dimension")
    permutation = _validate_permutation(dimension, record.get("permutation"))
    if "shortest_only" in record and type(record["shortest_only"]) is not bool:
        raise ValueError("shortest_only must be a boolean")
    distance = sum(_distance(s, t) for s, t in enumerate(permutation))
    for field, expected in (
        ("total_hamming_distance", distance),
        ("directed_arc_count", dimension * len(permutation)),
    ):
        if field in record and (
            type(record[field]) is not int or record[field] != expected
        ):
            raise ValueError(f"recorded {field} is incorrect")
    return dimension, permutation


def verify_certificate(record: dict[str, Any]) -> dict[str, int]:
    """Validate a SAT record without consulting its formula or solver."""
    dimension, permutation = _instance(record)
    paths = record.get("paths")
    if not isinstance(paths, dict):
        raise ValueError("SAT record has no path map")
    order = 1 << dimension
    expected_keys = {str(source) for source in range(order)}
    if set(paths) != expected_keys:
        raise ValueError("path-map keys are not exactly the sources")

    used: dict[tuple[int, int], int] = {}
    used_count = 0
    for source, target in enumerate(permutation):
        path = paths[str(source)]
        if not isinstance(path, list) or not path:
            raise ValueError(f"source {source}: path is absent or empty")
        if any(type(vertex) is not int for vertex in path):
            raise ValueError(f"source {source}: noninteger vertex")
        if path[0] != source or path[-1] != target:
            raise ValueError(f"source {source}: wrong endpoints")
        if len(set(path)) != len(path):
            raise ValueError(f"source {source}: repeated vertex")
        if source == target and path != [source]:
            raise ValueError(f"source {source}: fixed point uses an arc")
        if record.get("shortest_only") and len(path) - 1 != _distance(source, target):
            raise ValueError(f"source {source}: not shortest")
        for tail, head in zip(path, path[1:]):
            if not (0 <= tail < order and 0 <= head < order):
                raise ValueError(f"source {source}: vertex outside cube")
            if _distance(tail, head) != 1:
                raise ValueError(f"source {source}: non-cube arc {(tail, head)}")
            if (tail, head) in used:
                raise ValueError(
                    f"directed arc {(tail, head)} shared by {used[(tail, head)]} and {source}"
                )
            used[(tail, head)] = source
            used_count += 1
    return {"sources": order, "used_directed_arcs": used_count}


def unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate JSON key {key!r}")
        obj[key] = value
    return obj


def _load_object(path: Path) -> dict[str, Any]:
    try:
        parsed = json.loads(path.read_text(), object_pairs_hook=unique_object)
    except ValueError as exc:
        raise ValueError(f"{path}: {exc}") from exc
    if not isinstance(parsed, dict):
        raise ValueError(f"{path}: JSON top level is not an object")
    return parsed


def _check_result(
    record: dict[str, Any],
    instance: dict[str, Any],
    label: str,
    *,
    allowed_without_paths: tuple[str, ...] = ("unknown", "unsat"),
) -> None:
    try:
        status = record.get("status")
        if status == "sat":
            verify_certificate(record)
        elif status in allowed_without_paths and record.get("paths") is None:
            _instance(record)
        else:
            raise ValueError(f"invalid result for status {status!r}")
        if (record["dimension"], record["permutation"]) != _instance(instance):
            raise ValueError("mismatch with saved instance")
        if "shortest_only" not in record:
            raise ValueError("missing shortest_only mode")
        if "shortest_only" in instance and record["shortest_only"] != instance["shortest_only"]:
            raise ValueError("mode differs from instance")
    except ValueError as exc:
        raise ValueError(f"{label}: {exc}") from exc


def _check_totals(summary: dict[str, Any], records: list[dict[str, Any]]) -> None:
    counts = Counter(record["status"] for record in records)
    expected = {key: counts[key] for key in ("sat", "unsat", "unknown")}
    reported = summary.get("status_counts")
    if reported != expected or any(type(n) is not int for n in reported.values()):
        raise ValueError("summary status_counts do not match the batch")
    stopped = any(
        row["status"] == "unsat" and not row["shortest_only"] for row in records
    )
    if summary.get("unrestricted_unsat_found") is not stopped:
        raise ValueError("summary unrestricted_unsat_found does not match the batch")
    completed = summary.get("completed_instances")
    planned = summary.get("planned_instances")
    if type(completed) is not int or completed != len(records):
        raise ValueError("summary completed_instances does not match the batch")
    if type(planned) is not int or planned < completed or (planned > completed and not stopped):
        raise ValueError("summary planned_instances does not match the batch")


def _check_calibration(cases: dict[str, dict[str, Any]], require_full: bool) -> None:
    actual = {
        (name, row["dimension"], tuple(row["permutation"]), row["shortest_only"])
        for name, row in cases.items()
    }
    exhaustive = {
        (f"q{d}-exhaustive-{index:02d}{suffix}", d, permutation, shortest)
        for d in (1, 2)
        for index, permutation in enumerate(itertools.permutations(range(1 << d)))
        for suffix, shortest in (("", False), ("-shortest", True))
    }
    if not require_full:
        exhaustive = {case for case in exhaustive if case[0] in cases}
    if missing := exhaustive - actual:
        raise ValueError(f"missing or incorrect exhaustive calibration: {min(missing)[0]}")
    if not require_full:
        return

    # From 2026-07-23-exact-routing/summary.json, sorted by case name within
    # each dimension. Pin only (name, dimension, permutation, shortest_only)
    # so solver outcomes, witnesses, timings and file formatting can vary.
    expected_digests = {
        3: "ac12f2448843ca00c0129c3b45255af301ad5288c6a2aa9cefd2a63987d48222",
        4: "c672446f4b3b3f64a22032ec72a94b9e1690b3f4003fd8e9cb7201866639a307",
        5: "3c52c2a212b8beeecf7ee35aaae1be8f8420b120b78238f329ee8cb83b45182b",
    }
    remaining = actual - exhaustive
    for dimension, expected in expected_digests.items():
        group = {case for case in remaining if case[1] == dimension}
        encoded = json.dumps(sorted(group), separators=(",", ":")).encode()
        if hashlib.sha256(encoded).hexdigest() != expected:
            raise ValueError(
                f"Q{dimension} calibration names, permutations or modes differ from the saved batch"
            )
        remaining -= group
    if remaining:
        raise ValueError(f"unexpected calibration case: {min(remaining)[0]}")


def audit_saved_certificates(
    results_dir: Path,
    require_shortest_witness: str | None = None,
    *,
    require_calibration_batch: bool = False,
) -> dict[str, Any]:
    summary = _load_object(results_dir / "summary.json")
    records = summary.get("records")
    if not isinstance(records, list) or not records:
        raise ValueError("summary must contain a nonempty list of records")
    cases: dict[str, dict[str, Any]] = {}
    for record in records:
        name = record.get("name") if isinstance(record, dict) else None
        if not isinstance(name, str) or not name or name in cases:
            raise ValueError(f"summary has a missing or duplicate case name: {name!r}")
        cases[name] = record

    instances = {
        path.name.removesuffix(".instance.json"): _load_object(path)
        for path in results_dir.glob("*.instance.json")
    }
    if instances.keys() != cases.keys():
        raise ValueError("saved instances do not match the cases in summary.json")
    for name, row in cases.items():
        _check_result(row, instances[name], f"summary {name}")
    _check_totals(summary, records)
    _check_calibration(cases, require_calibration_batch)

    # Retries share a primary instance but have their own outcome and no summary row.
    result_files = sorted(results_dir.glob("*.result.json"))
    outcomes: list[dict[str, Any]] = []
    missing = set(cases)
    for result_path in result_files:
        name = result_path.name.removesuffix(".result.json")
        record = _load_object(result_path)
        if name in cases:
            missing.remove(name)
            if record.get("name") != name or record.get("status") != cases[name]["status"]:
                raise ValueError(f"{result_path.name}: name or status differs from summary")
        else:
            retry = re.fullmatch(r"(.+)\.retry-\d+s", name)
            if not retry or retry[1] not in cases:
                raise ValueError(f"{result_path.name}: no matching case in summary")
            name = retry[1]
            if record.get("name", name) != name:
                raise ValueError(f"{result_path.name}: retry case name mismatch")
        _check_result(record, instances[name], result_path.name)
        if record["shortest_only"] != cases[name]["shortest_only"]:
            raise ValueError(f"{result_path.name}: mode differs from summary")
        outcomes.append({"file": result_path.name, "status": record["status"]})
    if missing:
        raise ValueError(f"missing result for {min(missing)}")

    # Optional searches may exhaust their budget. Only a SAT witness can settle an unknown.
    attempts = {
        p.name: p for p in results_dir.glob("audit-*-shortest-path-search-*.json")
    }
    if require_shortest_witness is not None and require_shortest_witness not in attempts:
        raise ValueError(f"missing shortest-path witness: {require_shortest_witness}")
    for filename, path in attempts.items():
        name = filename.removeprefix("audit-").rsplit("-shortest-path-search-", 1)[0]
        if name not in cases:
            raise ValueError(f"{filename}: no matching case in summary")
        required = filename == require_shortest_witness
        if required and cases[name]["status"] != "unknown":
            raise ValueError(f"{filename}: no matching unknown case")
        attempt = _load_object(path)
        if attempt.get("shortest_only") is not True:
            raise ValueError(f"{filename}: expected a shortest-path search")
        _check_result(
            attempt, instances[name], filename,
            allowed_without_paths=() if required else ("inconclusive",),
        )

    status_counts = Counter(item["status"] for item in outcomes)
    return {
        "checker": "independent_verify.py (stdlib JSON/cube validator; no routing import)",
        "result_files": len(result_files),
        "status_counts": dict(sorted(status_counts.items())),
        "sat_certificates_checked_in_result_files": status_counts["sat"],
        "sat_certificates_checked_in_summary": summary["status_counts"]["sat"],
        "non_sat_records": [item for item in outcomes if item["status"] != "sat"],
        "all_checked_certificates_valid": True,
    }


def alternate_boolean_degree_solve(
    dimension: int, permutation: list[int], timeout_seconds: float
) -> dict[str, Any]:
    """Solve with a pure-Boolean degree encoding and the QF_FD engine.

    For an active commodity, a source has exactly one outgoing and no incoming
    selected arc; a target has exactly one incoming and no outgoing; and every
    other vertex has either degree pair (0,0) or (1,1).  A selected support is
    hence a source-target path plus optional directed cycles.  This is an exact
    formulation of unrestricted routing, not a path-length restriction.
    """
    permutation = _validate_permutation(dimension, permutation)
    if not 0.001 <= timeout_seconds < 300:
        raise ValueError("timeout must be in [0.001, 300) seconds")
    import z3

    order = 1 << dimension
    arcs = tuple(
        (tail, tail ^ (1 << coordinate))
        for coordinate in range(dimension)
        for tail in range(order)
    )
    active = sorted(
        (source for source, target in enumerate(permutation) if source != target),
        key=lambda source: (-_distance(source, permutation[source]), source),
    )
    # ``SolverFor`` retains finite-domain cardinality constraints for the
    # dedicated QF_FD engine.  The eager ``qffd`` tactic expanded this instance
    # too aggressively on this host, so use the direct engine instead.
    solver = z3.SolverFor("QF_FD")
    solver.set(timeout=round(timeout_seconds * 1000))
    variables: dict[tuple[int, int, int], z3.BoolRef] = {}
    outgoing: dict[tuple[int, int], list[z3.BoolRef]] = {}
    incoming: dict[tuple[int, int], list[z3.BoolRef]] = {}
    for source in active:
        for tail, head in arcs:
            variable = z3.Bool(f"audit_x_{source}_{tail}_{head}")
            variables[(source, tail, head)] = variable
            outgoing.setdefault((source, tail), []).append(variable)
            incoming.setdefault((source, head), []).append(variable)

    def exactly(values: list[z3.BoolRef], number: int) -> z3.BoolRef:
        return z3.PbEq([(value, 1) for value in values], number)

    for source in active:
        target = permutation[source]
        for vertex in range(order):
            ins = incoming[(source, vertex)]
            outs = outgoing[(source, vertex)]
            solver.add(z3.AtMost(*ins, 1), z3.AtMost(*outs, 1))
            if vertex == source:
                solver.add(exactly(outs, 1), exactly(ins, 0))
            elif vertex == target:
                solver.add(exactly(outs, 0), exactly(ins, 1))
            else:
                solver.add(exactly(outs, 1) == exactly(ins, 1))

    if active:
        for tail, head in arcs:
            solver.add(z3.AtMost(*(variables[(s, tail, head)] for s in active), 1))

    started = monotonic()
    outcome = solver.check()
    elapsed = monotonic() - started
    rendered: dict[str, Any] = {
        "method": "QF_FD Boolean degree encoding, coordinate-major arcs, demand-descending commodities",
        "z3_version": z3.get_version_string(),
        "dimension": dimension,
        "permutation": permutation,
        "timeout_seconds": timeout_seconds,
        "elapsed_seconds": elapsed,
        "status": str(outcome),
        "reason_unknown": solver.reason_unknown() if outcome == z3.unknown else None,
    }
    if outcome != z3.sat:
        return rendered

    model = solver.model()
    paths: dict[str, list[int]] = {}
    for source, target in enumerate(permutation):
        if source == target:
            paths[str(source)] = [source]
            continue
        successor: dict[int, int] = {}
        for tail, head in arcs:
            if z3.is_true(model.eval(variables[(source, tail, head)], model_completion=True)):
                successor[tail] = head
        path = [source]
        while path[-1] != target:
            if path[-1] not in successor or len(path) > order:
                raise RuntimeError("alternate model has no simple source-target path")
            path.append(successor[path[-1]])
        paths[str(source)] = path
    rendered["paths"] = paths
    verify_certificate(rendered)
    return rendered


def randomized_shortest_path_search(
    dimension: int, permutation: list[int], timeout_seconds: float, seed: int
) -> dict[str, Any]:
    """Seek a certificate by selecting whole shortest paths, without a solver.

    This is deliberately only a constructive sub-search.  A returned witness
    proves unrestricted routability; exhaustion says nothing about it.
    """
    started = monotonic()
    deadline = started + timeout_seconds
    permutation = _validate_permutation(dimension, permutation)
    order = 1 << dimension
    trials = 0
    best_assigned = 0
    metadata = {
        "method": "randomized whole-shortest-path packing with dynamic MRV",
        "dimension": dimension,
        "permutation": permutation,
        "shortest_only": True,
        "timeout_seconds": timeout_seconds,
        "seed": seed,
    }

    def inconclusive() -> dict[str, Any]:
        return {
            **metadata,
            "elapsed_seconds": monotonic() - started,
            "trials": trials,
            "best_assigned_sources": best_assigned,
            "status": "inconclusive",
            "interpretation": "bounded heuristic exhaustion is not an UNSAT result",
        }

    # Even one source can have factorially many shortest paths.
    batch_size = 128
    path_options: dict[int, list[tuple[int, ...]]] = {}
    for source, target in enumerate(permutation):
        differing = [bit for bit in range(dimension) if (source ^ target) & (1 << bit)]
        options: list[tuple[int, ...]] = []
        for bit_order in itertools.permutations(differing):
            if len(options) % batch_size == 0 and monotonic() >= deadline:
                return inconclusive()
            path = [source]
            for bit in bit_order:
                path.append(path[-1] ^ (1 << bit))
            options.append(tuple(path))
        path_options[source] = options or [(source,)]

    rng = random.Random(seed)
    active = [source for source in range(order) if source != permutation[source]]
    while monotonic() < deadline:
        trials += 1
        used: set[tuple[int, int]] = set()
        selected: dict[int, tuple[int, ...]] = {
            source: (source,) for source in range(order) if source == permutation[source]
        }
        pending = set(active)
        best_assigned = max(best_assigned, len(selected))
        while pending:
            viable_by_source: dict[int, list[tuple[int, ...]]] = {}
            arc_frequency: Counter[tuple[int, int]] = Counter()
            for source in pending:
                options = path_options[source]
                viable = []
                for start in range(0, len(options), batch_size):
                    if monotonic() >= deadline:
                        return inconclusive()
                    batch = [
                        path
                        for path in options[start:start + batch_size]
                        if all(arc not in used for arc in zip(path, path[1:]))
                    ]
                    viable.extend(batch)
                    arc_frequency.update(arc for path in batch for arc in zip(path, path[1:]))
                if not viable:
                    viable_by_source = {}
                    break
                viable_by_source[source] = viable
            if not viable_by_source:
                break
            source = min(
                viable_by_source,
                key=lambda item: (len(viable_by_source[item]), rng.random()),
            )
            candidates = viable_by_source[source]
            # Prefer a random candidate from the least frequently available
            # directed arcs, retaining random restarts rather than claiming
            # completeness for this path-selection search.
            best_score = None
            for index, candidate in enumerate(candidates):
                if index % batch_size == 0 and monotonic() >= deadline:
                    return inconclusive()
                score = (
                    sum(arc_frequency[arc] for arc in zip(candidate, candidate[1:])),
                    rng.random(),
                )
                if best_score is None or score < best_score:
                    best_score = score
                    chosen = candidate
            if monotonic() >= deadline:
                return inconclusive()
            selected[source] = chosen
            used.update(zip(chosen, chosen[1:]))
            pending.remove(source)
            best_assigned = max(best_assigned, len(selected))
        if not pending:
            paths = {str(source): list(selected[source]) for source in range(order)}
            rendered: dict[str, Any] = {
                **metadata,
                "trials": trials,
                "status": "sat",
                "paths": paths,
            }
            verify_certificate(rendered)
            finished = monotonic()
            if finished >= deadline:
                return inconclusive()
            rendered["elapsed_seconds"] = finished - started
            return rendered
    return inconclusive()


def main() -> int:
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="command", required=True)
    audit = subparsers.add_parser("certificates")
    audit.add_argument("results_dir", type=Path)
    audit.add_argument(
        "--require-calibration-batch",
        action="store_true",
        help="require the complete 84-case calibration batch, including exhaustive Q1 and Q2",
    )
    audit.add_argument(
        "--require-shortest-witness",
        metavar="FILENAME",
        help=(
            "require a SAT witness for a previously unknown case inside results_dir, "
            "named audit-<case>-shortest-path-search-<limit>.json"
        ),
    )
    audit.add_argument("--output", type=Path, required=True)
    solve = subparsers.add_parser("alternate-solve")
    solve.add_argument("instance", type=Path)
    solve.add_argument("--timeout-seconds", type=float, default=240.0)
    solve.add_argument("--output", type=Path, required=True)
    paths = subparsers.add_parser("path-search")
    paths.add_argument("instance", type=Path)
    paths.add_argument("--timeout-seconds", type=float, default=240.0)
    paths.add_argument("--seed", type=int, default=1989)
    paths.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists() or args.output.is_symlink():
        parser.error(f"output already exists: {args.output}")
    for parent in args.output.parents:
        if parent.exists() or parent.is_symlink():
            if not parent.is_dir() or not os.access(parent, os.W_OK | os.X_OK):
                parser.error(f"cannot write to directory: {parent}")
            break

    if args.command == "certificates":
        payload = audit_saved_certificates(
            args.results_dir, args.require_shortest_witness,
            require_calibration_batch=args.require_calibration_batch,
        )
    elif args.command == "alternate-solve":
        instance = _load_object(args.instance)
        payload = alternate_boolean_degree_solve(
            instance.get("dimension"), instance.get("permutation"), args.timeout_seconds
        )
    else:
        if not 0 < args.timeout_seconds < 300:
            parser.error("timeout must be in (0, 300) seconds")
        instance = _load_object(args.instance)
        payload = randomized_shortest_path_search(
            instance.get("dimension"),
            instance.get("permutation"),
            args.timeout_seconds,
            args.seed,
        )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x") as output:
        output.write(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    print(json.dumps({key: value for key, value in payload.items() if key != "paths"}))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError) as exc:
        raise SystemExit(f"independent_verify.py: error: {exc}") from None
