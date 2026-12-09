<h1 align="center">PriceWise Ghana</h1>

<p align="center">
  <b>ICS553 Machine Learning Essentials · Group 2 Capstone · Ashesi University</b><br>
  Predicting monthly wholesale staple prices (maize, local rice, cassava, yam) across 12 Ghanaian markets<br>
  and delivering a cost-calibrated <b>Sell vs. Hold</b> signal for farmer cooperatives.
</p>

<p align="center">
  <img alt="Python 3.11" src="https://img.shields.io/badge/python-3.11-1f4e79?style=flat-square">
  <img alt="CI" src="https://img.shields.io/badge/pipeline-script--driven-2e7d32?style=flat-square">
  <img alt="Data" src="https://img.shields.io/badge/data-WFP_HDX_(CC_BY--IGO)-1f4e79?style=flat-square">
  <!-- status:badge -->
<img alt="Issues" src="https://img.shields.io/badge/issues-0_of_10_closed-d4a72c?style=flat-square">
<!-- /status:badge -->
</p>

<p align="center">
  <a href="#team">Team</a> ·
  <a href="#progress">Progress</a> ·
  <a href="#whats-left-by-person">What's left</a> ·
  <a href="#key-results-so-far">Results</a> ·
  <a href="#reproduce-end-to-end">Reproduce</a> ·
  <a href="#repository-layout">Structure</a>
</p>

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
    <td valign="top"><sub><code>models/</code> (Ridge, Lasso, RF, LightGBM, SARIMA, small NN), calibration, <code>evaluate.py</code>, <code>warning.py</code></sub></td>
    <td valign="top"><sub><code>app/app.py</code>, <code>predict.py</code>, <code>fairness.py</code>, <code>model_card.md</code>, defence figures</sub></td>
  </tr>
</table>

Review rotation: **Perfect → Bernard → Eugene → Henry → Perfect**. Notebooks (`notebooks/<name>/`) are strictly for visual EDA; every pipeline stage is a testable Python module under `src/pricewise/`.

**New to the project?** Read [docs/lessons.md](docs/lessons.md) and [JOURNEY.md](JOURNEY.md) first.

---

## Progress

<!-- status:progress -->
Generated from GitHub on **09 Dec 2026** by `scripts/update_readme.py`.

| Workstream | Closed | Still open |
| --- | :---: | --- |
| **Data & Quality (D-6, D-7)** | ![0/1](https://img.shields.io/badge/0%2F1-closed-9aa0a6?style=flat-square) | [#11](https://github.com/ASU-MICS-2028/mle-group-2-capstone/issues/11) |
| **Features, Splits & Diagnostics** | ![0/2](https://img.shields.io/badge/0%2F2-closed-9aa0a6?style=flat-square) | [#12](https://github.com/ASU-MICS-2028/mle-group-2-capstone/issues/12) [#13](https://github.com/ASU-MICS-2028/mle-group-2-capstone/issues/13) |
| **Models, Calibration & Uncertainty** | ![0/3](https://img.shields.io/badge/0%2F3-closed-9aa0a6?style=flat-square) | [#14](https://github.com/ASU-MICS-2028/mle-group-2-capstone/issues/14) [#15](https://github.com/ASU-MICS-2028/mle-group-2-capstone/issues/15) [#16](https://github.com/ASU-MICS-2028/mle-group-2-capstone/issues/16) |
| **Fairness & Subgroup Audit** | ![0/1](https://img.shields.io/badge/0%2F1-closed-9aa0a6?style=flat-square) | [#17](https://github.com/ASU-MICS-2028/mle-group-2-capstone/issues/17) |
| **App & Figures** | ![0/1](https://img.shields.io/badge/0%2F1-closed-9aa0a6?style=flat-square) | [#18](https://github.com/ASU-MICS-2028/mle-group-2-capstone/issues/18) |
| **Model Card, Holdout & Report** | ![0/2](https://img.shields.io/badge/0%2F2-closed-9aa0a6?style=flat-square) | [#19](https://github.com/ASU-MICS-2028/mle-group-2-capstone/issues/19) [#20](https://github.com/ASU-MICS-2028/mle-group-2-capstone/issues/20) |
<!-- /status:progress -->

---

## What's left, by person

<!-- status:people -->
| Person | Open | Priority blockers | Jump to |
| --- | :---: | :---: | --- |
| **Perfect Elorm Avugla** · Data lead | 1 | 1 | [Perfect](#peaelorm) |
| **Bernard Marfo Adjei** · Features, validation & project manager | 2 | 1 | [Bernard](#adjeibernardmarfo) |
| **Henry Kofi Brandoh** · Modelling & evaluation | 3 | 2 | [Henry](#henryhkb) |
| **Eugene Emmanuel Sewor** · App, tooling & fairness | 3 | 1 | [Eugene](#eugene-sew) |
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

<details>
<summary><img alt="priority blocker" src="https://img.shields.io/badge/-start_now-b03a2e?style=flat-square"> <b>#12 · Add crop x month / region x month seasonal interactions and L1/Huber diagnostics</b></summary>

| | |
| --- | --- |
| **What** | Upgrade features.py with cyclical seasonality and crop/region seasonal interactions, plus pre-run overfitting and data-adequacy checks. |
| **Why** | Linear models currently share one seasonality curve across all 4 crops and lose to last-value on MAE (0.400 vs 0.358). |
| **Already done** | Leak-safe lag/rolling features, walk-forward splits, and leak tests are merged on main. |
| **Where** | `src/pricewise/features.py, src/pricewise/splits.py, src/pricewise/diagnostics.py, tests/test_overfitting_and_e2e.py` |
| **Run** | `make features && make diagnostics && make test` |
| **Done when** | Leak tests and overfitting tests pass, and reports/diagnostics.md is committed. |

</details>
<details>
<summary><img alt="not started" src="https://img.shields.io/badge/-to_do-9aa0a6?style=flat-square"> <b>#13 · Exogenous macro & climate ablation (BoG USD/GHS FX + CHIRPS rainfall)</b></summary>

| | |
| --- | --- |
| **What** | Test whether lagged Bank of Ghana USD/GHS exchange rate and regional CHIRPS rainfall improve walk-forward MAE/PR-AUC. |
| **Why** | 2022-2023 inflation and cedi depreciation drove price spikes that past prices alone cannot foresee. |
| **Already done** | Core price-only feature pipeline is merged. |
| **Where** | `src/pricewise/features.py, notebooks/bernard/` |
| **Run** | `make features && make train` |
| **Done when** | Controlled ablation table (Price-only vs +FX vs +Rainfall) is reported; features kept only if they win out-of-sample. |

</details>

<h3 id="henryhkb">Henry Kofi Brandoh</h3>

<details>
<summary><img alt="priority blocker" src="https://img.shields.io/badge/-start_now-b03a2e?style=flat-square"> <b>#14 · Implement LightGBM (boosting.py) and Lasso / Huber regression</b></summary>

| | |
| --- | --- |
| **What** | Implement LightGBM with L1/Huber objective and early stopping inside each training fold, plus Lasso/Huber linear comparators. |
| **Why** | Current Ridge and Random Forest do not yet beat the last-value baseline on MAE (0.358). |
| **Already done** | Stub exists at src/pricewise/models/boosting.py; Ridge and RF comparison is in reports/models.md. |
| **Where** | `src/pricewise/models/boosting.py, src/pricewise/models/linear.py, requirements.txt` |
| **Run** | `make train` |
| **Done when** | LightGBM runs cleanly on all 5 walk-forward folds and is reported in reports/models.md. |

</details>
<details>
<summary><img alt="not started" src="https://img.shields.io/badge/-to_do-9aa0a6?style=flat-square"> <b>#15 · Implement SARIMA per-series benchmark and small PyTorch MLP comparator</b></summary>

| | |
| --- | --- |
| **What** | Implement SARIMA in models/sarima.py and a small regularized MLP comparator (PyTorch/Lightning) obeying the classical-ML-primary rule. |
| **Why** | Both SARIMA and a small neural network comparator were committed in the proposal. |
| **Already done** | Stub exists at src/pricewise/models/sarima.py. |
| **Where** | `src/pricewise/models/sarima.py, src/pricewise/models/` |
| **Run** | `make train` |
| **Done when** | SARIMA and small NN comparator are evaluated on the exact same 1,487 walk-forward rows. |

</details>
<details>
<summary><img alt="priority blocker" src="https://img.shields.io/badge/-start_now-b03a2e?style=flat-square"> <b>#16 · Calibrate rise probabilities (Platt/Isotonic) and add conformal prediction intervals</b></summary>

| | |
| --- | --- |
| **What** | Calibrate classifier probabilities strictly out-of-fold before cost thresholding, and replace heuristic intervals with split/rolling conformal prediction. |
| **Why** | Random Forest has higher AUC than Logistic Regression (0.644 vs 0.630) yet loses money due to probability miscalibration. |
| **Already done** | Cost-based thresholding and economic net-gain backtest are in src/pricewise/warning.py. |
| **Where** | `src/pricewise/warning.py, src/pricewise/predict.py, reports/warning.md` |
| **Run** | `make warn` |
| **Done when** | Brier score, calibration check, and empirical conformal interval coverage are reported. |

</details>

<h3 id="eugene-sew">Eugene Emmanuel Sewor</h3>

<details>
<summary><img alt="priority blocker" src="https://img.shields.io/badge/-start_now-b03a2e?style=flat-square"> <b>#17 · Implement subgroup fairness & geographic audit (fairness.py)</b></summary>

| | |
| --- | --- |
| **What** | Audit MAE, MASE, Recall, False-Hold Rate, and Net GHS utility by region (North vs South), crop, season, and source_method, plus market selection bias. |
| **Why** | Ensures PriceWise Ghana does not systematically lose money for northern/rural farmer cooperatives. |
| **Already done** | Stub exists at src/pricewise/fairness.py. |
| **Where** | `src/pricewise/fairness.py, reports/fairness.md` |
| **Run** | `python -m pricewise.fairness` |
| **Done when** | Subgroup table with bootstrap confidence intervals is generated and linked in the report. |

</details>
<details>
<summary><img alt="evidence exists, owner must finish" src="https://img.shields.io/badge/-partly_done-d4a72c?style=flat-square"> <b>#18 · Polish Streamlit app with conformal range, cost sensitivity, and figures pack</b></summary>

| | |
| --- | --- |
| **What** | Display calibrated rise probability, conformal forecast band, plain-language sell/hold explanation, and generate defence figures in reports/figures/. |
| **Why** | Delivers the user-facing app and publication-grade visual evidence for the report and presentation. |
| **Already done** | Working v1 Streamlit app is merged in app/app.py and src/pricewise/predict.py. |
| **Where** | `app/app.py, src/pricewise/predict.py, reports/figures/` |
| **Run** | `make app` |
| **Done when** | App runs cleanly end to end and all report figures are saved in reports/figures/. |

</details>
<details>
<summary><img alt="not started" src="https://img.shields.io/badge/-to_do-9aa0a6?style=flat-square"> <b>#19 · Complete Model Card (docs/model_card.md)</b></summary>

| | |
| --- | --- |
| **What** | Fill in intended use, out-of-scope uses, metrics across subgroups, caveats (yam conversion, 2023 anomalies, cassava exclusion), and ethical risks. |
| **Why** | Required capstone deliverable. |
| **Already done** | Template exists at docs/model_card.md; docs/datasheet.md is already filled. |
| **Where** | `docs/model_card.md` |
| **Run** | `make test` |
| **Done when** | docs/model_card.md has zero TODO placeholders and cites verified report numbers. |

</details>

<h3 id="everyone">Everyone</h3>

<details>
<summary><img alt="not started" src="https://img.shields.io/badge/-to_do-9aa0a6?style=flat-square"> <b>#20 · Final sealed holdout evaluation, report, contribution statements, and slides</b></summary>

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

## Key results so far

All metrics below are **walk-forward development folds only** (`Aug 2017 – Jul 2022`, 5 × 12-month folds). The final 12 months (`Aug 2022 – Jul 2023`) remain **strictly sealed**.

| Stage | Key finding | Report |
|---|---|---|
| **Data check** | 39,038 raw rows (Jan 2006 – Jul 2023), 42 series across 12 markets / 9 regions, 22.3% `>10%` monthly rise share | [reports/data_check.md](reports/data_check.md) |
| **Regression** | `lightgbm (change)` beats `last value` on MAE (**0.357** vs 0.358) and RMSE (**0.765** vs 0.777); `lasso (change)` achieves best RMSE (**0.711**) | [reports/models.md](reports/models.md) |
| **Sell / Hold warning** | Calibrated `lightgbm` earns **+1.82 GHS/bag** (low) and **+1.50 GHS/bag** (high), beating `always sell` in **5/5 folds** and all 3 crops | [reports/warning.md](reports/warning.md) |
| **Pre-run diagnostics** | Data adequacy, D-6 yam overlap confounding, D-7 2023 anomalies, and train-vs-val overfitting checks | [reports/diagnostics.md](reports/diagnostics.md) |

---

## Course rules & modelling principles

- **Classical ML primary:** Classical ML only; a small neural network is allowed as a comparator only.
- **Zero future leakage:** Features use months `<= t` only; targets are `t+1`; gaps are flagged (`is_gap`), never filled from future values; scaling, imputation, and thresholds are fitted inside each training window only.
- **Cost-first decisions:** Warning thresholds are chosen from GHS holding/spoilage costs (`configs/costs.yaml`), never accuracy. Fresh cassava gets no hold advice (`D-16`).
- **No personal data.** Every member must be able to explain the full system end to end without AI.

---

## Reproduce end to end

```bash
uv venv --python 3.11 .venv && .venv\Scripts\activate   # or: source .venv/bin/activate
uv pip install -r requirements.txt
make all        # download -> clean -> check -> features -> baseline -> train -> warn -> diagnostics -> test
make app        # launch Streamlit app
make lint       # ruff checks across src, scripts, and tests
```

---

## Repository layout

```
data/raw/         untouched HDX download (gitignored; checksum in data/MANIFEST.json)
data/processed/   generated panel, features, conversion & overlap logs (gitignored)
src/pricewise/    download.py, clean.py, data_check.py, features.py, splits.py,
                  models/, evaluate.py, costs.py, warning.py, diagnostics.py,
                  predict.py, fairness.py
scripts/          update_readme.py, seed_issues.py (GitHub issue & README sync)
configs/          config.yaml, units.yaml, costs.yaml, proposal_figures.yaml
notebooks/        visual EDA only — one folder per member (notebooks/<name>/)
app/              Streamlit app (app/app.py)
tests/            unit, leakage, overfitting, and synthetic end-to-end tests
docs/             datasheet.md, model_card.md, decision_log.md, issue_cards.yaml, lessons.md
reports/          data_check.md, baseline.md, models.md, warning.md, diagnostics.md, figures/
contributions/    one half-page statement per member
```

---

## Licence and attribution

Code: MIT (to confirm with team). Data: World Food Programme (WFP) Ghana Food Prices via HDX (`CC BY-IGO`); attribute WFP / HDX when redistributing.
