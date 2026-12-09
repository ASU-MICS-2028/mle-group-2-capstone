"""Leak tests for exogenous FX and rainfall features (synthetic, no network)."""

from __future__ import annotations

import numpy as np
import pandas as pd

from pricewise import exogenous as exo


def _synthetic_raw(n: int = 36) -> pd.DataFrame:
    months = pd.date_range("2015-01-01", periods=n, freq="MS")
    fx = np.linspace(3.5, 6.0, n)
    return pd.DataFrame({
        "date": months.strftime("%Y-%m-%d"),
        "price": fx * 10.0,
        "usdprice": np.full(n, 10.0),
    })


def _synthetic_rain(n: int = 36) -> pd.DataFrame:
    months = pd.date_range("2015-01-01", periods=n, freq="MS")
    rng = np.random.default_rng(0)
    return pd.DataFrame({
        "market": "Accra",
        "month": months,
        "rain_mm_day": rng.uniform(0.5, 8.0, size=n),
    })


def test_fx_features_do_not_leak_future_rates():
    raw = _synthetic_raw()
    cut = pd.Timestamp("2017-01-01")
    tampered = raw.copy()
    tampered.loc[pd.to_datetime(tampered["date"]) >= cut, "price"] *= 5.0

    a = exo.extract_fx_features(raw)
    b = exo.extract_fx_features(tampered)
    a = a[a["target_month"] <= cut].reset_index(drop=True)
    b = b[b["target_month"] <= cut].reset_index(drop=True)
    pd.testing.assert_frame_equal(a[exo.FX_COLS], b[exo.FX_COLS])


def test_rainfall_features_do_not_leak_future_rain():
    rain = _synthetic_rain()
    cut = pd.Timestamp("2017-01-01")
    tampered = rain.copy()
    tampered.loc[tampered["month"] >= cut, "rain_mm_day"] = 999.0

    a = exo.build_rainfall_features(rain)
    b = exo.build_rainfall_features(tampered)
    a = a[a["target_month"] <= cut].reset_index(drop=True)
    b = b[b["target_month"] <= cut].reset_index(drop=True)
    pd.testing.assert_frame_equal(a[exo.RAIN_COLS], b[exo.RAIN_COLS])
