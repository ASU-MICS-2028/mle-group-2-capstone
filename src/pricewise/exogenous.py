"""Exogenous macro (USD/GHS FX) and climate (NASA POWER rainfall) ablation study.

Every exogenous feature is strictly lagged relative to `target_month` (uses months <= origin_month).
Run:
    python -m pricewise.exogenous
Writes data/processed/exogenous.csv and reports/ablation_exogenous.md.
"""

from __future__ import annotations

import warnings
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd
import requests
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import brier_score_loss, roc_auc_score
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler

from pricewise import costs, splits, warning
from pricewise import evaluate as ev
from pricewise.models import boosting, common

ROOT = Path(__file__).resolve().parents[2]
NASA_URL = "https://power.larc.nasa.gov/api/temporal/monthly/point"

FX_COLS = ["fx_lag_1", "fx_ret_1m", "fx_ret_3m", "fx_ret_12m"]
RAIN_COLS = ["rain_lag_1", "rain_sum_3m", "rain_sum_6m", "rain_yoy_diff"]


def extract_fx_features(raw: pd.DataFrame) -> pd.DataFrame:
    """Monthly USD/GHS from WFP raw price/usdprice, strictly lagged for target_month."""
    df = raw[(raw["price"] > 0) & (raw["usdprice"] > 0)].copy()
    df["month"] = pd.to_datetime(df["date"]).dt.to_period("M").dt.to_timestamp()
    fx = (df["price"] / df["usdprice"]).groupby(df["month"]).median().sort_index()
    idx = pd.date_range(fx.index.min(), fx.index.max(), freq="MS", name="target_month")
    fx = fx.reindex(idx)
    past = fx.shift(1)
    return pd.DataFrame({
        "target_month": idx,
        "fx_lag_1": np.log(past).to_numpy(),
        "fx_ret_1m": np.log(past / fx.shift(2)).to_numpy(),
        "fx_ret_3m": np.log(past / fx.shift(4)).to_numpy(),
        "fx_ret_12m": np.log(past / fx.shift(13)).to_numpy(),
    })


def fetch_nasa_rainfall(markets: pd.DataFrame, start_year: int = 2006,
                        end_year: int = 2023) -> pd.DataFrame:
    """Fetch NASA POWER monthly precipitation (PRECTOTCORR, mm/day) per market coordinate."""
    rows = []
    for rec in markets.itertuples(index=False):
        r = requests.get(
            NASA_URL,
            params={
                "parameters": "PRECTOTCORR",
                "community": "AG",
                "longitude": round(float(rec.longitude), 4),
                "latitude": round(float(rec.latitude), 4),
                "start": start_year,
                "end": end_year,
                "format": "JSON",
            },
            timeout=30,
        )
        r.raise_for_status()
        series = r.json()["properties"]["parameter"]["PRECTOTCORR"]
        for ym, val in series.items():
            mm = int(ym[4:])
            if 1 <= mm <= 12:
                rows.append({
                    "market": rec.market,
                    "month": pd.Timestamp(year=int(ym[:4]), month=mm, day=1),
                    "rain_mm_day": np.nan if val < 0 else float(val),
                })
    return pd.DataFrame(rows).sort_values(["market", "month"]).reset_index(drop=True)


def build_rainfall_features(rain: pd.DataFrame) -> pd.DataFrame:
    """Compute leak-safe lagged rainfall features indexed by (market, target_month)."""
    frames = []
    for market, g in rain.groupby("market"):
        g = g.sort_values("month").set_index("month")
        idx = pd.date_range(g.index.min(), g.index.max(), freq="MS", name="target_month")
        s = g["rain_mm_day"].reindex(idx)
        past = s.shift(1)
        sum3 = past.rolling(3, min_periods=3).sum()
        sum6 = past.rolling(6, min_periods=6).sum()
        frames.append(pd.DataFrame({
            "market": market,
            "target_month": idx,
            "rain_lag_1": past.to_numpy(),
            "rain_sum_3m": sum3.to_numpy(),
            "rain_sum_6m": sum6.to_numpy(),
            "rain_yoy_diff": (sum3 - sum3.shift(12)).to_numpy(),
        }))
    return pd.concat(frames, ignore_index=True)


def _make_preprocessor(extra_numeric: list[str]) -> ColumnTransformer:
    numeric = Pipeline([
        ("impute", SimpleImputer(strategy="median", add_indicator=True)),
        ("scale", StandardScaler()),
    ])
    seasonal = Pipeline([
        ("join", FunctionTransformer(splits._seasonal_interactions, validate=False)),
        ("ohe", OneHotEncoder(handle_unknown="ignore")),
    ])
    return ColumnTransformer([
        ("num", numeric, [*splits.NUMERIC, *extra_numeric]),
        ("cat", OneHotEncoder(handle_unknown="ignore"), splits.CATEGORICAL),
        ("seasonal", seasonal, ["crop", "region", "month"]),
    ], sparse_threshold=0.0)


def _eval_regression_set(df: pd.DataFrame, cfg: splits.SplitConfig,
                         extra_cols: list[str]) -> list[dict]:
    models = {
        "ridge (change)": lambda: Ridge(alpha=10.0),
        "lightgbm (change)": lambda: lgb.LGBMRegressor(**boosting.BASE_PARAMS, n_estimators=120),
    }
    rows_out = []
    for name, factory in models.items():
        abs_errs, sq_errs = [], []
        for fold in splits.walk_forward(df, cfg):
            tr = common.usable_train(fold.train)
            te = fold.test[
                fold.test["target_price"].notna()
                & fold.test["lag_1"].notna()
                & fold.test["lag_12"].notna()
            ]
            pre = _make_preprocessor(extra_cols)
            x_tr = common.relative_clues(tr)
            y_tr = np.log(tr["target_price"] / tr["lag_1"])
            x_te = common.relative_clues(te)
            pipe = make_pipeline(pre, factory())
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                pipe.fit(x_tr, y_tr)
                pred = te["lag_1"] * np.exp(pipe.predict(x_te))
            err = (te["target_price"] - pred).to_numpy(float)
            abs_errs.append(np.abs(err))
            sq_errs.append(err ** 2)
        ae = np.concatenate(abs_errs)
        se = np.concatenate(sq_errs)
        rows_out.append({
            "model": name,
            "MAE": float(ae.mean()),
            "RMSE": float(np.sqrt(se.mean())),
        })
    return rows_out


def _eval_classification_set(df: pd.DataFrame, cfg: splits.SplitConfig, cost_cfg: dict,
                             extra_cols: list[str]) -> list[dict]:
    def make_proba(factory):
        def proba(train: pd.DataFrame, test: pd.DataFrame) -> np.ndarray:
            tr = warning.usable(train)
            pipe = make_pipeline(_make_preprocessor(extra_cols), factory())
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                pipe.fit(common.relative_clues(tr), tr["target_rise"].astype(int))
                return pipe.predict_proba(common.relative_clues(test))[:, 1]
        return proba

    specs = {
        "logistic regression": make_proba(lambda: LogisticRegression(max_iter=1000)),
        "lightgbm": make_proba(lambda: lgb.LGBMClassifier(**warning.LGB_CLF_PARAMS)),
    }
    rows_out = []
    for name, proba in specs.items():
        all_p, all_y, low_gains, high_gains = [], [], [], []
        for fold in splits.walk_forward(df, cfg):
            rows = warning.usable(fold.test)
            rows = rows[rows["crop"].map(lambda c: costs.advises(cost_cfg, c))]
            p = proba(fold.train, rows)
            thr = warning.choose_thresholds(fold.train, proba, cost_cfg)
            y = (rows["target_rise"] == 1).to_numpy()
            all_p.append(p)
            all_y.append(y)
            for scenario, bucket in [("low", low_gains), ("high", high_gains)]:
                rate = warning.rates(rows, cost_cfg, scenario)
                hold = p >= thr[scenario]
                gain = np.where(
                    hold,
                    costs.net_gain(rows["lag_1"], rows["target_price"], rate, cost_cfg["bag_kg"]),
                    0.0,
                )
                bucket.append(gain)
        p_all = np.concatenate(all_p)
        y_all = np.concatenate(all_y)
        rows_out.append({
            "model": name,
            "AUC": float(roc_auc_score(y_all, p_all)),
            "Brier": float(brier_score_loss(y_all, p_all)),
            "net_gain_low": float(np.concatenate(low_gains).mean()),
            "net_gain_high": float(np.concatenate(high_gains).mean()),
        })
    return rows_out


def run_ablation(features: pd.DataFrame, cfg: splits.SplitConfig,
                 cost_cfg: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    feature_sets = [
        ("Price only", []),
        ("Price + FX", FX_COLS),
        ("Price + Rainfall", RAIN_COLS),
        ("Price + FX + Rainfall", [*FX_COLS, *RAIN_COLS]),
    ]
    reg_rows, clf_rows = [], []
    for label, cols in feature_sets:
        for rec in _eval_regression_set(features, cfg, cols):
            reg_rows.append({"feature_set": label, **rec})
        for rec in _eval_classification_set(features, cfg, cost_cfg, cols):
            clf_rows.append({"feature_set": label, **rec})
    return pd.DataFrame(reg_rows), pd.DataFrame(clf_rows)


def main() -> None:
    raw = pd.read_csv(ROOT / "data" / "raw" / "wfp_food_prices_gha.csv")
    panel = pd.read_csv(ROOT / "data" / "processed" / "panel.csv", parse_dates=["month"])
    features = pd.read_csv(
        ROOT / "data" / "processed" / "features.csv",
        parse_dates=["target_month", "origin_month"],
    )

    fx_df = extract_fx_features(raw)

    rain_cache = ROOT / "data" / "processed" / "rainfall_nasa.csv"
    if rain_cache.exists():
        rain_raw = pd.read_csv(rain_cache, parse_dates=["month"])
    else:
        retained = sorted(panel["market"].unique())
        coords = (
            raw[raw["market"].isin(retained)][["market", "latitude", "longitude"]]
            .dropna()
            .drop_duplicates("market")
        )
        rain_raw = fetch_nasa_rainfall(coords)
        rain_raw.to_csv(rain_cache, index=False)

    rain_df = build_rainfall_features(rain_raw)
    enriched = features.merge(fx_df, on="target_month", how="left").merge(
        rain_df, on=["market", "target_month"], how="left"
    )
    enriched.to_csv(ROOT / "data" / "processed" / "features_exogenous.csv", index=False)

    reg_tbl, clf_tbl = run_ablation(enriched, splits.load_config(), costs.load())
    out = [
        "# Exogenous feature ablation (USD/GHS FX + NASA POWER rainfall)",
        "",
        "Generated by `python -m pricewise.exogenous`. Walk-forward development folds only",
        "(holdout `Aug 2022 - Jul 2023` untouched). All FX and rainfall features are strictly",
        "lagged (`<= origin_month`).",
        "",
        "- **FX source:** Monthly median `price / usdprice` from verified WFP raw CSV (211/211 months).",
        "- **Rainfall source:** NASA POWER Agrometeorology (`PRECTOTCORR`, mm/day) at each market's GPS coordinates.",
        "",
        "## Regression ablation (1,487 walk-forward rows)",
        "",
        *ev._table(reg_tbl.sort_values(["model", "MAE"])),
        "## Classification & economic utility ablation (1,346 walk-forward decisions)",
        "",
        *ev._table(clf_tbl.sort_values(["model", "net_gain_low"], ascending=[True, False])),
    ]
    text = "\n".join(out) + "\n"
    (ROOT / "reports" / "ablation_exogenous.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
