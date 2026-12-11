<h1 align="center">PriceWise Ghana</h1>

<p align="center">
  <b>ICS553 Machine Learning Essentials · Group 2 Capstone · Ashesi University</b><br>
  Next-month wholesale prices for maize, local rice, cassava and yam in 12 Ghanaian markets,<br>
  turned into a cost-based <b>sell now or hold one month</b> signal for farmer groups and aggregators.
</p>

<p align="center">
  <img alt="Python 3.11" src="https://img.shields.io/badge/python-3.11-1f4e79?style=flat-square">
  <img alt="Pipeline" src="https://img.shields.io/badge/pipeline-script--driven-2e7d32?style=flat-square">
  <img alt="Data" src="https://img.shields.io/badge/data-WFP_HDX_(CC_BY--IGO)-1f4e79?style=flat-square">
  <img alt="Holdout" src="https://img.shields.io/badge/holdout-scored_once-6a1b9a?style=flat-square">
  <!-- status:badge -->
<img alt="Issues" src="https://img.shields.io/badge/issues-8_of_10_closed-d4a72c?style=flat-square">
<!-- /status:badge -->
</p>

<p align="center">
  <a href="#at-a-glance">At a glance</a> ·
  <a href="#the-problem">Problem</a> ·
  <a href="#data">Data</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="#results">Results</a> ·
  <a href="#the-app">App</a> ·
  <a href="#reproduce-end-to-end">Reproduce</a> ·
  <a href="#repository-layout">Layout</a> ·
  <a href="#key-decisions">Decisions</a> ·
  <a href="#limitations">Limitations</a> ·
  <a href="#team">Team</a> ·
  <a href="#progress">Progress</a>
</p>

---

## At a glance

| | |
|---|---|
| **Question** | Will next month's wholesale price of this crop in this market be higher, and is it worth storing a bag for one more month? |
| **Users** | Farmer groups and aggregators deciding each month whether to sell now or hold one month. Advice only. |
| **Data** | WFP Ghana Food Prices (HDX, CC BY-IGO): 42 crop-market series, 12 markets, 9 regions, 2006 – 2023. |
| **Outputs** | (1) next month's price in GHS/kg, (2) an 80% price range around it, (3) the chance of a rise above 10%, (4) a sell-or-hold signal chosen by its cost in cedis per 100-kg bag. |
| **Final models** (D-20) | LightGBM for both the price forecast and the rise warning; split-conformal ranges (D-19). |
| **Honest headline** | On price, LightGBM **matches** the naive "next month = this month" forecast (it does not beat it). Its value is in the warning, which saved money on all five practice years but only held up under low storage costs on the final, harder year. |

| Result | Practice folds (Aug 2017 – Jul 2022) | Sealed holdout (Aug 2022 – Jul 2023, scored once) |
|---|---|---|
| Price error, LightGBM vs last value (MAE, GHS/kg) | 0.357 vs 0.358 | 1.422 vs 1.423 |
| Warning, net gain vs always sell (GHS/bag, low / high costs) | +1.818 / +1.497 | +0.159 / −1.064 |
| Warning ranking skill (AUC; 0.5 = coin flip) | 0.643 | 0.523 |
| 80% price range: share of real prices inside it | 0.802 | 0.650 |

Every number in this README is copied from a report that the code in this repo generates; the
report is linked next to it.

**New to the project?** Read [docs/lessons.md](docs/lessons.md) (plain-language lessons, one per
concept) and [JOURNEY.md](JOURNEY.md) (what we did, in order, and what went wrong).

---

## The problem

Prices of staples in Ghana swing through the year. A farmer who sells right after harvest may sell
at the bottom; one who stores may gain if prices rise, but storing costs money (storage fees,
spoilage, waiting for cash). We forecast next month and advise **sell now** or **hold one month**.

| Item | Definition |
|---|---|
| Unit of analysis | One crop in one market in one month (a "series" is one crop-market pair). |
| Regression target | Next month's wholesale price, GHS/kg. |
| Classification target | Next month's price is **more than 10%** above this month's (D-8). About 22% of months (`reports/data_check.md`: 22.3%, n = 6,935). |
| Decision | Hold one month if the predicted chance of a rise reaches a threshold; otherwise sell. |
| Cost of a wrong decision | **False hold** (held, no rise): the holding cost. **Missed rise** (sold, then it rose): the gain given up, net of holding cost. Both in GHS per 100-kg bag, from `configs/costs.yaml` (D-15), fixed **before** any threshold was chosen. |
| Crops advised | Maize, local rice, yam. **Cassava gets a forecast but no hold advice**: fresh roots spoil within days (D-16). |

Course rules we follow: classical ML first (a small neural network only as a comparator), no
personal data, everything reproducible from this README, and every member able to explain the
whole system without AI.

---

## Data

| | |
|---|---|
| **Source** | World Food Programme, *Ghana – Food Prices*, Humanitarian Data Exchange. URL in `configs/config.yaml`; checksum and retrieval date in `data/MANIFEST.json`. |
| **Licence** | CC BY-IGO. Attribute WFP / HDX when redistributing. |
| **Raw file** | 39,038 rows, Jan 2006 – Jul 2023 (`reports/data_check.md`). |
| **Kept** | Wholesale prices only (D-1) for maize, local rice, cassava, yam; series with at least 120 observed months (D-2) → 42 series in 12 markets across 9 regions. |
| **Units** | Everything converted to GHS/kg; factors in `configs/units.yaml`; each conversion logged. Yam is sold per 100 tubers, so its kg factor is an estimate (D-6, team vote pending). |
| **Known issues** | Two recording methods overlap in 2019 – 2020 (D-5); some 2023 WFP-aggregate cassava and local rice prices look implausible (D-7, team vote pending); missing months are flagged (`is_gap`) and never filled with future values (D-9). |
| **Not committed** | `data/raw/` and `data/processed/` are gitignored; `make data` downloads and rebuilds them. |

Full details: [docs/datasheet.md](docs/datasheet.md) · [data/README.md](data/README.md) ·
[reports/data_check.md](reports/data_check.md) (our figures vs the proposal, mismatches reported,
never adjusted) · [reports/diagnostics.md](reports/diagnostics.md).

---

## How it works

<p align="center">
  <img src="docs/img/walk_forward.svg" width="900" alt="Animated diagram: five walk-forward folds, each training on all earlier months and testing on the next 12, then a sealed holdout (Aug 2022 - Jul 2023) scored once">
</p>

```mermaid
flowchart LR
    A[HDX download<br/>download.py] --> B[Clean to monthly panel<br/>GHS/kg, gaps flagged<br/>clean.py]
    B --> C[Leak-safe features<br/>and targets<br/>features.py]
    C --> D[Walk-forward folds<br/>+ sealed holdout<br/>splits.py]
    D --> E[Baselines<br/>evaluate.py]
    D --> F[Price models<br/>train.py]
    D --> G[Rise warning<br/>warning.py]
    D --> H[Price ranges<br/>intervals.py]
    E & F & G & H --> I[Frozen choice D-20]
    I --> J[Holdout, once<br/>holdout.py]
    I --> K[App<br/>predict.py, app/app.py]
```

### 1. Features: only what is known at the end of month *t*
One row per crop, market and **target month** *t + 1* (`src/pricewise/features.py`, D-11):

- `lag_1`, `lag_2`, `lag_12`: the price 1, 2 and 12 months before the target month (`lag_1` is "this month's price").
- `roll_mean`, `roll_vol`: 6-month rolling mean of price and volatility of monthly changes, needing at least 3 observed months.
- `month`, `region`, `crop`, plus crop × month and region × month seasonal interactions (`splits.make_preprocessor`).
- Imputation, scaling and one-hot encoding are fitted **inside each training window only**.

Leak tests (`tests/test_features_leak.py`, `tests/test_models.py`, `tests/test_exogenous_leak.py`)
tamper with future values and check that nothing earlier changes.

### 2. Splits: time order, never shuffled
`src/pricewise/splits.py` (D-3, D-4, D-12). Dates refer to the target month.

| Fold | Train on | Test on |
|---|---|---|
| 1 | everything before Aug 2017 | Aug 2017 – Jul 2018 |
| 2 | everything before Aug 2018 | Aug 2018 – Jul 2019 |
| 3 | everything before Aug 2019 | Aug 2019 – Jul 2020 |
| 4 | everything before Aug 2020 | Aug 2020 – Jul 2021 |
| 5 | everything before Aug 2021 | Aug 2021 – Jul 2022 |
| **Holdout** | everything before Aug 2022 | **Aug 2022 – Jul 2023**, scored once after all choices were frozen |

`reports/benchmarks.md` shows why shuffling would be wrong: for LightGBM, random 5-fold cross-validation
gives an MAE of 0.159 against 0.357 walk-forward, a 55.5% understatement.

### 3. Benchmarks first
`src/pricewise/models/baselines.py`, `evaluate.py` (D-13). **Last value** (next month = this month)
and **seasonal naive** (next month = same month last year). Any model must beat last value, the
tougher of the two, to be called useful.

### 4. Price models
`src/pricewise/train.py` compares, on the same 1,487 fold rows: Ridge, Lasso, Huber, random forest,
LightGBM (L1 objective, time-ordered early stopping), per-series SARIMA(1,0,0)(1,0,0,12) and a
small (32, 16) MLP comparator (D-22). Most predict the **change** `log(next / this month)` and
rebuild the price from `lag_1`, which works better across markets with different price levels.

### 5. The sell-or-hold warning
`src/pricewise/warning.py` (D-15 to D-17). Each classifier gives the chance of a rise above 10%.
Tree models are Platt-calibrated on inner blocks inside the training window. The **threshold** is
chosen inside each training window as the one with the lowest total cedi cost on its last three
12-month blocks, separately for the low and high cost scenarios. Compared with always sell, always
hold and a calendar rule. Calibration is checked with the Brier score and a predicted-vs-observed
table.

### 6. Price ranges (conformal prediction)
`src/pricewise/intervals.py` (D-19). Inside each training window the last 12 months are forecast
from the months before them; the range half-width is the conformal quantile of those errors on the
change scale, per crop. 80% and 90% ranges. The promise assumes past and future errors behave
alike, which monthly prices do not guarantee, so coverage is **measured** on every fold and on the
holdout.

### 7. Freeze, then test once
`docs/decision_log.md` D-20 froze the models before the holdout. `src/pricewise/holdout.py` trains
on all development rows and scores the holdout; it refuses to run without `--confirm-frozen` and
refuses to overwrite `reports/holdout.md`. The result is reported whatever it is; no model was
switched afterwards.

### Glossary

| Term | Plain meaning |
|---|---|
| **MAE** | Average size of the price miss, GHS/kg. Lower is better. |
| **RMSE** | Like MAE but punishes big misses more. |
| **MASE** | MAE divided by the naive forecast's past error; below 1 beats that naive forecast. |
| **AUC** | How often the warning ranks a month that rose above one that did not. 0.5 is a coin flip, 1 is perfect. |
| **Brier score** | Average squared gap between the predicted chance and what happened. Lower means more honest chances. |
| **Net gain / bag** | Cedis gained per 100-kg bag by following the advice instead of always selling. |
| **Coverage** | Share of real prices that fell inside the range. Should be close to 80% for an 80% range. |
| **Walk-forward** | Train on the past, test on the next year, move forward, repeat. |
| **Holdout** | The final 12 months, kept sealed until every choice was frozen. |

---

## Results

### Practice folds: price forecast
[reports/models.md](reports/models.md) · 1,487 rows · GHS/kg · best MAE first.

| Model | MAE | RMSE | MASE (m=12) |
|---|---|---|---|
| lightgbm (change) | **0.357** | 0.765 | 1.239 |
| last value (reference) | 0.358 | 0.777 | 1.242 |
| huber (change) | 0.372 | 0.733 | 1.289 |
| lasso (change) | 0.375 | **0.711** | 1.307 |
| random forest (change) | 0.388 | 0.726 | 1.338 |
| sarima (change) | 0.389 | 0.774 | 1.337 |
| ridge (change) | 0.390 | 0.719 | 1.358 |
| ridge (price) | 0.400 | 0.733 | 1.384 |
| small mlp (change) | 0.418 | 0.765 | 1.442 |
| random forest (price) | 0.431 | 0.784 | 1.456 |
| seasonal naive | 0.836 | 1.321 | 2.866 |

LightGBM and last value are statistically indistinguishable (Diebold-Mariano p = 0.539,
[reports/benchmarks.md](reports/benchmarks.md)). Lasso, Ridge and the forest make fewer large
misses (lower RMSE) but more typical-size ones.

### Practice folds: sell-or-hold warning
[reports/warning.md](reports/warning.md) · 1,346 decisions (maize, local rice, yam) · GHS per 100-kg bag.

| Model | Net gain, low costs | Net gain, high costs | AUC | Brier |
|---|---|---|---|---|
| always sell | 0.000 | 0.000 | – | – |
| always hold | −17.238 | −23.403 | – | – |
| calendar rule | −0.732 | 0.000 | 0.586 | 0.163 |
| logistic regression | 1.458 | 0.314 | 0.659 | 0.153 |
| random forest | 1.020 | 0.884 | 0.620 | 0.157 |
| **lightgbm** | **1.818** | **1.497** | 0.643 | 0.155 |
| small mlp | 0.978 | 1.066 | 0.607 | 0.158 |

LightGBM's 95% bootstrap intervals for net gain are [0.40, 3.51] (low) and [0.09, 3.15] (high)
([reports/benchmarks.md](reports/benchmarks.md)); it had a lower cost than always selling in every
fold in both scenarios.

### Practice folds: price ranges
[reports/intervals.md](reports/intervals.md) · 1,487 rows.

| Model | 80% range coverage | 90% range coverage | Median width, 80% (% of forecast) |
|---|---|---|---|
| last value (reference) | 0.808 | 0.897 | 41.8 |
| ridge (change) | 0.785 | 0.899 | 37.7 |
| lightgbm (change) | 0.802 | 0.900 | 37.7 |

Coverage is close to target overall but falls in rough years (80% ranges: 0.658 – 0.673 in 2017 – 18).

### Sealed holdout: Aug 2022 – Jul 2023 (scored once)
[reports/holdout.md](reports/holdout.md) · trained on 6,922 development rows · run with Python 3.14.3 (versions recorded in the report).

| What | Result |
|---|---|
| Price forecast (260 rows) | LightGBM MAE **1.422**, last value 1.423, seasonal naive 3.311. Errors about four times the fold errors. |
| Price MAE by crop (LightGBM) | maize 0.434, yam 0.483, local rice 1.476, cassava 4.503 |
| Warning (268 decisions), low costs | net gain **+0.159** GHS/bag; local rice +2.950, maize +1.173, yam −4.341 |
| Warning, high costs | net gain **−1.064** GHS/bag (worse than always selling) |
| Warning skill | AUC 0.523, Brier 0.182 |
| 80% ranges | coverage **0.650** overall: maize 0.843, yam 0.836, cassava 0.432, local rice 0.403 |
| 90% ranges | coverage 0.746 overall |

**Reading it honestly:** the price model again matched last value; the warning kept a small gain
only under low storage costs; the ranges were too narrow for cassava and local rice, the two crops
whose 2023 prices are under review (D-7), so those results may be affected by data problems. The
holdout year was much harder than the practice years.

### Fairness and diagnostics
- **Market selection** ([reports/fairness.md](reports/fairness.md)): keeping series with 10+ years
  of data retains 3 of 22 northern markets (13.6%) against 9 of 22 southern/middle markets (40.9%),
  so the north is under-represented.
- **Latency** ([reports/benchmarks.md](reports/benchmarks.md)): 13 – 15 ms per single prediction on CPU for the
  linear models and LightGBM (random forest about 80 ms).
- **Overfitting and data adequacy**: [reports/diagnostics.md](reports/diagnostics.md).

### After the holdout (not part of the final result)
[reports/v2_experiments.md](reports/v2_experiments.md), [reports/monitoring.md](reports/monitoring.md),
D-23. Ideas tested on the practice folds only, kept separate from the frozen D-20 models: e.g. adding
major producing markets as inputs raised fold AUC from 0.643 to 0.683 and high-cost net gain to
2.07 GHS/bag. Future work, not a claim about the holdout.

### Figures
Nine figures in `reports/figures/`, indexed in [reports/FIGURES.md](reports/FIGURES.md): data
coverage and the recording switch, yam and 2023 anomalies, seasonal cycles north vs south,
regression benchmark and leakage, PR curve and calibration, threshold sweep and cedi utility,
fairness, conformal residuals and holdout, and the v2 ablation.

---

## The app

`app/app.py` (Streamlit), built on `src/pricewise/predict.py`. Designed for farmers on phones.
For a chosen crop and market it shows this month's price, next month's forecast, its 80% range,
the chance of a rise, the sell-or-hold advice under low and high storage costs, and the top
reasons behind the advice. Cassava shows a forecast but no hold advice.

- Models are fitted on development rows only, never on the holdout (D-18).
- The frozen D-20 LightGBM bundle can be exported to `artifacts/pricewise_d20_bundle.joblib`
  (`make artifacts`).
- The advice is a guide, not a guarantee: see [Limitations](#limitations).

```bash
make app        # streamlit run app/app.py
```

---

## Reproduce end to end

### 1. Set up
```bash
git clone https://github.com/ASU-MICS-2028/mle-group-2-capstone.git
cd mle-group-2-capstone
uv venv --python 3.11 .venv          # or: python3.11 -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
uv pip install -r requirements.txt   # or: pip install -r requirements.txt
```
Python 3.11 is the pinned version (D-10). Other versions run, but tree-model results can shift
slightly (seen once on the folds: random forest high-cost net gain 0.924 on the original machine
vs 0.884 on Python 3.14). No GPU needed. A Colab runner is in
`notebooks/eugene/colab_runner.ipynb`.

### 2. Run
```bash
make all        # data -> check -> features -> baseline -> train -> warn -> intervals -> diagnostics -> test
```

### 3. Every command
| Command | What it does | Writes |
|---|---|---|
| `make data` | Download from HDX, record checksum, clean to a monthly GHS/kg panel | `data/raw/`, `data/processed/panel.csv` |
| `make check` | Compare our figures with the proposal | `reports/data_check.md` |
| `make features` | Leak-safe features and targets | `data/processed/features.csv` |
| `make baseline` | Last value and seasonal naive on the folds | `reports/baseline.md` |
| `make train` | All price models vs baselines | `reports/models.md` |
| `make warn` | Sell-or-hold warning by cedi cost, with calibration | `reports/warning.md` |
| `make intervals` | Conformal price ranges and their coverage | `reports/intervals.md` |
| `make diagnostics` | Data adequacy, D-6 / D-7 audit, overfitting | `reports/diagnostics.md` |
| `make ablation` | Exchange-rate and rainfall features ablation | `reports/ablation_exogenous.md` |
| `make benchmarks` | Confidence intervals, DM tests, confusion matrices, leakage, latency | `reports/benchmarks.md` |
| `make fairness` | North vs south, crop, season and recording-regime audit | `reports/fairness.md` |
| `make figures` | Defence figures | `reports/figures/` |
| `make artifacts` | Export the frozen D-20 model bundle | `artifacts/pricewise_d20_bundle.joblib` |
| `make monitor` | D-7 audit, USD deflation, drift monitor | `reports/monitoring.md` |
| `make holdout` | **Final evaluation. Already done; it refuses to run again.** | `reports/holdout.md` |
| `make test` | All tests | – |
| `make lint` | Ruff checks | – |
| `make app` | Launch the app | – |
| `make diagram` | Redraw the animated walk-forward diagram from `configs/config.yaml` | `docs/img/walk_forward.svg` |
| `make readme` | Refresh the status sections of this README from GitHub (needs `gh`) | `README.md` |

---

## Repository layout

```
.github/            CI (tests + lint) and the README status workflow; PR template
app/app.py          Streamlit app for farmers
artifacts/          frozen D-20 LightGBM bundle (joblib)
configs/            config.yaml (data, splits, holdout dates), units.yaml, costs.yaml, proposal_figures.yaml
contributions/      one statement per member
data/               README.md, MANIFEST.json (checksum); raw/ and processed/ are generated, gitignored
docs/               datasheet.md, model_card.md, model_selection.md, decision_log.md, lessons.md, issue_cards.yaml
notebooks/<name>/   per-member notebooks (visual EDA, Colab runner); the pipeline lives in src/
reports/            every generated result (see the table below) and figures/
scripts/            update_readme.py, seed_issues.py (GitHub issue and README sync)
src/pricewise/
  download.py       HDX download + manifest           clean.py         monthly GHS/kg panel
  data_check.py     figures vs proposal               features.py      leak-safe features and targets
  splits.py         walk-forward folds, holdout       evaluate.py      baselines and error measures
  train.py          price model comparison            costs.py         cedi cost of each mistake
  warning.py        sell-or-hold warning              intervals.py     conformal price ranges
  holdout.py        one-off final evaluation          predict.py       forecast + range + advice for the app
  diagnostics.py    adequacy and overfitting          benchmarks.py    CIs, DM tests, latency
  fairness.py       subgroup audit                    exogenous.py     FX and rainfall ablation
  figures.py        defence figures                   export_model.py  frozen model bundle
  monitoring.py     drift and data audits             v2_experiments.py post-holdout research
  models/           baselines, linear (Ridge, Lasso, Huber), forest, boosting (LightGBM),
                    sarima, mlp, common (shared fit/predict)
tests/              unit, leakage, overfitting, holdout-guard and end-to-end tests
AI_USE_LOG.md  CLAUDE.md  CONTRIBUTING.md  JOURNEY.md  Makefile  requirements.txt  pyproject.toml
```

### Documents and reports

| File | What it answers |
|---|---|
| [docs/lessons.md](docs/lessons.md) | Plain-language lessons, one per concept, with "say it" lines for the defence |
| [docs/datasheet.md](docs/datasheet.md) | What the data is, how it was collected and changed, what not to use it for |
| [docs/model_card.md](docs/model_card.md) | What the final model does, how well, for whom, and its risks |
| [docs/model_selection.md](docs/model_selection.md) | Why these models were chosen |
| [docs/decision_log.md](docs/decision_log.md) | Every shared decision (D-1 to D-23) with evidence, owner and status |
| [JOURNEY.md](JOURNEY.md) | Dated log of what each member did, what went wrong and how it was fixed |
| [AI_USE_LOG.md](AI_USE_LOG.md) | Every use of an AI tool and how its output was checked |
| `reports/data_check.md` · `diagnostics.md` | Data figures vs proposal; adequacy, D-6 / D-7, overfitting |
| `reports/baseline.md` · `models.md` | Baselines; all price models on the folds |
| `reports/warning.md` · `intervals.md` | Sell-or-hold warning and calibration; price ranges and coverage |
| `reports/benchmarks.md` · `fairness.md` | CIs, significance tests, leakage, latency; subgroup audit |
| `reports/ablation_exogenous.md` · `v2_experiments.md` · `monitoring.md` | Extra features; post-holdout research; production checks |
| `reports/holdout.md` | **The final, once-only result** |

---

## Key decisions

Full text, evidence and status in [docs/decision_log.md](docs/decision_log.md). Status as of this README.

| ID | Decision | Owner | Status |
|---|---|---|---|
| D-1 | Wholesale prices only, four staples | Perfect | draft |
| D-2 | Keep series with at least 120 observed months | Perfect | draft |
| D-3 | Walk-forward (rolling-origin) validation | Bernard | draft |
| D-4 | Seal the final 12 months as the holdout | Bernard | draft |
| D-5 | Flag the recording-method switch, never merge silently | Perfect | draft |
| D-6 | Yam "100 tubers" to kg conversion | Perfect | team vote pending |
| D-7 | Suspect 2023 WFP-aggregate prices | Perfect | team vote pending |
| D-8 | A rise means more than 10% | Perfect | draft |
| D-9 | Missing months flagged, never filled from the future | Perfect | draft |
| D-10 | Python 3.11 | Eugene | draft |
| D-11 | Feature rows and clues | Bernard | draft |
| D-12 | Split details | Bernard | draft |
| D-13 | Last value is the bar to beat | Henry | **agreed** |
| D-14 | First model comparison (Ridge, forest) | Henry | **agreed** |
| D-15 | Cost assumptions per bag | Henry | **agreed** |
| D-16 | No hold advice for cassava | Henry | **agreed** |
| D-17 | Cost-based warning threshold | Henry | **agreed** |
| D-18 | App fits on development rows only | Eugene | draft |
| D-19 | Split-conformal price ranges | Henry | **agreed** |
| D-20 | Final models frozen before the holdout: LightGBM | Henry | **agreed** |
| D-21 | Price-only features for the main pipeline; FX and rainfall as ablation | Bernard | agreed |
| D-22 | scikit-learn MLP comparator; no synthetic data augmentation | Bernard | agreed |
| D-23 | Post-holdout research kept separate from D-20 | Bernard | agreed |

Open mismatches with the proposal (reported, not adjusted) are listed at the end of the decision log.

---

## Limitations

- **The price forecast does not beat the naive forecast.** It matches it, on the folds and on the holdout.
- **The warning is fragile.** It gained on every practice year but, on the holdout, lost money
  under high storage costs and was close to a coin flip at ranking rise months (AUC 0.523).
- **The ranges can be too narrow in turbulent years**, as on the holdout for cassava and local rice.
- **Costs are assumptions** (D-15) from published sources, not quotes from farmers; the
  `missed rise` vs `false hold` ratio runs opposite to the brief's assumption (see decision log).
- **Prices are nominal cedis**, so a "rise" includes inflation.
- **Data caveats**: yam conversion (D-6) and 2023 aggregates (D-7) are unresolved; northern markets
  are under-represented.
- **Scope**: four crops, 12 markets, one month ahead. Not valid for other crops or markets, or
  after shocks the training years did not contain. Advice only; a wrong "hold" costs real money.

---

## Team

<table>
  <tr>
    <td align="center" width="25%">
      <a href="https://github.com/peaElorm"><img src="https://github.com/peaElorm.png?size=120" width="80" alt="Perfect"><br><b>Perfect Elorm Avugla</b></a><br>
      <sub><code>peaElorm</code></sub><br>
      <sub>Data lead</sub>
    </td>
    <td align="center" width="25%">
      <a href="https://github.com/adjeibernardmarfo"><img src="https://github.com/adjeibernardmarfo.png?size=120" width="80" alt="Bernard"><br><b>Bernard Marfo Adjei</b></a><br>
      <sub><code>adjeibernardmarfo</code></sub><br>
      <sub>Features, validation &amp; project manager</sub>
    </td>
    <td align="center" width="25%">
      <a href="https://github.com/henryhkb"><img src="https://github.com/henryhkb.png?size=120" width="80" alt="Henry"><br><b>Henry Kofi Brandoh</b></a><br>
      <sub><code>henryhkb</code></sub><br>
      <sub>Modelling &amp; evaluation</sub>
    </td>
    <td align="center" width="25%">
      <a href="https://github.com/eugene-sew"><img src="https://github.com/eugene-sew.png?size=120" width="80" alt="Eugene"><br><b>Eugene Emmanuel Sewor</b></a><br>
      <sub><code>eugene-sew</code></sub><br>
      <sub>App, tooling &amp; fairness</sub>
    </td>
  </tr>
  <tr>
    <td valign="top"><sub><code>download.py</code>, <code>clean.py</code>, <code>data_check.py</code>, <code>datasheet.md</code>, D-6/D-7 resolution</sub></td>
    <td valign="top"><sub><code>features.py</code>, <code>splits.py</code>, <code>diagnostics.py</code>, leak &amp; overfitting tests, issue tracking</sub></td>
    <td valign="top"><sub>Final model choice (D-20), conformal ranges (<code>intervals.py</code>), calibration check, one-off holdout (<code>holdout.py</code>), model reviews</sub></td>
    <td valign="top"><sub><code>app/app.py</code>, <code>predict.py</code>, <code>fairness.py</code>, <code>model_card.md</code>, defence figures</sub></td>
  </tr>
</table>

### How we work
- Work on a branch, open a pull request, CI runs tests and lint; at least one other member reviews before merge ([CONTRIBUTING.md](CONTRIBUTING.md)).
- Review rotation: **Perfect → Bernard → Eugene → Henry → Perfect**.
- Every task ends with a [JOURNEY.md](JOURNEY.md) entry; shared decisions go in the decision log first; AI use goes in [AI_USE_LOG.md](AI_USE_LOG.md).
- AI coding agents follow [CLAUDE.md](CLAUDE.md): no future leakage, no invented numbers, no commits without the owner's approval, never edit another member's notebook.

---

## Progress

<!-- status:progress -->
Generated from GitHub on **11 Dec 2026** by `scripts/update_readme.py`.

| Workstream | Closed | Still open |
| --- | :---: | --- |
| **Data & Quality (D-6, D-7)** | ![0/1](https://img.shields.io/badge/0%2F1-closed-9aa0a6?style=flat-square) | [#11](https://github.com/ASU-MICS-2028/mle-group-2-capstone/issues/11) |
| **Features, Splits & Diagnostics** | ![2/2](https://img.shields.io/badge/2%2F2-closed-2e7d32?style=flat-square) | — |
| **Models, Calibration & Uncertainty** | ![3/3](https://img.shields.io/badge/3%2F3-closed-2e7d32?style=flat-square) | — |
| **Fairness & Subgroup Audit** | ![1/1](https://img.shields.io/badge/1%2F1-closed-2e7d32?style=flat-square) | — |
| **App & Figures** | ![1/1](https://img.shields.io/badge/1%2F1-closed-2e7d32?style=flat-square) | — |
| **Model Card, Holdout & Report** | ![1/2](https://img.shields.io/badge/1%2F2-closed-d4a72c?style=flat-square) | [#20](https://github.com/ASU-MICS-2028/mle-group-2-capstone/issues/20) ⏳ |
<!-- /status:progress -->

---

## What's left, by person

<!-- status:people -->
| Person | Open | Priority blockers | Jump to |
| --- | :---: | :---: | --- |
| **Perfect Elorm Avugla** · Data lead | 1 | 1 | [Perfect](#peaelorm) |
| **Bernard Marfo Adjei** · Features, validation & project manager | 0 | 0 | [Bernard](#adjeibernardmarfo) |
| **Henry Kofi Brandoh** · Modelling & evaluation | 0 | 0 | [Henry](#henryhkb) |
| **Eugene Emmanuel Sewor** · App, tooling & fairness | 0 | 0 | [Eugene](#eugene-sew) |
| **Everyone** · Shared capstone deliverables | 1 | 0 | [Everyone](#everyone) |

<h3 id="peaelorm">Perfect Elorm Avugla</h3>

<details>
<summary><img alt="priority blocker" src="https://img.shields.io/badge/-start_now-b03a2e?style=flat-square"> <b>#11 · Resolve D-6 (yam kg/tuber factor) and D-7 (2023 aggregate anomalies)</b></summary>

| | |
| --- | --- |
| **What** | Finalise yam unit-conversion sensitivity check and handle the 265 extreme 2023 WFP-aggregate prices (cassava, local rice) before scoring the sealed holdout. |
| **Why** | Unresolved 2023 anomalies sit directly inside the Aug 2022 - Jul 2023 holdout window and corrupt final metrics. |
| **Already done** | Diagnostics audited in reports/diagnostics.md; team votes recorded in docs/decision_log.md (D-6, D-7). |
| **Where** | `src/pricewise/clean.py, configs/units.yaml, docs/decision_log.md` |
| **Run** | `make data && make check && make diagnostics` |
| **Done when** | D-6 and D-7 are marked agreed in docs/decision_log.md and sensitivity results are logged. |

</details>

<h3 id="adjeibernardmarfo">Bernard Marfo Adjei</h3>

All assigned issues closed.

<h3 id="henryhkb">Henry Kofi Brandoh</h3>

All assigned issues closed.

<h3 id="eugene-sew">Eugene Emmanuel Sewor</h3>

All assigned issues closed.

<h3 id="everyone">Everyone</h3>

<details>
<summary><img alt="a pull request for it is open" src="https://img.shields.io/badge/-in_review-1f4e79?style=flat-square"> <b>#20 · Final sealed holdout evaluation, report, contribution statements, and slides</b></summary>

| | |
| --- | --- |
| **What** | Freeze all choices, run the single sealed holdout evaluation (Aug 2022 - Jul 2023), write final report + 4 individual contribution statements + slides. |
| **Why** | Final capstone submission and oral defence. |
| **Already done** | Holdout remains strictly sealed; contribution templates exist in contributions/. |
| **Where** | `reports/, contributions/, docs/decision_log.md, AI_USE_LOG.md` |
| **Run** | `make all` |
| **Done when** | All decisions agreed, holdout scored once, report & slides complete, and all 4 contributions filled. |

</details>
<!-- /status:people -->

---

## Licence and attribution

Code: MIT (to confirm with team). Data: World Food Programme (WFP) Ghana Food Prices via HDX
(CC BY-IGO); attribute WFP / HDX when redistributing.
