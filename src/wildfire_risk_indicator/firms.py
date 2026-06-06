"""FIRMS active-fire download and labeling helpers."""

from __future__ import annotations

from pathlib import Path
import os
import time

import numpy as np
import pandas as pd
import requests

from wildfire_risk_indicator.config import BBOX_ANDALUSIA
from wildfire_risk_indicator.dates import assign_3day_periods, generate_3day_periods


FIRMS_AREA_URL = "https://firms.modaps.eosdis.nasa.gov/api/area/csv"
DEFAULT_FIRMS_SOURCE = "VIIRS_SNPP_SP"


def load_env_file(path: Path) -> None:
    """Load simple KEY=value lines into os.environ without overwriting values."""
    if not path.exists():
        return

    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip().removeprefix("export ").strip()
        value = value.strip().strip("'").strip('"')
        os.environ.setdefault(key, value)


def get_firms_map_key(root: Path | None = None) -> str:
    """Load FIRMS_MAP_KEY from the environment or local .env files."""
    candidates = []
    if root is not None:
        candidates.append(Path(root) / ".env")
    candidates.append(Path.cwd() / ".env")

    for path in candidates:
        load_env_file(path)

    key = os.getenv("FIRMS_MAP_KEY")
    if not key:
        checked = ", ".join(str(path) for path in candidates)
        raise RuntimeError(
            "FIRMS_MAP_KEY was not found. Add FIRMS_MAP_KEY=your_key_here "
            f"to .env. Checked: {checked}"
        )
    return key


def bbox_to_area(bbox=BBOX_ANDALUSIA) -> str:
    """Convert a bbox tuple to a FIRMS west,south,east,north area string."""
    return ",".join(str(value) for value in bbox)


def build_firms_area_url(
    map_key: str,
    source: str,
    bbox=BBOX_ANDALUSIA,
    day_range: int = 3,
    start_date: str | pd.Timestamp | None = None,
) -> str:
    """Build a FIRMS area CSV API URL."""
    area = bbox_to_area(bbox)
    url = f"{FIRMS_AREA_URL}/{map_key}/{source}/{area}/{day_range}"
    if start_date is not None:
        url = f"{url}/{pd.to_datetime(start_date).strftime('%Y-%m-%d')}"
    return url


def download_firms_window(
    map_key: str,
    start_date: str | pd.Timestamp,
    day_range: int = 3,
    bbox=BBOX_ANDALUSIA,
    source: str = DEFAULT_FIRMS_SOURCE,
) -> pd.DataFrame:
    """Download one FIRMS area request as a dataframe."""
    url = build_firms_area_url(
        map_key=map_key,
        source=source,
        bbox=bbox,
        day_range=day_range,
        start_date=start_date,
    )
    return pd.read_csv(url)


def download_firms_periods(
    map_key: str,
    start_date: str,
    end_date: str,
    bbox=BBOX_ANDALUSIA,
    source: str = DEFAULT_FIRMS_SOURCE,
    sleep_seconds: float = 0.2,
) -> pd.DataFrame:
    """Download FIRMS detections in 3-day chunks."""
    frames = []
    periods = generate_3day_periods(start_date, end_date)

    for period in periods.itertuples(index=False):
        day_range = int((period.period_end - period.period_start).days) + 1
        frame = download_firms_window(
            map_key=map_key,
            start_date=period.period_start,
            day_range=day_range,
            bbox=bbox,
            source=source,
        )
        if not frame.empty:
            frames.append(frame)
        time.sleep(sleep_seconds)

    if not frames:
        return empty_firms_daily()
    out = pd.concat(frames, ignore_index=True)
    return clean_firms_daily(out)


def empty_firms_daily() -> pd.DataFrame:
    """Return an empty FIRMS dataframe with the columns used downstream."""
    return pd.DataFrame(
        columns=[
            "latitude",
            "longitude",
            "acq_date",
            "acq_time",
            "frp",
            "confidence",
            "source",
        ]
    )


def clean_firms_daily(df: pd.DataFrame) -> pd.DataFrame:
    """Clean a FIRMS active-fire dataframe."""
    if df.empty:
        return empty_firms_daily()

    out = df.copy()
    out["latitude"] = pd.to_numeric(out["latitude"], errors="coerce")
    out["longitude"] = pd.to_numeric(out["longitude"], errors="coerce")
    out["frp"] = pd.to_numeric(out.get("frp", 0), errors="coerce").fillna(0)
    out["acq_date"] = pd.to_datetime(out["acq_date"]).dt.normalize()
    return out.dropna(subset=["latitude", "longitude", "acq_date"]).reset_index(
        drop=True
    )


def assign_nearest_grid_cell(fires: pd.DataFrame, grid: pd.DataFrame) -> pd.DataFrame:
    """Assign each FIRMS detection to the nearest grid point by lat/lon distance."""
    if fires.empty:
        out = fires.copy()
        out["cell_id"] = pd.Series(dtype="Int64")
        out["lat"] = pd.Series(dtype=float)
        out["lon"] = pd.Series(dtype=float)
        return out

    grid_working = grid[["cell_id", "lat", "lon"]].copy()
    grid_lat = grid_working["lat"].to_numpy(dtype=float)
    grid_lon = grid_working["lon"].to_numpy(dtype=float)
    grid_ids = grid_working["cell_id"].to_numpy()

    cell_ids = []
    cell_lats = []
    cell_lons = []
    for fire in fires.itertuples(index=False):
        distances = (grid_lat - float(fire.latitude)) ** 2 + (
            grid_lon - float(fire.longitude)
        ) ** 2
        nearest = int(np.argmin(distances))
        cell_ids.append(grid_ids[nearest])
        cell_lats.append(grid_lat[nearest])
        cell_lons.append(grid_lon[nearest])

    out = fires.copy()
    out["cell_id"] = pd.Series(cell_ids, dtype="Int64")
    out["lat"] = cell_lats
    out["lon"] = cell_lons
    return out


def make_firms_labels(
    fires: pd.DataFrame,
    grid_periods: pd.DataFrame,
    start_date,
    end_date=None,
) -> pd.DataFrame:
    """Create one fire-label row per grid cell and 3-day period."""
    base = grid_periods[
        ["period_id", "period_start", "period_end", "cell_id", "lat", "lon"]
    ].copy()
    base["period_start"] = pd.to_datetime(base["period_start"])
    base["period_end"] = pd.to_datetime(base["period_end"])

    if fires.empty:
        labels = base.copy()
        labels["fire_count"] = 0
        labels["frp_sum"] = 0.0
        labels["frp_max"] = 0.0
        labels["fire_detected"] = 0
        return labels

    working = fires.rename(columns={"acq_date": "date"}).copy()
    working = assign_3day_periods(
        working,
        date_column="date",
        start_date=start_date,
        end_date=end_date,
    )
    aggregated = (
        working.groupby(["period_id", "period_start", "period_end", "cell_id"], as_index=False)
        .agg(
            fire_count=("frp", "count"),
            frp_sum=("frp", "sum"),
            frp_max=("frp", "max"),
        )
    )

    labels = base.merge(
        aggregated,
        on=["period_id", "period_start", "period_end", "cell_id"],
        how="left",
    )
    labels[["fire_count", "frp_sum", "frp_max"]] = labels[
        ["fire_count", "frp_sum", "frp_max"]
    ].fillna(0)
    labels["fire_count"] = labels["fire_count"].astype(int)
    labels["fire_detected"] = (labels["fire_count"] > 0).astype(int)
    return labels
