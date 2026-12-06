"""PriceWise Ghana: next month's price and a sell-or-hold signal. Run with `make app`."""

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pricewise import costs, predict

st.set_page_config(page_title="PriceWise Ghana", layout="wide")


@st.cache_resource(show_spinner="Fitting models (once)...")
def load():
    data = ROOT / "data" / "processed"
    panel = pd.read_csv(data / "panel.csv", parse_dates=["month"])
    features = pd.read_csv(data / "features.csv", parse_dates=["target_month", "origin_month"])
    cfg = costs.load()
    fitted = predict.fit(features, cfg)
    return panel, predict.advise(fitted, predict.next_month_rows(panel)), fitted


st.title("PriceWise Ghana")
st.caption("Next month's wholesale price and a sell-or-hold signal for maize, local rice, yam and "
           "cassava. A student project: a decision aid, not financial advice.")

if not (ROOT / "data" / "processed" / "features.csv").exists():
    st.error("Data not found. Run `make data` and `make features` first (see README).")
    st.stop()

panel, table, fitted = load()
crops = sorted(table["crop"].unique())
crop = st.sidebar.selectbox("Crop", crops, index=crops.index("maize"))
markets = sorted(table.loc[table["crop"] == crop, "market"])
market = st.sidebar.selectbox("Market", markets)
row = table[(table["crop"] == crop) & (table["market"] == market)].iloc[0]
st.sidebar.caption(f"Region: {row['region'].title()}")

now, nxt = row["month_now"], row["month_next"]
a, b, c = st.columns(3)
a.metric(f"Latest price ({now:%b %Y})", f"{row['price_now']:.2f} GHS/kg")
b.metric(f"Forecast for {nxt:%b %Y}", f"{row['forecast']:.2f} GHS/kg",
         f"{row['forecast_change']:+.1%}")
c.metric("Chance of a rise of more than 10%", f"{row['p_rise']:.0%}")

st.subheader(f"Should you hold one 100-kg bag of {crop} for a month?")
if row["advice_low"] == "no hold advice":
    st.info("No hold advice for fresh cassava: it usually spoils within days of harvest, so "
            "holding it for a month is not realistic. The price forecast above is still shown, but "
            "cassava prices in 2023 include suspect values (D-7), so treat it with extra care.")
else:
    low, high = row["advice_low"], row["advice_high"]
    if low == high:
        (st.success if low == "hold" else st.warning)(f"**{low.upper()}** under both cost cases.")
    else:
        st.warning(f"**It depends on your costs:** {low.upper()} if holding is cheap, "
                   f"{high.upper()} if it is dear.")
    st.write(f"The bag is worth about **{row['bag_value']:,.0f} GHS** now. Holding it for a month "
             f"is assumed to cost **{row['hold_cost_low']:,.0f} to {row['hold_cost_high']:,.0f} "
             "GHS** (storage, spoilage, interest), whether or not the price rises.")

history = panel[(panel["crop"] == crop) & (panel["market"] == market)].set_index("month")
st.subheader("Price history (GHS/kg)")
st.line_chart(history["price_ghs_kg"].tail(48))

with st.expander("How much to trust this"):
    st.markdown(
        "- **The forecast is no better than repeating this month's price** in our tests "
        "(`reports/models.md`). Use it as a rough guide.\n"
        "- **The warning gains little**: in testing, the best model cost somewhat less than "
        "always selling, with a small average gain per bag (`reports/warning.md`).\n"
        "- **The cost figures are assumptions** from published studies, not quotes "
        "(`configs/costs.yaml`, D-15). Local storage, spoilage and loan costs may differ a lot.\n"
        "- **The models were fitted on months before August 2022.** The final year was kept "
        "sealed for a last check and has not been used here.\n"
        "- **Prices are wholesale market prices**, not what a farmer is paid at the farm gate. "
        "Yam prices rely on an estimated weight per tuber (D-6).\n"
        "- **Missing months** are left blank in the data, not filled in.")
with st.expander("All markets"):
    show = table[["crop", "market", "price_now", "forecast", "p_rise",
                  "advice_low", "advice_high"]]
    st.dataframe(show.round(2), hide_index=True)
