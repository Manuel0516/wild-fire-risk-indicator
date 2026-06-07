"""Second data exploration notebook."""

import marimo

__generated_with = "0.23.6"
app = marimo.App()


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # 02 SMAP soil-moisture exploration

    This notebook turns raw NASA SMAP HDF5 granules into small CSV files that are
    easier to use in the rest of the wildfire-risk project.

    The workflow is:

    1. Define the study area and the folders used by the project.
    2. Optionally download SMAP granules with `earthaccess`.
    3. Open one HDF5 file with `h5py` and inspect its internal structure.
    4. Read the soil-moisture, latitude, and longitude arrays.
    5. Clean invalid values and crop the data to Andalusia.
    6. Save a daily table to `data/interim/smap_andalusia_daily.csv`.
    7. Aggregate the daily table into 3-day composites saved as
       `data/interim/smap_andalusia_3day.csv`.

    Read the markdown cells first, then run the code cells from top to bottom.
    Most cells either define a helper function or create one dataset that the next
    cells use.
    """)
    return


@app.cell
def _():
    from pathlib import Path

    import earthaccess
    import marimo as mo
    import numpy as np
    import pandas as pd
    import matplotlib.pyplot as plt

    import re
    import h5py

    return Path, earthaccess, h5py, mo, np, pd, plt, re


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## How to use this marimo notebook

    `marimo` notebooks are Python files made of reactive cells. A few practical
    habits make them easier to use:

    - Open this notebook from the project root with:

      ```bash
      marimo edit analysis/marimo/02_data_moist.py
      ```

    - If a cell defines a variable, later cells can use that variable by name.
    - When you edit and run a cell, marimo knows which later cells depend on it.
    - Markdown cells explain the purpose of each step; code cells do the work.
    - To change the study area or date range, edit the parameter cell below.
    - To download data, switch `DOWNLOAD` from `False` to `True`, run that cell,
      and follow the Earthdata login prompts if needed.

    The code uses these main tools:

    | Tool | Role in this notebook |
    | --- | --- |
    | `earthaccess` | Search and download NASA Earthdata files |
    | `h5py` | Open SMAP HDF5 files and read arrays inside them |
    | `numpy` | Clean and mask array values efficiently |
    | `pandas` | Build tabular CSV outputs |
    | `matplotlib` | Make quick sanity-check plots |
    | `pathlib.Path` | Build readable file paths |
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 02.1 SMAP L-band soil moisture

    SMAP is NASA's Soil Moisture Active Passive mission. For this notebook we use
    the Level 3 enhanced passive soil-moisture product, identified by the short
    name `SPL3SMP_E`.

    The useful field for this first pass is:

    ```text
    Soil_Moisture_Retrieval_Data_AM/soil_moisture
    ```

    The product is stored as HDF5, which is different from a CSV file. An HDF5 file
    is more like a folder tree: it contains groups, and each group contains named
    datasets. We use `h5py.File(...)` to open the file and then access datasets by
    their internal path.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Set paths, bounding box, and download options

    The project keeps original downloaded files in `data/raw/` and intermediate
    cleaned files in `data/interim/`.

    The bounding box is written in the same order used by many Earth-observation
    APIs:

    ```text
    west, south, east, north
    ```

    Because longitude comes before latitude, the Andalusia bounding box below means:

    - west longitude: `-7.6`
    - south latitude: `35.7`
    - east longitude: `-1.6`
    - north latitude: `38.8`

    Leave `DOWNLOAD = False` when you already have `.h5` files in
    `data/raw/smap`. Change it to `True` when you want this cell to search and
    download from NASA Earthdata.

    Inside `earthaccess.search_data(...)`:

    - `short_name="SPL3SMP_E"` chooses the SMAP Level 3 enhanced passive product.
    - `version="006"` chooses the product version.
    - `temporal=(...)` chooses the date window to download.
    - `bounding_box=BBOX_ANDALUSIA` keeps the search focused on this study area.
    """)
    return


@app.cell
def _(Path, earthaccess):
    # This file lives in analysis/marimo/, so parents[2] is the project root.
    PROJECT_ROOT = Path(__file__).resolve().parents[2]
    DATA_DIR = PROJECT_ROOT / "data" / "raw" / "smap"
    INTERIM_DIR = PROJECT_ROOT / "data" / "interim"

    # Andalusia bounding box: west, south, east, north
    BBOX_ANDALUSIA = (-7.6, 35.7, -1.6, 38.8)

    DOWNLOAD = False

    if DOWNLOAD:
        earthaccess.login()

        results = earthaccess.search_data(
            short_name="SPL3SMP_E",
            version="006",
            temporal=("2024-07-01", "2024-07-10"),
            bounding_box=BBOX_ANDALUSIA,
        )

        print(f"Found {len(results)} granules")

        files = earthaccess.download(
            results,
            local_path=str(DATA_DIR),
        )

        print(f"Downloaded {len(files)} files")
    return BBOX_ANDALUSIA, DATA_DIR, INTERIM_DIR, PROJECT_ROOT


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Inspect one raw SMAP file

    Before reading values into a dataframe, inspect one file to learn its internal
    structure.

    `DATA_DIR.glob("*.h5")` finds all HDF5 files in `data/raw/smap`.
    `sorted(...)` makes the order stable, so the same file is picked each time.
    `f.visit(show)` walks through the HDF5 tree and prints every group or dataset
    path. This is a useful trick whenever you receive a new Earth-observation file
    and do not yet know what is inside it.
    """)
    return


@app.cell
def _(DATA_DIR, h5py):
    files_smap = sorted(DATA_DIR.glob("*.h5"))

    if not files_smap:
        raise FileNotFoundError("No SMAP .h5 files found in data/raw/smap")

    sample_smap_path = files_smap[0]
    print(sample_smap_path)

    with h5py.File(sample_smap_path, "r") as f:
        def show(name):
            print(name)

        f.visit(show)
    return (sample_smap_path,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Preview one granule

    This cell reads three arrays from the sample HDF5 file:

    - `soil_moisture`: volumetric soil moisture in cubic meters of water per cubic
      meter of soil (`m^3/m^3`)
    - `latitude`: latitude for each grid cell
    - `longitude`: longitude for each grid cell

    SMAP uses negative fill values for invalid retrievals. The line
    `np.where(sm < 0, np.nan, sm)` replaces those invalid values with `NaN`, which
    tells pandas, numpy, and matplotlib to treat them as missing data.

    The plot is a quick visual check, not the final dataset. If the colors look
    reasonable and the points appear in the expected geographic area, the file is
    being read correctly.
    """)
    return


@app.cell
def _(h5py, np, plt, sample_smap_path):
    with h5py.File(sample_smap_path, "r") as file:
        sm = file["Soil_Moisture_Retrieval_Data_AM/soil_moisture"][:]
        lat = file["Soil_Moisture_Retrieval_Data_AM/latitude"][:]
        lon = file["Soil_Moisture_Retrieval_Data_AM/longitude"][:]

    # Remove invalid values
    sm = np.where(sm < 0, np.nan, sm)

    plt.figure(figsize=(8, 5))
    plt.scatter(lon, lat, c=sm, s=2)
    plt.colorbar(label="Soil moisture [$m^3/m^3$]")
    plt.xlabel("Longitude")
    plt.ylabel("Latitude")
    plt.title("SMAP Soil Moisture")
    plt.show()
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Helper: extract the date from a filename

    Each SMAP filename contains a date in `YYYYMMDD` format, for example:

    ```text
    SMAP_L3_SM_P_E_20240709_R19240_002.h5
    ```

    The helper below uses a regular expression to find the 8-digit date between
    underscores. It returns a `pandas.Timestamp`, which is easier to sort, group,
    and compare than a plain string.

    Why make this a function? Because the same logic is needed for every file. A
    small helper also makes the later data-loading code easier to read.
    """)
    return


@app.cell
def _(Path, pd, re):

    def extract_date_from_filename(path: Path) -> pd.Timestamp:
        """Read the YYYYMMDD date embedded in a SMAP filename."""
        match = re.search(r"_(\d{8})_", path.name)

        if match is None:
            raise ValueError(f"Could not extract date from filename: {path.name}")

        return pd.to_datetime(match.group(1), format="%Y%m%d")

    return (extract_date_from_filename,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Convert one HDF5 granule into a dataframe

    `read_smap_file(...)` is the central reader for this notebook. It does four
    things:

    1. Opens one `.h5` file with `h5py`.
    2. Reads the soil-moisture, latitude, longitude, and optional quality-flag
       arrays.
    3. Removes impossible soil-moisture values.
    4. Crops the arrays to the Andalusia bounding box and returns a tidy dataframe.

    A tidy dataframe means each row is one observation and each column is one
    variable:

    | Column | Meaning |
    | --- | --- |
    | `date` | Date read from the SMAP filename |
    | `lat` | Grid-cell latitude |
    | `lon` | Grid-cell longitude |
    | `soil_moisture` | Cleaned SMAP soil moisture |
    | `quality_flag` | Optional retrieval quality flag, if present in the file |

    The boolean `mask` is the key idea. It keeps only points that are inside the
    bounding box and have finite soil-moisture values.
    """)
    return


@app.cell
def _(BBOX_ANDALUSIA, Path, extract_date_from_filename, h5py, np, pd):

    def read_smap_file(path: Path, bbox=BBOX_ANDALUSIA) -> pd.DataFrame:
        """Read one SMAP file, clean it, crop it, and return a dataframe."""
        west, south, east, north = bbox
        date = extract_date_from_filename(path)

        with h5py.File(path, "r") as f:
            group = "Soil_Moisture_Retrieval_Data_AM"

            soil_moisture = f[f"{group}/soil_moisture"][:]
            lat = f[f"{group}/latitude"][:]
            lon = f[f"{group}/longitude"][:]

            # Optional, but recommended if present
            quality_flag = None
            if f"{group}/retrieval_qual_flag" in f:
                quality_flag = f[f"{group}/retrieval_qual_flag"][:]

        # Convert HDF5 datasets to floating numpy arrays so missing values can
        # be represented with np.nan.
        soil_moisture = np.asarray(soil_moisture, dtype=float)
        lat = np.asarray(lat, dtype=float)
        lon = np.asarray(lon, dtype=float)

        # Soil moisture should be between 0 and 1 m^3/m^3. Values outside that
        # range are fill values or physically implausible values for this use.
        soil_moisture[soil_moisture < 0] = np.nan
        soil_moisture[soil_moisture > 1] = np.nan

        # Spatial crop plus missing-value removal. The mask has the same shape
        # as the SMAP arrays, and True means "keep this grid cell."
        mask = (
            (lon >= west) &
            (lon <= east) &
            (lat >= south) &
            (lat <= north) &
            np.isfinite(soil_moisture)
        )

        df = pd.DataFrame({
            "date": date,
            "lat": lat[mask],
            "lon": lon[mask],
            "soil_moisture": soil_moisture[mask],
        })

        if quality_flag is not None:
            df["quality_flag"] = quality_flag[mask]

        return df


    return (read_smap_file,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Build the daily SMAP table

    This step loops over every `.h5` file in `data/raw/smap`, reads each file with
    `read_smap_file(...)`, and concatenates the results into one dataframe.

    The `try`/`except` block keeps the loop moving if one file is corrupt or has an
    unexpected structure. When that happens, the notebook prints which file was
    skipped so you can inspect it later.

    The final sort by `date`, `lat`, and `lon` gives the output a predictable order.
    That makes later comparisons and CSV diffs easier to understand.
    """)
    return


@app.cell
def _(DATA_DIR, pd, read_smap_file):
    def build_smap_dataframe() -> pd.DataFrame:
        """Read all raw SMAP files and combine them into one daily dataframe."""
        files = sorted(DATA_DIR.glob("*.h5"))

        if not files:
            raise FileNotFoundError(f"No .h5 files found in {DATA_DIR}")

        dfs = []

        for file in files:
            print(f"Reading {file.name}")
            try:
                df = read_smap_file(file)
                dfs.append(df)
            except Exception as e:
                print(f"Skipping {file.name}: {e}")

        if not dfs:
            raise RuntimeError("No valid SMAP files were read.")

        out = pd.concat(dfs, ignore_index=True)
        out = out.sort_values(["date", "lat", "lon"]).reset_index(drop=True)

        return out


    return (build_smap_dataframe,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Save the daily CSV

    The daily CSV is the first reusable output from this notebook:

    ```text
    data/interim/smap_andalusia_daily.csv
    ```

    It is still an intermediate file, not the final wildfire-risk dataset. Keeping
    it in `data/interim/` makes the project structure clear:

    - `data/raw/`: original files downloaded from NASA
    - `data/interim/`: cleaned or reshaped files used while developing the method
    - `data/processed/`: final modeling-ready files later

    The printed `head()` and `shape` are basic sanity checks. `shape` is reported as
    `(rows, columns)`.
    """)
    return


@app.cell
def _(INTERIM_DIR, build_smap_dataframe):
    df = build_smap_dataframe()

    output_path = INTERIM_DIR / "smap_andalusia_daily.csv"
    output_path.parent.mkdir(parents=True, exist_ok=True)

    df.to_csv(output_path, index=False)

    print(df.head())
    print(df.shape)
    print(f"Saved to {output_path}")
    return (df,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Plot the daily table

    This plot uses only the first available date from the daily dataframe. Plotting
    one date at a time avoids drawing many repeated grid cells on top of each other.

    The goal is a quick quality check:

    - Do the points fall inside Andalusia?
    - Do the colors vary rather than being all missing or all identical?
    - Are the values in a plausible range between 0 and 1?
    """)
    return


@app.cell
def _(df, plt):
    preview_date = df["date"].min()
    df_preview = df[df["date"] == preview_date]

    plt.figure(figsize=(8, 5))
    plt.scatter(df_preview.lon, df_preview.lat, c=df_preview.soil_moisture, s=50)
    plt.colorbar(label="Soil moisture [$m^3/m^3$]")
    plt.xlabel("Longitude")
    plt.ylabel("Latitude")
    plt.title(f"SMAP Soil Moisture on {preview_date.date()}")
    plt.show()
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Make 3-day soil-moisture composites

    A daily table is useful, but wildfire-risk indicators often work better with a
    short time window. A 3-day composite smooths noisy day-to-day retrievals while
    still staying close to recent conditions.

    The function below:

    1. Converts the `date` column to datetime.
    2. Starts counting from the first date in the table.
    3. Assigns each row to a 3-day `period_id`.
    4. Groups by period and grid cell.
    5. Calculates mean, minimum, maximum, and observation count.

    The latitude and longitude are rounded to 4 decimals before grouping. SMAP grid
    coordinates should repeat exactly, but rounding protects the grouping step from
    tiny floating-point differences.
    """)
    return


@app.cell
def _(INTERIM_DIR, pd):

    INPUT_PATH = INTERIM_DIR / "smap_andalusia_daily.csv"
    OUTPUT_PATH = INTERIM_DIR / "smap_andalusia_3day.csv"


    def make_3day_composites(df: pd.DataFrame) -> pd.DataFrame:
        """Aggregate daily SMAP rows into 3-day grid-cell composites."""
        df = df.copy()

        df["date"] = pd.to_datetime(df["date"])

        # Start counting 3-day periods from the first available date
        start_date = df["date"].min()

        df["days_since_start"] = (df["date"] - start_date).dt.days
        df["period_id"] = df["days_since_start"] // 3
        df["period_start"] = start_date + pd.to_timedelta(df["period_id"] * 3, unit="D")
        df["period_end"] = df["period_start"] + pd.Timedelta(days=2)

        # Important:
        # lat/lon from SMAP grid should repeat exactly.
        # If floating precision causes issues, round them.
        df["lat_round"] = df["lat"].round(4)
        df["lon_round"] = df["lon"].round(4)

        composite = (
            df.groupby(
                ["period_id", "period_start", "period_end", "lat_round", "lon_round"],
                as_index=False,
            )
            .agg(
                soil_moisture_mean=("soil_moisture", "mean"),
                soil_moisture_min=("soil_moisture", "min"),
                soil_moisture_max=("soil_moisture", "max"),
                n_observations=("soil_moisture", "count"),
            )
            .rename(
                columns={
                    "lat_round": "lat",
                    "lon_round": "lon",
                }
            )
        )

        return composite

    return INPUT_PATH, OUTPUT_PATH, make_3day_composites


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Save the 3-day composite CSV

    This cell reads the daily CSV, applies `make_3day_composites(...)`, and writes:

    ```text
    data/interim/smap_andalusia_3day.csv
    ```

    The resulting table has one row per 3-day period and grid cell. The most useful
    columns are:

    | Column | Meaning |
    | --- | --- |
    | `period_start` | First day in the 3-day window |
    | `period_end` | Last day in the 3-day window |
    | `soil_moisture_mean` | Average soil moisture across available days |
    | `soil_moisture_min` | Driest observed value in the window |
    | `soil_moisture_max` | Wettest observed value in the window |
    | `n_observations` | Number of valid daily observations used |
    """)
    return


@app.cell
def _(INPUT_PATH, OUTPUT_PATH, make_3day_composites, pd):
    df_daily = pd.read_csv(INPUT_PATH)

    composite = make_3day_composites(df_daily)

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    composite.to_csv(OUTPUT_PATH, index=False)

    print(composite.head())
    print(composite.shape)
    print(f"Saved to {OUTPUT_PATH}")
    return composite, df_daily


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Plot one 3-day composite

    This final plot checks the aggregated output rather than the raw daily table.
    It uses the first `period_start` in the composite table and colors each grid
    cell by `soil_moisture_mean`.

    When this plot looks sensible, the notebook has completed its main job: the
    project now has a daily soil-moisture CSV and a 3-day composite CSV that can be
    joined with fire detections or weather variables later.
    """)
    return


@app.cell
def _(composite, plt):
    preview_period = composite["period_start"].min()
    composite_preview = composite[composite["period_start"] == preview_period]

    plt.figure(figsize=(8, 5))
    plt.scatter(
        composite_preview.lon,
        composite_preview.lat,
        c=composite_preview.soil_moisture_mean,
        s=50,
    )
    plt.colorbar(label="Mean soil moisture [$m^3/m^3$]")
    plt.xlabel("Longitude")
    plt.ylabel("Latitude")
    plt.title(f"3-day SMAP Soil Moisture Starting {preview_period}")
    plt.show()
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Next steps

    The outputs from this notebook are ready for the next stage of the project.
    Useful follow-up work would be:

    - compare low soil-moisture periods with FIRMS active-fire detections
    - add weather variables such as temperature, wind, and precipitation
    - decide whether the risk indicator should use the daily value, 3-day mean,
      3-day minimum, or a longer rolling window
    - move stable helpers from this notebook into `src/` once the method settles
    """)
    return


if __name__ == "__main__":
    app.run()
