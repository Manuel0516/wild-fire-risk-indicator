"""Plot helpers for notebook and script quality checks."""

from __future__ import annotations

from pathlib import Path

import pandas as pd


def plot_label_balance(df: pd.DataFrame, output_path: Path | None = None):
    """Plot the number of positive and negative fire-label rows."""
    import matplotlib.pyplot as plt

    counts = df["fire_detected"].value_counts().sort_index()
    _fig, _ax = plt.subplots(figsize=(6, 4), constrained_layout=True)
    _ax.bar(["No fire", "Fire"], [counts.get(0, 0), counts.get(1, 0)])
    _ax.set_title("FIRMS label balance")
    _ax.set_ylabel("Grid-cell windows")

    if output_path is not None:
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        plt.savefig(output_path, dpi=160)
    return _fig


def plot_feature_timeseries(df: pd.DataFrame, output_path: Path | None = None):
    """Plot area-average soil moisture, temperature, wind, humidity, and rain."""
    import matplotlib.pyplot as plt

    daily = (
        df.groupby("period_start", as_index=False)
        .agg(
            soil_moisture_mean=("soil_moisture_mean", "mean"),
            t2m_max=("t2m_max", "mean"),
            wind_max=("wind_max", "mean"),
            humidity_mean=("humidity_mean", "mean"),
            precipitation_total=("precipitation_total", "mean"),
        )
        .sort_values("period_start")
    )

    _fig, _axes = plt.subplots(3, 1, figsize=(10, 9), constrained_layout=True)
    _axes[0].plot(daily["period_start"], daily["soil_moisture_mean"], marker="o")
    _axes[0].set_ylabel("Soil moisture")
    _axes[0].set_title("Area-average 3-day soil moisture")

    _axes[1].plot(daily["period_start"], daily["t2m_max"], marker="o", label="Temp")
    _axes[1].plot(daily["period_start"], daily["wind_max"], marker="o", label="Wind")
    _axes[1].set_ylabel("Temp / wind")
    _axes[1].set_title("Area-average 3-day max temperature and wind")
    _axes[1].legend()

    _axes[2].bar(daily["period_start"], daily["precipitation_total"], label="Rain")
    _axes[2].plot(
        daily["period_start"],
        daily["humidity_mean"],
        color="#2f7d6d",
        marker="o",
        label="Humidity",
    )
    _axes[2].set_title("Area-average 3-day precipitation and humidity")
    _axes[2].legend()

    for _ax in _axes:
        _ax.grid(alpha=0.3)
        _ax.tick_params(axis="x", rotation=35)

    if output_path is not None:
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        plt.savefig(output_path, dpi=160)
    return _fig
