"""Leak-safe features and targets, one row per (crop, market, target_month).

We stand at the end of `origin_month` and predict `target_month`, the month after it.
Every price-based feature uses only months strictly before the target month. Month, region and
crop describe the target and are known in advance.

Missing months stay missing (NaN). Nothing is filled here: any imputation or scaling must be
fitted inside a training window (see splits.py).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]

LAGS = (1, 2, 12)
WINDOW = 6       # months in the rolling mean / volatility
MIN_OBS = 3      # fewer observed values than this in the window => NaN
RISE = 0.10
KEYS = ["crop", "market"]
FEATURES = [*(f"lag_{k}" for k in LAGS), "roll_mean", "roll_vol", "month", "region", "crop"]


def is_rise(next_price: pd.Series, price: pd.Series) -> pd.Series:
    """1.0 if the change is strictly more than 10%, 0.0 if not, NaN if either price is missing."""
    change = next_price / price - 1
    # 1e-9: 110/100 - 1 is 0.10000000000000009, and exactly +10% is not "more than 10%".
    return (change > RISE + 1e-9).astype(float).where(change.notna())


def _series_features(g: pd.DataFrame) -> pd.DataFrame:
    g = g.sort_values("month").reset_index(drop=True)
    steps = g["month"].dt.year * 12 + g["month"].dt.month
    if not (steps.diff().dropna() == 1).all():
        raise ValueError("Panel must have one row per calendar month (gaps as NaN rows)")
    price = g["price_ghs_kg"]
    past = price.shift(1)                    # the shift is what keeps the target month out
    monthly_change = price / price.shift(1) - 1
    out = pd.DataFrame({"crop": g["crop"], "market": g["market"], "region": g["region"],
                        "target_month": g["month"],
                        "origin_month": g["month"] - pd.DateOffset(months=1),
                        "source_method": g["source_method"],
                        "kg_factor_assumed": g["kg_factor_assumed"]})
    for k in LAGS:
        out[f"lag_{k}"] = price.shift(k)
    out["roll_mean"] = past.rolling(WINDOW, min_periods=MIN_OBS).mean()
    out["roll_vol"] = monthly_change.shift(1).rolling(WINDOW, min_periods=MIN_OBS).std()
    out["month"] = g["month"].dt.month
    out["target_price"] = price
    out["target_rise"] = is_rise(price, past)
    return out


def build_features(panel: pd.DataFrame) -> pd.DataFrame:
    """Rows are kept where the target price was observed (we never score invented answers)."""
    frames = [_series_features(g) for _, g in panel.groupby(KEYS)]
    out = pd.concat(frames, ignore_index=True)
    out = out[out["target_price"].notna()]
    return out.replace([np.inf, -np.inf], np.nan).reset_index(drop=True)


def main() -> None:
    path = ROOT / "data" / "processed" / "panel.csv"
    panel = pd.read_csv(path, parse_dates=["month"])
    f = build_features(panel)
    f.to_csv(path.with_name("features.csv"), index=False)
    complete = f[["lag_1", "lag_2", "lag_12", "roll_mean", "roll_vol"]].notna().all(axis=1)
    print(f"features: {len(f)} rows with an observed target, {int(complete.sum())} with every "
          f"clue present; rise share {f['target_rise'].mean():.1%} "
          f"(n={int(f['target_rise'].notna().sum())})")


if __name__ == "__main__":
    main()
