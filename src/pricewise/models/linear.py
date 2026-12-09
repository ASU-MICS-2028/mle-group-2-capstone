"""Linear regression models: Ridge, Lasso, and Huber.

Regularisation strength is chosen inside each training window by lowest MAE on its last 12 months,
then refitted on the full training window.
"""

from __future__ import annotations

from collections.abc import Callable

import pandas as pd
from sklearn.linear_model import HuberRegressor, Lasso, Ridge

from pricewise.models import common

ALPHAS = (0.1, 1.0, 10.0, 100.0)
LASSO_ALPHAS = (1e-4, 1e-3, 1e-2, 1e-1)
HUBER_ALPHAS = (1e-3, 1e-2, 1e-1, 1.0, 10.0)
INNER_MONTHS = 12


def _choose_param(train: pd.DataFrame, target: str, grid: tuple[float, ...],
                  make_model: Callable[[float], object]) -> float:
    train = common.usable_train(train)
    cut = train["target_month"].max() - pd.DateOffset(months=INNER_MONTHS - 1)
    early, late = train[train["target_month"] < cut], train[train["target_month"] >= cut]

    def error(val: float) -> float:
        pred = common.fit_predict(early, late, lambda: make_model(val), target)
        return float((late["target_price"] - pred).abs().mean())

    return min(grid, key=error)


def choose_alpha(train: pd.DataFrame, target: str) -> float:
    return _choose_param(train, target, ALPHAS, lambda a: Ridge(alpha=a))


def fit_predict(train: pd.DataFrame, test: pd.DataFrame, target: str = "change") -> pd.Series:
    alpha = choose_alpha(train, target)
    return common.fit_predict(train, test, lambda: Ridge(alpha=alpha), target)


def fit_predict_lasso(train: pd.DataFrame, test: pd.DataFrame,
                      target: str = "change") -> pd.Series:
    alpha = _choose_param(train, target, LASSO_ALPHAS, lambda a: Lasso(alpha=a, max_iter=5000))
    return common.fit_predict(train, test, lambda: Lasso(alpha=alpha, max_iter=5000), target)


def fit_predict_huber(train: pd.DataFrame, test: pd.DataFrame,
                      target: str = "change") -> pd.Series:
    alpha = _choose_param(
        train, target, HUBER_ALPHAS, lambda a: HuberRegressor(alpha=a, max_iter=1000)
    )
    return common.fit_predict(
        train, test, lambda: HuberRegressor(alpha=alpha, max_iter=1000), target
    )
