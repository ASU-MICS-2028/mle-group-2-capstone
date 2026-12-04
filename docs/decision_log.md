# Decision log

Shared decisions go here **before** others build on them. Status is `draft` until the team has
agreed (record who agreed and when), then `agreed`. Never delete an entry; supersede it with a
new one. Dates are when the entry was written.

| ID | Date | Decision | Evidence | Owner | Status |
|---|---|---|---|---|---|
| D-1 | 2026-12-04 | Use **wholesale** prices only (not retail), for four staples: maize, local rice, cassava, yam. | Raw file has 24,006 wholesale and 15,032 retail rows. Proposal targets wholesale. `clean.select_wholesale_staples`. | Perfect | draft |
| D-2 | 2026-12-04 | A series is kept if it has **at least 120 observed wholesale months** ("10 years"). | This reading gives 42 series in 12 markets, matching the proposal. Calendar span of 10 years gives 52 series in 13 markets. `reports/data_check.md`. | Perfect | draft |
| D-3 | 2026-12-04 | Evaluate with **walk-forward (rolling-origin)** splits. No shuffling; scaling and imputation are fitted inside each training window only. | Course rule (time-ordered splits); leakage risk. To be implemented in `splits.py` with tests. | Bernard | draft |
| D-4 | 2026-12-04 | **Hold out the final 12 months (Aug 2022 - Jul 2023)**, never used during tuning. | Brief. **At risk:** see D-7, the 2023 aggregate prices inside this window look wrong. | Bernard | draft |
| D-5 | 2026-12-04 | **Recording-method switch:** every row keeps `source_method` (market_price / wfp_aggregate / market_and_aggregate) taken from WFP's `priceflag`. Methods overlap Aug 2019 - Mar 2020. If one (crop, market, month) has two rows, keep the one needing no assumed unit factor, then the market_price row; the dropped rows are written to `data/processed/source_overlap_dropped.csv`. Never merged silently. | `source_switch_summary.csv`; only 42 same-month duplicates (41 yam, 1 rice). | Perfect | draft |
| D-6 | 2026-12-04 | **Yam "100 Tubers" to kg:** estimate kg per tuber as the median over market-months priced in both units (draft: 2.39 kg), and flag every dependent row `kg_factor_assumed`. Alternatives: a sourced published factor, or drop yam. | 41 overlapping market-months; IQR 1.93-4.54, range 0.73-7.40, so the estimate is weak. 1,295 panel rows depend on it. `unit_conversions.csv`. | Perfect | draft, team vote pending |
| D-7 | 2026-12-04 | **Suspect 2023 WFP-aggregate prices** (cassava, local rice): proposed to exclude and report, not edit. Alternatives: re-base with the USD price column, or ask WFP. **Not applied yet; data currently unchanged.** | e.g. Tema cassava Feb 2023: 4,718.95 GHS per "91 KG" (about USD 4.30/kg). Median cassava 1.69 GHS/kg in 2022 vs 11.61 in 2023. 265 panel points are over 5x their series median. | Perfect | draft, team vote pending |
| D-8 | 2026-12-04 | **A rise means next/current - 1 strictly greater than 10%.** Exactly +10% is not a rise. A 1e-9 guard stops floating-point error (110/100 - 1 = 0.10000000000000009) from counting it. | Bug caught by `tests/test_data_check.py`. Rise share is 22.3% vs the proposal's "about 23%" (our 1-point tolerance). | Perfect | draft |
| D-9 | 2026-12-04 | **Missing months are flagged (`is_gap`), never filled**, and series are never extended past their first or last observed month. A gap breaks any rise pair. | Missing share per series: min 0.9%, median 11.4%, max 37.0%. `tests/test_clean.py`. | Perfect | draft |
| D-10 | 2026-12-04 | **Python 3.11** in CI. Dependency pins were re-resolved for 3.11 (numpy 2.4.6, pandas 3.1.2, scipy 1.17.1, streamlit 1.68.0). | The earlier pins (numpy 2.5.5) do not exist for 3.11. Local runs used 3.13. | Eugene | draft |
| D-11 | 2026-12-04 | **Feature rows:** one per (crop, market, target month). Stand at end of origin month t, predict t+1; price features use months up to t only. Lags 1, 2, 12; rolling mean and volatility over 6 months (at least 3 observed). Rows with no observed target are dropped; missing clues stay NaN. | `features.py`; `tests/test_features_leak.py` fails if the rolling mean includes the target month (checked by breaking it on purpose). Window of 6 is a choice, not tuned. 7,298 rows, 5,799 with every clue. | Bernard | draft |
| D-12 | 2026-12-04 | **Splits:** five 12-month walk-forward folds (Aug 2017 - Jul 2022) with an expanding training window, then the sealed holdout Aug 2022 - Jul 2023. Missing clues: median imputation plus a missing indicator, fitted per training window. Implements D-3 and D-4. | `splits.py`, `tests/test_splits.py`. Test sizes 331-434 rows per fold; holdout 376. | Bernard | draft |
| D-13 | 2026-12-04 | **Baseline and bar to beat:** report seasonal naive (as proposed) and also last value; proposed that any chosen model must beat **last value**, the tougher of the two. MASE reported with m=12 and m=1 scales from each training window. | `reports/baseline.md`: MAE 0.836 (seasonal naive) vs 0.358 (last value) on 1,487 rows. | Henry | draft |

## Open mismatches with the proposal (reported, not adjusted)
- Rows: 39,038 in the file vs 39,037 in the proposal.
- Regions: 9 in the 12-market panel vs 8 in the proposal.
- July-vs-January maize ratio: proposal figure not yet copied into `configs/proposal_figures.yaml`.
