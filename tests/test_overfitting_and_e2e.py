"""Synthetic end-to-end pipeline and overfitting / inflation-extrapolation guard tests.

Runs fast (< 2s) without needing the real CSV on disk.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from pricewise import clean, costs, features, splits, train, warning
from pricewise.models import forest, linear


def _synthetic_panel(n_months: int = 160, inflation_jump: float = 1.0, seed: int = 42
                     ) -> pd.DataFrame:
    """Create a 2-crop, 2-market monthly panel with mild seasonality and optional late inflation."""
    rng = np.random.default_rng(seed)
    months = pd.date_range("2010-01-01", periods=n_months, freq="MS")
    rows = []
    for crop, base in [("maize", 2.0), ("yam", 4.0)]:
        for market, region in [("Accra", "GREATER ACCRA"), ("Tamale", "NORTHERN")]:
            season = 1.0 + 0.15 * np.sin(2 * np.pi * months.month / 12.0)
            trend = np.linspace(1.0, inflation_jump, n_months)
            noise = rng.normal(1.0, 0.03, size=n_months)
            price = base * season * trend * noise
            for m, p in zip(months, price):
                rows.append({
                    "crop": crop,
                    "market": market,
                    "region": region,
                    "month": m,
                    "price_ghs_kg": float(max(p, 0.1)),
                    "source_method": "market_price",
                    "unit_original": "100 KG",
                    "kg_factor_assumed": False,
                    "is_gap": False,
                })
    return pd.DataFrame(rows)


def test_end_to_end_pipeline_on_synthetic_data():
    """Full chain: panel -> features -> walk-forward splits -> regression -> warning costs."""
    panel = _synthetic_panel(n_months=144)
    feat = features.build_features(panel)
    cfg = splits.SplitConfig(
        holdout_start=pd.Timestamp("2021-01-01"),
        holdout_end=pd.Timestamp("2021-12-01"),
        n_folds=2,
        fold_months=12,
    )
    cost_cfg = {
        "bag_kg": 100,
        "no_hold_advice": ["cassava"],
        "monthly_share_of_bag_value": {
            "storage": {"low": 0.01, "high": 0.01},
            "delayed_cash": {"low": 0.013, "high": 0.03},
            "spoilage": {
                "maize": {"low": 0.02, "high": 0.04},
                "yam": {"low": 0.098, "high": 0.098},
            },
        },
    }

    folds = list(splits.walk_forward(feat, cfg))
    assert len(folds) == 2

    reg_scores = train.score_fold(folds[0].train, folds[0].test, train.models())
    assert set(reg_scores["model"]) == set(train.models())
    assert reg_scores["abs_err"].notna().all()

    warn_scores = warning.score_fold(folds[0].train, folds[0].test, cost_cfg)
    assert {"always sell", "always hold", "logistic regression", "random forest"} <= set(
        warn_scores["model"]
    )
    assert warn_scores["cost"].notna().all()


def test_change_target_extrapolates_under_inflation_while_raw_price_trees_fail():
    """Under 3x late inflation, RF(change) must beat RF(price) dramatically."""
    panel = _synthetic_panel(n_months=120, inflation_jump=3.5, seed=7)
    feat = features.build_features(panel)
    cut = pd.Timestamp("2019-01-01")
    tr = feat[feat["target_month"] < cut]
    te = feat[feat["target_month"] >= cut]

    pred_price = forest.fit_predict(tr, te, target="price")
    pred_change = forest.fit_predict(tr, te, target="change")
    mae_price = float((te["target_price"] - pred_price).abs().mean())
    mae_change = float((te["target_price"] - pred_change).abs().mean())

    assert mae_change < mae_price * 0.6, (
        f"Expected log-return target to extrapolate far better under inflation: "
        f"mae_change={mae_change:.3f}, mae_price={mae_price:.3f}"
    )


def test_ridge_does_not_catastrophically_overfit_synthetic_signal():
    """On a clean seasonal signal, Ridge(change) validation MAE stays close to train MAE."""
    panel = _synthetic_panel(n_months=120, inflation_jump=1.2, seed=11)
    feat = features.build_features(panel)
    cut = pd.Timestamp("2018-01-01")
    tr = feat[feat["target_month"] < cut]
    te = feat[feat["target_month"] >= cut]

    pred_tr = linear.fit_predict(tr, tr[tr["lag_1"].notna()], target="change")
    pred_te = linear.fit_predict(tr, te, target="change")
    mae_tr = float((tr.loc[pred_tr.index, "target_price"] - pred_tr).abs().mean())
    mae_te = float((te["target_price"] - pred_te).abs().mean())

    assert mae_te < mae_tr * 2.0, f"Excessive train/val gap: train={mae_tr:.3f}, val={mae_te:.3f}"


def test_clean_anomalies_and_yam_overlap_helpers_work_without_real_csv():
    """Unit test diagnostics helpers on synthetic data."""
    from pricewise import diagnostics

    panel = _synthetic_panel(n_months=30)
    panel.loc[0, "price_ghs_kg"] = panel["price_ghs_kg"].median() * 10.0
    flagged = diagnostics.audit_anomalies(panel, multiplier=5.0)
    assert len(flagged) == 1
    assert int(flagged["n_flagged"].iloc[0]) == 1

    # Verify clean module's unit parser handles both kg and tubers
    assert clean._parse_unit("100 KG") == ("kg", 100.0)
    assert clean._parse_unit("100 Tubers") == ("tubers", 100.0)
    with pytest.raises(ValueError):
        clean._parse_unit("50 Crates")
    assert costs.advises({"no_hold_advice": ["cassava"]}, "maize") is True
