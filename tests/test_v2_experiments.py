"""Leak and unit tests for v2 research upgrades (causal anomalies, spatial hubs, ACI)."""

from __future__ import annotations

import numpy as np
import pandas as pd

from pricewise import v2_experiments as v2


def _synthetic_panel(n: int = 36) -> pd.DataFrame:
    months = pd.date_range("2015-01-01", periods=n, freq="MS")
    rows = []
    for market in ("Techiman", "Accra"):
        for i, m in enumerate(months):
            rows.append({
                "crop": "maize",
                "market": market,
                "region": "BRONG AHAFO" if market == "Techiman" else "GREATER ACCRA",
                "month": m,
                "price_ghs_kg": 2.0 + 0.02 * i,
                "source_method": "wfp_aggregate" if i >= 24 else "market_price",
                "kg_factor_assumed": i < 20,
                "is_gap": False,
            })
    return pd.DataFrame(rows)


def test_causal_anomaly_and_unit_break_flags_ignore_future():
    panel = _synthetic_panel()
    panel.loc[(panel["market"] == "Accra") & (panel["month"] == "2017-06-01"), "price_ghs_kg"] = 50.0
    flagged = v2.causal_anomaly_flags(panel, multiplier=5.0, min_obs=12)
    assert int(flagged["is_causal_anomaly"].sum()) == 1
    assert int(flagged["is_unit_break"].sum()) == 2


def test_spatial_hub_features_do_not_leak_future_prices():
    panel = _synthetic_panel()
    cut = pd.Timestamp("2017-01-01")
    tampered = panel.copy()
    tampered.loc[tampered["month"] >= cut, "price_ghs_kg"] *= 10.0

    a = v2.build_spatial_hub_features(panel)
    b = v2.build_spatial_hub_features(tampered)
    a = a[a["target_month"] <= cut].reset_index(drop=True)
    b = b[b["target_month"] <= cut].reset_index(drop=True)
    pd.testing.assert_frame_equal(a, b)


def test_adaptive_conformal_eval_returns_valid_coverage():
    rng = np.random.default_rng(0)
    months = pd.date_range("2018-01-01", periods=36, freq="MS")
    rows = []
    for m in months:
        for _ in range(10):
            pred = 3.0
            actual = pred * float(np.exp(rng.normal(0.0, 0.1)))
            rows.append({"model": "lightgbm (change)", "target_month": m, "pred": pred, "actual": actual})
    res = v2.adaptive_conformal_eval(pd.DataFrame(rows))
    assert len(res) == 2
    assert res["coverage"].between(0.5, 1.0).all()
