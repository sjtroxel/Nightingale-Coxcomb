# Planning

The design of Nightingale Coxcomb, written before any code and **closed on 2026-12-03**. These documents stay the
authority for every design decision. A change after that date is a dated patch, noted in the changed document's
status line.

DISCLOSURE LINE: This is sjtroxel typing. While Claude has generated virtually all of the prose (not this particular line) and code in the project it was all - every line, every decision, every judgment - architected, orchestrated, and otherwise owned by me. This project and all my others are my work product and I reserve all rights accordingly. Have a great day! --sjtroxel, 12/03/26.

## Read order

| # | Document | What it settles |
|---|---|---|
| 00 | [Design brief](00-DESIGN-BRIEF.md) | What it is, who it is for, the principles, the name, the definition of done |
| 01 | [Data sources](01-DATA-SOURCES.md) | The answer key, NIH's files, ClinicalTrials.gov, the open model, licenses |
| 02 | [Architecture](02-ARCHITECTURE.md) | The pipeline, the five model setups, the demo builder, the repo |
| 03 | [Cost model](03-COST-MODEL.md) | The dollars against the $30 limit, and how spending is enforced in code |
| 04 | [Risk register](04-RISK-REGISTER.md) | What could make the result meaningless or mislead a family, and the plan for each |
| 05 | [Evolution plan](05-EVOLUTION-PLAN.md) | The phases, and the order of operations that keeps test results unseen until the spec is tagged |
| 06 | [Reader design and vocabulary](06-READER-DESIGN-AND-VOCABULARY.md) | The family-first site, tone, words used and never used, the patient stories |
| 07 | [Eval spec](07-EVAL-SPEC.md) | Scoring, intervals, the split and the comparisons, fixed before any official run |
| 08 | [Review](08-REVIEW.md) | An independent review of `00`-`07`, verified, and a check against the earlier projects |
| 09 | [Priorities and open decisions](09-PRIORITIES-AND-OPEN-DECISIONS.md) | Six findings from a full read, every decision before the repo, the bootstrap checklist |

**Records, not part of the read order:** [08a](08a-REVIEW-BRIEF.md) is the brief given to the independent reviewer,
and [08b](08b-REVIEW-RAW-gemini-4-carbon.md) is what came back, unedited: the reviewer's reasoning summary, since its
final reply was empty (`08`, header). They show how the review in `08` was made.

"Trial finder" in the older text is the project's working title before it was named on 2026-12-03.

The build's current state is in [`../KNOWN-GAPS.md`](../KNOWN-GAPS.md).
