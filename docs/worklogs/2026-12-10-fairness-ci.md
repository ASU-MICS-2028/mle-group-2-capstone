# Work log - fairness bootstrap CIs (Eugene, issue #17, with Claude Code agent)

Branch `feat/fairness-ci` from `origin/main`. Extends Bernard's audit in
`src/pricewise/fairness.py`; his sections 1-6 stay unchanged.

## 23:31 - Start
- Created the branch, read CLAUDE.md, `fairness.py`, `benchmarks.py`, the existing tests and
  `reports/fairness.md`.
- Found: `oof_regression.csv` has one row per (model, crop, market, target_month) with `abs_err`;
  `oof_warning.csv` has one row per (model, scenario, crop, market, target_month) with `rise`,
  `hold`, `net_gain`. A "series" = one (crop, market) pair. Neither file is on this laptop: they
  come from `make benchmarks`, which retrains models per fold, so it has to run on Colab.
- Started `.venv` install (Python 3.11) in the background.
- Next: design and write the bootstrap.

## 23:33 - Bootstrap design decided and written
- Decision: **resample whole (crop, market) series, separately inside each zone** (cluster /
  block bootstrap by series), 2,000 resamples, seed from `configs/config.yaml` (`random_seed`).
- Why: one series' months are autocorrelated (prices move slowly, so misses and rises bunch in
  time). Resampling single rows would pretend the ~250 Northern rows are 250 independent facts
  when they come from a few series, so the CI would be too narrow. A (series, month) cluster is
  one row in these files, so it would collapse back to row resampling: rejected. Resampling inside
  each zone keeps both zones in every draw.
- Known limits (written in the docstring): ignores shocks shared by all markets in the same month
  (the month-block bootstrap in `benchmarks.py` covers that for overall MAE, a different
  question); with few Northern series the CI is coarse and may still be a bit narrow.
- How: per-series sums (TP, FN, FP, counts, net-gain sums, abs-error sums), so a resample is just
  "series weights x sums". Same seed for every metric, so all metrics use the same resampled
  series. Point estimates equal Bernard's table values (checked in a test).
- Added to `fairness.py` (new functions only; Bernard's code untouched, 0 lines removed):
  `series_bootstrap`, `gap_table`, `group_ci_table`, `warning_series_sums`,
  `regression_series_sums`, `uncertainty_section` (section 7), `interpretation` (top section;
  every number formatted from the tables; wording branches on whether the CI excludes 0).
- Problem: ruff flagged implicit string joins inside a list (ISC004); wrapped them in brackets.
  Also made the farmer sentence handle the case where the North gap is *positive*.

## 23:35 - Tests and notebook
- New `tests/test_fairness_bootstrap.py` (synthetic, no data files): CI contains the true +0.5
  MAE gap and is identical on rerun with the same seed; whole-series test (two series, 1 row of 0
  and 99 rows of 1, so only means 0, 0.99 and 1 are possible); point estimates match
  `warning_fairness`; report text shows the CI numbers from the table.
- Found a bug in the Colab notebook: it ran `make fairness` **before** `make benchmarks`, so on a
  fresh clone the out-of-fold files would not exist yet. Reordered to `make benchmarks fairness ...`.
  The cell that displays `reports/fairness.md` was already there.
- `reports/fairness.md` NOT regenerated: the input files are not on this laptop. Its committed
  numbers stay as they are until the Colab run.
- Next: JOURNEY, AI use log, lesson, final lint + tests, commit.

## 23:36 - Docs, checks, commit
- Added JOURNEY entry (says real numbers are pending the Colab run), AI_USE_LOG row (Eugene,
  Claude Code agent), Lesson 12 "Is the gap real? Bootstrap confidence intervals".
- `ruff check src scripts tests`: all checks passed. (`api` in the requested command does not
  exist in this repo; ruff reports E902 for it, nothing else.)
- `PYTHONPATH=src pytest -q tests/`: 83 passed.
- Committed locally on `feat/fairness-ci`, not pushed.
- Next (Eugene): push, run the Colab notebook with `BRANCH = "feat/fairness-ci"`, commit the new
  `reports/fairness.md`, check the interpretation wording against the tables, open the PR.

## 00:58 (2026-12-11) - Real numbers from Colab
- Ran `make benchmarks fairness` on Colab (branch feat/fairness-ci @ 8455853, 29m30s, exit 0).
- Downloaded `reports/fairness.md` (md5 41889c33... matches Colab). Sections 1-6 identical to the
  committed version; section 7 and the interpretation are new.
- Result: North vs South/Middle recall gap -0.093, 95% CI [-0.203, 0.019] includes 0; no zone gap
  excludes 0. Per crop, yam recall 0.341 [0.259, 0.421] does not overlap maize [0.076, 0.185] or
  local rice [0.048, 0.198]: the crop difference is clear, the zone difference is not.
- Interpretation text checked against the tables: it matches.
