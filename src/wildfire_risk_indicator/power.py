"""NASA POWER climate download and composite helpers."""

from __future__ import annotations

from pathlib import Path
import time

import pandas as pd
import requests

from wildfire_risk_indicator.config import CLIMATE_PARAMETERS
from wildfire_risk_indicator.dates import assign_3day_periods


POWER_DAILY_URL = "https://power.larc.nasa.gov/api/temporal/daily/point"


def get_grid_points(path: Path) -> pd.DataFrame:
    """Load a grid from an existing 3-day SMAP file."""
    df = pd.read_csv(path)
    points = (
        df[["lat", "lon"]]
        .drop_duplicates()
        .sort_values(["lat", "lon"])
        .reset_index(drop=True)
    )
    points["cell_id"] = range(len(points))
    return points


def download_power_point(
    lat: float,
    lon: float,
    start_date: str,
    end_date: str,
    parameters: list[str] | None = None,
    timeout: int = 60,
) -> pd.DataFrame:
    """Download NASA POWER daily climate data for one grid point."""
    selected = parameters or CLIMATE_PARAMETERS
    params = {
        "parameters": ",".join(selected),
        "community": "AG",
        "longitude": lon,
        "latitude": lat,
        "start": start_date.replace("-", ""),
        "end": end_date.replace("-", ""),
        "format": "JSON",
    }

    response = requests.get(POWER_DAILY_URL, params=params, timeout=timeout)
    response.raise_for_status()
    parameter_data = response.json()["properties"]["parameter"]

    rows = []
    for date_str in parameter_data[selected[0]].keys():
        row = {
            "date": pd.to_datetime(date_str, format="%Y%m%d"),
            "lat": lat,
            "lon": lon,
        }
        for parameter in selected:
            row[parameter] = parameter_data[parameter].get(date_str)
        rows.append(row)

    return pd.DataFrame(rows)


def download_power_grid(
    points: pd.DataFrame,
    start_date: str,
    end_date: str,
    parameters: list[str] | None = None,
    sleep_seconds: float = 0.2,
) -> pd.DataFrame:
    """Download NASA POWER daily climate data for all grid points."""
    frames = []
    for point in points.itertuples(index=False):
        frame = download_power_point(
            lat=float(point.lat),
            lon=float(point.lon),
            start_date=start_date,
            end_date=end_date,
            parameters=parameters,
        )
        frame["cell_id"] = int(point.cell_id)
        frames.append(frame)
        time.sleep(sleep_seconds)

    if not frames:
        raise RuntimeError("No POWER data was downloaded.")
    return clean_power_daily(pd.concat(frames, ignore_index=True), parameters=parameters)


def clean_power_daily(
    df: pd.DataFrame,
    parameters: list[str] | None = None,
) -> pd.DataFrame:
    """Clean a NASA POWER daily dataframe."""
    selected = parameters or CLIMATE_PARAMETERS
    out = df.copy()
    out["date"] = pd.to_datetime(out["date"])
    for column in ["cell_id", "lat", "lon"]:
        if column in out.columns:
            out[column] = pd.to_numeric(out[column], errors="coerce")
    if "cell_id" in out.columns:
        out["cell_id"] = out["cell_id"].astype("Int64")

    for parameter in selected:
        out[parameter] = pd.to_numeric(out[parameter], errors="coerce")
        out.loc[out[parameter] <= -900, parameter] = pd.NA

    return out.sort_values(["date", "lat", "lon"]).reset_index(drop=True)


def make_3day_power_composites(
    df: pd.DataFrame,
    start_date=None,
    end_date=None,
    parameters: list[str] | None = None,
) -> pd.DataFrame:
    """Aggregate daily NASA POWER rows into 3-day grid-cell composites."""
    selected = parameters or CLIMATE_PARAMETERS
    working = clean_power_daily(df, parameters=selected)
    working = assign_3day_periods(working, start_date=start_date, end_date=end_date)

    out = (
        working.groupby(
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
    return out
