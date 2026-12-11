"""Explanation checks (no data, no API key, no network)."""

from api import explain, payload

ROW = {
    "crop": "maize", "market": "Accra", "price_now": 556, "forecast": 555, "range_low": 460,
    "range_high": 670, "change": -0.0004, "p_rise": 0.175, "verdict_low": "sell",
    "verdict_high": "sell", "net_gain_low": -24, "net_gain_high": -45,
    "reasons": ["Historically, maize rose >10% in 15% of Augusts", "Price was unchanged last month"],
    "data_as_of": "2023-07", "advice_for": "2023-08", "bag_kg": 100,
}


def test_validate_accepts_displayed_numbers():
    text = ("Sell now. A bag is about GHS 556 now and likely GHS 555 in August 2023. Holding "
            "would lose about GHS 24 to 45. There is an 18% chance of a rise above 10%; in past "
            "years maize rose in 15% of Augusts.")
    assert explain.validate(text, ROW, "sell")


def test_validate_rejects_invented_number_and_wrong_verdict():
    assert not explain.validate("Sell now. A bag is about GHS 600 now.", ROW, "sell")
    assert not explain.validate("Sell now. Prices may rise 25%.", ROW, "sell")
    assert not explain.validate("Sell now. Prices may rise twenty percent.", ROW, "sell")
    assert not explain.validate("Hold. A bag is about GHS 556 now.", ROW, "hold")
    assert explain.verdict_of({**ROW, "verdict_high": "hold"}) == "depends"
    assert explain.verdict_of({**ROW, "verdict_low": "none"}) == "none"


def test_template_passes_validate_for_every_verdict():
    for lo, hi in [("sell", "sell"), ("hold", "hold"), ("sell", "hold"), ("none", "none")]:
        row = {**ROW, "verdict_low": lo, "verdict_high": hi}
        text = explain.template(row, "Maize")
        assert explain.validate(text, row, explain.verdict_of(row)), text


def test_payload_falls_back_when_saved_text_fails_validation():
    advice = {k: v for k, v in ROW.items() if k not in ("data_as_of", "advice_for", "bag_kg")}
    out = {"data_as_of": "2023-07", "advice_for": "2023-08", "bag_kg": 100,
           "crops": [{"id": "maize", "label": "Maize"}], "advice": [dict(advice), dict(advice)]}
    out["advice"][1]["market"] = "Tema"
    good = "Sell now. A bag is about GHS 556 now and likely GHS 555 next month."
    saved = {"maize|Accra": {"text": "Sell now; expect GHS 700.", "verdict": "sell", "source": "llm"},
             "maize|Tema": {"text": good, "verdict": "sell", "source": "llm"}}
    payload.add_explanations(out, saved)
    accra, tema = out["advice"]
    assert accra["explanation_source"] == "template" and "700" not in accra["explanation"]
    assert tema["explanation_source"] == "llm" and tema["explanation"] == good


def test_validate_rejects_overlong_text():
    row = {"verdict_low": "sell", "verdict_high": "sell", "reasons": []}
    assert not explain.validate("Sell now. " * 60, row, "sell")


def test_reliability_note_only_for_northern_regions():
    assert payload.reliability_note("Northern") and payload.reliability_note("UPPER EAST")
    assert payload.reliability_note("Ashanti") is None
