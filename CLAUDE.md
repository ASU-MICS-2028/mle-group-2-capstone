# Instructions for AI coding agents working in this repo

These apply to every team member's agent (Claude Code or any other). Read them first.

1. **Keep `JOURNEY.md` current.** Before any pull request is opened, and whenever a task finishes,
   append an entry (template inside the file): what was done, challenges, how they were resolved,
   decisions (link `docs/decision_log.md` D-n), evidence, next steps. Newest entry at the bottom.
   Never delete or rewrite other people's entries; add a correction entry instead.
2. **No commit or push without the owning member's explicit approval.** Never rewrite git history.
3. **Never edit another member's notebook** (`notebooks/<name>/`).
4. **Do not invent numbers, URLs, file names or PR numbers.** Every number in a report must be
   produced by code in this repo. Report mismatches with the proposal; never change a number to
   match it.
5. **No future leakage.** Features use months up to t only; targets are month t+1; never fill
   gaps with future values; scaling/imputation is fitted inside each training window only. The
   final 12 months (Aug 2022 - Jul 2023) are never used for tuning.
6. **Record shared decisions** in `docs/decision_log.md` before others build on them.
7. **Log AI use** in `AI_USE_LOG.md`: date, member, tool, what for, what was checked and how.
8. Raw and processed data are not committed. No personal data.
9. When a new concept is built, add a dated plain-language lesson to `docs/lessons.md`.
