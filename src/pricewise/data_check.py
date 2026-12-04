"""Sanity report: real figures from the data, each compared with the proposal.

Writes reports/data_check.md and prints it. A mismatch is reported as MISMATCH; no number is
ever adjusted to make it match.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import yaml

from pricewise import clean

ROOT = Path(__file__).resolve().parents[2]
RISE = 0.10


def rise_pairs(panel: pd.DataFrame) -> pd.DataFrame:
    """Consecutive observed months per series with the next-month change. Gaps break pairs."""
    p = panel.sort_values(["crop", "market", "month"]).copy()
    g = p.groupby(["crop", "market"])
    p["next_price"] = g["price_ghs_kg"].shift(-1)  # panel is contiguous monthly
    d = p[p["price_ghs_kg"].notna() & p["next_price"].notna()].copy()
    # 1e-9 guards float error: 110/100 - 1 is 0.10000000000000009, but exactly +10% is not "more than 10%".
    d["rise"] = (d["next_price"] / d["price_ghs_kg"] - 1) > RISE + 1e-9
    return d


def rise_share(panel: pd.DataFrame) -> tuple[float, int]:
    d = rise_pairs(panel)
    return float(d["rise"].mean()), len(d)


def july_jan_ratio(panel: pd.DataFrame, crop: str = "maize") -> dict:
    """Mean of July/January price ratios over market-years where both months are observed."""
    m = panel[(panel["crop"] == crop) & panel["price_ghs_kg"].notna()].copy()
    m["year"], m["mon"] = m["month"].dt.year, m["month"].dt.month
    jan = m[m["mon"] == 1].set_index(["market", "year"])["price_ghs_kg"]
    jul = m[m["mon"] == 7].set_index(["market", "year"])["price_ghs_kg"]
    r = (jul / jan).dropna()
    if r.empty:
        return {"mean": float("nan"), "median": float("nan"), "n": 0}
    return {"mean": float(r.mean()), "median": float(r.median()), "n": len(r)}


def _status(ours, theirs, tol: float = 0.0) -> str:
    if theirs is None:
        return "NOT SUPPLIED"
    return "MATCH" if abs(ours - theirs) <= tol else "MISMATCH"


def compute() -> dict:
    cfg = yaml.safe_load((ROOT / "configs" / "config.yaml").read_text())["data"]
    raw = pd.read_csv(ROOT / cfg["raw_path"])
    df = clean.select_wholesale_staples(raw)
    stats = clean.estimate_kg_per_tuber(df)
    df, _ = clean.harmonise_units(df, stats["median"], stats)
    df, _ = clean.resolve_duplicates(df)
    n_obs = df.groupby(["crop", "market"])["month"].nunique()
    span = df.groupby(["crop", "market"])["month"].agg(["min", "max"])
    span_years = ((span["max"].dt.year - span["min"].dt.year) * 12
                  + span["max"].dt.month - span["min"].dt.month + 1) / 12
    kept = clean.select_series(df, cfg["min_observed_months"])
    panel = clean.build_panel(kept)
    dates = pd.to_datetime(raw["date"])
    return {
        "raw": raw, "panel": panel, "summary": clean.summarise_series(panel),
        "rows": len(raw), "first": dates.min().strftime("%Y-%m"),
        "last": dates.max().strftime("%Y-%m"),
        "markets": raw["market"].nunique(), "commodities": raw["commodity"].nunique(),
        "series_obs120": int((n_obs >= 120).sum()), "series_span10": int((span_years >= 10).sum()),
        "markets_span10": int(span_years[span_years >= 10].reset_index()["market"].nunique()),
        "series_markets": panel["market"].nunique(), "regions": panel["region"].nunique(),
    }


def render(c: dict, prop: dict) -> str:
    panel = c["panel"]
    share, n_pairs = rise_share(panel)
    by_crop = {k: rise_share(g) for k, g in panel.groupby("crop")}
    no2023 = panel[panel["month"] < "2023-01-01"]
    share_no2023, n_no2023 = rise_share(no2023)
    jj = july_jan_ratio(panel)
    prop_jj = prop["july_vs_january_maize_ratio"]
    rows = [
        ("Rows in raw file", f"{c['rows']:,}", f"{prop['rows']:,}", _status(c["rows"], prop["rows"])),
        ("First month", c["first"], prop["first_month"], "MATCH" if c["first"] == prop["first_month"] else "MISMATCH"),
        ("Last month", c["last"], prop["last_month"], "MATCH" if c["last"] == prop["last_month"] else "MISMATCH"),
        ("Markets (all)", c["markets"], prop["markets_all"], _status(c["markets"], prop["markets_all"])),
        ("Commodities (all)", c["commodities"], prop["commodities_all"], _status(c["commodities"], prop["commodities_all"])),
        ("Series with >=10y (120 observed wholesale months)", c["series_obs120"], prop["series_ge_10y"], _status(c["series_obs120"], prop["series_ge_10y"])),
        ("Markets in those series", c["series_markets"], prop["markets_in_series"], _status(c["series_markets"], prop["markets_in_series"])),
        ("Regions in those series", c["regions"], prop["regions"], _status(c["regions"], prop["regions"])),
        ("Share of months with >10% next-month rise", f"{share:.1%} (n={n_pairs:,})", f"{prop['rise_gt_10pct_share']:.0%}", _status(share, prop["rise_gt_10pct_share"], prop["rise_share_tolerance"])),
        ("Mean July/January maize price ratio", f"{jj['mean']:.3f} (median {jj['median']:.3f}, n={jj['n']})", "not supplied" if prop_jj is None else f"{prop_jj}", _status(jj["mean"], prop_jj, 0.01)),
    ]
    out = ["# Data check", "",
           "Generated by `python -m pricewise.data_check`. Figures come from the data; proposal figures",
           "come from `configs/proposal_figures.yaml`. Mismatches are reported, not adjusted.", "",
           "| Metric | Data | Proposal | Status |", "|---|---|---|---|"]
    out += [f"| {a} | {b} | {p} | {s} |" for a, b, p, s in rows]
    out += ["", "## Notes on definitions", "",
            (f"- \"10 years\" read as at least 120 observed wholesale months gives {c['series_obs120']} series. "
             f"Read as calendar span of at least 10 years it gives {c['series_span10']} series in {c['markets_span10']} markets."),
            "- Rise share: pooled over consecutive observed months (a gap breaks the pair); a rise is next/current - 1 > 10%.",
            "- Rise share by crop: " + "; ".join(f"{k} {v[0]:.1%} (n={v[1]:,})" for k, v in by_crop.items()) + ".",
            (f"- Sensitivity only (data not altered): excluding all 2023 months, the rise share is {share_no2023:.1%} (n={n_no2023:,}). "
             "WFP-aggregate cassava and local rice prices in 2023 look implausible (see JOURNEY.md)."),
            f"- Yam rows relying on the estimated kg-per-tuber factor: {int(panel['kg_factor_assumed'].sum()):,}.",
            "", "## Missing months per series", ""]
    s = c["summary"]
    out += [(f"Share of months missing (flagged `is_gap`, never filled): min {s['missing_share'].min():.1%}, "
             f"median {s['missing_share'].median():.1%}, max {s['missing_share'].max():.1%}."), "",
            "| Crop | Market | Region | First | Last | Observed | Months | Missing |", "|---|---|---|---|---|---|---|---|"]
    out += [f"| {r.crop} | {r.market} | {r.region} | {r.first_month:%Y-%m} | {r.last_month:%Y-%m} | {r.observed} | {r.months} | {r.missing_share:.1%} |"
            for r in s.itertuples()]
    return "\n".join(out) + "\n"


def main() -> None:
    prop = yaml.safe_load((ROOT / "configs" / "proposal_figures.yaml").read_text())
    text = render(compute(), prop)
    (ROOT / "reports").mkdir(exist_ok=True)
    (ROOT / "reports" / "data_check.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
