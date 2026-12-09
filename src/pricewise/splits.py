"""Walk-forward (rolling-origin) splits with a sealed final holdout.

All dates refer to the target month. Each fold trains on every row before its test window and
tests on the next `fold_months` months. The holdout is excluded from `development_rows` and from
every fold; `holdout_split` is for the single final evaluation only.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import pandas as pd
import yaml
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler

ROOT = Path(__file__).resolve().parents[2]
NUMERIC = ["lag_1", "lag_2", "lag_12", "roll_mean", "roll_vol"]
CATEGORICAL = ["month", "region", "crop"]


@dataclass(frozen=True)
class SplitConfig:
    holdout_start: pd.Timestamp
    holdout_end: pd.Timestamp
    n_folds: int = 5
    fold_months: int = 12


@dataclass
class Fold:
    number: int
    test_start: pd.Timestamp
    test_end: pd.Timestamp
    train: pd.DataFrame
    test: pd.DataFrame


def load_config() -> SplitConfig:
    c = yaml.safe_load((ROOT / "configs" / "config.yaml").read_text())["splits"]
    return SplitConfig(pd.Timestamp(c["holdout_start"]), pd.Timestamp(c["holdout_end"]),
                       c["n_folds"], c["fold_months"])


def development_rows(df: pd.DataFrame, cfg: SplitConfig) -> pd.DataFrame:
    """Everything that may be used for modelling and tuning."""
    return df[df["target_month"] < cfg.holdout_start]


def walk_forward(df: pd.DataFrame, cfg: SplitConfig) -> Iterator[Fold]:
    dev = development_rows(df, cfg)
    for i in range(cfg.n_folds):
        start = cfg.holdout_start - pd.DateOffset(months=cfg.fold_months * (cfg.n_folds - i))
        stop = start + pd.DateOffset(months=cfg.fold_months)
        train = dev[dev["target_month"] < start]
        test = dev[(dev["target_month"] >= start) & (dev["target_month"] < stop)]
        if train.empty or test.empty:
            raise ValueError(f"Fold {i + 1} has an empty train or test set")
        yield Fold(i + 1, start, stop - pd.DateOffset(months=1), train, test)


def holdout_split(df: pd.DataFrame, cfg: SplitConfig) -> tuple[pd.DataFrame, pd.DataFrame]:
    """FINAL EVALUATION ONLY. Run once, after every modelling choice is frozen."""
    test = df[df["target_month"].between(cfg.holdout_start, cfg.holdout_end)]
    return development_rows(df, cfg), test


def _seasonal_interactions(df: pd.DataFrame) -> pd.DataFrame:
    month = df["month"].astype(str)
    return pd.DataFrame({
        "crop_month": df["crop"].astype(str) + "_" + month,
        "region_month": df["region"].astype(str) + "_" + month,
    })


def make_preprocessor() -> ColumnTransformer:
    """Unfitted. Call fit on a training window only, then transform that window and its test."""
    numeric = Pipeline([("impute", SimpleImputer(strategy="median", add_indicator=True)),
                        ("scale", StandardScaler())])
    seasonal = Pipeline([
        ("join", FunctionTransformer(_seasonal_interactions, validate=False)),
        ("ohe", OneHotEncoder(handle_unknown="ignore")),
    ])
    return ColumnTransformer([
        ("num", numeric, NUMERIC),
        ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL),
        ("seasonal", seasonal, ["crop", "region", "month"]),
    ], sparse_threshold=0.0)


def main() -> None:
    cfg = load_config()
    path = ROOT / "data" / "processed" / "features.csv"
    f = pd.read_csv(path, parse_dates=["target_month", "origin_month"])
    for fold in walk_forward(f, cfg):
        print(f"fold {fold.number}: train n={len(fold.train):>5}  test "
              f"{fold.test_start:%Y-%m}..{fold.test_end:%Y-%m} n={len(fold.test):>4}  "
              f"rise share {fold.test['target_rise'].mean():.1%}")
    # Only the size is printed: holdout answers are not looked at.
    print(f"holdout (sealed): n={len(holdout_split(f, cfg)[1])}")


if __name__ == "__main__":
    main()
