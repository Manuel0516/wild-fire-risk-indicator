"""Download and clean NASA POWER climate data for a date period.

This script creates two files:

- raw POWER daily data in data/raw/POWER
- cleaned POWER composite data in data/interim/POWER

Example:
    python scripts/download_power.py \
        --grid-csv data/testing/interim/smap_andalusia_3day.csv \
        --start-date 2023-01-01 \
        --end-date 2023-01-31
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_PATH = PROJECT_ROOT / "src"
if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))

from wildfire_risk_indicator.config import (  # noqa: E402
    DAYS_COMPOSITION,
    POWER_COMMUNITY,
    POWER_PARAMETERS,
    TEST_END_DATE,
    TRAIN_START_DATE,
    project_paths,
)
from wildfire_risk_indicator.power import (  # noqa: E402
    clean_power_dataframe,
    download_power_grid,
    load_grid_points,
    save_power_csv,
)


def parse_args() -> argparse.Namespace:
    """Read command-line options for the POWER download."""
    parser = argparse.ArgumentParser(
        description=(
            "Download NASA POWER daily climate data to data/raw/POWER, then clean "
            "and aggregate it into data/interim/POWER."
        )
    )
    parser.add_argument(
        "--grid-csv",
        required=True,
        help="CSV with lat/lon columns defining the grid points to download.",
    )
    parser.add_argument(
        "--start-date",
        default=TRAIN_START_DATE,
        help=f"First date to download, YYYY-MM-DD. Default: {TRAIN_START_DATE}",
    )
    parser.add_argument(
        "--end-date",
        default=TEST_END_DATE,
        help=f"Last date to download, YYYY-MM-DD. Default: {TEST_END_DATE}",
    )
    parser.add_argument(
        "--community",
        default=POWER_COMMUNITY,
        help=f"NASA POWER community. Default: {POWER_COMMUNITY}",
    )
    parser.add_argument(
        "--sleep-seconds",
        type=float,
        default=0.2,
        help="Pause between POWER point requests. Default: 0.2",
    )
    parser.add_argument(
        "--raw-output",
        default=None,
        help="Optional custom raw CSV path.",
    )
    parser.add_argument(
        "--clean-output",
        default=None,
        help="Optional custom cleaned CSV path.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print planned request count and output paths without downloading.",
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Download without per-point progress messages.",
    )
    return parser.parse_args()


def default_output_paths(start_date: str, end_date: str) -> tuple[Path, Path]:
    """Create default output paths for the requested period."""
    paths = project_paths(PROJECT_ROOT)
    file_stem = f"power_andalusia_{start_date}_to_{end_date}"
    raw_output = paths.raw_power / f"{file_stem}_raw.csv"
    clean_output = paths.interim_power / f"{file_stem}_clean.csv"
    return raw_output, clean_output


def main() -> None:
    """Download raw POWER data, clean it, and save both CSV files."""
    args = parse_args()
    default_raw_output, default_clean_output = default_output_paths(
        args.start_date,
        args.end_date,
    )
    raw_output = Path(args.raw_output) if args.raw_output else default_raw_output
    clean_output = (
        Path(args.clean_output) if args.clean_output else default_clean_output
    )

    grid_points = load_grid_points(args.grid_csv)

    print(f"POWER community: {args.community}")
    print(f"Period: {args.start_date} to {args.end_date}")
    print(f"Clean composition: {DAYS_COMPOSITION} days")
    print(f"Grid points: {len(grid_points)}")
    print(f"Parameters: {', '.join(POWER_PARAMETERS)}")
    print(f"Raw output: {raw_output}")
    print(f"Clean output: {clean_output}")

    if args.dry_run:
        return

    raw = download_power_grid(
        grid_points,
        start_date=args.start_date,
        end_date=args.end_date,
        parameters=POWER_PARAMETERS,
        community=args.community,
        sleep_seconds=args.sleep_seconds,
        show_progress=not args.quiet,
    )
    raw_path = save_power_csv(raw, raw_output)

    clean = clean_power_dataframe(
        raw,
        start_date=args.start_date,
        days_composition=DAYS_COMPOSITION,
    )
    clean_path = save_power_csv(clean, clean_output)

    print(f"Saved {len(raw):,} raw climate rows to {raw_path}")
    print(f"Saved {len(clean):,} cleaned composite climate rows to {clean_path}")


if __name__ == "__main__":
    main()
