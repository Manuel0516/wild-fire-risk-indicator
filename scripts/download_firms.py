"""Download and clean FIRMS fire detections for a date period.

This script creates two files:

- raw FIRMS data in data/raw/FIRMS
- cleaned FIRMS data in data/interim/FIRMS

Example:
    python scripts/download_firms.py --start-date 2023-01-01 --end-date 2023-01-31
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
    FIRMS_RATE_WINDOW_SECONDS,
    FIRMS_REQUEST_LIMIT,
    FIRMS_SOURCE,
    TEST_END_DATE,
    TRAIN_START_DATE,
    project_paths,
)
from wildfire_risk_indicator.firms import (  # noqa: E402
    clean_firms_dataframe,
    date_chunks,
    download_firms_range,
    save_firms_csv,
)


def parse_args() -> argparse.Namespace:
    """Read command-line options for the FIRMS download."""
    parser = argparse.ArgumentParser(
        description=(
            "Download FIRMS detections to data/raw/FIRMS, then clean them into "
            "data/interim/FIRMS."
        )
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
        "--source",
        default=FIRMS_SOURCE,
        help=f"FIRMS source name. Default: {FIRMS_SOURCE}",
    )
    parser.add_argument(
        "--map-key",
        default=None,
        help="FIRMS map key. If omitted, the script reads FIRMS_MAP_KEY from .env.",
    )
    parser.add_argument(
        "--days-composition",
        type=int,
        default=DAYS_COMPOSITION,
        help=(
            "Number of days grouped together for this project. "
            f"Default: {DAYS_COMPOSITION}"
        ),
    )
    parser.add_argument(
        "--sleep-seconds",
        type=float,
        default=0.2,
        help="Pause between FIRMS requests. Default: 0.2",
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
        help="Print planned chunks and output paths without downloading.",
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Download without per-request progress messages.",
    )
    return parser.parse_args()


def default_output_paths(start_date: str, end_date: str) -> tuple[Path, Path]:
    """Create default output paths for the requested period."""
    paths = project_paths(PROJECT_ROOT)
    file_stem = f"firms_andalusia_{start_date}_to_{end_date}"
    raw_output = paths.raw_firms / f"{file_stem}_raw.csv"
    clean_output = paths.interim_firms / f"{file_stem}_clean.csv"
    return raw_output, clean_output


def main() -> None:
    """Download raw FIRMS data, clean it, and save both CSV files."""
    args = parse_args()
    default_raw_output, default_clean_output = default_output_paths(
        args.start_date,
        args.end_date,
    )
    raw_output = Path(args.raw_output) if args.raw_output else default_raw_output
    clean_output = (
        Path(args.clean_output) if args.clean_output else default_clean_output
    )

    chunks = list(
        date_chunks(
            args.start_date,
            args.end_date,
            days_composition=args.days_composition,
        )
    )
    print(f"FIRMS source: {args.source}")
    print(f"Period: {args.start_date} to {args.end_date}")
    print(f"Requests: {len(chunks)}")
    print(
        "Rate limit: "
        f"{FIRMS_REQUEST_LIMIT} requests per {FIRMS_RATE_WINDOW_SECONDS} seconds"
    )
    print(f"Raw output: {raw_output}")
    print(f"Clean output: {clean_output}")

    if args.dry_run:
        for chunk_start, chunk_end, day_count in chunks:
            print(f"- {chunk_start} to {chunk_end} ({day_count} days)")
        return

    raw = download_firms_range(
        start_date=args.start_date,
        end_date=args.end_date,
        map_key=args.map_key,
        source=args.source,
        days_composition=args.days_composition,
        sleep_seconds=args.sleep_seconds,
        show_progress=not args.quiet,
        root=PROJECT_ROOT,
    )
    raw_path = save_firms_csv(raw, raw_output)

    clean = clean_firms_dataframe(raw)
    clean_path = save_firms_csv(clean, clean_output)

    print(f"Saved {len(raw):,} raw detections to {raw_path}")
    print(f"Saved {len(clean):,} cleaned detections to {clean_path}")


if __name__ == "__main__":
    main()
