"""Keep new routing evidence separate from saved inputs and earlier runs."""

import os
from argparse import ArgumentTypeError
from pathlib import Path


def fresh_output(value: str) -> Path:
    """Reject occupied destinations before starting a potentially long run."""
    path = Path(value)
    try:
        path.lstat()  # A dangling symlink also occupies the destination.
    except FileNotFoundError:
        pass
    except OSError as exc:
        raise ArgumentTypeError(str(exc)) from exc
    else:
        raise ArgumentTypeError(f"output already exists: {path}")
    # Leave missing directories untouched until all inputs have been checked.
    for parent in path.parents:
        if parent.exists() or parent.is_symlink():
            if not parent.is_dir() or not os.access(parent, os.W_OK | os.X_OK):
                raise ArgumentTypeError(f"cannot write to directory: {parent}")
            break
    return path


def write_new(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    # A second process may have created the file since argument parsing.
    with path.open("x") as output:
        output.write(text)
