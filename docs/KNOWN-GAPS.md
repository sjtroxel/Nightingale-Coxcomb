# Known gaps and where the build is

Newest first. **This file governs** when it and an older doc disagree (`CLAUDE.md`).

## START HERE — where things stood, 2026-12-06 ~9:15 AM (PHASE 1 SPLIT; SCOPE DOCS 1 AND 1.5 APPROVED; NEXT, PHASE 2'S)

> **Phase 1 is split** (his, 2026-12-06): **Phase 1 `walking-skeleton`** (the run path) and **Phase 1.5
> `score-and-publish`** (the scorer, the 0.873 check, the first page). Both scope docs are **approved** (his, 2026-12-06):
> `docs/phases/phase-1-walking-skeleton.md` (all eight decisions made 2026-12-06) and
> `docs/phases/phase-1.5-score-and-publish.md` (both decisions as recommended: he deploys by hand with the Vercel CLI;
> a first word check over the page's own text starts in 1.5). Recorded in `planning/05`'s status line and `ROADMAP.md` §3.
>
> **Planning patched 2026-12-06** (his decisions on the Phase 1 doc): `planning/03` §4 line 1 is "skeleton and pilot",
> cap unchanged; `planning/03` §4.1 the balance is read now and then (a fresh reading when the last is over 7 days old
> or a batch's worst case is over half the balance); `planning/07` §5 no fallback for any arm, §6.1 and §6.3 a refusal
> counts as wrong, as its own kind.
>
> **Closed by the Phase 1 scope doc:** the keyless `ant` sign-in works, but it is **not used** here (Claude Code can
> fall back to it and bill the project); the key is typed into the runner's hidden prompt before each paid run. No API
> reports the prepaid balance; the ledger and his Console readings are the source. Prices checked live 2026-12-06 match
> `planning/03`.
>
> **Next, in order** (`planning/05` §5): **the scope docs for Phases 2-7, one at a time**, then **the calendar check** (it may order Phases 1 and 1.5 either way; 1.5 does not depend on 1), then the
> first IMPLEMENTATION doc and build. No Phase 1 or 1.5 code before every scope doc is approved.
>
> **Carried into the scope docs:**
> - **Phase 2:** whether the 210 test prompts use the label file's own numbered notes or an nltk re-split (Phase 1
>   finding 6); whether the API reports thinking tokens separately, which the pilot needs (Phase 1's saved `usage`
>   objects will show).
> - **Phase 2 or 3:** the $10.85 balance will not cover every Anthropic line; the runner says when a batch's worst case
>   needs a top-up, never past $19.78.
> - **Phase 7:** ClinicalTrials.gov's current terms (`DATA-LICENSES.md`); removing `noindex` after every page is read.
>
> **Calendar** (`planning/05` §5.1): week 1 is 12/07-12/13 (the scope docs, the calendar check, Phase 1). The split
> added one scope doc. Halfway re-plan Thursday 12/17. Arm-5 cut-or-keep Monday 12/28. Target v1.0 about 2027-01-03.

## 2026-12-05 ~3:45 PM — Phase 0 closed (the START HERE block as it stood)

> **Phase 0 is closed** (2026-12-05): all eleven steps done, DoD 1-9 met with evidence
> (`docs/phases/phase-0-scaffold-and-guardrails-IMPLEMENTATION.md` §12a), **$0 spent**. Commits: C1 `9600021`, the save
> point `4cb8c0a`, C2 `d6708ec` (CI's first run green, `47543154244`), C3 `6366cb7` (green, `47566983549`), then **one
> final commit of his holding C4 (the docs), C5 (the balance row) and the close**. **Check `git log` for its hash and
> record its CI run in the first Phase 1 commit.**
>
> **In place now:** the key check on every commit and message, and over the whole history in `make check` and CI;
> `make setup` / `make doctor`; `make check` identical to CI; the eleven benchmark inputs pinned and on this laptop
> (`make fetch`); the spend ledger ($0.97 charged, $10.85 Anthropic balance on 2026-12-05); `docs/ROADMAP.md`,
> `docs/DATA-LICENSES.md`, `docs/guardrails-explained.md`. **The project's Anthropic key exists** (workspace
> `nightingale-coxcomb`, monthly limit $19, in his password manager; nothing reads it until Phase 1).
> `nightingale-coxcomb.vercel.app` is claimed as a placeholder (`~/nightingale-coxcomb-placeholder/`, outside the repo).
>
> **Next, in order** (`05` §5): **the scope docs for Phases 1-7, one at a time, each approved** (the `start-a-phase`
> skill), then **the calendar check** (`05` §5.1), then Phase 1's IMPLEMENTATION doc and build. No Phase 1 code before
> all seven scope docs are approved.
>
> **Carried into the scope docs:**
> - **Phase 1:** the Console's new keyless sign-in (`ant` CLI): does the SDK read it, and does it stay inside the
>   workspace and its limit? Checked live then; until then the plan's API key stands. The placeholder site is replaced.
> - **Phase 2 or 3:** the $10.85 balance will not cover every Anthropic line; the runner says when a batch's worst case
>   needs a top-up, never past $19.78.
> - **Phase 7:** ClinicalTrials.gov's current terms (`DATA-LICENSES.md`).
>
> **Calendar** (`05` §5.1): week 1 is 12/07-12/13 (all scope docs for Phases 1-7, the calendar check, Phase 1). Phase 0
> landed in week 0, ahead of the calendar. Halfway re-plan Thursday 12/17. Arm-5 cut-or-keep Monday 12/28. Target v1.0
> about 2027-01-03.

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
