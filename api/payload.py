"""Build the single JSON payload the web app needs (advice, history, crops, costs).

Everything the app shows comes from here, so crops, markets and hold rules follow the model's
own output and `configs/costs.yaml`, never a hard-coded list. The payload is small (~40 series),
so the app makes ONE request and can keep working offline from its cache.

    python -m api.payload > web/src/fixtures/bootstrap.json
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from api import explain
from pricewise import clean, costs, download, fairness, predict
from pricewise import features as ft

DATA = ROOT / "data" / "processed"
HISTORY_MONTHS = 24
VERDICT = {"hold": "hold", "sell": "sell", "no hold advice": "none"}


def load_data() -> tuple[pd.DataFrame, pd.DataFrame]:
    if not (DATA / "features.csv").exists():  # fresh deploy: rebuild from the public WFP file
        download.main()
        clean.main()
        ft.main()
    panel = pd.read_csv(DATA / "panel.csv", parse_dates=["month"])
    features = pd.read_csv(DATA / "features.csv", parse_dates=["target_month", "origin_month"])
    return panel, features


def rise_given_rise(train: pd.DataFrame) -> dict[str, float]:
    """Mean relative rise per crop in development months that rose >10% (for custom costs)."""
    rows = train[train["target_rise"] == 1]
    gain = rows["target_price"] / rows["lag_1"] - 1
    return {c: round(float(v), 4) for c, v in gain.groupby(rows["crop"]).mean().items()}


def _r(x: float, nd: int = 0) -> float | None:
    return None if pd.isna(x) else round(float(x), nd) if nd else round(float(x))


def suspect(crop: str, month_now: pd.Timestamp) -> str | None:
    """Data warning for series whose latest prices fall under a suspect-data decision (D-7)."""
    rule = yaml.safe_load((ROOT / "configs" / "config.yaml").read_text())["data"].get("suspect_prices")
    if rule and crop in rule["crops"] and month_now >= pd.Timestamp(rule["from_month"]):
        return (f"Recent {crop} prices in this dataset look unreliable ({rule['decision']}): "
                "treat this advice with extra caution.")
    return None


def reliability_note(region: str) -> str | None:
    """Thin-data note for Northern markets (fairness audit: 3 of 22 Northern markets had enough history)."""
    if region.upper() in fairness.NORTHERN_REGIONS:
        return ("Few Northern markets have enough price history, so advice here is less certain "
                "(fairness audit).")
    return None


def suspect_from(crop: str, month_now: pd.Timestamp) -> str | None:
    """First suspect month ("YYYY-MM") for the chart's amber band, or None if not flagged."""
    if suspect(crop, month_now) is None:
        return None
    rule = yaml.safe_load((ROOT / "configs" / "config.yaml").read_text())["data"]["suspect_prices"]
    return str(rule["from_month"])[:7]


def build(panel: pd.DataFrame, features: pd.DataFrame) -> dict:
    cfg = costs.load()
    fitted = predict.fit(features, cfg)
    table = predict.advise(fitted, predict.next_month_rows(panel))
    bag = cfg["bag_kg"]

    advice = []
    for _, r in table.sort_values(["crop", "market"]).iterrows():
        gains = {s: (r["forecast"] - r["price_now"]) * bag - r[f"hold_cost_{s}"]
                 for s in costs.SCENARIOS}
        advice.append({
            "crop": r["crop"], "market": r["market"], "region": r["region"].title(),
            "price_now": _r(r["price_now"] * bag), "forecast": _r(r["forecast"] * bag),
            "range_low": _r(r["forecast_low"] * bag), "range_high": _r(r["forecast_high"] * bag),
            "change": _r(r["forecast_change"], 4), "p_rise": _r(r["p_rise"], 3),
            "verdict_low": VERDICT[r["advice_low"]], "verdict_high": VERDICT[r["advice_high"]],
            "hold_cost_low": _r(r["hold_cost_low"]), "hold_cost_high": _r(r["hold_cost_high"]),
            "net_gain_low": _r(gains["low"]), "net_gain_high": _r(gains["high"]),
            "reasons": str(r["reasons"]).split(" | "),
            "data_warning": suspect(r["crop"], r["month_now"]),
            "suspect_from": suspect_from(r["crop"], r["month_now"]),
            "reliability_note": reliability_note(r["region"]),
        })

    keys = table[["crop", "market"]].itertuples(index=False)
    hist = panel.set_index(["crop", "market"]).sort_index()
    history = {}
    for crop, market in keys:
        s = hist.loc[(crop, market)].set_index("month")["price_ghs_kg"].tail(HISTORY_MONTHS)
        history[f"{crop}|{market}"] = [
            [m.strftime("%Y-%m"), None if np.isnan(v) else _r(v * bag)] for m, v in s.items()
        ]

    rise = rise_given_rise(fitted.train)
    crops = []
    for crop in sorted(table["crop"].unique()):
        crops.append({
            "id": crop, "label": crop.title(),
            "hold_advice": costs.advises(cfg, crop),
            "markets": sorted(table.loc[table["crop"] == crop, "market"]),
            "cost_rate": {s: round(costs.monthly_rate(cfg, crop, s), 4)
                          for s in costs.SCENARIOS} if costs.advises(cfg, crop) else None,
            "rise_given_rise": rise.get(crop),
        })

    out = {
        "version": 1,
        "data_as_of": table["month_now"].max().strftime("%Y-%m"),
        "advice_for": table["month_next"].max().strftime("%Y-%m"),
        "bag_kg": bag, "currency": "GHS",
        "thresholds": {s: round(float(v), 3) for s, v in fitted.thresholds.items()},
        "crops": crops, "advice": advice, "history": history,
    }
    add_explanations(out, explain.load())
    return out


def add_explanations(out: dict, saved: dict[str, dict]) -> None:
    """Plain-English text per row: the saved (LLM) text only if it still checks out against the
    CURRENT numbers, else the deterministic template. Never calls an API."""
    labels = {c["id"]: c["label"] for c in out["crops"]}
    for row in out["advice"]:
        f = explain.facts(out, row)
        e = saved.get(f"{row['crop']}|{row['market']}")
        ok = e and e.get("source") == "llm" and explain.validate(e.get("text", ""), f, e.get("verdict"))
        row["explanation"] = e["text"] if ok else explain.template(f, labels[row["crop"]])
        row["explanation_source"] = "llm" if ok else "template"


if __name__ == "__main__":
    print(json.dumps(build(*load_data()), separators=(",", ":")))
