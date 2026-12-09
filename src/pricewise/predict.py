"""Next-month forecast and sell-or-hold advice for the app.

Models are fitted on development rows only (months before the sealed holdout, D-4), so the app
does not use the final 12 months. The forecast is built from the latest observed month of each
series: the answer does not exist yet, so nothing can leak.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from pricewise import costs, intervals, splits, warning
from pricewise import features as ft

PROBA = warning.MODELS["logistic regression"]
FORECAST = intervals.FORECASTERS["ridge (change)"]
RANGE_LEVEL = 0.8


def next_month_rows(panel: pd.DataFrame) -> pd.DataFrame:
    """One feature row per series that was observed in the panel's latest month.

    The row describes the month after it (target unknown). Series that stopped earlier are left
    out: their latest price is too old to advise on.
    """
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


@dataclass
class Fitted:
    train: pd.DataFrame
    thresholds: dict
    cfg: dict
    quantiles: dict


def fit(features: pd.DataFrame, cfg: dict) -> Fitted:
    dev = splits.development_rows(features, splits.load_config())
    return Fitted(dev, warning.choose_thresholds(dev, PROBA, cfg), cfg,
                  intervals.fit_quantiles(dev, FORECAST, [RANGE_LEVEL]))


def advise(fitted: Fitted, rows: pd.DataFrame) -> pd.DataFrame:
    rows = rows.reset_index(drop=True)
    p = PROBA(fitted.train, rows)
    out = pd.DataFrame({
        "crop": rows["crop"], "market": rows["market"], "region": rows["region"],
        "month_now": rows["origin_month"], "month_next": rows["target_month"],
        "price_now": rows["lag_1"],
        "forecast": FORECAST(fitted.train, rows),
        "p_rise": p})
    out["forecast_change"] = out["forecast"] / out["price_now"] - 1
    # 80% conformal range (D-19); measured coverage is in reports/intervals.md.
    out["forecast_low"], out["forecast_high"] = intervals.price_range(
        out["forecast"], rows["crop"], fitted.quantiles, RANGE_LEVEL)
    for s in costs.SCENARIOS:
        rate = warning.rates(rows, fitted.cfg, s)
        out[f"hold_cost_{s}"] = costs.holding_cost(rows["lag_1"], rate, fitted.cfg["bag_kg"])
        hold = p >= fitted.thresholds[s]
        advice = np.where(hold, "hold", "sell")
        out[f"advice_{s}"] = np.where(np.isnan(rate), "no hold advice", advice)
    out["bag_value"] = rows["lag_1"] * fitted.cfg["bag_kg"]
    return out
