"""Unit tests for production hardening: custom cost override, drift monitor, and causality."""

from __future__ import annotations

import numpy as np
import pandas as pd

from pricewise import monitoring


def test_custom_cost_override_responds_to_spoilage():
    low_spoil = monitoring.custom_cost_advice(
        price_now=5.0, p_rise=0.45, storage_pct=0.01, spoilage_pct=0.02, cash_pct=0.013
    )
    high_spoil = monitoring.custom_cost_advice(
        price_now=5.0, p_rise=0.45, storage_pct=0.01, spoilage_pct=0.12, cash_pct=0.03
    )
    assert low_spoil["hold_cost_ghs"] < high_spoil["hold_cost_ghs"]
    assert low_spoil["breakeven_p"] < high_spoil["breakeven_p"]
    assert low_spoil["advice"] == "hold"
    assert high_spoil["advice"] == "sell"


def test_coverage_drift_monitor_flags_sustained_drop():
    rng = np.random.default_rng(0)
    months = pd.date_range("2018-01-01", periods=24, freq="MS")
    rows = []
    for i, m in enumerate(months):
        sigma = 0.05 if i < 18 else 0.50
        for _ in range(12):
            pred = 4.0
            actual = pred * float(np.exp(rng.normal(0.0, sigma)))
            rows.append({"model": "lightgbm (change)", "target_month": m, "pred": pred, "actual": actual})
    df = monitoring.coverage_drift_monitor(pd.DataFrame(rows), window_months=3, alert_floor=0.65)
    assert df["drift_alert"].any(), "Drift monitor failed to flag sustained shock drop"
