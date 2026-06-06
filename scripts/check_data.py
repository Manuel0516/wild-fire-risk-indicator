"""Run quick data-quality checks for processed wildfire-risk datasets."""

from __future__ import annotations

import argparse
from pathlib import Path

from _bootstrap import add_src_to_path

ROOT = add_src_to_path()

from wildfire_risk_indicator.config import get_project_paths  # noqa: E402
from wildfire_risk_indicator.dataset import (  # noqa: E402
    FEATURE_COLUMNS,
    LABEL_COLUMNS,
    dataset_quality_summary,
    load_csv,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=None)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    paths = get_project_paths(ROOT)
    dataset_path = args.dataset or paths.final_3day
    df = load_csv(dataset_path)

    required = ["period_start", "period_end", "lat", "lon"] + FEATURE_COLUMNS + LABEL_COLUMNS
    missing = [column for column in required if column not in df.columns]
    if missing:
        raise SystemExit(f"Missing required columns: {missing}")

    print(dataset_quality_summary(df))
    print("Missing values by feature:")
    print(df[FEATURE_COLUMNS].isna().sum())
    print("Label counts:")
    print(df["fire_detected"].value_counts(dropna=False))


if __name__ == "__main__":
    main()
