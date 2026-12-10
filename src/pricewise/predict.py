"""Next-month forecast, 80% conformal range, sell-or-hold advice, and top-3 reason codes.

Uses the frozen D-20 models (LightGBM for both price forecast and calibrated rise warning),
fitted on development rows only (before Aug 2022).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from pricewise import costs, intervals, splits, warning
from pricewise import features as ft

PROBA = warning.MODELS["lightgbm"]
FORECAST = intervals.FORECASTERS["lightgbm (change)"]
RANGE_LEVEL = 0.8


def next_month_rows(panel: pd.DataFrame) -> pd.DataFrame:
    """One feature row per series observed in the panel's latest month."""
    observed = panel[panel["price_ghs_kg"].notna()]
    latest = observed["month"].max()
    rows = []
    for _, g in panel.groupby(ft.KEYS):
        g = g.sort_values("month")
        if g.loc[g["price_ghs_kg"].notna(), "month"].max() != latest:
            continue
        last = g.iloc[-1:].copy()
        last["month"] = latest + pd.DateOffset(months=1)
        last["price_ghs_kg"] = np.nan
        rows.append(ft._series_features(pd.concat([g, last])).iloc[[-1]])
    out = pd.concat(rows, ignore_index=True)
    return out.replace([np.inf, -np.inf], np.nan)


def build_reason_codes(row: pd.Series, seasonal_rate: float) -> list[str]:
    """Return top 3 plain-language drivers behind the monthly sell-or-hold signal."""
    drivers: list[tuple[float, str]] = []
    p1 = row["lag_1"]
    if pd.notna(row["lag_2"]) and row["lag_2"] > 0:
        mom = p1 / row["lag_2"] - 1.0
        if abs(mom) < 0.005:  # rounds to 0%: "rose 0%" reads as a contradiction
            drivers.append((0.0, "Price was unchanged last month"))
        else:
            direction = "rose" if mom > 0 else "fell"
            drivers.append((abs(mom), f"Price {direction} {abs(mom):.0%} last month"))
    if pd.notna(row["roll_mean"]) and row["roll_mean"] > 0:
        gap = p1 / row["roll_mean"] - 1.0
        pos = "above" if gap >= 0 else "below"
        drivers.append((abs(gap), f"Current price is {abs(gap):.0%} {pos} its 6-month average"))
    if pd.notna(seasonal_rate):
        month_name = pd.Timestamp(row["target_month"]).strftime("%B")
        drivers.append((
            abs(seasonal_rate - 0.22),
            f"Historically, {row['crop']} rose >10% in {seasonal_rate:.0%} of {month_name}s",
        ))
    if pd.notna(row["roll_vol"]):
        level = "high" if row["roll_vol"] > 0.15 else "moderate"
        drivers.append((row["roll_vol"] * 0.5, f"Recent 6-month volatility is {level} ({row['roll_vol']:.0%})"))

    drivers.sort(key=lambda item: item[0], reverse=True)
    return [text for _, text in drivers[:3]]


@dataclass
class Fitted:
    train: pd.DataFrame
    thresholds: dict
    cfg: dict
    quantiles: dict
    seasonal_rates: pd.Series


def fit(features: pd.DataFrame, cfg: dict) -> Fitted:
    dev = splits.development_rows(features, splits.load_config())
    usable_dev = warning.usable(dev)
    seasonal = usable_dev.groupby(["crop", "month"])["target_rise"].mean()
    return Fitted(
        dev,
        warning.choose_thresholds(dev, PROBA, cfg),
        cfg,
        intervals.fit_quantiles(dev, FORECAST, [RANGE_LEVEL]),
        seasonal,
    )


def advise(fitted: Fitted, rows: pd.DataFrame) -> pd.DataFrame:
    rows = rows.reset_index(drop=True)
    p = PROBA(fitted.train, rows)
    out = pd.DataFrame({
        "crop": rows["crop"], "market": rows["market"], "region": rows["region"],
        "month_now": rows["origin_month"], "month_next": rows["target_month"],
        "price_now": rows["lag_1"],
        "forecast": FORECAST(fitted.train, rows),
        "p_rise": p,
    })
    out["forecast_change"] = out["forecast"] / out["price_now"] - 1
    out["forecast_low"], out["forecast_high"] = intervals.price_range(
        out["forecast"], rows["crop"], fitted.quantiles, RANGE_LEVEL
    )
    for s in costs.SCENARIOS:
        rate = warning.rates(rows, fitted.cfg, s)
        out[f"hold_cost_{s}"] = costs.holding_cost(rows["lag_1"], rate, fitted.cfg["bag_kg"])
        hold = p >= fitted.thresholds[s]
        advice = np.where(hold, "hold", "sell")
        out[f"advice_{s}"] = np.where(np.isnan(rate), "no hold advice", advice)
    out["bag_value"] = rows["lag_1"] * fitted.cfg["bag_kg"]

    reasons = []
    for _, r in rows.iterrows():
        s_rate = fitted.seasonal_rates.get((r["crop"], r["month"]), np.nan)
        reasons.append(" | ".join(build_reason_codes(r, s_rate)))
    out["reasons"] = reasons
    return out
