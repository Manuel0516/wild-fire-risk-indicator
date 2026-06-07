"""Project configuration values.

Keep project-wide constants here so notebooks and scripts do not each invent their
own paths, dates, bounding boxes, or data-source names.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


# Study area: Andalusia bounding box in west, south, east, north order.
BBOX_ANDALUSIA = (-7.6, 35.7, -1.6, 38.8)

# Planned modeling split dates. These are not yet used by a full pipeline.
TRAIN_START_DATE = "2022-01-01"
TRAIN_END_DATE = "2022-12-31"
DAYS_COMPOSITION = 3
TEST_START_DATE = "2023-01-01"
TEST_END_DATE = "2023-06-06"

# NASA/FIRMS source identifiers used in the notebooks.
SMAP_SHORT_NAME = "SPL3SMP_E"
SMAP_VERSION = "006"
FIRMS_SOURCE = "VIIRS_SNPP_SP"
FIRMS_REQUEST_LIMIT = 500
FIRMS_RATE_WINDOW_SECONDS = 600
POWER_COMMUNITY = "AG"

# NASA POWER daily climate variables.
POWER_PARAMETERS = [
    "T2M_MAX",
    "T2M",
    "WS10M",
    "WS10M_MAX",
    "PRECTOTCORR",
    "RH2M",
]


@dataclass(frozen=True)
class ProjectPaths:
    """Filesystem paths used by the project."""

    root: Path
    data: Path
    raw: Path
    interim: Path
    processed: Path
    raw_smap: Path
    raw_power: Path
    raw_firms: Path
    interim_smap: Path
    interim_power: Path
    interim_firms: Path

def project_root() -> Path:
    """Return the project root when running from this source tree."""
    return Path(__file__).resolve().parents[2]


def project_paths(root: Path | None = None) -> ProjectPaths:
    """Return the standard project path collection."""
    project_root_path = Path(root).resolve() if root is not None else project_root()
    data = project_root_path / "data"

    return ProjectPaths(
        root=project_root_path,
        data=data,
        raw=data / "raw",
        interim=data / "interim",
        processed=data / "processed",
        raw_smap=data / "raw" / "SMAP",
        raw_firms=data / "raw" / "FIRMS",
        raw_power=data / "raw" / "POWER",
        interim_smap=data / "interim" / "SMAP",
        interim_firms=data / "interim" / "FIRMS",
        interim_power=data / "interim" / "POWER",
    )


__all__ = [
    "BBOX_ANDALUSIA",
    "DAYS_COMPOSITION",
    "FIRMS_RATE_WINDOW_SECONDS",
    "FIRMS_REQUEST_LIMIT",
    "FIRMS_SOURCE",
    "POWER_COMMUNITY",
    "POWER_PARAMETERS",
    "SMAP_SHORT_NAME",
    "SMAP_VERSION",
    "TEST_END_DATE",
    "TEST_START_DATE",
    "TRAIN_END_DATE",
    "TRAIN_START_DATE",
    "ProjectPaths",
    "project_paths",
    "project_root",
]
