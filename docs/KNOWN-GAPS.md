# Known gaps and where the build is

Newest first. **This file governs** when it and an older doc disagree (`CLAUDE.md`).

## START HERE — where things stood, 2026-12-07 (PHASE 1 BUILDING: STEPS 1-2 DONE, C1 READY)

> **Start the next session here.** Phase 1's IMPLEMENTATION doc (`docs/phases/phase-1-walking-skeleton-IMPLEMENTATION.md`)
> was **approved 2026-12-07 (his), D1-D3 all as recommended**. **Steps 1-2 are built** (dependencies, Punkt pinned,
> the prompt files, the sentence numbering, the request builder, the TREC-only guard, the NIH-equality tests); its
> §11a records what was built differently and why. **Next: he runs `make fetch` (downloads `punkt_tab.zip`, 4.3 MB),
> then `make check`, then commit C1; then step 3, the parser.** Step 7 opens with one question for him: the third
> spend check (§11a, last item).
>
> **Against the calendar** (`planning/05` §5.1 as patched by `docs/phases/calendar-check.md`; target v1.0 Sunday
> 2027-01-17): week 1 (12/07-12/13) holds Phase 1 then Phase 1.5. On 12/07, steps 1-2 of Phase 1's 12 are built: on
> plan. $0 spent since Phase 0 ($0.97 total).
>
> **Carried from Phase 0, now closed:** Phase 0's final commit `ca390e0` is green in CI, run `47572454697` (checked
> live 2026-12-07); every commit since, through `fe8aa72` (run `47690142787`), is green too. The 12/06 handoff's
> uncommitted files all went into `fe8aa72`.

## 2026-12-06 ~1:45 PM — scope docs and calendar done (the START HERE block as it stood)

> **Start the next session here.** Read, in order: this block; **`docs/phases/phase-1-walking-skeleton-IMPLEMENTATION.md`**
> (DRAFT, written 2026-12-06 ~1:40 PM; **three decisions for him in §14**: D1 the SDK `anthropic` 2.17.0 on API version
> `2026-10-21`, D2 the skeleton's effort `medium` and `max_tokens` 8,000, D3 every request body saved; each with a
> recommendation); the scope doc it implements, `phase-1-walking-skeleton.md`, with its amendment block items 1-10.
> **On his approval, build from §11 step 1.** Steps 9 and 10 (the first paid calls) are his, in his own terminal,
> never through Claude Code. Nothing in the doc is built yet; no Phase 1 code exists.
>
> **Report where the build stands against the calendar every session** (his, 2026-12-06: "if we end up outpacing the
> calendar that's great and if we don't that's okay just keep me apprised"). The calendar is `planning/05` §5.1 as
> patched by **the calendar check** (`docs/phases/calendar-check.md`, approved 2026-12-06): **target v1.0 Sunday
> 2027-01-17**, the full scope planned, **Phase 1 then Phase 1.5 in week 1 (12/07-12/13)**, Phase 5 Part A from
> week 1 once Punkt is pinned, re-plan Thursday 12/17, **arm 5's rule Monday 2027-01-04**. **Dates in the scope docs
> written before the check (12/28, "week 4", 2027-01-03) read through `planning/05` §5.1 as patched;** only the
> Phase 4 doc carries an amendment line for it. As of this handoff: Phase 0 and every scope doc are done in week 0,
> four or five days ahead of the plan's own calendar; $0 spent since Phase 0 ($0.97 total, the `08` review).
>
> **Uncommitted at handoff** (his choice to delay the commit): the Phase 7 scope doc and its patches (`05`, `06` §10,
> `04` §3.5, the Phase 2.5 amendment); the calendar check and its patches (`05` §5.1 and §8, `00` §8, `04` §6.1, `09`
> §6.3, `ROADMAP.md`, the Phase 4 amendment); the Phase 1 IMPLEMENTATION doc; this block. `make check` was green on
> them. One commit covers them all, or two (Phase 7; the calendar and Phase 1's doc), his call.

> **Nine scope docs exist, every phase's (two splits added 1.5 and 2.5)** (both his, 2026-12-06; `planning/05`'s status line and `ROADMAP.md` §3):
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
> - `docs/phases/phase-4-fine-tuned-arm.md`: **approved** (all five as recommended): one phase, two IMPLEMENTATION
>   docs either side of 12/28; **the 12/28 rule reads no score**; the teacher's test score first, so a teacher that does
>   not beat the base arm saves the training spend; **`07` §10.1's held-out bug fixed** (the held-out patients' teacher
>   answers are the validation set); arm 5's settings in a hashed addendum the lock accepts; RunPod: terminate, never
>   stop; the adapter as a release asset.
> - `docs/phases/phase-5-demo.md`: **approved** (all five as recommended): **Claude drafts the stories from sourced
>   fact sheets, he edits every line, and the site says how they were made** (his request); one phase, two
>   IMPLEMENTATION docs; **ClinicalTrials.gov's terms read first**, before any trial text is committed; the word check
>   over every story and explanation; **an explanation no person has read is never shown**.
> - `docs/phases/phase-6-site.md`: **approved** (all seven as recommended): one phase, two IMPLEMENTATION docs (Part A
>   the family pages, needing Phase 5's records; Part B the results and methods pages, needing Phase 3 and Phase 4 or
>   its cut); **a trial's cards in the trial's own order, and no label tally or sort on any family page** (a tally would
>   rank trials for a child); built and previewed locally, **deployed once, complete, at the close**, still `noindex`;
>   **"re-run every arm" shown by three checks** (re-scoring in CI from the committed replies, request reconstruction
>   byte for byte by a fresh session, a completeness test that every rule is on its page); the results sentences
>   Claude-drafted from `06` §5's templates and approved by him word for word, the card's fixed strings his; a
>   link-preview image carrying the notice, a cold read, his illustration idea in the previews and first to cut;
>   NCI's reuse policy re-read before the first quoted definition is committed. Committed `44098b2`.
> - `docs/phases/phase-7-writeup-and-launch.md`: **approved** (all six as recommended), **written to be re-scoped**
>   when the phase starts (results, cuts, the reviewer model and its price, model retirement dates, launch timing).
>   README, post, repo card and standing reply his words; the write-up, release notes and audit Claude-drafted and
>   reviewed by him; **order: README, write-up, audit, then the outside review, fixes, the launch checks, `noindex`
>   off, the v1.0 tag, the post last**; the review reads the own-voice pages in full and a seeded sample of trial pages,
>   inside what is left of line 7 (at least $1.00, his OpenRouter balance); README numbers tested and claims cited to
>   the audit; **GitHub issues behind a form that asks for no child's details**; dated after-launch reminders (the
>   snapshot at six months: a paid rebuild or a free "archived" notice, the notice by default; model retirement; the
>   project key revoked; balances recorded). **Not yet committed.**
>
> Phases 1, 1.5, 2.5, 3 and 5 carry dated **amendment blocks** (2026-12-06) listing what later phases need from their code,
> so those builds are not redone. **Planning patched 2026-12-06** for every decision made so far (`03` §4 lines 1 and
> 7, §4.1, §4.2, §5; `05` status, §2, §3.1 and §5's Phase 3 row and §5.1; `07` §3, §5, §6.1-§6.3, §10, §14; `06` §6.3, §10-§12, §14; `04`
> §3.2; `09` §4; *from Phase 6:* `06` §7, §8.3, §10; `05` status and §5's Phase 6 row; `09` §4's NCI row; *from Phase 7:* `05` status and §5's Phase 7 row (a correction); `06`
> §10; `04` §3.5; the Phase 2.5 amendment). **Committed and
> pushed:** `4973da1` (1, 1.5), `2446dda` (2, 2.5), `a6d7f20` (3), `5b4b455` (4, 5), `44098b2` (6, with the README and
> `DATA-LICENSES.md` status edits). **Not yet committed:** the Phase 7 doc and its patches and amendment.
>
> **Closed while scoping:** the keyless `ant` sign-in is not used (Claude Code can fall back to it and bill the
> project); no API reports the prepaid balance; prices checked live 2026-12-06 match `03`; the host has 15.7 GB of RAM
> (the export likely needs no rental); NIH's `trial_info.json` is live (1,172,415,692 bytes, 2024-05-28).
>
> **How these were written (for the next session):** the global `start-a-phase` skill is model-blocked; when he says
> "next" or "start phase N", follow the repo's own convention directly, with Phases 0-5's scope docs as the model:
> read the planning sections the phase row cites, check facts live, write findings / delivers / rules / not-in / DoD /
> prerequisites / cost / risks / decisions / left-for-IMPLEMENTATION, then on his decisions apply the dated planning
> patches and add amendment blocks to earlier phase docs for anything a later phase needs from their code. **Run hooks
> on named files only, never the whole `docs/planning/` folder** (a fixer once touched `08b`, the raw review record).
>
> **Next, in order:** his approval of the Phase 1 IMPLEMENTATION doc (and D1-D3), then its build, step by step, his
> commits after each `make check`; then Phase 1.5's IMPLEMENTATION doc.
>
> **What the calendar check read** is in `docs/phases/calendar-check.md` §2-§3 (the splits, Horizon Compact's
> measured phase lengths, the estimate of 35 to 50 days from 12/07).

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
