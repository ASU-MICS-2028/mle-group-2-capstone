# Datasheet: PriceWise Ghana dataset

Follows the questions in Gebru et al., "Datasheets for Datasets". Every number comes from code in
this repo (`reports/data_check.md`, `data/processed/*.csv`, `data/MANIFEST.json`). Decisions that
the team has not yet voted on are marked **(draft, vote pending)** and are applied as written.
Written 2026-12-06. Owner: Perfect (data lead); second owner Bernard.

## Motivation
- **Purpose:** forecast next month's wholesale price (GHS/kg) of maize, local rice, cassava and
  yam in Ghanaian markets, and flag months where the price rises by more than 10%, so farmer
  groups and aggregators can decide between selling now and holding for a month.
- **Source creators:** World Food Programme (WFP), published on the Humanitarian Data Exchange
  (HDX). WFP collects prices for food-security monitoring, not for forecasting (background, not
  verified here).
- **Our use:** a student capstone (ICS553 Machine Learning Essentials, Group 2). Nobody paid for
  or commissioned the dataset on our side.

## Composition
- **Raw file:** WFP Ghana - Food Prices, `wfp_food_prices_gha.csv`. 39,038 rows (the proposal says
  39,037, a one-row mismatch we report and do not adjust), January 2006 to July 2023, 44 markets,
  26 commodities, all prices in GHS. 24,006 rows are wholesale and 15,032 retail.
- **Row meaning:** one price for one commodity, in one market, in one month, in one unit, with
  WFP's flag for how it was recorded.
- **Columns:** `date, admin1, admin2, market, market_id, latitude, longitude, category, commodity,
  commodity_id, unit, priceflag, pricetype, currency, price, usdprice`.
- **What we keep (D-1, D-2):** wholesale prices of four staples, for crop-market series with at
  least 120 observed months ("10 years"): **42 series in 12 markets and 9 regions**
  (maize 12, yam 11, local rice 10, cassava 9). The proposal says 8 regions; we report the
  mismatch. Read as a calendar span of 10 years the rule gives 52 series in 13 markets.
- **Panel:** 8,293 month rows, of which 7,298 have a price and 995 are flagged gaps (`is_gap`).
  Missing share per series: minimum 0.9%, median 11.4%, maximum 37.0% (local rice, Wa).
- **Retained markets:** Accra, Tema (Greater Accra); Kumasi, Ejura (Ashanti); Sunyani, Techiman
  (Brong Ahafo); Cape Coast; Koforidua; Sekondi/Takoradi; Tamale (Northern); Bolga (Upper East);
  Wa (Upper West). The three northern markets (Tamale, Bolga, Wa) are 3 of 12. The sparsest
  series are local rice in Wa (37.0% missing), yam in Koforidua (33.7%) and yam in Cape Coast
  (31.7%); see the table in `reports/data_check.md`.
- **Personal data:** none. Rows describe market prices, not people. Latitude and longitude locate
  markets.
- **Is it a sample?** It is whatever WFP monitored, not a random sample of Ghana's markets.

## Collection process
- **How WFP recorded prices** (as stated in the file, not verified by us): `priceflag` is
  `actual` (a market price), `aggregate` (a WFP aggregate), or both. Our `source_method` column
  keeps this per row: `market_price` 5,739 rows, `wfp_aggregate` 1,362,
  `market_and_aggregate` 197 (the 7,298 observed panel rows).
- **Recording-method switch (D-5):** market prices run 2006-2020, WFP aggregates 2019-2023, and
  the two overlap from August 2019 to March 2020. The switch may change what a "price" means. It
  is reported (`data/processed/source_switch_summary.csv`) and never merged silently. In 42
  same-month duplicates (41 yam, 1 rice) we kept the row needing no assumed unit factor, then the
  market-price row; the dropped rows are in `data/processed/source_overlap_dropped.csv`.
  **(draft, vote pending)**
- **Retrieval:** downloaded 2026-12-03T14:59:30Z by `make data`; 5,209,649 bytes; SHA-256
  `74921b441ccba8254a61e238ea517129c70db480744e74ca7f78e4c89f38d2b1` (`data/MANIFEST.json`).
  Source URL is in `configs/config.yaml`. We could not check the file against WFP's own records.

## Preprocessing
- **Units to GHS/kg:** factors in `data/processed/unit_conversions.csv`. Most are stated in the
  unit label (50 KG, 91 KG, 100 KG, 250 KG). **Yam sold in "100 Tubers" has no stated weight**; we
  estimate 2.39 kg per tuber from 41 market-months priced in both units (interquartile range
  1.93-4.54, range 0.73-7.40, so the estimate is weak). 1,295 rows depend on it and carry
  `kg_factor_assumed = True`. **(D-6, owner agreed 2026-12-10, team vote pending; see D-26)** Trying
  1.93, 2.39 and 4.54 kg per tuber, or dropping yam, moves the LightGBM forecast error by at most
  0.004 GHS/kg relative to last value (`reports/v2_experiments.md`), but yam's cedi price level and
  its per-bag costs scale with the factor.
- **Gaps:** flagged, never filled, never extended past a series' first or last observed month.
  A gap breaks any month-to-month comparison. (D-9)
- **Inflation:** prices are nominal cedis and are not adjusted. The median maize price rises from
  0.18 GHS/kg in 2006 to 5.56 in 2023, so ">10% rise" includes general price inflation.
- **Currency redenomination:** Ghana removed four zeros from the cedi in 2007. We have not
  checked how WFP records 2006 prices; treat 2006 values with care. *(Background, not verified
  here.)*
- **Features and targets:** built in `features.py` from months up to t to predict t+1 (D-11).

## Known problems
1. **Suspect 2023 values (D-7, resolved by D-27: owner agreed 2026-12-10, team vote pending).** Some WFP-aggregate cassava and local rice
   prices in 2023 look implausible, e.g. Tema cassava, February 2023: 4,718.95 GHS for a "91 KG"
   unit. Median cassava is 1.69 GHS/kg in 2022 and 11.61 in 2023, and 265 panel points are over
   five times their series median. The data are **not** altered (D-27). One Sekondi/Takoradi cassava
   series runs 1.4 (Dec 2022), 3.0, 13.5, 2.9, 30.5, 29.9, 32.3, 1.6 (Jul 2023) GHS/kg. Because the final 12
   months (Aug 2022 - Jul 2023) are our sealed holdout, this also affects the final test. A
   post-holdout audit (`reports/monitoring.md`) shows that leaving out rows over five times their
   past median lowers the final-year MAE from 1.422 to 1.088 GHS/kg, on 141 of the 260 rows. That
   is evidence about the data, not a reason to change the frozen models.
2. **Rise share:** 22.3% of consecutive month pairs (n = 6,935) against the proposal's "about
   23%". By crop: yam 29.8%, maize 22.4%, cassava 20.3%, local rice 16.3%.
3. **The proposal's July/January maize ratio was not supplied.** Our figure from the data is a
   mean of 1.326 (median 1.226, n = 188); it has nothing to compare against yet.
4. **Wholesale, not farm-gate:** these are market prices traders see, not what a farmer is paid.
5. **Uneven coverage:** the share of missing months runs from 0.9% to 37.0% per series, and
   each retained region has only one or two markets. The fairness audit (`reports/fairness.md`) measures it: 3 of 22
   northern markets in the raw file were retained against 9 of 22 in the south and middle, and the
   retained northern series miss more months (17.8% against 11.5%).

## Uses and limits
- **Intended:** a sell-or-hold decision aid for farmer groups and aggregators, and course work.
- **Not for:** guaranteeing any price; markets or crops outside the 42 series; real-terms
  (inflation-adjusted) analysis; fresh-cassava storage decisions (D-16); decisions that carry
  financial risk without checking local prices.
- **Harm if misused:** a wrong "hold" costs storage, spoilage and delayed cash; see
  `configs/costs.yaml` (assumed figures, D-15) and the fairness plan.

## Distribution and licence
- Source licence: **CC BY-IGO**. Attribute WFP and HDX. We do not redistribute the raw or
  processed data (gitignored); anyone can re-download it with `make data`.

## Maintenance
- WFP may revise or extend the file; a new download would change the SHA-256 and could change
  every result. Keep the manifest with any reported number. No update schedule is promised.
- Contact: the project team (see README).
