"""Create quick diagnostic plots for the processed final dataset."""

from __future__ import annotations

import argparse
from pathlib import Path

from _bootstrap import add_src_to_path

ROOT = add_src_to_path()

from wildfire_risk_indicator.config import get_project_paths  # noqa: E402
from wildfire_risk_indicator.dataset import load_csv  # noqa: E402
from wildfire_risk_indicator.plots import (  # noqa: E402
    plot_feature_timeseries,
    plot_label_balance,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=None)
    parser.add_argument("--output-dir", type=Path, default=None)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    paths = get_project_paths(ROOT)
    dataset_path = args.dataset or paths.final_3day
    output_dir = args.output_dir or paths.processed_dir / "plots"
    df = load_csv(dataset_path)

    plot_label_balance(df, output_dir / "label_balance.png")
    plot_feature_timeseries(df, output_dir / "feature_timeseries.png")
    print(f"Saved plots to {output_dir}")


if __name__ == "__main__":
    main()
