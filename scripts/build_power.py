"""Download/build NASA POWER daily climate data and 3-day composites."""

from __future__ import annotations

import argparse
from pathlib import Path

from _bootstrap import add_src_to_path

ROOT = add_src_to_path()

from wildfire_risk_indicator.config import CLIMATE_PARAMETERS, TEST_END, get_project_paths  # noqa: E402
from wildfire_risk_indicator.power import (  # noqa: E402
    clean_power_daily,
    download_power_grid,
    get_grid_points,
    make_3day_power_composites,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start-date", default=None)
    parser.add_argument("--end-date", default=None)
    parser.add_argument("--download", action="store_true")
    parser.add_argument("--daily-input", type=Path, default=None)
    parser.add_argument("--daily-output", type=Path, default=None)
    parser.add_argument("--composite-output", type=Path, default=None)
    parser.add_argument("--sleep-seconds", type=float, default=0.2)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    paths = get_project_paths(ROOT)
    daily_path = args.daily_output or args.daily_input or paths.power_daily
    composite_output = args.composite_output or paths.power_3day
    composite_start = args.start_date
    composite_end = args.end_date

    if not args.download and composite_start is None and paths.smap_3day.exists():
        smap_periods = pd_read_csv(paths.smap_3day)
        composite_start = smap_periods["period_start"].min()
        composite_end = composite_end or smap_periods["period_end"].max()

    if args.download:
        points = get_grid_points(paths.smap_3day)
        daily = download_power_grid(
            points=points,
            start_date=args.start_date or "2015-01-01",
            end_date=args.end_date or TEST_END,
            parameters=CLIMATE_PARAMETERS,
            sleep_seconds=args.sleep_seconds,
        )
        daily_path.parent.mkdir(parents=True, exist_ok=True)
        daily.to_csv(daily_path, index=False)
    else:
        daily = clean_power_daily(pd_read_csv(daily_path), parameters=CLIMATE_PARAMETERS)

    composite = make_3day_power_composites(
        daily,
        start_date=composite_start,
        end_date=composite_end,
        parameters=CLIMATE_PARAMETERS,
    )
    composite_output.parent.mkdir(parents=True, exist_ok=True)
    composite.to_csv(composite_output, index=False)

    print(daily.head())
    print(composite.head())
    print(f"Saved 3-day POWER data to {composite_output}")


def pd_read_csv(path: Path):
    import pandas as pd

    return pd.read_csv(path)


if __name__ == "__main__":
    main()
