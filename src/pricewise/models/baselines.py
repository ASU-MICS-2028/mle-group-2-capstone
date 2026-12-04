"""Baseline forecasts. Both read a single past price from the leak-safe feature table."""

from __future__ import annotations

import pandas as pd


def seasonal_naive(rows: pd.DataFrame) -> pd.Series:
    """Next month's price equals the price in the same month one year earlier."""
    return rows["lag_12"]


def last_value(rows: pd.DataFrame) -> pd.Series:
    """Next month's price equals the latest known price (reference only)."""
    return rows["lag_1"]
