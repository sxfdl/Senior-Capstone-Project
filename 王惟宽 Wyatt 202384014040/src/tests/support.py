"""Shared test helpers.

The tests keep their scratch files inside the project folder (``tests/_tmp``)
instead of the system temp directory, because the system temp directory is not
always writable in a sandboxed environment.
"""

from __future__ import annotations

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent / "_tmp"


def tmp_dir(name: str) -> Path:
    """A clean folder for one test case."""
    folder = ROOT / name
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def cleanup() -> None:
    shutil.rmtree(ROOT, ignore_errors=True)
