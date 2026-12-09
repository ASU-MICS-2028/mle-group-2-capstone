"""Per-series SARIMA(1,0,0)(1,0,0,12) on monthly log-returns."""

from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
from statsmodels.tsa.statespace.sarimax import SARIMAX

from pricewise.models import common

KEYS = ["crop", "market"]
MIN_TRAIN_OBS = 24


def _fit_series_predict(tr: pd.DataFrame, te: pd.DataFrame) -> pd.Series:
    if len(tr) < MIN_TRAIN_OBS or te["lag_1"].isna().any():
        return te["lag_1"].copy()

    tr_prices = tr.set_index("target_month")["target_price"].sort_index()
    te_past = te.set_index("origin_month")["lag_1"].sort_index()
    prices = tr_prices.combine_first(te_past).sort_index()

    full_idx = pd.date_range(
        prices.index.min(),
        max(prices.index.max(), te["target_month"].max()),
        freq="MS",
    )
    prices = prices.reindex(full_idx)
    log_ret = np.log(prices / prices.shift(1))

    train_end = tr["target_month"].max()
    y_train = log_ret.loc[:train_end]
    if y_train.notna().sum() < MIN_TRAIN_OBS:
        return te["lag_1"].copy()

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            model = SARIMAX(
                y_train,
                order=(1, 0, 0),
                seasonal_order=(1, 0, 0, 12),
                trend="c",
                enforce_stationarity=False,
                enforce_invertibility=False,
            )
            fitted = model.fit(disp=False, maxiter=50)
            applied = fitted.apply(log_ret)
            pred_ret = applied.fittedvalues.reindex(te["target_month"]).to_numpy(float)
    except (ValueError, np.linalg.LinAlgError):
        return te["lag_1"].copy()

    pred_ret = np.where(np.isfinite(pred_ret), np.clip(pred_ret, -0.8, 0.8), 0.0)
    return pd.Series(te["lag_1"].to_numpy(float) * np.exp(pred_ret), index=te.index)


def fit_predict(train: pd.DataFrame, test: pd.DataFrame, target: str = "change") -> pd.Series:
    if target not in common.TARGETS:
        raise ValueError(f"target must be one of {common.TARGETS}")
    if test["lag_1"].isna().any():
        raise ValueError("SARIMA needs lag_1 for every test row")

    train = common.usable_train(train)
    tr_groups = {k: g for k, g in train.groupby(KEYS)}
    parts = []
    for key, te_g in test.groupby(KEYS):
        tr_g = tr_groups.get(key)
        if tr_g is None or tr_g.empty:
            parts.append(te_g["lag_1"].copy())
        else:
            parts.append(_fit_series_predict(tr_g, te_g))
    return pd.concat(parts).reindex(test.index)
