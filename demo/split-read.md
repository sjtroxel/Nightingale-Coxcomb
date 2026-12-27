# The split of the 32 sampled trials, read against their records

Read by Claude (Opus 5.6), 2026-12-22, for step 7 of `docs/phases/phase-5-demo-part-a-IMPLEMENTATION.md` (§13). Every
unit of every trial was read beside the record's own lines, under splitter v2; where v3 changed a split (seven trials),
it was read again. This is one reader's check, not a score: the score is `splitter/score-test-v3.json`.

**The result.** 1,095 units: 861 rules, 140 lead-ins, 16 headings, 78 section headings. **No rule is on the wrong list**, under v2 or
v3. v2 had errors in seven trials, in what a rule carries with it and in what counts as a rule; v3 fixes them, and the
split files here are v3's. No split file was edited by hand.

**What a reader of the site should know is the record's, not ours:** some records indent a rule under a line it does not
belong to, run several rules together, or put a rule on a list it reads against. The split follows the record.

**For Part B:** about 30 of the lead-ins are requirements themselves. Only rules are judged under decision D3, so these
would get no label; the clearest is NCT05096481's "Patients must have a diagnosis of medulloblastoma that is recurrent,
progressive or refractory" (§21).

"Logged" means the splitter recorded the doubt itself, in the split file's `failures`.

| Story | Trial | Units | Rules | Lead-ins | What the read found |
|---|---|---|---|---|---|
| all | NCT01853631 | 36 | 28 | 1 | Creatinine is under "If pheresis required to collect blood:"; AST and PT/APTT probably are too, but the record does not indent them (logged). "No history of other cancer" is on the exclusion list, as the record has it. |
| all | NCT02990572 | 6 | 4 | 0 | Right. |
| all | NCT03125642 | 56 | 43 | 10 | "No evidence of serious organ dysfunction ... including:" is a rule beside the organ list, because the record numbers both "1." (logged). Some inclusion rules say who will **not** be taken. |
| all | NCT05857969 | 6 | 4 | 0 | The record runs five requirements together in one line; they are one rule. |
| all | NCT06013423 | 47 | 39 | 6 | Right. |
| all | NCT06323044 | 9 | 7 | 0 | Right. |
| all | NCT06529575 | 8 | 6 | 0 | Right. |
| all | NCT07573111 | 14 | 12 | 0 | Right. |
| medullo | NCT01356290 | 23 | 21 | 0 | Right. The five strata are alternatives, each its own rule. |
| medullo | NCT04696029 | 36 | 28 | 6 | **v2 error, fixed in v3:** Cohort 2's rules carried "Cohort 1". Now each cohort's rules carry their own cohort. |
| medullo | NCT04978727 | 116 | 97 | 17 | Right. Several lead-ins are requirements themselves (below). |
| medullo | NCT05096481 | 89 | 66 | 20 | **v2 error, fixed in v3:** "Adequate Neurological Function Defined as:" was apart from its rule. The recurrent-medulloblastoma requirement is a lead-in (below). |
| medullo | NCT06514898 | 34 | 29 | 2 | Right. The record has a stray line, "this study:", which is quoted as a heading over the exclusion list. |
| medullo | NCT07085325 | 11 | 9 | 0 | Right. |
| medullo | NCT07390539 | 87 | 65 | 19 | **v2 errors, fixed in v3:** "Non-measurable disease" rules were under "Measurable disease"; "discretion." was a rule. |
| medullo | NCT07698899 | 45 | 32 | 11 | **The record's own indents are wrong**, and the split follows them: neurological and performance rules are under "Molecular targeted therapies", kidney and liver rules under a platelet rule. Its creatinine table is broken by the registry's formatting. Logged four times. The trial to look at first when the pages are built. |
| nb | NCT00588068 | 8 | 4 | 0 | "PK Draw" appears twice as a heading, the first with nothing under it (logged). The exclusion list is one rule, "None". |
| nb | NCT04897321 | 48 | 40 | 2 | "Not lactating" stands beside "For females of child bearing age:", not under it, as the record indents it (logged, twice). The record cuts the echocardiogram rule in two. |
| nb | NCT06000787 | 10 | 7 | 1 | Right. |
| nb | NCT06057948 | 16 | 13 | 1 | Right. |
| nb | NCT06172296 | 46 | 35 | 9 | **v2 error, fixed in v3:** "Ability to tolerate ... collection:" was apart from its paragraph. The record puts two consent rules on the exclusion list. |
| nb | NCT06465199 | 64 | 45 | 17 | **v2 errors, fixed in v3:** the ETMR/ATRT, DIPG and Ewing/osteosarcoma rules carried a neuroblastoma lead-in; "Normal ECHO defined as:" was apart from its list. |
| nb | NCT06528496 | 10 | 8 | 0 | Right. |
| nb | NCT07932808 | 30 | 23 | 5 | **v2 error, fixed in v3:** exclusions 1 and 2 were a lead-in. They are one rule, as the record runs them together. The record puts "Age" over every inclusion rule, and five group names ("Prior Therapy") sit at the end of the rule before (one logged). |
| osteo | NCT03442465 | 9 | 7 | 0 | Right. The record states the English rule twice. |
| osteo | NCT06235125 | 21 | 19 | 0 | The last exclusion rule describes itself as "an inclusion criterion"; the record's own wording. |
| osteo | NCT06395103 | 24 | 21 | 0 | Right. The first line names both lists and has no rule under it (logged). |
| osteo | NCT06796543 | 21 | 17 | 0 | Right. Strata A and B each keep their name. |
| osteo | NCT07172958 | 75 | 64 | 5 | Right. The two empty sections are headings with a more exact heading right under them (logged). Part of the creatinine table is run together in the record. |
| osteo | NCT07188532 | 17 | 13 | 2 | Right. |
| osteo | NCT07357519 | 35 | 29 | 2 | Right. The record itself is cut short in places ("immunoglobulin),"; "the first dose o"). |
| osteo | NCT07477457 | 38 | 26 | 4 | **v2 errors, fixed in v3:** two lines ending in a colon were apart from what they introduce. The record runs most of the organ rules together in one line, so all of them are one rule under "Adequate Hematologic function". |

## The corrected draw, 2026-12-27

Seven trials came in with the corrected draw (Phase 6.5 IMPLEMENTATION doc §13.1): NCT01790152, NCT04276870, NCT04616560, NCT05235165, NCT05480449,
NCT05645718 and NCT06892678. Claude (Opus 5.6) read every line of the seven split files. No rule is on the wrong list. Three lines are a group's title
written as a bullet (NCT01790152, positions 3, 12 and 23), and three introductions cover only the first of the lines they introduce, because the
record does not indent the rest (NCT06892678, positions 9 and 13; NCT05480449, position 10). None of that changes what a rule asks.
