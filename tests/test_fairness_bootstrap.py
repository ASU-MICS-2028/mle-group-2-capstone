"""Synthetic tests for the series (cluster) bootstrap of subgroup gaps in fairness.py."""

from __future__ import annotations

import numpy as np
import pandas as pd

from pricewise import fairness


def _oof_reg(seed: int = 0) -> pd.DataFrame:
    """North errors ~0.5 higher than South; each series has its own level + AR-like noise."""
    rng = np.random.default_rng(seed)
    rows = []
    for zone, region, base, n_mkts in [("North", "NORTHERN", 1.5, 8), ("South", "ASHANTI", 1.0, 20)]:
        for m in range(n_mkts):
            for crop in ("maize", "yam"):
                level = base + rng.normal(0, 0.1)
                for t in range(24):
                    rows.append({"model": "lightgbm (change)", "zone": "North" if zone == "North"
                                 else "South/Middle", "region": region, "crop": crop,
                                 "market": f"{zone}{m}", "abs_err": level + rng.normal(0, 0.05)})
    return pd.DataFrame(rows)


def test_ci_contains_true_gap_and_is_deterministic():
    sums = fairness.regression_series_sums(_oof_reg(), "lightgbm (change)", "zone")
    t1 = fairness.gap_table(sums, fairness.REGRESSION_METRICS, n_boot=500, seed=42)
    t2 = fairness.gap_table(sums, fairness.REGRESSION_METRICS, n_boot=500, seed=42)
    row = t1.iloc[0]
    assert row["CI_low"] < 0.5 < row["CI_high"]
    assert row["CI_excludes_0"] == "yes"
    pd.testing.assert_frame_equal(t1, t2)


def test_block_bootstrap_keeps_series_intact():
    # One group, two series: A = 1 row of 0.0, B = 99 rows of 1.0. Whole-series resampling can
    # only give means 0 (A,A), 0.99 (A,B) or 1 (B,B); row resampling would give a continuum.
    oof = pd.DataFrame({
        "model": "m", "zone": "North", "crop": "maize",
        "market": ["A"] + ["B"] * 99, "abs_err": [0.0] + [1.0] * 99,
    })
    sums = fairness.regression_series_sums(oof, "m", "zone")
    _, draws = fairness.series_bootstrap(sums, fairness.REGRESSION_METRICS["MAE"], 300)["North"]
    assert set(np.round(draws, 6)) <= {0.0, 0.99, 1.0}


def _oof_w(seed: int = 1, n: int = 200) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    base = pd.DataFrame({
        "model": "lightgbm", "zone": np.where(np.arange(n) < 60, "North", "South/Middle"),
        "crop": rng.choice(["maize", "yam"], n), "market": rng.choice(list("abcdef"), n),
        "rise": rng.random(n) < 0.3, "hold": rng.random(n) < 0.2,
    })
    base["market"] = base["zone"].str[0] + base["market"]
    oof_w = pd.concat([base.assign(scenario="low", net_gain=rng.normal(2, 1, n)),
                       base.assign(scenario="high", net_gain=rng.normal(1, 1, n))])
    oof_w["p"] = rng.random(len(oof_w))
    return oof_w


def test_warning_point_estimates_match_audit_table():
    oof_w = _oof_w()
    gap = fairness.gap_table(fairness.warning_series_sums(oof_w, "lightgbm", "zone"),
                             fairness.WARNING_METRICS, n_boot=200).set_index("metric")
    ref = fairness.warning_fairness(oof_w, "lightgbm", "zone").set_index("zone")
    for m in ("recall", "false_hold_rate", "hold_rate", "net_low", "net_high"):
        assert np.isclose(gap.loc[m, "North"], ref.loc["North", m])
        assert np.isclose(gap.loc[m, "South/Middle"], ref.loc["South/Middle", m])


def test_report_sections_render_from_tables():
    sec7, warn_gap, n_series = fairness.uncertainty_section(_oof_reg(), _oof_w(), seed=42)
    assert sec7[0] == "## 7. Uncertainty of subgroup gaps (bootstrap)"
    sel = pd.DataFrame({"zone": ["North", "South/Middle"], "total_markets": [22, 22],
                        "retained_markets": [3, 9], "dropped_markets": [19, 13],
                        "retention_rate": [3 / 22, 9 / 22], "mean_missing_retained": [0.2, 0.1]})
    text = "\n".join(fairness.interpretation(sel, warn_gap, n_series))
    recall = warn_gap.set_index("metric").loc["recall"]
    assert f"[{recall['CI_low']:.3f}, {recall['CI_high']:.3f}]" in text
    assert "Only 3 of 22 Northern" in text
