import numpy as np
import pandas as pd
import pytest

from pricewise import costs, holdout, intervals, splits, warning
from pricewise import features as ft


def _features():
    rng = np.random.default_rng(3)
    out = []
    for crop in ("maize", "yam"):
        for market in ("A", "B", "C"):
            months = pd.date_range("2010-01-01", "2023-07-01", freq="MS")
            price = 5 * np.exp(np.cumsum(rng.normal(0.01, 0.08, len(months))))
            out.append(pd.DataFrame({"crop": crop, "market": market, "region": "R",
                                     "month": months, "price_ghs_kg": price,
                                     "source_method": "market_price",
                                     "kg_factor_assumed": False}))
    return ft.build_features(pd.concat(out, ignore_index=True))


def test_refuses_without_confirmation(tmp_path, monkeypatch):
    monkeypatch.setattr(holdout, "REPORT", tmp_path / "holdout.md")
    with pytest.raises(SystemExit, match="--confirm-frozen"):
        holdout.main([])


def test_refuses_to_score_twice(tmp_path, monkeypatch):
    report = tmp_path / "holdout.md"
    report.write_text("already scored")
    monkeypatch.setattr(holdout, "REPORT", report)
    monkeypatch.setattr(holdout, "ROOT", tmp_path)
    with pytest.raises(SystemExit, match="already been scored"):
        holdout.main(["--confirm-frozen"])
    assert report.read_text() == "already scored"


def test_trains_before_holdout_and_scores_only_holdout_months(monkeypatch):
    cfg = splits.load_config()
    seen = []

    def spy(train, test):
        seen.append((train["target_month"].max(), test["target_month"].min(),
                     test["target_month"].max()))
        return test["lag_1"].astype(float)

    monkeypatch.setattr(holdout, "FORECASTERS", {"spy": spy})
    monkeypatch.setattr(holdout, "WARNING_MODELS", {"calendar": warning.MODELS["calendar rule"]})
    monkeypatch.setattr(holdout, "RANGE_MODELS", {"last value": intervals.last_value})
    res = holdout.evaluate(_features(), cfg, costs.load())
    train_max, test_min, test_max = seen[0]
    assert train_max < cfg.holdout_start <= test_min and test_max <= cfg.holdout_end
    assert len(res["forecast"]) > 0 and len(res["range"]) > 0
    text = holdout.render(res, cfg)
    assert "# Final holdout evaluation" in text and "spy" in text
