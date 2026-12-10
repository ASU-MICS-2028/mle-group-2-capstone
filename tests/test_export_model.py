"""Tests for the exported frozen D-20 joblib model bundle."""

from __future__ import annotations

import pandas as pd

from pricewise import export_model


def test_saved_d20_bundle_exists_and_scores_cleanly():
    assert export_model.BUNDLE_PATH.exists(), "Run `make artifacts` to export D-20 joblib bundle"
    bundle = export_model.load_bundle()
    assert bundle["metadata"]["decision"] == "D-20"
    assert bundle["metadata"]["train_end"] < "2022-08-01"
    assert set(bundle["thresholds"]) == {"low", "high"}

    sample = pd.DataFrame([
        {
            "crop": "maize",
            "market": "Accra",
            "region": "GREATER ACCRA",
            "target_month": pd.Timestamp("2023-08-01"),
            "origin_month": pd.Timestamp("2023-07-01"),
            "lag_1": 5.5,
            "lag_2": 5.1,
            "lag_12": 4.2,
            "roll_mean": 5.0,
            "roll_vol": 0.08,
            "month": 8,
        },
        {
            "crop": "cassava",
            "market": "Accra",
            "region": "GREATER ACCRA",
            "target_month": pd.Timestamp("2023-08-01"),
            "origin_month": pd.Timestamp("2023-07-01"),
            "lag_1": 2.4,
            "lag_2": 2.3,
            "lag_12": 1.9,
            "roll_mean": 2.2,
            "roll_vol": 0.12,
            "month": 8,
        },
    ])
    out = export_model.score(bundle, sample)
    assert len(out) == 2
    assert out["forecast"].gt(0).all()
    assert ((out["forecast_low"] < out["forecast"]) & (out["forecast"] < out["forecast_high"])).all()
    assert out["p_rise"].between(0, 1).all()
    assert out.loc[0, "advice_low"] in {"hold", "sell"}
    assert out.loc[1, "advice_low"] == "no hold advice"
