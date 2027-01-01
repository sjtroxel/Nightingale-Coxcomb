# ROADMAP — Nightingale Coxcomb

This file has the version spine, the split history and the local toolchain. The design itself lives in
`docs/planning/` (`00` through `09`), which stays the authority for every design decision; `05` §5 is the plan this
file tracks. This file says where the build is against that design. Open items and the next step live in
`docs/KNOWN-GAPS.md` (its START HERE block), not here.

**Planning closed 2026-12-03** (`planning/09`, approved). From here, a design change is either a dated patch to the
planning doc it belongs in (noted in that doc's status line) or phase work.

## 1. The priority stack

Stated once, from `planning/09` §2, because it settles arguments when two pieces of work compete for a session:

1. **The credibility of the measurement.** The order of operations in `planning/05` §2, above all: no arm sees a
   test patient before `eval-v1` is tagged. A build mistake costs a few evenings; a peek costs the result.
2. **The reader's safety.** Nothing reaches a family that could read as a verdict, hide a rule, or turn a story's
   silence into reassurance (`planning/04` §3, `planning/06`). This sits beside the first priority, not below it.
3. **A working skeleton on the real path** (`planning/05` §1): one TREC patient through every piece to a public page.
4. **The five arms, then the demo's breadth, then the site's polish.**

Under pressure, priority 4 gives first, by the cut list in `planning/05` §5.3. Priorities 1 and 2 never give.

## 2. The version spine

From `planning/05` §5. The "Done when" column is a summary; each phase's scope doc holds the definition of done that
counts. Costs are `planning/03` §4's central estimate and cap until a phase measures them; what has actually been
spent is in `docs/spend-ledger.csv` (`make ledger-check`).

| Phase | Version | Delivers (summary) | Done when (summary) | Cost (central / cap) | Status |
|---|---|---|---|---|---|
| **0** `scaffold-and-guardrails` | v0.0 | Repo, toolchain, `make check` identical to CI, the key check and the hooks, the pinned fetch, the spend ledger, these docs, his Anthropic account set up | CI green; the fetch reproduces every checksum; a fake key refused by the hook and by CI; Claude's `git commit` denied | $0 | **CLOSED 2026-12-05**: DoD 1-9 met (`docs/phases/phase-0-scaffold-and-guardrails-IMPLEMENTATION.md` §12a); **$0 spent**; CI's first run `47543154244` green; version `0.0.0` |
| **1** `walking-skeleton` | v0.1 | One TREC 2021 pair through Haiku 5.5 (standard and Batch) and the local model, saved raw with provenance, write-once, parsed; the runner's spend checks and his typed yes; the truncation check; the guards against test patients and official runs | A reply from each backend on disk with provenance; resume and write-once shown; the guards refuse by test | under $0.05 (line 1) | **CLOSED 2026-12-07**: DoD 1-9 met (`docs/phases/phase-1-walking-skeleton-IMPLEMENTATION.md` §12a); **$0.02 spent** ($0.0020 exact, line 1); every Phase 1 commit green in CI; version `0.1.0` |
| **1.5** `score-and-publish` | v0.1.5 | The scorer reproducing GPT-4's 0.873 in CI; the scorer's own tests; the patient bootstrap; the first page, `noindex`, in his words | The public URL shows the re-scored 0.873 with its interval and count; CI runs the check | $0 | **CLOSED 2026-12-08** (item 7's CI run on the closing commit to be read): DoD 1-8 met (`docs/phases/phase-1.5-score-and-publish-IMPLEMENTATION.md` §13a); **$0 spent**; live at `nightingale-coxcomb.vercel.app` under `noindex`, built from `5980a24`; version `0.1.5` |
| **2** `test-set-and-local-model` | v0.2 | The test set built from pinned inputs, aligned label-blind and hashed; the 4 missing pairs; token counts; the export first, timeboxed; the bake-off; the open model chosen; the context size | Alignment read by him; the test set hashed; a working export or the fallback taken; the context size fixed; no test prompt sent to a model | $0 | **CLOSED 2026-12-09** (item 7's CI run on the closing commit to be read): DoD 1-8 met (`docs/phases/phase-2-test-set-and-local-model-IMPLEMENTATION.md` §13a); **$0 spent**; N 959; Qwen3.5-4B exported (no fallback); `num_ctx` 16,384, `num_predict` 8,192; version `0.2.0` |
| **2.5** `pilot-and-tag` | v0.2.5 | The pilot on TREC; effort and `max_tokens` by rules written first; `07` filled; a small outside review; his read; the lock; `eval-v1`, protected, archived and released | The tag exists on the lock's commit and is checkable from outside; the gate refuses a run whose frozen files differ | $0.40 / $1.25 (line 1) + at most $0.25 (line 7) | **CLOSED 2026-12-14 with `R`** (item 8's CI run on `R` to be read): DoD 1-8 met (`docs/phases/phase-2.5-pilot-and-tag-IMPLEMENTATION.md` §13a; item 4 past its planned cap, item 5's read a skim, both stated there); **spent $0.17 line 1, $0.57 line 7**; `eval-v1` on `948d16d`, ruleset, Software Heritage snapshot and release (`docs/phases/evidence/phase-2.5/tag-record.md`); version `0.2.5` |
| **3** `official-runs` | v0.3 | Before the first batch, the rest of v1's spend projected and any cut decided; Haiku, Sonnet, Opus by Batch, one at a time, cheapest first; the base arm on the laptop; the extra Haiku runs and the probe; the frozen analysis run once from the tag; results committed as data (no page until Phase 6) | Four arms scored under the tag; record checks pass; measured cost replaces line 2's estimate | $9.05 / $13.00 | **CLOSED 2026-12-16** (CI on the close commit to be read): DoD 1-8 met (`docs/phases/phase-3-official-runs-IMPLEMENTATION.md` §16e); every official run in one afternoon, the reveal once; **spent $3.00 line 2** (and $0.02 line 1, the rehearsal); results in `benchmark/results/eval-v1.json`; version `0.3.0` |
| **4** `fine-tuned-arm` (the cut line) | v0.4 | Part 1: the checks, the arm-5 addendum hashed, the teacher's timing run, the toy run; the arm-5 rule when Part 1's record is complete, no later than Monday 2027-01-04 (no score read; re-dated from 12/28 by the calendar check; brought forward 2026-12-17, his, Part 1 D1). Part 2: the teacher's test score first and the teacher-beats-base rule; its TREC answers (held-out as validation); bf16 LoRA; the export by Phase 2's path; arm 5 scored once | Arm 5 scored under the lock and the addendum, or cut by rule and moved to v1.1; no pod left on the dashboard | about $4.30 / $8.00 | scope doc approved 2026-12-06; Part 1 IMPLEMENTATION doc approved 2026-12-17; **Part 1 CLOSED 2026-12-18** (CI green on `1170949`, run 50330865547): DoD 1-8 met (Part 1 IMPLEMENTATION doc §16c); **spent $0.81 of lines 3-4**; **the arm-5 rule applied 2026-12-18: kept** (`docs/phases/evidence/phase-4/cut-rule.md`), N 3,000, V 300 (`benchmark/arm5/addendum-2.toml`, `lock-arm5-2.json`); Part 2's IMPLEMENTATION doc approved 2026-12-18 (D1-D7 as recommended); **Part 2 and PHASE 4 CLOSED 2026-12-20** (close commit `1c6a63e`, pushed; CI on it to be read; tag `arm5-v1` on it, the release asset his): DoD 1-7 met (Part 2 IMPLEMENTATION doc §12); the teacher-beats-base rule held (`eval-v1-teacher.json`); **arm 5 scored once: P2 +12.0 points, 98.3% interval 1.4 to 21.3, distinguishable on this benchmark** (arm 5 70.7%, base 58.7%, the teacher 70.7%; `benchmark/results/eval-v1-arm5.json`); **spent $3.56 of lines 3-4** (rentals A $2.05, B $0.70, Part 1 $0.81); the adapter and training file as a release asset; version `0.4.0` |
| **5** `demo` (second track) | v0.5 | Part A ($0): ClinicalTrials.gov's terms read first; sourced fact sheets; the stories drafted by Claude and edited by him; the snapshot; the hard rules; the seeded sample of up to 8; the splitter scored. Part B: judgments checked in code before any explanation; explanations checked (label, words, reading level); the Sonnet builds; his read | Every rule of every judged trial shown; every explanation shown read by a person, the rest shown as "no explanation is available" | $5.60 / $5.50 | scope doc approved 2026-12-06; **Part A IMPLEMENTATION doc approved 2026-12-21** (`docs/phases/phase-5-demo-part-a-IMPLEMENTATION.md`; D1-D8 as recommended; **Part A CLOSED 2026-12-22** (CI green): DoD 1-6 met (its §17a); 721 studies, 32 sampled, 861 rules; the splitter 97.2%, at its third version; **$0 spent**; **Part B's IMPLEMENTATION doc approved 2026-12-23**, D1-D8 as recommended (`docs/phases/phase-5-demo-part-b-IMPLEMENTATION.md`); the local-model demo bar settled by its rule, not cleared, so nothing built); **PHASE 5 CLOSED 2026-12-23**: 804 of 863 explanations can be shown, each read by two or three models and by no person, which the site says (his decision; Part B doc §11.1, §18g; the audit, §18h); **$6.43 of lines 5 and 6** |
| **6** `site` | v0.6 | Part A: previews on made-up records; home, story and trial pages (every rule, in the trial's own order, no label tally), help and about; the notice in every card and link preview; NCI definitions after its policy is re-read. Part B: results and methods pages; re-scoring in CI, request reconstruction, the completeness test. Both: the word check, accessibility, a cold read, his read of every page; one complete deploy, still `noindex` | Every page built from committed data; the three checks pass; the cold read and his page read recorded; deployed once, complete | $0 | scope doc approved 2026-12-06; Part A done 2026-12-27; Part C's IMPLEMENTATION doc approved, tentatively, 2026-12-24; **Part B's approved 2027-01-01** (D1 to D6 as recommended) |
| **6.5** `trial-finder` (*added 2026-12-27*) | v0.6.5 | Search recruiting US trials by cancer, age and state, in the reader's browser; any trial rule by rule with plain words made and checked in advance; the home page leads with it; the four stories become examples | The browser's rules equal the Python ones by test; every rule on its page; a changed trial shows no plain words; a fresh reader can say what the site is for | at most $7.15 (line 8; *$6.00 until 2026-12-28*) | scope doc and money approved 2026-12-27; **IMPLEMENTATION doc approved 2026-12-28** (D1 to D5 as recommended; D6, the story trials corrected, done 12/27 for $1.23 on line 6); **CLOSED 2026-12-29**, five days early (its §13.9): 34 cancers, 622 trial pages, 253 with plain words; read by AI models and by no person; **$6.53 of line 8** |
| **6.6** `own-situation` (*added 2026-12-27*) | v0.6.6 | A parent's own words set beside each rule by one function that can answer only in numbers; no label on a real child; consent, privacy page, spending limits | Its bar, written first, is met; nothing but numbers can come back; every limit seen to work | at most $2.00 to build and ~~$5.00~~ $3.85 for the first month (lines 9 and 10; *$1.15 moved to line 8 on 2026-12-28*) | scope doc and money approved 2026-12-27; **IMPLEMENTATION doc approved 2026-12-30** (D1 to D6 as recommended) |
| **7** `writeup-and-launch` | v1.0 | Re-scoped at its start; the README (numbers tested, claims cited to the audit), the write-up and the audit (re-verified by a fresh session); the outside review (own-voice pages in full, a seeded sample of trial pages); the launch checks, then `noindex` off; the v1.0 tag; the launch post last; the issue form, the standing reply and the after-launch reminders | Review resolved; audit published; `noindex` off after the launch checks; tag and release exist; total spend at or under $30 | $1.00 / $1.25 (line 7, his OpenRouter balance) | scope doc approved 2026-12-06 |

*Patched 2026-12-27:* **now about $25.26 central, caps $28.42** (`planning/03` §4), with lines 1 to 6 closed at what they spent. *As planned 2026-12-03:* **Total: about $21.35 central, caps $29.97,** including the $0.97 already spent on `planning/08`'s review. **The $30
is a hard limit, and $15 is the re-plan point,** both read against the ledger's total across every provider
(`planning/03` §4.1).

**The calendar** is `planning/05` §5.1, as patched 2026-12-06 by the calendar check (`docs/phases/calendar-check.md`):
Phase 0 and every scope doc done in week 0; Phase 1 then Phase 1.5 from the week of 2026-12-07; the re-plan on
Thursday 2026-12-17 (held that morning: nothing slipped, no lever pulled, four stories); arm 5's rule no later than Monday 2027-01-04; **v1.0 about Sunday 2027-01-17.** A rough sketch: each
session reports where the build stands against it. *Patched 2026-12-27 (his):* Phases 6.5 (12/30-01/03) and 6.6 (01/04-01/08) go in before the results pages, and **v1.0 moves to about Sunday 2027-01-24, no later than 01/31.**

## 3. Split history

When a scope doc splits a phase (Horizon Compact's 8 planned phases became 14), the split is recorded here,
dated, with whose decision it was, and in `planning/05`'s status line.

| Date | Planned phase | Became | Whose decision, and why |
|---|---|---|---|
| 2026-12-06 | **1** walking skeleton | **1** `walking-skeleton` (the run path) and **1.5** `score-and-publish` (the scorer and the page) | His, Phase 1 scope doc decision 1. The row held two phases' worth of first contact that share almost nothing; Horizon Compact's Phase 1 split on the same line (2026-10-04). Phase 1.5 does not depend on Phase 1, so the calendar check may order them either way |
| 2026-12-06 | **2** the test set, frozen, and the settings | **2** `test-set-and-local-model` (free, local) and **2.5** `pilot-and-tag` (the pilot and the one-way door) | His, Phase 2 scope doc decision 1. The heaviest phase held free work that can run into the unknown and a paid run followed by the tag; Horizon Compact gave its tag a phase of its own (Phase 3.5). The pilot needs only Phase 1, so it may run in Phase 2's waits |

| 2026-12-27 | (new, not a split) | **6.5** `trial-finder` and **6.6** `own-situation`, both before v1.0 | His. A family could only read four made-up children's stories, and a visitor expects to use the site for their own child. The second was on the after-v1.0 list (`planning/05` §6). They are two phases because the first needs no server and receives nothing, and the second needs both and a risk pass of its own |

## 4. The local toolchain

Checked live 2026-12-04 (Phase 0 IMPLEMENTATION doc §2); CI pins the same uv and Python.

| Tool | Version | Where it is pinned |
|---|---|---|
| Python | 3.13.14 (`>=3.13,<3.14`) | `pyproject.toml`; uv provisions it |
| uv | 0.12.0 | `.github/workflows/ci.yml` (locally, his install) |
| ruff, mypy (strict), pytest, pre-commit | 0.17.6, 2.4.1, 9.2.0, 4.7.0 | `uv.lock` |
| pre-commit-hooks | v6.0.0 | `.pre-commit-config.yaml` |
| `actions/checkout`, `astral-sh/setup-uv` | `@v7`, `@v10.4.2` | `.github/workflows/ci.yml` |
| Ollama | ~~0.40.17~~ **0.40.22** (*2026-12-13*: the app updated itself; he kept it), reachable from WSL; auto-update off | **pinned since 2026-12-14** by `eval-v1.toml` and `benchmark/lock.json`; `make doctor` reports it; the gate refuses the base arm on any other |

Phase 0's code is standard library only, so it adds no runtime dependency. The Anthropic SDK arrives in Phase 1 with
the code that uses it.
