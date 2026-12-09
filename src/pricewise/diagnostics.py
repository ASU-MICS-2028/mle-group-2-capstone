"""Pre-full-run diagnostics: data adequacy, D-6 yam confounding, D-7 2023 anomalies, and overfitting.

Run before any full training run or holdout evaluation:
    python -m pricewise.diagnostics

Writes reports/diagnostics.md using development rows only (the final 12-month holdout is never
scored here; only its row count and D-7 raw-data anomaly counts are audited).
"""

from __future__ import annotations

import warnings
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.linear_model import HuberRegressor, LogisticRegression, Ridge
from sklearn.metrics import brier_score_loss, roc_auc_score
from sklearn.pipeline import make_pipeline

from pricewise import clean, splits, warning
from pricewise import evaluate as ev
from pricewise.models import boosting, common, forest, linear

ROOT = Path(__file__).resolve().parents[2]


def audit_data_adequacy(features: pd.DataFrame, cfg: splits.SplitConfig) -> pd.DataFrame:
    """Measure sample size, rise-event counts, and events-per-feature across folds."""
    n_num = len(splits.NUMERIC)
    n_cat_levels = int(sum(features[c].nunique(dropna=True) for c in splits.CATEGORICAL))
    approx_params = n_num * 2 + n_cat_levels  # numeric + missing indicators + one-hot levels

    rows = []
    for fold in splits.walk_forward(features, cfg):
        tr = common.usable_train(fold.train)
        te = common.usable_train(fold.test)
        rises = int((tr["target_rise"] == 1).sum())
        rows.append({
            "fold": f"{fold.test_start:%Y}-{fold.test_end:%y}",
            "train_rows": len(tr),
            "test_rows": len(te),
            "train_rises": rises,
            "rows_per_param": round(len(tr) / max(approx_params, 1), 1),
            "rises_per_param": round(rises / max(approx_params, 1), 1),
        })
    return pd.DataFrame(rows)


def audit_yam_overlap(raw: pd.DataFrame) -> pd.DataFrame:
    """Stratify the overlapping yam (kg vs tubers) market-months by source_method."""
    df = clean.select_wholesale_staples(raw)
    yam = df[df["crop"] == "yam"].copy()
    parsed = yam["unit"].map(clean._parse_unit)
    yam["kind"] = parsed.str[0]
    yam["size"] = parsed.str[1]

    tub = yam[yam["kind"] == "tubers"][["market", "month", "price", "size", "source_method"]]
    kgr = yam[yam["kind"] == "kg"][["market", "month", "price", "size", "source_method"]]
    j = tub.merge(kgr, on=["market", "month"], suffixes=("_tubers", "_kg"))
    if j.empty:
        return pd.DataFrame()
    j["implied_kg_per_tuber"] = j["size_kg"] * j["price_tubers"] / (j["size_tubers"] * j["price_kg"])
    j["same_source_method"] = j["source_method_tubers"] == j["source_method_kg"]
    return (
        j.groupby(["source_method_tubers", "source_method_kg", "same_source_method"], as_index=False)
        .agg(
            n=("implied_kg_per_tuber", "size"),
            median=("implied_kg_per_tuber", "median"),
            q25=("implied_kg_per_tuber", lambda s: s.quantile(0.25)),
            q75=("implied_kg_per_tuber", lambda s: s.quantile(0.75)),
            cv=("implied_kg_per_tuber", lambda s: s.std() / s.mean() if len(s) > 1 else np.nan),
        )
    )


def audit_anomalies(panel: pd.DataFrame, multiplier: float = 5.0) -> pd.DataFrame:
    """Flag rows exceeding `multiplier` x their own series median (D-7 check)."""
    obs = panel[~panel["is_gap"]].copy()
    med = obs.groupby(["crop", "market"])["price_ghs_kg"].transform("median")
    obs["ratio_to_median"] = obs["price_ghs_kg"] / med
    obs["year"] = obs["month"].dt.year
    flagged = obs[obs["ratio_to_median"] > multiplier]
    if flagged.empty:
        return pd.DataFrame(columns=["crop", "year", "source_method", "n_flagged", "max_ratio"])
    return (
        flagged.groupby(["crop", "year", "source_method"], as_index=False)
        .agg(n_flagged=("ratio_to_median", "size"), max_ratio=("ratio_to_median", "max"))
        .sort_values(["year", "n_flagged"], ascending=[False, False])
    )


def audit_regression_overfitting(features: pd.DataFrame, cfg: splits.SplitConfig) -> pd.DataFrame:
    """Compare in-sample (train) vs out-of-fold (val) MAE to detect overfitting."""
    specs = [
        ("ridge (change)", lambda tr: Ridge(alpha=linear.choose_alpha(tr, "change"))),
        ("huber (change)", lambda _tr: HuberRegressor(alpha=1.0, max_iter=1000)),
        ("random forest (change)", lambda _tr: RandomForestRegressor(**forest.PARAMS)),
        ("lightgbm (change)", lambda _tr: lgb.LGBMRegressor(**boosting.BASE_PARAMS, n_estimators=150)),
    ]
    records = []
    for fold in splits.walk_forward(features, cfg):
        tr = common.usable_train(fold.train)
        te = common.usable_train(fold.test)
        y_tr_log = np.log(tr["target_price"] / tr["lag_1"])
        x_tr = common.relative_clues(tr)
        x_te = common.relative_clues(te)

        for name, factory in specs:
            pipe = make_pipeline(splits.make_preprocessor(), factory(tr))
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                pipe.fit(x_tr, y_tr_log)
                pred_tr = tr["lag_1"] * np.exp(pipe.predict(x_tr))
                pred_te = te["lag_1"] * np.exp(pipe.predict(x_te))
            train_mae = float((tr["target_price"] - pred_tr).abs().mean())
            val_mae = float((te["target_price"] - pred_te).abs().mean())
            records.append({
                "model": name,
                "fold": f"{fold.test_start:%Y}-{fold.test_end:%y}",
                "train_MAE": train_mae,
                "val_MAE": val_mae,
                "gap_ratio": val_mae / max(train_mae, 1e-9),
            })
    df = pd.DataFrame(records)
    return (
        df.groupby("model", as_index=False)
        .agg(
            mean_train_MAE=("train_MAE", "mean"),
            mean_val_MAE=("val_MAE", "mean"),
            val_to_train_ratio=("gap_ratio", "mean"),
        )
    )


def audit_classifier_overfitting(features: pd.DataFrame, cfg: splits.SplitConfig) -> pd.DataFrame:
    """Compare train vs val ROC-AUC and Brier score (calibration) for rise classifiers."""
    specs = [
        ("logistic regression", lambda: LogisticRegression(max_iter=1000)),
        ("random forest", lambda: RandomForestClassifier(**warning.RF_CLF_PARAMS)),
        ("lightgbm", lambda: lgb.LGBMClassifier(**warning.LGB_CLF_PARAMS)),
    ]
    records = []
    for fold in splits.walk_forward(features, cfg):
        tr = warning.usable(fold.train)
        te = warning.usable(fold.test)
        y_tr = tr["target_rise"].astype(int).to_numpy()
        y_te = te["target_rise"].astype(int).to_numpy()
        x_tr = common.relative_clues(tr)
        x_te = common.relative_clues(te)

        for name, factory in specs:
            pipe = make_pipeline(splits.make_preprocessor(), factory())
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                pipe.fit(x_tr, y_tr)
                p_tr = pipe.predict_proba(x_tr)[:, 1]
                p_te = pipe.predict_proba(x_te)[:, 1]
            records.append({
                "model": name,
                "train_AUC": float(roc_auc_score(y_tr, p_tr)),
                "val_AUC": float(roc_auc_score(y_te, p_te)),
                "train_Brier": float(brier_score_loss(y_tr, p_tr)),
                "val_Brier": float(brier_score_loss(y_te, p_te)),
            })
    df = pd.DataFrame(records)
    summary = df.groupby("model", as_index=False).mean()
    summary["AUC_gap"] = summary["train_AUC"] - summary["val_AUC"]
    return summary


def render(adequacy: pd.DataFrame, yam_ov: pd.DataFrame, anomalies: pd.DataFrame,
           reg_ov: pd.DataFrame, clf_ov: pd.DataFrame) -> str:
    out = [
        "# Pre-run diagnostics: data adequacy, anomalies, and overfitting",
        "",
        "Generated by `python -m pricewise.diagnostics`. Walk-forward development folds only;",
        "the sealed holdout (`Aug 2022 - Jul 2023`) is not scored for modelling.",
        "",
        "## 1. Data adequacy (events per parameter)",
        "",
        "Rule of thumb: >= 20 rows/parameter for stable linear models and >= 10–20 positive",
        "events/parameter for binary classification.",
        "",
        *ev._table(adequacy),
        "## 2. D-6 Yam overlap confounding (`unit` vs `source_method`)",
        "",
        *(ev._table(yam_ov) if not yam_ov.empty else ["No overlapping yam rows found.", ""]),
        "## 3. D-7 Extreme price anomalies (> 5x series median)",
        "",
        *(ev._table(anomalies) if not anomalies.empty else ["No rows exceeded 5x median.", ""]),
        "## 4. Regression overfitting check (train vs walk-forward val MAE)",
        "",
        *ev._table(reg_ov),
        "## 5. Classifier overfitting & calibration check (AUC and Brier score)",
        "",
        "Lower Brier score = better probability calibration. Large `AUC_gap` = overfitting.",
        "",
        *ev._table(clf_ov),
    ]
    return "\n".join(out) + "\n"


def main() -> None:
    cfg_raw = ROOT / "data" / "raw" / "wfp_food_prices_gha.csv"
    panel = pd.read_csv(ROOT / "data" / "processed" / "panel.csv", parse_dates=["month"])
    features = pd.read_csv(
        ROOT / "data" / "processed" / "features.csv",
        parse_dates=["target_month", "origin_month"],
    )
    raw = pd.read_csv(cfg_raw)
    scfg = splits.load_config()

    text = render(
        audit_data_adequacy(features, scfg),
        audit_yam_overlap(raw),
        audit_anomalies(panel),
        audit_regression_overfitting(features, scfg),
        audit_classifier_overfitting(features, scfg),
    )
    out_path = ROOT / "reports" / "diagnostics.md"
    out_path.write_text(text)
    print(text)


if __name__ == "__main__":
    main()
