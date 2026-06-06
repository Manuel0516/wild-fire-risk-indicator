# Data Pipeline

This project builds a wildfire-risk training table from three Earth-observation
sources:

- SMAP soil moisture
- NASA POWER climate variables
- FIRMS VIIRS active-fire detections

All sources are aggregated into aligned 3-day windows over the Andalusia bounding
box `(-7.6, 35.7, -1.6, 38.8)`.

## Notebooks

- `01_data_exploration.py`: FIRMS VIIRS active-fire API exploration
- `02_data_moist.py`: SMAP HDF5 inspection, cleaning, and 3-day soil-moisture composites
- `03_data_clima.py`: NASA POWER climate download, plots, and 3-day climate composites
- `04_data_composite.py`: final SMAP + POWER + FIRMS table, train/test splits, and checks

## Scripts

Run these from the project root:

```bash
python scripts/build_smap.py --start-date 2015-01-01 --end-date 2026-06-06 --download
python scripts/build_power.py --start-date 2015-01-01 --end-date 2026-06-06 --download
python scripts/build_firms.py --start-date 2015-01-01 --end-date 2026-06-06 --download
python scripts/build_final_dataset.py
python scripts/check_data.py
```

SMAP raw files are large. `build_smap.py` includes `--delete-downloaded-raw` for
the case where extraction succeeds and you do not want to keep newly downloaded
HDF5 granules.

## Final Schema

Join keys:

- `period_id`
- `period_start`
- `period_end`
- `cell_id`
- `lat`
- `lon`

Feature columns:

- `soil_moisture_mean`
- `soil_moisture_min`
- `soil_moisture_max`
- `smap_n_observations`
- `t2m_mean`
- `t2m_max`
- `wind_mean`
- `wind_max`
- `precipitation_total`
- `humidity_mean`
- `power_n_observations`

Label columns:

- `fire_detected`
- `fire_count`
- `frp_sum`
- `frp_max`

## Splits

- Train: `2015-01-01` through `2022-12-31`
- Test: `2023-01-01` through `2026-06-06`

The current local sample covers July 2024, so it lands in the test split. Full
training data appears after the historical download scripts are run.

## Credentials

FIRMS requires a map key:

```bash
cp .env.example .env
```

Then set:

```text
FIRMS_MAP_KEY=your_key_here
```

SMAP downloads use `earthaccess`, which will prompt for Earthdata authentication
or use credentials configured according to the `earthaccess` documentation.
