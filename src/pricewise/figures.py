"""Generate 8 publication-grade 300-DPI defence figures in reports/figures/.

Run after `make data`, `make features`, and `make benchmarks`:
    python -m pricewise.figures
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.calibration import calibration_curve
from sklearn.metrics import average_precision_score, precision_recall_curve

from pricewise import benchmarks, clean, costs, fairness

ROOT = Path(__file__).resolve().parents[2]
FIG_DIR = ROOT / "reports" / "figures"

NAVY = "#1B365D"
ORANGE = "#D95F02"
TEAL = "#1B9E77"
PURPLE = "#7570B3"
CRIMSON = "#C0392B"
SLATE = "#64748B"
LIGHT_BG = "#F8FAFC"


def _apply_style() -> None:
    plt.rcParams.update({
        "figure.dpi": 150,
        "savefig.dpi": 300,
        "savefig.bbox": "tight",
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "axes.titlesize": 12,
        "axes.titleweight": "bold",
        "axes.labelsize": 10,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.alpha": 0.25,
        "grid.linestyle": "--",
        "legend.frameon": False,
    })


def _save(fig: plt.Figure, name: str) -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG_DIR / name, facecolor="white")
    plt.close(fig)


def fig01_panel_coverage(panel: pd.DataFrame) -> None:
    p = panel.copy()
    p["series"] = p["crop"].str.title() + " · " + p["market"]
    piv = p.pivot(index="series", columns="month", values="is_gap")
    order = piv.mean(axis=1).sort_values(ascending=False).index
    piv = piv.loc[order]

    # 0 = missing/outside span, 1 = market_price, 2 = wfp_aggregate / overlap
    src_piv = p.pivot(index="series", columns="month", values="source_method").loc[order]
    mat = np.zeros(piv.shape, dtype=float)
    mat[src_piv == "market_price"] = 1.0
    mat[src_piv == "market_and_aggregate"] = 1.5
    mat[src_piv == "wfp_aggregate"] = 2.0

    fig, ax = plt.subplots(figsize=(12, 8.5))
    cmap = matplotlib.colors.ListedColormap(["#E2E8F0", NAVY, ORANGE, TEAL])
    bounds = [-0.25, 0.5, 1.25, 1.75, 2.5]
    norm = matplotlib.colors.BoundaryNorm(bounds, cmap.N)
    ax.imshow(mat, aspect="auto", cmap=cmap, norm=norm, interpolation="nearest")

    months = list(piv.columns)
    year_ticks = [i for i, m in enumerate(months) if m.month == 1 and m.year % 2 == 0]
    ax.set_xticks(year_ticks)
    ax.set_xticklabels([months[i].strftime("%Y") for i in year_ticks])
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels(order, fontsize=7.5)

    holdout_idx = next(i for i, m in enumerate(months) if m >= pd.Timestamp("2022-08-01"))
    ax.axvline(holdout_idx - 0.5, color=CRIMSON, lw=1.8, ls="--")
    ax.text(holdout_idx + 1, 2.0, "Sealed\nholdout", color=CRIMSON, fontsize=8.5, fontweight="bold")

    handles = [
        matplotlib.patches.Patch(color="#E2E8F0", label="Missing / gap (flagged, never filled)"),
        matplotlib.patches.Patch(color=NAVY, label="Market price (actual, 2006–2020)"),
        matplotlib.patches.Patch(color=ORANGE, label="Overlap (actual + aggregate, 2019–2020)"),
        matplotlib.patches.Patch(color=TEAL, label="WFP aggregate (2019–2023)"),
    ]
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.06), ncol=2, fontsize=9)
    ax.set_title(
        "Panel Coverage, Missingness & Recording-Method Switch Across All 42 Series\n"
        "Sorted by missing share (max 37.0% Wa local rice; min 0.9% Techiman maize)",
        loc="left", pad=12,
    )
    ax.grid(False)
    _save(fig, "fig01_panel_coverage_and_regime_switch.png")


def fig02_forensic_d6_d7(raw: pd.DataFrame, panel: pd.DataFrame) -> None:
    df = clean.select_wholesale_staples(raw)
    yam = df[df["crop"] == "yam"].copy()
    parsed = yam["unit"].map(clean._parse_unit)
    yam["kind"], yam["size"] = parsed.str[0], parsed.str[1]
    tub = yam[yam["kind"] == "tubers"][["market", "month", "price", "size"]]
    kgr = yam[yam["kind"] == "kg"][["market", "month", "price", "size"]]
    ov = tub.merge(kgr, on=["market", "month"], suffixes=("_t", "_k"))
    ov["kg_per_tuber"] = ov["size_k"] * ov["price_t"] / (ov["size_t"] * ov["price_k"])

    obs = panel[~panel["is_gap"]].copy()
    med = obs.groupby(["crop", "market"])["price_ghs_kg"].transform("median")
    obs["ratio"] = obs["price_ghs_kg"] / med
    late = obs[obs["month"] >= pd.Timestamp("2022-01-01")]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 4.8))

    ax1.hist(ov["kg_per_tuber"], bins=14, color=NAVY, alpha=0.85, edgecolor="white")
    ax1.axvspan(2.0, 3.5, color=TEAL, alpha=0.18, label="MoFA/FAO reference (2.0–3.5 kg)")
    med_k = ov["kg_per_tuber"].median()
    ax1.axvline(med_k, color=ORANGE, lw=2.2, ls="--", label=f"Overlap median = {med_k:.2f} kg (CV=54%)")
    ax1.set_xlabel("Implied yam tuber weight (kg / tuber)")
    ax1.set_ylabel("Overlapping market-months (n = 41)")
    ax1.set_title("A. D-6 Yam Unit Confounding\n41/41 overlaps cross actual vs. aggregate", loc="left")
    ax1.legend(fontsize=8.5)

    crop_colors = {"cassava": CRIMSON, "local rice": ORANGE, "maize": NAVY, "yam": TEAL}
    for crop, g in late.groupby("crop"):
        monthly_max = g.groupby("month")["ratio"].max()
        ax2.plot(monthly_max.index, monthly_max.values, marker="o", ms=4, lw=2,
                 color=crop_colors[crop], label=crop.title())
    ax2.axhline(5.0, color=SLATE, ls="--", lw=1.2, label="5x series-median anomaly threshold")
    ax2.set_yscale("log")
    ax2.set_ylabel("Max price / series median (log scale)")
    ax2.set_title("B. D-7 2023 Aggregate Anomalies\nCassava spikes to 63x median in 2023", loc="left")
    ax2.tick_params(axis="x", rotation=30)
    ax2.legend(fontsize=8.5, ncol=2)

    fig.suptitle("Forensic Data Audit: Confounded Yam Units (D-6) and 2023 Price Spikes (D-7)",
                 fontsize=13, fontweight="bold", y=1.02)
    fig.tight_layout()
    _save(fig, "fig02_forensic_yam_and_2023_anomalies.png")


def fig03_seasonal_cycles(panel: pd.DataFrame) -> None:
    obs = panel[~panel["is_gap"]].copy()
    obs = obs[obs["month"] < pd.Timestamp("2022-08-01")]
    obs["zone"] = fairness.assign_zone(obs["region"])
    obs["year"] = obs["month"].dt.year
    obs["cal_month"] = obs["month"].dt.month
    yr_mean = obs.groupby(["crop", "market", "year"])["price_ghs_kg"].transform("mean")
    obs["seasonal_idx"] = obs["price_ghs_kg"] / yr_mean

    fig, axes = plt.subplots(2, 2, figsize=(11.5, 7.5), sharex=True, sharey=True)
    crops = ["maize", "local rice", "yam", "cassava"]
    month_labels = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

    for ax, crop in zip(axes.flat, crops):
        sub = obs[obs["crop"] == crop]
        ax.axvspan(4, 8, color=ORANGE, alpha=0.09, label="Lean season (Apr–Aug)")
        ax.axhline(1.0, color=SLATE, ls=":", lw=1)
        for zone, col, ls in [("North", ORANGE, "-"), ("South/Middle", NAVY, "--")]:
            z = sub[sub["zone"] == zone].groupby("cal_month")["seasonal_idx"].agg(["mean", "sem"])
            if z.empty:
                continue
            ax.plot(z.index, z["mean"], color=col, lw=2.2, ls=ls, marker="o", ms=4, label=zone)
            ax.fill_between(z.index, z["mean"] - 1.96 * z["sem"], z["mean"] + 1.96 * z["sem"],
                            color=col, alpha=0.14)
        ax.set_title(crop.title(), loc="left")
        ax.set_xticks(range(1, 13))
        ax.set_xticklabels(month_labels, fontsize=8)
        ax.set_ylim(0.72, 1.32)

    axes[0, 0].legend(loc="upper left", fontsize=8.5)
    fig.supylabel("Seasonal price index (price / annual mean)", fontsize=10)
    fig.suptitle(
        "Crop-Specific & Regional Seasonality (2006–Jul 2022)\n"
        "Distinct harvest troughs justify crop x month and region x month interactions",
        fontsize=12.5, fontweight="bold", y=0.99,
    )
    fig.tight_layout()
    _save(fig, "fig03_seasonal_cycles_north_vs_south.png")


def fig04_regression_and_leakage(oof_reg: pd.DataFrame) -> None:
    summary = benchmarks.summarise_regression(oof_reg)
    # Exclude seasonal naive from bar zoom so differences among top models are legible
    top = summary[summary["model"] != "seasonal naive"].iloc[::-1].reset_index(drop=True)
    lows, highs = [], []
    for ci in top["MAE_95CI"]:
        a, b = ci.strip("[]").split(",")
        lows.append(float(a))
        highs.append(float(b))
    xerr = np.vstack([top["MAE"].to_numpy() - np.array(lows),
                      np.array(highs) - top["MAE"].to_numpy()])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 4.8), gridspec_kw={"width_ratios": [1.45, 1.0]})
    colors = [
        TEAL if m == "lightgbm (change)" else (ORANGE if "last value" in m else NAVY)
        for m in top["model"]
    ]
    y_pos = np.arange(len(top))
    ax1.barh(y_pos, top["MAE"], xerr=xerr, color=colors, alpha=0.9, capsize=3, ecolor=SLATE)
    ax1.set_yticks(y_pos)
    ax1.set_yticklabels(top["model"])
    ax1.set_xlabel("Walk-forward MAE (GHS/kg) with 95% block-bootstrap CI")
    ax1.set_title("A. Regression Benchmark (1,487 rows)\nLightGBM matches/beats Last Value; Seasonal Naive = 0.836", loc="left")
    for i, v in enumerate(top["MAE"]):
        ax1.text(v + 0.008, i + 0.14, f"{v:.3f}", fontsize=8.5, fontweight="bold")

    # Panel B: Random 5-fold CV vs Walk-Forward CV inflation (from reports/benchmarks.md)
    labels = ["Ridge\n(change)", "LightGBM\n(change)"]
    rand_vals = [0.177, 0.159]
    wf_vals = [0.390, 0.357]
    x = np.arange(len(labels))
    w = 0.34
    ax2.bar(x - w / 2, rand_vals, w, color=ORANGE, label="Random 5-fold CV (leaky)")
    ax2.bar(x + w / 2, wf_vals, w, color=NAVY, label="Walk-forward CV (honest)")
    for i in range(len(labels)):
        ax2.text(x[i] - w / 2, rand_vals[i] + 0.01, f"{rand_vals[i]:.3f}", ha="center", fontsize=8.5)
        ax2.text(x[i] + w / 2, wf_vals[i] + 0.01, f"{wf_vals[i]:.3f}", ha="center", fontsize=8.5)
        ax2.annotate(f"-{100*(wf_vals[i]-rand_vals[i])/wf_vals[i]:.1f}%\nunderstated",
                     xy=(x[i] - w / 2, rand_vals[i] + 0.045), ha="center", fontsize=8,
                     color=CRIMSON, fontweight="bold")
    ax2.set_xticks(x)
    ax2.set_xticklabels(labels)
    ax2.set_ylim(0, 0.48)
    ax2.set_ylabel("MAE (GHS/kg)")
    ax2.set_title("B. Validation Integrity Check\nRandom shuffling understates error by 55%", loc="left")
    ax2.legend(fontsize=8.5)

    fig.tight_layout()
    _save(fig, "fig04_regression_benchmark_and_leakage.png")


def fig05_classification_diagnostics(oof_w: pd.DataFrame) -> None:
    sub = oof_w[oof_w["scenario"] == "low"]
    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(14.5, 4.5))

    palette = {"lightgbm": TEAL, "logistic regression": NAVY, "random forest": PURPLE, "calendar rule": ORANGE}
    for model, col in palette.items():
        g = sub[sub["model"] == model]
        y = g["rise"].astype(int).to_numpy()
        p = g["p"].to_numpy(float)
        prec, rec, _ = precision_recall_curve(y, p)
        ap = average_precision_score(y, p)
        ax1.plot(rec, prec, color=col, lw=2, label=f"{model} ({ap:.3f})")

        frac_pos, mean_pred = calibration_curve(y, p, n_bins=6, strategy="quantile")
        ax2.plot(mean_pred, frac_pos, marker="o", ms=5, lw=2, color=col, label=model)

    base_rate = sub[sub["model"] == "lightgbm"]["rise"].mean()
    ax1.axhline(base_rate, color=SLATE, ls=":", lw=1.2, label=f"base rate ({base_rate:.2f})")
    ax1.set_xlabel("Recall")
    ax1.set_ylabel("Precision")
    ax1.set_title("A. Precision-Recall Curves\n(PR-AUC in legend)", loc="left")
    ax1.legend(fontsize=8, loc="upper right")

    ax2.plot([0, 0.6], [0, 0.6], color=SLATE, ls="--", lw=1.2, label="Perfect calibration")
    ax2.set_xlabel("Mean predicted probability")
    ax2.set_ylabel("Observed >10% rise share")
    ax2.set_xlim(0, 0.55)
    ax2.set_ylim(0, 0.55)
    ax2.set_title("B. Reliability Diagram\nOut-of-fold Platt calibration", loc="left")
    ax2.legend(fontsize=8, loc="upper left")

    lgb_g = sub[sub["model"] == "lightgbm"]
    y = lgb_g["rise"].astype(int).to_numpy()
    h = lgb_g["hold"].astype(int).to_numpy()
    cm = np.array([
        [int(((h == 0) & (y == 0)).sum()), int(((h == 1) & (y == 0)).sum())],
        [int(((h == 0) & (y == 1)).sum()), int(((h == 1) & (y == 1)).sum())],
    ])
    ax3.imshow(cm, cmap="Blues")
    labels_cm = [["TN (Sell, no rise)", "FP (False Hold)"], ["FN (Missed Rise)", "TP (Correct Hold)"]]
    for r in range(2):
        for c in range(2):
            txt_col = "white" if cm[r, c] > 500 else "#0F172A"
            ax3.text(c, r, f"{cm[r, c]}\n{labels_cm[r][c]}", ha="center", va="center",
                     color=txt_col, fontsize=8.5, fontweight="bold")
    ax3.set_xticks([0, 1])
    ax3.set_xticklabels(["Pred: Sell", "Pred: Hold"])
    ax3.set_yticks([0, 1])
    ax3.set_yticklabels(["Actual: No Rise", "Actual: >10% Rise"])
    ax3.set_title("C. Confusion Matrix\nCalibrated LightGBM (low cost)", loc="left")
    ax3.grid(False)

    fig.tight_layout()
    _save(fig, "fig05_pr_curve_calibration_and_confusion.png")


def fig06_threshold_and_profit(oof_w: pd.DataFrame, features: pd.DataFrame) -> None:
    ccfg = costs.load()
    sweep = benchmarks.threshold_sweep(oof_w, "lightgbm", ccfg, features)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 4.8))

    ax1_r = ax1.twinx()
    ax1_r.spines["top"].set_visible(False)
    l1, = ax1.plot(sweep["threshold"], sweep["net_low"], color=TEAL, lw=2.4, marker="o", label="Net GHS/bag (low cost)")
    l2, = ax1.plot(sweep["threshold"], sweep["net_high"], color=NAVY, lw=2.2, ls="--", marker="s", label="Net GHS/bag (high cost)")
    l3, = ax1_r.plot(sweep["threshold"], sweep["F1"], color=ORANGE, lw=2.0, ls=":", marker="^", label="F1 score (right axis)")
    ax1.axhline(0.0, color=SLATE, lw=1.0)
    ax1.axvline(0.20, color=CRIMSON, lw=1.2, ls="--", alpha=0.7)
    ax1.text(0.205, -12.5, "F1 peak (0.20)\nloses -2.85 GHS", color=CRIMSON, fontsize=8, fontweight="bold")
    ax1.axvline(0.38, color=TEAL, lw=1.4, ls="--", alpha=0.8)
    ax1.text(0.39, 2.05, "Cost-optimal (~0.38)\n+1.71 / +1.44 GHS", color=TEAL, fontsize=8, fontweight="bold")
    ax1.set_xlabel("Hold probability threshold")
    ax1.set_ylabel("Net gain vs. always sell (GHS / 100-kg bag)")
    ax1_r.set_ylabel("F1 score", color=ORANGE)
    ax1.set_ylim(-16, 3.8)
    ax1.set_title("A. Why F1 Hurts Farmers (Threshold Sweep)\nCost-optimal threshold beats F1-optimal by +4.6 GHS/bag", loc="left")
    ax1.legend(handles=[l1, l2, l3], loc="lower right", fontsize=8)

    low = oof_w[oof_w["scenario"] == "low"]
    folds = sorted(low["fold"].unique())
    x = np.arange(len(folds))
    w = 0.25
    for idx, (m, col) in enumerate([("lightgbm", TEAL), ("logistic regression", NAVY), ("random forest", PURPLE)]):
        g = low[low["model"] == m].groupby("fold")["net_gain"].mean().reindex(folds)
        ax2.bar(x + (idx - 1) * w, g.values, w, color=col, label=m)
    ax2.axhline(0.0, color=SLATE, lw=1.1)
    ax2.set_xticks(x)
    ax2.set_xticklabels(folds, fontsize=8.5)
    ax2.set_ylabel("Mean net gain vs. always sell (GHS/bag)")
    ax2.set_title("B. Fold-by-Fold Economic Utility (Low Cost)\nCalibrated LightGBM beats always sell in 5/5 folds", loc="left")
    ax2.legend(fontsize=8.5)

    fig.tight_layout()
    _save(fig, "fig06_threshold_sweep_and_economic_utility.png")


def fig07_fairness_audit(raw: pd.DataFrame, panel: pd.DataFrame, oof_w: pd.DataFrame) -> None:
    sel = fairness.selection_bias_audit(raw, panel)
    w_df = oof_w.copy()
    w_df["zone"] = fairness.assign_zone(w_df["region"])
    by_zone = fairness.warning_fairness(w_df, "lightgbm", "zone")
    by_crop = fairness.warning_fairness(w_df, "lightgbm", "crop")
    by_src = fairness.warning_fairness(w_df, "lightgbm", "source_method")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 4.8))

    x = np.arange(len(sel))
    w = 0.35
    ax1.bar(x - w / 2, sel["retention_rate"] * 100, w, color=NAVY, label="Markets retained (%)")
    ax1.bar(x + w / 2, sel["mean_missing_retained"] * 100, w, color=ORANGE, label="Mean missing months (%)")
    for i, row in sel.iterrows():
        ax1.text(i - w / 2, row["retention_rate"] * 100 + 1.2,
                 f"{row['retention_rate']*100:.1f}%\n({int(row['retained_markets'])}/{int(row['total_markets'])})",
                 ha="center", fontsize=8.5, fontweight="bold")
        ax1.text(i + w / 2, row["mean_missing_retained"] * 100 + 1.2,
                 f"{row['mean_missing_retained']*100:.1f}%", ha="center", fontsize=8.5)
    ax1.set_xticks(x)
    ax1.set_xticklabels(sel["zone"])
    ax1.set_ylim(0, 54)
    ax1.set_ylabel("Percentage (%)")
    ax1.set_title("A. Geographic Selection Bias (44 -> 12 Markets)\nNorth is 3x less likely to be retained & 1.55x sparser", loc="left")
    ax1.legend(fontsize=8.5)

    sub_labels = (
        [f"Zone: {z}" for z in by_zone["zone"]]
        + [f"Crop: {c}" for c in by_crop["crop"]]
        + [f"Regime: {s}" for s in by_src["source_method"]]
    )
    net_low = list(by_zone["net_low"]) + list(by_crop["net_low"]) + list(by_src["net_low"])
    net_high = list(by_zone["net_high"]) + list(by_crop["net_high"]) + list(by_src["net_high"])
    y = np.arange(len(sub_labels))
    h = 0.36
    ax2.barh(y + h / 2, net_low, h, color=TEAL, label="Low holding cost")
    ax2.barh(y - h / 2, net_high, h, color=NAVY, label="High holding cost")
    ax2.axvline(0.0, color=SLATE, lw=1.0)
    ax2.set_yticks(y)
    ax2.set_yticklabels(sub_labels, fontsize=8.5)
    ax2.invert_yaxis()
    ax2.set_xlabel("Net gain vs. always sell (GHS / 100-kg bag)")
    ax2.set_title("B. Subgroup Economic Utility (Calibrated LightGBM)\nPositive across North & South; drops after WFP switch", loc="left")
    ax2.legend(fontsize=8.5, loc="lower right")

    fig.tight_layout()
    _save(fig, "fig07_subgroup_fairness_north_vs_south.png")


def fig08_residuals_and_conformal(oof_reg: pd.DataFrame) -> None:
    lgb_r = oof_reg[oof_reg["model"] == "lightgbm (change)"].copy()
    log_pred = np.log(np.clip(lgb_r["pred"], 1e-6, None))
    log_res = np.log(np.clip(lgb_r["actual"], 1e-6, None)) - log_pred

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 4.8))

    crop_colors = {"maize": NAVY, "local rice": TEAL, "yam": ORANGE, "cassava": CRIMSON}
    for crop, col in crop_colors.items():
        m = lgb_r["crop"] == crop
        ax1.scatter(log_pred[m], log_res[m], s=14, alpha=0.45, color=col, label=crop.title())
    ax1.axhline(0.0, color=SLATE, lw=1.2, ls="--")
    ax1.set_xlabel("Fitted log-price ln(GHS/kg)")
    ax1.set_ylabel("Log-residual ln(actual / forecast)")
    ax1.set_title("A. Residual Diagnostics (Walk-Forward LightGBM)\nCentered near zero; cassava shows widest tail spikes", loc="left")
    ax1.legend(fontsize=8.5, ncol=2)

    # Panel B: 80% Conformal coverage — CV (reports/intervals.md) vs Holdout (reports/holdout.md)
    crops = ["Maize", "Yam", "Local Rice", "Cassava", "Overall"]
    cv_cov = [78.0, 81.5, 81.7, 80.6, 80.2]
    ho_cov = [84.3, 83.6, 40.3, 43.2, 65.0]
    x = np.arange(len(crops))
    w = 0.35
    ax2.bar(x - w / 2, cv_cov, w, color=NAVY, label="Walk-forward CV (1,487 rows)")
    ax2.bar(x + w / 2, ho_cov, w, color=ORANGE, label="Sealed Holdout (260 rows)")
    ax2.axhline(80.0, color=TEAL, lw=1.8, ls="--", label="Target 80% coverage")
    for i in range(len(crops)):
        ax2.text(x[i] - w / 2, cv_cov[i] + 1.5, f"{cv_cov[i]:.0f}%", ha="center", fontsize=8)
        ax2.text(x[i] + w / 2, ho_cov[i] + 1.5, f"{ho_cov[i]:.0f}%", ha="center", fontsize=8,
                 color=CRIMSON if ho_cov[i] < 60 else "#0F172A", fontweight="bold")
    ax2.set_xticks(x)
    ax2.set_xticklabels(crops)
    ax2.set_ylim(0, 114)
    ax2.set_ylabel("Empirical 80% interval coverage (%)")
    ax2.set_title("B. 80% Conformal Coverage: CV vs. Sealed Holdout\nMaize & yam hold up; D-7 anomalies break cassava/rice", loc="left")
    ax2.legend(fontsize=8, loc="upper center", ncol=2)

    fig.tight_layout()
    _save(fig, "fig08_conformal_residuals_and_holdout.png")


def write_index() -> None:
    text = """# Defence Figures Index

Generated by `python -m pricewise.figures` at 300 DPI.

| Figure | Presentation Slot | Claim Supported |
|---|---|---|
| `fig01_panel_coverage_and_regime_switch.png` | Slot 2 (Data) | 42-series missingness map, 2019–2020 recording switch, and sealed holdout boundary |
| `fig02_forensic_yam_and_2023_anomalies.png` | Slot 2 (Data) | D-6 yam confounding (41/41 overlaps, CV=54%) and D-7 2023 cassava 63x anomaly |
| `fig03_seasonal_cycles_north_vs_south.png` | Slot 2 (Features) | Distinct crop x region harvest/lean cycles justifying seasonal interactions |
| `fig04_regression_benchmark_and_leakage.png` | Slot 3 (Models) | Walk-forward MAE with 95% block-bootstrap CIs + 55.5% random-CV leakage inflation |
| `fig05_pr_curve_calibration_and_confusion.png` | Slot 3 (Models) | PR-AUC, reliability calibration curve, and cost-optimal confusion matrix |
| `fig06_threshold_sweep_and_economic_utility.png` | Slot 3 (Results) | F1-optimal threshold loses -2.85 GHS/bag; cost-optimal LightGBM wins 5/5 folds |
| `fig07_subgroup_fairness_north_vs_south.png` | Slot 4 (Fairness) | 13.6% vs 40.9% North/South retention bias + positive subgroup net GHS gain |
| `fig08_conformal_residuals_and_holdout.png` | Slot 5 (Uncertainty) | Log-residual diagnostics + 80% conformal coverage on CV (80.2%) vs Holdout |
"""
    (ROOT / "reports" / "FIGURES.md").write_text(text)


def main() -> None:
    _apply_style()
    raw = pd.read_csv(ROOT / "data" / "raw" / "wfp_food_prices_gha.csv")
    panel = pd.read_csv(ROOT / "data" / "processed" / "panel.csv", parse_dates=["month"])
    features = pd.read_csv(
        ROOT / "data" / "processed" / "features.csv",
        parse_dates=["target_month", "origin_month"],
    )
    oof_reg = pd.read_csv(
        ROOT / "data" / "processed" / "oof_regression.csv", parse_dates=["target_month"]
    )
    oof_w = pd.read_csv(
        ROOT / "data" / "processed" / "oof_warning.csv", parse_dates=["target_month"]
    )

    fig01_panel_coverage(panel)
    fig02_forensic_d6_d7(raw, panel)
    fig03_seasonal_cycles(panel)
    fig04_regression_and_leakage(oof_reg)
    fig05_classification_diagnostics(oof_w)
    fig06_threshold_and_profit(oof_w, features)
    fig07_fairness_audit(raw, panel, oof_w)
    fig08_residuals_and_conformal(oof_reg)
    write_index()
    print(f"Generated 8 figures in {FIG_DIR.relative_to(ROOT)} and reports/FIGURES.md")


if __name__ == "__main__":
    main()
