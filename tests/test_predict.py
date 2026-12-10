import numpy as np
import pandas as pd

from pricewise import costs, predict, splits


def _panel(end_a="2023-07-01"):
    rng = np.random.default_rng(2)
    out = []
    for market, end in [("A", end_a), ("B", end_a), ("C", "2022-12-01")]:
        months = pd.date_range("2013-01-01", end, freq="MS")
        price = 5 * np.exp(np.cumsum(rng.normal(0.01, 0.08, len(months))))
        out.append(pd.DataFrame({"crop": "maize", "market": market, "region": "R",
                                 "month": months, "price_ghs_kg": price,
                                 "source_method": "market_price", "kg_factor_assumed": False}))
    return pd.concat(out, ignore_index=True)


def test_next_month_rows_use_only_the_latest_series_and_known_prices():
    panel = _panel()
    rows = predict.next_month_rows(panel)
    assert sorted(rows["market"]) == ["A", "B"]          # series C stopped earlier: left out
    assert (rows["target_month"] == pd.Timestamp("2023-08-01")).all()
    assert rows["target_price"].isna().all()
    for market, r in rows.set_index("market").iterrows():
        last = panel[(panel["market"] == market)].sort_values("month")["price_ghs_kg"]
        assert np.isclose(r["lag_1"], last.iloc[-1]) and np.isclose(r["lag_2"], last.iloc[-2])


def test_advice_fits_before_holdout_and_has_expected_fields():
    panel = _panel()
    from pricewise import features as ft
    feats = ft.build_features(panel)
    cfg = costs.load()
    fitted = predict.fit(feats, cfg)
    assert fitted.train["target_month"].max() < splits.load_config().holdout_start
    out = predict.advise(fitted, predict.next_month_rows(panel))
    assert len(out) == 2 and out["p_rise"].between(0, 1).all()
    assert out["forecast"].gt(0).all() and out["advice_low"].isin(["hold", "sell"]).all()
    assert (out["hold_cost_high"] >= out["hold_cost_low"]).all()
    assert ((out["forecast_low"] < out["forecast"]) & (out["forecast"] < out["forecast_high"])).all()
    assert out["reasons"].str.len().gt(10).all()
