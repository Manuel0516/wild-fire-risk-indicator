"""Final dataset assembly and train/test split helpers."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from wildfire_risk_indicator.config import (
    TEST_END,
    TEST_START,
    TRAIN_END,
    TRAIN_START,
)


JOIN_KEYS = ["period_id", "period_start", "period_end", "lat", "lon"]
FEATURE_COLUMNS = [
    "soil_moisture_mean",
    "soil_moisture_min",
    "soil_moisture_max",
    "smap_n_observations",
    "t2m_mean",
    "t2m_max",
    "wind_mean",
    "wind_max",
    "precipitation_total",
    "humidity_mean",
    "power_n_observations",
]
LABEL_COLUMNS = ["fire_detected", "fire_count", "frp_sum", "frp_max"]


def load_csv(path: Path) -> pd.DataFrame:
    """Load a CSV and parse period date columns when present."""
    df = pd.read_csv(path)
    for column in ["date", "period_start", "period_end"]:
        if column in df.columns:
            df[column] = pd.to_datetime(df[column])
    return df


def add_stable_cell_ids(df: pd.DataFrame) -> pd.DataFrame:
    """Attach stable cell ids based on sorted rounded grid coordinates."""
    out = df.copy()
    out["lat"] = pd.to_numeric(out["lat"], errors="coerce").round(4)
    out["lon"] = pd.to_numeric(out["lon"], errors="coerce").round(4)

    grid = (
        out[["lat", "lon"]]
        .drop_duplicates()
        .sort_values(["lat", "lon"])
        .reset_index(drop=True)
    )
    grid["cell_id"] = range(len(grid))
    return out.merge(grid, on=["lat", "lon"], how="left")


def prepare_smap_features(smap: pd.DataFrame) -> pd.DataFrame:
    """Normalize SMAP 3-day column names and types."""
    out = smap.copy()
    out["period_start"] = pd.to_datetime(out["period_start"])
    out["period_end"] = pd.to_datetime(out["period_end"])
    out["lat"] = pd.to_numeric(out["lat"], errors="coerce").round(4)
    out["lon"] = pd.to_numeric(out["lon"], errors="coerce").round(4)
    if "n_observations" in out.columns and "smap_n_observations" not in out.columns:
        out = out.rename(columns={"n_observations": "smap_n_observations"})
    return out


def prepare_power_features(power: pd.DataFrame) -> pd.DataFrame:
    """Normalize POWER 3-day column names and types."""
    out = power.copy()
    out["period_start"] = pd.to_datetime(out["period_start"])
    out["period_end"] = pd.to_datetime(out["period_end"])
    out["lat"] = pd.to_numeric(out["lat"], errors="coerce").round(4)
    out["lon"] = pd.to_numeric(out["lon"], errors="coerce").round(4)
    if "n_observations" in out.columns and "power_n_observations" not in out.columns:
        out = out.rename(columns={"n_observations": "power_n_observations"})
    return out


def make_zero_fire_labels(grid_periods: pd.DataFrame) -> pd.DataFrame:
    """Create zero fire labels for every row in a grid/period table."""
    labels = grid_periods[
        ["period_id", "period_start", "period_end", "cell_id", "lat", "lon"]
    ].copy()
    labels["fire_detected"] = 0
    labels["fire_count"] = 0
    labels["frp_sum"] = 0.0
    labels["frp_max"] = 0.0
    return labels


def build_final_dataset(
    smap_3day: pd.DataFrame,
    power_3day: pd.DataFrame,
    firms_3day: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Join SMAP features, POWER features, and FIRMS labels into one table."""
    smap = prepare_smap_features(smap_3day)
    power = prepare_power_features(power_3day)

    features = power.merge(
        smap,
        on=JOIN_KEYS,
        how="inner",
        validate="one_to_one",
    )

    if "cell_id" not in features.columns:
        features = add_stable_cell_ids(features)

    if firms_3day is None or firms_3day.empty:
        labels = make_zero_fire_labels(features)
    else:
        labels = firms_3day.copy()
        labels["period_start"] = pd.to_datetime(labels["period_start"])
        labels["period_end"] = pd.to_datetime(labels["period_end"])
        labels["lat"] = pd.to_numeric(labels["lat"], errors="coerce").round(4)
        labels["lon"] = pd.to_numeric(labels["lon"], errors="coerce").round(4)

    out = features.merge(
        labels[["period_id", "period_start", "period_end", "cell_id"] + LABEL_COLUMNS],
        on=["period_id", "period_start", "period_end", "cell_id"],
        how="left",
    )
    out[LABEL_COLUMNS] = out[LABEL_COLUMNS].fillna(
        {"fire_detected": 0, "fire_count": 0, "frp_sum": 0.0, "frp_max": 0.0}
    )
    out["fire_detected"] = out["fire_detected"].astype(int)
    out["fire_count"] = out["fire_count"].astype(int)
    out = out.sort_values(["period_start", "cell_id"]).reset_index(drop=True)
    return out


def split_train_test(
    final_df: pd.DataFrame,
    train_start: str = TRAIN_START,
    train_end: str = TRAIN_END,
    test_start: str = TEST_START,
    test_end: str = TEST_END,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split the final dataset into disjoint train and test windows."""
    df = add_split_column(
        final_df,
        train_start=train_start,
        train_end=train_end,
        test_start=test_start,
        test_end=test_end,
    )
    df["period_start"] = pd.to_datetime(df["period_start"])

    return (
        df[df["split"] == "train"].reset_index(drop=True),
        df[df["split"] == "test"].reset_index(drop=True),
    )


def add_split_column(
    final_df: pd.DataFrame,
    train_start: str = TRAIN_START,
    train_end: str = TRAIN_END,
    test_start: str = TEST_START,
    test_end: str = TEST_END,
) -> pd.DataFrame:
    """Add a split column with train, test, or unused labels."""
    df = final_df.copy()
    df["period_start"] = pd.to_datetime(df["period_start"])

    train_mask = (df["period_start"] >= pd.to_datetime(train_start)) & (
        df["period_start"] <= pd.to_datetime(train_end)
    )
    test_mask = (df["period_start"] >= pd.to_datetime(test_start)) & (
        df["period_start"] <= pd.to_datetime(test_end)
    )

    df["split"] = "unused"
    df.loc[train_mask, "split"] = "train"
    df.loc[test_mask, "split"] = "test"
    return df


def save_dataset_outputs(
    final_df: pd.DataFrame,
    final_path: Path,
    train_path: Path,
    test_path: Path,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Save final, train, and test CSV outputs."""
    final_with_split = add_split_column(final_df)
    train, test = split_train_test(final_with_split)
    final_path.parent.mkdir(parents=True, exist_ok=True)
    final_with_split.to_csv(final_path, index=False)
    train.to_csv(train_path, index=False)
    test.to_csv(test_path, index=False)
    return train, test


def dataset_quality_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Return a compact summary of rows, dates, features, labels, and missingness."""
    if df.empty:
        return pd.DataFrame({"metric": ["rows"], "value": [0]})

    return pd.DataFrame(
        {
            "metric": [
                "rows",
                "grid_cells",
                "first_period",
                "last_period",
                "fire_positive_rows",
                "feature_missing_values",
            ],
            "value": [
                len(df),
                df[["lat", "lon"]].drop_duplicates().shape[0],
                pd.to_datetime(df["period_start"]).min().date(),
                pd.to_datetime(df["period_start"]).max().date(),
                int(df["fire_detected"].sum()) if "fire_detected" in df else 0,
                int(df[FEATURE_COLUMNS].isna().sum().sum()),
            ],
        }
    )
