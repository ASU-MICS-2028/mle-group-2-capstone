"""Random forest. Settings are fixed in advance and not tuned.

With target="price", trees cannot predict above the prices seen in training, which matters with
inflation; target="change" avoids most of that.
"""

from __future__ import annotations

import pandas as pd
from sklearn.ensemble import RandomForestRegressor

from pricewise.models import common

PARAMS = {"n_estimators": 300, "min_samples_leaf": 5, "max_features": 0.5,
          "random_state": 42, "n_jobs": -1}


def fit_predict(train: pd.DataFrame, test: pd.DataFrame, target: str = "change") -> pd.Series:
    return common.fit_predict(train, test, lambda: RandomForestRegressor(**PARAMS), target)
