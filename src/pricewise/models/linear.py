"""Ridge regression (lasso is not implemented yet; owner: Henry).

The regularisation strength is chosen inside each training window: fit on all but its last 12
months, pick the alpha with the lowest MAE on those 12 months, then refit on the whole window.
"""

from __future__ import annotations

import pandas as pd
from sklearn.linear_model import Ridge

from pricewise.models import common

ALPHAS = (0.1, 1.0, 10.0, 100.0)
INNER_MONTHS = 12


def choose_alpha(train: pd.DataFrame, target: str) -> float:
    train = common.usable_train(train)
    cut = train["target_month"].max() - pd.DateOffset(months=INNER_MONTHS - 1)
    early, late = train[train["target_month"] < cut], train[train["target_month"] >= cut]

    def error(alpha):
        pred = common.fit_predict(early, late, lambda: Ridge(alpha=alpha), target)
        return (late["target_price"] - pred).abs().mean()

    return min(ALPHAS, key=error)


def fit_predict(train: pd.DataFrame, test: pd.DataFrame, target: str = "change") -> pd.Series:
    alpha = choose_alpha(train, target)
    return common.fit_predict(train, test, lambda: Ridge(alpha=alpha), target)
