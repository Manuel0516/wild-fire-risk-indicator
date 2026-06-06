"""Date-window helpers for 3-day wildfire-risk composites."""

from __future__ import annotations

import pandas as pd


def parse_date(value) -> pd.Timestamp:
    """Parse a value as a normalized pandas timestamp."""
    return pd.to_datetime(value).normalize()


def generate_3day_periods(start_date, end_date) -> pd.DataFrame:
    """Return non-overlapping 3-day periods from start_date through end_date."""
    start = parse_date(start_date)
    end = parse_date(end_date)

    if end < start:
        raise ValueError("end_date must be on or after start_date")

    starts = pd.date_range(start=start, end=end, freq="3D")
    periods = pd.DataFrame(
        {
            "period_id": range(len(starts)),
            "period_start": starts,
            "period_end": starts + pd.Timedelta(days=2),
        }
    )
    periods["period_end"] = periods["period_end"].clip(upper=end)
    return periods


def assign_3day_periods(
    df: pd.DataFrame,
    date_column: str = "date",
    start_date=None,
    end_date=None,
) -> pd.DataFrame:
    """Add period_id, period_start, and period_end columns to dated rows."""
    out = df.copy()
    out[date_column] = pd.to_datetime(out[date_column]).dt.normalize()

    start = parse_date(start_date) if start_date is not None else out[date_column].min()
    if end_date is not None:
        end = parse_date(end_date)
        out = out[out[date_column] <= end].copy()

    out = out[out[date_column] >= start].copy()
    out["days_since_start"] = (out[date_column] - start).dt.days
    out["period_id"] = (out["days_since_start"] // 3).astype(int)
    out["period_start"] = start + pd.to_timedelta(out["period_id"] * 3, unit="D")
    out["period_end"] = out["period_start"] + pd.Timedelta(days=2)

    if end_date is not None:
        out["period_end"] = out["period_end"].clip(upper=parse_date(end_date))

    return out
