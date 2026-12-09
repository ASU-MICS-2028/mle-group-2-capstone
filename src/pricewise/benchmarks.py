"""Comprehensive evaluation benchmarks: PR-AUC, confusion matrices, log/original errors,
block-bootstrap 95% CIs, Diebold-Mariano tests, random-vs-temporal CV, and latency.

Run:
    python -m pricewise.benchmarks
Writes reports/benchmarks.md and saves out-of-fold predictions to data/processed/.
"""

from __future__ import annotations

import time
import warnings
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd
from scipy import stats
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import KFold
from sklearn.pipeline import make_pipeline

from pricewise import costs, splits, train, warning
from pricewise import evaluate as ev
from pricewise.models import boosting, common, forest, linear

ROOT = Path(__file__).resolve().parents[2]
SWEEP_GRID = (0.10, 0.20, 0.25, 0.30, 0.35, 0.40, 0.50, 0.60, 0.70)


def block_bootstrap_ci(values: np.ndarray, blocks: np.ndarray, n_boot: int = 1000,
                       seed: int = 42) -> tuple[float, float]:
    """95% CI resampling whole calendar-month blocks to preserve cross-market correlation."""
    rng = np.random.default_rng(seed)
    unique_blocks = np.unique(blocks)
    by_block = [values[blocks == b] for b in unique_blocks]
    means = np.empty(n_boot)
    k = len(by_block)
    for i in range(n_boot):
        idx = rng.integers(0, k, size=k)
        sample = np.concatenate([by_block[j] for j in idx])
        means[i] = sample.mean()
    return float(np.quantile(means, 0.025)), float(np.quantile(means, 0.975))


def diebold_mariano(err_model: np.ndarray, err_base: np.ndarray) -> tuple[float, float]:
    """Two-sided Diebold-Mariano test on absolute-error loss differential (negative = better)."""
    d = np.abs(err_model) - np.abs(err_base)
    n = len(d)
    if n < 5 or np.std(d, ddof=1) == 0:
        return 0.0, 1.0
    stat = float(d.mean() / (d.std(ddof=1) / np.sqrt(n)))
    pval = float(2.0 * (1.0 - stats.t.cdf(abs(stat), df=n - 1)))
    return stat, pval


def collect_oof_regression(features: pd.DataFrame, cfg: splits.SplitConfig) -> pd.DataFrame:
    candidates = {
        k: v for k, v in train.models().items()
        if not k.endswith("(price)")
    }
    frames = []
    for fold in splits.walk_forward(features, cfg):
        rows = fold.test[
            fold.test["target_price"].notna()
            & fold.test["lag_1"].notna()
            & fold.test["lag_12"].notna()
        ].copy()
        idx = pd.MultiIndex.from_frame(rows[ev.KEYS])
        s12 = ev.naive_scale(fold.train, "lag_12").reindex(idx).to_numpy()
        for name, model in candidates.items():
            pred = model(rows) if name in ev.MODELS else model(fold.train, rows)
            pred_arr = np.asarray(pred, dtype=float)
            actual = rows["target_price"].to_numpy(float)
            err = actual - pred_arr
            log_err = np.log(np.clip(actual, 1e-6, None)) - np.log(np.clip(pred_arr, 1e-6, None))
            frames.append(pd.DataFrame({
                "fold": f"{fold.test_start:%Y}-{fold.test_end:%y}",
                "target_month": rows["target_month"].to_numpy(),
                "crop": rows["crop"].to_numpy(),
                "market": rows["market"].to_numpy(),
                "region": rows["region"].to_numpy(),
                "source_method": rows["source_method"].to_numpy(),
                "model": name,
                "actual": actual,
                "pred": pred_arr,
                "err": err,
                "abs_err": np.abs(err),
                "sq_err": err ** 2,
                "log_abs_err": np.abs(log_err),
                "log_sq_err": log_err ** 2,
                "scaled_12": np.abs(err) / np.where(s12 > 0, s12, np.nan),
            }))
    return pd.concat(frames, ignore_index=True)


def summarise_regression(oof: pd.DataFrame) -> pd.DataFrame:
    base_err = oof[oof["model"] == "last value (reference)"]["err"].to_numpy()
    rows = []
    for model, g in oof.groupby("model", sort=False):
        lo, hi = block_bootstrap_ci(
            g["abs_err"].to_numpy(), g["target_month"].astype(str).to_numpy()
        )
        dm, pval = (
            (0.0, 1.0)
            if model == "last value (reference)"
            else diebold_mariano(g["err"].to_numpy(), base_err)
        )
        rows.append({
            "model": model,
            "MAE": float(g["abs_err"].mean()),
            "MAE_95CI": f"[{lo:.3f}, {hi:.3f}]",
            "RMSE": float(np.sqrt(g["sq_err"].mean())),
            "log_MAE": float(g["log_abs_err"].mean()),
            "log_RMSE": float(np.sqrt(g["log_sq_err"].mean())),
            "MASE_12": float(g["scaled_12"].mean()),
            "DM_vs_last": round(dm, 2),
            "DM_p": round(pval, 3),
        })
    return pd.DataFrame(rows).sort_values("MAE")


def collect_oof_warning(features: pd.DataFrame, cfg: splits.SplitConfig,
                        cost_cfg: dict) -> pd.DataFrame:
    frames = []
    for fold in splits.walk_forward(features, cfg):
        rows = warning.usable(fold.test)
        rows = rows[rows["crop"].map(lambda c: costs.advises(cost_cfg, c))].copy()
        rise = (rows["target_rise"] == 1).to_numpy()
        for name, proba in warning.MODELS.items():
            p = proba(fold.train, rows)
            thr = warning.choose_thresholds(fold.train, proba, cost_cfg)
            for scenario in costs.SCENARIOS:
                hold = p >= thr[scenario]
                rate = warning.rates(rows, cost_cfg, scenario)
                frames.append(pd.DataFrame({
                    "fold": f"{fold.test_start:%Y}-{fold.test_end:%y}",
                    "target_month": rows["target_month"].to_numpy(),
                    "crop": rows["crop"].to_numpy(),
                    "market": rows["market"].to_numpy(),
                    "region": rows["region"].to_numpy(),
                    "source_method": rows["source_method"].to_numpy(),
                    "model": name,
                    "scenario": scenario,
                    "rise": rise,
                    "p": p,
                    "threshold": thr[scenario],
                    "hold": hold,
                    "cost": warning.row_costs(rows, hold, cost_cfg, scenario),
                    "net_gain": np.where(
                        hold,
                        costs.net_gain(rows["lag_1"], rows["target_price"], rate,
                                       cost_cfg["bag_kg"]),
                        0.0,
                    ),
                }))
    return pd.concat(frames, ignore_index=True)


def summarise_classification(oof_w: pd.DataFrame, scenario: str = "low") -> pd.DataFrame:
    sub = oof_w[oof_w["scenario"] == scenario]
    rows = []
    for model, g in sub.groupby("model", sort=False):
        y = g["rise"].astype(int).to_numpy()
        p = g["p"].to_numpy(float)
        h = g["hold"].astype(int).to_numpy()
        tp = int(((h == 1) & (y == 1)).sum())
        fp = int(((h == 1) & (y == 0)).sum())
        fn = int(((h == 0) & (y == 1)).sum())
        tn = int(((h == 0) & (y == 0)).sum())
        lo, hi = block_bootstrap_ci(
            g["net_gain"].to_numpy(), g["target_month"].astype(str).to_numpy()
        )
        rows.append({
            "model": model,
            "PR_AUC": float(average_precision_score(y, p)),
            "ROC_AUC": float(roc_auc_score(y, p)),
            "Brier": float(brier_score_loss(y, p)),
            "Prec": float(precision_score(y, h, zero_division=0)),
            "Rec": float(recall_score(y, h, zero_division=0)),
            "F1": float(f1_score(y, h, zero_division=0)),
            "TP/FP/FN/TN": f"{tp}/{fp}/{fn}/{tn}",
            "net_GHS": float(g["net_gain"].mean()),
            "net_95CI": f"[{lo:.2f}, {hi:.2f}]",
        })
    return pd.DataFrame(rows).sort_values("net_GHS", ascending=False)


def threshold_sweep(oof_w: pd.DataFrame, model: str, cost_cfg: dict,
                    features: pd.DataFrame) -> pd.DataFrame:
    sub = oof_w[(oof_w["model"] == model) & (oof_w["scenario"] == "low")].merge(
        features[["crop", "market", "target_month", "lag_1", "target_price"]],
        on=["crop", "market", "target_month"],
        how="left",
    )
    y = sub["rise"].astype(int).to_numpy()
    p = sub["p"].to_numpy(float)
    rows = []
    for t in SWEEP_GRID:
        h = (p >= t).astype(int)
        gains = {}
        for scenario in costs.SCENARIOS:
            rate = warning.rates(sub, cost_cfg, scenario)
            gains[scenario] = float(np.where(
                h == 1,
                costs.net_gain(sub["lag_1"], sub["target_price"], rate, cost_cfg["bag_kg"]),
                0.0,
            ).mean())
        rows.append({
            "threshold": t,
            "hold_rate": float(h.mean()),
            "precision": float(precision_score(y, h, zero_division=0)),
            "recall": float(recall_score(y, h, zero_division=0)),
            "F1": float(f1_score(y, h, zero_division=0)),
            "false_holds": int(((h == 1) & (y == 0)).sum()),
            "missed_rises": int(((h == 0) & (y == 1)).sum()),
            "net_low": gains["low"],
            "net_high": gains["high"],
        })
    return pd.DataFrame(rows)


def random_vs_temporal_cv(features: pd.DataFrame, cfg: splits.SplitConfig,
                          oof_reg: pd.DataFrame) -> pd.DataFrame:
    dev = splits.development_rows(features, cfg)
    dev = dev[dev["target_price"].notna() & dev["lag_1"].notna() & dev["lag_12"].notna()].copy()
    kf = KFold(n_splits=5, shuffle=True, random_state=42)
    specs = [
        ("ridge (change)", lambda: Ridge(alpha=10.0)),
        ("lightgbm (change)", lambda: lgb.LGBMRegressor(**boosting.BASE_PARAMS, n_estimators=120)),
    ]
    rows = []
    for name, factory in specs:
        rand_errs = []
        for tr_i, te_i in kf.split(dev):
            tr, te = dev.iloc[tr_i], dev.iloc[te_i]
            pipe = make_pipeline(splits.make_preprocessor(), factory())
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                pipe.fit(common.relative_clues(tr), np.log(tr["target_price"] / tr["lag_1"]))
                pred = te["lag_1"] * np.exp(pipe.predict(common.relative_clues(te)))
            rand_errs.append((te["target_price"] - pred).abs().to_numpy())
        rand_mae = float(np.concatenate(rand_errs).mean())
        wf_mae = float(oof_reg[oof_reg["model"] == name]["abs_err"].mean())
        rows.append({
            "model": name,
            "random_5fold_MAE": rand_mae,
            "walk_forward_MAE": wf_mae,
            "inflation_pct": round(100.0 * (wf_mae - rand_mae) / wf_mae, 1),
        })
    return pd.DataFrame(rows)


def latency_benchmark(features: pd.DataFrame, cfg: splits.SplitConfig) -> pd.DataFrame:
    dev = common.usable_train(splits.development_rows(features, cfg))
    x_tr = common.relative_clues(dev)
    y_reg = np.log(dev["target_price"] / dev["lag_1"])
    y_clf = dev["target_rise"].fillna(0).astype(int)
    one_row = x_tr.iloc[[-1]]

    specs = [
        ("ridge (reg)", lambda: Ridge(alpha=10.0), y_reg, False),
        ("lasso (reg)", lambda: linear.Lasso(alpha=1e-3, max_iter=5000), y_reg, False),
        ("random forest (reg)", lambda: forest.RandomForestRegressor(**forest.PARAMS), y_reg, False),
        ("lightgbm (reg)", lambda: lgb.LGBMRegressor(**boosting.BASE_PARAMS, n_estimators=120), y_reg, False),
        ("logistic (clf)", lambda: LogisticRegression(max_iter=1000), y_clf, True),
        ("lightgbm (clf)", lambda: lgb.LGBMClassifier(**warning.LGB_CLF_PARAMS), y_clf, True),
    ]
    rows = []
    for name, factory, y, is_clf in specs:
        pipe = make_pipeline(splits.make_preprocessor(), factory())
        t0 = time.perf_counter()
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            pipe.fit(x_tr, y)
        train_ms = (time.perf_counter() - t0) * 1000.0

        t1 = time.perf_counter()
        n_calls = 200
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            for _ in range(n_calls):
                if is_clf:
                    pipe.predict_proba(one_row)
                else:
                    pipe.predict(one_row)
        infer_ms = (time.perf_counter() - t1) * 1000.0 / n_calls
        rows.append({
            "model": name,
            "train_ms": round(train_ms, 1),
            "single_pred_ms": round(infer_ms, 2),
        })
    return pd.DataFrame(rows)


def main() -> None:
    features = pd.read_csv(
        ROOT / "data" / "processed" / "features.csv",
        parse_dates=["target_month", "origin_month"],
    )
    scfg = splits.load_config()
    ccfg = costs.load()

    oof_reg = collect_oof_regression(features, scfg)
    oof_w = collect_oof_warning(features, scfg, ccfg)
    oof_reg.to_csv(ROOT / "data" / "processed" / "oof_regression.csv", index=False)
    oof_w.to_csv(ROOT / "data" / "processed" / "oof_warning.csv", index=False)

    reg_tbl = summarise_regression(oof_reg)
    clf_low = summarise_classification(oof_w, "low")
    clf_high = summarise_classification(oof_w, "high")
    sweep = threshold_sweep(oof_w, "lightgbm", ccfg, features)
    leak_cmp = random_vs_temporal_cv(features, scfg, oof_reg)
    lat_tbl = latency_benchmark(features, scfg)

    out = [
        "# Evaluation benchmarks: metrics, CIs, confusion matrices, leakage & latency",
        "",
        "Generated by `python -m pricewise.benchmarks`. Walk-forward development folds only;",
        "the sealed holdout (`Aug 2022 - Jul 2023`) is untouched.",
        "",
        "## 1. Regression: original & log scales, 95% block-bootstrap CIs, Diebold-Mariano vs last value",
        "",
        *ev._table(reg_tbl),
        "## 2. Classification: PR-AUC, ROC-AUC, Brier, Precision/Recall/F1 & Confusion Matrix (low cost)",
        "",
        *ev._table(clf_low),
        "## 3. Classification: high cost scenario",
        "",
        *ev._table(clf_high),
        "## 4. Threshold sweep for calibrated LightGBM",
        "",
        *ev._table(sweep),
        "## 5. Validation integrity: Random 5-fold CV vs Walk-Forward temporal CV",
        "",
        "Positive `inflation_pct` shows how much random shuffling understates real deployment error.",
        "",
        *ev._table(leak_cmp),
        "## 6. Compute & inference latency (CPU)",
        "",
        *ev._table(lat_tbl),
    ]
    text = "\n".join(out) + "\n"
    (ROOT / "reports" / "benchmarks.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
