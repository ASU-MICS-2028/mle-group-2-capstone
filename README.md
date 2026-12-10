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
<img alt="Issues" src="https://img.shields.io/badge/issues-8_of_10_closed-d4a72c?style=flat-square">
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
Generated from GitHub on **10 Dec 2026** by `scripts/update_readme.py`.

| Workstream | Closed | Still open |
| --- | :---: | --- |
| **Data & Quality (D-6, D-7)** | ![0/1](https://img.shields.io/badge/0%2F1-closed-9aa0a6?style=flat-square) | [#11](https://github.com/ASU-MICS-2028/mle-group-2-capstone/issues/11) ⏳ |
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
<summary><img alt="a pull request for it is open" src="https://img.shields.io/badge/-in_review-1f4e79?style=flat-square"> <b>#11 · Resolve D-6 (yam kg/tuber factor) and D-7 (2023 aggregate anomalies)</b></summary>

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

## Key results so far

Development metrics come from 5 expanding walk-forward folds (`Aug 2017 – Jul 2022`). The frozen `D-20` models were scored **once** on the sealed holdout (`Aug 2022 – Jul 2023`, [reports/holdout.md](reports/holdout.md)).

| Stage | Key finding | Report |
|---|---|---|
| **Data check** | 39,038 raw rows (Jan 2006 – Jul 2023), 42 series across 12 markets / 9 regions, 22.3% `>10%` monthly rise share | [reports/data_check.md](reports/data_check.md) |
| **Regression (point)** | `lightgbm (change)` MAE **0.357** is **statistically indistinguishable from a random walk** (`last value` 0.358, DM `p = 0.539`); `lasso (change)` achieves best RMSE (**0.711**). Point forecasts anchor the 80% conformal band (`80.2%` CV coverage) | [reports/models.md](reports/models.md) · [reports/intervals.md](reports/intervals.md) |
| **Sell / Hold warning** | **Primary ML contribution:** Calibrated `lightgbm` earns **+1.82 GHS/bag** (`95% CI [0.40, 3.51]`, low) and **+1.50** (`[0.09, 3.15]`, high), winning **5/5 folds** (F1-optimal `0.20` loses `-2.85 GHS/bag`) | [reports/warning.md](reports/warning.md) · [reports/benchmarks.md](reports/benchmarks.md) |
| **Sealed holdout (`D-20`)** | Under Ghana's 2022–2023 inflation shock & D-7 cassava anomalies: AUC `0.523`, net gain `+0.16` (low) / `-1.06` (high); 80% conformal coverage held on maize (`84.3%`) and yam (`83.6%`) | [reports/holdout.md](reports/holdout.md) |
| **Fairness & diagnostics** | North retains `13.6%` (3/22) vs South `40.9%` (9/22) markets; random 5-fold CV understates MAE by `55.5%`; CPU latency `13.9 ms/row` | [reports/fairness.md](reports/fairness.md) · [reports/diagnostics.md](reports/diagnostics.md) |
| **v2 & production hardening** | Spatial producing-hub stack lifts ROC-AUC `0.643 -> 0.683` and high-cost net gain `+1.50 -> +2.07 GHS/bag`; includes D-7 holdout quarantine audit, USD-deflation test, drift monitor & FX circuit breaker | [reports/v2_experiments.md](reports/v2_experiments.md) · [reports/monitoring.md](reports/monitoring.md) |
| **Defence figures & model** | 9 publication-grade 300-DPI PNGs + saved frozen D-20 bundle (`artifacts/pricewise_d20_bundle.joblib`, 123.5 KB) | [reports/FIGURES.md](reports/FIGURES.md) |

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
