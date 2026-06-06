"""Build final train/test wildfire-risk datasets from 3-day source tables."""

from __future__ import annotations

import argparse
from pathlib import Path

from _bootstrap import add_src_to_path

ROOT = add_src_to_path()

from wildfire_risk_indicator.config import get_project_paths  # noqa: E402
from wildfire_risk_indicator.dataset import (  # noqa: E402
    build_final_dataset,
    dataset_quality_summary,
    load_csv,
    save_dataset_outputs,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--smap", type=Path, default=None)
    parser.add_argument("--power", type=Path, default=None)
    parser.add_argument("--firms", type=Path, default=None)
    parser.add_argument("--final-output", type=Path, default=None)
    parser.add_argument("--train-output", type=Path, default=None)
    parser.add_argument("--test-output", type=Path, default=None)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    paths = get_project_paths(ROOT)

    smap_path = args.smap or paths.smap_3day
    power_path = args.power or paths.power_3day
    firms_path = args.firms or paths.firms_3day

    smap = load_csv(smap_path)
    power = load_csv(power_path)
    firms = load_csv(firms_path) if firms_path.exists() else None

    final = build_final_dataset(smap, power, firms)
    train, test = save_dataset_outputs(
        final,
        final_path=args.final_output or paths.final_3day,
        train_path=args.train_output or paths.train_3day,
        test_path=args.test_output or paths.test_3day,
    )

    print("Final dataset")
    print(dataset_quality_summary(final))
    print("Train rows:", len(train))
    print("Test rows:", len(test))


if __name__ == "__main__":
    main()
