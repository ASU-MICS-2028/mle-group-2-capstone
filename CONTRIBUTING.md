# Contributing

- Work on a branch; open a pull request; at least one other member reviews before merge.
- Personal notebooks go in `notebooks/<name>/`. Reusable code goes in `src/pricewise/` with a test in `tests/`.
- Time-ordered splits only. Features use data up to month t; targets are month t+1. Never fill gaps from future values.
- No personal data. Do not commit raw or processed data.
- Pinned versions live in `requirements.txt`; update it when you add a dependency.
- Update `JOURNEY.md` (what you did, challenges, fixes) before every pull request and after each task. AI agents are told this in `CLAUDE.md`.
- Log AI use in `AI_USE_LOG.md`. Log decisions in `docs/decision_log.md`.
- Run `make test` and `make lint` before pushing.
