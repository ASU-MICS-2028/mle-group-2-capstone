# Work log: Simple / Technical explanations (2026-12-11)

Agent: Claude Code (sub-agent) for Eugene. Branch `feat/explanations` off `origin/feat/react-app`.

## 00:21 Setup and reading
- Did: created the branch, read CLAUDE.md, `api/payload.py`, `api/main.py`, `tests/test_api.py`, the web components (`FarmerHome`, `Dashboard`, `Advice`, `SettingsPage`, `App`) and `lib/` (`data.ts` has `load/save/useStored` with try/catch). Copied `data/processed/*.csv` from the main checkout (read-only), made `.venv`, `npm ci`.
- Found: 37 advice rows in the fixture (data as of 2023-07, advice for 2023-08): cassava = no advice (6), local rice 9 sell + 1 hold (Sunyani), maize 11 sell + 1 hold (Sunyani), yam 9 sell. No "depends" rows right now. Both HOLD rows have negative net gain (the hold comes from the tuned chance-of-rise threshold), so the plain text must not promise a profit.
- Decided: the facts passed to `validate` are the advice row plus `data_as_of`, `advice_for`, `bag_kg`, so the allowed-number set can include the dates and bag size the app shows.
- Next: credentials check, then `api/explain.py`.

## 00:22 Credentials
- Did: `ant` is not installed; `ANTHROPIC_API_KEY` and `ANTHROPIC_AUTH_TOKEN` are unset; no `~/.config/anthropic` profile.
- Decided: no key requested or entered. Ship with the template fallback only; `api/explanations.json` is not generated. Eugene runs the CLI himself (command at the end of this log).
- Installed `anthropic` into `.venv` to get a real version to pin: 2.20.0 (`beta.messages.create` accepts `fallbacks`, `cache_control`, `output_config`, `betas`).

## 00:26 Backend
- Did: `api/explain.py` (`verdict_of`, `allowed`, `validate`, `template`, `facts`, `generate`, CLI `main`), wired `payload.add_explanations` (loads `api/explanations.json` if present, re-validates each saved text against the CURRENT row, else template). Pinned `anthropic==2.20.0` in `requirements.txt` only.
- Decided: the allowed-number check keeps percentages and plain numbers separate (so "GHS 15" is not accepted just because "15%" appears), always allows 10 (every card says "chance of >10% rise"), and rejects spelled-out amounts ("twenty", "percent") so an invented number cannot hide in words. Percent rounding accepts both Python `round` and round-half-up, because JS `toFixed` and Python can differ on an exact .5.
- Decided: the LLM gets only displayed values (whole GHS, "32%" strings, month names), not raw fractions, so it has nothing to re-round.
- Found: all 37 template texts pass `validate`; 47 to 59 words each. Fixture regenerated; apart from the two new fields it is identical to the committed one (checked in Python).
- Checks: `ruff` clean; `pytest tests/test_explain.py tests/test_api.py` 8 passed. Note: the `.venv/bin/pytest` launcher lost `DYLD_LIBRARY_PATH` here; `.venv/bin/python -m pytest` works.
- Next: frontend mode switch.

## 00:28 Frontend
- Did: `types.ts` gains `explanation` / `explanation_source`; `view.ts` gains `Explain`, `EXPLAIN_KEY` (`pw:explain`), `asExplain` (bad stored values fall back to simple); `App.tsx` stores it with the existing `useStored` (try/catch in `data.ts`). `Advice.tsx`: `SimpleExplain` (paragraph, "A 100kg bag now" / "Likely next month: about GHS ...", AI note only when `explanation_source === "llm"`, "Show the numbers" button -> Technical); `WhyButton` now takes the selection and in Simple shows the paragraph plus a plain caveat instead of the reasons list and reliability notes. FarmerHome and Dashboard: Simple hides the reason subtitle, range, chance pill, net-gain line and cost sliders; the data warning and "Prices as of" stay. Settings: "Explanations" fieldset with two native radios styled as 44 px pills.
- Decided: Technical has no "back to Simple" link, so it is unchanged from today; Settings is the way back. The chart stays in both modes (no jargon in it beyond the caption).
- Checks: `tsc --noEmit` clean; vitest 14 passed (2 new: default/broken storage -> simple, technical persists); build JS 81.51 + 2.20 = 83.71 KB gzipped (budget 90), CSS 5.36 KB.
- Chrome on the fixture (`VITE_USE_FIXTURE=1`): farmer Simple card for Local Rice Accra shows the template, essentials, Show the numbers, D-7 warning; clicking it shows the old Technical card (range, 21% chance, net-gain line, cost sliders); Settings radio switched back to simple and `pw:explain` updated; radio labels 44 px tall; dashboard Recommendation card in Simple looks right.
- Problem: the browser tab in the MCP group had been on `localhost:8000/#/dashboard`; I navigated it back there afterwards.

## 00:29 Docs and hand-off
- Did: D-25 (draft) in `docs/decision_log.md`, lesson 14 in `docs/lessons.md`, item 4 under model card section 6, JOURNEY entry, AI_USE_LOG row.
- Not done: no commit or push (CLAUDE.md rule 2). No LLM texts (no credentials).
- For Eugene, to generate LLM texts (about 37 short calls) after `ant auth login` or exporting `ANTHROPIC_API_KEY`:
  `DYLD_LIBRARY_PATH=$PWD/.venv/lib/python3.11/site-packages/sklearn/.dylibs .venv/bin/python -m api.explain`
  then regenerate the fixture: `DYLD_LIBRARY_PATH=$PWD/.venv/lib/python3.11/site-packages/sklearn/.dylibs .venv/bin/python -m api.payload > web/src/fixtures/bootstrap.json`, spot-read a few texts, and decide whether to commit `api/explanations.json`.
