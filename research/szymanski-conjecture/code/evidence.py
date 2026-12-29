"""Keep new routing evidence separate from saved inputs and earlier runs."""

from argparse import ArgumentTypeError
from pathlib import Path


def fresh_output(value: str) -> Path:
    """Reject occupied destinations before starting a potentially long run."""
    path = Path(value)
    if path.exists() or path.is_symlink():
        raise ArgumentTypeError(f"output already exists: {path}")
    return path


def write_new(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    # A second process may have created the file since argument parsing.
    with path.open("x") as output:
        output.write(text)
