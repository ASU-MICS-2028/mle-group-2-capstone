# AI use log

Every member must be able to explain the whole system without AI. Log each use of an AI tool.

| Date | Member | Tool | What for | What we kept / changed | How we verified it |
|---|---|---|---|---|---|
| 2026-11-24 | | Claude Code | Repository scaffold | | |
| 2026-12-03 to 2026-12-05 | Perfect | Claude Code | Download, cleaning, data check, features, splits, baseline, ridge and random forest, tests, documentation drafts, lessons | AI-drafted; pending owner review | AI ran pytest and ruff (32 pass, 2026-12-05); leak test deliberately broken and restored; second-owner review not recorded here |
| 2026-12-05 | Perfect | Claude Code | Web search for storage, spoilage and interest figures | Nothing applied to configs yet | AI read the figures in the linked source text (see JOURNEY.md); not yet checked by a member |
| 2026-12-06 | Perfect | Claude Code | Cost configuration, cedi cost functions, rise warning models, tests, lesson 8 | AI-drafted; pending owner review | AI ran pytest and ruff (39 pass); hand-computed cost cases in `tests/test_warning.py`; costs are assumptions awaiting team check |
| 2026-12-06 | Perfect | Claude Code | Streamlit app and forecast/advice module | AI-drafted; pending owner review | AI ran pytest and ruff (41 pass) and drove the app with Streamlit's test runner (no errors); not yet opened in a browser or checked by a member |
| 2026-12-06 | Perfect | Claude Code | Drafted datasheet and data note | AI-drafted from repo reports; one unsupported north/south claim removed | Each number checked against `reports/data_check.md`, `data/processed/*.csv`, `data/MANIFEST.json` and the decision log; pending owner and second-owner review |
| 2026-12-09 | Bernard | Antigravity | Prosit 2-style README & issue automation, `diagnostics.py`, overfitting/e2e tests, seasonal interactions, LightGBM (`boosting.py`), Huber/Lasso, RF regularisation, Platt calibration | All outputs verified from real walk-forward runs; `sparse_threshold=0.0` fixed dense-array test compatibility | `ruff check src scripts tests` (0 errors); `pytest -q` (48 passed); `reports/models.md`, `reports/warning.md`, `reports/diagnostics.md` regenerated |
| 2026-12-09 | Bernard | Antigravity | Exogenous USD/GHS FX & NASA POWER rainfall ablation (`exogenous.py`, `test_exogenous_leak.py`) | Kept `Price only` as primary LightGBM pipeline based on out-of-sample walk-forward results | `ruff check src scripts tests` (0 errors); `pytest -q` (50 passed); `reports/ablation_exogenous.md` generated |
| 2026-12-09 | Bernard | Antigravity | Per-series SARIMA (`models/sarima.py`) and small MLP comparator (`models/mlp.py`) | Pinned `statsmodels==0.15.0`; verified causal Kalman filtering with zero future leakage | `ruff check src scripts tests` (0 errors); `pytest -q` (all passed); `reports/models.md` and `reports/warning.md` regenerated |
| 2026-12-09 | Bernard | Antigravity | Full LO4 benchmarks (`benchmarks.py`) and LO5 fairness audit (`fairness.py`) with unit tests | All metrics computed from walk-forward OOF predictions; holdout untouched | `ruff check src scripts tests` (0 errors); `pytest -q` (54 passed); `reports/benchmarks.md` and `reports/fairness.md` generated |
