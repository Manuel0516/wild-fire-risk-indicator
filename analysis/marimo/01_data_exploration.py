"""First data exploration notebook."""

import marimo

__generated_with = "0.23.6"
app = marimo.App()


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # 01 Data Exploration

    This notebook starts with a small, practical goal: request VIIRS active-fire
    detections from NASA FIRMS, inspect the returned table, and plot the detections
    on an interactive map.
    """)
    return


@app.cell
def _():
    import os
    from pathlib import Path

    import earthaccess
    import folium
    import marimo as mo
    import pandas as pd
    import numpy as np
    import matplotlib.pyplot as plt

    import re
    import h5py

    return Path, earthaccess, folium, h5py, mo, np, os, pd, plt, re


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 01.1 FIRMS VIIRS active-fire data

    FIRMS provides active-fire detections from satellite instruments. Here we use
    VIIRS because it has relatively fine spatial resolution for active-fire points.

    We are using the FIRMS **area CSV API**:

    ```text
    /api/area/csv/[MAP_KEY]/[SOURCE]/[AREA_COORDINATES]/[DAY_RANGE]/[DATE]
    ```

    The important idea is that we ask for fire detections inside a rectangle:

    ```text
    west,south,east,north
    ```

    Those are longitude/latitude bounds:

    - `west`: minimum longitude
    - `south`: minimum latitude
    - `east`: maximum longitude
    - `north`: maximum latitude

    For historical dates, use a standard processed source such as `VIIRS_SNPP_SP`.
    Near-real-time products such as `VIIRS_SNPP_NRT` are mainly for recent data.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Load the FIRMS map key

    Put your key in `.env` at the project root:

    ```bash
    FIRMS_MAP_KEY=your_key_here
    ```

    This cell loads the key without printing it.
    """)
    return


@app.cell
def _(Path, os):
    def load_env_file(path):
        """Load simple KEY=value lines from a .env file."""
        if not path.exists():
            return

        for line in path.read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue

            key, value = line.split("=", 1)
            key = key.strip().removeprefix("export ").strip()
            value = value.strip().strip("'").strip('"')
            os.environ.setdefault(key, value)

    env_paths = [
        Path.cwd() / ".env",
        Path.cwd() / "analysis" / "marimo" / ".env",
        Path(__file__).with_name(".env"),
    ]

    for env_path in env_paths:
        load_env_file(env_path)

    MAP_KEY = os.getenv("FIRMS_MAP_KEY")

    if MAP_KEY is None:
        checked_paths = ", ".join(str(path) for path in env_paths)
        raise RuntimeError(
            "FIRMS_MAP_KEY was not found. Add FIRMS_MAP_KEY=your_key_here "
            f"to .env. Checked: {checked_paths}"
        )

    key_loaded = True
    key_loaded
    return MAP_KEY, key_loaded


@app.cell(hide_code=True)
def _(key_loaded, mo):
    mo.md(
        f"""
        Key loaded: `{key_loaded}`.

        The notebook does not display the key value.
        """
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Choose the source, date, and area

    The area string is the bounding box sent to FIRMS:

    ```text
    west,south,east,north
    ```

    Examples:

    ```python
    bbox(-7.6, 35.7, -1.6, 38.8)   # Andalusia-ish
    bbox(-10.0, 35.0, 4.5, 44.5)   # Spain-ish
    bbox(-10.0, 34.0, 10.0, 45.0)  # Western Mediterranean
    ```

    Keep the first request small. Once the workflow works, widen the area or increase
    the date range.
    """)
    return


@app.cell
def _():
    def bbox(west, south, east, north):
        """Return a FIRMS bounding-box string: west,south,east,north."""
        return f"{west},{south},{east},{north}"

    source = "VIIRS_SNPP_SP"
    area = bbox(-7.6, 35.7, -1.6, 38.8)
    day_range = 5
    start_date = "2024-07-15"

    firms_request_settings = {
        "source": source,
        "area": area,
        "day_range": day_range,
        "start_date": start_date,
    }

    firms_request_settings
    return area, day_range, source, start_date


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Build the FIRMS API URL

    The URL contains the private map key, so avoid printing the full URL in public
    outputs. For learning/debugging, it is enough to inspect the non-secret request
    settings.
    """)
    return


@app.cell
def _(MAP_KEY, area, day_range, source, start_date):
    def build_firms_area_url(map_key, source, area, day_range, start_date):
        base_url = "https://firms.modaps.eosdis.nasa.gov/api/area/csv"
        return f"{base_url}/{map_key}/{source}/{area}/{day_range}/{start_date}"

    firms_url = build_firms_area_url(
        map_key=MAP_KEY,
        source=source,
        area=area,
        day_range=day_range,
        start_date=start_date,
    )

    firms_request_summary = {
        "source": source,
        "area": area,
        "day_range": day_range,
        "start_date": start_date,
    }

    firms_request_summary
    return (firms_url,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Download the CSV into a dataframe

    FIRMS returns one row per detected active-fire pixel. An empty dataframe can mean:

    - no fires were detected in that area/date window
    - the source does not cover that date
    - the bounding box is too small
    - the map key/request failed
    """)
    return


@app.cell
def _(firms_url, pd):
    fires = pd.read_csv(firms_url)

    fire_row_count = len(fires)
    fire_column_count = len(fires.columns)

    print(f"Rows: {fire_row_count}")
    print(f"Columns: {fire_column_count}")

    fires.head()
    return (fires,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## What the returned columns mean

    Common VIIRS FIRMS columns:

    | Column | Meaning |
    | --- | --- |
    | `latitude` | Latitude of the detected fire pixel center |
    | `longitude` | Longitude of the detected fire pixel center |
    | `bright_ti4` | VIIRS I-4 brightness temperature in Kelvin |
    | `scan` | Approximate pixel size in the scan direction |
    | `track` | Approximate pixel size in the track direction |
    | `acq_date` | Acquisition date |
    | `acq_time` | Acquisition time in UTC, usually HHMM |
    | `satellite` | Satellite platform |
    | `instrument` | Instrument, usually VIIRS |
    | `confidence` | Detection confidence: often `l`, `n`, or `h` |
    | `version` | Processing version/source |
    | `bright_ti5` | VIIRS I-5 brightness temperature in Kelvin |
    | `frp` | Fire Radiative Power in megawatts |
    | `daynight` | `D` for daytime, `N` for nighttime |
    """)
    return


@app.cell
def _(fires, pd):
    if fires.empty:
        fire_column_summary = pd.DataFrame({"message": ["No rows returned for this request."]})
    else:
        fire_column_summary = pd.DataFrame(
            {
                "column": fires.columns,
                "dtype": [str(dtype) for dtype in fires.dtypes],
                "missing_values": fires.isna().sum().to_list(),
            }
    )

    fire_column_summary
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Quick summaries

    These are small checks to understand the data before mapping it.
    """)
    return


@app.cell
def _(fires, pd):
    if fires.empty:
        fire_summary = pd.DataFrame({"message": ["No detections to summarize."]})
    else:
        fire_summary = pd.DataFrame(
            {
                "metric": [
                    "detections",
                    "first_date",
                    "last_date",
                    "mean_frp",
                    "max_frp",
                ],
                "value": [
                    len(fires),
                    fires["acq_date"].min(),
                    fires["acq_date"].max(),
                    round(fires["frp"].mean(), 2),
                    round(fires["frp"].max(), 2),
                ],
            }
        )

    fire_summary
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Plot detections on a map

    The map shows:

    - the requested bounding box in blue
    - one red marker per FIRMS detection
    - marker size scaled roughly by `frp`

    Click or hover over points to inspect date, time, FRP, and confidence.
    """)
    return


@app.cell
def _(area, fires, folium, mo, source, start_date):
    def make_fire_map(fires, area, source, start_date):
        west, south, east, north = [float(value) for value in area.split(",")]
        center = [(south + north) / 2, (west + east) / 2]

        _fire_map = folium.Map(
            location=center,
            zoom_start=6,
            tiles="CartoDB positron",
        )

        folium.Rectangle(
            bounds=[[south, west], [north, east]],
            color="#2454d6",
            weight=2,
            fill=False,
            tooltip="FIRMS query area",
        ).add_to(_fire_map)

        for row in fires.itertuples():
            frp = float(getattr(row, "frp", 1.0))
            radius = max(3, min(frp**0.5, 12))

            tooltip = (
                f"Date: {getattr(row, 'acq_date', 'n/a')}<br>"
                f"UTC time: {getattr(row, 'acq_time', 'n/a')}<br>"
                f"FRP: {getattr(row, 'frp', 'n/a')} MW<br>"
                f"Confidence: {getattr(row, 'confidence', 'n/a')}"
            )

            folium.CircleMarker(
                location=[row.latitude, row.longitude],
                radius=radius,
                color="#9f2f24",
                fill=True,
                fill_color="#ee5a3f",
                fill_opacity=0.68,
                tooltip=tooltip,
            ).add_to(_fire_map)

        return _fire_map

    if fires.empty:
        fire_map_display = mo.md(
            f"""
            No FIRMS detections found for `{source}` in `{area}` starting on
            `{start_date}`.

            Try a wider area, a different date, or a longer `day_range`.
            """
        )
    else:
        _fire_map = make_fire_map(fires=fires, area=area, source=source, start_date=start_date)
        fire_map_display = mo.Html(_fire_map._repr_html_())

    fire_map_display
    return
@app.cell
def _():
    return


if __name__ == "__main__":
    app.run()
