"""Download/extract SMAP data and build 3-day soil-moisture composites."""

from __future__ import annotations

import argparse
from pathlib import Path

from _bootstrap import add_src_to_path

ROOT = add_src_to_path()

from wildfire_risk_indicator.config import BBOX_ANDALUSIA, TEST_END, get_project_paths  # noqa: E402
from wildfire_risk_indicator.smap import (  # noqa: E402
    build_smap_daily_dataframe,
    download_smap_granules,
    make_3day_smap_composites,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start-date", default=None)
    parser.add_argument("--end-date", default=None)
    parser.add_argument("--download", action="store_true")
    parser.add_argument("--delete-downloaded-raw", action="store_true")
    parser.add_argument("--daily-output", type=Path, default=None)
    parser.add_argument("--composite-output", type=Path, default=None)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    paths = get_project_paths(ROOT)
    daily_output = args.daily_output or paths.interim_dir / "smap_andalusia_daily.csv"
    composite_output = args.composite_output or paths.smap_3day

    downloaded_files = []
    if args.download:
        downloaded_files = download_smap_granules(
            output_dir=paths.smap_raw_dir,
            start_date=args.start_date or "2015-01-01",
            end_date=args.end_date or TEST_END,
            bbox=BBOX_ANDALUSIA,
        )
        print(f"Downloaded {len(downloaded_files)} SMAP files")

    daily = build_smap_daily_dataframe(paths.smap_raw_dir, bbox=BBOX_ANDALUSIA)
    daily_output.parent.mkdir(parents=True, exist_ok=True)
    daily.to_csv(daily_output, index=False)

    composite = make_3day_smap_composites(
        daily,
        start_date=args.start_date,
        end_date=args.end_date,
    )
    composite_output.parent.mkdir(parents=True, exist_ok=True)
    composite.to_csv(composite_output, index=False)

    print(daily.head())
    print(composite.head())
    print(f"Saved daily SMAP data to {daily_output}")
    print(f"Saved 3-day SMAP data to {composite_output}")

    if args.delete_downloaded_raw:
        for file in downloaded_files:
            Path(file).unlink(missing_ok=True)
        print(f"Deleted {len(downloaded_files)} newly downloaded raw SMAP files")


if __name__ == "__main__":
    main()
