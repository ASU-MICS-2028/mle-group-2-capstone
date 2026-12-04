"""Leak tests. Synthetic data (real data is not committed), with gaps."""

import numpy as np
import pandas as pd
import pytest

from pricewise import features as ft

PRICE_FEATURES = ["lag_1", "lag_2", "lag_12", "roll_mean", "roll_vol"]


def _panel(n=60, seed=0):
    rng = np.random.default_rng(seed)
    frames = []
    for crop, market in [("maize", "A"), ("yam", "B")]:
        price = 10 * np.exp(np.cumsum(rng.normal(0.01, 0.12, n)))
        price[rng.choice(n, 8, replace=False)] = np.nan
        frames.append(pd.DataFrame({
            "crop": crop, "market": market, "region": "R",
            "month": pd.date_range("2010-01-01", periods=n, freq="MS"),
            "price_ghs_kg": price, "source_method": "market_price",
            "kg_factor_assumed": False}))
    return pd.concat(frames, ignore_index=True)


def _brute_force(panel, row):
    """Recompute one row's features from months strictly before its target month."""
    s = panel[(panel["crop"] == row.crop) & (panel["market"] == row.market)]
    past = s[s["month"] < row.target_month].set_index("month")["price_ghs_kg"]

    def at(month):
        return past.get(month, np.nan)

    def back(k):
        return row.target_month - pd.DateOffset(months=k)

    window = [at(back(k)) for k in range(1, ft.WINDOW + 1)]
    changes = [at(back(k)) / at(back(k + 1)) - 1 for k in range(1, ft.WINDOW + 1)]
    window = [x for x in window if not np.isnan(x)]
    changes = [x for x in changes if not np.isnan(x)]
    return {
        "lag_1": at(back(1)), "lag_2": at(back(2)), "lag_12": at(back(12)),
        "roll_mean": np.mean(window) if len(window) >= ft.MIN_OBS else np.nan,
        "roll_vol": np.std(changes, ddof=1) if len(changes) >= ft.MIN_OBS else np.nan,
    }


def test_features_match_brute_force_from_past_only():
    panel = _panel()
    f = ft.build_features(panel)
    for row in f.sample(40, random_state=1).itertuples():
        expected = _brute_force(panel, row)
        for name in PRICE_FEATURES:
            assert getattr(row, name) == pytest.approx(expected[name], nan_ok=True), (
                f"{name} differs at {row.crop}/{row.market} {row.target_month:%Y-%m}")


def test_changing_present_and_future_prices_does_not_change_features():
    panel = _panel()
    cut = pd.Timestamp("2013-06-01")
    tampered = panel.copy()
    tampered.loc[tampered["month"] >= cut, "price_ghs_kg"] *= 7.5
    a = ft.build_features(panel)
    b = ft.build_features(tampered)
    a, b = a[a["target_month"] <= cut], b[b["target_month"] <= cut]
    pd.testing.assert_frame_equal(a[PRICE_FEATURES].reset_index(drop=True),
                                  b[PRICE_FEATURES].reset_index(drop=True))


def test_targets_and_gaps():
    panel = _panel(n=14)
    panel = panel[panel["crop"] == "maize"].copy()
    panel["price_ghs_kg"] = [100, 110, 130, np.nan, 150, *[150] * 9]
    f = ft.build_features(panel).set_index("target_month")
    assert f.loc["2010-02-01", "target_rise"] == 0.0          # exactly +10%
    assert f.loc["2010-03-01", "target_rise"] == 1.0
    assert pd.Timestamp("2010-04-01") not in f.index          # no observed answer
    assert np.isnan(f.loc["2010-05-01", "target_rise"])       # previous month missing
    assert np.isnan(f.loc["2010-05-01", "lag_1"])             # gap not filled


def test_panel_with_missing_calendar_rows_is_rejected():
    panel = _panel(n=20)
    with pytest.raises(ValueError):
        ft.build_features(panel.drop(index=5))
