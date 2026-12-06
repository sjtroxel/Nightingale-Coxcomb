# Known gaps and where the build is

Newest first. **This file governs** when it and an older doc disagree (`CLAUDE.md`).

## START HERE — where things stood, 2026-12-06 ~10:15 AM (SCOPE DOCS 1-3 APPROVED; NEXT, PHASE 4'S)

> **Four scope docs exist, from two splits** (both his, 2026-12-06; `planning/05`'s status line and `ROADMAP.md` §3):
> - `docs/phases/phase-1-walking-skeleton.md`: **approved** (the run path; committed `4973da1`);
> - `docs/phases/phase-1.5-score-and-publish.md`: **approved** (the scorer, the 0.873 check, the first page;
>   committed `4973da1`);
> - `docs/phases/phase-2-test-set-and-local-model.md`: **approved** (all seven decisions as recommended);
> - `docs/phases/phase-2.5-pilot-and-tag.md`: **approved**. **No `low` effort** (his: "I've heard bad things about
>   low"): the pilot runs `medium` and `high`, and the official level is `high` if it passes both tests written before
>   the pilot, else `medium`; the lock freezes the instrument including the label reader, official runs are accepted
>   from any commit whose frozen files match it, and official scoring runs from a checkout of the tag; `max_tokens` is
>   sized for the test set's largest call.
> - `docs/phases/phase-3-official-runs.md`: **approved** (all five as recommended): **the whole analysis moves into
>   Phase 1.5**, before the lock; the rest of v1's spend is projected and any cut decided before the first official
>   batch; a third spend check against the $19 workspace and $20 organization monthly limits; a request with no reply
>   after 3 retries counts as "no reply"; no results page until Phase 6.
>
> Phases 1, 1.5 and 2.5 carry dated **amendment blocks** (2026-12-06) listing what later phases need from their code,
> so those builds are not redone. **Planning patched 2026-12-06** for every decision made so far (`03` §4 lines 1 and
> 7, §4.1, §4.2, §5; `05` status, §2, §3.1 and §5's Phase 3 row; `07` §5, §6.1-§6.3, §14). **The Phase 3 doc and its
> patches are not yet committed.**
>
> **Closed while scoping:** the keyless `ant` sign-in is not used (Claude Code can fall back to it and bill the
> project); no API reports the prepaid balance; prices checked live 2026-12-06 match `03`; the host has 15.7 GB of RAM
> (the export likely needs no rental); NIH's `trial_info.json` is live (1,172,415,692 bytes, 2024-05-28).
>
> **Next, in order** (`planning/05` §5): **the scope docs for Phases 4-7, one at a time**, then **the calendar check**, then the first IMPLEMENTATION doc and build. No code for any phase before every
> scope doc is approved.
>
> **Carried into the scope docs:**
> - **Phase 4:** **arm 5's 12/28 cut-or-keep as a rule on schedule and cost, written in its scope doc, never a
>   judgment on arm 4's score** (Phase 3 decision 2); arm 5's teacher sample and training settings as a dated, hashed addendum before training, never a
>   change to `eval-v1` (Phase 2.5 finding 7); the export path Phase 2 settles is the one used on the rented machine.
> - **Phase 7:** ClinicalTrials.gov's current terms (`DATA-LICENSES.md`); removing `noindex` after every page is read.
>
> **Calendar** (`planning/05` §5.1): week 1 is 12/07-12/13. Two splits added two scope docs. Halfway re-plan Thursday
> 12/17. Arm-5 cut-or-keep Monday 12/28. Target v1.0 about 2027-01-03.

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
