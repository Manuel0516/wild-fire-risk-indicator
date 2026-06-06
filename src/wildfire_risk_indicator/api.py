"""FastAPI skeleton for wildfire-risk data access and future prediction."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

from wildfire_risk_indicator.config import get_project_paths
from wildfire_risk_indicator.dataset import FEATURE_COLUMNS, LABEL_COLUMNS


app = FastAPI(title="Wildfire Risk Indicator API", version="0.1.0")


class FeatureRow(BaseModel):
    """Feature payload for a future model prediction."""

    lat: float
    lon: float
    period_start: str
    soil_moisture_mean: float
    soil_moisture_min: float
    soil_moisture_max: float
    smap_n_observations: int = Field(ge=0)
    t2m_mean: float
    t2m_max: float
    wind_mean: float
    wind_max: float
    precipitation_total: float
    humidity_mean: float
    power_n_observations: int = Field(ge=0)


class PredictRequest(BaseModel):
    """Prediction request shape for future model integration."""

    rows: list[FeatureRow]


def _load_dataset() -> pd.DataFrame:
    paths = get_project_paths()
    if not paths.final_3day.exists():
        raise HTTPException(
            status_code=404,
            detail=f"Processed dataset not found: {paths.final_3day}",
        )
    df = pd.read_csv(paths.final_3day)
    for column in ["period_start", "period_end"]:
        if column in df.columns:
            df[column] = pd.to_datetime(df[column])
    return df


def _serialize(df: pd.DataFrame) -> list[dict]:
    out = df.copy()
    for column in ["period_start", "period_end"]:
        if column in out.columns:
            out[column] = pd.to_datetime(out[column]).dt.strftime("%Y-%m-%d")
    return out.to_dict(orient="records")


@app.get("/health")
def health() -> dict:
    """Return API and model status."""
    return {"status": "ok", "model_status": "not_trained"}


@app.get("/metadata")
def metadata() -> dict:
    """Return processed dataset metadata."""
    paths = get_project_paths()
    if not paths.final_3day.exists():
        return {
            "dataset_available": False,
            "model_status": "not_trained",
            "path": str(paths.final_3day),
        }

    df = _load_dataset()
    return {
        "dataset_available": True,
        "model_status": "not_trained",
        "rows": int(len(df)),
        "grid_cells": int(df[["lat", "lon"]].drop_duplicates().shape[0]),
        "first_period": pd.to_datetime(df["period_start"]).min().strftime("%Y-%m-%d"),
        "last_period": pd.to_datetime(df["period_start"]).max().strftime("%Y-%m-%d"),
        "feature_columns": FEATURE_COLUMNS,
        "label_columns": LABEL_COLUMNS,
    }


@app.get("/grid")
def grid(
    limit: int = Query(default=500, ge=1, le=5000),
    offset: int = Query(default=0, ge=0),
) -> dict:
    """Return grid points from the processed dataset."""
    df = _load_dataset()
    grid_df = (
        df[["cell_id", "lat", "lon"]]
        .drop_duplicates()
        .sort_values("cell_id")
        .iloc[offset : offset + limit]
    )
    return {"count": int(len(grid_df)), "rows": _serialize(grid_df)}


@app.get("/features")
def features(
    split: Literal["all", "train", "test"] = "all",
    period_start: str | None = None,
    limit: int = Query(default=500, ge=1, le=5000),
    offset: int = Query(default=0, ge=0),
) -> dict:
    """Return processed feature rows with optional split and period filters."""
    df = _load_dataset()
    if split != "all" and "split" in df.columns:
        df = df[df["split"] == split]
    if period_start is not None:
        date = pd.to_datetime(period_start)
        df = df[df["period_start"] == date]

    columns = [
        "split",
        "period_id",
        "period_start",
        "period_end",
        "cell_id",
        "lat",
        "lon",
    ] + FEATURE_COLUMNS + LABEL_COLUMNS
    columns = [column for column in columns if column in df.columns]
    page = df[columns].iloc[offset : offset + limit]
    return {"count": int(len(page)), "rows": _serialize(page)}


@app.post("/predict")
def predict(request: PredictRequest) -> dict:
    """Validate prediction input and return the current model status."""
    return {
        "model_status": "not_trained",
        "message": "No model artifact is available yet.",
        "rows_received": len(request.rows),
        "predictions": [],
    }


def run() -> None:
    """Run the API with uvicorn."""
    import uvicorn

    uvicorn.run("wildfire_risk_indicator.api:app", host="0.0.0.0", port=8000)
