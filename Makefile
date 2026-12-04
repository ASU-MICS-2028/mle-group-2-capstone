PY ?= python
export PYTHONPATH := src

.PHONY: data check features test app lint

data:        ## download + clean -> data/processed/panel.csv
	$(PY) -m pricewise.download
	$(PY) -m pricewise.clean

check:       ## sanity report vs proposal -> reports/data_check.md
	$(PY) -m pricewise.data_check

features:    ## features + targets -> data/processed/features.csv
	$(PY) -m pricewise.features

test:
	pytest -q

app:
	streamlit run app/app.py

lint:
	ruff check src tests
