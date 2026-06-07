# Wild Fire Risk Indicator

A small step-by-step workspace for learning how to obtain, inspect, visualize, and
clean wildfire-related Earth observation data.

The first goal is not to build a full application. The first goal is to learn the data.

## Current Focus

- Use `earthaccess`
- Explore available datasets
- Download or open a small sample
- Visualize what the data looks like
- Keep notes about what each file contains

## Structure

- `src/`: reusable code later
- `analysis/marimo/`: interactive data exploration
- `data/raw/`: original downloaded files
- `data/interim/`: temporary working files
- `data/processed/`: cleaned data later
- `docs/`: notes
- `scripts/`: small helper scripts later
- `frontend/`, `paper/`, `tests/`: placeholders for later

## Development

Create the environment:

```bash
conda env create -f environment.yml
conda activate wildfire-risk-indicator
```

Open the first marimo notebook:

```bash
make notebook
```

## Dashboard

Serve the static frontend:

```bash
make dashboard
```

Then open `http://localhost:5173`.

The dashboard displays a warning if the processed data does not yet reach back to
2015.
