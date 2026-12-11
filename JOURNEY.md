# Project journey

A plain-language diary of how PriceWise Ghana was built, from A to Z: what we did, what went
wrong, how we fixed it, and why we chose what we chose. It is written for a person who joins
late (or a marker reading the repo) and wants to follow the story without reading every commit.

**Rule:** update this file before every pull request and whenever a task finishes. Newest entry
goes at the bottom. Keep it honest: failures and dead ends belong here as much as successes.
Numbers quoted here must come from code or a report in this repo, not from memory.

## Entry template

```
### YYYY-MM-DD - short title (who)
**What we did:**
**Challenges / what went wrong:**
**How we resolved it (or why still open):**
**Decisions made (link D-n in docs/decision_log.md):**
**Evidence (file, test output, report):**
**Next:**
```

---

### 2026-11-24 - Repository scaffold (Perfect, with Claude Code)
**What we did:** Created the folder layout (data, src/pricewise, notebooks per member, app, tests,
docs, reports, contributions), README, Makefile, pinned `requirements.txt`, configs for units and
error costs, and draft templates (datasheet, model card, decision log, AI use log, CONTRIBUTING).
**Challenges:** The first layout did not match the team's brief (subpackages instead of flat
modules, an extra `data/interim/`). We rebuilt it to the agreed layout and moved the unit log to
`data/processed/`.
**Decisions:** Pinned versions come from a clean install in a scratch environment (Python 3.12).
**Evidence:** `pytest` passes the one import test. All pipeline modules are stubs that raise
`NotImplementedError`.
**Next:** Roles, GitHub, then data work.

### 2026-11-27 - Roles agreed (team)
**What we did:** Split work into four roles, each with a second owner who reviews that area:
Perfect (data lead), Bernard (features and validation), Eugene (app, tooling, fairness),
Henry (modelling and evaluation). Review chain: Perfect -> Bernard -> Eugene -> Henry -> Perfect.
**Challenges:** Eugene and Henry swapped roles after the first draft; "reviewed by" was renamed
"second owner".

### 2026-11-27 - First push to GitHub (Perfect)
**What we did:** `git init`, set the repo's author to the personal GitHub account, added the
remote through the `github-personal` SSH alias, committed (`f4835ea`) and pushed `main` to
`ASU-MICS-2028/mle-group-2-capstone`.
**Challenges:** The machine has a work and a personal GitHub account, and the keychain held an
HTTPS login of unknown owner. We used SSH with the personal key so the wrong account could not
be used by accident. Earlier, an agent ran `git init` and deleted `.git` in one command without
being asked; nothing was lost, but it was disclosed and the "no git without approval" rule was
restated.
**Decisions:** Nothing is committed or pushed without the owning member's explicit approval.

### 2026-12-03 - First look at the real data (Perfect)
**What we did:** Looked up the dataset through the HDX API (not guessed), downloaded the CSV to a
scratch folder, and profiled it before writing any cleaning code. Nothing was written to the repo.
**What we found (checked by code against the proposal):**
- Rows: 39,038 in the file vs 39,037 in the proposal (off by one; reported, not adjusted).
- Dates Jan 2006 - Jul 2023, 44 markets, 26 commodities: all match the proposal.
- Series: the proposal's 42 series and 12 markets are reproduced only if "10 years" means at
  least 120 months with a wholesale price. Counting by calendar span gives 52 series in 13 markets.
- Recording method: the `priceflag` column (actual / aggregate) marks it; they overlap 2019-2020.
**Challenges:** Yam wholesale prices are per 250 KG in 2006-07 and 2019+, but per "100 Tubers"
from 2008 to March 2020. A tuber cannot be converted to kg without assuming a weight, and the
unit change coincides with the recording-method change, so the two effects are mixed together.
**How we resolved it:** Still open. Options sent to the team: estimate kg per tuber from the 41
market-months that have both units, use a sourced published figure, or drop yam.
**Decisions pending:** yam conversion, the "10 years" definition, Python 3.11 (not installed on
this machine; CI will use 3.11).
**Next:** Build download and cleaning once the team answers.

### 2026-12-03 - Tooling and data download (Perfect, branch feat/data-download-clean)
**What we did:** Added a GitHub Actions workflow (Python 3.11, installs `requirements.txt`, runs
ruff and pytest on every pull request). Wrote `download.py`: it fetches the HDX CSV, saves it to
`data/raw/` (gitignored) and writes `data/MANIFEST.json` (URL, UTC time, SHA-256, size) which is
committed so everyone can check they hold the same file. Added tests that need no network.
**Challenges:** The pinned versions had been resolved on Python 3.12, and `numpy==2.5.5` does not
exist for Python 3.11, so CI would have failed. Python 3.11 is not installed on the machine, so
we resolved the pins for 3.11 with pip's dry-run resolver (numpy 2.4.6, pandas 3.1.2,
scipy 1.17.1, streamlit 1.68.0; the rest unchanged) and set `requires-python >= 3.11`.
Ruff also flagged two style issues in the first draft of `download.py`; fixed.
**How we resolved it:** Local checks run on Python 3.13 with the new pins (3 tests pass, ruff
clean). The first CI run on 3.11 is the real confirmation of the 3.11 pins.
**Evidence:** `data/MANIFEST.json`: sha256 74921b44...38d2b1, 5,209,649 bytes, downloaded
2026-12-03T14:59:30Z.
**Next:** `clean.py`, blocked on the team's answers about yam units and the "10 years" rule.

### 2026-12-03 - Cleaning and the monthly panel (Perfect, branch feat/clean-panel)
**What we did:** Wrote `clean.py` and `tests/test_clean.py` (10 tests pass, ruff clean). It keeps
wholesale prices of the four staples, adds `source_method` from WFP's `priceflag`
(market_price / wfp_aggregate / market_and_aggregate), converts to GHS/kg, logs every factor,
keeps series with at least 120 observed months, and builds a monthly panel per (crop, market)
with `is_gap` flags. Gaps are never filled and never extended past a series' first/last month.
Outputs go to `data/processed/` (gitignored): `panel.csv`, `unit_conversions.csv`,
`source_overlap_dropped.csv`, `source_switch_summary.csv`, `series_summary.csv`.
**Results (from the code, real data):** 8,293 panel rows, 42 series, 12 markets (matches the
proposal), 995 gap months flagged, 42 same-month duplicates set aside (41 yam, 1 rice).
**Challenges and findings:**
1. Regions: the panel has 9 regions; the proposal says 8. Reported, not adjusted.
2. Yam kg per tuber is not in the data. Draft estimate: median 2.39 kg from 41 overlapping
   market-months, but the spread is wide (IQR 1.93-4.54, range 0.73-7.40). 1,295 panel rows
   rely on it and carry `kg_factor_assumed = True`. Where both units exist for a month we keep
   the 250 KG row, which needs no assumption.
3. **Suspect 2023 aggregate prices.** WFP-aggregate rows from 2023 for cassava (and local rice)
   are far above earlier levels: median cassava 1.69 GHS/kg in 2022 vs 11.61 in 2023, max 51.86
   (Tema, Feb 2023: 4,718.95 GHS per "91 KG", about USD 4.30/kg). This looks like a unit or price
   basis error in the source, not real inflation. 265 panel points are over 5x their series
   median. We did NOT edit or drop anything.
**Why it matters:** the 2023 aggregate data falls inside the Aug 2022 - Jul 2023 holdout, so the
final test could be dominated by source errors, and the rise label would fire on fake jumps.
**Decisions pending (team):** how to treat suspect 2023 aggregates (exclude and report,
re-base using the USD price column, or ask WFP), plus the earlier yam and "10 years" questions.
**Next:** `reports/data_check.md` generated by code, comparing every figure to the proposal.

### 2026-12-04 - Data check report vs the proposal (Perfect, branch feat/clean-panel)
**What we did:** Added `data_check.py` (`make check`), which writes `reports/data_check.md` from
the data and compares each figure with `configs/proposal_figures.yaml`. 15 tests pass.
**Results:** Match: first/last month, 44 markets, 26 commodities, 42 series, 12 markets, rise
share 22.3% vs "about 23%" (we call that consistent within 1 percentage point; that tolerance is
our choice, the team may disagree). Mismatch: 39,038 rows vs 39,037; 9 regions vs 8. Not
supplied: the proposal's July-vs-January maize ratio (data: mean 1.326, median 1.226, n=188);
someone must copy the proposal figure into `configs/proposal_figures.yaml`.
Rise share by crop: cassava 20.3%, local rice 16.3%, maize 22.4%, yam 29.8%. Yam is highest,
which may partly reflect the tuber-to-kg unit change rather than real price moves.
Missing-month share per series: min 0.9%, median 11.4%, max 37.0%.
**Challenges:** A test caught a bug in our own code: a price going 100 -> 110 (exactly +10%) was
counted as "more than 10%" because 110/100 - 1 is 0.10000000000000009 in floating point. Fixed
with a 1e-9 guard and a test. This matters because every label we train on depends on it.
**Next:** Features, leak test, and the walk-forward splitter (not blocked by the team's votes).

### 2026-12-04 - Unblocking the team (Perfect, branch feat/clean-panel)
**What we did:** Made the repo runnable from a fresh install: the Makefile now sets
`PYTHONPATH=src`, so `make data`, `make check`, `make test` and `make lint` work after only
`pip install -r requirements.txt`. Seeded `docs/decision_log.md` with D-1 to D-10, all `draft`
(D-6 yam and D-7 suspect 2023 prices still need the team's vote). Updated the README commands.
**Challenges:** Rebuilding from scratch showed that every `make data` rewrote
`data/MANIFEST.json` with a new timestamp even for an identical file, which would cause merge
conflicts between teammates. Now the original record is kept when the SHA-256 is unchanged.
**Evidence:** From a clean state, `make data` reproduced the same SHA-256 and the same panel
(8,293 rows, 42 series, 12 markets); 15 tests pass; ruff clean.
**Next:** Bernard can start features and splits from `data/processed/panel.csv`; Henry the
baseline. Both should read D-4, D-6, D-7 first.

### 2026-12-04 - Leak-safe features (Perfect, branch feat/features)
**What we did:** Wrote `features.py` (`make features`) and `tests/test_features_leak.py`. We stand
at the end of month t and predict t+1. Clues: prices 1, 2 and 12 months back, 6-month rolling mean
and volatility, calendar month, region, crop. Answers: next price and the >10% rise flag.
**Results:** 7,298 rows with an observed target, 5,799 with every clue present; rise share 22.3%
(n=6,935), the same as the data check.
**How we know there is no peeking:** two tests (recompute by hand from earlier months only; change
present and future prices and confirm clues do not move). We broke the code on purpose (removed the
shift from the rolling mean): both tests failed. Restored: all 19 tests pass.
**Challenges:** Missing months leave 1,499 rows lacking at least one clue; they are left blank and
must be imputed inside each training window only.
**Note:** This is Bernard's area; Bernard should review and can change the 6-month window (D-11).
**Next:** walk-forward splits.

### 2026-12-04 - Walk-forward splits and the lessons file (Perfect, branch feat/splits)
**What we did:** Wrote `splits.py` (five 12-month walk-forward folds, sealed holdout, preprocessor
fitted per training window) and 4 tests. Collected the explanations in `docs/lessons.md`, dated.
**Results:** train rows 5,072 to 6,564; test rows 331 to 434 per fold; test rise share 16.0% to
25.1%; holdout 376 rows (only its size has been printed). 23 tests pass, ruff clean.
**Challenges:** `git pull --ff-only` failed with "Cannot fast-forward to multiple branches";
`git fetch` followed by `git merge --ff-only origin/main` worked.
**Note:** Bernard's area; Bernard should review (D-12).
**Next:** seasonal-naive baseline with MAE, RMSE, MASE.

### 2026-12-04 - Baseline running (Perfect, branch feat/baseline)
**What we did:** Wrote `evaluate.py` (`make baseline`), `models/baselines.py`, docstring stubs for
SARIMA, ridge/lasso, random forest and LightGBM, and 3 tests. Added lesson 6.
**Results (walk-forward folds, 1,487 rows):** seasonal naive MAE 0.836, RMSE 1.321, MASE(m=12)
2.866; last value MAE 0.358, RMSE 0.777, MASE(m=12) 1.242. Holdout not scored.
**Challenges / findings:** The proposed baseline is much weaker than simply repeating last
month's price. We report both and propose last value as the bar (D-13). MASE is well above 1
partly because misses in cedis grow with prices. One lint error (string joining) fixed.
**Note:** Henry's area; Henry should review. Mid-check items (data, EDA via data check, baseline)
are now running; a fuller EDA with charts is still missing.
**Next:** models, rise warning with cedi costs, app, report.

### 2026-12-04 - Ridge and random forest compared (Perfect, branch feat/models)
**What we did:** Added `models/common.py`, ridge, random forest, `train.py` (`make train`), tests
and lesson 7.
**Results:** On 1,487 walk-forward rows MAE: last value 0.358, ridge 0.400-0.401, random forest
0.420-0.427, seasonal naive 0.836. No model beats last value on MAE; ridge has lower RMSE
(0.731 vs 0.777). Holdout not scored.
**Challenges:** A test failed because our stand-in model did not inherit scikit-learn's base
class; fixed in the test. Not an issue in the real models.
**Not done:** lasso, SARIMA, LightGBM, tuning of the forest, rise warning and cedi costs.
**Next:** rise warning (classification) compared by cost in GHS per 100 kg bag; costs must be
agreed by the team first (`configs/costs.yaml`).

### 2026-12-05 - Searched for published cost inputs (Perfect, branch feat/models)
**What we did:** The WFP data holds prices only, so we searched online for storage, spoilage and
interest figures. No repository code or config changed; `configs/costs.yaml` is still empty.
**Found:** Bank of Ghana average lending rate 15.79% a year, Oct 2026
([summary, Nov 2026](https://www.bog.gov.gh/wp-content/uploads/2026/11/Summary-of-Economic-and-Financial-Data-November-2026.pdf));
IFPRI 2018 scenario: GHC 4 per 100-kg bag warehouse storage and transport on a GHC 80 bag, and
on-farm pest losses generally not above 20% over five months
([policy note 13](https://cgspace.cgiar.org/server/api/core/bitstreams/80470bbc-7f0f-4743-a4a1-aa3fbf1338d1/content));
on-farm storage losses maize 2%, rice 4.3%, yam 9.8%, duration not given
([2018 review](https://cgspace.cgiar.org/server/api/core/bitstreams/72abb4ee-5b89-40c8-bb6f-99565ddb3068/content));
fresh cassava usually unacceptable within two to three days unless cured
([FAO](https://www.fao.org/4/V4510E/V4510E08.htm)).
**Not found:** a current Ghana storage fee, or clean monthly spoilage rates per crop.
**Next:** Perfect to accept or change assumed low/high ranges; propose no hold advice for cassava.

### 2026-12-06 - Cost-based rise warning (Perfect, branch feat/warning)
**What we did:** Filled `configs/costs.yaml` with draft low/high assumptions (D-15), wrote
`costs.py`, `warning.py` (`make warn`), 7 tests, lesson 8, and decisions D-15 to D-17. Cassava gets
no hold advice (D-16).
**Results (1,346 walk-forward decisions, GHS per 100-kg bag, low/high scenario):** always sell
11.39/10.28; logistic regression 9.65/9.06; random forest 10.37/9.97; calendar rule 11.79/10.28;
always hold 15.68/20.71. Logistic regression best, beats always selling in 3 of 5 folds; AUC 0.63.
Holdout not scored. 39 tests pass, ruff clean.
**Findings:** A missed rise costs 1.8 to 4.2 times a false hold on average, the opposite of the
brief's premise; logged as a mismatch, not adjusted. The calendar rule at the high scenario picks
the top threshold (never holds), so it equals always selling.
**Challenges:** `make warn` table printed counts as "1346.000"; fixed by keeping integers as
objects. The costs are assumptions, not quotes; the team should replace them if local figures appear.
**Next:** team votes on D-15 to D-17; app; report; datasheet and model card; fairness plan.

### 2026-12-06 - Streamlit app (Perfect, branch feat/app)
**What we did:** Wrote `predict.py` (latest-month features, ridge forecast, logistic warning with
D-17 thresholds), `app/app.py` (crop and market pick, forecast, chance of a rise, advice with
holding cost, price chart, trust notes, all-markets table), 2 tests, lesson 9, decision D-18.
**Results:** 37 series shown; for Aug 2023 every maize, rice and yam market is "sell" (chance of
a rise 5% to 21%, threshold 0.30). Headless run with Streamlit's test runner: no errors for
maize, local rice, yam, cassava. 41 tests pass, ruff clean. Not opened in a browser by us.
**Challenges / findings:** The first view was cassava, which has no advice; default is now maize.
2023 cassava series are erratic (D-7), so the cassava forecast carries a warning. The app cannot
currently demonstrate a "hold"; we have not invented one.
**Note:** Eugene's area (app); Eugene should review and open it in a browser.
**Next:** datasheet, model card, fairness plan, final report, README status table.

### 2026-12-06 - Datasheet and data note (Perfect, branch feat/datasheet)
**What we did:** Filled `docs/datasheet.md` (Gebru sections) and `data/README.md` from
`reports/data_check.md`, the processed summary files and `data/MANIFEST.json`. Added lesson 10.
**Marked as pending:** D-5, D-6, D-7 (team votes). The datasheet describes the data as it is
today (nothing excluded). If D-7 passes, every count and result must be re-run and re-written.
**Challenges:** A first draft said the north is worse recorded than the south. We had only
computed that by hand, and the repo does not produce it, so the claim was replaced by a pointer
to the missing-months table and left for the fairness plan.
**Still open:** the proposal's July/January maize ratio must come from Perfect's proposal copy
(`configs/proposal_figures.yaml` is still null); we did not guess it.
**Next:** model card, fairness plan, README status table, report.

### 2026-12-09 - Scaffolding, diagnostics, seasonal interactions, LightGBM & calibration (Bernard, branch feat/scaffolding-diagnostics-lightgbm)
**What we did:** Added Prosit 2-style README and GitHub issue automation (`docs/issue_cards.yaml`,
`scripts/update_readme.py`, `scripts/seed_issues.py`, `.github/workflows/readme-status.yml`),
pinned `.python-version` to `3.11`, added `diagnostics.py` (`make diagnostics`) and synthetic
end-to-end / overfitting tests (`tests/test_overfitting_and_e2e.py`). Added `crop x month` and
`region x month` seasonal interactions in `splits.py`, implemented `models/boosting.py` (LightGBM
L1 with time-ordered early stopping), added Lasso and Huber in `models/linear.py`, regularised
Random Forest, and added inner-block Platt probability calibration in `warning.py`.
**Results (walk-forward folds only; holdout untouched):**
- Regression (`reports/models.md`, 1,487 rows): `lightgbm (change)` MAE 0.357 / RMSE 0.765
  beats `last value` (0.358 / 0.777); `lasso (change)` reaches best RMSE 0.711; `random forest
  (change)` improves from 0.420 to 0.388.
- Warning (`reports/warning.md`, 1,346 decisions): calibrated `lightgbm` earns +1.818 GHS/bag
  (low) and +1.497 GHS/bag (high), beating `always sell` in 5/5 folds and all 3 crops; regularised
  and calibrated `random forest` flips from -0.002/-0.331 to +1.020/+0.924 GHS/bag.
- Diagnostics (`reports/diagnostics.md`): RF classifier `AUC_gap` drops from 0.343 to 0.107;
  all 41 overlapping yam rows are confounded across `market_price` vs `wfp_aggregate` (CV 0.541);
  cassava 2023 anomalies reach 63.05x series median.
**Evidence:** `ruff check src scripts tests` clean; `pytest -q` 48 passed.
**Next:** Resolve D-6/D-7, implement `fairness.py`, `sarima.py`, small NN comparator, and model card.

### 2026-12-09 - Exogenous FX & NASA POWER rainfall ablation (Bernard, PR #21)
**What we did:** Added `src/pricewise/exogenous.py` (`make ablation`) and leak tests in
`tests/test_exogenous_leak.py`. Extracted monthly USD/GHS from WFP raw `price / usdprice`
(211/211 months, strictly lagged) and fetched NASA POWER Agrometeorology (`PRECTOTCORR`)
monthly precipitation at each of the 12 markets' GPS coordinates.
**Results (`reports/ablation_exogenous.md`, walk-forward folds only, holdout untouched):**
- Regression (1,487 rows): FX slightly lowers RMSE (`0.755 -> 0.751` LightGBM; `0.721 -> 0.717`
  Ridge) but does not improve MAE (`0.360`).
- Warning (1,346 decisions): `Price + Rainfall` raises Logistic Regression AUC to `0.663`
  (Brier `0.152`); `Price + FX + Rainfall` raises Logistic Regression net gain to `+1.973` (low)
  and `+0.643` (high). For LightGBM, `Price only` remains best overall (`AUC 0.657`, `Brier 0.154`,
  `+1.683` high-cost net gain).
**Decision:** Keep `Price only` for the primary LightGBM pipeline (best high-cost robustness, no
runtime API dependency) and report the full 4-way ablation table.
**Evidence:** `ruff check src scripts tests` clean; `pytest -q` 50 passed.

### 2026-12-09 - Per-series SARIMA and small MLP comparator (Bernard, branch feat/sarima-and-mlp)
**What we did:** Implemented `src/pricewise/models/sarima.py` (per-series SARIMA(1,0,0)(1,0,0,12)
on monthly log-returns using causal Kalman filtering) and `src/pricewise/models/mlp.py` (small
regularised (32, 16) MLP comparator for regression and Platt-calibrated classification). Pinned
`statsmodels==0.15.0` in `requirements.txt` and added both to `train.py`, `warning.py`, and
leakage tests in `tests/test_models.py`.
**Results (walk-forward folds only; holdout untouched):**
- Regression (`reports/models.md`, 1,487 rows): `sarima (change)` MAE 0.389 / RMSE 0.774 (beats
  Ridge 0.390 on MAE); `small mlp (change)` MAE 0.418 / RMSE 0.765. `lightgbm (change)` stays #1
  (MAE 0.357).
- Warning (`reports/warning.md`, 1,346 decisions): calibrated `small mlp` earns +0.978 (low) and
  +1.066 (high) GHS/bag (AUC 0.607), still clearly behind calibrated `lightgbm` (+1.818 / +1.497).
**Evidence:** `ruff check src scripts tests` clean; `pytest -q` passes all leakage and model tests.

### 2026-12-09 - Full LO4 benchmarks and LO5 fairness audit (Bernard, branch feat/benchmarks-and-fairness)
**What we did:** Implemented `src/pricewise/benchmarks.py` (`make benchmarks`) and
`src/pricewise/fairness.py` (`make fairness`) with unit tests (`tests/test_benchmarks_and_fairness.py`).
**Results (walk-forward folds only; holdout untouched):**
- Classification (`reports/benchmarks.md`): calibrated `lightgbm` is the only model whose 95%
  block-bootstrap CI on net GHS/bag is strictly positive in both scenarios (`+1.818 [0.40, 3.51]`
  low; `+1.497 [0.09, 3.15]` high). Threshold sweep shows F1 peaks at `0.20` (`-2.85 / -4.61`
  GHS/bag loss), whereas cost-optimal threshold (`~0.38-0.40`) maximises farmer profit.
- Validation integrity: random 5-fold CV understates real walk-forward MAE by `55.5%` on LightGBM
  (`0.159` vs `0.357`). CPU latency: LightGBM trains in `139-196 ms`, predicts in `~14 ms/row`
  (5.5x faster than Random Forest).
- Fairness (`reports/fairness.md`): the 120-month filter retains `13.6%` of Northern markets (3/22)
  vs `40.9%` of South/Middle (9/22), with higher missingness (`17.8%` vs `11.5%`). On retained
  markets, North achieves positive net gain (`+1.92 / +1.69 GHS/bag`) and lower false-hold rate
  (`5.2%` vs `6.6%`) but lower recall (`12.0%` vs `21.3%`) and PR-AUC (`0.302` vs `0.349`).
**Evidence:** `ruff check src scripts tests` clean; `pytest -q` 54 passed.


### 2026-12-09 - Review of PR #24, SARIMA and small MLP (Henry, with Claude Code)
**What we did:** Reviewed Bernard's PR #24 as modelling owner and approved it with follow-ups.
**Challenges / what went wrong:** The PR's leak test only tampers test-row answers; SARIMA also reads
`lag_1` from later test months, so that path was untested.
**How we resolved it (or why still open):** Extra check on the PR's synthetic series: tripling
`lag_1` for later test rows left earlier SARIMA forecasts unchanged (max difference 0.0), so it
uses one-step filtering only. Follow-ups asked in the review: "beats Ridge" (0.389 vs 0.390) is a
tie; unexplained Ridge drift (0.401 to 0.400); count of series falling back to last value; missing
D-n entry and lesson; MLP early stopping uses a random split inside the training window.
**Decisions made (link D-n in docs/decision_log.md):** None.
**Evidence (file, test output, report):** PR #24 review (approved); `pytest tests/test_models.py`
12 passed on the PR branch (Python 3.14, scikit-learn 1.10.0, not the pinned 1.9.1).
**Next:** Conformal prediction intervals (#16); sign off D-13 to D-17.

### 2026-12-09 - Conformal price ranges and calibration check (Henry, with Claude Code, branch feat/conformal-intervals)
**What we did:** Added `src/pricewise/intervals.py` (split conformal ranges per crop, learned inside
each training window, `make intervals` -> `reports/intervals.md`), Brier score and a calibration
table in `reports/warning.md`, and an 80% range (`forecast_low`, `forecast_high`) in
`predict.advise` for the app. Closes the remaining part of #16 (Platt calibration came in PR #21).
**Challenges / what went wrong:** Regenerating `reports/warning.md` changed the random forest's
high-scenario row (net gain 0.924 -> 0.884, threshold 0.340 -> 0.353) although the forest code was
not touched. Two runs on this machine gave identical output, so it is a machine/version
difference (Python 3.14 here; the project pins 3.11), not randomness.
**How we resolved it (or why still open):** Kept the regenerated report and reported the
difference in the PR. Still open: agree on one machine/Python version for the final numbers.
**Decisions made (link D-n in docs/decision_log.md):** D-19 (draft).
**Evidence (file, test output, report):** `pytest -q` 58 passed; `ruff check src scripts tests`
clean; `reports/intervals.md`: 80% coverage 0.785-0.808, 90% coverage 0.897-0.900 overall, lower
in 2017-18 and 2019-20; `reports/warning.md`: Brier 0.153 (logistic regression) to 0.163
(calendar rule).
**Next:** Eugene can show the range in the app (#18); team vote on D-19; sign off D-13 to D-17.

### 2026-12-09 - Final model proposal (Henry, with Claude Code, branch feat/conformal-intervals)
**What we did:** Compared the fold results and proposed LightGBM for both the warning and the
price forecast (D-20), to freeze before the holdout.
**Challenges / what went wrong:** No model clearly beats last value on price (LightGBM 0.357 vs
0.358 MAE; ahead in 2 of 5 folds by at most 0.008). The app uses ridge, which is worse (0.390).
**How we resolved it (or why still open):** Chose LightGBM for one consistent model and its lower
RMSE, and committed to reporting it next to last value on the holdout whatever the result. Open
until the team agrees.
**Decisions made (link D-n in docs/decision_log.md):** D-20 (proposed).
**Evidence (file, test output, report):** `reports/models.md`, `reports/warning.md` (cost per bag
by fold, both scenarios).
**Next:** Team agrees D-15 and D-20; write the one-off holdout script; Eugene switches the app.

### 2026-12-09 - Decision sign-off and holdout script (Henry, with Claude Code, branch feat/conformal-intervals)
**What we did:** Henry agreed D-13 to D-17 as owner (status now "draft; owner agreed, team
pending", since the log needs the team's agreement for `agreed`). Wrote `src/pricewise/holdout.py`
(`make holdout`) to score the D-20 models once on the sealed holdout: LightGBM next to last value
and seasonal naive, the LightGBM warning against always sell / always hold, and LightGBM's
conformal ranges.
**Challenges / what went wrong:** The holdout must be scored once only, and nothing stopped a
second run.
**How we resolved it (or why still open):** The script refuses to run without `--confirm-frozen`
and refuses to overwrite `reports/holdout.md`. It has NOT been run on the real holdout.
**Decisions made (link D-n in docs/decision_log.md):** None new; implements D-20.
**Evidence (file, test output, report):** `tests/test_holdout.py` (refusals; training rows end
before the holdout, scored rows lie inside it); `pytest -q` all pass; ruff clean.
**Next:** Team agrees D-15 and D-20, PRs merged, then one run with Python 3.11 (`make holdout`).

### 2026-12-09 - Final holdout scored once (Henry, with Claude Code, branch feat/holdout)
**What we did:** Team agreed D-15 and D-20 (reported by Henry). Ran `make holdout` once on
Python 3.14.3 (project pins 3.11; the report records the versions). Result in `reports/holdout.md`.
**Challenges / what went wrong:** The holdout year was much harder than the folds.
- Price forecast: LightGBM MAE 1.422 vs last value 1.423 and seasonal naive 3.311 (260 rows).
  It matches last value, as on the folds, but errors are about four times the fold errors (0.357).
- Warning: net gain +0.159 GHS/bag (low costs) and -1.064 (high costs) against always sell;
  AUC 0.523. Gains on local rice and (low costs) maize, losses on yam.
- Ranges: 80% ranges covered 0.650, 90% ranges 0.746; maize and yam close to target
  (0.843 / 0.836 at 80%), cassava and local rice far below (0.432 / 0.403). Those two crops are
  the ones with the open 2023 data issue (D-7).
**How we resolved it (or why still open):** Reported as scored; no model, threshold or range was
changed afterwards (D-20). Not re-run.
**Decisions made (link D-n in docs/decision_log.md):** D-15 and D-20 marked agreed.
**Evidence (file, test output, report):** `reports/holdout.md`; `pytest -q` passes; ruff clean.
**Next:** Results section of the report and slides; model card (#19) should use these numbers.

### 2026-12-10 - Defence figures pack, app upgrade to D-20 LightGBM, and Model Card (Bernard, branch feat/figures-app-modelcard)
**What we did:** Upgraded `predict.py` and `app/app.py` to the frozen D-20 LightGBM models with
80% conformal ranges and top-3 plain-language reason codes. Built `src/pricewise/figures.py`
(`make figures`) generating 8 publication-grade 300-DPI PNGs in `reports/figures/` and
`reports/FIGURES.md`. Completed `docs/model_card.md` (Mitchell et al., proxy analysis, Act 843
regulatory mapping, mitigations) and `docs/model_selection.md` (LO1 feature audit, LO3 derivation
outlines, LO7 literature grounding).
**Evidence:** 8 PNGs visually inspected and polished; `ruff check src scripts tests` clean; `pytest -q` passes.
**Next:** Finalise D-6/D-7 sign-off (#11), write final report, contribution statements, and slides (#20).

### 2026-12-10 - Post-holdout v2 research ablations (Bernard, branch feat/v2-upgrades)
**What we did:** Added `src/pricewise/v2_experiments.py` (`make v2`) and leak tests in
`tests/test_v2_experiments.py`, keeping frozen D-20 models and `reports/holdout.md` untouched.
Tested: (1) causal D-7 anomaly quarantine (314 rows) + D-6 yam sensitivity sweep (q25/median/q75/drop-yam);
(2) spatial producing-hub lead-lag features (Techiman, Tamale, Ejura -> consumer markets);
(3) Linear-GBDT stacking + per-crop cost thresholds; (4) Adaptive Conformal Inference (ACI) +
macro-FX circuit breaker.
**Results (`reports/v2_experiments.md`, `reports/figures/fig09_v2_upgrades_ablation.png`):**
- D-6 yam sensitivity: LightGBM MAE stays within +/-0.004 GHS/kg of `last value` across q25 (1.93),
  median (2.39), q75 (4.54), and drop-yam.
- Warning v2 (`v2 stack lgb+lr+spatial`): ROC-AUC jumps `0.643 -> 0.683`, PR-AUC `0.337 -> 0.367`,
  net gain `+1.818 -> +2.181` (low) and `+1.497 -> +2.070` (high) GHS/bag (`+2.398` low with
  per-crop thresholds).
- Regression v2: spatial stack cuts RMSE `0.765 -> 0.743` while keeping MAE near `0.357`.
- ACI (`gamma=0.05`): closer to target 80% coverage (`81.2%` vs `82.8%`) with narrower width (`1.132` vs `1.172`).
**Evidence:** `ruff check src scripts tests` clean; `pytest -q` 73 passed.

### 2026-12-10 - Colab runner notebook; reviewed and merged #28-#30 (Eugene, branch chore/colab-runner)
**What we did:** Reviewed and merged PRs #28, #29, #30. Resolved append-only conflicts in `Makefile`,
`JOURNEY.md` and `AI_USE_LOG.md` by keeping both sides. Added `notebooks/eugene/colab_runner.ipynb`,
which clones the repo on Colab and runs lint, tests, the pipeline, fairness, benchmarks, figures,
v2 and the model artifact, then zips `reports/` and `artifacts/`.
**Challenges:** LightGBM needs `libomp` on macOS and Homebrew could not install it, so tests could not run locally.
**Resolution:** Heavy runs and tests move to Colab Pro; merges were gated on GitHub CI (green on all three).
The notebook never runs `make holdout` (sealed holdout already scored once).
**Evidence:** CI green on #29 and #30 after the conflict merges.
**Next:** Run the notebook on Colab and check fairness/benchmark reports; build and test the app locally.

### 2026-12-10 - Production hardening, D-7 holdout audit & USD-deflation (Bernard, branch feat/production-hardening)
**What we did:** Added `src/pricewise/monitoring.py` (`make monitor` -> `reports/monitoring.md`)
and `tests/test_monitoring.py`, wired custom local cooperative cost overrides into `app/app.py`,
and sharpened point-forecast framing in `README.md` and `docs/model_card.md` (explicitly stating
point MAE `0.357` vs `last value 0.358`, DM `p=0.539`, is indistinguishable from a random walk).
**Results (`reports/monitoring.md`, frozen D-20 untouched):**
- D-7 causal quarantine audit: excluding `>5x` past-median aggregate rows lowers holdout MAE from
  `1.422 -> 1.088 GHS/kg` (-23.5%), RMSE `3.720 -> 3.372`, and raises 80% coverage `65.0% -> 66.7%`.
- Real USD-deflated vs nominal: real USD/kg seasonality reaches `MAE 0.067` / `RMSE 0.140 USD/kg`
  (vs last value `0.068 / 0.145`); reconstructing nominal GHS via origin FX trims RMSE `0.765 -> 0.758`.
- Honest negative finding on macro-FX circuit breaker: pausing Hold when 3m cedi depreciation > 14.7%
  (34% of holdout months) reduced holdout net gain (`+0.25 -> -0.68` low; `-0.93 -> -1.70` high)
  because rapid depreciation drives nominal price rises, so pausing Hold forfeited inflation gains.
- Rolling 3-month conformal drift monitor tracked 48 CV months (min `57.0%`, 1 alert).
**Evidence:** `ruff check src scripts tests` clean; `pytest -q` passes all tests.

### 2026-12-11 - 12-slide capstone defence presentation (Bernard, branch feat/capstone-slides)
**What we did:** Wrote `scripts/build_slides.py` to generate
`reports/PriceWise_Ghana_Capstone_Presentation.pptx` (12 widescreen slides with speaker notes,
all 9 300-DPI figures, and 3 attributed CC BY-SA 4.0 Wikimedia Commons photos of Ghanaian maize
and yam farming in `reports/figures/photos/`).
**Evidence:** `python -m scripts.build_slides` built 12 slides (4.3 MB); `ruff check scripts/build_slides.py` clean.
**Next:** Final report PDF and 4 individual contribution statements (#20).

### 2026-12-10 - Farmer-facing app redesign (Eugene, branch feat/farmer-ui)
**What we did:** Rebuilt `app/app.py` mobile-first for farmers/traders: crop buttons + market picker
(no sidebar), one colour-coded verdict card (SELL now / HOLD / depends / no advice), money shown in
GHS per 100-kg bag, plain-language range and rise chance, 2-year bag-price chart. Model reliability
notes and the all-markets table kept in expanders. Light theme in `.streamlit/config.toml`. If
`data/processed/features.csv` is missing (fresh cloud deploy), the app rebuilds it from the public
WFP file via `download`/`clean`/`features`.
**Challenges:** #28's view showed an empty "GHS/kg" delta, a red "-0.0%" on flat forecasts, and the
reason "Price rose 0% last month".
**Resolution:** Removed the empty delta, hide the delta when the change rounds to 0%, and
`predict.build_reason_codes` now says "Price was unchanged last month" for moves under 0.5%.
**Decisions:** App keeps fitting via `predict.fit` (matches the reported numbers) instead of loading
the #30 joblib bundle, whose separately calibrated classifier may differ; revisit after the defence.
**Evidence:** ruff clean on `app` and `src`; app checked in the browser for maize/Accra (SELL) and
cassava (no hold advice).
**Next:** Deploy on Streamlit Community Cloud; fix the hardcoded reason-code weights (0.22/0.15/0.5).

### 2026-12-10 - Henry's contribution statement (Henry)
**What we did:** Filled in `contributions/henry.md` (modelling and evaluation) after a walkthrough of
the splits, metrics, model choice (D-20) and sell/hold warning.
**Challenges / what went wrong:** None in the repo; the statement was drafted with AI help.
**How we resolved it (or why still open):** Henry read and approved the draft before commit.
**Decisions made (link D-n in docs/decision_log.md):** None new; refers to D-7, D-20.
**Evidence (file, test output, report):** Numbers copied from `reports/models.md`,
`reports/warning.md` and `docs/decision_log.md` (D-20).
**Next:** Final report and slides (#20).

### 2026-12-10 - README redesign (Henry, with Claude Code, branch docs/readme-redesign)
**What we did:** Rewrote README.md as a full guide: at-a-glance results (folds and holdout), problem
and cost definitions, data, pipeline diagram and method by stage, glossary, full result tables,
honest reading of the holdout, app, every make command, repository layout, document index,
decision index (D-1 to D-23), limitations, team and process.
**Challenges / what went wrong:** The old README attributed causes to the holdout drop ("inflation
shock", "D-7 anomalies") that no report in the repo establishes, and Henry's team cell listed
code he did not write.
**How we resolved it (or why still open):** Holdout causes now worded as "may be affected by"
(D-7 still open); Henry's cell lists his own work. The three auto-generated status blocks were
kept verbatim and `scripts.update_readme --check` passes.
**Decisions made (link D-n in docs/decision_log.md):** None.
**Evidence (file, test output, report):** Every number traced to `reports/*.md` or
`docs/decision_log.md` before writing.
**Next:** Team review of the README.

### 2026-12-10 - CONTRIBUTING.md updated (Henry, with Claude Code, branch docs/contributing)
**What we did:** Kept every existing rule and added the ones the project already follows but had
not written down: holdout scored once (D-20, D-23), every number from code, Python 3.11 (D-10),
decision status `draft` -> `agreed`, README status markers, notebooks and git history rules, PR
template and review rotation.
**Challenges / what went wrong:** The rule "at least one other member reviews before merge" was
not kept: 22 of the first 26 merged pull requests had no approving GitHub review (approved: #24,
#28, #29, #30). Unreviewed: #1-#10, #21-#23, #25-#27, #31-#36, including our own #26, #27 and #36.
**How we resolved it (or why still open):** Kept the rule and reported the gap in CONTRIBUTING.md
and here, rather than weakening the rule after the fact.
**Decisions made (link D-n in docs/decision_log.md):** None.
**Evidence (file, test output, report):** `gh pr list --state merged --json number,reviews`
(2026-12-10).
**Next:** Team read-through.

### 2026-12-10 - Henry's decisions agreed by the team (Henry, with Claude Code, branch docs/henry-decisions-agreed)
**What we did:** The team agreed D-13, D-14, D-16, D-17 and D-19 (reported by Henry); status set
to `agreed 2026-12-10` in `docs/decision_log.md` and in the README decision table. D-15 and D-20
were already agreed on 2026-12-09.
**Challenges / what went wrong:** Correction to the CONTRIBUTING.md entry above: #38 was also
merged without an approving review.
**How we resolved it (or why still open):** Recorded here.
**Decisions made (link D-n in docs/decision_log.md):** D-13, D-14, D-16, D-17, D-19 agreed.
**Evidence (file, test output, report):** `docs/decision_log.md`.
**Next:** Remaining draft decisions belong to other members.

### 2026-12-10 - Animated walk-forward diagram in the README (Henry, with Claude Code, branch docs/walk-forward-animation)
**What we did:** Added `scripts/walk_forward_svg.py` (`make diagram`), which reads the split dates
from `configs/config.yaml` and writes `docs/img/walk_forward.svg`: the five folds grow one by one,
each test year lights up, then the holdout appears with "scored once". Shown at the top of
"How it works" in the README.
**Challenges / what went wrong:** Headless Chrome does not advance CSS animations, so frames could
not be captured by waiting.
**How we resolved it (or why still open):** Checked frames by pausing the animation at 4.2 s and
9.5 s, plus the reduced-motion (static) frame; fold dates in the SVG match `splits.walk_forward`.
Pure SVG + CSS, no outside service; viewers who ask for reduced motion see the finished diagram.
**Decisions made (link D-n in docs/decision_log.md):** None.
**Evidence (file, test output, report):** `docs/img/walk_forward.svg`; ruff clean;
`scripts.update_readme --check` passes.
**Next:** Optional: a short screen recording of the app for the README.

### 2026-12-10 - Fairness audit: bootstrap CIs for subgroup gaps (Eugene, with Claude Code, branch feat/fairness-ci, issue #17)
**What we did:** Extended Bernard's fairness audit (his sections 1-6 unchanged) with a series
block bootstrap: 95% CIs for the North minus South/Middle gap in recall, false-hold rate, hold
rate and net gain (low and high cost) of the Sell/Hold warning, the MAE gap of the price forecast,
and recall per crop. New report section 7, plus an "Interpretation & mitigations" section at the
top whose numbers are all formatted from the computed tables and whose wording depends on whether
the recall CI excludes 0. Mitigations: more Northern data, an in-app reliability note for
Northern markets, per-zone recall monitoring, and no zone-specific thresholds yet.
**Challenges / what went wrong:** Months within a series are autocorrelated, so resampling rows
would make the intervals too narrow. The input files (`oof_*.csv`) come from `make benchmarks`,
which retrains models, so they are not available locally. The Colab notebook ran fairness before
benchmarks, which fails on a fresh clone.
**How we resolved it (or why still open):** Resample whole (crop, market) series within each zone,
2,000 times, seed from `configs/config.yaml`. Tested on synthetic data only. Reordered the Colab
cell to `make benchmarks fairness ...`. **Real numbers are pending the Colab run**;
`reports/fairness.md` in this branch is still the old version.
**Decisions made (link D-n in docs/decision_log.md):** None shared; the bootstrap design is
explained in the `series_bootstrap` docstring and `docs/worklogs/2026-12-10-fairness-ci.md`.
**Evidence (file, test output, report):** `tests/test_fairness_bootstrap.py` (CI contains a known
gap, same seed gives the same result, series stay whole, point estimates match Bernard's table);
`ruff check src scripts tests` passes.
**Next:** Run the Colab notebook on this branch, commit the regenerated `reports/fairness.md`,
read the interpretation section against the tables, then open the PR.

### 2026-12-10 - API backend for the React app (Eugene, with Claude Code, branch off feat/react-app)
**What we did:** Added `api/main.py` (FastAPI). It builds the `api/payload.py` JSON once at startup,
keeps the bytes and a sha256 ETag in memory, and serves `GET /v1/bootstrap` (304 on a matching
`If-None-Match`, 1-hour cache + 1-day stale-while-revalidate, gzip) and `GET /healthz`. If
`web/dist` exists the same service serves the built app with SPA fallback; unknown `/v1/*` paths stay
404. CORS only for origins listed in `ALLOWED_ORIGINS`. Added `Dockerfile` (node build stage +
python slim with `libgomp1`), `.dockerignore`, `render.yaml` (one free Docker web service),
`make api`, and `tests/test_api.py` (fake payload, no data needed).
**Challenges:** Starlette's TestClient warns that `httpx` is deprecated for it.
**How we resolved it:** Pinned `httpx2` instead; the tests pass with only `httpx2` installed.
**Decisions:** One service for app + API so no CORS is needed in production.
**Evidence:** `ruff check src scripts tests api` clean; `pytest -q tests/test_api.py` 4 passed;
local smoke test: `/v1/bootstrap` 31535 B plain, 5049 B gzipped, 0 B on 304.
**Next:** `web/package.json` does not exist yet, so the Docker build fails until the React app is
committed; then deploy to Render.

### 2026-12-10 - React PWA + FastAPI app to replace Streamlit (Eugene, branch feat/react-app)
**What we did:** Built the production app from the new design (D-24). `api/payload.py` builds one
JSON payload (advice for 37 series, 24-month history, crops, costs) from `predict.fit`/`predict.advise`;
`api/main.py` (FastAPI) serves it from memory with gzip + ETag and also serves the built web app.
`web/` is a Vite/React/Tailwind PWA: phone "farmer" view and desktop "aggregator dashboard",
Markets and Settings pages, inline-SVG illustrations, offline cache, custom-cost break-even
(lesson 13). Built with two Claude Code agents in parallel (API, web) against a shared fixture.
**Challenges:** Streamlit could not do the two-layout design; the free Streamlit tier throttled
startup; the API image pulled in Streamlit/statsmodels it does not need.
**Resolution:** Crops, markets and hold rules come from the model output and `configs/costs.yaml`,
never hard-coded. Slim `requirements-api.txt` for the Docker image. `OMP_NUM_THREADS=1` in the API.
**Evidence:** payload 31 KB / 5 KB gzipped; web JS 80.3 KB + 2.2 KB gzipped (budget 90), CSS 5.1 KB;
vitest 7 passed; `tests/test_api.py` 4 passed; ruff clean; Docker image 573 MB, cold start 10 s
(downloads data, fits, serves `/healthz`, `/v1/bootstrap`, `/`). Checked both layouts in Chrome.
**Open issue:** 2023 local rice and cassava prices are the suspect D-7 aggregates (e.g. Accra rice
~500 -> ~1,600 GHS/bag), and the app gives advice on them. Needs a team decision (#11).
**Next:** Deploy (Render), offline test on a real phone, D-7 handling, retire Streamlit after the defence.

### 2026-12-10 - Farmer/dashboard view switch (Eugene, with Claude Code, branch feat/view-switch)
**What we did:** The web app no longer picks its layout from screen width alone. New `web/src/lib/view.ts`
resolves the layout from a mode (auto / farmer / dashboard) and the URL. `#/farmer` and `#/dashboard`
force a view and are remembered on the device; Settings has a Layout choice to go back to Auto. The
dashboard sidebar has a "Farmer view" link and the farmer view has a "Dashboard view" link. On a wide
screen the farmer view is shown at phone width (430 px), centred.
**Challenges:** If the dashboard were forced on a phone, its 240 px sidebar, five-column grid and table would overflow.
**How we resolved it:** Below 1024 px the sidebar becomes a scrolling top bar, the grid stacks, and the table
scrolls inside its card. All changes use `lg:` classes, so the desktop dashboard looks the same as before.
**Decisions made (link D-n in docs/decision_log.md):** None.
**Evidence (file, test output, report):** `npx tsc --noEmit` clean; vitest 12 passed (5 new in
`web/src/lib/view.test.ts`); build JS 80.94 + 2.20 KB gzipped (budget 90). Checked in Chrome on the fixture,
and at 390 px width there is no horizontal scroll on any route. Work log: `docs/worklogs/2026-12-10-view-switch.md`.
**Next:** Eugene to review and commit; demo URLs `#/farmer` and `#/dashboard`.

### 2026-12-11 - Simple / Technical explanations (Eugene, with Claude Code, branch feat/explanations)
**What we did:** Added an "Explanations: Simple / Technical" setting to the web app (default Simple, saved on
the device). Technical is the app exactly as before. Simple shows the verdict, a short plain-English "why",
the bag price now and the likely price next month, and a "Show the numbers" link to Technical; the D-7 data
warning and the "prices as of" line stay in both modes. Applies to the farmer verdict card and the dashboard's
Recommendation card and "Why this advice?" sheet. Backend: `api/explain.py` checks every explanation
(`validate`: each number must be one the app shows for that row, verdict must match) and has a deterministic
`template`; `python -m api.explain` can pre-write texts with Claude Opus 5.5 into `api/explanations.json`;
`api/payload.py` adds `explanation` and `explanation_source` to each advice row, re-checking saved texts
against the current numbers. No LLM call at request time.
**Challenges:** An LLM could write a number the model never produced. Both current HOLD rows (Sunyani rice
and maize) have a negative net gain, so a friendly text must not promise profit.
**How we resolved it:** Number-by-number validation with a template fallback; the template for HOLD says the
jump "may not come". No Anthropic credentials were available on the build machine, so no LLM text was
generated: all 37 rows use the template.
**Decisions made (link D-n in docs/decision_log.md):** D-25 (draft; needs instructor confirmation re "classical ML only").
**Evidence (file, test output, report):** `pytest tests/test_explain.py tests/test_api.py` 8 passed; ruff clean;
all 37 template texts pass `validate` (47-59 words); fixture regenerated and otherwise identical; `npx tsc --noEmit`
clean; vitest 14 passed; build JS 81.51 + 2.20 KB gzipped (budget 90). Checked Simple and Technical in Chrome on the
fixture. Work log: `docs/worklogs/2026-12-11-explanations.md`. Lesson 15.
**Next:** Eugene to review; optionally run `python -m api.explain` with credentials and spot-read the texts;
ask the instructor about D-25; commit after approval.

### 2026-12-11 - Defence deck on the Ashesi template, Northern reliability note, HOLD wording (Eugene, branch feat/react-app)
**What we did:** Built `reports/PriceWise_Ghana_Defence.pptx` (15 slides, Ashesi template) from Bernard's deck
(#41) with `scripts/build_defence_deck.py`: one story from data to deployment, presenters in consecutive blocks
(Perfect, Bernard, Henry, Eugene) marked by a small "Presented by" tab, plain-language speaker notes. Added an
in-app reliability note for Northern markets (Bolga, Tamale, Wa), driven by `fairness.NORTHERN_REGIONS`, as a
shipped fairness mitigation. Changed the HOLD subtitle from "Better price expected next month" (contradicted the
flat forecast and the holding-loss line) to "Real chance of a big price jump, if storing is cheap".
**Challenges:** Bernard's deck had one number with no source in the repo (+2.9 AUC points from seasonality).
**Resolution:** Every slide number re-checked against `reports/*.md`; the unsourced one was dropped. Fairness
slide uses the bootstrap CIs from PR #42.
**Evidence:** deck passes `validate.py`; rendered through PowerPoint and checked slide by slide;
`pytest tests/test_explain.py tests/test_api.py` 10 passed; vitest 14 passed; ruff clean.
**Next:** Team reads their speaker notes; merge #42 and #37 after the defence.
### 2026-12-10 - Data decisions closed and report sections 1-3 (Perfect, branch feat/data-decisions)
**What we did:** Resolved issue #11. D-26 keeps the 2.39 kg-per-tuber yam estimate and keeps
flagging the rows; D-27 keeps the suspect 2023 values in the data, flagged and reported, instead of
excluding them. Updated the datasheet, data note and the data sections of `reports/report.md`
(sections 1-3 written; section 9 pre-filled from `reports/holdout.md` for Henry to check). Lesson 12.
**Challenges:** D-7 had been proposed as "exclude", but the sealed final year was scored on 9 Dec
with the data unchanged, and a later audit (`reports/monitoring.md`) shows exclusion would lower
the final-year MAE from 1.422 to 1.088 on a smaller set of 141 rows.
**How we resolved it:** Kept the data and decided on cleaning grounds, not on that gain; the audit
is cited as evidence only. The report shows the final-year result as scored.
**Decisions made:** D-26, D-27 (owner agreed 2026-12-10; team vote pending).
**Merge note (2026-12-11):** `main` moved while the PR was open and Eugene had already used D-24, D-25
and lesson 12, so these decisions are numbered D-26 and D-27 and the lesson is 16. Both sides of
every conflict were kept.
**Evidence:** `reports/v2_experiments.md` section 1 (yam sweep within 0.004 GHS/kg of last value),
`reports/monitoring.md` section 1, `docs/decision_log.md`. Documentation only; no code changed.
**Next:** team votes on D-26 and D-27; Perfect's contribution statement; teammates write report
sections 4 to 8 and 10; slides.

