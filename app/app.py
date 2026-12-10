"""PriceWise Ghana: next month's price, 80% conformal range, and sell-or-hold signal."""

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pricewise import costs, monitoring, predict

st.set_page_config(page_title="PriceWise Ghana", layout="wide")


@st.cache_resource(show_spinner="Fitting frozen D-20 LightGBM models (once)...")
def load():
    data = ROOT / "data" / "processed"
    panel = pd.read_csv(data / "panel.csv", parse_dates=["month"])
    features = pd.read_csv(data / "features.csv", parse_dates=["target_month", "origin_month"])
    cfg = costs.load()
    fitted = predict.fit(features, cfg)
    return panel, predict.advise(fitted, predict.next_month_rows(panel)), fitted


st.title("PriceWise Ghana")
st.caption(
    "Next month's wholesale price, 80% conformal range, and cost-calibrated sell-or-hold "
    "signal (frozen D-20 LightGBM models). Decision aid only, not financial advice."
)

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
st.sidebar.caption(
    f"Hold threshold: {fitted.thresholds['low']:.0%} (low cost) / "
    f"{fitted.thresholds['high']:.0%} (high cost)"
)

with st.sidebar.expander("Custom local cooperative costs"):
    use_custom = st.checkbox("Override default D-15 cost assumptions")
    s_pct = st.slider("Monthly storage (%)", 0.0, 5.0, 1.0, 0.5) / 100.0
    sp_pct = st.slider("Monthly spoilage (%)", 0.0, 15.0, 3.0, 0.5) / 100.0
    c_pct = st.slider("Monthly cash / interest (%)", 0.0, 6.0, 1.5, 0.5) / 100.0

now, nxt = row["month_now"], row["month_next"]
a, b, c, d = st.columns(4)
a.metric(f"Latest price ({now:%b %Y})", f"{row['price_now']:.2f} GHS/kg")
b.metric(
    f"Forecast for {nxt:%b %Y}",
    f"{row['forecast']:.2f} GHS/kg",
    f"{row['forecast_change']:+.1%}",
)
c.metric(
    "80% likely range",
    f"{row['forecast_low']:.2f} – {row['forecast_high']:.2f}",
    "GHS/kg",
)
d.metric("Chance of >10% rise", f"{row['p_rise']:.0%}")

st.subheader(f"Should you hold one 100-kg bag of {crop} for a month?")
if row["advice_low"] == "no hold advice":
    st.info(
        "No hold advice for fresh cassava: fresh roots spoil within 2–3 days of harvest unless "
        "cured (FAO, D-16). Cassava prices in 2023 also contain suspect aggregate spikes (D-7)."
    )
else:
    low, high = row["advice_low"], row["advice_high"]
    if low == high:
        (st.success if low == "hold" else st.warning)(f"**{low.upper()}** under both cost cases.")
    else:
        st.warning(
            f"**Depends on local holding costs:** {low.upper()} under low costs, "
            f"{high.upper()} under high costs."
        )
    st.write(
        f"A 100-kg bag is worth about **{row['bag_value']:,.0f} GHS** now. Holding for a month "
        f"costs an assumed **{row['hold_cost_low']:,.0f} to {row['hold_cost_high']:,.0f} GHS** "
        "(storage, spoilage, delayed cash), whether or not prices rise."
    )
    if use_custom:
        custom = monitoring.custom_cost_advice(
            float(row["price_now"]), float(row["p_rise"]), s_pct, sp_pct, c_pct
        )
        st.info(
            f"**Custom local estimate:** Holding costs **{custom['hold_cost_ghs']:,.0f} GHS/bag** "
            f"({custom['total_monthly_rate']:.1%}/mo) -> breakeven rise chance "
            f"**{custom['breakeven_p']:.0%}** -> **{custom['advice'].upper()}**."
        )

st.subheader("Top 3 reasons behind this signal")
for reason in str(row["reasons"]).split(" | "):
    st.markdown(f"- {reason}")

history = panel[(panel["crop"] == crop) & (panel["market"] == market)].set_index("month")
st.subheader("Price history (GHS/kg)")
st.line_chart(history["price_ghs_kg"].tail(48))

with st.expander("Model reliability, limits & fairness notes"):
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
        "estimated kg-per-tuber factor (D-6)."
    )
with st.expander("All markets"):
    show = table[[
        "crop", "market", "price_now", "forecast", "forecast_low",
        "forecast_high", "p_rise", "advice_low", "advice_high",
    ]]
    st.dataframe(show.round(2), hide_index=True)
