import pandas as pd

from wildfire_risk_indicator.dataset import build_final_dataset, split_train_test
from wildfire_risk_indicator.firms import (
    assign_nearest_grid_cell,
    make_firms_labels,
)


def test_firms_detection_maps_to_nearest_grid_and_labels():
    grid_periods = pd.DataFrame(
        {
            "period_id": [0, 0],
            "period_start": pd.to_datetime(["2024-07-02", "2024-07-02"]),
            "period_end": pd.to_datetime(["2024-07-04", "2024-07-04"]),
            "cell_id": [0, 1],
            "lat": [35.7, 36.0],
            "lon": [-5.8, -5.0],
        }
    )
    fires = pd.DataFrame(
        {
            "acq_date": pd.to_datetime(["2024-07-03"]),
            "latitude": [35.71],
            "longitude": [-5.79],
            "frp": [12.5],
        }
    )

    mapped = assign_nearest_grid_cell(
        fires,
        grid_periods[["cell_id", "lat", "lon"]].drop_duplicates(),
    )
    labels = make_firms_labels(mapped, grid_periods, start_date="2024-07-02")

    positive = labels[labels["cell_id"] == 0].iloc[0]
    negative = labels[labels["cell_id"] == 1].iloc[0]
    assert positive["fire_detected"] == 1
    assert positive["fire_count"] == 1
    assert positive["frp_sum"] == 12.5
    assert negative["fire_detected"] == 0


def test_final_dataset_join_and_split_no_2023_leakage():
    smap = pd.DataFrame(
        {
            "period_id": [0, 1],
            "period_start": ["2022-12-30", "2023-01-02"],
            "period_end": ["2023-01-01", "2023-01-04"],
            "lat": [35.7, 35.7],
            "lon": [-5.8, -5.8],
            "soil_moisture_mean": [0.1, 0.2],
            "soil_moisture_min": [0.1, 0.2],
            "soil_moisture_max": [0.1, 0.2],
            "smap_n_observations": [1, 1],
        }
    )
    power = pd.DataFrame(
        {
            "period_id": [0, 1],
            "period_start": ["2022-12-30", "2023-01-02"],
            "period_end": ["2023-01-01", "2023-01-04"],
            "cell_id": [0, 0],
            "lat": [35.7, 35.7],
            "lon": [-5.8, -5.8],
            "t2m_mean": [20, 21],
            "t2m_max": [30, 31],
            "wind_mean": [2, 3],
            "wind_max": [5, 6],
            "precipitation_total": [0, 0],
            "humidity_mean": [40, 41],
            "power_n_observations": [3, 3],
        }
    )

    final = build_final_dataset(smap, power)
    train, test = split_train_test(final)

    assert len(final) == 2
    assert pd.to_datetime(train["period_start"]).max() < pd.to_datetime("2023-01-01")
    assert pd.to_datetime(test["period_start"]).min() >= pd.to_datetime("2023-01-01")
    assert "fire_detected" in final.columns
