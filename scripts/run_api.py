"""Run the FastAPI wildfire-risk skeleton."""

from __future__ import annotations

from _bootstrap import add_src_to_path

add_src_to_path()

from wildfire_risk_indicator.api import run  # noqa: E402


if __name__ == "__main__":
    run()
