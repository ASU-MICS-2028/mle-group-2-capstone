"""Shared fit/predict for the regression models.

target="price":  learn next month's price directly.
target="change": learn log(next / latest price) from clues expressed relative to the latest
                 price, then multiply back. Needs lag_1.
Everything (imputation, scaling, model) is fitted on `train` only.
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np
import pandas as pd
from sklearn.pipeline import make_pipeline

from pricewise import splits

TARGETS = ("price", "change")


def relative_clues(rows: pd.DataFrame) -> pd.DataFrame:
    """Row-wise transform (uses only each row's own past clues, so it cannot leak)."""
    out = rows.copy()
    for c in ["lag_2", "lag_12", "roll_mean"]:
        out[c] = np.log(rows[c] / rows["lag_1"])
    out["lag_1"] = np.log(rows["lag_1"])
    return out


def usable_train(train: pd.DataFrame) -> pd.DataFrame:
    """Same training rows for every model and target: answer and latest price both known."""
    return train[train["target_price"].notna() & train["lag_1"].notna()]


def fit_predict(train: pd.DataFrame, test: pd.DataFrame, make_model: Callable,
                target: str = "change") -> pd.Series:
    if target not in TARGETS:
        raise ValueError(f"target must be one of {TARGETS}")
    train = usable_train(train)
    pipe = make_pipeline(splits.make_preprocessor(), make_model())
    if target == "price":
        pipe.fit(train, train["target_price"])
        return pd.Series(pipe.predict(test), index=test.index)
    if test["lag_1"].isna().any():
        raise ValueError("target='change' needs lag_1 for every test row")
    pipe.fit(relative_clues(train), np.log(train["target_price"] / train["lag_1"]))
    return pd.Series(test["lag_1"] * np.exp(pipe.predict(relative_clues(test))), index=test.index)
