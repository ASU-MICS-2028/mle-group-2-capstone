import numpy as np
import pandas as pd
import pytest
from sklearn.base import BaseEstimator, RegressorMixin

from pricewise import features as ft
from pricewise.models import boosting, common, forest, linear, mlp, sarima


def _features():
    rng = np.random.default_rng(0)
    n = 72
    price = 10 * np.exp(np.cumsum(rng.normal(0.01, 0.08, n)))
    panel = pd.DataFrame({"crop": "maize", "market": "A", "region": "R",
                          "month": pd.date_range("2010-01-01", periods=n, freq="MS"),
                          "price_ghs_kg": price, "source_method": "market_price",
                          "kg_factor_assumed": False})
    return ft.build_features(panel)


@pytest.mark.parametrize("module", [linear, forest, boosting, mlp, sarima])
@pytest.mark.parametrize("target", common.TARGETS)
def test_predictions_do_not_depend_on_test_answers(module, target):
    f = _features()
    train, test = f.iloc[:55], f.iloc[55:]
    a = module.fit_predict(train, test, target=target)
    tampered = test.assign(target_price=999.0, target_rise=1.0)
    b = module.fit_predict(train, tampered, target=target)
    assert np.allclose(a, b)
    assert (a.index == test.index).all() and np.isfinite(a).all()


def test_change_target_rebuilds_price_from_latest_price():
    class NoChange(RegressorMixin, BaseEstimator):
        def fit(self, x, y):
            self.is_fitted_ = True
            return self

        def predict(self, x):
            return np.zeros(x.shape[0])

    f = _features()
    pred = common.fit_predict(f.iloc[:55], f.iloc[55:], NoChange, "change")
    assert np.allclose(pred, f.iloc[55:]["lag_1"])


def test_unknown_target_rejected():
    f = _features()
    with pytest.raises(ValueError):
        forest.fit_predict(f.iloc[:55], f.iloc[55:], target="nonsense")
