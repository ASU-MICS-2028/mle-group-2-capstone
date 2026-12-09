"""FINAL EVALUATION: score the frozen models once on the sealed holdout (Aug 2022 - Jul 2023).

Run only after the team has agreed the final models (D-20) and the cost assumptions (D-15):

    python -m pricewise.holdout --confirm-frozen      (or: make holdout)

It refuses to run without that flag and refuses to overwrite reports/holdout.md, because the
holdout is scored once. Every model is trained on all development rows (target months before the
holdout); thresholds and range widths are chosen inside those rows only. The chosen model is
reported next to the baselines whatever the result, and no model is switched afterwards (D-20).
"""

from __future__ import annotations

import argparse
import platform
from functools import partial
from importlib.metadata import version
from pathlib import Path

import pandas as pd

from pricewise import costs, intervals, splits, warning
from pricewise import evaluate as ev
from pricewise import train as tr
from pricewise.models import boosting

ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "reports" / "holdout.md"

# Frozen choices (D-20). Changing these after the holdout has been scored is not allowed.
FORECASTERS = {
    "seasonal naive": ev.MODELS["seasonal naive"],
    "last value (reference)": ev.MODELS["last value (reference)"],
    "lightgbm (change)": partial(boosting.fit_predict, target="change"),
}
WARNING_MODELS = {"lightgbm": warning.MODELS["lightgbm"]}
RANGE_MODELS = {"lightgbm (change)": intervals.FORECASTERS["lightgbm (change)"]}


def evaluate(features: pd.DataFrame, split_cfg: splits.SplitConfig, cost_cfg: dict) -> dict:
    train, test = splits.holdout_split(features, split_cfg)
    return {
        "forecast": tr.score_fold(train, test, FORECASTERS),
        "warning": warning.score_fold(train, test, cost_cfg, WARNING_MODELS),
        "range": intervals.score_fold(train, test, RANGE_MODELS),
        "train_rows": len(train), "test_rows": len(test),
    }


def render(res: dict, split_cfg: splits.SplitConfig) -> str:
    f, w, r = res["forecast"], res["warning"], res["range"]
    order = list(dict.fromkeys(f["model"]))
    out = ["# Final holdout evaluation", "",
           "Generated once by `python -m pricewise.holdout --confirm-frozen`. Holdout: target months",
           f"{split_cfg.holdout_start:%b %Y} - {split_cfg.holdout_end:%b %Y}. Models frozen in D-20;",
           f"trained on {res['train_rows']:,} development rows; {res['test_rows']:,} holdout rows.",
           "This is the only unbiased result in the project; the fold results chose the models.",
           "Open data caveat: some 2023 aggregate prices look wrong (D-7, team vote pending).",
           f"Run with Python {platform.python_version()}, scikit-learn {version('scikit-learn')},",
           f"LightGBM {version('lightgbm')}, pandas {version('pandas')}, numpy {version('numpy')}.",
           "The project pins Python 3.11; other versions can shift tree-model results slightly.", "",
           "## Price forecast", "", f"Errors in GHS per kg on {len(f) // len(order):,} rows.", "",
           *ev._table(ev.summarise(f, ["model"]).set_index("model").loc[order].reset_index()),
           "## Price forecast, MAE by crop", "",
           *ev._table(f.pivot_table(index="model", columns="crop", values="abs_err",
                                    aggfunc="mean").loc[order].reset_index())]
    w_order = list(dict.fromkeys(w["model"]))
    for scenario in costs.SCENARIOS:
        s = w[w["scenario"] == scenario]
        t = warning.summarise(s, ["model"]).set_index("model").loc[w_order].reset_index()
        piv = s.pivot_table(index="model", columns="crop", values="net_gain", aggfunc="mean")
        out += [f"## Sell-or-hold warning, {scenario} cost scenario", "",
                "GHS per 100-kg bag (D-15 assumptions); cassava gets no hold advice (D-16).", "",
                *ev._table(t), f"Net gain per bag by crop, {scenario} scenario:", "",
                *ev._table(piv.loc[w_order].reset_index())]
    out += ["## Calibration of the warning's chances", "",
            *ev._table(warning.calibration_table(w))]
    for level in sorted(r["level"].unique()):
        s = r[r["level"] == level]
        out += [f"## {level:.0%} price ranges (D-19)", "",
                *ev._table(intervals.summarise(s, ["model"])),
                *ev._table(intervals.summarise(s, ["model", "crop"]))]
    return "\n".join(out) + "\n"


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--confirm-frozen", action="store_true",
                    help="confirm the team agreed D-15 and D-20 and nothing will change after")
    args = ap.parse_args(argv)
    if not args.confirm_frozen:
        raise SystemExit("Refusing: the holdout is scored once. Re-run with --confirm-frozen "
                         "after the team has agreed D-15 and D-20.")
    if REPORT.exists():
        raise SystemExit(f"Refusing: {REPORT.relative_to(ROOT)} exists, so the holdout has "
                         "already been scored. Do not re-run it.")
    features = pd.read_csv(ROOT / "data" / "processed" / "features.csv",
                           parse_dates=["target_month", "origin_month"])
    split_cfg = splits.load_config()
    text = render(evaluate(features, split_cfg, costs.load()), split_cfg)
    REPORT.write_text(text)
    print(text)


if __name__ == "__main__":
    main()
