"""Post-holdout v2 research upgrades (walk-forward CV + causal shock stress-test).

Keeps frozen D-20 models and reports/holdout.md completely untouched. Evaluates:
  1. Causal D-7 anomaly quarantine + D-6 yam unit-break masking & sensitivity sweep
  2. Spatial producing-hub lead-lag features (Techiman, Tamale, Ejura -> consumer markets)
  3. Linear-GBDT stacking + crop-specific cost thresholds
  4. Adaptive Conformal Inference (ACI, Gibbs & Candes 2021) + macro-FX circuit breaker

Run:
    python -m pricewise.v2_experiments
Writes reports/v2_experiments.md and reports/figures/fig09_v2_upgrades_ablation.png.
"""

from __future__ import annotations

import warnings
from pathlib import Path

import lightgbm as lgb
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Lasso, LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler

from pricewise import clean, costs, exogenous, intervals, splits, warning
from pricewise import evaluate as ev
from pricewise import features as ft
from pricewise.models import boosting, common

ROOT = Path(__file__).resolve().parents[2]
HUB_MARKETS = ("Techiman", "Tamale", "Ejura")
SPATIAL_COLS = ["hub_ret_1m", "hub_ret_3m", "price_vs_hub"]


def causal_anomaly_flags(panel: pd.DataFrame, multiplier: float = 5.0,
                         min_obs: int = 12) -> pd.DataFrame:
    """Flag wfp_aggregate rows exceeding `multiplier` x strictly past expanding median."""
    out = panel.sort_values(["crop", "market", "month"]).copy()
    flags = np.zeros(len(out), dtype=bool)
    unit_breaks = np.zeros(len(out), dtype=bool)

    for _, g in out.groupby(["crop", "market"]):
        idx = g.index
        past_med = g["price_ghs_kg"].shift(1).expanding(min_periods=min_obs).median()
        is_agg = g["source_method"].isin(["wfp_aggregate", "market_and_aggregate"])
        bad = is_agg & g["price_ghs_kg"].notna() & past_med.notna() & (
            g["price_ghs_kg"] > multiplier * past_med
        )
        flags[idx] = bad.to_numpy()

        assumed = g["kg_factor_assumed"].astype(bool)
        prev_assumed = assumed.shift(1)
        brk = prev_assumed.notna() & (assumed != prev_assumed)
        unit_breaks[idx] = brk.to_numpy()

    out["is_causal_anomaly"] = flags
    out["is_unit_break"] = unit_breaks
    return out


def build_spatial_hub_features(panel: pd.DataFrame) -> pd.DataFrame:
    """Compute strictly lagged producing-hub returns for (crop, target_month)."""
    hub = panel[panel["market"].isin(HUB_MARKETS) & (~panel["is_gap"])].copy()
    hub_monthly = (
        hub.groupby(["crop", "month"], as_index=False)["price_ghs_kg"]
        .median()
        .sort_values(["crop", "month"])
    )
    frames = []
    for crop, g in hub_monthly.groupby("crop"):
        g = g.set_index("month").sort_index()
        idx = pd.date_range(g.index.min(), g.index.max(), freq="MS", name="target_month")
        s = g["price_ghs_kg"].reindex(idx)
        past = s.shift(1)
        frames.append(pd.DataFrame({
            "crop": crop,
            "target_month": idx,
            "hub_lag_1": past.to_numpy(),
            "hub_ret_1m": np.log(past / s.shift(2)).to_numpy(),
            "hub_ret_3m": np.log(past / s.shift(4)).to_numpy(),
        }))
    return pd.concat(frames, ignore_index=True)


def attach_spatial_features(features: pd.DataFrame, panel: pd.DataFrame) -> pd.DataFrame:
    hub_df = build_spatial_hub_features(panel)
    out = features.merge(hub_df, on=["crop", "target_month"], how="left")
    out["price_vs_hub"] = np.log(
        np.clip(out["lag_1"], 1e-6, None) / np.clip(out["hub_lag_1"], 1e-6, None)
    )
    return out.replace([np.inf, -np.inf], np.nan)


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


def yam_sensitivity_sweep(raw: pd.DataFrame, cfg: splits.SplitConfig) -> pd.DataFrame:
    """D-6 sensitivity check across q25, median, q75 kg/tuber and drop-yam ablation."""
    base_df = clean.select_wholesale_staples(raw)
    stats = clean.estimate_kg_per_tuber(base_df)
    variants = [
        ("q25 (1.93 kg/tuber)", stats["q25"], False),
        ("median (2.39 kg/tuber)", stats["median"], False),
        ("q75 (4.54 kg/tuber)", stats["q75"], False),
        ("drop yam (3 crops)", stats["median"], True),
    ]
    rows = []
    for label, factor, drop_yam in variants:
        df, _ = clean.harmonise_units(base_df, factor, stats)
        df, _ = clean.resolve_duplicates(df)
        df = clean.select_series(df, 120)
        if drop_yam:
            df = df[df["crop"] != "yam"]
        panel = clean.build_panel(df)
        feats = ft.build_features(panel)
        errs, base_errs = [], []
        for fold in splits.walk_forward(feats, cfg):
            te = fold.test[
                fold.test["target_price"].notna()
                & fold.test["lag_1"].notna()
                & fold.test["lag_12"].notna()
            ]
            pred = boosting.fit_predict(fold.train, te, target="change")
            errs.append((te["target_price"] - pred).abs().to_numpy())
            base_errs.append((te["target_price"] - te["lag_1"]).abs().to_numpy())
        rows.append({
            "yam_variant": label,
            "n_rows": int(sum(len(e) for e in errs)),
            "lgb_MAE": float(np.concatenate(errs).mean()),
            "last_val_MAE": float(np.concatenate(base_errs).mean()),
            "diff_vs_last": float(np.concatenate(errs).mean() - np.concatenate(base_errs).mean()),
        })
    return pd.DataFrame(rows)


def evaluate_regression_upgrades(features: pd.DataFrame, cfg: splits.SplitConfig) -> pd.DataFrame:
    """Compare v1 LightGBM vs Spatial Hub LightGBM vs Linear-GBDT Stack on walk-forward CV."""
    weights = (0.0, 0.25, 0.5, 0.75, 1.0)
    buckets: dict[str, list[np.ndarray]] = {
        "last value (baseline)": [],
        "v1 lightgbm": [],
        "v2 lightgbm + spatial hubs": [],
        "v2 stack (lgb + lasso + spatial)": [],
    }
    sq_buckets: dict[str, list[np.ndarray]] = {k: [] for k in buckets}

    for fold in splits.walk_forward(features, cfg):
        tr = common.usable_train(fold.train)
        te = fold.test[
            fold.test["target_price"].notna()
            & fold.test["lag_1"].notna()
            & fold.test["lag_12"].notna()
        ]
        actual = te["target_price"].to_numpy(float)

        p_last = te["lag_1"].to_numpy(float)
        p_v1 = boosting.fit_predict(tr, te, target="change").to_numpy(float)

        def fit_pred_extra(tr_df: pd.DataFrame, te_df: pd.DataFrame, factory) -> np.ndarray:
            pipe = make_pipeline(_make_preprocessor(SPATIAL_COLS), factory())
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                pipe.fit(common.relative_clues(tr_df), np.log(tr_df["target_price"] / tr_df["lag_1"]))
                return (te_df["lag_1"] * np.exp(pipe.predict(common.relative_clues(te_df)))).to_numpy(float)

        p_sp_lgb = fit_pred_extra(
            tr, te, lambda: lgb.LGBMRegressor(**boosting.BASE_PARAMS, n_estimators=120)
        )
        p_sp_lasso = fit_pred_extra(tr, te, lambda: Lasso(alpha=1e-3, max_iter=5000))

        cut = tr["target_month"].max() - pd.DateOffset(months=11)
        early, late = tr[tr["target_month"] < cut], tr[tr["target_month"] >= cut]
        in_lgb = fit_pred_extra(
            early, late, lambda: lgb.LGBMRegressor(**boosting.BASE_PARAMS, n_estimators=120)
        )
        in_lasso = fit_pred_extra(early, late, lambda: Lasso(alpha=1e-3, max_iter=5000))
        y_late = late["target_price"].to_numpy(float)
        best_w = min(
            weights,
            key=lambda w: float(np.abs(y_late - (w * in_lgb + (1 - w) * in_lasso)).mean()),
        )
        p_stack = best_w * p_sp_lgb + (1 - best_w) * p_sp_lasso

        for key, pred in [
            ("last value (baseline)", p_last),
            ("v1 lightgbm", p_v1),
            ("v2 lightgbm + spatial hubs", p_sp_lgb),
            ("v2 stack (lgb + lasso + spatial)", p_stack),
        ]:
            err = actual - pred
            buckets[key].append(np.abs(err))
            sq_buckets[key].append(err ** 2)

    rows = []
    for name, ae_list in buckets.items():
        ae = np.concatenate(ae_list)
        se = np.concatenate(sq_buckets[name])
        rows.append({
            "model": name,
            "MAE": float(ae.mean()),
            "RMSE": float(np.sqrt(se.mean())),
        })
    return pd.DataFrame(rows).sort_values("MAE")


def _choose_crop_thresholds(train: pd.DataFrame, proba, cfg: dict) -> dict[str, dict[str, float]]:
    parts, probs = [], []
    for early, block in warning.inner_blocks(train):
        block = warning.usable(block)
        block = block[block["crop"].map(lambda c: costs.advises(cfg, c))]
        parts.append(block)
        probs.append(proba(early, block))
    rows, p = pd.concat(parts), np.concatenate(probs)
    out: dict[str, dict[str, float]] = {}
    for scenario in costs.SCENARIOS:
        per_crop: dict[str, float] = {}
        for crop, idx in rows.groupby("crop").groups.items():
            sub_r = rows.loc[idx]
            sub_p = p[rows.index.get_indexer(idx)]
            totals = [warning.row_costs(sub_r, sub_p >= t, cfg, scenario).sum() for t in warning.GRID]
            per_crop[crop] = float(warning.GRID[len(warning.GRID) - 1 - int(np.argmin(totals[::-1]))])
        out[scenario] = per_crop
    return out


def evaluate_warning_upgrades(features: pd.DataFrame, cfg: splits.SplitConfig,
                              cost_cfg: dict) -> pd.DataFrame:
    """Compare v1 LightGBM vs Spatial Stack + Per-Crop Thresholds + FX Circuit Breaker."""
    def make_spatial_stack():
        def proba(train: pd.DataFrame, test: pd.DataFrame) -> np.ndarray:
            tr = warning.usable(train)
            x_tr, y_tr = common.relative_clues(tr), tr["target_rise"].astype(int)
            x_te = common.relative_clues(test)
            p_lgb_pipe = make_pipeline(
                _make_preprocessor(SPATIAL_COLS), lgb.LGBMClassifier(**warning.LGB_CLF_PARAMS)
            )
            p_lr_pipe = make_pipeline(
                _make_preprocessor(SPATIAL_COLS), LogisticRegression(max_iter=1000)
            )
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                p_lgb_pipe.fit(x_tr, y_tr)
                p_lr_pipe.fit(x_tr, y_tr)
                return 0.5 * p_lgb_pipe.predict_proba(x_te)[:, 1] + 0.5 * p_lr_pipe.predict_proba(x_te)[:, 1]
        return proba

    stack_proba = make_spatial_stack()
    v1_proba = warning.MODELS["lightgbm"]

    records = {
        "v1 lightgbm (global thr)": {"p": [], "y": [], "low": [], "high": []},
        "v2 stack (lgb+lr+spatial, global thr)": {"p": [], "y": [], "low": [], "high": []},
        "v2 stack + per-crop thresholds": {"p": [], "y": [], "low": [], "high": []},
        "v2 stack + per-crop + FX circuit breaker": {"p": [], "y": [], "low": [], "high": []},
    }

    for fold in splits.walk_forward(features, cfg):
        rows = warning.usable(fold.test)
        rows = rows[rows["crop"].map(lambda c: costs.advises(cost_cfg, c))]
        y = (rows["target_rise"] == 1).to_numpy()

        fx_q95 = float(fold.train["fx_ret_3m"].dropna().quantile(0.95))
        breaker_tripped = (rows["fx_ret_3m"].fillna(0.0) > fx_q95).to_numpy()

        p_v1 = v1_proba(fold.train, rows)
        t_v1 = warning.choose_thresholds(fold.train, v1_proba, cost_cfg)

        p_st = stack_proba(fold.train, rows)
        t_st_global = warning.choose_thresholds(fold.train, stack_proba, cost_cfg)
        t_st_crop = _choose_crop_thresholds(fold.train, stack_proba, cost_cfg)

        for name, p_arr in [
            ("v1 lightgbm (global thr)", p_v1),
            ("v2 stack (lgb+lr+spatial, global thr)", p_st),
            ("v2 stack + per-crop thresholds", p_st),
            ("v2 stack + per-crop + FX circuit breaker", p_st),
        ]:
            records[name]["p"].append(p_arr)
            records[name]["y"].append(y)

        for scenario in costs.SCENARIOS:
            rate = warning.rates(rows, cost_cfg, scenario)
            g_if_hold = costs.net_gain(rows["lag_1"], rows["target_price"], rate, cost_cfg["bag_kg"])
            crop_t = rows["crop"].map(t_st_crop[scenario]).to_numpy(float)

            holds = {
                "v1 lightgbm (global thr)": p_v1 >= t_v1[scenario],
                "v2 stack (lgb+lr+spatial, global thr)": p_st >= t_st_global[scenario],
                "v2 stack + per-crop thresholds": p_st >= crop_t,
                "v2 stack + per-crop + FX circuit breaker": (p_st >= crop_t) & (~breaker_tripped),
            }
            for name, h in holds.items():
                records[name][scenario].append(np.where(h, g_if_hold, 0.0))

    out = []
    for name, d in records.items():
        p_all = np.concatenate(d["p"])
        y_all = np.concatenate(d["y"])
        out.append({
            "strategy": name,
            "PR_AUC": float(average_precision_score(y_all, p_all)),
            "ROC_AUC": float(roc_auc_score(y_all, p_all)),
            "net_low": float(np.concatenate(d["low"]).mean()),
            "net_high": float(np.concatenate(d["high"]).mean()),
        })
    return pd.DataFrame(out).sort_values("net_low", ascending=False)


def adaptive_conformal_eval(oof_reg: pd.DataFrame, target_level: float = 0.80,
                            gamma: float = 0.05) -> pd.DataFrame:
    """Compare Static Split Conformal vs Adaptive Conformal Inference (ACI) over monthly blocks."""
    lgb_r = oof_reg[oof_reg["model"] == "lightgbm (change)"].sort_values("target_month").copy()
    lgb_r["score"] = np.abs(
        np.log(np.clip(lgb_r["actual"], 1e-6, None) / np.clip(lgb_r["pred"], 1e-6, None))
    )
    months = sorted(lgb_r["target_month"].unique())
    alpha_target = 1.0 - target_level
    alpha_t = alpha_target

    static_cov, aci_cov, static_w, aci_w = [], [], [], []
    history_scores: list[float] = []

    for i, m in enumerate(months):
        g = lgb_r[lgb_r["target_month"] == m]
        scores_m = g["score"].to_numpy()
        preds_m = g["pred"].to_numpy()
        if i >= 12:
            hist = np.array(history_scores[-360:])
            q_static = intervals.conformal_quantile(hist, target_level)
            q_aci = intervals.conformal_quantile(hist, float(np.clip(1.0 - alpha_t, 0.50, 0.99)))

            c_s = scores_m <= q_static
            c_a = scores_m <= q_aci
            static_cov.append(c_s)
            aci_cov.append(c_a)
            static_w.append(preds_m * (np.exp(q_static) - np.exp(-q_static)))
            aci_w.append(preds_m * (np.exp(q_aci) - np.exp(-q_aci)))

            err_rate = 1.0 - float(c_a.mean())
            alpha_t = float(np.clip(alpha_t + gamma * (alpha_target - err_rate), 0.01, 0.50))
        history_scores.extend(scores_m.tolist())

    return pd.DataFrame([
        {
            "method": "Static Conformal (80%)",
            "coverage": float(np.concatenate(static_cov).mean()),
            "mean_width_GHS": float(np.concatenate(static_w).mean()),
        },
        {
            "method": "Adaptive Conformal Inference (ACI, gamma=0.05)",
            "coverage": float(np.concatenate(aci_cov).mean()),
            "mean_width_GHS": float(np.concatenate(aci_w).mean()),
        },
    ])


def save_v2_figure(reg_tbl: pd.DataFrame, warn_tbl: pd.DataFrame) -> None:
    plt.rcParams.update({
        "savefig.dpi": 300, "savefig.bbox": "tight",
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.alpha": 0.25, "grid.linestyle": "--",
    })
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 4.6))

    r = reg_tbl.iloc[::-1]
    cols1 = ["#1B9E77" if "v2" in m else "#1B365D" for m in r["model"]]
    ax1.barh(r["model"], r["MAE"], color=cols1, alpha=0.9)
    for i, v in enumerate(r["MAE"]):
        ax1.text(v + 0.002, i, f"{v:.3f}", va="center", fontsize=8.5, fontweight="bold")
    ax1.set_xlim(0, r["MAE"].max() * 1.15)
    ax1.set_xlabel("Walk-forward MAE (GHS/kg)")
    ax1.set_title("A. Regression v2 Upgrades (Spatial + Stack)", loc="left", fontweight="bold")

    w = warn_tbl.iloc[::-1]
    y = np.arange(len(w))
    h = 0.36
    ax2.barh(y + h / 2, w["net_low"], h, color="#1B9E77", label="Low holding cost")
    ax2.barh(y - h / 2, w["net_high"], h, color="#1B365D", label="High holding cost")
    ax2.axvline(0.0, color="#64748B", lw=1)
    ax2.set_yticks(y)
    ax2.set_yticklabels(w["strategy"], fontsize=8.5)
    ax2.set_xlabel("Net gain vs. always sell (GHS / 100-kg bag)")
    ax2.set_title("B. Warning v2 Upgrades (Stack + Per-Crop + Breaker)", loc="left", fontweight="bold")
    ax2.legend(fontsize=8.5, loc="lower right")

    fig.tight_layout()
    out_path = ROOT / "reports" / "figures" / "fig09_v2_upgrades_ablation.png"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, facecolor="white")
    plt.close(fig)


def main() -> None:
    raw = pd.read_csv(ROOT / "data" / "raw" / "wfp_food_prices_gha.csv")
    panel = pd.read_csv(ROOT / "data" / "processed" / "panel.csv", parse_dates=["month"])
    features = pd.read_csv(
        ROOT / "data" / "processed" / "features.csv",
        parse_dates=["target_month", "origin_month"],
    )
    oof_reg = pd.read_csv(
        ROOT / "data" / "processed" / "oof_regression.csv", parse_dates=["target_month"]
    )
    scfg = splits.load_config()
    ccfg = costs.load()

    flagged = causal_anomaly_flags(panel)
    fx_df = exogenous.extract_fx_features(raw)
    enriched = attach_spatial_features(features, panel).merge(
        fx_df[["target_month", "fx_ret_3m"]], on="target_month", how="left"
    )

    yam_tbl = yam_sensitivity_sweep(raw, scfg)
    reg_tbl = evaluate_regression_upgrades(enriched, scfg)
    warn_tbl = evaluate_warning_upgrades(enriched, scfg, ccfg)
    aci_tbl = adaptive_conformal_eval(oof_reg)
    save_v2_figure(reg_tbl, warn_tbl)

    n_anom = int(flagged["is_causal_anomaly"].sum())
    n_brk = int(flagged["is_unit_break"].sum())
    out = [
        "# Post-holdout v2 research ablations (walk-forward CV only)",
        "",
        "Generated by `python -m pricewise.v2_experiments`. Frozen D-20 models and",
        "`reports/holdout.md` remain completely untouched (zero holdout snooping).",
        "",
        f"- **Causal D-7 anomaly quarantine:** flagged **{n_anom}** `wfp_aggregate` rows > 5x strictly past expanding median.",
        f"- **D-6 yam unit-break masking:** flagged **{n_brk}** unit-switch transition rows.",
        "",
        "## 1. D-6 Yam kg/tuber sensitivity sweep (walk-forward LightGBM)",
        "",
        *ev._table(yam_tbl),
        "## 2. Regression v2: Spatial producing-hub features (Techiman, Tamale, Ejura) + Linear-GBDT Stack",
        "",
        *ev._table(reg_tbl),
        "## 3. Warning v2: Spatial Stack + Per-Crop Cost Thresholds + Macro-FX Circuit Breaker",
        "",
        *ev._table(warn_tbl),
        "## 4. Adaptive Conformal Inference (ACI, Gibbs & Candes 2021) vs Static Split Conformal",
        "",
        *ev._table(aci_tbl),
    ]
    text = "\n".join(out) + "\n"
    (ROOT / "reports" / "v2_experiments.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
