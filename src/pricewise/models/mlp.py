"""Small neural network (MLP) comparator for regression and classification."""

from __future__ import annotations

import warnings

import pandas as pd
from sklearn.neural_network import MLPClassifier, MLPRegressor

from pricewise.models import common

REG_PARAMS = {
    "hidden_layer_sizes": (32, 16),
    "alpha": 0.1,
    "early_stopping": True,
    "validation_fraction": 0.15,
    "n_iter_no_change": 15,
    "max_iter": 300,
    "random_state": 42,
}

CLF_PARAMS = {
    "hidden_layer_sizes": (32, 16),
    "alpha": 0.5,
    "early_stopping": True,
    "validation_fraction": 0.15,
    "n_iter_no_change": 15,
    "max_iter": 300,
    "random_state": 42,
}


def make_classifier() -> MLPClassifier:
    return MLPClassifier(**CLF_PARAMS)


def fit_predict(train: pd.DataFrame, test: pd.DataFrame, target: str = "change") -> pd.Series:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return common.fit_predict(train, test, lambda: MLPRegressor(**REG_PARAMS), target)
