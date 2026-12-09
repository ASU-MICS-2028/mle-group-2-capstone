"""Rise warning: should the farmer hold for a month? Walk-forward, holdout untouched.

Each model gives the chance that next month's price is more than 10% above this month's. The
warning threshold is chosen inside each training window by the lowest total cedi cost on its last
three 12-month blocks (each block predicted by a model fitted only on the months before it).
Cassava gets no hold advice (D-16). Writes reports/warning.md.
"""

from __future__ import annotations

import warnings
from itertools import pairwise
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline

from pricewise import costs, splits
from pricewise import evaluate as ev
from pricewise.models import common, mlp

ROOT = Path(__file__).resolve().parents[2]
GRID = np.round(np.arange(0.05, 1.0, 0.05), 2)
INNER_BLOCKS, INNER_MONTHS = 3, 12


def usable(rows: pd.DataFrame) -> pd.DataFrame:
    return rows[rows["target_price"].notna() & rows["lag_1"].notna() & rows["target_rise"].notna()]


def calendar_rule(train: pd.DataFrame, test: pd.DataFrame) -> np.ndarray:
    """Chance of a rise = share of past rises for the same crop and calendar month."""
    train = usable(train)
    share = train.groupby(["crop", "month"])["target_rise"].mean()
    keys = pd.MultiIndex.from_frame(test[["crop", "month"]])
    return share.reindex(keys).fillna(train["target_rise"].mean()).to_numpy()


def _classifier(make_model):
    def proba(train: pd.DataFrame, test: pd.DataFrame) -> np.ndarray:
        train = usable(train)
        pipe = make_pipeline(splits.make_preprocessor(), make_model())
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            pipe.fit(common.relative_clues(train), train["target_rise"].astype(int))
            return pipe.predict_proba(common.relative_clues(test))[:, 1]
    return proba


def _calibrated_classifier(make_model):
    """Fit Platt sigmoid calibration on inner walk-forward blocks strictly inside `train`."""
    base = _classifier(make_model)

    def proba(train: pd.DataFrame, test: pd.DataFrame) -> np.ndarray:
        raw_test = base(train, test)
        oof_p, oof_y = [], []
        for early, block in inner_blocks(train):
            early_u, block_u = usable(early), usable(block)
            if len(early_u) < 50 or len(block_u) < 20 or early_u["target_rise"].nunique() < 2:
                continue
            oof_p.append(base(early_u, block_u))
            oof_y.append(block_u["target_rise"].astype(int).to_numpy())
        if not oof_p:
            return raw_test
        cal_x = np.concatenate(oof_p)
        cal_y = np.concatenate(oof_y)
        if np.unique(cal_y).size < 2:
            return raw_test
        clipped = np.clip(cal_x, 1e-6, 1 - 1e-6)
        logits = np.log(clipped / (1 - clipped)).reshape(-1, 1)
        platt = LogisticRegression(C=1.0).fit(logits, cal_y)
        test_clipped = np.clip(raw_test, 1e-6, 1 - 1e-6)
        test_logits = np.log(test_clipped / (1 - test_clipped)).reshape(-1, 1)
        return platt.predict_proba(test_logits)[:, 1]

    return proba


RF_CLF_PARAMS = {
    "n_estimators": 300,
    "max_depth": 6,
    "min_samples_leaf": 20,
    "max_features": 0.5,
    "random_state": 42,
    "n_jobs": -1,
}

LGB_CLF_PARAMS = {
    "learning_rate": 0.03,
    "num_leaves": 15,
    "max_depth": 5,
    "min_child_samples": 25,
    "subsample": 0.8,
    "subsample_freq": 1,
    "colsample_bytree": 0.8,
    "reg_alpha": 1.0,
    "reg_lambda": 5.0,
    "n_estimators": 150,
    "random_state": 42,
    "n_jobs": -1,
    "verbosity": -1,
}


MODELS = {
    "calendar rule": calendar_rule,
    "logistic regression": _classifier(lambda: LogisticRegression(max_iter=1000)),
    "random forest": _calibrated_classifier(lambda: RandomForestClassifier(**RF_CLF_PARAMS)),
    "lightgbm": _calibrated_classifier(lambda: lgb.LGBMClassifier(**LGB_CLF_PARAMS)),
    "small mlp": _calibrated_classifier(mlp.make_classifier),
}


def rates(rows: pd.DataFrame, cfg: dict, scenario: str) -> np.ndarray:
    return rows["crop"].map(lambda c: costs.monthly_rate(cfg, c, scenario)).to_numpy(float)


def row_costs(rows, hold, cfg, scenario) -> np.ndarray:
    return costs.decision_cost(hold, rows["target_rise"] == 1, rows["lag_1"],
                               rows["target_price"], rates(rows, cfg, scenario), cfg["bag_kg"])


def inner_blocks(train: pd.DataFrame):
    """Yield (earlier rows, block rows): each block is predicted from months before it only."""
    end = train["target_month"].max() + pd.DateOffset(months=1)
    for k in range(INNER_BLOCKS, 0, -1):
        start = end - pd.DateOffset(months=INNER_MONTHS * k)
        stop = start + pd.DateOffset(months=INNER_MONTHS)
        yield (train[train["target_month"] < start],
               train[(train["target_month"] >= start) & (train["target_month"] < stop)])


def choose_thresholds(train: pd.DataFrame, proba, cfg: dict) -> dict:
    """Lowest total cost on the inner blocks, per scenario. Ties go to the higher threshold."""
    parts, probs = [], []
    for early, block in inner_blocks(train):
        block = usable(block)
        block = block[block["crop"].map(lambda c: costs.advises(cfg, c))]
        parts.append(block)
        probs.append(proba(early, block))
    rows, p = pd.concat(parts), np.concatenate(probs)
    out = {}
    for scenario in costs.SCENARIOS:
        total = [row_costs(rows, p >= t, cfg, scenario).sum() for t in GRID]
        out[scenario] = float(GRID[len(GRID) - 1 - int(np.argmin(total[::-1]))])
    return out


def score_fold(train: pd.DataFrame, test: pd.DataFrame, cfg: dict, models: dict | None = None
               ) -> pd.DataFrame:
    rows = usable(test)
    rows = rows[rows["crop"].map(lambda c: costs.advises(cfg, c))]
    rise = (rows["target_rise"] == 1).to_numpy()
    out = []
    candidates = {"always sell": None, "always hold": None, **(models or MODELS)}
    for name, proba in candidates.items():
        if proba is None:
            p, thr = np.full(len(rows), 1.0 if name == "always hold" else 0.0), None
        else:
            p, thr = proba(train, rows), choose_thresholds(train, proba, cfg)
        for scenario in costs.SCENARIOS:
            t = 0.5 if thr is None else thr[scenario]
            hold = p >= t if proba is not None else p >= 1.0
            rate = rates(rows, cfg, scenario)
            out.append(pd.DataFrame({
                "model": name, "scenario": scenario, "crop": rows["crop"].to_numpy(),
                "hold": hold, "rise": rise, "p": p if proba is not None else np.nan,
                "threshold": np.nan if thr is None else t,
                "cost": row_costs(rows, hold, cfg, scenario),
                "net_gain": np.where(hold, costs.net_gain(
                    rows["lag_1"], rows["target_price"], rate, cfg["bag_kg"]), 0.0),
                "hold_cost": costs.holding_cost(rows["lag_1"], rate, cfg["bag_kg"]),
                "missed_cost": np.where(rise, np.maximum(0.0, costs.net_gain(
                    rows["lag_1"], rows["target_price"], rate, cfg["bag_kg"])), np.nan)}))
    return pd.concat(out, ignore_index=True)


def summarise(scores: pd.DataFrame, by: list[str]) -> pd.DataFrame:
    def one(g: pd.DataFrame) -> pd.Series:
        hold, rise = g["hold"], g["rise"]
        has_p = g["p"].notna().all()
        auc = roc_auc_score(rise, g["p"]) if has_p and rise.nunique() == 2 else np.nan
        brier = float(np.mean((g["p"] - rise) ** 2)) if has_p else np.nan
        return pd.Series({
            "n": len(g), "holds": hold.mean(), "false holds": int((hold & ~rise).sum()),
            "missed rises": int((~hold & rise).sum()), "cost/bag": g["cost"].mean(),
            "net gain/bag": g["net_gain"].mean(), "avg threshold": g["threshold"].mean(),
            "AUC": auc, "Brier": brier}, dtype=object)
    return scores.groupby(by, sort=False)[list(scores.columns)].apply(one).reset_index()


def unit_costs(scores: pd.DataFrame) -> pd.DataFrame:
    """Average price of each kind of mistake, per crop and scenario."""
    base = scores[scores["model"] == "always sell"]
    keys = ["scenario", "crop"]
    out = pd.DataFrame({"false hold": base[~base["rise"]].groupby(keys)["hold_cost"].mean(),
                        "missed rise": base.groupby(keys)["missed_cost"].mean()})
    out["missed / false hold"] = out["missed rise"] / out["false hold"]
    return out.reset_index()


CALIBRATION_BINS = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 1.0]


def calibration_table(scores: pd.DataFrame) -> pd.DataFrame:
    """Per model and band of predicted chance: rows, mean predicted chance, share that rose.

    Well calibrated means the last two columns are close. The chance does not depend on the
    cost scenario, so one scenario's rows are used.
    """
    s = scores[scores["p"].notna() & (scores["scenario"] == scores["scenario"].iloc[0])]
    labels = [f"{a:.1f}-{b:.1f}" for a, b in pairwise(CALIBRATION_BINS)]
    band = pd.cut(s["p"], CALIBRATION_BINS, labels=labels, include_lowest=True)
    g = s.groupby([s["model"], band], sort=False, observed=True)
    out = pd.DataFrame({"n": g.size(), "mean predicted": g["p"].mean(),
                        "share that rose": g["rise"].mean()}).reset_index()
    out = out.rename(columns={"p": "predicted chance"})
    out["predicted chance"] = out["predicted chance"].astype(str)
    order = {m: i for i, m in enumerate(dict.fromkeys(s["model"]))}
    return out.sort_values(["model", "predicted chance"], key=lambda c: (
        c.map(order) if c.name == "model" else c)).reset_index(drop=True)


def render(scores: pd.DataFrame, cfg: dict) -> str:
    n = int((scores["model"] == "always sell").groupby(scores["scenario"]).sum().iloc[0])
    order = ["always sell", "always hold", *MODELS]
    out = ["# Rise warning: cost comparison", "",
           "Generated by `python -m pricewise.warning`. Walk-forward folds only; the holdout has",
           f"not been scored. {n:,} decisions (maize, local rice, yam; cassava gets no hold",
           "advice). Costs are GHS per 100-kg bag per decision, from DRAFT assumptions in",
           "`configs/costs.yaml` (D-15): `low` and `high` are two plausible sets, not quotes.",
           "`net gain/bag` is the money result of following the advice versus always selling;",
           "prices are nominal, so later years weigh more. Thresholds were chosen inside each",
           "training window, never on the test rows.", ""]
    for scenario in costs.SCENARIOS:
        s = scores[scores["scenario"] == scenario]
        t = summarise(s, ["model"]).set_index("model").loc[order].reset_index()
        out += [f"## Overall, {scenario} cost scenario", "", *ev._table(t)]
    for scenario in costs.SCENARIOS:
        s = scores[scores["scenario"] == scenario]
        piv = s.pivot_table(index="model", columns="fold", values="cost", aggfunc="mean")
        out += [f"## Cost per bag by fold, {scenario} scenario", "",
                *ev._table(piv.loc[order].reset_index())]
    for scenario in costs.SCENARIOS:
        s = scores[scores["scenario"] == scenario]
        piv = s.pivot_table(index="model", columns="crop", values="net_gain", aggfunc="mean")
        out += [f"## Net gain per bag by crop, {scenario} scenario", "",
                *ev._table(piv.loc[order].reset_index())]
    out += ["## What each mistake costs on average", "",
            "Mean holding cost on months with no rise (false hold) against mean net gain given up",
            "on months with a rise (missed rise).", "", *ev._table(unit_costs(scores))]
    base = scores.loc[(scores["model"] == "always sell")
                      & (scores["scenario"] == scores["scenario"].iloc[0]), "rise"].mean()
    out += ["## Are the chances honest? (calibration)", "",
            "`Brier` in the tables above is the mean squared gap between the predicted chance and",
            "what happened (1 = rose, 0 = did not); lower is better. For reference, always",
            f"guessing the test rows' own rise share ({base:.3f}) would score {base * (1 - base):.3f}",
            "(it uses the answers, so no model could do this). Below, test rows are grouped by",
            "predicted chance: in a well calibrated model `mean predicted` is close to",
            "`share that rose`.", "", *ev._table(calibration_table(scores))]
    return "\n".join(out) + "\n"


def main() -> None:
    cfg = costs.load()
    f = pd.read_csv(ROOT / "data" / "processed" / "features.csv",
                    parse_dates=["target_month", "origin_month"])
    scores = []
    for fold in splits.walk_forward(f, splits.load_config()):
        s = score_fold(fold.train, fold.test, cfg)
        s["fold"] = f"{fold.test_start:%Y}-{fold.test_end:%y}"
        scores.append(s)
        print(f"fold {fold.number} done", flush=True)
    text = render(pd.concat(scores, ignore_index=True), cfg)
    (ROOT / "reports" / "warning.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
