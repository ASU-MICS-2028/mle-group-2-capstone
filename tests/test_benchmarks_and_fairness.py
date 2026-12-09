"""Unit tests for benchmarks (bootstrap CI, Diebold-Mariano) and fairness helpers."""

from __future__ import annotations

import numpy as np
import pandas as pd

from pricewise import benchmarks, fairness


def test_block_bootstrap_ci_brackets_sample_mean():
    rng = np.random.default_rng(0)
    values = rng.normal(2.0, 0.5, size=120)
    blocks = np.repeat(np.arange(12), 10)
    lo, hi = benchmarks.block_bootstrap_ci(values, blocks, n_boot=300, seed=42)
    assert lo < values.mean() < hi


def test_diebold_mariano_detects_clear_improvement():
    err_model = np.full(100, 0.2) + np.linspace(-0.02, 0.02, 100)
    err_base = np.full(100, 0.6) + np.linspace(-0.02, 0.02, 100)
    stat, pval = benchmarks.diebold_mariano(err_model, err_base)
    assert stat < -5.0 and pval < 0.001


def test_zone_and_season_mapping():
    regions = pd.Series(["NORTHERN", "UPPER EAST", "UPPER WEST", "GREATER ACCRA", "ASHANTI"])
    zones = list(fairness.assign_zone(regions))
    assert zones == ["North", "North", "North", "South/Middle", "South/Middle"]

    months = pd.Series(pd.to_datetime(["2020-05-01", "2020-11-01"]))
    seasons = list(fairness.assign_season(months))
    assert seasons == ["Lean (Apr-Aug)", "Harvest (Sep-Mar)"]


def test_selection_bias_audit_counts_markets():
    raw = pd.DataFrame({
        "admin1": ["NORTHERN", "UPPER EAST", "GREATER ACCRA", "ASHANTI"],
        "market": ["Tamale", "Bolga", "Accra", "Kumasi"],
    })
    panel = pd.DataFrame({
        "market": ["Tamale", "Accra", "Accra"],
        "is_gap": [True, False, False],
    })
    out = fairness.selection_bias_audit(raw, panel).set_index("zone")
    assert int(out.loc["North", "retained_markets"]) == 1
    assert int(out.loc["North", "dropped_markets"]) == 1
    assert int(out.loc["South/Middle", "retained_markets"]) == 1
