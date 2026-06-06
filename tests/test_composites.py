import pandas as pd

from wildfire_risk_indicator.power import make_3day_power_composites
from wildfire_risk_indicator.smap import make_3day_smap_composites


def test_power_composite_aggregates_expected_values():
    df = pd.DataFrame(
        {
            "date": ["2024-07-02", "2024-07-03", "2024-07-04"],
            "cell_id": [0, 0, 0],
            "lat": [35.7, 35.7, 35.7],
            "lon": [-5.8, -5.8, -5.8],
            "T2M_MAX": [30, 32, 31],
            "T2M": [20, 22, 24],
            "WS10M": [1, 2, 3],
            "WS10M_MAX": [4, 5, 6],
            "PRECTOTCORR": [0.1, 0.2, 0.3],
            "RH2M": [50, 60, 70],
        }
    )

    out = make_3day_power_composites(df, start_date="2024-07-02")

    assert len(out) == 1
    row = out.iloc[0]
    assert row["t2m_mean"] == 22
    assert row["t2m_max"] == 32
    assert row["wind_mean"] == 2
    assert row["wind_max"] == 6
    assert round(row["precipitation_total"], 6) == 0.6
    assert row["humidity_mean"] == 60
    assert row["power_n_observations"] == 3


def test_smap_composite_aggregates_expected_values():
    df = pd.DataFrame(
        {
            "date": ["2024-07-02", "2024-07-03"],
            "lat": [35.72391, 35.72392],
            "lon": [-5.83511, -5.83512],
            "soil_moisture": [0.1, 0.2],
        }
    )

    out = make_3day_smap_composites(df, start_date="2024-07-02")

    assert len(out) == 1
    row = out.iloc[0]
    assert round(row["soil_moisture_mean"], 6) == 0.15
    assert row["soil_moisture_min"] == 0.1
    assert row["soil_moisture_max"] == 0.2
    assert row["smap_n_observations"] == 2
