"""Preflight weighted Clos output paths before spending the search budget."""

import json
import os
import sys
from argparse import ArgumentParser
from pathlib import Path


def prepare_file(path: Path, label: str) -> None:
    try:
        path.lstat()  # A dangling symlink also occupies the destination.
    except FileNotFoundError:
        path.parent.mkdir(parents=True, exist_ok=True)
        if not os.access(path.parent, os.W_OK | os.X_OK):
            raise PermissionError(f"cannot write to directory: {path.parent}")
    else:
        raise FileExistsError(f"{label} already exists: {path}")


def prepare_output(parser: ArgumentParser, path: Path | None) -> None:
    if path is not None:
        try:
            prepare_file(path, "--output")
        except OSError as error:
            parser.error(str(error))


def write_result(path: Path | None, payload: dict, *, announce: bool = False) -> None:
    text = json.dumps(payload, indent=2, sort_keys=True) + "\n"
    if path is None:
        sys.stdout.write(text)
        return
    try:
        # A concurrent run may have claimed the path since preflight.
        with path.open("x", encoding="utf-8") as file:
            file.write(text)
    except OSError as error:
        raise SystemExit(f"cannot write --output: {error}") from None
    if announce:
        event = {"event": "result_written", "path": str(path.resolve())}
        print(json.dumps(event, sort_keys=True), file=sys.stderr)
