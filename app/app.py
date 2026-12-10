"""PriceWise Ghana: sell-or-hold advice for one bag, next month's price and its likely range.

Mobile-first: one crop/market choice, one verdict card, money in GHS per bag.
Model detail stays in the expanders for analysts and the defence panel.
"""

import os
import sys
from pathlib import Path

# Small cloud containers report the host's cores; uncapped OpenMP threads then thrash the CPU
# quota and Streamlit Cloud throttles the app. Must be set before lightgbm/sklearn load.
os.environ.setdefault("OMP_NUM_THREADS", "1")

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pricewise import clean, costs, download, monitoring, predict
from pricewise import features as ft

st.set_page_config(page_title="PriceWise Ghana", page_icon="🌽", layout="centered")

st.markdown(
    """
<style>
.block-container {padding-top: 1.5rem; max-width: 720px;}
.verdict {border-radius: 16px; padding: 1.1rem 1.2rem; margin: .4rem 0 1rem;}
.verdict h2 {margin: 0 0 .25rem; font-size: 2rem; line-height: 1.1;}
.verdict p {margin: 0; font-size: 1.05rem;}
.v-hold {background: #e6f4ea; color: #0d3b1e; border: 2px solid #1e8e3e;}
.v-sell {background: #e8f0fe; color: #0b2a5b; border: 2px solid #1a56c4;}
.v-mixed {background: #fef7e0; color: #4a3200; border: 2px solid #c98a00;}
.v-none {background: #f1f3f4; color: #202124; border: 2px solid #80868b;}
.small {font-size: .85rem; opacity: .8;}
</style>
""",
    unsafe_allow_html=True,
)

DATA = ROOT / "data" / "processed"


@st.cache_resource(show_spinner="Preparing this month's advice (first visit takes ~1 minute)...")
def load():
    if not (DATA / "features.csv").exists():  # fresh deploy: rebuild from the public WFP file
        download.main()
        clean.main()
        ft.main()
    panel = pd.read_csv(DATA / "panel.csv", parse_dates=["month"])
    features = pd.read_csv(DATA / "features.csv", parse_dates=["target_month", "origin_month"])
    cfg = costs.load()
    fitted = predict.fit(features, cfg)
    return panel, predict.advise(fitted, predict.next_month_rows(panel)), fitted


panel, table, fitted = load()
bag = fitted.cfg["bag_kg"]

st.title("🌽 PriceWise Ghana")
st.caption("Should you sell your bag now, or hold it for a month?")

crops = sorted(table["crop"].unique())
crop = st.segmented_control("Crop", crops, default="maize" if "maize" in crops else crops[0],
                            format_func=str.title) or "maize"
markets = sorted(table.loc[table["crop"] == crop, "market"])
market = st.selectbox("Market", markets)
row = table[(table["crop"] == crop) & (table["market"] == market)].iloc[0]
now, nxt = row["month_now"], row["month_next"]

# --- Verdict -------------------------------------------------------------------------------
low, high = row["advice_low"], row["advice_high"]
if low == "no hold advice":
    cls, head = "v-none", "No hold advice"
    body = ("Fresh cassava spoils within 2–3 days unless cured, so holding it for a month "
            "is not realistic.")
elif low == high:
    cls = "v-hold" if low == "hold" else "v-sell"
    head = "HOLD for a month" if low == "hold" else "SELL now"
    body = (f"A price rise is likely enough to beat the cost of storing your {bag}-kg bag."
            if low == "hold" else
            f"A rise is not likely enough to pay for storing your {bag}-kg bag for a month.")
else:
    cls, head = "v-mixed", "It depends on your storage costs"
    body = (f"{low.title()} if storing is cheap for you "
            f"(~{row['hold_cost_low']:,.0f} GHS/month); "
            f"{high.title()} if it is expensive (~{row['hold_cost_high']:,.0f} GHS/month).")

st.markdown(
    f'<div class="verdict {cls}"><h2>{head}</h2><p>{body}</p>'
    f'<p class="small">{crop.title()} · {market} · advice for {nxt:%B %Y}</p></div>',
    unsafe_allow_html=True,
)

# --- Money per bag ---------------------------------------------------------------------------
a, b = st.columns(2)
a.metric(f"Your bag is worth now ({now:%b})", f"{row['price_now'] * bag:,.0f} GHS")
change = row["forecast_change"]
b.metric(
    f"Expected in {nxt:%b}",
    f"{row['forecast'] * bag:,.0f} GHS",
    None if abs(change) < 0.005 else f"{change:+.1%}",
)
st.markdown(
    f"Likely between **{row['forecast_low'] * bag:,.0f}** and "
    f"**{row['forecast_high'] * bag:,.0f} GHS** (8 times in 10). "
    f"Chance of a jump of more than 10%: **{row['p_rise']:.0%}**."
)
if low != "no hold advice":
    st.markdown(
        f"Storing for a month costs about **{row['hold_cost_low']:,.0f}–"
        f"{row['hold_cost_high']:,.0f} GHS** (storage, spoilage, waiting for cash), "
        "whether or not prices rise."
    )

    with st.expander("Use my own storage costs"):
        st.caption("Change these to match your own store, spoilage and borrowing costs.")
        s_pct = st.slider("Storage per month (%)", 0.0, 5.0, 1.0, 0.5) / 100.0
        sp_pct = st.slider("Spoilage per month (%)", 0.0, 15.0, 3.0, 0.5) / 100.0
        c_pct = st.slider("Cost of waiting for cash per month (%)", 0.0, 6.0, 1.5, 0.5) / 100.0
        custom = monitoring.custom_cost_advice(
            float(row["price_now"]), float(row["p_rise"]), s_pct, sp_pct, c_pct, bag
        )
        st.markdown(
            f"Your cost to store one bag: **{custom['hold_cost_ghs']:,.0f} GHS/month** "
            f"({custom['total_monthly_rate']:.1%}). Holding pays off if the chance of a rise "
            f"is above **{custom['breakeven_p']:.0%}**; it is **{row['p_rise']:.0%}**, so: "
            f"**{'HOLD' if custom['advice'] == 'hold' else 'SELL'}**."
        )

st.subheader("Why")
for reason in str(row["reasons"]).split(" | "):
    st.markdown(f"- {reason}")

history = panel[(panel["crop"] == crop) & (panel["market"] == market)].set_index("month")
st.subheader(f"Price of a {bag}-kg bag, last 2 years")
st.line_chart((history["price_ghs_kg"] * bag).tail(24).rename("GHS per bag"), height=220)

st.caption(
    "Based on WFP wholesale market prices up to "
    f"{now:%B %Y}. A decision aid, not financial advice. Farm-gate prices are usually lower."
)

# --- Detail for analysts ---------------------------------------------------------------------
with st.expander("How reliable is this?"):
    st.markdown(
        "- **Walk-forward performance (`reports/benchmarks.md`):** Calibrated LightGBM earned "
        "+1.82 GHS/bag (95% CI [0.40, 3.51]) under low costs and +1.50 [0.09, 3.15] under high "
        "costs, beating `always sell` in 5/5 folds.\n"
        "- **Sealed holdout (`reports/holdout.md`, Aug 2022–Jul 2023):** Under Ghana's 2022–2023 "
        "inflation shock and suspect 2023 aggregate prices (D-7), warning AUC fell to 0.523 "
        "(+0.16 low / -1.06 high GHS/bag). Treat signals cautiously during macro shocks.\n"
        "- **80% conformal range (`reports/intervals.md`):** Achieved 80.2% coverage on CV and "
        "84% on maize/yam in the holdout (lower on cassava/rice due to D-7 anomalies).\n"
        "- **Geographic fairness (`reports/fairness.md`):** Only 3 of 22 Northern markets "
        "(Tamale, Bolga, Wa) met the 10-year filter; Northern markets had lower recall (12% vs 21%).\n"
        "- **Wholesale vs farm-gate:** Prices are wholesale market prices; yam relies on an "
        "estimated kg-per-tuber factor (D-6).\n"
        f"- **Hold thresholds:** {fitted.thresholds['low']:.0%} (low cost) / "
        f"{fitted.thresholds['high']:.0%} (high cost) chance of a >10% rise."
    )
with st.expander("All markets (GHS/kg)"):
    show = table[[
        "crop", "market", "price_now", "forecast", "forecast_low",
        "forecast_high", "p_rise", "advice_low", "advice_high",
    ]]
    st.dataframe(show.round(2), hide_index=True)
