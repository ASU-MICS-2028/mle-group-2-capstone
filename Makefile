# Reproduce everything from a clean clone:  make all
# Override the interpreter if needed:       make all PY=.venv/Scripts/python
PY ?= python
export PYTHONPATH := src

.PHONY: data check features baseline train warn intervals holdout diagnostics ablation benchmarks fairness figures v2 artifacts monitor diagram readme test app api lint all

data:        ## download + clean -> data/processed/panel.csv
	$(PY) -m pricewise.download
	$(PY) -m pricewise.clean

check:       ## sanity report vs proposal -> reports/data_check.md
	$(PY) -m pricewise.data_check

features:    ## leak-safe features + targets -> data/processed/features.csv
	$(PY) -m pricewise.features

baseline:    ## walk-forward baseline -> reports/baseline.md
	$(PY) -m pricewise.evaluate

train:       ## models vs baselines -> reports/models.md
	$(PY) -m pricewise.train

warn:        ## sell-or-hold warning by cost -> reports/warning.md
	$(PY) -m pricewise.warning

intervals:   ## conformal price ranges and their coverage -> reports/intervals.md
	$(PY) -m pricewise.intervals

holdout:     ## FINAL, run ONCE after D-15 and D-20 are agreed -> reports/holdout.md
	$(PY) -m pricewise.holdout --confirm-frozen

diagnostics: ## pre-run data adequacy, D-6/D-7 audit & overfitting -> reports/diagnostics.md
	$(PY) -m pricewise.diagnostics

ablation:    ## exogenous FX + NASA rainfall ablation -> reports/ablation_exogenous.md
	$(PY) -m pricewise.exogenous

benchmarks:  ## full LO4 metrics, CIs, confusion matrices, leakage & latency -> reports/benchmarks.md
	$(PY) -m pricewise.benchmarks

fairness:    ## North vs South, crop, season & regime fairness audit -> reports/fairness.md
	$(PY) -m pricewise.fairness

figures:     ## 8 publication-grade 300-DPI defence figures -> reports/figures/
	$(PY) -m pricewise.figures

v2:          ## post-holdout v2 research ablations -> reports/v2_experiments.md
	$(PY) -m pricewise.v2_experiments

artifacts:   ## export frozen D-20 LightGBM bundle -> artifacts/pricewise_d20_bundle.joblib
	$(PY) -m pricewise.export_model

monitor:     ## D-7 holdout audit, USD deflation, drift & FX breaker -> reports/monitoring.md
	$(PY) -m pricewise.monitoring

diagram:     ## animated walk-forward diagram for the README -> docs/img/walk_forward.svg
	$(PY) -m scripts.walk_forward_svg

readme:      ## rebuild README status tables from GitHub issues (needs gh)
	$(PY) -m scripts.update_readme

test:        ## unit, leakage, overfitting & synthetic e2e tests
	$(PY) -m pytest -q

app:         ## launch Streamlit app
	streamlit run app/app.py

api:         ## FastAPI: /v1/bootstrap + built web app (web/dist) on :8000
	$(PY) -m uvicorn api.main:app --reload

lint:        ## ruff static checks across src, scripts, tests, and api
	$(PY) -m ruff check src scripts tests api

all: data check features baseline train warn intervals diagnostics test
