"""SMAP soil-moisture download, extraction, and composite helpers."""

from __future__ import annotations

from pathlib import Path
import re

import numpy as np
import pandas as pd

from wildfire_risk_indicator.config import BBOX_ANDALUSIA
from wildfire_risk_indicator.dates import assign_3day_periods


SMAP_GROUP = "Soil_Moisture_Retrieval_Data_AM"


def extract_date_from_filename(path: Path) -> pd.Timestamp:
    """Read the YYYYMMDD date embedded in a SMAP filename."""
    match = re.search(r"_(\d{8})_", Path(path).name)
    if match is None:
        raise ValueError(f"Could not extract date from filename: {Path(path).name}")
    return pd.to_datetime(match.group(1), format="%Y%m%d")


def download_smap_granules(
    output_dir: Path,
    start_date: str,
    end_date: str,
    bbox=BBOX_ANDALUSIA,
    short_name: str = "SPL3SMP_E",
    version: str = "006",
) -> list[Path]:
    """Search and download SMAP granules with earthaccess."""
    import earthaccess

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    earthaccess.login()
    results = earthaccess.search_data(
        short_name=short_name,
        version=version,
        temporal=(start_date, end_date),
        bounding_box=bbox,
    )
    files = earthaccess.download(results, local_path=str(output_dir))
    return [Path(path) for path in files]


def read_smap_file(path: Path, bbox=BBOX_ANDALUSIA) -> pd.DataFrame:
    """Read one SMAP HDF5 file, clean it, crop it, and return a dataframe."""
    import h5py

    west, south, east, north = bbox
    date = extract_date_from_filename(path)

    with h5py.File(path, "r") as file:
        soil_moisture = file[f"{SMAP_GROUP}/soil_moisture"][:]
        lat = file[f"{SMAP_GROUP}/latitude"][:]
        lon = file[f"{SMAP_GROUP}/longitude"][:]

        quality_flag = None
        if f"{SMAP_GROUP}/retrieval_qual_flag" in file:
            quality_flag = file[f"{SMAP_GROUP}/retrieval_qual_flag"][:]

    soil_moisture = np.asarray(soil_moisture, dtype=float)
    lat = np.asarray(lat, dtype=float)
    lon = np.asarray(lon, dtype=float)

    soil_moisture[soil_moisture < 0] = np.nan
    soil_moisture[soil_moisture > 1] = np.nan

    mask = (
        (lon >= west)
        & (lon <= east)
        & (lat >= south)
        & (lat <= north)
        & np.isfinite(soil_moisture)
    )

    out = pd.DataFrame(
        {
            "date": date,
            "lat": lat[mask],
            "lon": lon[mask],
            "soil_moisture": soil_moisture[mask],
        }
    )
    if quality_flag is not None:
        out["quality_flag"] = np.asarray(quality_flag)[mask]
    return out


def build_smap_daily_dataframe(raw_dir: Path, bbox=BBOX_ANDALUSIA) -> pd.DataFrame:
    """Read all SMAP HDF5 files from raw_dir into one daily dataframe."""
    files = sorted(Path(raw_dir).glob("*.h5"))
    if not files:
        raise FileNotFoundError(f"No SMAP .h5 files found in {raw_dir}")

    frames = []
    for file in files:
        frames.append(read_smap_file(file, bbox=bbox))

    out = pd.concat(frames, ignore_index=True)
    return out.sort_values(["date", "lat", "lon"]).reset_index(drop=True)


def make_3day_smap_composites(
    df: pd.DataFrame,
    start_date=None,
    end_date=None,
) -> pd.DataFrame:
    """Aggregate daily SMAP rows into 3-day grid-cell composites."""
    working = assign_3day_periods(df, start_date=start_date, end_date=end_date)
    working["lat"] = pd.to_numeric(working["lat"], errors="coerce")
    working["lon"] = pd.to_numeric(working["lon"], errors="coerce")
    working["soil_moisture"] = pd.to_numeric(
        working["soil_moisture"],
        errors="coerce",
    )
    working["lat_round"] = working["lat"].round(4)
    working["lon_round"] = working["lon"].round(4)

    out = (
        working.groupby(
            ["period_id", "period_start", "period_end", "lat_round", "lon_round"],
            as_index=False,
        )
        .agg(
            soil_moisture_mean=("soil_moisture", "mean"),
            soil_moisture_min=("soil_moisture", "min"),
            soil_moisture_max=("soil_moisture", "max"),
            smap_n_observations=("soil_moisture", "count"),
        )
        .rename(columns={"lat_round": "lat", "lon_round": "lon"})
    )
    return out
