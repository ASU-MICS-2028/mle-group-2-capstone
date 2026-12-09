"""Regularised Random Forest regressor."""

from __future__ import annotations

import pandas as pd
from sklearn.ensemble import RandomForestRegressor

from pricewise.models import common

PARAMS = {
    "n_estimators": 300,
    "max_depth": 8,
    "min_samples_leaf": 15,
    "max_features": 0.5,
    "random_state": 42,
    "n_jobs": -1,
}


def fit_predict(train: pd.DataFrame, test: pd.DataFrame, target: str = "change") -> pd.Series:
    return common.fit_predict(train, test, lambda: RandomForestRegressor(**PARAMS), target)
