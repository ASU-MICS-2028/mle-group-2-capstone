import numpy as np
import pandas as pd
import pytest

from pricewise import evaluate as ev
from pricewise.models.baselines import seasonal_naive


def _rows(target, lag1, lag12):
    return pd.DataFrame({"crop": "maize", "market": "A", "target_price": target,
                         "lag_1": lag1, "lag_12": lag12})


def test_seasonal_naive_is_price_twelve_months_earlier():
    assert list(seasonal_naive(_rows([1.0], [2.0], [3.0]))) == [3.0]


def test_metrics_by_hand():
    train = _rows([10.0, 12.0], [9.0, 10.0], [8.0, 8.0])   # scale12 = (2+4)/2 = 3; scale1 = 1.5
    test = _rows([10.0, 20.0], [10.0, 20.0], [13.0, 16.0])  # seasonal errors 3 and 4
    s = ev.score_fold(train, test)
    r = ev.summarise(s, ["model"]).set_index("model").loc["seasonal naive"]
    assert r["MAE"] == pytest.approx(3.5)
    assert r["RMSE"] == pytest.approx(np.sqrt(12.5))
    assert r["MASE (m=12)"] == pytest.approx(3.5 / 3)
    assert r["MASE (m=1)"] == pytest.approx(3.5 / 1.5)


def test_rows_without_both_lags_are_not_scored_for_either_model():
    train = _rows([10.0, 12.0], [9.0, 10.0], [8.0, 8.0])
    test = _rows([10.0, 11.0], [10.0, np.nan], [9.0, 9.0])
    s = ev.score_fold(train, test)
    assert s.groupby("model").size().tolist() == [1, 1]
