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
