# Known gaps and where the build is

Newest first. **This file governs** when it and an older doc disagree (`CLAUDE.md`).

## START HERE — where things stood, 2026-12-03 (BOOTSTRAP: files in place, NOTHING COMMITTED YET)

> **Planning is closed** (`docs/planning/09`, approved 2026-12-03, all decisions made; the name Nightingale Coxcomb
> locked that morning). The repo was created on GitHub (public, empty) and cloned to `~/nightingale-coxcomb` on
> branch `main`. The bootstrap (`09` §9) is done on disk except three items that are his:
>
> 1. **His disclosure line** in `docs/planning/README.md` (the `DISCLOSURE LINE` placeholder), in his own words, as
>    Horizon Compact's planning README has. Before the first push.
> 2. **His two commits, in this order**, then the push (commands below). The guards go in first, on their own.
> 3. **Claim `nightingale-coxcomb.vercel.app`** as a placeholder (`09` §9 step 9). Free; his Vercel account.
>
> **Then: Phase 0's scope doc, then its IMPLEMENTATION doc** (`docs/planning/05` §5, Phase 0 row; `09` §10 lists
> its assignments), each approved before any code. Phase 0 builds `make setup` / `make doctor`, which install and
> test the pre-commit hooks; until then a fresh clone has none, and the fake-key test of `09` §9 step 2 waits for it.
>
> **Calendar** (`05` §5.1): week 1 is 12/07-12/13 (Phase 0, all scope docs for Phases 1-7, the calendar check,
> Phase 1). Halfway re-plan Thursday 12/17. Arm-5 cut-or-keep Monday 12/28. Target v1.0 about 2027-01-03.
>
> **The commits (his; one at a time):**
> - `git add .gitignore .pre-commit-config.yaml .claude/settings.json && git commit -m "bootstrap: guards"`
> - `git add -A && git status` (check: nothing under `.env`, no model files, no `data/raw/`), then
>   `git commit -m "bootstrap: planning, claude.md, license, readme"`
> - `git push -u origin main`

## What exists on disk (2026-12-03)

- `.gitignore`, `.pre-commit-config.yaml` (private keys, large files, merge conflicts; Phase 0 adds the rest),
  `.claude/settings.json` (denies `git commit`, `git push`, `git tag`).
- `CLAUDE.md`, `LICENSE` (MIT for code, CC BY 4.0 for the project's own writing; quoted sources keep their terms),
  `README.md` (placeholder: the repo description and a pointer here; the real README is his prose, Phase 7).
- `docs/planning/` `00`-`09` plus the `08a`/`08b` review records, copied 2026-12-03 from
  `job-search-headquarters/trial-finder-planning/`, which is now **frozen** as the record of how the project was
  planned. **This copy is the live one.**
- Not yet: `docs/ROADMAP.md` (from `05`), `DATA-LICENSES.md` (from `01` §6), the spend ledger, the `uv` project, the
  Makefile, CI. All are Phase 0.

## Open, carried from planning

- `09` §6.2: his disclosure line (above).
- `09` §6.3: the scheduled decisions (the open model at the Phase 2 bake-off; effort and `max_tokens` and the noise
  runs at the pilot; the cut list at the 12/17 re-plan; arm 5 on 12/28).
- `09` §4: every open check, with the phase that closes it.
