"""Final data-composition notebook."""

import marimo

__generated_with = "0.23.6"
app = marimo.App()


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # 04 Final training and testing dataset

    This notebook combines the work from the previous notebooks into one final
    3-day dataset for wildfire-risk modeling.

    Inputs:

    - `data/interim/smap_andalusia_3day.csv`
    - `data/interim/power_andalusia_3day.csv`
    - `data/interim/firms_andalusia_3day.csv`, if available

    Outputs:

    - `data/processed/final_3day.csv`
    - `data/processed/train_3day.csv`
    - `data/processed/test_3day.csv`

    The training split is 2015-01-01 through 2022-12-31. The testing split is
    2023-01-01 through 2026-06-06. The current local data only covers a short 2024
    sample, so the notebook will create a test-only sample until the full download
    scripts are run.
    """)
    return


@app.cell
def _():
    from pathlib import Path
    import sys

    import marimo as mo
    import pandas as pd
    import matplotlib.pyplot as plt

    PROJECT_ROOT = Path(__file__).resolve().parents[2]
    SRC_DIR = PROJECT_ROOT / "src"
    if str(SRC_DIR) not in sys.path:
        sys.path.insert(0, str(SRC_DIR))

    from wildfire_risk_indicator.config import get_project_paths
    from wildfire_risk_indicator.dataset import (
        FEATURE_COLUMNS,
        LABEL_COLUMNS,
        build_final_dataset,
        dataset_quality_summary,
        load_csv,
        save_dataset_outputs,
    )

    return (
        FEATURE_COLUMNS,
        LABEL_COLUMNS,
        build_final_dataset,
        dataset_quality_summary,
        get_project_paths,
        load_csv,
        mo,
        pd,
        plt,
        save_dataset_outputs,
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Paths and split policy

    The notebook uses the shared path helper from `src/wildfire_risk_indicator`.
    This keeps the notebook, scripts, and API pointed at the same files.

    The final dataset uses 3-day windows. Each row means:

    ```text
    one grid cell during one 3-day time window
    ```

    The model target is `fire_detected`, which comes from FIRMS. If FIRMS labels are
    not available yet, the notebook creates zero labels so the pipeline remains
    runnable. Once `scripts/build_firms.py --download` has been run, this notebook
    will use the real labels.
    """)
    return


@app.cell
def _(get_project_paths):
    paths = get_project_paths()

    source_paths = {
        "smap_3day": paths.smap_3day,
        "power_3day": paths.power_3day,
        "firms_3day": paths.firms_3day,
        "final_3day": paths.final_3day,
        "train_3day": paths.train_3day,
        "test_3day": paths.test_3day,
    }

    source_paths
    return paths, source_paths


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Load the 3-day source tables

    SMAP provides soil-moisture features. NASA POWER provides climate features.
    FIRMS provides active-fire labels.

    The FIRMS table is optional at this point because the project currently has only
    the SMAP and POWER sample files. The final script will still create a label
    table with zeros when FIRMS data is missing.
    """)
    return


@app.cell
def _(load_csv, paths, pd):
    smap_3day = load_csv(paths.smap_3day)
    power_3day = load_csv(paths.power_3day)

    if paths.firms_3day.exists():
        firms_3day = load_csv(paths.firms_3day)
        firms_status = "loaded"
    else:
        firms_3day = pd.DataFrame()
        firms_status = "missing; using zero labels"

    source_summary = pd.DataFrame(
        {
            "table": ["SMAP", "POWER", "FIRMS"],
            "rows": [len(smap_3day), len(power_3day), len(firms_3day)],
            "status": ["loaded", "loaded", firms_status],
        }
    )

    source_summary
    return firms_3day, power_3day, smap_3day, source_summary


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Build the final feature and label table

    The final table joins SMAP and POWER on:

    - `period_id`
    - `period_start`
    - `period_end`
    - `lat`
    - `lon`

    Then it adds FIRMS label columns:

    - `fire_detected`
    - `fire_count`
    - `frp_sum`
    - `frp_max`

    The join uses rows that have both SMAP and POWER features. This avoids training
    on rows with missing core inputs.
    """)
    return


@app.cell
def _(build_final_dataset, firms_3day, power_3day, smap_3day):
    final_3day = build_final_dataset(
        smap_3day=smap_3day,
        power_3day=power_3day,
        firms_3day=firms_3day,
    )

    final_3day.head()
    return (final_3day,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Save final, train, and test CSVs

    This cell writes the processed files used by modeling and the API.

    With the current 2024 sample data, `train_3day.csv` will be empty because the
    training period ends in 2022. That is expected. After downloading 2015-2022
    data, the training file will fill in automatically.
    """)
    return


@app.cell
def _(final_3day, paths, save_dataset_outputs):
    train_3day, test_3day = save_dataset_outputs(
        final_3day,
        final_path=paths.final_3day,
        train_path=paths.train_3day,
        test_path=paths.test_3day,
    )

    print(f"Saved final dataset to {paths.final_3day}")
    print(f"Saved train dataset to {paths.train_3day}")
    print(f"Saved test dataset to {paths.test_3day}")
    print(f"Train rows: {len(train_3day)}")
    print(f"Test rows: {len(test_3day)}")
    return test_3day, train_3day


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Check the final dataset

    These summaries catch common problems before modeling:

    - unexpected row counts
    - missing feature values
    - missing labels
    - all rows landing in the wrong split
    """)
    return


@app.cell
def _(dataset_quality_summary, final_3day, pd, test_3day, train_3day):
    final_summary = dataset_quality_summary(final_3day)
    split_summary = pd.DataFrame(
        {
            "split": ["train", "test"],
            "rows": [len(train_3day), len(test_3day)],
            "fire_positive_rows": [
                int(train_3day["fire_detected"].sum()) if not train_3day.empty else 0,
                int(test_3day["fire_detected"].sum()) if not test_3day.empty else 0,
            ],
        }
    )

    final_summary, split_summary
    return final_summary, split_summary


@app.cell
def _(FEATURE_COLUMNS, final_3day, pd):
    missing_feature_summary = pd.DataFrame(
        {
            "feature": FEATURE_COLUMNS,
            "missing_values": [final_3day[column].isna().sum() for column in FEATURE_COLUMNS],
        }
    )

    missing_feature_summary
    return (missing_feature_summary,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Plot feature behavior and labels

    The first plot shows area-average 3-day soil moisture, temperature, wind,
    precipitation, and humidity. The second plot shows the balance between fire and
    no-fire labels.

    If all labels are `0`, that means FIRMS labels have not been downloaded yet or
    no active-fire detections were found in the local sample period.
    """)
    return


@app.cell
def _(final_3day, plt):
    period_mean = (
        final_3day.groupby("period_start", as_index=False)
        .agg(
            soil_moisture_mean=("soil_moisture_mean", "mean"),
            t2m_max=("t2m_max", "mean"),
            wind_max=("wind_max", "mean"),
            precipitation_total=("precipitation_total", "mean"),
            humidity_mean=("humidity_mean", "mean"),
            fire_detected=("fire_detected", "sum"),
        )
        .sort_values("period_start")
    )

    _fig, _axes = plt.subplots(3, 1, figsize=(10, 9), constrained_layout=True)
    _axes[0].plot(period_mean["period_start"], period_mean["soil_moisture_mean"], marker="o")
    _axes[0].set_title("3-day soil moisture")
    _axes[0].set_ylabel("Mean soil moisture")

    _axes[1].plot(period_mean["period_start"], period_mean["t2m_max"], marker="o", label="Max temp")
    _axes[1].plot(period_mean["period_start"], period_mean["wind_max"], marker="o", label="Max wind")
    _axes[1].set_title("3-day climate stress")
    _axes[1].legend()

    _axes[2].bar(period_mean["period_start"], period_mean["fire_detected"], label="Fire rows")
    _axes[2].plot(period_mean["period_start"], period_mean["precipitation_total"], color="#4979a8", marker="o", label="Rain")
    _axes[2].set_title("Fire labels and precipitation")
    _axes[2].legend()

    for _ax in _axes:
        _ax.grid(alpha=0.3)
        _ax.tick_params(axis="x", rotation=35)

    plt.show()
    return (period_mean,)


@app.cell
def _(final_3day, plt):
    label_counts = final_3day["fire_detected"].value_counts().sort_index()

    _fig, _ax = plt.subplots(figsize=(6, 4), constrained_layout=True)
    _ax.bar(["No fire", "Fire"], [label_counts.get(0, 0), label_counts.get(1, 0)])
    _ax.set_title("FIRMS label balance")
    _ax.set_ylabel("Grid-cell windows")
    plt.show()
    return (label_counts,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## How to build the full historical dataset

    The notebook reads existing files. To create the full 2015-2026 dataset, run the
    scripts from the project root:

    ```bash
    python scripts/build_smap.py --start-date 2015-01-01 --end-date 2026-06-06 --download
    python scripts/build_power.py --start-date 2015-01-01 --end-date 2026-06-06 --download
    python scripts/build_firms.py --start-date 2015-01-01 --end-date 2026-06-06 --download
    python scripts/build_final_dataset.py
    python scripts/check_data.py
    ```

    SMAP raw HDF5 files are large. Use `--delete-downloaded-raw` with
    `build_smap.py` only when you are confident the extracted CSVs were created
    correctly.
    """)
    return


if __name__ == "__main__":
    app.run()
