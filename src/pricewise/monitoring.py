"""Production hardening: D-7 holdout quarantine audit, USD-deflated vs nominal decomposition,
rolling conformal drift monitor, macro-FX circuit breaker, and custom cooperative cost override.

Frozen D-20 models and reports/holdout.md are never altered or re-tuned.
Run:
    python -m pricewise.monitoring
Writes reports/monitoring.md.
"""

from __future__ import annotations

import warnings
from pathlib import Path

import numpy as np
import pandas as pd

from pricewise import costs, exogenous, intervals, splits, warning
from pricewise import evaluate as ev
from pricewise import features as ft
from pricewise import v2_experiments as v2
from pricewise.models import boosting

ROOT = Path(__file__).resolve().parents[2]


def holdout_d7_quarantine_audit(panel: pd.DataFrame, features: pd.DataFrame,
                                scfg: splits.SplitConfig, ccfg: dict) -> pd.DataFrame:
    """Compare raw holdout vs causally quarantined holdout using the frozen D-20 model."""
    flagged = v2.causal_anomaly_flags(panel, multiplier=5.0, min_obs=12)
    anom_keys = flagged.loc[flagged["is_causal_anomaly"], ["crop", "market", "month"]].rename(
        columns={"month": "target_month"}
    )
    anom_keys["is_d7_anom"] = True

    dev, ho = splits.holdout_split(features, scfg)
    ho = ho.merge(anom_keys, on=["crop", "market", "target_month"], how="left")
    ho["is_d7_anom"] = ho["is_d7_anom"].fillna(False).astype(bool)

    reg_rows = ho[ho["target_price"].notna() & ho["lag_1"].notna() & ho["lag_12"].notna()].copy()
    pred = boosting.fit_predict(dev, reg_rows, target="change").to_numpy(float)
    quantiles = intervals.fit_quantiles(dev, intervals.FORECASTERS["lightgbm (change)"], [0.8])
    lo, hi = intervals.price_range(pred, reg_rows["crop"], quantiles, 0.8)
    reg_rows["err"] = reg_rows["target_price"].to_numpy(float) - pred
    reg_rows["base_err"] = reg_rows["target_price"].to_numpy(float) - reg_rows["lag_1"].to_numpy(float)
    reg_rows["covered_80"] = (reg_rows["target_price"] >= lo) & (reg_rows["target_price"] <= hi)

    out = []
    for label, sub in [
        ("Raw holdout (all rows, reports/holdout.md)", reg_rows),
        ("Causally quarantined holdout (excl. >5x past-median agg)", reg_rows[~reg_rows["is_d7_anom"]]),
    ]:
        out.append({
            "holdout_view": label,
            "n": len(sub),
            "lgb_MAE": float(sub["err"].abs().mean()),
            "last_val_MAE": float(sub["base_err"].abs().mean()),
            "lgb_RMSE": float(np.sqrt((sub["err"] ** 2).mean())),
            "cov_80": float(sub["covered_80"].mean()),
        })
    return pd.DataFrame(out)


def usd_deflated_vs_nominal(raw: pd.DataFrame, panel: pd.DataFrame,
                            scfg: splits.SplitConfig) -> pd.DataFrame:
    """Separate agricultural seasonality (real USD/kg) from cedi depreciation (nominal GHS/kg)."""
    fx_raw = raw[(raw["price"] > 0) & (raw["usdprice"] > 0)].copy()
    fx_raw["month"] = pd.to_datetime(fx_raw["date"]).dt.to_period("M").dt.to_timestamp()
    fx = (fx_raw["price"] / fx_raw["usdprice"]).groupby(fx_raw["month"]).median().rename("fx_rate")

    p_usd = panel.merge(fx, on="month", how="left")
    p_usd["price_ghs_kg"] = p_usd["price_ghs_kg"] / p_usd["fx_rate"]

    f_nom = ft.build_features(panel)
    f_usd = ft.build_features(p_usd).merge(
        fx.rename("fx_origin"), left_on="origin_month", right_index=True, how="left"
    ).merge(
        fx.rename("fx_target"), left_on="target_month", right_index=True, how="left"
    )

    nom_errs, usd_in_ghs_errs, usd_real_errs, usd_base_errs = [], [], [], []
    for fold_n, fold_u in zip(splits.walk_forward(f_nom, scfg), splits.walk_forward(f_usd, scfg)):
        te_n = fold_n.test[
            fold_n.test["target_price"].notna()
            & fold_n.test["lag_1"].notna()
            & fold_n.test["lag_12"].notna()
        ]
        te_u = fold_u.test[
            fold_u.test["target_price"].notna()
            & fold_u.test["lag_1"].notna()
            & fold_u.test["lag_12"].notna()
        ]
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            p_nom = boosting.fit_predict(fold_n.train, te_n, target="change").to_numpy(float)
            p_usd_pred = boosting.fit_predict(fold_u.train, te_u, target="change").to_numpy(float)

        nom_errs.append(te_n["target_price"].to_numpy(float) - p_nom)
        usd_real_errs.append(te_u["target_price"].to_numpy(float) - p_usd_pred)
        usd_base_errs.append(te_u["target_price"].to_numpy(float) - te_u["lag_1"].to_numpy(float))
        # Reconstruct nominal GHS using strictly known origin-month FX (no future FX leakage)
        ghs_actual = te_u["target_price"].to_numpy(float) * te_u["fx_target"].to_numpy(float)
        ghs_from_usd = p_usd_pred * te_u["fx_origin"].to_numpy(float)
        usd_in_ghs_errs.append(ghs_actual - ghs_from_usd)

    ne = np.concatenate(nom_errs)
    uge = np.concatenate(usd_in_ghs_errs)
    ure = np.concatenate(usd_real_errs)
    ube = np.concatenate(usd_base_errs)
    return pd.DataFrame([
        {
            "formulation": "Nominal GHS/kg (v1 LightGBM)",
            "scale": "GHS/kg",
            "MAE": float(np.abs(ne).mean()),
            "RMSE": float(np.sqrt((ne ** 2).mean())),
        },
        {
            "formulation": "USD-deflated forecast x origin FX",
            "scale": "GHS/kg",
            "MAE": float(np.abs(uge).mean()),
            "RMSE": float(np.sqrt((uge ** 2).mean())),
        },
        {
            "formulation": "Real USD/kg (LightGBM seasonality)",
            "scale": "USD/kg",
            "MAE": float(np.abs(ure).mean()),
            "RMSE": float(np.sqrt((ure ** 2).mean())),
        },
        {
            "formulation": "Real USD/kg (last value baseline)",
            "scale": "USD/kg",
            "MAE": float(np.abs(ube).mean()),
            "RMSE": float(np.sqrt((ube ** 2).mean())),
        },
    ])


def coverage_drift_monitor(oof_reg: pd.DataFrame, window_months: int = 3,
                           alert_floor: float = 0.65) -> pd.DataFrame:
    """Rolling conformal coverage monitor flagging >=2 consecutive months below `alert_floor`."""
    lgb_r = oof_reg[oof_reg["model"] == "lightgbm (change)"].sort_values("target_month").copy()
    lgb_r["score"] = np.abs(
        np.log(np.clip(lgb_r["actual"], 1e-6, None) / np.clip(lgb_r["pred"], 1e-6, None))
    )
    months = sorted(lgb_r["target_month"].unique())
    hist: list[float] = []
    rows = []
    for i, m in enumerate(months):
        g = lgb_r[lgb_r["target_month"] == m]
        s = g["score"].to_numpy()
        if i >= 12:
            q = intervals.conformal_quantile(np.array(hist[-360:]), 0.80)
            rows.append({"month": m, "coverage": float((s <= q).mean())})
        hist.extend(s.tolist())

    df = pd.DataFrame(rows)
    df["rolling_cov"] = df["coverage"].rolling(window_months, min_periods=window_months).mean()
    below = df["rolling_cov"] < alert_floor
    df["drift_alert"] = below & below.shift(1, fill_value=False)
    return df


def fx_circuit_breaker_on_holdout(raw: pd.DataFrame, features: pd.DataFrame,
                                  scfg: splits.SplitConfig, ccfg: dict) -> pd.DataFrame:
    """Measure downside loss avoided on the 2022-2023 holdout by pausing Hold during FX shocks."""
    fx_df = exogenous.extract_fx_features(raw)[["target_month", "fx_ret_3m"]]
    feat_fx = features.merge(fx_df, on="target_month", how="left")
    dev, ho = splits.holdout_split(feat_fx, scfg)

    fx_q95 = float(dev["fx_ret_3m"].dropna().quantile(0.95))
    ho_u = warning.usable(ho)
    ho_u = ho_u[ho_u["crop"].map(lambda c: costs.advises(ccfg, c))].copy()

    proba = warning.MODELS["lightgbm"]
    p = proba(dev, ho_u)
    thr = warning.choose_thresholds(dev, proba, ccfg)
    tripped = (ho_u["fx_ret_3m"].fillna(0.0) > fx_q95).to_numpy()

    rows = []
    for scenario in costs.SCENARIOS:
        rate = warning.rates(ho_u, ccfg, scenario)
        gain_if_hold = costs.net_gain(
            ho_u["lag_1"], ho_u["target_price"], rate, ccfg["bag_kg"]
        )
        hold_raw = p >= thr[scenario]
        hold_safe = hold_raw & (~tripped)
        rows.append({
            "scenario": scenario,
            "fx_q95_cutoff": round(fx_q95, 3),
            "months_paused_share": round(float(tripped.mean()), 3),
            "raw_holdout_net_GHS": float(np.where(hold_raw, gain_if_hold, 0.0).mean()),
            "with_breaker_net_GHS": float(np.where(hold_safe, gain_if_hold, 0.0).mean()),
            "loss_avoided_GHS": float(
                np.where(hold_safe, gain_if_hold, 0.0).mean()
                - np.where(hold_raw, gain_if_hold, 0.0).mean()
            ),
        })
    return pd.DataFrame(rows)


def custom_cost_advice(price_now: float, p_rise: float, storage_pct: float,
                       spoilage_pct: float, cash_pct: float, bag_kg: int = 100) -> dict:
    """Compute personalised holding cost and Bayes-optimal advice from cooperative-local inputs."""
    total_rate = storage_pct + spoilage_pct + cash_pct
    bag_value = price_now * bag_kg
    hold_cost = bag_value * total_rate
    # Expected gain from a >10% rise (conservative 15% conditional mean rise)
    expected_gross_gain = bag_value * 0.15
    net_upside = max(expected_gross_gain - hold_cost, 1e-6)
    breakeven_p = hold_cost / (hold_cost + net_upside)
    return {
        "total_monthly_rate": total_rate,
        "hold_cost_ghs": hold_cost,
        "breakeven_p": breakeven_p,
        "advice": "hold" if p_rise >= breakeven_p else "sell",
    }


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

    d7_tbl = holdout_d7_quarantine_audit(panel, features, scfg, ccfg)
    usd_tbl = usd_deflated_vs_nominal(raw, panel, scfg)
    drift_df = coverage_drift_monitor(oof_reg)
    breaker_tbl = fx_circuit_breaker_on_holdout(raw, features, scfg, ccfg)

    n_alerts = int(drift_df["drift_alert"].sum())
    min_roll = float(drift_df["rolling_cov"].min())

    out = [
        "# Production hardening: D-7 audit, real-vs-nominal decomposition & drift monitoring",
        "",
        "Generated by `python -m pricewise.monitoring`. Frozen D-20 models and `reports/holdout.md`",
        "are never re-tuned.",
        "",
        "## 1. D-7 Holdout sensitivity: raw vs causally quarantined holdout (no re-tuning)",
        "",
        *ev._table(d7_tbl),
        "## 2. Real (USD-deflated) vs nominal (GHS) decomposition (walk-forward CV)",
        "",
        *ev._table(usd_tbl),
        "## 3. Macro-FX circuit breaker on 2022-2023 holdout (pauses Hold when 3m FX > train p95)",
        "",
        *ev._table(breaker_tbl),
        "## 4. Rolling 3-month conformal coverage drift monitor (alert < 65% for 2+ months)",
        "",
        f"- Months monitored: **{len(drift_df)}**",
        f"- Minimum 3-month rolling coverage: **{min_roll:.1%}**",
        f"- Consecutive drift alerts triggered on CV: **{n_alerts}**",
        "",
    ]
    text = "\n".join(out) + "\n"
    (ROOT / "reports" / "monitoring.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
