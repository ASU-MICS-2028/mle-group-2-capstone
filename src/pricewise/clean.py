"""Clean the raw WFP Ghana CSV into a monthly (crop, market, month) panel in GHS/kg.

Rules (see docs/decision_log.md):
- Keep Wholesale prices of the four staples only.
- `source_method` is derived from WFP's `priceflag`; the switch is reported, never merged silently.
- Units are harmonised to GHS/kg. Every factor is logged to data/processed/unit_conversions.csv.
  Yam is sometimes priced per "100 Tubers"; the kg-per-tuber factor is not in the data, so it is
  estimated from months where both units exist, and those rows are flagged `kg_factor_assumed`.
- Series with fewer than `min_observed_months` observed months are dropped (draft rule D-2).
- Missing months are flagged (`is_gap`), never filled, and never extended past the first/last
  observed month.
"""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]

CROPS = {"Maize": "maize", "Rice (local)": "local rice", "Cassava": "cassava", "Yam": "yam"}
SOURCE_METHODS = {
    "actual": "market_price",
    "aggregate": "wfp_aggregate",
    "actual,aggregate": "market_and_aggregate",
}
_KG = re.compile(r"^\s*(\d+(?:\.\d+)?)\s*KG\s*$", re.IGNORECASE)
_TUBERS = re.compile(r"^\s*(\d+(?:\.\d+)?)\s*TUBERS?\s*$", re.IGNORECASE)


def select_wholesale_staples(raw: pd.DataFrame) -> pd.DataFrame:
    df = raw[(raw["pricetype"] == "Wholesale") & raw["commodity"].isin(CROPS)].copy()
    df["crop"] = df["commodity"].map(CROPS)
    df["month"] = pd.to_datetime(df["date"]).dt.to_period("M").dt.to_timestamp()
    unknown = set(df["priceflag"]) - set(SOURCE_METHODS)
    if unknown:
        raise ValueError(f"Unmapped priceflag values: {sorted(unknown)}")
    df["source_method"] = df["priceflag"].map(SOURCE_METHODS)
    return df.rename(columns={"admin1": "region"})


def _parse_unit(unit: str) -> tuple[str, float]:
    if m := _KG.match(unit):
        return "kg", float(m.group(1))
    if m := _TUBERS.match(unit):
        return "tubers", float(m.group(1))
    raise ValueError(f"Unrecognised unit {unit!r}: add a rule and log its factor")


def estimate_kg_per_tuber(df: pd.DataFrame) -> dict:
    """Median kg per tuber from market-months priced in both a kg unit and a tuber unit."""
    parsed = df["unit"].map(_parse_unit)
    kind = parsed.str[0]
    size = parsed.str[1]
    tub = df[kind == "tubers"].assign(n=size[kind == "tubers"])
    kgr = df[kind == "kg"].assign(kg=size[kind == "kg"])
    keys = ["crop", "market", "month"]
    j = tub[[*keys, "price", "n"]].merge(kgr[[*keys, "price", "kg"]], on=keys, suffixes=("_t", "_k"))
    if j.empty:
        raise ValueError("No overlapping months to estimate kg per tuber")
    w = j["kg"] * j["price_t"] / (j["n"] * j["price_k"])
    return {
        "n_market_months": len(w),
        "median": float(w.median()),
        "q25": float(w.quantile(0.25)),
        "q75": float(w.quantile(0.75)),
        "min": float(w.min()),
        "max": float(w.max()),
    }


def harmonise_units(df: pd.DataFrame, kg_per_tuber: float, tuber_stats: dict | None = None):
    """Add kg_per_unit, price_ghs_kg, kg_factor_assumed. Returns (df, conversion_log)."""
    df = df.copy()
    parsed = df["unit"].map(_parse_unit)
    kind, size = parsed.str[0], parsed.str[1]
    df["kg_factor_assumed"] = kind == "tubers"
    df["kg_per_unit"] = size.where(kind == "kg", size * kg_per_tuber)
    df["price_ghs_kg"] = df["price"] / df["kg_per_unit"]
    log = (
        df.groupby(["crop", "unit"], as_index=False)
        .agg(kg_per_unit=("kg_per_unit", "first"), rows=("price", "size"),
             assumed=("kg_factor_assumed", "first"))
    )
    if tuber_stats:
        how = (f"ESTIMATED: median kg/tuber from {tuber_stats['n_market_months']} overlapping "
               f"market-months (IQR {tuber_stats['q25']:.2f}-{tuber_stats['q75']:.2f}, "
               f"range {tuber_stats['min']:.2f}-{tuber_stats['max']:.2f})")
    else:
        how = "ESTIMATED"
    log["derivation"] = log["assumed"].map({False: "stated in unit label", True: how})
    return df, log.drop(columns="assumed")


def resolve_duplicates(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """One row per (crop, market, month). Prefer rows without an assumed factor, then
    market_price over aggregates. Dropped rows are returned so the overlap can be reported."""
    key = ["crop", "market", "month"]
    ranked = df.assign(
        _assumed=df["kg_factor_assumed"].astype(int),
        _agg=(df["source_method"] != "market_price").astype(int),
    ).sort_values([*key, "_assumed", "_agg"])
    keep = ~ranked.duplicated(key, keep="first")
    return ranked[keep].drop(columns=["_assumed", "_agg"]), ranked[~keep].drop(
        columns=["_assumed", "_agg"])


def select_series(df: pd.DataFrame, min_observed_months: int) -> pd.DataFrame:
    n = df.groupby(["crop", "market"])["month"].transform("nunique")
    return df[n >= min_observed_months].copy()


def build_panel(obs: pd.DataFrame) -> pd.DataFrame:
    """Monthly panel from each series' first to last observed month. Gaps flagged, not filled."""
    frames = []
    for (crop, market), g in obs.groupby(["crop", "market"]):
        g = g.set_index("month").sort_index()
        idx = pd.date_range(g.index.min(), g.index.max(), freq="MS", name="month")
        p = g.reindex(idx)
        p["is_gap"] = p["price_ghs_kg"].isna()
        p["crop"], p["market"] = crop, market
        p["region"] = g["region"].iloc[0]
        p["kg_factor_assumed"] = p["kg_factor_assumed"].fillna(False).astype(bool)
        frames.append(p.reset_index())
    cols = ["crop", "market", "region", "month", "price_ghs_kg", "source_method",
            "unit", "kg_factor_assumed", "is_gap"]
    return (pd.concat(frames)[cols].rename(columns={"unit": "unit_original"})
            .sort_values(["crop", "market", "month"]).reset_index(drop=True))


def summarise_series(panel: pd.DataFrame) -> pd.DataFrame:
    g = panel.groupby(["crop", "market"])
    return g.agg(region=("region", "first"), first_month=("month", "min"),
                 last_month=("month", "max"), months=("month", "size"),
                 observed=("is_gap", lambda s: int((~s).sum())),
                 missing_share=("is_gap", "mean")).reset_index()


def source_switch_summary(df: pd.DataFrame) -> pd.DataFrame:
    return (df.groupby(["crop", "source_method"])["month"]
            .agg(rows="size", first_month="min", last_month="max").reset_index())


def main() -> None:
    cfg = yaml.safe_load((ROOT / "configs" / "config.yaml").read_text())["data"]
    raw = pd.read_csv(ROOT / cfg["raw_path"])
    df = select_wholesale_staples(raw)
    stats = estimate_kg_per_tuber(df)
    print(f"kg per tuber (draft estimate): {stats}")
    df, conv = harmonise_units(df, stats["median"], stats)
    switch = source_switch_summary(df)
    df, dropped = resolve_duplicates(df)
    df = select_series(df, cfg["min_observed_months"])
    panel = build_panel(df)
    out = ROOT / "data" / "processed"
    out.mkdir(parents=True, exist_ok=True)
    panel.to_csv(out / "panel.csv", index=False)
    conv.to_csv(out / "unit_conversions.csv", index=False)
    dropped.to_csv(out / "source_overlap_dropped.csv", index=False)
    switch.to_csv(out / "source_switch_summary.csv", index=False)
    summarise_series(panel).to_csv(out / "series_summary.csv", index=False)
    n_series = panel.groupby(["crop", "market"]).ngroups
    print(f"panel: {len(panel)} rows, {n_series} series, {panel['market'].nunique()} markets; "
          f"{int(panel['is_gap'].sum())} gap months flagged, {len(dropped)} overlap rows set aside")


if __name__ == "__main__":
    main()
