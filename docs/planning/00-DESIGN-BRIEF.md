# Nightingale Coxcomb — Design Brief

- **Name:** **Nightingale Coxcomb** (*locked 2026-12-03, his*; §2). "Trial finder" in older text is the working title.
  `08a` keeps it, as the record of what the reviewer was sent.
- **Status:** DRAFT, started 2026-12-01. **Patched 2026-12-03 (his):** the name locked (header, §2, §9 item 1); then `09` §6.1's decisions (§9 items 2, 4, 6;
  checks 4 and 7); a publishability pass before the repo (§3, §8, §9). `09` is the last planning doc;
  planning is closed. Built from his decisions of 2026-11-29 and 2026-12-01 and the measurements
  of 2026-11-29 and 2026-11-30. Pre-IMPLEMENTATION-doc. Anything marked *proposed* is Claude's and waits on his yes.
  **Patched 2026-12-03 (his, `08` §5 and §8):** header read order (`08` done); §3 two overclaims (L2); §4 principle 3
  (M9); §5.3 and §8 (H1, H3); §9 checks 6 closed; §10 working rules carried from Horizon Compact's `CLAUDE.md` (A5).
  **Patched 2026-12-27 (his): v1.0 is for a family's own child too, not only the four stories.** §4 principle 9, §6, §7 and §8: a trial finder (Phase 6.5) and a way to put in
  a family's own situation (Phase 6.6), both before the launch.
- **Date captured:** 2026-12-01
- **Read order (proposed; a slimmer series than Horizon Compact's, five weeks instead of about seven):**
  `00-DESIGN-BRIEF` (this) -> `01-DATA-SOURCES` -> `02-ARCHITECTURE` -> `03-COST-MODEL` -> `04-RISK-REGISTER` ->
  `05-EVOLUTION-PLAN` -> `06-READER-DESIGN-AND-VOCABULARY` -> `07-EVAL-SPEC` -> `08-REVIEW` (an outside read, done
  2026-12-02, plus a check against the earlier projects, 2026-12-03) -> `09-PRIORITIES-AND-OPEN-DECISIONS`.
- **This folder is the canonical record of every design decision.** It travels into the project's repo, so it
  must stand alone. The private record in `job-search-headquarters` (`next/NEXT_PROJECT_SHAPE.md`, the 11/29-12/01
  entries, and `next/TRIAL_FINDER_COST_ESTIMATE_2026_11_29.md`) keeps his words and personal context. If the two
  ever disagree on a design point, this folder is fixed to match his decision, and then this folder governs.

> **THIS FOLDER IS WRITTEN TO BE PUBLISHABLE**, as Horizon Compact's and Musical Mycelium's were. No personal
> context, no raw quotes. Medical wording is held to a stricter bar than usual: see §4 and §10.

---

## 1. The concept (one line)

**Explain, rule by rule and in plain words, why a patient may or may not fit a clinical trial, and measure how
much of a frontier model's accuracy at that task a small free model on a laptop can reach.**

Two halves, one pipeline: a **measured comparison** (five model setups scored on NIH's physician-labeled
benchmark) and a **reader-facing demo** (made-up patient stories, childhood cancer first, matched against real
recruiting trials with every rule quoted and explained).

## 2. The name

**Nightingale Coxcomb** (*locked 2026-12-03, his*). The story behind it: in 1858 Florence Nightingale had 2,000
copies printed of *Mortality of the British Army*, a private reprint, laid out to be easier to read, of a dense appendix to a
Royal Commission report; she called that booklet her "coxcomb". It carried her diagrams arguing that better
hospital hygiene would save many lives (most of the war's deaths were from sickness, not wounds). Taking a dense official document and making it readable is this project's job too. **Get
the history right in public:** per Hugh Small's research (University of York, *Florence Nightingale's Statistical
Diagrams*), she used "coxcomb" for the booklet, never for a diagram; calling her wedge chart "the coxcomb" traces to
a 1914 biography. So no public text calls the chart "her coxcomb" as fact. Known costs, accepted: hearers may spell
it "cockscomb"; the word's archaic senses (a vain fool, a jester's cap); the booklet is about soldiers' deaths, so
the README tells it as evidence that those deaths were preventable (*2026-12-24, his: the site says nothing about the war or its deaths; whether the README does
is his to settle in Phase 7*). The naming constraints it was chosen against are
in `09` §8.

*Before 2026-12-03:* deferred. What he has said he wants, 2026-11-29: light imagery; the spirit of the 1954 Salk
field trial's "Polio Pioneers" (not the term itself; *corrected 2026-12-02: that was a paraphrase, and he does like the word "pioneer"*); it should sound medical, not technical ("Protocol" read as
security to him). The Salk trial is a candidate opening for the README and launch post either way, as the Mayflower
Compact was for Horizon Compact.

## 3. Why this project

**Portfolio role:** one piece beside Patchwork Assurance, Musical Mycelium and Horizon Compact. A public-benefit
use of AI, built and measured as engineering.

**What it adds that the portfolio lacks:**

| Gap | How this project fills it | Confidence |
|---|---|---|
| Local inference | an open-weights model served by Ollama on his own GPU, as a scored arm | definite (smoke test ran 2026-11-30) |
| Quantization tradeoffs | a 4-bit model on a 6 GB card, at one quantization (`q4_k_m`); memory, speed and accuracy measured, not a comparison of quantizations (*patched 2026-12-03, `08` L2*) | definite |
| Evals against a published, human-labeled benchmark | NIH's 1,015 physician-labeled criterion judgments | definite |
| Cost per result across models | cost and time per judgment for every arm, which the original paper did not report | definite |
| Batch API | the three Claude arms | definite |
| Fine-tuning by distillation | a bf16 LoRA fine-tune on a rented GPU, trained on a larger open model's answers (QLoRA dropped 2026-12-02, `05` §4.5) | likely; it is the cut line (§8) |
| Plain-language output, measured | reading level of every explanation, and every rule shown in the trial's own words (*patched 2026-12-03, `08` L2, H1*) | definite |
| Healthcare domain | eligibility criteria, ClinicalTrials.gov | definite |

**What it will not add:** cloud infrastructure (Horizon Compact covered AWS), training a model from scratch,
serving a model to the public at scale.

**The story a technical reader remembers (a direction, not his wording):** *how much of Claude's accuracy at clinical-trial
matching a free model on a laptop can reach, what it costs per judgment, and whether training it on a bigger free
model's answers closes the gap.* (The teacher changed from Claude to an open-weights model on 2026-12-02, `04` §2.1.)

## 4. Design principles (approved by him, 2026-12-01)

1. **It informs; it never decides.** The tool helps a family prepare questions for their care team. It does not
   say anyone can enroll, and every page says so. The final word is the trial team's.
2. **Quote the rule, then explain it.** Every explanation sits beside the trial's own wording, so a reader can
   check it.
3. **Hard rules are code, not model.** Age, condition, and recruiting status at US sites are checked from
   ClinicalTrials.gov's structured fields. **Location is shown, never used to set a trial aside**, because families
   of children with cancer often travel for a trial (*patched 2026-12-03, `08` M9*). The model reads only what needs
   reading.
4. **Accuracy is claimed only against physician labels.** No accuracy number on anything a model wrote or graded.
   The pediatric demo cases carry no score (decided 2026-12-01, §6).
5. **The test set is never trained on, and the split is fixed in writing before any official run**, then tagged,
   as Horizon Compact's analysis plan was.
6. **Publish the results that cut the other way.** If the fine-tune does not help, or the small model is far
   behind, that ships.
7. **Report intervals; don't separate what the data can't.** About 1,015 judgments gives about 3.5 points either
   way once the interval is clustered by patient (measured on GPT-4's answers, `07` §7.1; the earlier "two points"
   treated judgments as independent), and the arms may all land between 0.87 and 0.90.
8. **Disclose contamination risk.** The benchmark's patients have been public since 2016-2022 and may be in any
   model's training data.
9. **Nothing always-on.** The public site serves precomputed results. $0 per visitor. *Patched 2026-12-27 (his):* **with one exception, Phase 6.6's reading of a family's own situation**, which
   runs only when asked, has a monthly maximum, and can be switched off without touching anything else. The finder is free: the reader's browser asks ClinicalTrials.gov.
10. **Every result records what produced it:** model, version, quantization, context size, prompt version, date.
11. **Budget: $30 hard limit, re-plan at $15 spent. No AWS.** (His decisions, 2026-11-29.)

## 5. The measurement

### 5.1 The benchmark

TrialGPT (NIH/NCBI; Jin et al., *Matching Patients to Clinical Trials with Large Language Models*; code and data
public domain as a US government work, citation requested; license read 2026-12-01). It splits matching into
retrieval, criterion-level matching and ranking. **This project is scored on criterion-level matching only:** 1,015
patient-criterion judgments across 105 patient-trial pairs from the SIGIR 2016 cohort, labeled by three physicians
with a consensus answer. Published results: GPT-4 0.873; the physicians individually 0.887-0.900. TrialGPT's
numbers are cited, not re-run. One call covers all of a trial's inclusion (or exclusion) criteria, so the test is
about 210 calls per arm.

### 5.2 The five arms

| arm | what | where it runs |
|---|---|---|
| Opus 5.5 | zero-shot, NIH's prompt | Claude API, Batch |
| Sonnet 5.5 | same | Claude API, Batch |
| Haiku 5.5 | same | Claude API, Batch |
| Open base | an open-weights model, 4-bit, model not yet chosen | his laptop, Ollama |
| Open fine-tuned | the same model after a bf16 LoRA fine-tune on teacher answers | trained on a rented GPU, run on his laptop |

Prompts tuned on one model do not carry over perfectly to another; the starting prompt is NIH's own wording for
every arm, and any change is versioned and applied to all arms.

### 5.3 What is measured

- Criterion-level accuracy against the physicians' consensus, with intervals (method in `07`).
- Cost per judgment and time per judgment, every arm.
- On the demo's explanations: reading level, and whether the model's quotation of each rule matches the trial's text
  (a check on its reading; the rule itself is always shown from the trial's text, `08` H1; `06`, `07`).

### 5.4 The training rule

Teacher answers (from a larger open-weights model, never Claude, decided 2026-12-02, `04` §2.1) come from patients **outside** the test set, proposed:
TREC Clinical Trials 2021. The test patients (SIGIR) are never used for training. Fixed in `07` before any run.

### 5.5 Measured so far (2026-11-30 smoke test, one call)

NIH's prompt, one SIGIR patient, one trial, 4 inclusion criteria, `qwen3:8b` in Ollama: 916 prompt tokens, 250
output tokens, 18 tokens/s generation, about 27 s including a one-time 12 s model load. The model plus a 4096-token
context took 6.0 GB and ran split 30% CPU / 70% GPU: **an 8B at 4-bit does not fully fit this card with a real
prompt.** Output was valid JSON in NIH's format. Not graded. One call is not a result.

## 6. What a visitor does (decided 2026-12-01)

**Example families, precomputed** (his pick):

1. **Pick a patient story.** Four or five made-up cases, **all childhood cancer in v1** (decided 2026-12-01),
   spread across cancers and ages: for example a young child with leukemia, a school-age child with a brain tumor,
   a teenager with a bone sarcoma, a child whose cancer has relapsed. No visitor types in medical details in v1.
2. **See matching trials** from ClinicalTrials.gov, matched in advance; the snapshot date is shown, since trials
   open and close.
3. **For each trial, read each rule:** the trial's own words, a plain-language explanation, one of four labels
   (`06` §4.2, decided 2026-12-02: doesn't seem to stand in the way / may stand in the way / the story doesn't say,
   ask the care team / doesn't seem to apply), and what to ask the care team.
4. **Open the results page:** the five arms side by side, with accuracy, intervals, cost and time.
5. **Open the methods page:** every prompt, split, model version, run count, known limit and failure.

**The pediatric cases are for the demo only (his pick):** no accuracy claim on them; hard rules checked
mechanically; everything else marked unvalidated on the page. Every accuracy number comes from NIH's set.

**Design direction (his, 2026-12-01): welcoming and easy to use, family-first.** Horizon Compact's site went
straight to the numbers; this one must not. The reader is a parent or patient, for whom the statistics matter
least. So the home page and the patient stories lead, in a warm, calm register, and the five-arm comparison and
methods sit one click away for the technical reader. Detail in `06`.

**Added 2026-12-27 (his), for v1.0. The four stories become worked examples, and a family can use the site for their own child:**

1. **Look up trials** (Phase 6.5, `docs/phases/phase-6.5-trial-finder.md`). The kind of childhood cancer, an age and a state give the trials recruiting in the US now, by the same published filters as the stories, and any of them opens rule by
   rule with plain words made and checked in advance. Nothing a visitor enters is sent anywhere but the cancer's name and the number of a trial they open, to ClinicalTrials.gov.
2. **Put in their own situation** (Phase 6.6, `docs/phases/phase-6.6-own-situation.md`). A parent writes it in their own words, and each rule shows the sentences that seem to be about it and a question for the care team.
   **No label and no AI sentence about a real child** (his).

*Why:* the closest of four made-up children is no use to a real family, and a visitor to a project like this expects to be able to use it. "No visitor types in medical details in v1" (item 1) is reversed by this.

**Later (not v1):** ~~a visitor types their own story (live, rate-limited, budget-capped)~~ (*in v1.0 since 2026-12-27, in the form above*); a watch that flags newly
opened trials that fit; more conditions (first candidate: a rare childhood disease that is not cancer, such as
sickle cell disease or cystic fibrosis, same reader and tone); the fine-tuned arm, if it slips past v1.0.

## 7. What it is not

- **Not medical advice and not an enrollment decision.**
- **Not validated on children.** The benchmark has no pediatric cancer cases (counted 2026-11-29); the demo's
  pediatric cases are illustrations.
- **Not a replacement for people who already do this:** trial navigators, nurse navigators, the care team.
- **Not a claim that AI matches doctors.** The physicians' own spread is reported beside every score.
- **Not a judge of a real child's case** (*added 2026-12-27*). It lists trials by filters that are the same for everyone, and sets a parent's words beside a trial's rules. It never says whether a rule is met.

## 8. Definition of done for v1.0 (draft, finalized in `05` and `07`)

- The criterion test run on all five arms, with intervals, cost and time per judgment. **Cut line, fixed in
  advance: if the fine-tune slips, v1.0 ships with four arms and the fifth becomes v1.1.**
- The split and analysis plan written and tagged before the first official run.
- The demo live: patient stories; the trials each story is shown, chosen by a published rule (`08` H3); every rule of
  each trial in its own words, with an explanation or a note that none is available (`08` H1); reading level measured.
- A methods page from which a skeptical reader can re-run every arm from the published inputs.
- *Added 2026-12-27 (his):* the trial finder live, and a family able to put in their own situation, each having met the bar written for it before it was tested (Phases 6.5 and 6.6).
- Total spend at or under $30.
- Target date about 2027-01-03, with builds held to about a quarter of the week alongside other work. *Patched
  2026-12-06 (his, the calendar check):* target **2027-01-17**; the quarter-week pace was never consistent with
  Horizon Compact's measured pace, and the calendar is now a rough sketch reported against each session (`05` §5.1). *Patched 2026-12-27 (his):* **about 2027-01-24, no later than 01/31**, to make room for Phases 6.5 and 6.6.

## 9. Open decisions (his) and open checks (Claude's, live sources only)

**Decided:** 2026-11-29: the project; any-condition benchmark; childhood cancer as the front door; parent or patient
as the reader, reading level measured; five arms; $20-30 budget, re-plan at $15; no AWS; about five weeks; the cut
line. 2026-12-01: example-families demo; pediatric cases demo-only; naming after part of this series; the §4
principles; a welcoming, family-first site (§6); the v1 demo stays within childhood cancer, four or five stories
across cancers and ages (§6); no AWS confirmed (two earlier projects already covered AWS,
and credit access was unreliable).

**Still his:**
1. ~~The name.~~ **Decided 2026-12-03: Nightingale Coxcomb** (§2).
2. The open model (from a live check, below). *Chosen by the Phase 2 bake-off (`09` §6.3); recommended Qwen3.5-4B.*
3. The teacher model. Re-measured in `03` §3.2: Haiku 5.5 on 3,000 calls is about $0.60-2.80; Sonnet 5.5 is roughly
   20 times that per call and does not fit the budget at a useful size. Proposed: Haiku 5.5. **Decided
   2026-12-02, his (`04` §2.1): an open-weights teacher, not Claude.** Anthropic's Commercial Terms D.4 restrict using
   the API "to train competing AI models," and the account the Claude arms run on is not worth risking. **Default
   2026-12-03 (`08` H4): the dense Qwen3.5-27B**, chosen for strength, not speed (`05` §5.2).
4. ~~Whose money pays for API calls.~~ **Decided 2026-12-03 (`09` §6.1 item 5):** his existing Anthropic balance, on a
   key of this project's own, topped up only when a batch's worst case needs it and never past the ceiling in `03`
   §4.1; OpenRouter pays for the reviews from his balance; the GPU provider gets Phase 4's $8 when the first rental
   is due.
5. The repo name (waits on the project's name). *Public from day one: decided 2026-12-01.*
6. ~~Where the site is hosted.~~ **Decided 2026-12-03 (`09` §6.1 item 6): Vercel** (`02` §2.7).

**Claude's checks before later docs depend on them:**
1. Current open-weights models that fit 6 GB with a real prompt, and their licenses. *Checked 2026-12-01, `01` §4;
   a bake-off on non-test patients chooses.*
2. The Hugging Face `ncbi/TrialGPT-Criterion-Annotations` license and format. *Done 2026-12-01: public domain;
   `01` §1.*
3. ClinicalTrials.gov API terms and rate limits. *Partly done 2026-12-01: API works without a key; no published rate
   limit found; current terms still to be read in a browser, `01` §3.*
4. His Anthropic account: prepaid credits and auto-reload off, before the pilot; the balance read on the project's
   first day, since other projects' keys share it; whether a workspace with its own spend limit is available (`09` F6;
   Phase 0).
5. RunPod (or similar) 4090 prices, live, before the fine-tune.
6. ~~How a LoRA adapter gets into Ollama (conversion path).~~ *Checked 2026-12-02:* merged and exported to GGUF, by
   one path for both local arms (`05` §4.5).
7. ~~A reading-level measure for the explanations, and a target level.~~ *Closed by `06` §9; only the library is
   left, Phase 5 (`09` §4).*

## 10. Working rules to carry into the repo's CLAUDE.md

- **Public prose is the author's.** README, launch post and site copy are written by him; Claude interviews,
  outlines and critiques.
- **Claude flags medical wording.** Anything that reads as advice, a promise of eligibility, or false hope gets
  flagged with a neutral version.
- **Claude pushes back when the project starts arguing a conclusion instead of measuring one.**
- **Teach by building.** He is new to local inference, quantization and fine-tuning; explain each piece when it is
  first built, in plain words, with a short check.
- **No commits or pushes by Claude;** commands are provided and he runs them. No AI attribution in commits.
- **Verify time-sensitive facts live** (prices, models, licenses), never from training memory.

*Added 2026-12-03 (`08` §8 A5), carried from Horizon Compact's `CLAUDE.md`, where they ran for two months:*

- **Read `docs/KNOWN-GAPS.md`'s START HERE block first;** it says where the build is. It is newest first and governs
  when it and an older doc disagree.
- **Planning is closed once `09` is approved.** A design change is a dated patch to the doc it belongs in, noted in
  that doc's status line, or it is phase work. No new numbered planning docs.
- **Each phase: scope doc, then IMPLEMENTATION doc approved before any code, then a short plain-English explanation
  written as the phase goes** (`05` §5, the `start-a-phase` skill).
- **`make check` before every commit;** it runs exactly what CI runs. He hates red checks.
- **One terminal command at a time,** with the exact output to look for. **A grep miss is not proof of absence;**
  verify against the repo, not memory.
- **Model choice:** Opus for scoping, design review and stuck debugging; Sonnet for routine implementation,
  especially when usage limits are tight. Remind him occasionally.
- **No paid call without the runner's spend check and his typed yes** (`03` §4.1).

## 11. How we got here (so the reasoning survives)

- **2026-11-29, morning:** picked for the build slot. Widened from pediatric cancer to any condition so NIH's
  benchmark applies; childhood cancer kept as the front door. Budget set at $20-30, AWS dropped. Five arms
  required: three Claude, an open base model, the same model fine-tuned. Cost estimate in the private record.
- **2026-11-29, afternoon:** three naming rounds; none chosen; slept on it.
- **2026-11-30:** a plain-words walkthrough of the pieces, then the smoke test (§5.5).
- **2026-12-01:** this brief started. The demo is example families, precomputed; pediatric cases demo-only. Naming
  waits until part of this series is written.
