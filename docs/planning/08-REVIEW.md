# 08 — Review of the Planning Series (`00`-`07`)

- **Status:** APPROVED 2026-12-03 (his decisions in §5). **Every fix in §3 except M13 is applied to `00`-`07`,** each
  marked where it lands and listed in that doc's status line. M13 is rejected (§5, item 4). **§8, added 2026-12-03,**
  is a second check this review lacked: the plan against how Musical Mycelium and Horizon Compact actually ran. Its
  six findings are applied the same way. `09` lists anything left.
- **Patched 2026-12-03 (publishability, before the public repo):** §5 a quote of his reply and one personal line reworded
  (the decisions stand).
- **Read after:** `07-EVAL-SPEC`. **Read before:** `09-PRIORITIES-AND-OPEN-DECISIONS`.
- **How this review was made, in two passes:**
  1. **An independent read by a different vendor's model:** `google/gemini-4-carbon` via OpenRouter, 2026-12-02, one
     call, given the folder README and `00`-`07` in full (the private decision log withheld). Brief:
     `08a-REVIEW-BRIEF.md`. **The call ran out of room before writing its answer:** 43,129 input tokens, 40,000 output
     tokens of which 39,997 were reasoning, `finish_reason=length`, an empty final reply, $0.97. The cap covered
     reasoning as well as the answer and was not split; that was a mistake in the run script, not the model's. What
     survives is the **reasoning summary** OpenRouter returned, saved unedited as `08b-REVIEW-RAW-gemini-4-carbon.md`.
  2. **A verification pass by Claude Opus 5.5** (this document). Every claim in that summary was checked against the
     text of `00`-`07` and, where it cites numbers, against NIH's label file (`07` header). Each is marked
     **confirmed**, **partly right** or **rejected**, with the evidence.
- **The limits, stated plainly:** a reasoning summary is weaker evidence than a finished review. The reviewer had not
  ranked or settled its findings, and some may be ideas it would have dropped. Pass 2 was written by the model family
  that drafted `00`-`07`, so it shares their blind spots. Where Carbon was wrong, this doc says so and gives the
  right figure.

---

## 1. Verdict

**The measurement design holds up; the demo design does not yet.** Carbon re-checked the cost arithmetic and the
label counts and found them consistent. Its sharpest findings are about what a family would see: rules that could
disappear from a trial's page, reassurance produced by a story's silence, and no stated rule for which trials a story
is shown. Each is a short fix in `02`, `06` or `07`, and all of them land before any code, which is when fixes are
cheapest.

**Nothing here calls for a different project.** The five arms, the benchmark, the budget and the calendar stand. The
fine-tuned arm needs one rule changed (§3, H4) so its result can be read at all.

## 2. Findings Carbon got wrong (rejected or corrected)

| Carbon's claim | Check | Result |
|---|---|---|
| A zero-skill floor is 62.5% (answer "included" on every inclusion rule, "not excluded" on every exclusion rule) | The most common inclusion label is "not enough information" (174), not "included" (150). The best constant answer per rule type gives (174 + 484) / 1,015 = **0.648** | **The point is right and the number is wrong.** The true floor, 0.648, is higher than the one Carbon gave. Used in M1 |
| Pairwise agreement between physicians is at most about 78.6% | The file has the consensus label only, not each physician's labels, so pairwise agreement cannot be computed from it | **Rejected:** not derivable. `07` §1 already says the physicians' 0.887-0.900 is likely inflated |
| The patient-clustered bootstrap defines accuracy inconsistently | `07` §7.1 takes total correct over total judgments in each re-draw, the same definition as the headline | **Rejected:** no change |

## 3. Confirmed findings, most severe first

### HIGH

**H1. A rule that fails a check would vanish from the trial's page.** *Confirmed.* `02` §2.6 step 6 says a quoted
rule that fails the word-for-word check "is flagged and not shown"; `05` §4.4 says a failing record is "kept and
marked, never shown as if it passed". The two docs disagree, and `02`'s version is dangerous: a family could see a
trial without the one rule that would stop their child. **Fix:** every rule is always shown, **in the trial's own text
as the splitter cut it from the record, never as a model's quotation**, so the quote check becomes a check on the
model's reading rather than a gate on display. If an explanation fails a check, the card shows the rule, the words
"no explanation is available for this rule", and the standing question for the care team. `02` §2.6 is changed to
match `05` §4.4.

**H2. A story's silence would read as reassurance.** *Confirmed by the label counts.* The physicians labeled
exclusion rules the story did not mention as "not excluded" far more often than as "not enough information" (484
against 119, `01` §1). A model using NIH's prompt learns that habit, and `06` §4.2 maps "not excluded" to "doesn't
seem to stand in the way". So a parent could be told that a prior-treatment rule doesn't stand in the way when the
story simply never mentioned prior treatment. **Fix (demo only; the benchmark keeps NIH's labels):** "doesn't seem to
stand in the way" is shown only when the judgment cites at least one sentence of the story as evidence. Without
evidence it is shown as "the story doesn't say; ask the care team". This is a check in code, using the evidence
sentence IDs the prompt already returns. `06` §4.2 gains the rule.

**H3. Nothing says which trials a story is shown.** *Confirmed.* `03` §3.3 budgets "about 40 trials after the hard
rules" for four or five stories, but `03` §2.3 counted 299 recruiting leukemia trials open to children, and age,
condition and status checks will not cut that to ten per story. The plan has no selection step, so either the cost is
far too low or trials get chosen by an unwritten rule. A family should not be shown an unexplained handful as though
it were the list. **Fix:** a published selection rule that no model is involved in. *Proposed:* after the hard rules, a
**seeded random sample of up to 8 trials per story**, with each story page saying "8 of the 212 recruiting trials that
passed these checks" and linking to the full ClinicalTrials.gov search. That keeps `03`'s budget and tells the truth
about the sample (§5, item 2).

**H4. The teacher-choosing rule rewards speed, not skill.** *Confirmed.* `05` §5.2 says "the faster one that parses
cleanly wins". The 35B-A3B mixture-of-experts model has only about 3B parameters active per token, so it will almost
certainly be faster, and with thinking off it may be no more accurate than the 4.7B student. A teacher no better than
its student makes arm 5's result uninterpretable. **Fix:** the **dense Qwen3.5-27B is the default teacher**. The MoE
replaces it only if the 27B cannot run on the rented card or cannot produce valid output. Speed then sets the size of
the teacher sample, not the choice of teacher. `07` §10 adds: if the teacher's own test score does not beat the base
arm's under §7.2's rule, arm 5's result is reported as uninterpretable, whatever the student scores.

### MEDIUM

**M1. The floor in `07` is too low, and one claim template misleads.** *Confirmed, with Carbon's number corrected
(§2).* The floor is **0.648**, not 0.477, because a constant answer per rule type beats a single constant answer. Every
arm will sit between about 0.65 and 0.90, so "the laptop model reached 95% of Haiku's agreement" (`06` §5) could
describe a model that closed less than two-thirds of the real gap. **Fix:** `07` §1 states 0.648 as the floor; `06` §5
replaces the ratio template with the gap in points and the share of the distance from the floor to the Claude arm
that was closed.

**M2. The fine-tuned arm can't think if its teacher didn't.** *Confirmed.* The teacher runs with thinking off (`07`
§10), while thinking for the local arms is still open (`07` §5). A student trained on answers with no thinking, then
run with thinking on, is not the experiment that was designed, and running the base arm with thinking and the
fine-tuned arm without breaks the pairing. **Fix:** **both local arms run with thinking off,** settled now. This closes
one TBD-BAKEOFF.

**M3. The parsing rules contradict each other.** *Confirmed.* `07` §6.1 says to take "the first complete JSON object"
and that "nothing else is repaired", but also that a reply cut off at `max_tokens` "is parsed as far as it goes", which
a standard parser cannot do with broken JSON. And a chatty reply may contain an example object before the real one.
**Fix:** take the JSON object whose keys are the call's criterion numbers (the last one, if there are several). A reply
cut off at `max_tokens` counts as wrong for every criterion in that call, reported as "cut off". The pilot sets
`max_tokens` so this is rare, and it is reported per arm.

**M4. "Not distinguishable" is used as a pass mark.** *Confirmed.* `07` §12 lets the laptop model replace Sonnet 5.5 in
the demo if the two are "not distinguishable". Failing to find a difference is not evidence of no difference, and an
underpowered test passes easily. **Fix:** a non-inferiority margin: the local model qualifies only if the lower end of
the paired difference (local minus Sonnet) is above -3 points.

**M5. The primary comparisons may not detect differences the size we expect.** *Partly right; Carbon's figure differs
from this one.* A rough estimate, assuming the two setups disagree on about 10% of judgments and scaling the error by
the clustering measured in `07` §7.1 (about three times the variance of independent judgments), puts the smallest
reliably detectable difference at about **4-6 points** at the 98.3% level. Opus and Haiku may well differ by less.
**Fix:** `07` §7.2 states this expectation before any run, so a "not distinguishable" P3 is read as "the benchmark can't
tell", not "they are the same". It is re-estimated from the real disagreement rate when the arms are scored.

**M6. The benchmark barely tests the rulings that matter most.** *Confirmed.* Only 33 of the 1,015 judgments (3.25%)
are "excluded" or "not included", the labels that actually rule a patient out. Flat accuracy hides whether an arm
misses those. **Fix:** `07` §6.3 adds recall on those 33 for every arm, with its interval (wide, and stated as such),
and the methods page says the benchmark tests this judgment only lightly.

**M7. Pediatric trials often have rules that apply to one group only.** *Plausible; checked against the snapshot in
Phase 5.* Many pediatric protocols list criteria per cohort or stratum ("Cohort B: patients with relapsed disease").
A flat list makes every rule look like it applies to every child. **Fix:** the splitter keeps the heading each rule sat
under; the card shows it ("This rule is for the trial's relapsed-disease group"); the splitter's tests include real
pediatric records with groups.

**M8. Waiting periods read as permanent bars.** *Plausible.* Rules like "at least 7 days since the last chemotherapy"
are about timing, not about the child. **Fix:** the explanation prompt identifies timing rules, and their card uses the
care-team question "when would this rule be met?" rather than "may stand in the way" alone.

**M9. Location shouldn't set trials aside, and "recruiting" may mean recruiting somewhere else.** *Confirmed in the
docs.* `00` §4 principle 3 lists location among the hard rules, but families of children with cancer often travel for
a trial. And a study's overall status can be "recruiting" when no US site is. **Fix:** location is shown, never used to
set a trial aside; the hard rule uses site-level recruiting status in the US.

**M10. SMOG can't score a two-sentence explanation.** *Confirmed for SMOG's design (it was built for samples of 30
sentences); `textstat`'s exact behavior on short text is unverified.* **Fix:** `06` §9's SMOG target applies to each
trial page's explanations pooled together; each single explanation gets Flesch-Kincaid only.

**M11. The budget's enforcement sentence is out of date.** *Confirmed.* `03` §4.1 says loading $15 "covers lines 1-3 at
their caps", but line 3 is now GPU time on another account (`04` §2.1). The prepaid balance only stops Anthropic
spending, and a batch submitted against a balance that runs out mid-way can fail part-way through. **Fix:** spend is
tracked as one total across Anthropic, the GPU provider and OpenRouter; the runner checks the Anthropic balance
against a batch's worst case before submitting it.

**M12. The teacher's GPU hours and its training mix.** *Plausible; measured in Phase 4.* At one request at a time, 3,000
teacher calls on a 27B model could take most of a day of rented GPU time. Also, TREC 2021's candidate trials are mostly
ones its patients were not eligible for, so a random sample of teacher calls teaches a different mix of answers than
the test set holds. **Fix:** run the teacher with several requests in parallel (both Ollama and llama.cpp's server
support it, *to check*), and sample teacher calls stratified by TREC's own trial-level relevance labels.

**M13. The calendar's per-phase paperwork.** *Partly right.* Eight phases with a scope doc, an IMPLEMENTATION doc and a
write-up each is a lot of writing for five weeks at a quarter of each week. H3 bounds Phase 5. **Fix:** one doc per
phase (scope and implementation together), plus the plain-English write-up (§5, item 4).
**REJECTED 2026-12-03, his.** This fix was checked against `00`-`07` only, never against the earlier projects, and
it fails there: both kept the scope and IMPLEMENTATION docs apart, and Horizon Compact needed one scope doc to carry
several IMPLEMENTATION docs (Phase 4 two, Phase 5 three). The calendar worry behind it stands, and is answered
differently: every scope doc written in week 1, then a calendar check (§8, A1).

### LOW

- **L1. Stale lines.** *Confirmed:* `02` §1's diagram still says "teacher answers (Claude, Batch)"; `03` §1 still says "A
  Haiku 5.5 teacher fits" without the supersession note. Both corrected.
- **L2. Two overclaims in `00` §3.** *Confirmed:* "quantization tradeoffs ... measured" when only one quantization is
  run (becomes "a 4-bit model on a 6 GB card, at one quantization"); "quote faithfulness of every explanation" (becomes
  "every rule shown in the trial's own words", after H1).
- **L3. Parsed-only accuracy compares different subsets.** *Confirmed.* Add, as a secondary, each pair's accuracy on the
  judgments both arms parsed.
- **L4. Where the export runs.** *Plausible.* Converting the 4B model from bf16 needs about 10 GB; his WSL has 7 GB. The
  export runs on the rented machine. A quick check on TREC patients confirms that the exported base model parses like
  Ollama's library copy.
- **L5. Batch prices vs standard.** *Minor.* Cost per judgment is reported at both the Batch and standard prices, so it
  is not read as a deployment cost.
- **L6. Reviews and the $30.** *Partly right.* `05` Phase 7 put the pre-launch review "not the $30". It is his money all
  the same (§5, item 3).

## 4. What Carbon did not raise that this pass checked

- **The cost and label arithmetic.** Carbon reports re-deriving `03`'s token and dollar figures and `01`'s label counts
  and finding them consistent. That is the most useful kind of agreement, since the numbers are what a skeptic checks
  first.
- **The GPT-4 anchoring** (`07` §2.1). Carbon accepted it and asked whether it changes the ranking among the five arms;
  it did not show that it does. `07` §2.1's position stands.

## 5. Decisions for him

**Decided 2026-12-03, his.** Items 1, 2, 3 and 5 as recommended; item 4 rejected after the check in §8. Kept below as
written, with each outcome.

1. **Apply H1-H4, M1-M12 and L1-L5 as written.** *Recommended: yes.* They are corrections, and several protect the
   family reader directly. **Yes.** Applied 2026-12-03, with two figures re-measured
   on the way (§8, last part).
2. **The demo's trial selection (H3):** a seeded random sample of up to 8 trials per story, with the page saying how
   many there were. *Recommended: yes.* The alternative, every trial that passes the hard rules, multiplies the demo's
   cost by roughly ten and breaks the budget. **Yes.**
3. **Count every outside review inside the $30**, today's $0.97 included. *Recommended: yes*, by trimming the demo's
   cap from $7.00 to $5.50 so the caps total stays under $30. Cost overruns are the stated concern, and one total is
   easier to watch than two. **Yes, the cap lowered.** As applied (`03` §4): the pilot's cap also drops from $1.50 to
   $1.25, its own stated bound, to leave room for the pre-launch review at $1.25. Caps total $29.97. Line 6's cap now
   sits just under its central estimate, so the second Sonnet build depends on the first's cost.
4. **One doc per build phase instead of two** (M13). *Recommended: yes.* It keeps the habit of writing before coding at
   half the paperwork. **Rejected.** The recommendation was wrong: it was checked only against these docs, not against
   the earlier projects, where the separation did real work (§8). Each phase keeps a scope doc, an IMPLEMENTATION doc
   and a short plain-English explanation, as the `start-a-phase` skill states.
5. **Whether to re-run the review.** *Recommended: no.* The reasoning summary held most of what a finished review would
   have, and the checks above found its main claims sound. A second run would cost about another dollar for a tidier
   version of the same findings. **No re-run.**

## 6. Lesson for the pre-launch review (`05` Phase 7)

`max_tokens` on OpenRouter covers the model's reasoning as well as its answer. The next review sets a separate, smaller
reasoning budget (or a lower effort) so the answer always has room, and the script says so in its first line.

## 7. Bottom line

- **The measurement plan is sound.** Its arithmetic checks out, and the fixes (a truer floor, the 33 ruling-out
  judgments reported, no pass mark from a null result, clean parsing rules) are small.
- **The demo needed this review most.** Hidden rules, reassurance from silence and an unexplained trial list are exactly
  what `04` §3 warned about, and they would have reached a family. Each now has a fix in code.
- **The fine-tuned arm keeps its place, with a teacher chosen for strength.** If the teacher can't beat the student, the
  result is reported as uninterpretable rather than as a finding.

## 8. A second check: the plan against the earlier projects (added 2026-12-03)

**Why it exists.** §3's verification pass checked Carbon's claims against `00`-`07` and against NIH's file. It never
checked the plan against how Musical Mycelium and Horizon Compact actually ran, and M13 shows the cost: a fix that
read as sensible inside these docs undid a habit both projects relied on. So the process parts of the plan (`05`, the
tag in `07`, `02` §3, `00` §10) were compared with Horizon Compact's `CLAUDE.md`, its `05`, its tooling and its phase
folder, with Musical Mycelium's phase folder and its five `.claude/rules/` files, and with the `start-a-phase` skill.
Each finding is applied and marked where it lands.

### 8.1 Where the plan had drifted from what worked

- **A1. When the scope docs are written.** Horizon Compact wrote its scope docs up front, most on 2026-10-04, and
  writing them found six phase splits before those phases were built: its 8 planned phases became 14. It took about
  7.5 weeks from approved plan to v1.0. This plan said only "written when the repo exists". **Fix:** Phase 0's
  scope and IMPLEMENTATION docs first, then every other phase's scope doc before Phase 1's code, then a calendar
  check in week 1 (`05` §5, §5.1; `04` §6.1). This is also the answer to Carbon's calendar worry, which M13 tried to
  answer by cutting docs.
- **A2. Phase 0 was much thinner than Horizon Compact's.** It said "CI (tests, key check)". Missing: `make check`
  identical to CI, pre-commit hooks with `make setup` and `make doctor`, `ruff` and strict `mypy`,
  `.claude/settings.json` denying `git commit` and `git push`, `docs/KNOWN-GAPS.md` with its START HERE block, the root
  cap. Nobody decided to drop them; they were never written down. **Fix:** `02` §3, `05` Phase 0.
- **A3. The tag froze the scorer, not the instrument.** Horizon Compact's 2026-10-09 patch froze the prompt frame and
  the parsing and failure rules as well, because they decide results as much as the scorer does. **Fix:** `07` §14
  adds the request builder, the parser and the interval code, and official runs run from a checkout of the tag; `05`
  §3.1.
- **A4. Spending caps were not enforced in code.** Horizon Compact's harness refused a sweep past its cap; Musical
  Mycelium put spending behind a typed confirmation, from Patchwork's `confirm_spend`. Here only the prepaid
  Anthropic balance stopped anything. **Fix, merged with M11:** one ledger across every provider, a worst-case check
  that refuses, and a typed yes (`03` §4.1).
- **A5. Working rules missing from `00` §10** that ran in Horizon Compact's `CLAUDE.md`: KNOWN-GAPS first and
  governing; planning closed, changes as dated patches; the three layers per phase; `make check` before every commit;
  one command at a time; Opus for scoping, Sonnet for routine work. **Fix:** `00` §10.

### 8.2 Lessons from Musical Mycelium's rules that carry over

- **A6.** Four, each applied where it fits:
  1. **Test the metric itself** ("a metric you have not tried to break is not a metric"): an arm that answers nothing
     scores 0, a constant answer per rule type scores exactly the floor, and nothing missing ever counts as a pass
     (`07` §6.4).
  2. **Claims first, prose second:** the judgment is checked in code before any explanation is written, and the
     explanation call sees only the checked judgment (`02` §2.6; `04` §3.2). There, prose written beside the claims
     could assert what no claim said.
  3. **One data-licenses file at the repo root** (`01` §6, `02` §3).
  4. **Five runs is the noise floor's minimum**, as input to the deferred Haiku-repeat decision (`07` §9, `04` §1.7).

### 8.3 What the earlier projects confirm, so it stays

The prepaid balance with auto-reload off (a hard stop, not a warning); the scorer proven by reproducing NIH's 0.873
from their real saved answers, which is stronger than Horizon Compact's synthetic-data proof (and §6.4's synthetic
tests now sit beside it); the pre-launch outside review, which Horizon Compact never had; the two tracks; the
skeleton on TREC 2021 patients only, Horizon Compact's placeholder rule carried over correctly.

### 8.4 Carbon's reasoning, re-read for anything §3 missed

Two points: **precision on the ruling-out judgments**, not only recall (added to `07` §6.3; its other error-weighting
suggestion, a confusion matrix, was already there), and **the calendar** (answered by A1). The rest of `08b` maps onto
§2-§3, as far as this re-read found.

### 8.5 Two figures re-measured while applying the fixes (2026-12-03)

- **The floor on the final 1,013 is 656 / 1,013 = 0.648** (M1's 0.648 was on 1,015; unchanged to three places).
  GPT-4 on the 33 ruling-out judgments: recall 28 of 33, precision 28 of 42.
- **H2 is stronger than stated:** 364 of the 482 "not excluded" exclusion labels cite no sentence of the note, against
  94 "not enough information" labels with none. **M9 is stronger than stated:** in a first page of 20 "recruiting"
  leukemia studies from the API, not filtered by age, 15 had no US site listed as recruiting.

### 8.6 What this check did not cover

`01`, `03`, `04` and `06` were not compared line by line with the earlier series' versions of those docs; only their
process parts were. Musical Mycelium's planning series was not re-read, only its phase folder and rules. A grep miss
is not proof of absence, so a later session may still find a habit this pass missed.

**Lesson, for every later review here:** check a fix against how the earlier projects ran, not only against the
documents in front of it.
