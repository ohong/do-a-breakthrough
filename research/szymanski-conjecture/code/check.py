#!/usr/bin/env python3
"""CLI for exact hypercube permutation-routing feasibility."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import NoReturn

from evidence import fresh_output, write_new
from independent_verify import unique_object
from routing import RoutingResult, solve_routing


class CheckParser(argparse.ArgumentParser):
    def error(self, message: str) -> NoReturn:
        # Reserve exit status 2 for a genuine solver "unknown".
        self.exit(1, f"{self.prog}: error: {message}\n")


def _result_json(result: RoutingResult) -> dict[str, object]:
    return {
        "status": result.status,
        "dimension": result.dimension,
        "shortest_only": result.shortest_only,
        "elapsed_seconds": result.elapsed_seconds,
        "permutation": list(result.permutation),
        "paths": (
            {str(source): list(path) for source, path in result.paths.items()}
            if result.paths is not None
            else None
        ),
        "reason_unknown": result.reason_unknown,
        "solver_statistics": result.solver_statistics,
        "z3_version": __import__("z3").get_version_string(),
    }


def _write_pair(output: Path, rendered: str, formula: Path, smt2: str) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    formula.parent.mkdir(parents=True, exist_ok=True)
    # Let the filesystem decide whether two spellings refer to the same file.
    with output.open("x") as result_file:
        try:
            formula_file = formula.open("x")
        except OSError:
            # Only remove the empty file we just created, never a replacement.
            current = output.lstat()
            created = os.fstat(result_file.fileno())
            if current.st_size == 0 and os.path.samestat(current, created):
                output.unlink()
            raise
        with formula_file:
            result_file.write(rendered)
            formula_file.write(smt2)


def main() -> int:
    parser = CheckParser(
        description="Check directed arc-disjoint routing in Q_d"
    )
    parser.add_argument("instance", type=Path, help="JSON instance file")
    parser.add_argument(
        "--shortest-only",
        action="store_true",
        help="calibration control: allow only distance-decreasing arcs",
    )
    parser.add_argument(
        "--timeout-seconds",
        type=float,
        default=240.0,
        help="Z3 timeout in seconds (0.001 to 295, default 240)",
    )
    parser.add_argument("--output", type=fresh_output, help="new result JSON file")
    parser.add_argument(
        "--smt2",
        type=fresh_output,
        help="new file for the exact SMT-LIB instance",
    )
    args = parser.parse_args()
    if not 0.001 <= args.timeout_seconds <= 295:
        parser.error("timeout must be in [0.001, 295] seconds")
    if args.output and args.smt2:
        output, smt2 = args.output.resolve(), args.smt2.resolve()
        if output.is_relative_to(smt2) or smt2.is_relative_to(output):
            parser.error("--output and --smt2 must name separate files")

    payload = json.loads(args.instance.read_text(), object_pairs_hook=unique_object)
    if not isinstance(payload, dict) or not isinstance(payload.get("permutation"), list):
        parser.error("expected a JSON object with dimension and a permutation list")
    result = solve_routing(
        payload.get("dimension"),
        payload["permutation"],
        shortest_only=args.shortest_only,
        timeout_ms=round(args.timeout_seconds * 1000),
        include_smt2=args.smt2 is not None,
    )
    rendered = json.dumps(_result_json(result), indent=2, sort_keys=True) + "\n"
    if args.smt2:
        if result.smt2 is None:
            raise RuntimeError("SMT-LIB output was not retained")
        if args.output:
            _write_pair(args.output, rendered, args.smt2, result.smt2)
        else:
            write_new(args.smt2, result.smt2)
    elif args.output:
        write_new(args.output, rendered)
    if not args.output:
        sys.stdout.write(rendered)
    return 0 if result.status != "unknown" else 2


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError) as exc:
        raise SystemExit(f"check.py: error: {exc}") from None
