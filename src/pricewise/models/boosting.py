"""LightGBM regressor with L1 (MAE) objective and time-ordered early stopping."""

from __future__ import annotations

import warnings

import lightgbm as lgb
import numpy as np
import pandas as pd

from pricewise import splits
from pricewise.models import common

INNER_MONTHS = 12
BASE_PARAMS = {
    "objective": "mae",
    "learning_rate": 0.03,
    "num_leaves": 15,
    "max_depth": 5,
    "min_child_samples": 25,
    "subsample": 0.8,
    "subsample_freq": 1,
    "colsample_bytree": 0.8,
    "reg_alpha": 1.0,
    "reg_lambda": 5.0,
    "random_state": 42,
    "n_jobs": -1,
    "verbosity": -1,
}


def _target_values(df: pd.DataFrame, target: str) -> tuple[pd.DataFrame, np.ndarray]:
    if target == "price":
        return df, df["target_price"].to_numpy(float)
    return common.relative_clues(df), np.log(df["target_price"] / df["lag_1"]).to_numpy(float)


def fit_predict(train: pd.DataFrame, test: pd.DataFrame, target: str = "change") -> pd.Series:
    if target not in common.TARGETS:
        raise ValueError(f"target must be one of {common.TARGETS}")
    if target == "change" and test["lag_1"].isna().any():
        raise ValueError("target='change' needs lag_1 for every test row")

    train = common.usable_train(train)
    cut = train["target_month"].max() - pd.DateOffset(months=INNER_MONTHS - 1)
    early, late = train[train["target_month"] < cut], train[train["target_month"] >= cut]

    best_iters = 100
    if len(early) >= 30 and len(late) >= 10:
        pre_inner = splits.make_preprocessor()
        x_e, y_e = _target_values(early, target)
        x_l, y_l = _target_values(late, target)
        xe_m = pre_inner.fit_transform(x_e)
        xl_m = pre_inner.transform(x_l)
        probe = lgb.LGBMRegressor(**BASE_PARAMS, n_estimators=600)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            probe.fit(
                xe_m, y_e,
                eval_set=[(xl_m, y_l)],
                callbacks=[lgb.early_stopping(30, verbose=False)],
            )
        best_iters = max(20, int(probe.best_iteration_ or 100))

    pre = splits.make_preprocessor()
    x_tr, y_tr = _target_values(train, target)
    x_te = test if target == "price" else common.relative_clues(test)
    model = lgb.LGBMRegressor(**BASE_PARAMS, n_estimators=best_iters)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        model.fit(pre.fit_transform(x_tr), y_tr)
        raw_pred = model.predict(pre.transform(x_te))

    if target == "price":
        return pd.Series(raw_pred, index=test.index)
    return pd.Series(test["lag_1"] * np.exp(raw_pred), index=test.index)
