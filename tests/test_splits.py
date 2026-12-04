import numpy as np
import pandas as pd
import pytest

from pricewise import splits as sp

CFG = sp.SplitConfig(pd.Timestamp("2022-08-01"), pd.Timestamp("2023-07-01"), 5, 12)


def _features():
    months = pd.date_range("2010-01-01", "2023-07-01", freq="MS")
    n = len(months)
    rng = np.random.default_rng(0)
    df = pd.DataFrame({"target_month": months, "month": months.month,
                       "region": "R", "crop": "maize", "target_rise": 0.0})
    for c in sp.NUMERIC:
        df[c] = rng.normal(size=n)
    df.loc[::7, "lag_12"] = np.nan
    return df


def test_holdout_is_the_final_twelve_months_and_never_in_a_fold():
    df = _features()
    _, test = sp.holdout_split(df, CFG)
    assert len(test) == 12
    for fold in sp.walk_forward(df, CFG):
        assert fold.train["target_month"].max() < CFG.holdout_start
        assert fold.test["target_month"].max() < CFG.holdout_start


def test_folds_move_forward_without_overlap():
    folds = list(sp.walk_forward(_features(), CFG))
    assert len(folds) == 5
    assert folds[0].test_start == pd.Timestamp("2017-08-01")
    assert folds[-1].test_end == pd.Timestamp("2022-07-01")
    for f in folds:
        assert f.train["target_month"].max() < f.test["target_month"].min()
        assert len(f.test) == 12
    tests = pd.concat([f.test for f in folds])
    assert not tests["target_month"].duplicated().any()
    assert [len(f.train) for f in folds] == sorted(len(f.train) for f in folds)


def test_config_file_matches_the_brief():
    cfg = sp.load_config()
    assert cfg.holdout_start == pd.Timestamp("2022-08-01")
    assert cfg.holdout_end == pd.Timestamp("2023-07-01")


def test_imputer_and_scaler_learn_from_training_window_only():
    df = _features()
    fold = next(iter(sp.walk_forward(df, CFG)))
    pre = sp.make_preprocessor().fit(fold.train)
    numeric = pre.named_transformers_["num"]
    medians = numeric.named_steps["impute"].statistics_
    assert medians == pytest.approx(fold.train[sp.NUMERIC].median().to_numpy())
    # Wildly changing everything from the test window onward must not move what was learned.
    tampered = df.copy()
    tampered.loc[tampered["target_month"] >= fold.test_start, sp.NUMERIC] = 1e6
    again = sp.make_preprocessor().fit(next(iter(sp.walk_forward(tampered, CFG))).train)
    a, b = numeric.named_steps, again.named_transformers_["num"].named_steps
    assert a["impute"].statistics_ == pytest.approx(b["impute"].statistics_)
    assert a["scale"].mean_ == pytest.approx(b["scale"].mean_)
    assert not np.isnan(np.asarray(pre.transform(fold.test)[:, :5], dtype=float)).any()
