PY ?= python

.PHONY: data features test app lint

data:        ## download + clean (to be implemented)
	$(PY) -m pricewise.download
	$(PY) -m pricewise.clean

features:    ## features, targets, splits (to be implemented)
	$(PY) -m pricewise.features

test:
	pytest -q

app:
	streamlit run app/app.py

lint:
	ruff check src tests
