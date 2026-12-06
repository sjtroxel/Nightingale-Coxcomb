# The Calendar Check (after the scope docs)

> **Written 2026-12-06**, the day the last scope doc was approved, as `planning/05` §5.1 requires (*added 2026-12-03,
> `planning/08` §8 A1*): "If they split phases the way Horizon Compact's did, the cut list or a later date is decided
> then, in week 1, not at the 12/17 re-plan." From the nine scope docs (`docs/phases/`), `planning/05` §5.1, §5.3 and
> §8, `planning/04` §6.1, `planning/00` §8, this repo's commit log, and Horizon Compact's `docs/ROADMAP.md` and phase
> docs (`~/horizon-compact`), read 2026-12-06.
> **APPROVED 2026-12-06 (his):** decisions 1 and 3 as recommended; decision 2, no days off named (the calendar assumes
> none). His framing: the calendar is "a rough sketch of expectations"; outpacing it is welcome, falling behind it is
> acceptable, and **each session reports where the build stands against it.** Patches applied the same day, listed in §6.
>
> **Every duration below is an estimate, not a measurement,** except where it says measured. The estimates come from
> how long Horizon Compact's comparable phases took on the calendar, which is the only measured pace there is for
> this kind of work.

## 1. What the check reads

**The plan's calendar** (`planning/05` §5.1, written 2026-12-02):

| Week | Dates | Benchmark track | Demo track |
|---|---|---|---|
| 1 | 12/07-12/13 | Phase 0; the scope docs; this check; Phase 1 | — |
| 2 | 12/14-12/20 | Phase 2; re-plan Thursday 12/17 | Phase 5 begins |
| 3 | 12/21-12/27 | Phase 3; Phase 4 toy run | Phase 5 continues |
| 4 | 12/28-01/03 | Phase 4; arm 5's rule Monday 12/28 | Phases 5 and 6; Phase 7 |

**Its own honest reading:** "this calendar has no slack", and "the most likely v1.0 on 2027-01-03 is four arms and the
demo, with arm 5 in v1.1". The date and the cut list were his decision on 2026-12-02 (`planning/05` §8 item 2: keep
2027-01-03, cut at 12/17, expect arm 5 in v1.1).

## 2. What the scope docs found

1. **Two splits, not six.** Phase 1 became 1 and 1.5; Phase 2 became 2 and 2.5. Horizon Compact's 8 phases became 14;
   this project's 8 became 10. Phases 4, 5, 6 and 7 stayed whole, but Phases 4, 5 and 6 each have two IMPLEMENTATION
   docs (two parts each).
2. **Phase 1.5 roughly doubled** (Phase 3 decision 1): it now builds the whole analysis before the lock. It is free and
   offline.
3. **Week 0 did week 1's paperwork. *Measured:*** Phase 0 was scoped, built and closed 12/04-12/05. All nine scope docs
   were written and approved 12/06 (commits `4973da1` through `44098b2`, and Phase 7's, uncommitted). The plan had
   both in week 1, so week 1 starts with Phase 1, four or five days ahead of the plan's own calendar.
4. **The plan's weeks 3-4 hold far less time for the site and the launch than Horizon Compact needed.** The plan gives
   Phases 6 and 7 a share of week 4, with Phase 5 and Phase 4. *Measured on Horizon Compact:* its site took 13 calendar
   days (Phase 6, 11/09-11/13; Phase 6.5, 11/14-11/21) and its launch 4 more to the tag (Phase 7, 11/22-11/25).
5. **The demo is heavier than the plan's row.** Phase 5 now includes his line-by-line edit of every story, and his read
   of every explanation a family will see (Phase 5 decisions 1 and 5): *estimated* 500 to 900 explanations, which is
   hours of reading.

## 3. How long each phase is likely to take

Calendar days at Horizon Compact's measured pace, with the analogue used. The ranges are wide on purpose.

| Phase | Estimate (days) | Basis |
|---|---|---|
| **1** `walking-skeleton` | 2-3 | This project's Phase 0 took 2 (measured); three backends, the runner's checks and the truncation measurement are new |
| **1.5** `score-and-publish` | 4-6 | Horizon Compact's 1.5 took 4 (11/05-11/08) and its scoring phase 2 (10/08-10/09); this 1.5 holds both kinds |
| **2** `test-set-and-local-model` | 3-5 | Horizon Compact's 2 and 2.5 took 3 (10/05-10/07); plus the export's one-session timebox, the bake-off and his alignment read |
| **2.5** `pilot-and-tag` | 3-4 | Horizon Compact's tag phase, 3.5, took 4 (10/10-10/13) |
| **3** `official-runs` | 3-4 | Horizon Compact's grid took 2 (10/14-10/15); here three batches run one after another, each up to 24 hours |
| **4** `fine-tuned-arm` | 4-6 | No analogue; a rented GPU and two steps never run before |
| **5** `demo` | 8-12 | Horizon Compact's 5 and 5.5 took 19 (10/16-11/03), an open-ended search; this one is bounded (`planning/08` H3) but adds the stories and his reading |
| **6** `site` | 8-12 | Horizon Compact's 6 and 6.5 took 13 (11/09-11/21) |
| **7** `writeup-and-launch` | 4-6 | Horizon Compact's took 4 to the tag (11/22-11/25) |

**What can overlap.** One person does the hands-on work, so phases overlap only where one of them is waiting:
- Phase 3's batches;
- Phase 4's GPU runs;
- Phase 5's Sonnet build;
- the laptop's overnight runs.

Phase 5 Part A needs no model and can fill gaps from week 1, once Phase 1 pins Punkt. Phase 6's shell and previews can
start on made-up records (its finding 1).

**The arithmetic.**
- **The benchmark's path alone** (1, 1.5, 2, 2.5, 3, then 6 and 7) is 27 to 40 days.
- **With arm 5 and the demo**, and only the waits shared, the total is about **35 to 50 days from 12/07.** At the
  fast end, v1.0 lands about **2027-01-10**; at the slow end, about **2027-01-25**. That assumes no days off over the
  holidays.
- **Arm 5 cut** saves about 4 to 6 days.
- **Three stories instead of four** saves perhaps 2, mostly in his reading and his page read.

**The honest reading.** 2027-01-03 is day 28, counting tomorrow (12/07) as day 1. It holds only if every phase runs at the fast end of its
range, the demo fits entirely inside the benchmark's waits, and no day is lost to Christmas or New Year. Even then it
holds without arm 5. The cut list alone does not bring the estimate back to 1/03. Two things in the plan were never
consistent with Horizon Compact's measured pace:
- `planning/00` §8's "builds held to about a quarter of the week";
- `planning/04` §6.1's five weeks.

At a quarter of a week, every estimate above is roughly four times longer. Horizon Compact's 7.5 weeks were not run at
a quarter of a week. **One of the date, the scope or the pace has to give,** and which one is his decision.

## 4. The proposed calendar (decision 1, option (a))

Target **v1.0 Sunday 2027-01-17**, all five arms and four stories planned, the cut list kept as the levers it is.

| Week | Dates | Benchmark track | Demo track |
|---|---|---|---|
| 1 | 12/07-12/13 | Phase 1 (IMPLEMENTATION, build); Phase 1.5 begins | Phase 5 Part A begins once Punkt is pinned: ClinicalTrials.gov's terms, the fact sheets |
| 2 | 12/14-12/20 | Phase 1.5 closes; Phase 2 (export first, timeboxed); **re-plan Thursday 12/17** | Part A: the stories drafted and edited by him, the snapshot, the hard rules, the splitter |
| 3 | 12/21-12/27 | Phase 2.5 (pilot, `07` filled, the review, the lock, `eval-v1`); Phase 4 Part 1 (checks, toy run) once the export works | Part A closes; Part B prompts on Haiku 5.5 |
| 4 | 12/28-01/03 | Phase 3 (batches wait; the base arm overnight); Phase 4's timing run | Part B: the Sonnet build, the checks, his read of the explanations; Phase 6 shell and previews on made-up records |
| 5 | 01/04-01/10 | **Arm 5's rule Monday 01/04**; Phase 4 Part 2 if kept | Phase 6 Part A on the real records; Part B once Phase 3 (and 4) close |
| 6 | 01/11-01/17 | Phase 6 closes, deployed once; Phase 7: the review, the audit, `noindex` off, **v1.0** | (the post's date is his) |

**Arm 5's rule moves with the date,** from Monday 12/28 to **Monday 2027-01-04**, with "the run can start by 12/29"
becoming "by 01/05". The rule's conditions are unchanged, and it still reads no score (Phase 4 decision 2). It keeps
its original spacing: the training and export need about two evenings, and the site and launch need the rest of the
time after them.

**The 12/17 re-plan stays.** It reads whether Phases 1, 1.5 and 2 are where this table puts them, and it still decides
the three-story cut line (`planning/05` §8 item 4). With the date at 1/17 it is a checkpoint, not the halfway mark.

## 5. Decisions for him

Recommendations are Claude's; each decision is his. All three decided 2026-12-06 (his); each keeps its original
framing under *Was:* as the record.

1. **DECIDED 2026-12-06 (his): (a), target Sunday 2027-01-17, full scope planned, arm 5's rule Monday 2027-01-04.**
   *Was:* **The date, the scope and the pace** (§3). This re-opens `planning/05` §8 item 2, as §5.1 says this check should.
   - (a) **Recommended: move the target to Sunday 2027-01-17, keep the full scope planned, and keep the cut list as
     the levers** at the 12/17 re-plan and the arm-5 rule (re-dated to Monday 01/04). It is the only option the measured
     pace supports without assuming the fast end of every range. It keeps arm 5, the piece of the project most new to
     him (`planning/04` §6.2: LoRA and distillation), in reach.
   - (b) **Keep 2027-01-03 and cut now:** arm 5 to v1.1 today, three stories, one Sonnet build. Even so, the estimate
     reaches 1/03 only at the fast end of every range.
   - (c) **Keep 2027-01-03 as written** (the 12/02 decision) and let the 12/17 re-plan settle it. That re-plan was
     meant as the fallback if this check found nothing, and it did find something.
2. **DECIDED 2026-12-06 (his): none named; the calendar assumes none, and slips are reported as they come.** *Was:*
   **Days off over the holidays.** The estimates assume none. *No recommendation:* his. Each day he names moves the
   calendar by about a day. Christmas Eve, Christmas Day and New Year's Day fall Thursday 12/24, Friday 12/25 and
   Friday 01/01. The answer is written into §4's table.
3. **DECIDED 2026-12-06 (his): (a), Phase 1 first.** *Was:* **Which goes first, Phase 1 or Phase 1.5** (both before Phase 2's code; Phase 1.5 does not depend on Phase 1).
   - (a) **Recommended: Phase 1 first.** It is smaller, it pins Punkt, which lets Phase 5 Part A start in week 1, and
     it puts the first paid call (under $0.05), with the runner's checks and his typed yes, behind us early. Phase 1.5
     follows directly.
   - (b) Phase 1.5 first: free and offline, and the larger of the two, so its risk shows sooner.

## 6. Patches applied on approval (2026-12-06)

- **`planning/05` §5.1:** the calendar table, the date, and the arm-5 rule's date replaced by §4's, as a dated patch,
  the old table kept as the record; §8 item 2 noted as re-decided; the status line.
- **`planning/04` §6.1 and `planning/00` §8:** the target date and the pace line noted, dated.
- **`planning/09` §6.3:** the arm-5 row's date.
- **`docs/ROADMAP.md`:** the calendar paragraph and Phase 4's row.
- **`docs/KNOWN-GAPS.md`:** START HERE, with one line saying **dates in the scope docs written before this check (12/28,
  "week 4", 2027-01-03) read through `planning/05` §5.1 as patched.** The scope docs are not edited one by one; the
  Phase 4 doc alone gets an amendment line, since its two parts are named by the date that moved.
