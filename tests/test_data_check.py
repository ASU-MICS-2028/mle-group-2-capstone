import pandas as pd
import pytest

from pricewise import data_check


def _panel(prices, crop="maize", market="Kumasi", start="2010-01-01"):
    months = pd.date_range(start, periods=len(prices), freq="MS")
    return pd.DataFrame({"crop": crop, "market": market, "month": months,
                         "price_ghs_kg": prices})


def test_rise_share_counts_only_rises_above_ten_percent():
    # pairs: 100->111 (rise), 111->112 (no), 112->100 (no) => 1 of 3
    share, n = data_check.rise_share(_panel([100.0, 111.0, 112.0, 100.0]))
    assert n == 3 and share == pytest.approx(1 / 3)


def test_exactly_ten_percent_is_not_a_rise():
    share, _ = data_check.rise_share(_panel([100.0, 110.0]))
    assert share == 0.0


def test_gap_breaks_pairs():
    share, n = data_check.rise_share(_panel([100.0, None, 200.0]))
    assert n == 0 and pd.isna(share)


def test_july_january_ratio():
    # 7 months: Jan=100, Jul=130 => ratio 1.3
    r = data_check.july_jan_ratio(_panel([100.0, 1, 1, 1, 1, 1, 130.0]))
    assert r["n"] == 1 and r["mean"] == pytest.approx(1.3)


def test_status_never_matches_when_different():
    assert data_check._status(39038, 39037) == "MISMATCH"
    assert data_check._status(0.234, 0.23, 0.01) == "MATCH"
    assert data_check._status(1.0, None) == "NOT SUPPLIED"
