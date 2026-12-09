import numpy as np
import pandas as pd
import pytest

from pricewise import features as ft
from pricewise import intervals, warning


def _features(n_months=120, markets=("A", "B", "C", "D", "E"), crops=("maize", "yam"), seed=0):
    """Random-walk prices: month-to-month changes are independent, so conformal should hold."""
    rng = np.random.default_rng(seed)
    out = []
    for crop in crops:
        for m in markets:
            price = 5 * np.exp(np.cumsum(rng.normal(0.0, 0.08, n_months)))
            out.append(pd.DataFrame({
                "crop": crop, "market": m, "region": "R",
                "month": pd.date_range("2010-01-01", periods=n_months, freq="MS"),
                "price_ghs_kg": price, "source_method": "market_price",
                "kg_factor_assumed": False}))
    return ft.build_features(pd.concat(out, ignore_index=True))


def test_conformal_quantile_by_hand():
    scores = np.arange(1, 10)                                   # 9 scores: 1..9
    assert intervals.conformal_quantile(scores, 0.8) == 8      # ceil(10 * 0.8) = 8th smallest
    assert intervals.conformal_quantile(scores, 0.5) == 5      # ceil(10 * 0.5) = 5th
    assert intervals.conformal_quantile(scores, 0.95) == np.inf  # needs the 10th of 9
    assert intervals.conformal_quantile([], 0.8) == np.inf


def test_calibration_block_is_last_12_months_and_forecast_from_earlier_months_only():
    f = _features()
    early, block = intervals.calibration_split(f)
    assert block["target_month"].nunique() == intervals.CAL_MONTHS
    assert block["target_month"].max() == f["target_month"].max()
    assert early["target_month"].max() < block["target_month"].min()

    seen = {}

    def spy(train, test):
        seen["train_max"], seen["test_min"] = train["target_month"].max(), test["target_month"].min()
        return test["lag_1"].astype(float)

    intervals.fit_quantiles(f, spy)
    assert seen["train_max"] < seen["test_min"]


def test_ranges_do_not_depend_on_test_answers():
    f = _features()
    cut = f["target_month"].max() - pd.DateOffset(months=11)
    train, test = f[f["target_month"] < cut], f[f["target_month"] >= cut]
    test = intervals.scorable(test)
    forecaster = intervals.FORECASTERS["ridge (change)"]
    q = intervals.fit_quantiles(train, forecaster)
    a = intervals.price_range(forecaster(train, test), test["crop"], q, 0.8)
    tampered = test.assign(target_price=999.0, target_rise=1.0)
    b = intervals.price_range(forecaster(train, tampered), tampered["crop"], q, 0.8)
    assert np.allclose(a[0], b[0]) and np.allclose(a[1], b[1])


def test_unknown_crop_uses_pooled_width_and_range_contains_forecast():
    q = {0.8: {intervals.POOLED: 0.2, "maize": 0.1}}
    low, high = intervals.price_range([10.0, 10.0], ["maize", "sorghum"], q, 0.8)
    assert np.allclose(low, [10 * np.exp(-0.1), 10 * np.exp(-0.2)])
    assert np.allclose(high, [10 * np.exp(0.1), 10 * np.exp(0.2)])


def test_small_crop_falls_back_to_pooled():
    f = _features(markets=("A", "B"))                # 2 series x 12 months = 24 < MIN_GROUP
    q = intervals.fit_quantiles(f, intervals.last_value)
    for level in intervals.LEVELS:
        assert q[level]["maize"] == q[level]["yam"] == q[level][intervals.POOLED]


@pytest.mark.parametrize("level", intervals.LEVELS)
def test_coverage_close_to_level_on_independent_changes(level):
    f = _features(n_months=180, markets=tuple("ABCDEFGHIJ"), seed=1)
    cut = f["target_month"].max() - pd.DateOffset(months=35)
    train, test = f[f["target_month"] < cut], f[f["target_month"] >= cut]
    s = intervals.score_fold(train, test, {"last value": intervals.last_value}, levels=[level])
    assert abs(s["covered"].mean() - level) < 0.06


def test_calibration_table_groups_by_predicted_chance():
    scores = pd.DataFrame({
        "model": ["m"] * 4 + ["always sell"] * 4, "scenario": "low",
        "p": [0.05, 0.05, 0.6, 0.8, np.nan, np.nan, np.nan, np.nan],
        "rise": [False, True, True, True, False, True, True, True]})
    t = warning.calibration_table(scores)
    assert list(t["n"]) == [2, 2]
    assert np.allclose(t["mean predicted"], [0.05, 0.7])
    assert np.allclose(t["share that rose"], [0.5, 1.0])
