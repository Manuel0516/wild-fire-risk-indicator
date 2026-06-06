"""Download FIRMS active-fire detections and build 3-day labels."""

from __future__ import annotations

import argparse
from pathlib import Path

from _bootstrap import add_src_to_path

ROOT = add_src_to_path()

from wildfire_risk_indicator.config import BBOX_ANDALUSIA, TEST_END, get_project_paths  # noqa: E402
from wildfire_risk_indicator.dataset import load_csv  # noqa: E402
from wildfire_risk_indicator.firms import (  # noqa: E402
    assign_nearest_grid_cell,
    clean_firms_daily,
    download_firms_periods,
    get_firms_map_key,
    make_firms_labels,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start-date", default=None)
    parser.add_argument("--end-date", default=None)
    parser.add_argument("--download", action="store_true")
    parser.add_argument("--daily-input", type=Path, default=None)
    parser.add_argument("--daily-output", type=Path, default=None)
    parser.add_argument("--labels-output", type=Path, default=None)
    parser.add_argument("--source", default="VIIRS_SNPP_SP")
    parser.add_argument("--sleep-seconds", type=float, default=0.2)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    paths = get_project_paths(ROOT)
    daily_output = args.daily_output or paths.firms_daily
    labels_output = args.labels_output or paths.firms_3day

    if args.download:
        map_key = get_firms_map_key(ROOT)
        fires = download_firms_periods(
            map_key=map_key,
            start_date=args.start_date or "2015-01-01",
            end_date=args.end_date or TEST_END,
            bbox=BBOX_ANDALUSIA,
            source=args.source,
            sleep_seconds=args.sleep_seconds,
        )
        daily_output.parent.mkdir(parents=True, exist_ok=True)
        fires.to_csv(daily_output, index=False)
    else:
        daily_input = args.daily_input or daily_output
        if daily_input.exists():
            fires = clean_firms_daily(load_csv(daily_input))
        else:
            fires = clean_firms_daily(load_csv(paths.firms_daily)) if paths.firms_daily.exists() else clean_firms_daily(load_csv_empty())

    grid_periods = load_csv(paths.power_3day)[
        ["period_id", "period_start", "period_end", "cell_id", "lat", "lon"]
    ]
    label_start_date = args.start_date or grid_periods["period_start"].min()
    label_end_date = args.end_date or grid_periods["period_end"].max()
    grid = grid_periods[["cell_id", "lat", "lon"]].drop_duplicates()
    fires_with_grid = assign_nearest_grid_cell(fires, grid)
    labels = make_firms_labels(
        fires_with_grid,
        grid_periods=grid_periods,
        start_date=label_start_date,
        end_date=label_end_date,
    )
    labels_output.parent.mkdir(parents=True, exist_ok=True)
    labels.to_csv(labels_output, index=False)

    print(labels.head())
    print(labels.shape)
    print(f"Saved FIRMS labels to {labels_output}")


def load_csv_empty():
    import pandas as pd

    return pd.DataFrame(
        columns=["latitude", "longitude", "acq_date", "frp", "confidence"]
    )


if __name__ == "__main__":
    main()
