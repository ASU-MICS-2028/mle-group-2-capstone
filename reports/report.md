# PriceWise Ghana: final report (draft)

ICS553 Machine Learning Essentials, Group 2. Draft of 2026-12-06. Every number below comes from
code in this repo; the file that produces it is named next to it. Sections marked **TODO (owner)**
are not written yet. Decisions the team has not voted on are marked *team vote pending*.

## 1. Problem
Farmers and aggregators in Ghana must decide each month whether to sell a crop now or hold it.
We forecast next month's wholesale price (GHS/kg) of maize, local rice, cassava and yam, and flag
months where the price rises by more than 10% (about 22% of months, section 2.3), so that a
sell-or-hold signal can be given monthly. A wrong "hold" costs storage, spoilage and delayed
cash. Methods are classical machine learning only, tested with walk-forward splits and a sealed
final year (Aug 2022 - Jul 2023).

## 2. Data
### 2.1 Source
WFP Ghana - Food Prices, published on the Humanitarian Data Exchange (HDX), licence CC BY-IGO.
Downloaded 2026-12-03 by `make data`; 5,209,649 bytes; SHA-256 `74921b44...38d2b1`
(`data/MANIFEST.json`). Full description: `docs/datasheet.md`.

### 2.2 What the raw file holds
39,038 rows, January 2006 to July 2023, 44 markets, 26 commodities, all in GHS; 24,006 wholesale
rows and 15,032 retail rows. Each row is one price for one commodity, market, month and unit, with
WFP's flag for how it was recorded.

### 2.3 Check against the proposal
Produced by `make check` (`reports/data_check.md`). Mismatches are reported, never adjusted.

| Metric | Data | Proposal | Status |
|---|---|---|---|
| Rows in raw file | 39,038 | 39,037 | MISMATCH |
| First / last month | 2006-01 / 2023-07 | 2006-01 / 2023-07 | MATCH |
| Markets / commodities (all) | 44 / 26 | 44 / 26 | MATCH |
| Series with >=10 years (120 observed wholesale months) | 42 | 42 | MATCH |
| Markets in those series | 12 | 12 | MATCH |
| Regions in those series | 9 | 8 | MISMATCH |
| Share of months with a >10% next-month rise | 22.3% (n=6,935) | about 23% | MATCH (within 1 point) |
| Mean July/January maize price ratio | 1.326 (median 1.226, n=188) | not supplied | NOT SUPPLIED |

- "10 years" is read as at least 120 observed wholesale months (D-2, *draft, vote pending*). Read
  as a calendar span it gives 52 series in 13 markets.
- Rise share by crop: yam 29.8%, maize 22.4%, cassava 20.3%, local rice 16.3%.
- The proposal's July/January ratio was not available to us, so it is compared with nothing.

### 2.4 What we kept
Wholesale prices of the four staples for 42 crop-market series (maize 12, yam 11, local rice 10,
cassava 9) in 12 markets and 9 regions. The monthly panel has 8,293 rows: 7,298 with a price and
995 flagged gaps (`data/processed/panel.csv`).

## 3. Cleaning
All steps are in `src/pricewise/clean.py` with tests in `tests/test_clean.py`.

1. **Wholesale only (D-1).** Retail rows are dropped; the proposal targets wholesale prices.
2. **Units to GHS/kg.** Most unit labels state the weight (50 KG, 91 KG, 100 KG, 250 KG). Every
   factor is logged in `data/processed/unit_conversions.csv`.
3. **Yam sold by the tuber (D-6, D-26; owner agreed 2026-12-10, *team vote pending*).** "100 Tubers" has no stated weight. We
   estimate 2.39 kg per tuber, the median over 41 market-months priced in both units
   (interquartile range 1.93-4.54, range 0.73-7.40, so the estimate is weak). 1,295 rows depend on
   it and carry `kg_factor_assumed`. Alternatives are a published factor or dropping yam.
4. **Two recording methods (D-5, *draft, vote pending*).** Market prices (2006-2020) and WFP
   aggregates (2019-2023) overlap from Aug 2019 to Mar 2020. Each row keeps `source_method`. In
   42 same-month duplicates (41 yam, 1 rice) we keep the row needing no assumed factor, then the
   market-price row; dropped rows are saved in `source_overlap_dropped.csv`.
5. **Gaps (D-9).** Missing months are flagged `is_gap`, never filled, and series are never
   extended past their first or last observed month. A gap breaks any month-to-month comparison.
   Missing share per series: minimum 0.9%, median 11.4%, maximum 37.0% (local rice in Wa).
6. **Rise definition (D-8).** A rise is next/current - 1 strictly above 10%. Exactly +10% is not a
   rise; a floating-point guard stops 110/100 - 1 from counting (a bug found by a test).

### 3.1 Problems we did not fix
- **Suspect 2023 values (D-7, resolved by D-27; owner agreed 2026-12-10, *team vote pending*).** Some WFP-aggregate cassava and local rice
  prices in 2023 look implausible: Tema cassava in February 2023 is 4,718.95 GHS for a "91 KG"
  unit; median cassava is 1.69 GHS/kg in 2022 and 11.61 in 2023; 265 panel points are over five
  times their series median. The data are not altered (D-27). These months fall inside the sealed final
  year, so they also affect the last test. Why we keep them: the frozen models and the one-off
  final-year score were produced on the unchanged data, so excluding the rows now would make that
  score describe different data and invite a second look at the sealed year. The values are
  implausible on cleaning grounds alone, which is the reason to flag them.
  As evidence of how much they matter (a post-holdout audit, `reports/monitoring.md`; not used to
  choose or change any model): leaving out rows over five times their past median lowers the
  final-year LightGBM MAE from 1.422 to 1.088 GHS/kg and raises 80% range coverage from 65.0% to
  66.7%, but the final year then has 141 rows instead of 260, so the two are not like for like.
  Dropping all 2023 months from the rise share leaves it at 22.3% (n=6,711).
- **Inflation.** Prices are nominal cedis. The median maize price rises from 0.18 GHS/kg (2006)
  to 5.56 (2023), so "a rise of more than 10%" includes inflation and does not mean a farmer is
  better off in real terms. The models predict the change from last month to reduce this
  (section 5).
- **Wholesale, not farm-gate.** The prices are market prices, not what a farmer receives.
- **Uneven coverage.** Only 12 markets, one or two per region. The fairness audit (`reports/fairness.md`) finds
  that 3 of the 22 northern markets in the raw file were retained against 9 of 22 in the south and
  middle, and that the retained northern series miss more months (17.8% against 11.5%).

### 3.2 How the cleaning could change the results
| Choice | If changed |
|---|---|
| D-2: 120 observed months | 52 series in 13 markets instead of 42 in 12 |
| D-6: 2.39 kg per tuber | yam's cedi level and per-bag costs scale with the factor; forecast error vs last value moves by at most 0.004 GHS/kg across 1.93, 2.39, 4.54 kg and dropping yam (`reports/v2_experiments.md`) |
| D-7: keep suspect 2023 values (D-27) | excluding them would change every later number; final-year MAE 1.422 vs 1.088 on the smaller quarantined set; cassava and local rice forecasts are the most exposed |
| D-9: never fill gaps | filling would raise the number of usable rows and risk leakage |

## 4. Features and validation
**TODO (Bernard).** Source material: `docs/lessons.md` lessons 4 and 5, D-3, D-4, D-11, D-12,
`tests/test_features_leak.py`, `tests/test_splits.py`, `reports/diagnostics.md`,
`docs/model_selection.md`, `reports/figures/` (see `reports/FIGURES.md`). Include the leak test that was broken on
purpose and restored and the five walk-forward folds.

## 5. Forecast models
**TODO (Henry).** Source material: `reports/baseline.md`, `reports/models.md`,
`reports/benchmarks.md`, `reports/ablation_exogenous.md`, lessons 6 and 7, D-13, D-14, D-20 to
D-22. Say that the frozen LightGBM matches last value on price and does not beat it.

## 6. Sell-or-hold warning and costs
**TODO (Henry).** Source material: `reports/warning.md`, `reports/intervals.md`,
`configs/costs.yaml`, lessons 8 and 11, D-15 to D-17, D-19. Report that missed rises cost more than false holds on average, against the brief.

## 7. App
**TODO (Eugene).** Source material: `app/app.py`, `src/pricewise/predict.py`, lesson 9, D-18,
D-20, `docs/model_card.md`.

## 8. Fairness and harm
**TODO (Eugene).** North versus south markets, across the four crops, and the harm of wrong
advice. Source material: `reports/fairness.md` (made by `python -m pricewise.fairness`) and
`docs/model_card.md`.

## 9. Final-year test
**TODO (Henry writes; numbers are in `reports/holdout.md`).** Run once on 2026-12-09 by
`make holdout` after the models were frozen (D-20); not re-run, nothing changed afterwards.
On 260 rows the frozen LightGBM has MAE 1.422 GHS/kg against 1.423 for last value, so it matches
the simplest forecast. Its sell-or-hold warning gains 0.159 GHS per bag (low costs) and loses
1.064 (high costs) against always selling, with AUC 0.523. The 80% ranges cover 65.0% of cases.
The run used Python 3.14.3, while the project pins 3.11. Section 3.1 explains the suspect 2023
values inside this window.

## 10. Limits and reproduction
**TODO (all).** Reproduce with the commands in `README.md` (`make data`, `make check`,
`make features`, `make baseline`, `make train`, `make warn`, `make app`, `make test`).
