# Wild Fire Risk Indicator

A small step-by-step workspace for learning how to obtain, inspect, visualize, and
clean wildfire-related Earth observation data. The project now has a reusable
pipeline for preparing 3-day wildfire-risk training and testing datasets.

The current modeling target is a FIRMS-derived fire label for each grid cell and
3-day period.

## Current Focus

- Download and extract SMAP soil moisture
- Download NASA POWER climate variables on the SMAP grid
- Download FIRMS VIIRS active-fire detections
- Aggregate all sources into aligned 3-day windows
- Create train/test CSVs for modeling
- Expose processed data through a small FastAPI skeleton

## Structure

- `src/`: reusable pipeline and API code
- `analysis/marimo/`: interactive data exploration
- `data/raw/`: original downloaded files
- `data/interim/`: temporary working files
- `data/processed/`: final model-ready CSV files
- `docs/`: pipeline and API documentation
- `scripts/`: command-line pipeline steps
- `frontend/`, `paper/`, `tests/`: placeholders for later

## Development

Create the environment:

```bash
conda env create -f environment.yml
conda activate wildfire-risk-indicator
```

Copy the environment template and add your FIRMS key:

```bash
cp .env.example .env
```

Open the final marimo notebook:

```bash
make notebook-final
```

## Pipeline

The full historical workflow is scripted. SMAP raw HDF5 files are large, so run
downloads thoughtfully.

```bash
python scripts/build_smap.py --start-date 2015-01-01 --end-date 2026-06-06 --download
python scripts/build_power.py --start-date 2015-01-01 --end-date 2026-06-06 --download
python scripts/build_firms.py --start-date 2015-01-01 --end-date 2026-06-06 --download
python scripts/build_final_dataset.py
python scripts/check_data.py
```

For the current local sample data, you can build the processed files without
downloading:

```bash
make build-final
make check-data
```

## API

Run the API skeleton:

```bash
make api
```

The first endpoints are `/health`, `/metadata`, `/grid`, `/features`, and
`/predict`. The prediction endpoint validates input but returns
`model_status: "not_trained"` until a model artifact exists.
