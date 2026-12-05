# Known gaps and where the build is

Newest first. **This file governs** when it and an older doc disagree (`CLAUDE.md`).

## START HERE — where things stood, 2026-12-05 ~3:30 PM (PHASE 0 BUILD: STEPS 1-7 DONE; C2 PUSHED; C3 READY)

> **Planning is closed** (`docs/planning/09`, approved 2026-12-03). The bootstrap is committed and pushed
> (`f48f5c4`, `ff5697d`). **Phase 0's scope doc is approved** (2026-12-04, his):
> `docs/phases/phase-0-scaffold-and-guardrails.md`, all five decisions made, and decision 5's dated patches applied to
> `02` §3, `01` §6, `05` §3.1 and `07` §14 (the root capped at 16 entries; `benchmark/` and `demo/` hold the two
> halves; `DATA-LICENSES.md` and the spend ledger live in `docs/`).
>
> **Phase 0's IMPLEMENTATION doc is APPROVED** (2026-12-04, his) and committed in C1 (`9600021`, pushed). Steps 1-2
> (the toolchain; the key check, 65 tests, nine of nine teeth breaks caught) were committed by him as a **save point**,
> `4cb8c0a`, "phase 0: toolchain and key check (steps 1-2)", and pushed. **Steps 3-4 are done, not committed**
> (2026-12-05): the doctor and the version and architecture tests (92 tests; eleven of eleven teeth breaks caught),
> then `.pre-commit-config.yaml`, the `Makefile` and `.github/workflows/ci.yml`. `CI=true make check` is green; plain
> `make check` fails on "hooks not installed", as it must until step 5 (IMPLEMENTATION doc §11, steps 3-4).
> `ledger-check`, `manifest-check` and `fetch` join the Makefile with their code at steps 6-7 (step 4's note).
> **Step 5:** he ran `make setup` (both hooks installed in this clone, doctor green); Claude's by-hand check of the
> installed hooks passed (a staged fake and a fake in a message both refused, nothing printed) and `make keys` is clean
> over the whole history. **C2 is committed (`d6708ec`, through the hooks) and pushed alone; CI's first run is green**
> (run `47543154244`, 16 s; 92 tests, both key scans clean, doctor skipped by name). **The key check is now installed**,
> so the Console steps (step 10) are no longer blocked by it; they still wait for step 10 itself. **Step 6 is done, not
> committed** (2026-12-05): `fetch.py`, `benchmark/inputs/manifest.toml` (eleven files, pinned), `test_fetch.py`
> (146 tests in all), the `.gitignore` move to `benchmark/inputs/raw/`, `make fetch` and `make manifest-check`; DoD 5
> passed from empty and altered (IMPLEMENTATION doc §11, step 6). The inputs are on this laptop, ignored by git.
> **Step 7 is done, not committed** (2026-12-05): `ledger.py`, `test_ledger.py`, `docs/spend-ledger.csv` (the $0.97
> row); 200 tests; `make check` now runs `ledger-check` and `manifest-check`, as planned. **Next: he commits C3**
> (steps 6-7), then **step 8**, the docs (`ROADMAP.md`, `DATA-LICENSES.md`, `guardrails-explained.md`, the README
> line), and C4.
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
