import pandas as pd

from wildfire_risk_indicator.dates import assign_3day_periods, generate_3day_periods


def test_generate_3day_periods_non_overlapping():
    periods = generate_3day_periods("2024-07-02", "2024-07-10")

    assert len(periods) == 3
    assert periods["period_start"].dt.strftime("%Y-%m-%d").tolist() == [
        "2024-07-02",
        "2024-07-05",
        "2024-07-08",
    ]
    assert periods["period_end"].dt.strftime("%Y-%m-%d").tolist() == [
        "2024-07-04",
        "2024-07-07",
        "2024-07-10",
    ]


def test_assign_3day_periods():
    df = pd.DataFrame({"date": ["2024-07-02", "2024-07-03", "2024-07-05"]})
    out = assign_3day_periods(df, start_date="2024-07-02")

    assert out["period_id"].tolist() == [0, 0, 1]
    assert out["period_start"].dt.strftime("%Y-%m-%d").tolist() == [
        "2024-07-02",
        "2024-07-02",
        "2024-07-05",
    ]
