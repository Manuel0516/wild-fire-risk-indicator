"""Actions for downloading and cleaning NASA POWER climate data.

NASA POWER provides daily climate variables for a latitude/longitude point. This
file follows the same pattern as the FIRMS file:

1. Build the POWER daily point API URL.
2. Download daily data for one point or many grid points.
3. Clean the table into the project climate columns.
4. Save raw and cleaned CSV files.
"""

from __future__ import annotations

import json
import time
from datetime import date, datetime
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

import pandas as pd

from wildfire_risk_indicator.config import (
    DAYS_COMPOSITION,
    POWER_COMMUNITY,
    POWER_PARAMETERS,
    TEST_END_DATE,
    TRAIN_START_DATE,
)

POWER_API_URL = "https://power.larc.nasa.gov/api/temporal/daily/point"
POWER_FILL_VALUE_LIMIT = -900

POWER_CLEAN_COLUMNS = [
    "period_id",
    "period_start",
    "period_end",
    "lat",
    "lon",
    "cell_id",
    "t2m_mean",
    "t2m_max",
    "wind_mean",
    "wind_max",
    "precipitation_total",
    "humidity_mean",
    "power_n_observations",
]

POWER_DAILY_COLUMNS = [
    "date",
    "lat",
    "lon",
    "cell_id",
    *POWER_PARAMETERS,
]


def power_api_date(value: str | date | datetime) -> str:
    """Convert a date value to the YYYYMMDD format expected by NASA POWER."""
    if isinstance(value, datetime):
        return value.strftime("%Y%m%d")
    if isinstance(value, date):
        return value.strftime("%Y%m%d")
    return value.replace("-", "")


def build_power_point_url(
    lat: float,
    lon: float,
    *,
    start_date: str | date | datetime = TRAIN_START_DATE,
    end_date: str | date | datetime = TEST_END_DATE,
    parameters: list[str] | tuple[str, ...] = POWER_PARAMETERS,
    community: str = POWER_COMMUNITY,
) -> str:
    """Build the NASA POWER daily point API URL for one grid point."""
    query = {
        "parameters": ",".join(parameters),
        "community": community,
        "longitude": lon,
        "latitude": lat,
        "start": power_api_date(start_date),
        "end": power_api_date(end_date),
        "format": "JSON",
    }
    return f"{POWER_API_URL}?{urlencode(query)}"


def download_power_point(
    lat: float,
    lon: float,
    *,
    cell_id: int | None = None,
    start_date: str | date | datetime = TRAIN_START_DATE,
    end_date: str | date | datetime = TEST_END_DATE,
    parameters: list[str] | tuple[str, ...] = POWER_PARAMETERS,
    community: str = POWER_COMMUNITY,
    timeout_seconds: int = 60,
) -> pd.DataFrame:
    """Download NASA POWER daily climate data for one latitude/longitude point."""
    url = build_power_point_url(
        lat,
        lon,
        start_date=start_date,
        end_date=end_date,
        parameters=parameters,
        community=community,
    )

    with urlopen(url, timeout=timeout_seconds) as response:
        data = json.loads(response.read().decode("utf-8"))

    parameter_data = data["properties"]["parameter"]
    rows = []

    for date_string in parameter_data[parameters[0]].keys():
        row = {
            "date": pd.to_datetime(date_string, format="%Y%m%d").date(),
            "lat": lat,
            "lon": lon,
            "cell_id": cell_id,
        }
        for parameter in parameters:
            row[parameter] = parameter_data[parameter].get(date_string)
        rows.append(row)

    return pd.DataFrame(rows)


def load_grid_points(path: Path | str) -> pd.DataFrame:
    """Load grid points from a CSV with lat/lon or latitude/longitude columns."""
    grid = pd.read_csv(path)
    rename_columns = {}
    if "latitude" in grid.columns and "lat" not in grid.columns:
        rename_columns["latitude"] = "lat"
    if "longitude" in grid.columns and "lon" not in grid.columns:
        rename_columns["longitude"] = "lon"
    grid = grid.rename(columns=rename_columns)

    missing = {"lat", "lon"} - set(grid.columns)
    if missing:
        raise ValueError(f"Grid CSV is missing required columns: {sorted(missing)}")

    points = (
        grid[["lat", "lon"]]
        .drop_duplicates()
        .sort_values(["lat", "lon"])
        .reset_index(drop=True)
    )
    points["cell_id"] = range(len(points))
    return points


def download_power_grid(
    grid_points: pd.DataFrame,
    *,
    start_date: str | date | datetime = TRAIN_START_DATE,
    end_date: str | date | datetime = TEST_END_DATE,
    parameters: list[str] | tuple[str, ...] = POWER_PARAMETERS,
    community: str = POWER_COMMUNITY,
    sleep_seconds: float = 0.2,
    show_progress: bool = True,
) -> pd.DataFrame:
    """Download NASA POWER daily climate data for all grid points."""
    frames = []
    total_points = len(grid_points)

    for index, (_, point) in enumerate(grid_points.iterrows(), start=1):
        if show_progress:
            print(
                f"[POWER {index}/{total_points}] "
                f"Downloading lat={point['lat']}, lon={point['lon']}..."
            )

        point_data = download_power_point(
            float(point["lat"]),
            float(point["lon"]),
            cell_id=int(point["cell_id"]),
            start_date=start_date,
            end_date=end_date,
            parameters=parameters,
            community=community,
        )
        frames.append(point_data)

        if show_progress:
            print(
                f"[POWER {index}/{total_points}] "
                f"Rows in this point: {len(point_data):,}"
            )

        if sleep_seconds > 0:
            time.sleep(sleep_seconds)

    if not frames:
        return pd.DataFrame(columns=POWER_DAILY_COLUMNS)

    return pd.concat(frames, ignore_index=True)


def clean_power_daily_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Clean raw NASA POWER rows into daily climate columns."""
    if df.empty:
        return pd.DataFrame(columns=POWER_DAILY_COLUMNS)

    clean = df.copy()
    clean["date"] = pd.to_datetime(clean["date"], errors="coerce").dt.date

    for column in ["lat", "lon", "cell_id", *POWER_PARAMETERS]:
        if column in clean.columns:
            clean[column] = pd.to_numeric(clean[column], errors="coerce")

    for parameter in POWER_PARAMETERS:
        clean.loc[clean[parameter] <= POWER_FILL_VALUE_LIMIT, parameter] = pd.NA

    clean = clean.dropna(subset=["date", "lat", "lon"])
    clean["cell_id"] = clean["cell_id"].astype("Int64")
    clean = clean[POWER_DAILY_COLUMNS]
    return clean.sort_values(["date", "cell_id", "lat", "lon"]).reset_index(drop=True)


def clean_power_dataframe(
    df: pd.DataFrame,
    *,
    start_date: str | date | datetime = TRAIN_START_DATE,
    days_composition: int = DAYS_COMPOSITION,
) -> pd.DataFrame:
    """Clean raw POWER rows and aggregate them into multi-day climate composites."""
    daily = clean_power_daily_dataframe(df)
    if daily.empty:
        return pd.DataFrame(columns=POWER_CLEAN_COLUMNS)

    composite_days = max(1, int(days_composition))
    period_start_date = pd.to_datetime(start_date)
    composite = daily.copy()
    composite["date"] = pd.to_datetime(composite["date"])
    composite = composite[composite["date"] >= period_start_date].copy()
    composite["days_since_start"] = (
        composite["date"] - period_start_date
    ).dt.days
    composite["period_id"] = composite["days_since_start"] // composite_days
    composite["period_start"] = period_start_date + pd.to_timedelta(
        composite["period_id"] * composite_days,
        unit="D",
    )
    composite["period_end"] = composite["period_start"] + pd.Timedelta(
        days=composite_days - 1,
    )

    grouped = (
        composite.groupby(
            ["period_id", "period_start", "period_end", "cell_id", "lat", "lon"],
            as_index=False,
        )
        .agg(
            t2m_mean=("T2M", "mean"),
            t2m_max=("T2M_MAX", "max"),
            wind_mean=("WS10M", "mean"),
            wind_max=("WS10M_MAX", "max"),
            precipitation_total=("PRECTOTCORR", "sum"),
            humidity_mean=("RH2M", "mean"),
            power_n_observations=("T2M", "count"),
        )
    )

    grouped = grouped[POWER_CLEAN_COLUMNS]
    return grouped.sort_values(
        ["period_start", "cell_id", "lat", "lon"],
    ).reset_index(drop=True)


def save_power_csv(df: pd.DataFrame, output_path: Path | str) -> Path:
    """Save a POWER dataframe as CSV, creating the parent folder if needed."""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
    return path


__all__ = [
    "POWER_API_URL",
    "POWER_CLEAN_COLUMNS",
    "POWER_DAILY_COLUMNS",
    "POWER_FILL_VALUE_LIMIT",
    "build_power_point_url",
    "clean_power_dataframe",
    "clean_power_daily_dataframe",
    "download_power_grid",
    "download_power_point",
    "load_grid_points",
    "power_api_date",
    "save_power_csv",
]
