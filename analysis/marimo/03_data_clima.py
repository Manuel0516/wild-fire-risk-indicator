"""Third data exploration notebook."""

import marimo

__generated_with = "0.23.6"
app = marimo.App()


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # 03 NASA POWER climate data

    This notebook works with climate variables from the NASA POWER daily point API.
    The goal is to sample weather conditions on the same grid used by the SMAP
    soil-moisture data, then make plots that help us understand the weather during
    the study period.

    The workflow is:

    1. Define the project paths, date range, and climate variables.
    2. Use the SMAP 3-day grid as the set of climate sampling points.
    3. Optionally download NASA POWER data for each grid point.
    4. Load the existing climate CSV from `data/raw/POWER/Clima.csv`.
    5. Clean missing values and convert dates/numbers.
    6. Plot the climate data in several different ways:
       area-average time series, wind/precipitation time series, spatial maps, and
       a relationship plot.
    7. Aggregate the daily climate rows into 3-day composites saved as
       `data/interim/power_andalusia_3day.csv`.

    Run the cells from top to bottom. If the CSV already exists, keep
    `DOWNLOAD_POWER = False` so the notebook reads the local data instead of making
    many API requests.
    """)
    return


@app.cell
def _():
    from pathlib import Path

    import marimo as mo
    import pandas as pd
    import matplotlib.pyplot as plt

    import time
    import requests

    try:
        from tqdm import tqdm
    except ImportError:
        tqdm = lambda iterable, total=None: iterable
    return Path, mo, pd, plt, requests, time, tqdm


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## How to use this notebook

    Open this notebook from the project root with:

    ```bash
    marimo edit analysis/marimo/03_data_clima.py
    ```

    A few practical notes:

    - The notebook is a Python file, but marimo displays it as interactive cells.
    - Variables returned by one cell can be used by later cells.
    - Markdown cells explain the purpose of each step.
    - Plot cells are safe to rerun because they only read the climate dataframe.
    - The download cell is guarded by `DOWNLOAD_POWER`; leave it `False` unless you
      intentionally want to call the NASA POWER API again.

    The main tools are:

    | Tool | Role |
    | --- | --- |
    | `requests` | Calls the NASA POWER API |
    | `tqdm` | Shows progress while downloading many grid points, if installed |
    | `pandas` | Loads, cleans, groups, and summarizes the CSV |
    | `matplotlib` | Creates the plots |
    | `pathlib.Path` | Builds project paths without hard-coding your username |
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Set paths, date range, and climate variables

    The climate data comes from NASA POWER and is saved in:

    ```text
    data/raw/POWER/Clima.csv
    ```

    The SMAP 3-day file is used only to get the grid points. This keeps the climate
    and soil-moisture datasets aligned, which will make it easier to combine them
    later.

    `START_DATE` and `END_DATE` use the date format required by the NASA POWER API:

    ```text
    YYYYMMDD
    ```

    `PLOT_DATE` is a normal readable date string. It controls which day is used for
    the spatial maps.

    `COMPOSITE_START_DATE` controls the first day of the 3-day climate windows.
    Here it is set to `2024-07-02` because the SMAP 3-day composite starts on that
    date. Using the same window start makes the later join much cleaner.
    """)
    return


@app.cell
def _(Path):
    # This file lives in analysis/marimo/, so parents[2] is the project root.
    PROJECT_ROOT = Path(__file__).resolve().parents[2]

    SMAP_GRID_PATH = PROJECT_ROOT / "data" / "interim" / "smap_andalusia_3day.csv"
    POWER_DATA_PATH = PROJECT_ROOT / "data" / "raw" / "POWER" / "Clima.csv"
    POWER_3DAY_PATH = PROJECT_ROOT / "data" / "interim" / "power_andalusia_3day.csv"

    START_DATE = "20240701"
    END_DATE = "20240710"
    PLOT_DATE = "2024-07-10"
    COMPOSITE_START_DATE = "2024-07-02"

    # Keep this False when data/raw/POWER/Clima.csv already exists.
    DOWNLOAD_POWER = False

    PARAMETERS = [
        "T2M_MAX",
        "T2M",
        "WS10M",
        "WS10M_MAX",
        "PRECTOTCORR",
        "RH2M",
    ]

    PARAMETER_LABELS = {
        "T2M_MAX": "Maximum air temperature at 2 m [deg C]",
        "T2M": "Mean air temperature at 2 m [deg C]",
        "WS10M": "Mean wind speed at 10 m [m/s]",
        "WS10M_MAX": "Maximum wind speed at 10 m [m/s]",
        "PRECTOTCORR": "Corrected precipitation [mm/day]",
        "RH2M": "Relative humidity at 2 m [%]",
    }
    return (
        COMPOSITE_START_DATE,
        DOWNLOAD_POWER,
        END_DATE,
        PARAMETERS,
        PLOT_DATE,
        POWER_3DAY_PATH,
        POWER_DATA_PATH,
        SMAP_GRID_PATH,
        START_DATE,
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## What the NASA POWER variables mean

    NASA POWER returns daily climate values for each requested latitude/longitude
    point. In this notebook we request variables that are useful for wildfire risk:

    | Variable | Meaning | Why it matters for fire risk |
    | --- | --- | --- |
    | `T2M_MAX` | Daily maximum air temperature at 2 meters | Hot days dry fuels faster |
    | `T2M` | Daily mean air temperature at 2 meters | General heat conditions |
    | `WS10M` | Daily mean wind speed at 10 meters | Wind helps fire spread |
    | `WS10M_MAX` | Daily maximum wind speed at 10 meters | Gusty days can be dangerous |
    | `PRECTOTCORR` | Corrected daily precipitation | Rain reduces dryness |
    | `RH2M` | Relative humidity at 2 meters | Low humidity dries vegetation |

    The units are important. Temperatures are in degrees Celsius, wind speeds are
    meters per second, precipitation is millimeters per day, and relative humidity
    is a percentage.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Build the weather sampling grid

    The climate CSV should use the same grid cells as the SMAP soil-moisture data.
    To get those points, this helper reads `smap_andalusia_3day.csv`, keeps only
    unique latitude/longitude pairs, sorts them, and assigns a `cell_id`.

    `cell_id` is a simple integer label for each grid point. It is useful later
    because joining datasets by one id is easier than repeatedly matching floating
    latitude and longitude values.
    """)
    return


@app.cell
def _(SMAP_GRID_PATH, pd):
    def get_smap_grid_points() -> pd.DataFrame:
        """Use the SMAP locations as the weather sampling grid."""
        df = pd.read_csv(SMAP_GRID_PATH)

        points = (
            df[["lat", "lon"]]
            .drop_duplicates()
            .sort_values(["lat", "lon"])
            .reset_index(drop=True)
        )

        points["cell_id"] = range(len(points))

        return points


    return (get_smap_grid_points,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Helper: download climate data for one point

    `download_power_point(...)` calls the NASA POWER daily point API for one
    latitude/longitude location.

    The request parameters are:

    - `parameters`: the climate variables listed above
    - `community="AG"`: the agricultural data community
    - `longitude` and `latitude`: the grid point to sample
    - `start` and `end`: the date window in `YYYYMMDD` format
    - `format="JSON"`: return structured data that Python can parse

    The API returns data nested by variable and date. The helper reshapes that into
    a tidy dataframe where each row is one date at one grid point.
    """)
    return


@app.cell
def _(END_DATE, PARAMETERS, START_DATE, pd, requests):
    def download_power_point(lat: float, lon: float) -> pd.DataFrame:
        """Download NASA POWER daily climate data for one latitude/longitude point."""
        url = "https://power.larc.nasa.gov/api/temporal/daily/point"

        params = {
            "parameters": ",".join(PARAMETERS),
            "community": "AG",
            "longitude": lon,
            "latitude": lat,
            "start": START_DATE,
            "end": END_DATE,
            "format": "JSON",
        }

        response = requests.get(url, params=params, timeout=60)
        response.raise_for_status()

        data = response.json()
        parameter_data = data["properties"]["parameter"]

        rows = []

        for date_str in parameter_data[PARAMETERS[0]].keys():
            row = {
                "date": pd.to_datetime(date_str, format="%Y%m%d"),
                "lat": lat,
                "lon": lon,
            }

            for param in PARAMETERS:
                row[param] = parameter_data[param].get(date_str)

            rows.append(row)

        return pd.DataFrame(rows)


    return (download_power_point,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Optional: download the POWER CSV

    This cell can create `data/raw/POWER/Clima.csv`, but it is intentionally guarded
    by `DOWNLOAD_POWER`.

    Downloading one point is quick. Downloading the full SMAP grid takes longer
    because this notebook requests one API response per grid cell. The
    `time.sleep(0.2)` pause is there to avoid hammering the API.

    If `DOWNLOAD_POWER = False`, the cell does not download anything and the later
    cells simply read the existing CSV.
    """)
    return


@app.cell
def _(
    DOWNLOAD_POWER,
    PARAMETERS,
    POWER_DATA_PATH,
    download_power_point,
    get_smap_grid_points,
    pd,
    time,
    tqdm,
):
    power_downloaded = False

    if DOWNLOAD_POWER:
        POWER_DATA_PATH.parent.mkdir(parents=True, exist_ok=True)

        _points = get_smap_grid_points()

        print(f"Downloading NASA POWER data for {len(_points)} points")

        _dfs = []

        for _, _point in tqdm(_points.iterrows(), total=len(_points)):
            try:
                _df_point = download_power_point(_point["lat"], _point["lon"])
                _df_point["cell_id"] = _point["cell_id"]
                _dfs.append(_df_point)

                # Be polite with the API.
                time.sleep(0.2)

            except Exception as e:
                print(f"Failed for lat={_point['lat']}, lon={_point['lon']}: {e}")

        if not _dfs:
            raise RuntimeError("No POWER data was downloaded.")

        _df_power_downloaded = pd.concat(_dfs, ignore_index=True)

        # POWER missing values are sometimes encoded as -999.
        for param in PARAMETERS:
            _df_power_downloaded[param] = pd.to_numeric(
                _df_power_downloaded[param],
                errors="coerce",
            )
            _df_power_downloaded.loc[_df_power_downloaded[param] <= -900, param] = (
                pd.NA
            )

        _df_power_downloaded.to_csv(POWER_DATA_PATH, index=False)

        print(_df_power_downloaded.head())
        print(_df_power_downloaded.shape)
        print(f"Saved to {POWER_DATA_PATH}")
        power_downloaded = True

    power_downloaded
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Load and clean the climate CSV

    This cell reads `Clima.csv` and prepares it for plotting.

    Cleaning steps:

    1. Convert `date` from text to a real datetime column.
    2. Convert climate variables to numeric values.
    3. Replace NASA POWER fill values such as `-999` with missing values.
    4. Sort by date and grid location.

    The dataframe is named `clima` because it is the climate table used by the plot
    cells below.
    """)
    return


@app.cell
def _(PARAMETERS, POWER_DATA_PATH, pd):
    def load_power_climate(path=POWER_DATA_PATH) -> pd.DataFrame:
        """Load, clean, and sort the local NASA POWER climate CSV."""
        if not path.exists():
            raise FileNotFoundError(
                f"Climate CSV not found: {path}. "
                "Set DOWNLOAD_POWER = True or place Clima.csv in data/raw/POWER/."
            )

        df = pd.read_csv(path)
        df["date"] = pd.to_datetime(df["date"])

        for column in ["lat", "lon", "cell_id"]:
            if column in df.columns:
                df[column] = pd.to_numeric(df[column], errors="coerce")

        for param in PARAMETERS:
            df[param] = pd.to_numeric(df[param], errors="coerce")
            df.loc[df[param] <= -900, param] = pd.NA

        df = df.sort_values(["date", "lat", "lon"]).reset_index(drop=True)
        return df


    clima = load_power_climate()

    print(clima.head())
    print(clima.shape)

    clima.head()
    return (clima,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Quick data summary

    Before plotting, check that the data has the expected size and time range.

    The summary below reports:

    - number of rows
    - number of unique grid points
    - first and last date
    - missing values for each climate variable

    This is the first place to look if a plot seems strange. For example, if a
    variable is entirely missing, the issue is probably in the download or cleaning
    step rather than in the plot code.
    """)
    return


@app.cell
def _(PARAMETERS, clima, pd):
    climate_overview = pd.DataFrame(
        {
            "metric": [
                "rows",
                "unique_grid_points",
                "first_date",
                "last_date",
            ],
            "value": [
                len(clima),
                clima[["lat", "lon"]].drop_duplicates().shape[0],
                clima["date"].min().date(),
                clima["date"].max().date(),
            ],
        }
    )

    climate_column_summary = pd.DataFrame(
        {
            "variable": PARAMETERS,
            "missing_values": [clima[param].isna().sum() for param in PARAMETERS],
            "minimum": [clima[param].min() for param in PARAMETERS],
            "mean": [clima[param].mean() for param in PARAMETERS],
            "maximum": [clima[param].max() for param in PARAMETERS],
        }
    )

    climate_column_summary
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Plot 1: daily temperature and humidity over the study area

    The raw climate table has one row per date and grid point. To see how the whole
    study area changes through time, this plot first averages each climate variable
    by date.

    The top panel compares:

    - `T2M`: daily mean temperature
    - `T2M_MAX`: daily maximum temperature

    The bottom panel shows `RH2M`, relative humidity. For wildfire risk, hotter
    days combined with lower humidity are usually more concerning because fine fuels
    can dry quickly.
    """)
    return


@app.cell
def _(PARAMETERS, clima, plt):
    daily_mean = clima.groupby("date", as_index=False)[PARAMETERS].mean()

    _fig, _axes = plt.subplots(2, 1, figsize=(10, 7), constrained_layout=True)

    _axes[0].plot(
        daily_mean["date"],
        daily_mean["T2M"],
        marker="o",
        label="Mean temperature",
    )
    _axes[0].plot(
        daily_mean["date"],
        daily_mean["T2M_MAX"],
        marker="o",
        label="Maximum temperature",
    )
    _axes[0].set_ylabel("Temperature [deg C]")
    _axes[0].set_title("Area-average daily temperature")
    _axes[0].legend()
    _axes[0].grid(alpha=0.3)

    _axes[1].plot(
        daily_mean["date"],
        daily_mean["RH2M"],
        color="#2f7d6d",
        marker="o",
    )
    _axes[1].set_ylabel("Relative humidity [%]")
    _axes[1].set_title("Area-average daily relative humidity")
    _axes[1].grid(alpha=0.3)

    for _ax in _axes:
        _ax.tick_params(axis="x", rotation=35)

    plt.show()
    return (daily_mean,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Plot 2: wind and precipitation over the study area

    Wind and precipitation behave differently, so they are clearer in separate
    panels.

    The top panel compares mean wind speed (`WS10M`) and maximum wind speed
    (`WS10M_MAX`). The bottom panel shows precipitation (`PRECTOTCORR`) as bars
    because rainfall is naturally accumulated by day.

    A dry, windy period is a warning sign for later fire-risk modeling.
    """)
    return


@app.cell
def _(daily_mean, plt):
    _fig, _axes = plt.subplots(2, 1, figsize=(10, 7), constrained_layout=True)

    _axes[0].plot(
        daily_mean["date"],
        daily_mean["WS10M"],
        marker="o",
        label="Mean wind speed",
    )
    _axes[0].plot(
        daily_mean["date"],
        daily_mean["WS10M_MAX"],
        marker="o",
        label="Maximum wind speed",
    )
    _axes[0].set_ylabel("Wind speed [m/s]")
    _axes[0].set_title("Area-average daily wind")
    _axes[0].legend()
    _axes[0].grid(alpha=0.3)

    _axes[1].bar(
        daily_mean["date"],
        daily_mean["PRECTOTCORR"],
        color="#4979a8",
    )
    _axes[1].set_ylabel("Precipitation [mm/day]")
    _axes[1].set_title("Area-average daily precipitation")
    _axes[1].grid(axis="y", alpha=0.3)

    for _ax in _axes:
        _ax.tick_params(axis="x", rotation=35)

    plt.show()
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Plot 3: spatial climate maps for one date

    The time-series plots average the whole region into one value per day. Spatial
    maps show the opposite view: where conditions differ across the study area on a
    single day.

    This cell uses `PLOT_DATE`. If that date is not present in the CSV, the notebook
    automatically falls back to the latest available date.

    Each point is one SMAP grid cell. The color shows the climate variable value at
    that location.
    """)
    return


@app.cell
def _(PLOT_DATE, clima, pd, plt):
    selected_date = pd.to_datetime(PLOT_DATE)
    clima_day = clima[clima["date"] == selected_date].copy()

    if clima_day.empty:
        selected_date = clima["date"].max()
        clima_day = clima[clima["date"] == selected_date].copy()

    _map_variables = [
        ("T2M_MAX", "Max temperature [deg C]", "inferno"),
        ("WS10M_MAX", "Max wind speed [m/s]", "viridis"),
        ("PRECTOTCORR", "Precipitation [mm/day]", "Blues"),
        ("RH2M", "Relative humidity [%]", "YlGnBu"),
    ]

    _fig, _axes = plt.subplots(2, 2, figsize=(12, 8), constrained_layout=True)

    for _ax, (_column, _label, _cmap) in zip(_axes.ravel(), _map_variables):
        _scatter = _ax.scatter(
            clima_day["lon"],
            clima_day["lat"],
            c=clima_day[_column],
            s=18,
            cmap=_cmap,
        )
        _fig.colorbar(_scatter, ax=_ax, label=_label)
        _ax.set_title(_column)
        _ax.set_xlabel("Longitude")
        _ax.set_ylabel("Latitude")
        _ax.grid(alpha=0.2)

    _fig.suptitle(f"NASA POWER climate maps for {selected_date.date()}", fontsize=14)
    plt.show()
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Plot 4: temperature versus humidity

    This relationship plot shows every grid-cell/day observation as one point.
    The x-axis is maximum temperature and the y-axis is relative humidity.

    The plot helps answer a simple question: are the hottest observations also dry?
    Points in the lower-right part of the plot are hotter and less humid, which is
    often the climate combination we care about for fire risk.

    The color shows wind speed, adding a third variable without making the plot too
    complicated.
    """)
    return


@app.cell
def _(clima, plt):
    _fig, _ax = plt.subplots(figsize=(8, 6), constrained_layout=True)

    _scatter = _ax.scatter(
        clima["T2M_MAX"],
        clima["RH2M"],
        c=clima["WS10M_MAX"],
        s=18,
        alpha=0.55,
        cmap="plasma",
    )

    _fig.colorbar(_scatter, ax=_ax, label="Maximum wind speed [m/s]")
    _ax.set_xlabel("Maximum temperature [deg C]")
    _ax.set_ylabel("Relative humidity [%]")
    _ax.set_title("Temperature, humidity, and wind across grid cells")
    _ax.grid(alpha=0.3)
    plt.show()
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Compose climate data into 3-day windows

    The raw NASA POWER table has one row per grid cell per day. For the wildfire
    risk workflow, we also want a 3-day version that lines up with the SMAP
    soil-moisture composite.

    This is why the climate composite uses `COMPOSITE_START_DATE` instead of simply
    starting from the first POWER date. The POWER CSV begins on `2024-07-01`, but
    the SMAP composite begins on `2024-07-02`, so this section drops the extra POWER
    day and creates matching windows:

    | `period_id` | Window |
    | --- | --- |
    | `0` | 2024-07-02 to 2024-07-04 |
    | `1` | 2024-07-05 to 2024-07-07 |
    | `2` | 2024-07-08 to 2024-07-10 |

    The output is saved to:

    ```text
    data/interim/power_andalusia_3day.csv
    ```
    """)
    return


@app.cell
def _(POWER_3DAY_PATH, POWER_DATA_PATH):
    INPUT_DATA = POWER_DATA_PATH
    OUTPUT_DATA = POWER_3DAY_PATH
    return INPUT_DATA, OUTPUT_DATA


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Helper: make the 3-day POWER composite

    `make_3day_power_composites(...)` does the same basic period assignment as the
    SMAP notebook:

    1. Convert `date` to datetime.
    2. Remove rows before `COMPOSITE_START_DATE`.
    3. Count how many days each row is after the start date.
    4. Use integer division by 3 to assign a `period_id`.
    5. Group by period and grid cell.

    The aggregation choices are different for each climate variable:

    | Output column | Source | Aggregation | Reason |
    | --- | --- | --- | --- |
    | `t2m_mean` | `T2M` | mean | average thermal conditions |
    | `t2m_max` | `T2M_MAX` | max | hottest day in the window |
    | `wind_mean` | `WS10M` | mean | typical wind conditions |
    | `wind_max` | `WS10M_MAX` | max | strongest wind event |
    | `precipitation_total` | `PRECTOTCORR` | sum | rainfall accumulates over time |
    | `humidity_mean` | `RH2M` | mean | average moisture in the air |
    | `n_observations` | `T2M` | count | number of valid daily rows used |
    """)
    return


@app.cell
def _(COMPOSITE_START_DATE, PARAMETERS, pd):
    def make_3day_power_composites(
        df: pd.DataFrame,
        start_date=COMPOSITE_START_DATE,
    ) -> pd.DataFrame:
        """Aggregate daily NASA POWER rows into 3-day grid-cell composites."""
        df = df.copy()
        df["date"] = pd.to_datetime(df["date"])

        for column in ["cell_id", "lat", "lon"]:
            df[column] = pd.to_numeric(df[column], errors="coerce")

        df["cell_id"] = df["cell_id"].astype("Int64")

        for param in PARAMETERS:
            df[param] = pd.to_numeric(df[param], errors="coerce")
            df.loc[df[param] <= -900, param] = pd.NA

        start_date = pd.to_datetime(start_date)
        df = df[df["date"] >= start_date].copy()

        # Assign every row to a 3-day period. For example, days 0, 1, and 2
        # after the start date are period 0; days 3, 4, and 5 are period 1.
        df["days_since_start"] = (df["date"] - start_date).dt.days
        df["period_id"] = df["days_since_start"] // 3
        df["period_start"] = start_date + pd.to_timedelta(df["period_id"] * 3, unit="D")
        df["period_end"] = df["period_start"] + pd.Timedelta(days=2)

        # Keep one row per 3-day period and grid cell. The climate variables
        # are summarized according to how each variable behaves over time.
        composite = (
            df.groupby(
                ["period_id", "period_start", "period_end", "cell_id", "lat", "lon"],
                as_index=False,
            )
            .agg(
                t2m_mean=("T2M", "mean"),
                t2m_max=("T2M_MAX", "max"),
                wind_mean=("WS10M", "mean"),
                wind_max=("WS10M_MAX", "max"),
                precipitation_total=("PRECTOTCORR", "sum"),
                humidity_mean=("RH2M", "mean"),
                n_observations=("T2M", "count"),
            )
        )

        return composite


    return (make_3day_power_composites,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Save the 3-day climate CSV

    This cell reads the daily POWER CSV, builds the 3-day composite, and writes the
    result to `data/interim/`.

    The printed `head()` lets you inspect the first rows. The printed shape is
    `(rows, columns)`. With three 3-day periods and 1,485 grid cells, the expected
    row count is:

    ```text
    3 periods * 1,485 grid cells = 4,455 rows
    ```
    """)
    return


@app.cell
def _(INPUT_DATA, OUTPUT_DATA, make_3day_power_composites, pd):
    df_power_daily = pd.read_csv(INPUT_DATA)
    power_3day = make_3day_power_composites(df_power_daily)

    OUTPUT_DATA.parent.mkdir(parents=True, exist_ok=True)
    power_3day.to_csv(OUTPUT_DATA, index=False)

    print(power_3day.head())
    print(power_3day.shape)
    print(f"Saved to {OUTPUT_DATA}")
    return (power_3day,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Check the 3-day climate output

    This final check counts how many grid-cell rows exist in each period. If the
    data is complete, each period should have the same number of rows.

    For this project that should be 1,485 rows per period, matching the number of
    unique SMAP grid cells used for the POWER download.
    """)
    return


@app.cell
def _(power_3day):
    power_3day_period_counts = (
        power_3day.groupby(["period_id", "period_start", "period_end"], as_index=False)
        .size()
        .rename(columns={"size": "grid_cell_rows"})
    )

    power_3day_period_counts
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Next steps

    The daily and 3-day climate files are now ready for the next notebook. The 3-day
    POWER table can be joined with `smap_andalusia_3day.csv` by:

    - `period_id`
    - `period_start`
    - `period_end`
    - `lat`
    - `lon`

    After that join, each grid cell/window can contain both soil-moisture and
    climate conditions.
    """)
    return


if __name__ == "__main__":
    app.run()
