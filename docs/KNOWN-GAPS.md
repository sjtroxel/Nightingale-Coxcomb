# Known gaps and where the build is

Newest first. **This file governs** when it and an older doc disagree (`CLAUDE.md`).

## START HERE — where things stood, 2026-12-04 ~1:25 AM (PHASE 0 BUILD: STEPS 1-2 DONE, SAVE POINT COMMITTED)

> **Planning is closed** (`docs/planning/09`, approved 2026-12-03). The bootstrap is committed and pushed
> (`f48f5c4`, `ff5697d`). **Phase 0's scope doc is approved** (2026-12-04, his):
> `docs/phases/phase-0-scaffold-and-guardrails.md`, all five decisions made, and decision 5's dated patches applied to
> `02` §3, `01` §6, `05` §3.1 and `07` §14 (the root capped at 16 entries; `benchmark/` and `demo/` hold the two
> halves; `DATA-LICENSES.md` and the spend ledger live in `docs/`).
>
> **Phase 0's IMPLEMENTATION doc is APPROVED** (2026-12-04, his) and committed in C1 (`9600021`, pushed). **The build
> is at the end of step 2 of 11** (2026-12-04 ~1:25 AM): the toolchain (step 1) and the key check with 65 passing tests
> and nine of nine teeth breaks caught (step 2), committed by him as a **save point**, "phase 0: toolchain and key
> check (steps 1-2)" (IMPLEMENTATION doc §10, as-built note; check `git log` for its hash and whether it was pushed).
> **No hook is installed yet and no CI workflow exists**: those land in C2 at step 5. **Next: step 3** (`doctor.py`, the
> version and architecture tests), then step 4 (hooks, Makefile, CI), then step 5 (he runs `make setup`; C2).
>
> **Do not create the project's Anthropic key until Phase 0's key check is installed** (the scope doc, finding 1 and
> step 9). The bootstrap's `detect-private-key` hook does not catch API keys, and no hook is installed in this clone
> yet.
>
> **His, open:** claim `nightingale-coxcomb.vercel.app` (`09` §9 step 9). The Console steps (workspace, its monthly
> limit, the key, the starting balance) wait for the key check, above.
>
> **Calendar** (`05` §5.1): week 1 is 12/07-12/13 (Phase 0, all scope docs for Phases 1-7, the calendar check,
> Phase 1). Halfway re-plan Thursday 12/17. Arm-5 cut-or-keep Monday 12/28. Target v1.0 about 2027-01-03.

## 2026-12-04 — found while writing the Phase 0 scope doc

- **The first commit's key guard does not guard API keys.** `detect-private-key` (pre-commit-hooks v6.0.0) matches
  PEM and SSH private-key headers only. `09` §9's "the first commit guards those" holds for model files and private
  keys, not for the API key. Phase 0's first step closes it.
- **No hook has ever run here.** `.git/hooks` holds only samples and `pre-commit` is not installed, so both bootstrap
  commits went in unchecked (docs and config only). `make setup` closes it.
- **GitHub's secret scanning and push protection are on** for the repo (read through the API, 2026-12-04): a second
  layer at push, not a replacement.
- **The Console's workspace spend limit is monthly**, so it bounds each month, not the project. The ledger is the only
  project-wide total.

## What exists on disk (2026-12-03)

- `.gitignore`, `.pre-commit-config.yaml` (private keys, large files, merge conflicts; Phase 0 adds the rest),
  `.claude/settings.json` (denies `git commit`, `git push`, `git tag`).
- `CLAUDE.md`, `LICENSE` (MIT for code, CC BY 4.0 for the project's own writing; quoted sources keep their terms),
  `README.md` (placeholder: the repo description and a pointer here; the real README is his prose, Phase 7).
- `docs/planning/` `00`-`09` plus the `08a`/`08b` review records, copied 2026-12-03 from
  `job-search-headquarters/trial-finder-planning/`, which is now **frozen** as the record of how the project was
  planned. **This copy is the live one.**
- Not yet: `docs/ROADMAP.md` (from `05`), `docs/DATA-LICENSES.md` (from `01` §6), the spend ledger, the `uv` project, the
  Makefile, CI. All are Phase 0. *(2026-12-04: the `uv` project, `src/` and `tests/` with the key check now exist;
  START HERE has the current state.)*

## Open, carried from planning

- ~~`09` §6.2: his disclosure line.~~ Done at the bootstrap (12/03).
- `09` §6.3: the scheduled decisions (the open model at the Phase 2 bake-off; effort and `max_tokens` and the noise
  runs at the pilot; the cut list at the 12/17 re-plan; arm 5 on 12/28).
- `09` §4: every open check, with the phase that closes it.
