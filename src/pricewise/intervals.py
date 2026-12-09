"""Conformal price ranges for the next-month forecast. Walk-forward, holdout untouched.

Split conformal prediction, done inside each training window (D-19):
1. Hold back the last 12 target months of the training window as a calibration block.
2. Fit the forecaster on the months before that block and forecast the block.
3. Score each calibration row by its error on the change scale: |log(actual / forecast)|.
4. Take the conformal quantile of those scores, separately per crop (crops differ a lot in
   volatility); pooled over crops when a crop has fewer than MIN_GROUP calibration rows.
5. Refit on the whole training window, forecast the test rows, and give the range
   forecast * exp(-q) to forecast * exp(+q).

The guarantee (at least the stated share of ranges contain the real price) assumes rows are
exchangeable, which monthly prices are not. That is why coverage is measured on the folds and
reported, not assumed. Writes reports/intervals.md.
"""

from __future__ import annotations

import math
from functools import partial
from pathlib import Path

import numpy as np
import pandas as pd

from pricewise import evaluate as ev
from pricewise import splits
from pricewise.models import boosting, linear

ROOT = Path(__file__).resolve().parents[2]
LEVELS = (0.8, 0.9)
CAL_MONTHS = 12
MIN_GROUP = 30
POOLED = "_pooled"


def last_value(train: pd.DataFrame, test: pd.DataFrame) -> pd.Series:
    return test["lag_1"].astype(float)


FORECASTERS = {
    "last value (reference)": last_value,
    "ridge (change)": partial(linear.fit_predict, target="change"),
    "lightgbm (change)": partial(boosting.fit_predict, target="change"),
}


def scorable(rows: pd.DataFrame) -> pd.DataFrame:
    """Rows with an answer and a latest price: the only rows a change-scale error exists for."""
    return rows[rows["target_price"].notna() & rows["lag_1"].notna()]


def calibration_split(train: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(earlier rows, calibration block): the block is the last CAL_MONTHS target months."""
    start = train["target_month"].max() - pd.DateOffset(months=CAL_MONTHS - 1)
    return train[train["target_month"] < start], train[train["target_month"] >= start]


def conformal_quantile(scores: np.ndarray, level: float) -> float:
    """The ceil((n + 1) * level)-th smallest score; infinite if n is too small for the level."""
    scores = np.sort(np.asarray(scores, dtype=float))
    n = len(scores)
    k = math.ceil((n + 1) * level)
    return float("inf") if n == 0 or k > n else float(scores[k - 1])


def log_errors(actual, forecast) -> np.ndarray:
    return np.abs(np.log(np.asarray(actual, float) / np.asarray(forecast, float)))


def fit_quantiles(train: pd.DataFrame, forecaster, levels=LEVELS) -> dict:
    """{level: {crop or POOLED: q}}, learned from the calibration block inside `train` only."""
    early, block = calibration_split(train)
    block = scorable(block)
    if early.empty or block.empty:
        raise ValueError("training window too short for a calibration block")
    err = log_errors(block["target_price"], forecaster(early, block))
    crops = block["crop"].to_numpy()
    out = {}
    for level in levels:
        q = {POOLED: conformal_quantile(err, level)}
        for crop in np.unique(crops):
            e = err[crops == crop]
            q[crop] = conformal_quantile(e, level) if len(e) >= MIN_GROUP else q[POOLED]
        out[level] = q
    return out


def price_range(forecast, crops, quantiles: dict, level: float) -> tuple[np.ndarray, np.ndarray]:
    q = quantiles[level]
    width = np.array([q.get(c, q[POOLED]) for c in crops], dtype=float)
    f = np.asarray(forecast, float)
    return f * np.exp(-width), f * np.exp(width)


def score_fold(train: pd.DataFrame, test: pd.DataFrame, forecasters: dict | None = None,
               levels=LEVELS) -> pd.DataFrame:
    """Coverage and width per test row; same rows as reports/models.md (lag_12 also known)."""
    rows = test[test["target_price"].notna() & test["lag_1"].notna() & test["lag_12"].notna()]
    out = []
    for name, forecaster in (forecasters or FORECASTERS).items():
        quantiles = fit_quantiles(train, forecaster, levels)
        forecast = forecaster(train, rows).to_numpy(float)
        for level in levels:
            low, high = price_range(forecast, rows["crop"], quantiles, level)
            actual = rows["target_price"].to_numpy(float)
            out.append(pd.DataFrame({
                "model": name, "level": level, "crop": rows["crop"].to_numpy(),
                "covered": (actual >= low) & (actual <= high), "width": high - low,
                "rel_width": (high - low) / forecast}))
    return pd.concat(out, ignore_index=True)


def summarise(scores: pd.DataFrame, by: list[str]) -> pd.DataFrame:
    g = scores.groupby(by, sort=False)
    return pd.DataFrame({"n": g.size(), "coverage": g["covered"].mean(),
                         "mean width (GHS/kg)": g["width"].mean(),
                         "median width (% of forecast)": g["rel_width"].median() * 100}
                        ).reset_index()


def render(scores: pd.DataFrame) -> str:
    n = int(len(scores) / scores[["model", "level"]].drop_duplicates().shape[0])
    order = list(dict.fromkeys(scores["model"]))
    out = ["# Price ranges: conformal intervals", "",
           "Generated by `python -m pricewise.intervals`. Walk-forward folds only; the holdout has",
           f"not been scored. {n:,} rows per model, the same rows as `reports/models.md`.",
           "Each range is learned inside the training window: the last 12 months of the window",
           "are forecast by a model fitted on the months before them, and the range is the",
           "conformal quantile of those errors on the change scale, per crop (D-19).",
           "`coverage` is the share of test months whose real price fell inside the range; it",
           "should be close to the level. Narrower is better only at the same coverage.", ""]
    for level in sorted(scores["level"].unique()):
        s = scores[scores["level"] == level]
        t = summarise(s, ["model"]).set_index("model").loc[order].reset_index()
        out += [f"## {level:.0%} ranges, overall", "", *ev._table(t)]
    for level in sorted(scores["level"].unique()):
        s = scores[scores["level"] == level]
        for col, title in [("fold", "fold"), ("crop", "crop")]:
            piv = s.pivot_table(index="model", columns=col, values="covered", aggfunc="mean")
            out += [f"## {level:.0%} ranges, coverage by {title}", "",
                    *ev._table(piv.loc[order].reset_index())]
    return "\n".join(out) + "\n"


def main() -> None:
    f = pd.read_csv(ROOT / "data" / "processed" / "features.csv",
                    parse_dates=["target_month", "origin_month"])
    scores = []
    for fold in splits.walk_forward(f, splits.load_config()):
        s = score_fold(fold.train, fold.test)
        s["fold"] = f"{fold.test_start:%Y}-{fold.test_end:%y}"
        scores.append(s)
        print(f"fold {fold.number} done", flush=True)
    text = render(pd.concat(scores, ignore_index=True))
    (ROOT / "reports" / "intervals.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
