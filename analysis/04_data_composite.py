"""Fourth data exploration notebook."""

import marimo

__generated_with = "0.23.6"
app = marimo.App()


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # 04 Data composition

    This notebook is intentionally blank for now.

    We can rebuild the final data-composition step together, one decision at a
    time, after the FIRMS, SMAP, and POWER notebooks feel right.
    """)
    return


@app.cell
def _():
    import marimo as mo
    import pandas as pd
    from pathlib import Path

    return Path, mo, pd


if __name__ == "__main__":
    app.run()
