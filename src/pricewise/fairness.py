"""Subgroup fairness and market selection-bias audit (North vs South, crop, season, regime).

Run after `python -m pricewise.benchmarks`:
    python -m pricewise.fairness
Writes reports/fairness.md.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from sklearn.metrics import average_precision_score, recall_score

from pricewise import evaluate as ev

ROOT = Path(__file__).resolve().parents[2]
NORTHERN_REGIONS = {"NORTHERN", "UPPER EAST", "UPPER WEST", "SAVANNAH", "NORTH EAST"}
LEAN_MONTHS = {4, 5, 6, 7, 8}


def assign_zone(region: pd.Series) -> pd.Series:
    return np.where(region.str.upper().isin(NORTHERN_REGIONS), "North", "South/Middle")


def assign_season(months: pd.Series) -> pd.Series:
    return np.where(months.dt.month.isin(LEAN_MONTHS), "Lean (Apr-Aug)", "Harvest (Sep-Mar)")


def selection_bias_audit(raw: pd.DataFrame, panel: pd.DataFrame) -> pd.DataFrame:
    """Compare retained 12 markets vs dropped 32 markets by geographic zone."""
    all_mkts = (
        raw[["admin1", "market"]]
        .dropna()
        .drop_duplicates("market")
        .rename(columns={"admin1": "region"})
    )
    retained_set = set(panel["market"].unique())
    all_mkts["zone"] = assign_zone(all_mkts["region"])
    all_mkts["retained"] = all_mkts["market"].isin(retained_set)

    miss = panel.groupby("market")["is_gap"].mean()
    all_mkts["missing_share"] = all_mkts["market"].map(miss)

    return (
        all_mkts.groupby("zone", as_index=False)
        .agg(
            total_markets=("market", "size"),
            retained_markets=("retained", "sum"),
            dropped_markets=("retained", lambda s: int((~s).sum())),
            retention_rate=("retained", "mean"),
            mean_missing_retained=("missing_share", "mean"),
        )
    )


def regression_fairness(oof_reg: pd.DataFrame, model: str, group_col: str) -> pd.DataFrame:
    sub = oof_reg[oof_reg["model"] == model]
    base = oof_reg[oof_reg["model"] == "last value (reference)"]
    rows = []
    for grp, g in sub.groupby(group_col):
        b = base[base[group_col] == grp]
        rows.append({
            group_col: grp,
            "n": len(g),
            "MAE": float(g["abs_err"].mean()),
            "base_MAE": float(b["abs_err"].mean()),
            "RMSE": float(np.sqrt(g["sq_err"].mean())),
            "MASE_12": float(g["scaled_12"].mean()),
        })
    return pd.DataFrame(rows).sort_values("MAE")


def warning_fairness(oof_w: pd.DataFrame, model: str, group_col: str) -> pd.DataFrame:
    sub = oof_w[oof_w["model"] == model]
    rows = []
    for grp, g in sub.groupby(group_col):
        low = g[g["scenario"] == "low"]
        high = g[g["scenario"] == "high"]
        y = low["rise"].astype(int).to_numpy()
        p = low["p"].to_numpy(float)
        h = low["hold"].astype(int).to_numpy()
        neg = (y == 0).sum()
        fpr = float(((h == 1) & (y == 0)).sum() / neg) if neg > 0 else np.nan
        pr_auc = float(average_precision_score(y, p)) if np.unique(y).size == 2 else np.nan
        rows.append({
            group_col: grp,
            "n": len(low),
            "rise_rate": float(y.mean()),
            "hold_rate": float(h.mean()),
            "recall": float(recall_score(y, h, zero_division=0)),
            "false_hold_rate": fpr,
            "PR_AUC": pr_auc,
            "net_low": float(low["net_gain"].mean()),
            "net_high": float(high["net_gain"].mean()),
        })
    return pd.DataFrame(rows).sort_values("net_low", ascending=False)


# ---------------------------------------------------------------------------------------------
# Uncertainty of subgroup gaps: cluster (block) bootstrap by series. Added for issue #17.
# ---------------------------------------------------------------------------------------------
N_BOOT = 2000
ZONES = ("North", "South/Middle")

WARNING_METRICS = {
    "recall": lambda t: t["tp"] / (t["tp"] + t["fn"]),
    "false_hold_rate": lambda t: t["fp"] / (t["n_low"] - t["tp"] - t["fn"]),
    "hold_rate": lambda t: (t["tp"] + t["fp"]) / t["n_low"],
    "net_low": lambda t: t["net_low"] / t["n_low"],
    "net_high": lambda t: t["net_high"] / t["n_high"],
}
REGRESSION_METRICS = {"MAE": lambda t: t["abs_err"] / t["n"]}


def load_seed() -> int:
    return int(yaml.safe_load((ROOT / "configs" / "config.yaml").read_text())["random_seed"])


def warning_series_sums(oof_w: pd.DataFrame, model: str, group_col: str) -> pd.DataFrame:
    """Additive counts/sums per (group, crop, market) series for the Sell/Hold metrics."""
    sub = oof_w[oof_w["model"] == model]
    low = (sub["scenario"] == "low").to_numpy()
    rise = sub["rise"].astype(bool).to_numpy()
    hold = sub["hold"].astype(bool).to_numpy()
    gain = sub["net_gain"].to_numpy(float)
    cols = pd.DataFrame({
        "tp": low & hold & rise,
        "fn": low & ~hold & rise,
        "fp": low & hold & ~rise,
        "n_low": low,
        "net_low": np.where(low, gain, 0.0),
        "n_high": ~low,
        "net_high": np.where(low, 0.0, gain),
    }).astype(float)
    keys = [sub[c].to_numpy() for c in (group_col, "crop", "market")]
    return cols.groupby(keys).sum()


def regression_series_sums(oof_reg: pd.DataFrame, model: str, group_col: str) -> pd.DataFrame:
    """Additive error sums per (group, crop, market) series for MAE."""
    sub = oof_reg[oof_reg["model"] == model]
    cols = pd.DataFrame({"abs_err": sub["abs_err"].to_numpy(float), "n": 1.0})
    keys = [sub[c].to_numpy() for c in (group_col, "crop", "market")]
    return cols.groupby(keys).sum()


def series_bootstrap(sums: pd.DataFrame, metric, n_boot: int = N_BOOT,
                     seed: int = 42) -> dict[str, tuple[float, np.ndarray]]:
    """Cluster bootstrap that resamples whole (crop, market) series within each group.

    `sums` has one row per series (index level 0 = group) holding additive counts/sums, so a
    resample is just "series weights @ sums" and every series enters with all its months or not
    at all. Why whole series: consecutive months of one series are strongly autocorrelated
    (prices move slowly, so errors and rises cluster in time), so the rows are not independent.
    Resampling rows would treat ~250 Northern rows as 250 independent facts when they come from a
    handful of series, and the CI would be far too narrow. A (series, month) cluster is a single
    row in these files, so it would collapse back to row resampling. Groups are resampled
    separately (stratified), so both always appear. Limits: this ignores shocks shared by all
    series in the same month, and with few series per group the percentile CI is coarse and, if
    anything, still a bit narrow.

    Returns {group: (point estimate, n_boot bootstrap draws)}.
    """
    rng = np.random.default_rng(seed)
    out = {}
    for grp, g in sums.groupby(level=0, sort=True):
        mat = g.to_numpy(float)
        k = len(mat)
        idx = rng.integers(0, k, size=(n_boot, k))
        weights = np.zeros((n_boot, k))
        np.add.at(weights, (np.arange(n_boot)[:, None], idx), 1.0)
        with np.errstate(divide="ignore", invalid="ignore"):
            draws = np.asarray(metric(pd.DataFrame(weights @ mat, columns=g.columns)), float)
            point = float(np.asarray(metric(pd.DataFrame([mat.sum(0)], columns=g.columns)))[0])
        out[grp] = (point, draws)
    return out


def gap_table(sums: pd.DataFrame, metrics: dict, a: str = ZONES[0], b: str = ZONES[1],
              n_boot: int = N_BOOT, seed: int = 42) -> pd.DataFrame:
    """Point gap (a - b), 95% percentile CI and whether it excludes 0, for each metric."""
    rows = []
    for name, fn in metrics.items():
        res = series_bootstrap(sums, fn, n_boot, seed)
        (pa, da), (pb, db) = res[a], res[b]
        lo, hi = np.nanquantile(da - db, [0.025, 0.975])
        rows.append({
            "metric": name, a: pa, b: pb, "gap": pa - pb,
            "CI_low": float(lo), "CI_high": float(hi),
            "CI_excludes_0": "yes" if lo > 0 or hi < 0 else "no",
        })
    return pd.DataFrame(rows)


def group_ci_table(sums: pd.DataFrame, metric, name: str, n_boot: int = N_BOOT,
                   seed: int = 42) -> pd.DataFrame:
    """Per-group point estimate and 95% series-bootstrap CI (e.g. recall by crop)."""
    rows = []
    for grp, (point, draws) in series_bootstrap(sums, metric, n_boot, seed).items():
        lo, hi = np.nanquantile(draws, [0.025, 0.975])
        rows.append({sums.index.names[0] or "group": grp,
                     "n_series": int((sums.index.get_level_values(0) == grp).sum()),
                     name: point, "CI_low": float(lo), "CI_high": float(hi)})
    return pd.DataFrame(rows)


def interpretation(sel: pd.DataFrame, warn_gap: pd.DataFrame, n_series: dict) -> list[str]:
    """Plain-language reading of the audit. Every number is formatted from the tables."""
    s = sel.set_index("zone")
    r = warn_gap.set_index("metric").loc["recall"]
    net = warn_gap.set_index("metric").loc["net_low"]
    north, south = ZONES
    real = r["CI_excludes_0"] == "yes"
    lower = "lower" if r["gap"] < 0 else "higher"
    if real:
        gap_txt = (f"The interval excludes 0, so in these folds the {lower} Northern recall is "
                   "unlikely to be chance alone.")
        farmer_txt = ("Here Northern farmers get "
                      + ("more" if r["gap"] < 0 else "fewer") + " of these misses than Southern ones.")
    else:
        gap_txt = ("The interval includes 0, so with this little Northern data we cannot separate "
                   "the gap from chance. That is not evidence the model is fair in the North "
                   "either; it means we do not have enough Northern series to tell.")
        farmer_txt = ("A real recall gap would mean more or fewer of these misses in the North; "
                      "the data cannot yet confirm or rule that out.")
    return [
        "## Interpretation & mitigations",
        "",
        (f"- **Selection bias.** Only {int(s.loc[north, 'retained_markets'])} of "
         f"{int(s.loc[north, 'total_markets'])} Northern WFP markets passed the 10-year data rule "
         f"(retention {s.loc[north, 'retention_rate']:.1%}), against "
         f"{int(s.loc[south, 'retained_markets'])} of {int(s.loc[south, 'total_markets'])} in "
         f"South/Middle ({s.loc[south, 'retention_rate']:.1%}). Northern results rest on "
         f"{n_series[north]} crop-market series (South/Middle: {n_series[south]}), and the "
         "retained Northern markets may not represent the dropped ones."),
        (f"- **Recall gap.** The Sell/Hold warning caught {r[north]:.1%} of real >10% rises in "
         f"the North and {r[south]:.1%} in South/Middle (gap {r['gap']:+.3f}, 95% "
         f"series-bootstrap CI [{r['CI_low']:.3f}, {r['CI_high']:.3f}]). {gap_txt}"),
        ("- **What it means for a Northern farmer.** A missed rise is a month where the app said "
         "*Sell* and the price then rose by more than 10%: the farmer sold too early and gave up "
         f"that gain. {farmer_txt} Average net gain per decision (low-cost scenario) differs by "
         f"{net['gap']:+.3f} GHS/bag (North minus South/Middle, 95% CI "
         f"[{net['CI_low']:.3f}, {net['CI_high']:.3f}])."),
        "- **Mitigations.**",
        (f"  1. Collect more Northern price data: {int(s.loc[north, 'dropped_markets'])} "
         "Northern markets were dropped for short or gappy records; other price sources or new "
         "collection in those markets could fill them."),
        ("  2. Show an in-app reliability note for Northern markets: fewer series and a less "
         "certain warning."),
        "  3. Monitor recall per zone every month as new prices arrive, not only overall.",
        ("  4. No zone-specific thresholds until there is more Northern data. A threshold tuned "
         f"on {n_series[north]} series would fit noise; lowering it to catch more rises also "
         "adds false holds, where a farmer stores a bag and loses money. Revisit with more data "
         "and check it on folds it was not tuned on."),
        "",
    ]


def uncertainty_section(oof_reg: pd.DataFrame, oof_w: pd.DataFrame, seed: int
                        ) -> tuple[list[str], pd.DataFrame, dict]:
    """Section 7 lines, plus the warning gap table and series counts for the interpretation."""
    w_zone = warning_series_sums(oof_w, "lightgbm", "zone")
    w_crop = warning_series_sums(oof_w, "lightgbm", "crop")
    w_crop.index = w_crop.index.set_names(["crop", "crop_", "market"])
    r_zone = regression_series_sums(oof_reg, "lightgbm (change)", "zone")
    warn_gap = gap_table(w_zone, WARNING_METRICS, seed=seed)
    reg_gap = gap_table(r_zone, REGRESSION_METRICS, seed=seed)
    crop_ci = group_ci_table(w_crop, WARNING_METRICS["recall"], "recall", seed=seed)
    n_series = w_zone.groupby(level=0).size().to_dict()
    lines = [
        "## 7. Uncertainty of subgroup gaps (bootstrap)",
        "",
        f"Gap = North minus South/Middle. 95% percentile CIs from {N_BOOT} resamples of whole "
        f"(crop, market) series within each zone (seed {seed} from `configs/config.yaml`), so "
        "autocorrelated months of one series stay together. Sell/Hold series: "
        + ", ".join(f"{z} {n}" for z, n in n_series.items()) + ".",
        "",
        "Sell/Hold warning (calibrated `lightgbm`; net_low/net_high in GHS per bag):",
        "",
        *ev._table(warn_gap),
        "Regression (`lightgbm (change)`, MAE in GHS/kg):",
        "",
        *ev._table(reg_gap),
        "Sell/Hold recall by crop (series = markets of that crop):",
        "",
        *ev._table(crop_ci),
    ]
    return lines, warn_gap, n_series


def main() -> None:
    raw = pd.read_csv(ROOT / "data" / "raw" / "wfp_food_prices_gha.csv")
    panel = pd.read_csv(ROOT / "data" / "processed" / "panel.csv", parse_dates=["month"])
    oof_reg = pd.read_csv(
        ROOT / "data" / "processed" / "oof_regression.csv", parse_dates=["target_month"]
    )
    oof_w = pd.read_csv(
        ROOT / "data" / "processed" / "oof_warning.csv", parse_dates=["target_month"]
    )

    for df in (oof_reg, oof_w):
        df["zone"] = assign_zone(df["region"])
        df["season"] = assign_season(df["target_month"])

    sel = selection_bias_audit(raw, panel)
    sec7, warn_gap, n_series = uncertainty_section(oof_reg, oof_w, load_seed())
    out = [
        "# Fairness & subgroup audit (North vs South, crop, season, regime)",
        "",
        "Generated by `python -m pricewise.fairness` from walk-forward out-of-fold predictions",
        "(holdout `Aug 2022 - Jul 2023` untouched). Primary model audited: `lightgbm`.",
        "",
        *interpretation(sel, warn_gap, n_series),
        "## 1. Market selection-bias audit (12 retained vs 32 dropped WFP markets)",
        "",
        *ev._table(sel),
        "## 2. Regression fairness (`lightgbm (change)` vs `last value`) by geographic zone",
        "",
        *ev._table(regression_fairness(oof_reg, "lightgbm (change)", "zone")),
        "## 3. Regression fairness by crop",
        "",
        *ev._table(regression_fairness(oof_reg, "lightgbm (change)", "crop")),
        "## 4. Regression fairness by season & recording regime",
        "",
        *ev._table(regression_fairness(oof_reg, "lightgbm (change)", "season")),
        *ev._table(regression_fairness(oof_reg, "lightgbm (change)", "source_method")),
        "## 5. Sell/Hold decision fairness (calibrated `lightgbm`) by geographic zone",
        "",
        *ev._table(warning_fairness(oof_w, "lightgbm", "zone")),
        "## 6. Sell/Hold decision fairness by crop, season & recording regime",
        "",
        *ev._table(warning_fairness(oof_w, "lightgbm", "crop")),
        *ev._table(warning_fairness(oof_w, "lightgbm", "season")),
        *ev._table(warning_fairness(oof_w, "lightgbm", "source_method")),
        *sec7,
    ]
    text = "\n".join(out) + "\n"
    (ROOT / "reports" / "fairness.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
