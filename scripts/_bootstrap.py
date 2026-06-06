"""Small helper so scripts can import the local src package without installation."""

from __future__ import annotations

from pathlib import Path
import sys


def add_src_to_path() -> Path:
    """Add project src/ to sys.path and return the project root."""
    root = Path(__file__).resolve().parents[1]
    src = root / "src"
    if str(src) not in sys.path:
        sys.path.insert(0, str(src))
    return root
