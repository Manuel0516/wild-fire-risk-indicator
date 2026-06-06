"""Shared configuration and path helpers."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


BBOX_ANDALUSIA = (-7.6, 35.7, -1.6, 38.8)

TRAIN_START = "2015-01-01"
TRAIN_END = "2022-12-31"
TEST_START = "2023-01-01"
TEST_END = "2026-06-06"

DEFAULT_COMPOSITE_START = "2015-01-01"

CLIMATE_PARAMETERS = [
    "T2M_MAX",
    "T2M",
    "WS10M",
    "WS10M_MAX",
    "PRECTOTCORR",
    "RH2M",
]


@dataclass(frozen=True)
class ProjectPaths:
    """Concrete filesystem paths used by the data pipeline."""

    root: Path
    raw_dir: Path
    interim_dir: Path
    processed_dir: Path
    smap_raw_dir: Path
    power_raw_dir: Path
    firms_raw_dir: Path
    smap_3day: Path
    power_daily: Path
    power_3day: Path
    firms_daily: Path
    firms_3day: Path
    final_3day: Path
    train_3day: Path
    test_3day: Path


def get_project_root() -> Path:
    """Return the repository root when this package is used from the source tree."""
    return Path(__file__).resolve().parents[2]


def get_project_paths(root: Path | None = None) -> ProjectPaths:
    """Build the standard project path collection."""
    project_root = Path(root).resolve() if root is not None else get_project_root()
    raw_dir = project_root / "data" / "raw"
    interim_dir = project_root / "data" / "interim"
    processed_dir = project_root / "data" / "processed"
    power_raw_dir = raw_dir / "POWER"
    firms_raw_dir = raw_dir / "FIRMS"

    return ProjectPaths(
        root=project_root,
        raw_dir=raw_dir,
        interim_dir=interim_dir,
        processed_dir=processed_dir,
        smap_raw_dir=raw_dir / "smap",
        power_raw_dir=power_raw_dir,
        firms_raw_dir=firms_raw_dir,
        smap_3day=interim_dir / "smap_andalusia_3day.csv",
        power_daily=power_raw_dir / "Clima.csv",
        power_3day=interim_dir / "power_andalusia_3day.csv",
        firms_daily=firms_raw_dir / "firms_andalusia_daily.csv",
        firms_3day=interim_dir / "firms_andalusia_3day.csv",
        final_3day=processed_dir / "final_3day.csv",
        train_3day=processed_dir / "train_3day.csv",
        test_3day=processed_dir / "test_3day.csv",
    )
