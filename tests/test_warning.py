import numpy as np
import pandas as pd
import pytest

from pricewise import costs, warning
from pricewise import features as ft

CFG = costs.load()


def test_rates_add_up_and_cassava_has_no_advice():
    assert costs.monthly_rate(CFG, "maize", "low") == pytest.approx(0.01 + 0.013 + 0.02)
    assert costs.monthly_rate(CFG, "maize", "high") == pytest.approx(0.01 + 0.03 + 0.04)
    assert not costs.advises(CFG, "cassava") and costs.advises(CFG, "yam")
    assert np.isnan(costs.monthly_rate(CFG, "cassava", "low"))


def test_decision_costs_by_hand():
    # 10 GHS/kg now, bag = 1000 GHS, holding costs 5% = 50 GHS.
    now, rate = 10.0, 0.05
    # Price 13: a rise, gain 300 GHS, net 250.
    assert costs.decision_cost(False, True, now, 13.0, rate) == pytest.approx(250.0)  # missed
    assert costs.decision_cost(True, True, now, 13.0, rate) == 0.0                    # right
    assert costs.decision_cost(True, False, now, 10.5, rate) == pytest.approx(50.0)   # false hold
    assert costs.decision_cost(False, False, now, 10.5, rate) == 0.0                  # right
    # A rise too small to pay for holding never costs more than zero.
    assert costs.decision_cost(False, True, now, 11.2, 0.138) == 0.0


def _features():
    rng = np.random.default_rng(1)
    rows = []
    for market in ["A", "B", "C"]:
        n = 84
        price = 10 * np.exp(np.cumsum(rng.normal(0.01, 0.1, n)))
        rows.append(pd.DataFrame({"crop": "maize", "market": market, "region": "R",
                                  "month": pd.date_range("2010-01-01", periods=n, freq="MS"),
                                  "price_ghs_kg": price, "source_method": "market_price",
                                  "kg_factor_assumed": False}))
    return ft.build_features(pd.concat(rows))


@pytest.mark.parametrize("name", list(warning.MODELS))
def test_probabilities_ignore_test_answers(name):
    f = _features()
    train, test = f[f["target_month"] < "2015-06-01"], f[f["target_month"] >= "2015-06-01"]
    test = warning.usable(test)
    a = warning.MODELS[name](train, test)
    b = warning.MODELS[name](train, test.assign(target_price=999.0, target_rise=1.0))
    assert np.allclose(a, b) and ((a >= 0) & (a <= 1)).all()


def test_inner_blocks_only_use_the_past():
    f = _features()
    train = f[f["target_month"] < "2015-06-01"]
    blocks = list(warning.inner_blocks(train))
    assert len(blocks) == warning.INNER_BLOCKS
    for early, block in blocks:
        assert early["target_month"].max() < block["target_month"].min()
    assert blocks[-1][1]["target_month"].max() == train["target_month"].max()


def test_threshold_choice_ignores_test_rows_and_is_on_grid():
    f = _features()
    train = f[f["target_month"] < "2015-06-01"]
    t = warning.choose_thresholds(train, warning.MODELS["logistic regression"], CFG)
    assert set(t) == set(costs.SCENARIOS) and all(v in warning.GRID for v in t.values())
