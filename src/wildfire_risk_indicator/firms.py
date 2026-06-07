"""Actions for downloading and saving NASA FIRMS fire detections.

FIRMS is the fire-detection source for this project. This file keeps the first
FIRMS workflow intentionally small:

1. Build the FIRMS Area API URL for Andalusia.
2. Download detections in small date chunks.
3. Clean the table into consistent columns.
4. Save the result as a CSV file.

The NASA FIRMS Area API accepts a maximum day range of 5 days per request, so
longer periods are split into chunks automatically.
"""

from __future__ import annotations

import os
import time
from collections.abc import Iterator
from datetime import date, datetime, timedelta
from pathlib import Path

import pandas as pd

from wildfire_risk_indicator.config import (
    BBOX_ANDALUSIA,
    DAYS_COMPOSITION,
    FIRMS_RATE_WINDOW_SECONDS,
    FIRMS_REQUEST_LIMIT,
    FIRMS_SOURCE,
    TEST_END_DATE,
    TRAIN_START_DATE,
    project_paths,
)

FIRMS_API_BASE_URL = "https://firms.modaps.eosdis.nasa.gov/api/area/csv"
FIRMS_MAP_KEY_ENV = "FIRMS_MAP_KEY"
FIRMS_API_MAX_DAYS = 5

FIRMS_COLUMNS = [
    "latitude",
    "longitude",
    "bright_ti4",
    "scan",
    "track",
    "acq_date",
    "acq_time",
    "satellite",
    "instrument",
    "confidence",
    "version",
    "bright_ti5",
    "frp",
    "daynight",
]

FIRMS_CLEAN_COLUMNS = [
    "latitude",
    "longitude",
    "bright_ti5",
    "acq_date",
    "confidence",
    "frp",
    "daynight",
]


def parse_date(value: str | date | datetime) -> date:
    """Convert a string, date, or datetime into a date."""
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return datetime.strptime(value, "%Y-%m-%d").date()


def bbox_to_area(bbox: tuple[float, float, float, float] = BBOX_ANDALUSIA) -> str:
    """Convert a bbox tuple into the FIRMS area string: west,south,east,north."""
    return ",".join(str(value) for value in bbox)


def load_env_file(path: Path | str | None = None) -> None:
    """Load simple KEY=VALUE lines from a .env file into the process environment."""
    env_path = Path(path) if path is not None else project_paths().root / ".env"
    if not env_path.exists():
        return

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


def get_firms_map_key(
    map_key: str | None = None,
    *,
    env_var: str = FIRMS_MAP_KEY_ENV,
    root: Path | str | None = None,
) -> str:
    """Return a FIRMS map key from an argument, environment, or local .env file."""
    if map_key:
        return map_key

    root_path = Path(root).resolve() if root is not None else project_paths().root
    load_env_file(root_path / ".env")
    env_value = os.getenv(env_var)
    if env_value:
        return env_value

    raise RuntimeError(
        f"FIRMS map key not found. Add {env_var}=your_key to .env "
        "or pass map_key='your_key'."
    )


def build_firms_area_url(
    map_key: str,
    *,
    source: str = FIRMS_SOURCE,
    bbox: tuple[float, float, float, float] = BBOX_ANDALUSIA,
    day_range: int = DAYS_COMPOSITION,
    start_date: str | date | datetime,
) -> str:
    """Build the FIRMS Area API URL for one request."""
    checked_day_range = max(1, min(int(day_range), FIRMS_API_MAX_DAYS))
    request_date = parse_date(start_date).isoformat()
    area = bbox_to_area(bbox)
    return (
        f"{FIRMS_API_BASE_URL}/{map_key}/{source}/{area}/"
        f"{checked_day_range}/{request_date}"
    )


def date_chunks(
    start_date: str | date | datetime,
    end_date: str | date | datetime,
    *,
    days_composition: int = DAYS_COMPOSITION,
) -> Iterator[tuple[date, date, int]]:
    """Yield start, end, and day count for non-overlapping FIRMS requests."""
    start = parse_date(start_date)
    end = parse_date(end_date)
    if end < start:
        raise ValueError("end_date must be on or after start_date")

    chunk_size = max(1, min(int(days_composition), FIRMS_API_MAX_DAYS))
    current = start
    while current <= end:
        chunk_end = min(current + timedelta(days=chunk_size - 1), end)
        day_count = (chunk_end - current).days + 1
        yield current, chunk_end, day_count
        current = chunk_end + timedelta(days=1)


def download_firms_area(
    map_key: str,
    *,
    start_date: str | date | datetime,
    day_range: int = DAYS_COMPOSITION,
    source: str = FIRMS_SOURCE,
    bbox: tuple[float, float, float, float] = BBOX_ANDALUSIA,
) -> pd.DataFrame:
    """Download one FIRMS Area API chunk as a DataFrame."""
    url = build_firms_area_url(
        map_key,
        source=source,
        bbox=bbox,
        day_range=day_range,
        start_date=start_date,
    )
    return pd.read_csv(url)


def download_firms_range(
    start_date: str | date | datetime = TRAIN_START_DATE,
    end_date: str | date | datetime = TEST_END_DATE,
    *,
    map_key: str | None = None,
    source: str = FIRMS_SOURCE,
    bbox: tuple[float, float, float, float] = BBOX_ANDALUSIA,
    days_composition: int = DAYS_COMPOSITION,
    sleep_seconds: float = 0.2,
    request_limit: int = FIRMS_REQUEST_LIMIT,
    rate_window_seconds: int = FIRMS_RATE_WINDOW_SECONDS,
    show_progress: bool = True,
    root: Path | str | None = None,
) -> pd.DataFrame:
    """Download FIRMS detections for a full date range."""
    firms_key = get_firms_map_key(map_key, root=root)
    frames: list[pd.DataFrame] = []
    request_times: list[float] = []
    chunks = list(
        date_chunks(
            start_date,
            end_date,
            days_composition=days_composition,
        )
    )

    for index, (chunk_start, chunk_end, day_count) in enumerate(chunks, start=1):
        if show_progress:
            print(
                f"[FIRMS {index}/{len(chunks)}] "
                f"Downloading {chunk_start} to {chunk_end}..."
            )

        wait_for_firms_rate_limit(
            request_times,
            request_limit=request_limit,
            rate_window_seconds=rate_window_seconds,
        )
        chunk = download_firms_area(
            firms_key,
            start_date=chunk_start,
            day_range=day_count,
            source=source,
            bbox=bbox,
        )
        if not chunk.empty:
            chunk = chunk.copy()
            chunk["request_start"] = chunk_start.isoformat()
            chunk["request_end"] = chunk_end.isoformat()
            chunk["firms_source"] = source
            frames.append(chunk)

        if show_progress:
            print(
                f"[FIRMS {index}/{len(chunks)}] "
                f"Rows in this chunk: {len(chunk):,}"
            )

        if sleep_seconds > 0:
            time.sleep(sleep_seconds)

    if not frames:
        return pd.DataFrame(columns=FIRMS_COLUMNS)

    return pd.concat(frames, ignore_index=True)


def wait_for_firms_rate_limit(
    request_times: list[float],
    *,
    request_limit: int = FIRMS_REQUEST_LIMIT,
    rate_window_seconds: int = FIRMS_RATE_WINDOW_SECONDS,
) -> None:
    """Wait when the local process reaches the FIRMS request limit."""
    if request_limit <= 0 or rate_window_seconds <= 0:
        request_times.append(time.monotonic())
        return

    now = time.monotonic()
    window_start = now - rate_window_seconds
    request_times[:] = [
        request_time
        for request_time in request_times
        if request_time > window_start
    ]

    if len(request_times) >= request_limit:
        oldest_request = request_times[0]
        wait_seconds = rate_window_seconds - (now - oldest_request) + 1
        time.sleep(max(wait_seconds, 0))

        now = time.monotonic()
        window_start = now - rate_window_seconds
        request_times[:] = [
            request_time
            for request_time in request_times
            if request_time > window_start
        ]

    request_times.append(time.monotonic())


def clean_firms_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Clean raw FIRMS detections into the project analysis columns."""
    if df.empty:
        return pd.DataFrame(columns=FIRMS_CLEAN_COLUMNS)

    clean = df.copy()
    clean["acq_date"] = pd.to_datetime(clean["acq_date"], errors="coerce").dt.date

    for column in ["latitude", "longitude", "bright_ti5", "frp"]:
        if column in clean.columns:
            clean[column] = pd.to_numeric(clean[column], errors="coerce")

    clean = clean.dropna(subset=["latitude", "longitude", "acq_date"])
    clean = clean[FIRMS_CLEAN_COLUMNS]
    return clean.sort_values(
        ["acq_date", "latitude", "longitude"],
    ).reset_index(drop=True)


def save_firms_csv(df: pd.DataFrame, output_path: Path | str) -> Path:
    """Save a FIRMS DataFrame as CSV, creating the parent folder if needed."""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
    return path


def download_and_save_firms_csv(
    output_path: Path | str | None = None,
    *,
    start_date: str | date | datetime = TRAIN_START_DATE,
    end_date: str | date | datetime = TEST_END_DATE,
    map_key: str | None = None,
    source: str = FIRMS_SOURCE,
    bbox: tuple[float, float, float, float] = BBOX_ANDALUSIA,
    root: Path | str | None = None,
) -> Path:
    """Download, clean, and save FIRMS detections for Andalusia."""
    paths = project_paths(root)
    path = Path(output_path) if output_path is not None else paths.raw_firms / "firms_andalusia.csv"
    raw = download_firms_range(
        start_date=start_date,
        end_date=end_date,
        map_key=map_key,
        source=source,
        bbox=bbox,
        root=root,
    )
    clean = clean_firms_dataframe(raw)
    return save_firms_csv(clean, path)


__all__ = [
    "FIRMS_API_BASE_URL",
    "FIRMS_API_MAX_DAYS",
    "FIRMS_CLEAN_COLUMNS",
    "FIRMS_COLUMNS",
    "FIRMS_MAP_KEY_ENV",
    "bbox_to_area",
    "build_firms_area_url",
    "clean_firms_dataframe",
    "date_chunks",
    "download_and_save_firms_csv",
    "download_firms_area",
    "download_firms_range",
    "get_firms_map_key",
    "load_env_file",
    "parse_date",
    "save_firms_csv",
    "wait_for_firms_rate_limit",
]
