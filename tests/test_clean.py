import pandas as pd
import pytest

from pricewise import clean


def _raw(rows):
    cols = ["date", "admin1", "market", "commodity", "unit", "priceflag", "pricetype", "price"]
    return pd.DataFrame(rows, columns=cols)


def _row(date, commodity="Maize", unit="100 KG", price=100.0, flag="actual",
         ptype="Wholesale", market="Kumasi"):
    return [date, "ASHANTI", market, commodity, unit, flag, ptype, price]


def test_keeps_only_wholesale_staples_and_maps_source():
    raw = _raw([
        _row("2010-01-15"),
        _row("2010-01-15", ptype="Retail"),
        _row("2010-01-15", commodity="Millet"),
        _row("2010-02-15", flag="aggregate"),
    ])
    df = clean.select_wholesale_staples(raw)
    assert len(df) == 2
    assert set(df["source_method"]) == {"market_price", "wfp_aggregate"}
    assert (df["crop"] == "maize").all()


def test_unmapped_priceflag_fails_loudly():
    with pytest.raises(ValueError):
        clean.select_wholesale_staples(_raw([_row("2010-01-15", flag="weird")]))


def test_kg_conversion_and_unknown_unit():
    df = clean.select_wholesale_staples(_raw([_row("2010-01-15", unit="50 KG", price=25.0)]))
    out, log = clean.harmonise_units(df, kg_per_tuber=2.0)
    assert out["price_ghs_kg"].iloc[0] == pytest.approx(0.5)
    assert not out["kg_factor_assumed"].iloc[0]
    assert log["kg_per_unit"].iloc[0] == 50
    bad = clean.select_wholesale_staples(_raw([_row("2010-01-15", unit="1 Bag")]))
    with pytest.raises(ValueError):
        clean.harmonise_units(bad, kg_per_tuber=2.0)


def test_tuber_factor_estimated_and_flagged():
    # 2.50 GHS/tuber vs 1.25 GHS/kg (312.5 per 250 kg) in the same month => 2 kg per tuber.
    raw = _raw([
        _row("2019-12-15", "Yam", "100 Tubers", 250.0),
        _row("2019-12-15", "Yam", "250 KG", 312.5, flag="aggregate"),
    ])
    df = clean.select_wholesale_staples(raw)
    stats = clean.estimate_kg_per_tuber(df)
    assert stats["median"] == pytest.approx(2.0)
    out, log = clean.harmonise_units(df, stats["median"], stats)
    tub = out[out["unit"] == "100 Tubers"].iloc[0]
    assert tub["kg_factor_assumed"] and tub["kg_per_unit"] == pytest.approx(200.0)
    assert tub["price_ghs_kg"] == pytest.approx(1.25)
    assert "ESTIMATED" in log[log["unit"] == "100 Tubers"]["derivation"].iloc[0]


def test_duplicates_prefer_exact_kg_row_and_keep_dropped():
    raw = _raw([
        _row("2019-12-15", "Yam", "100 Tubers", 250.0),
        _row("2019-12-15", "Yam", "250 KG", 125.0, flag="aggregate"),
    ])
    df, _ = clean.harmonise_units(clean.select_wholesale_staples(raw), 1.25)
    kept, dropped = clean.resolve_duplicates(df)
    assert len(kept) == 1 and not kept["kg_factor_assumed"].iloc[0]
    assert len(dropped) == 1 and dropped["kg_factor_assumed"].iloc[0]


def test_panel_flags_gaps_never_fills_and_never_extends():
    raw = _raw([_row("2010-01-15", price=100), _row("2010-04-15", price=200)])
    df, _ = clean.harmonise_units(clean.select_wholesale_staples(raw), 1.0)
    panel = clean.build_panel(df)
    assert list(panel["month"].dt.strftime("%Y-%m")) == ["2010-01", "2010-02", "2010-03", "2010-04"]
    assert list(panel["is_gap"]) == [False, True, True, False]
    assert panel.loc[panel["is_gap"], "price_ghs_kg"].isna().all()


def test_series_selection_threshold():
    rows = [_row(f"2010-{m:02d}-15") for m in range(1, 7)]
    rows += [_row(f"2010-{m:02d}-15", market="Tamale") for m in range(1, 4)]
    df, _ = clean.harmonise_units(clean.select_wholesale_staples(_raw(rows)), 1.0)
    kept = clean.select_series(df, min_observed_months=6)
    assert set(kept["market"]) == {"Kumasi"}
