"""Plain-English "why" for each advice row, written OFFLINE and checked against the numbers.

An LLM only re-words numbers the model already produced; it never decides anything. Every
text is checked by `validate` (each number must be one the app shows for that row, and the
verdict must match), and anything that fails falls back to the deterministic `template`.
Nothing here runs at request time: the API only reads `api/explanations.json`.

    python -m api.explain          (needs data/processed/*.csv and Anthropic credentials)
"""

from __future__ import annotations

import json
import math
import re
from pathlib import Path

OUT = Path(__file__).with_name("explanations.json")
MODEL = "claude-opus-5-5"
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December"]

NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?%?")
# Spelled-out amounts would slip past the digit check, so they are rejected outright.
WORD_NUMBER = re.compile(r"\b(?:percent|hundred|thousand|million|twenty|thirty|forty|fifty|"
                         r"sixty|seventy|eighty|ninety)\b", re.IGNORECASE)

SYSTEM_PROMPT = """You explain market price advice to smallholder farmers in Ghana.

You get the facts for one crop in one market as JSON. Write 40 to 70 words (never more than 80) in plain, everyday
English that a farmer with basic schooling understands: say what to do (the verdict) and WHY,
using the reasons given.

Rules:
- Write numbers as digits. Use ONLY numbers that appear in the facts, exactly as given there
  (money as whole GHS per bag, percentages as given). Never calculate a new number.
- Give no advice beyond the verdict. For "none", say the crop does not keep long enough to store.
- For "hold": the likely price next month may be about the same as now. Say there is a real
  chance of a big jump, that holding at such a chance paid off on average in past seasons, but most
  months the price stays about the same, so hold only if storing is cheap and safe.
- Be honest that next month's price is a forecast and can turn out different.
- If data_warning is true, say briefly that recent prices for this crop may be unreliable.
- No jargon: never say volatility, conformal, probability, model, threshold, interval,
  percentile or forecast range. Say "chance", "likely", "prices jump around".
- Set "verdict" to exactly the verdict in the facts."""

SCHEMA = {
    "type": "object",
    "properties": {"explanation": {"type": "string"},
                   "verdict": {"type": "string", "enum": ["hold", "sell", "depends", "none"]}},
    "required": ["explanation", "verdict"], "additionalProperties": False,
}


def verdict_of(row: dict) -> str:
    """Same rule as the web app's verdictOf: any 'none' -> none; agree -> that; else depends."""
    lo, hi = row["verdict_low"], row["verdict_high"]
    if "none" in (lo, hi):
        return "none"
    return lo if lo == hi else "depends"


def _pct(x: float) -> set[float]:
    v = abs(x) * 100
    return {float(round(v)), float(math.floor(v + 0.5))}  # JS toFixed and Python can differ on .5


def _tokens(text: str) -> list[tuple[float, bool]]:
    return [(float(t.rstrip("%").replace(",", "")), t.endswith("%")) for t in NUMBER.findall(text)]


def allowed(row: dict) -> tuple[set[float], set[float]]:
    """(plain numbers, percentages) the app displays for this row."""
    plain: set[float] = {10.0}  # "chance of >10% rise" is on every card
    pcts: set[float] = {10.0}
    for k in ("price_now", "forecast", "range_low", "range_high", "net_gain_low", "net_gain_high"):
        if row.get(k) is not None:
            plain.add(float(abs(round(row[k]))))
    for k in ("p_rise", "change"):
        if row.get(k) is not None:
            pcts |= _pct(row[k])
    for reason in row.get("reasons", []):
        for v, is_pct in _tokens(reason):
            (pcts if is_pct else plain).add(v)
    for k in ("data_as_of", "advice_for"):
        if row.get(k):
            y, m = row[k].split("-")
            plain |= {float(y), float(m)}
    if row.get("bag_kg"):
        plain.add(float(row["bag_kg"]))
    return plain, pcts


MAX_WORDS = 90


def validate(text: str, row: dict, verdict: str) -> bool:
    """True iff the verdict matches the row and every number in `text` is one the app shows."""
    if not text or not text.strip() or verdict != verdict_of(row) or WORD_NUMBER.search(text):
        return False
    if len(text.split()) > MAX_WORDS:  # a farmer reads this on a phone; long texts get the template
        return False
    plain, pcts = allowed(row)
    return all(v in (pcts if is_pct else plain) for v, is_pct in _tokens(text))


def _ghs(n: float) -> str:
    return f"GHS {abs(round(n)):,}"


def _simple_reason(reason: str, crop_label: str) -> str | None:
    """Re-word one model reason in everyday words, keeping its numbers exactly."""
    r = reason.strip()
    if m := re.fullmatch(r"Price (fell|rose) (\d+)% last month", r):
        return f"The price {m[1]} {m[2]}% last month."
    if r == "Price was unchanged last month":
        return "The price did not change last month."
    if m := re.fullmatch(r"Current price is (\d+)% (below|above) its 6-month average", r):
        return f"Today's price is {m[1]}% {m[2]} its usual level over the last 6 months."
    if m := re.fullmatch(r"Historically, .+ rose >10% in (\d+)% of (\w+)", r):
        return f"In past years, {crop_label.lower()} rose by more than 10% in {m[1]}% of {m[2]}."
    if r.startswith("Recent 6-month volatility is high"):
        return "Prices here have been jumping up and down a lot lately."
    if r.startswith("Recent 6-month volatility"):
        return "Prices here have moved up and down a little lately."
    return None


def template(row: dict, crop_label: str) -> str:
    """Deterministic plain-English fallback built only from the row's own numbers."""
    v = verdict_of(row)
    reasons = [s for r in row.get("reasons", []) if (s := _simple_reason(r, crop_label))]
    # Prefer a concrete reason (price moves) over the generic "prices jump around" one.
    reasons.sort(key=lambda s: s.startswith("Prices here"))
    chance = "" if row.get("p_rise") is None else f" ({round(row['p_rise'] * 100)}% chance of a rise above 10%)"
    first = {
        "sell": "Sell now. A big price rise next month is not likely enough to pay for storing it.",
        # The rise warning and the flat price forecast can both be right: a big jump is a minority
        # outcome that has paid off on average (walk-forward folds), so say both honestly.
        "hold": f"Holding may pay. There is a real chance of a big price jump next month{chance}. "
                "In past seasons, holding when this chance was high paid off on average, but most "
                "months the price stays about the same, so hold only if storing is cheap and safe for you.",
        "depends": "It depends on your storage costs. Hold only if storing a bag costs you little.",
        "none": f"{crop_label} does not keep long enough to store for a month, so there is no "
                "advice to hold. Sell when the price suits you.",
    }[v]
    parts = [first]
    if reasons and v not in ("none", "hold"):  # the hold opening already gives the why; keep it short
        parts.append(reasons[0])
    if row.get("price_now") is not None:
        parts.append(f"A bag sells for about {_ghs(row['price_now'])} now.")
    if row.get("forecast") is not None:
        parts.append(f"Next month it is likely to be about {_ghs(row['forecast'])}, "
                     "but prices can turn out different.")
    return " ".join(parts)


def facts(payload: dict, row: dict) -> dict:
    """What the validator and the LLM see for one row: the advice row plus the dates and bag size."""
    return {**row, "data_as_of": payload["data_as_of"], "advice_for": payload["advice_for"],
            "bag_kg": payload["bag_kg"]}


def _llm_facts(f: dict, crop_label: str) -> dict:
    """Only the displayed numbers, in the form the app shows them (no raw fractions to re-round)."""
    def money(k):
        return None if f.get(k) is None else round(f[k])
    def month(ym):
        y, m = ym.split("-")
        return f"{MONTHS[int(m) - 1]} {y}"
    return {
        "crop": crop_label, "market": f["market"], "verdict": verdict_of(f),
        "bag_kg": f["bag_kg"], "prices_as_of": month(f["data_as_of"]),
        "advice_for": month(f["advice_for"]),
        "price_now_ghs_per_bag": money("price_now"), "likely_price_next_month_ghs": money("forecast"),
        "likely_low_ghs": money("range_low"), "likely_high_ghs": money("range_high"),
        "chance_of_rise_above_10_percent": None if f.get("p_rise") is None
        else f"{round(f['p_rise'] * 100)}%",
        "holding_one_bag_vs_selling_ghs": None if f.get("net_gain_low") is None else {
            "low_costs": money("net_gain_low"), "high_costs": money("net_gain_high"),
            "note": "negative means holding loses money compared with selling now"},
        "reasons": f.get("reasons", []), "data_warning": bool(f.get("data_warning")),
    }


def _ask(client, f: dict, crop_label: str) -> tuple[str, str] | None:
    import anthropic

    try:
        resp = client.beta.messages.create(
            model=MODEL,
            max_tokens=4000,
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            cache_control={"type": "ephemeral"},
            output_config={"effort": "low", "format": {"type": "json_schema", "schema": SCHEMA}},
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": json.dumps(_llm_facts(f, crop_label), sort_keys=True)}],
        )
    except anthropic.RateLimitError as e:
        print(f"  rate limited: {e}")
        return None
    except anthropic.APIStatusError as e:
        print(f"  API error {e.status_code}: {e}")
        return None
    except anthropic.APIConnectionError as e:
        print(f"  connection error: {e}")
        return None
    if resp.stop_reason == "refusal":
        return None
    out = json.loads(next(b.text for b in resp.content if b.type == "text"))
    return out["explanation"].strip(), out["verdict"]


def generate(payload: dict, stats: dict | None = None) -> dict[str, dict]:
    """LLM text per advice row, validated; template when the call fails, refuses or invents.

    `stats["rejected"]` (if given) counts LLM texts that failed `validate`."""
    import anthropic

    client = anthropic.Anthropic()  # credentials from env or `ant auth login`; never hard-coded
    labels = {c["id"]: c["label"] for c in payload["crops"]}
    out, rejected = {}, 0
    for row in payload["advice"]:
        f, label = facts(payload, row), labels.get(row["crop"], row["crop"].title())
        entry = None
        for _ in range(2):  # one retry if the text fails validation
            got = _ask(client, f, label)
            if got is None:
                break
            if validate(got[0], f, got[1]):
                entry = {"text": got[0], "verdict": got[1], "source": "llm"}
                break
            rejected += 1
            print(f"  rejected {row['crop']}|{row['market']}: {got}")
        out[f"{row['crop']}|{row['market']}"] = entry or {
            "text": template(f, label), "verdict": verdict_of(f), "source": "template"}
    if stats is not None:
        stats["rejected"] = rejected
    return dict(sorted(out.items()))


def load() -> dict[str, dict]:
    return json.loads(OUT.read_text()) if OUT.exists() else {}


def main() -> None:
    from api import payload as pl

    stats: dict = {}
    result = generate(pl.build(*pl.load_data()), stats)
    OUT.write_text(json.dumps(result, indent=1, sort_keys=True, ensure_ascii=False) + "\n")
    n_llm = sum(e["source"] == "llm" for e in result.values())
    print(f"wrote {OUT.name}: {n_llm} llm / {len(result) - n_llm} template / {stats['rejected']} rejected")


if __name__ == "__main__":
    main()
