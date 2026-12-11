# Model Card: PriceWise Ghana

Follows Mitchell et al. (2019), *Model Cards for Model Reporting*. Every number is produced by code
in this repository (`reports/models.md`, `reports/warning.md`, `reports/benchmarks.md`,
`reports/intervals.md`, `reports/fairness.md`, `reports/holdout.md`).

## 1. Model Details
- **Developers:** ICS553 Machine Learning Essentials, Group 2 (Perfect Elorm Avugla, Bernard Marfo Adjei, Henry Kofi Brandoh, Eugene Emmanuel Sewor), Ashesi University.
- **Version & date:** v1.0 (frozen in `D-20`, 9 Dec 2026).
- **Tasks:**
  1. **Regression:** Next-month wholesale price (`GHS/kg`) via log-return target $\ln(P_{t+1}/P_t)$.
  2. **Classification:** Probability of a strict $>10\%$ next-month price rise, mapped to a **Sell vs. Hold** signal via cost-optimal thresholding (`D-15`, `D-17`).
  3. **Uncertainty:** Per-crop 80% Split Conformal Prediction price range (`D-19`).
- **Frozen models (`D-20`):**
  - Price forecast: **LightGBM Regressor** (`objective="mae"`, `max_depth=5`, `num_leaves=15`, `min_child_samples=25`, temporal early stopping).
  - Rise warning: **LightGBM Classifier** with inner-block **Platt sigmoid probability calibration** and cost-minimising threshold selection (`configs/costs.yaml`).
- **Explainability & latency:** Top-3 plain-language reason codes per prediction (`predict.build_reason_codes`); CPU inference latency **~14 ms/request** (training **139–196 ms**).
- **Licence:** MIT (code); WFP Ghana Food Prices via HDX (`CC BY-IGO`).

## 2. Intended Use
- **Primary intended use:** Monthly advisory decision aid for Ghanaian farmer cooperatives and produce aggregators deciding whether to sell staple harvests immediately or store for one month across 4 staples (`maize`, `local rice`, `yam`, `cassava` forecast-only) in 12 wholesale markets.
- **Out-of-scope uses:**
  - Fresh cassava storage decisions (excluded by rule `D-16`: fresh roots spoil in 2–3 days, FAO).
  - Price guarantees, collateral underwriting, or farm-gate pricing (dataset is wholesale market prices).
  - Markets or commodities outside the 42 retained series, or unmonitored deployment during acute macroeconomic/currency shocks.

## 3. Data & Validation
- **Source:** WFP Ghana Food Prices (HDX, SHA-256 in `data/MANIFEST.json`), 39,038 raw rows (Jan 2006 – Jul 2023), filtered to 42 wholesale series with $\ge 120$ observed months (7,298 observed rows, 995 flagged gaps).
- **Splits (`D-3`, `D-4`, `D-12`):** Five 12-month expanding walk-forward folds (`Aug 2017 – Jul 2022`, 1,487 scored regression rows / 1,346 warning decisions) plus a strictly sealed 12-month holdout (`Aug 2022 – Jul 2023`, scored once in `reports/holdout.md`).
- **Leakage validation:** Automated tests enforce past-only features; naive random 5-fold CV understates real walk-forward MAE by **55.5%** (`0.159` vs `0.357`).

## 4. Quantitative Performance

### Walk-Forward Development Folds (`Aug 2017 – Jul 2022`)
- **Regression (1,487 rows):** LightGBM MAE **0.357** (95% block-bootstrap CI `[0.299, 0.420]`), RMSE **0.765**, MASE(m=12) **1.239** — **statistically indistinguishable from a random walk** (`last value 0.358`, Diebold–Mariano `p = 0.539`). The point forecast is an anchor only; the primary ML value is the calibrated Sell/Hold decision engine, 80% conformal bands, and the v2 spatial hub stack (`reports/v2_experiments.md`). `lasso (change)` achieved lowest RMSE (`0.711`).
- **Sell/Hold warning (1,346 decisions):** PR-AUC **0.337**, ROC-AUC **0.643**, Brier **0.155**, Confusion Matrix `TP=54, FP=68, FN=221, TN=1003` (low cost). Net gain vs. `always sell`: **+1.82 GHS/bag** (`95% CI [0.40, 3.51]`, low) and **+1.50 GHS/bag** (`95% CI [0.09, 3.15]`, high) — the only model strictly above zero in both scenarios, winning **5/5 folds**.
- **Conformal coverage (`D-19`):** 80% range achieved **80.2%** coverage; 90% range achieved **90.0%**.

### Sealed Holdout (`Aug 2022 – Jul 2023`, scored once)
- **Regression (260 rows):** LightGBM MAE **1.422** vs `last value` **1.423** (`maize 0.434`, `yam 0.483`; `cassava 4.503` and `local rice 1.476` inflated by `D-7` 2023 WFP-aggregate anomalies).
- **Warning (268 decisions):** AUC dropped to **0.523**, Brier **0.182**, net gain **+0.16 GHS/bag** (low) / **-1.06 GHS/bag** (high) (`local rice +2.95/+2.68`, `maize +1.17/-0.89`, `yam -4.34/-5.49`), reflecting Ghana's 2022–2023 macro inflation/FX regime shift.
- **Conformal coverage (80%):** **84.3%** on maize and **83.6%** on yam, but **43.2%** on cassava and **40.3%** on local rice due to `D-7` aggregate spikes (overall **65.0%**).

## 5. Fairness, Proxy Analysis & Ethical Review
- **Geographic selection bias (`reports/fairness.md`):** The 120-month filter retains **13.6% of Northern markets (3/22: Tamale, Bolga, Wa)** vs **40.9% of South/Middle markets (9/22)**, with **1.55x higher missingness** in the North (`17.8%` vs `11.5%`).
- **Disaggregated performance:** On retained markets, Northern farmers achieved **higher net gain (`+1.92 / +1.69 GHS/bag`)** and **lower false-hold rate (`5.2%` vs `6.6%`)** than South/Middle (`+1.79 / +1.45 GHS/bag`), but **lower recall (`12.0%` vs `21.3%`)** and **lower PR-AUC (`0.302` vs `0.349`)**.
- **Proxy analysis:** `region` and `market` correlate with rural infrastructure, road access, and climate zone (Northern unimodal vs. Southern bimodal rainfall). Using them improves seasonal accuracy (`crop x month`, `region x month`) but requires monitoring so sparse rural markets are not systematically given worse advice.
- **Recording-regime disparity:** Net gain dropped from `+3.12 GHS/bag` (`market_price`) to `+1.32` (`wfp_aggregate`) and `+0.14` (`market_and_aggregate` overlap).
- **Regulatory & governance mapping:**
  - **Ghana Data Protection Act, 2012 (Act 843):** Compliant — dataset contains aggregate market prices only, zero personal data (PII).
  - **Agricultural advisory & market-manipulation risk:** Widespread synchronized "Hold" signals could temporarily tighten local supply or expose smallholders to storage loss if local spoilage exceeds `configs/costs.yaml` assumptions.

## 6. Concrete Mitigations Implemented
1. **Fresh-cassava exclusion (`D-16`):** Hard-coded `no_hold_advice: [cassava]` prevents advising farmers to store a 2–3 day perishable crop.
2. **Cost-calibrated thresholding + Platt scaling (`D-15`, `D-17`):** Avoids the F1-optimal threshold (`0.20`), which would cause `-2.85 to -4.61 GHS/bag` losses from false holds.
3. **Explicit uncertainty & caveat UI:** The Streamlit app displays the 80% conformal range, low-vs-high cost sensitivity, top-3 plain-language reasons, and explicit warnings on D-6 yam conversion, D-7 2023 anomalies, and macro regime shifts.
4. **Plain-English explanations (`D-25`, draft):** The web app's default Simple mode shows a short "why" per advice row. An LLM (Claude Opus 5.5) may word it offline from the model's own outputs; every number and the verdict are checked against the row (`api/explain.py`), with a deterministic template as fallback. The LLM makes no prediction.
