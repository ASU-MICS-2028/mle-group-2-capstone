"""Export the frozen D-20 LightGBM bundle to artifacts/pricewise_d20_bundle.joblib.

Fitted strictly on development rows (months before Aug 2022) so the sealed holdout is untouched.
Run:
    python -m pricewise.export_model
"""

from __future__ import annotations

import platform
import warnings
from pathlib import Path

import joblib
import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

from pricewise import costs, intervals, splits, warning
from pricewise.models import boosting, common

ROOT = Path(__file__).resolve().parents[2]
BUNDLE_PATH = ROOT / "artifacts" / "pricewise_d20_bundle.joblib"


def fit_bundle(features: pd.DataFrame, cfg: dict) -> dict:
    dev = splits.development_rows(features, splits.load_config())
    reg_tr = common.usable_train(dev)

    cut = reg_tr["target_month"].max() - pd.DateOffset(months=boosting.INNER_MONTHS - 1)
    early, late = reg_tr[reg_tr["target_month"] < cut], reg_tr[reg_tr["target_month"] >= cut]
    best_iters = 100
    if len(early) >= 30 and len(late) >= 10:
        pre_in = splits.make_preprocessor()
        xe = pre_in.fit_transform(common.relative_clues(early))
        ye = np.log(early["target_price"] / early["lag_1"]).to_numpy(float)
        xl = pre_in.transform(common.relative_clues(late))
        yl = np.log(late["target_price"] / late["lag_1"]).to_numpy(float)
        probe = lgb.LGBMRegressor(**boosting.BASE_PARAMS, n_estimators=600)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            probe.fit(xe, ye, eval_set=[(xl, yl)], callbacks=[lgb.early_stopping(30, verbose=False)])
        best_iters = max(20, int(probe.best_iteration_ or 100))

    reg_pipe = make_pipeline(
        splits.make_preprocessor(),
        lgb.LGBMRegressor(**boosting.BASE_PARAMS, n_estimators=best_iters),
    )
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        reg_pipe.fit(common.relative_clues(reg_tr), np.log(reg_tr["target_price"] / reg_tr["lag_1"]))

    clf_tr = warning.usable(dev)
    clf_pipe = make_pipeline(
        splits.make_preprocessor(),
        lgb.LGBMClassifier(**warning.LGB_CLF_PARAMS),
    )
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        clf_pipe.fit(common.relative_clues(clf_tr), clf_tr["target_rise"].astype(int))

    base_fn = warning._classifier(lambda: lgb.LGBMClassifier(**warning.LGB_CLF_PARAMS))
    oof_p, oof_y = [], []
    for e_blk, blk in warning.inner_blocks(dev):
        eu, bu = warning.usable(e_blk), warning.usable(blk)
        if len(eu) >= 50 and len(bu) >= 20 and eu["target_rise"].nunique() == 2:
            oof_p.append(base_fn(eu, bu))
            oof_y.append(bu["target_rise"].astype(int).to_numpy())
    platt = None
    if oof_p:
        cal_x = np.clip(np.concatenate(oof_p), 1e-6, 1 - 1e-6)
        cal_y = np.concatenate(oof_y)
        if np.unique(cal_y).size == 2:
            platt = LogisticRegression(C=1.0).fit(
                np.log(cal_x / (1 - cal_x)).reshape(-1, 1), cal_y
            )

    proba_fn = warning.MODELS["lightgbm"]
    thresholds = warning.choose_thresholds(dev, proba_fn, cfg)
    quantiles = intervals.fit_quantiles(dev, intervals.FORECASTERS["lightgbm (change)"], (0.8, 0.9))
    seasonal = clf_tr.groupby(["crop", "month"])["target_rise"].mean().to_dict()

    return {
        "regressor": reg_pipe,
        "classifier": clf_pipe,
        "platt": platt,
        "thresholds": thresholds,
        "quantiles": quantiles,
        "costs_cfg": cfg,
        "seasonal_rates": seasonal,
        "metadata": {
            "decision": "D-20",
            "train_rows": len(dev),
            "train_end": str(dev["target_month"].max().date()),
            "reg_n_estimators": best_iters,
            "python": platform.python_version(),
            "lightgbm": lgb.__version__,
        },
    }


def load_bundle(path: Path = BUNDLE_PATH) -> dict:
    return joblib.load(path)


def score(bundle: dict, rows: pd.DataFrame) -> pd.DataFrame:
    """Score feature rows directly from a saved joblib bundle (no retraining)."""
    rows = rows.reset_index(drop=True)
    x = common.relative_clues(rows)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        log_ret = bundle["regressor"].predict(x)
        raw_p = bundle["classifier"].predict_proba(x)[:, 1]
    if bundle["platt"] is not None:
        clipped = np.clip(raw_p, 1e-6, 1 - 1e-6)
        p = bundle["platt"].predict_proba(np.log(clipped / (1 - clipped)).reshape(-1, 1))[:, 1]
    else:
        p = raw_p

    forecast = rows["lag_1"].to_numpy(float) * np.exp(log_ret)
    lo, hi = intervals.price_range(forecast, rows["crop"], bundle["quantiles"], 0.8)
    out = pd.DataFrame({
        "crop": rows["crop"],
        "market": rows["market"],
        "region": rows["region"],
        "price_now": rows["lag_1"],
        "forecast": forecast,
        "forecast_low": lo,
        "forecast_high": hi,
        "p_rise": p,
    })
    cfg = bundle["costs_cfg"]
    for s in costs.SCENARIOS:
        rate = warning.rates(rows, cfg, s)
        hold = p >= bundle["thresholds"][s]
        advice = np.where(hold, "hold", "sell")
        out[f"advice_{s}"] = np.where(np.isnan(rate), "no hold advice", advice)
    return out


def main() -> None:
    features = pd.read_csv(
        ROOT / "data" / "processed" / "features.csv",
        parse_dates=["target_month", "origin_month"],
    )
    bundle = fit_bundle(features, costs.load())
    BUNDLE_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, BUNDLE_PATH, compress=3)
    size_kb = BUNDLE_PATH.stat().st_size / 1024
    print(f"Saved {BUNDLE_PATH.relative_to(ROOT)} ({size_kb:.1f} KB)  meta={bundle['metadata']}")


if __name__ == "__main__":
    main()
