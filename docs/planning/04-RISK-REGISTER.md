# 04 — Risk Register

- **Status:** DRAFT, 2026-12-02. Facts marked *verified* were checked live that day or in the docs named. Anything
  marked *unverified* is checked before code depends on it. Anything marked *proposed* is Claude's and waits on his yes.
- **Patched 2026-12-03 (his, `08` §5 and §8):** §1.7 the noise-run input; §2.1 and §2.5 the teacher and the GPU
  balance; §3.2 explanations written from checked judgments; new §3.8 (silence read as reassurance, H2) and §3.9
  (which trials a story is shown, H3); §3.3 groups and timing rules (M7, M8); §4.1 enforcement (M11, A4); §6.1 the
  calendar check (A1); §6.2 the phase write-ups (M13 rejected); §7 the checklist; §9 the patch list.
- **Patched 2026-12-03 (his, `09` §7):** §1.7 and §8 item 3, extra noise runs are part of line 2 (F3); §7 item 5, the account (F6).
- **Patched 2026-12-03 (publishability, before the public repo):** §6.2 wording, no personal context.
- **Patched 2026-12-06 (his, Phase 5 scope doc decision 5):** §3.2, an explanation no person has read is not shown.
- **Patched 2026-12-06 (his, the calendar check):** §6.1, the target is 2027-01-17 (`05` §5.1).
- **Patched 2026-12-06 (his, Phase 7 scope doc decision 5):** §3.5, a GitHub issue is public, so issues sit behind a
  form that asks for no child's details.
- **Patched 2026-12-23 (his, Phase 5 Part B doc §11.1):** §3.2, two models read every explanation, a third settles
  what they dispute, and no person reads them; the site says so.
- **Patched 2026-12-21 (his, Phase 5 Part A IMPLEMENTATION doc D1):** §3.3, the splitter's known answer is today's
  records that still hold NIH's split text word for word, scored once on a held-out half.
- **Patched 2026-12-26 (Phase 6 Part A step 0):** §4.4, Vercel's free-plan terms checked.
- **Patched 2026-12-27 (his decision to add Phases 6.5 and 6.6):** new §3.10 to §3.13, a family's own child; §4.3, a second key; new §4.5, a live feature's bill. The full pass is in `docs/phases/phase-6.6-own-situation.md`.
- **Patched 2026-12-30 (his, Phase 6.6 IMPLEMENTATION doc D1, D2, D4):** §3.11, Vercel's terms and the words kept in the tab; §4.5, the limits as they will be built.
- **Read after:** `03-COST-MODEL`. **Read before:** `05-EVOLUTION-PLAN`.
- `03` covered money. This covers everything else that can go wrong, mapped before any code. As with Horizon
  Compact, **the risks that matter most are about whether the measurement means anything.** This project adds a
  second kind that Horizon Compact did not have: **a reader who may be frightened**, a parent reading about trials for
  a sick child. Those risks are ranked as high as the validity ones (§3).

**Severity:** **BLOCKER** = settle before the first commit · **HIGH** = costs real rework or credibility if found
late · **MEDIUM** = plan for it · **LOW** = know it exists.

**Each risk names an owner:** the planning doc (or build step) where the mitigation is specified and checked. A risk
with no owner has not been handled.

---

## 1. Does the measurement mean anything? (validity)

### 1.1 HIGH — The arms may be too close to tell apart

GPT-4 scored 0.873 and the physicians 0.887-0.900. With about 1,015 judgments, an interval is about 3.5 points
either way once it is clustered by patient (measured, `07` §7.1; first written here as two points), so the three Claude arms may all land inside each other's intervals. If the
headline is "Opus beat Sonnet," a reader who checks the intervals will find it isn't supported.

**Mitigation:**
- **Score the arms as paired comparisons.** Every arm answers the same 1,015 judgments, so the useful question for
  each pair is "on the judgments where these two disagree, which is right more often." A paired test is tighter than
  comparing two independent intervals. The method is fixed in `07`.
- **Write down in advance what counts as "different"** (a threshold, not an adjective), as Horizon Compact did.
- **Lead with the questions the data can answer.** The gap between the open model and Claude is likely to be large
  enough to measure. Cost per judgment differs by orders of magnitude, not by points. "Indistinguishable from GPT-4
  at a fraction of the cost" is a finding too.

**Owner:** `07` (the test and the threshold), `06` (how the headline is framed).

### 1.2 HIGH — Contamination: the models may have seen the answers

The SIGIR patients have been public since 2016. The label file, with GPT-4's answers and a column marking the 881
it got right, has been public on Hugging Face since at least 2024 (`01` §1). Any model trained on a recent web crawl
may have seen some of it. This cannot be ruled out from outside, and there is no clean test set to swap in: the
physician labels exist only for these 1,015.

**Mitigation:**
- **Disclose it on the methods page, in its first section**, not in a footnote (`00` §4, principle 8).
- **Use base models from their publishers**, never community fine-tunes that may have trained on the label file
  (`01` §1, already planned).
- **Proposed, cheap, and only suggestive: a memorization probe on the open model.** Give it the first half of a few
  SIGIR patient notes and see whether it completes them word for word. It costs nothing on the laptop. A clean
  result proves little, while a positive one is worth reporting. Not run on the Claude arms, where it would cost
  money and prove as little.
- **Never claim the scores show general clinical ability.** They show performance on this benchmark, which may be
  partly familiar to the models.

**Owner:** `07` (the probe, if adopted), `06` (the methods page wording).

### 1.3 HIGH — Alignment errors would score right answers as wrong, and the 0.873 check does not catch them

The model answers criteria by the numbers the prompt shows it. The physicians labeled criteria by their text. The
pipeline must line the two up (`02` §2.2); 971 of 1,015 match by prefix and 44 need a closer match (`01` §2). A
misaligned criterion compares the model's answer to a different rule's label, and silently costs every arm points.

**What the planned check does not prove.** `02` §2.4 has the scorer reproduce GPT-4's 0.873 from the label file
before it scores anything. That proves the scoring arithmetic and the label mapping. It does not touch alignment,
because GPT-4's answers in the file are already attached to the right criteria. A scorer could pass the 0.873 check
and still misalign the new arms' answers. *(Patch to `02` §2.4, §9 below.)*

**Mitigation:**
- **Every one of the 44 is checked by eye** and either matched or excluded with a recorded reason, before any arm
  runs. That is an hour of reading, not code.
- **A random sample of the 971 prefix matches is checked by eye too**, because a prefix match can still pair the wrong
  rule when two criteria start the same way.
- **The 4 pairs missing from the SIGIR file are found in `trial_info.json` or excluded** before the split is tagged
  (`01` §7).
- **Excluded judgments are counted and published.** If 30 are dropped, the methods page says 985, not 1,015.

**Owner:** the benchmark builder's tests (`05`, the first build phase), the exclusion list in `07`.

### 1.4 HIGH — Format failures could be scored as bad judgment

NIH's prompt was written for GPT-4. A small local model is more likely to return broken JSON, skip a criterion, or
invent a label outside the six. If every unparseable reply counts as wrong, the open model's score mixes "can't follow
the format" with "can't judge the rule," and the fine-tune might look like it improved judgment when it only learned
the format.

**Mitigation:**
- **Report the parse-failure rate per arm, separately from accuracy**, and score accuracy two ways: with failures as
  wrong (the headline, so no arm benefits from failing) and among parsed answers only.
- **One policy for constrained output, applied to every arm.** Ollama and the Claude API can both force JSON, but they
  do it differently. `07` decides whether any arm gets forced JSON, and if so all do, or the difference is reported.
- **Any prompt change is versioned and applied to all five arms** (`00` §5.2, already planned).

**Owner:** `07`.

### 1.5 HIGH — The local model can silently cut off long prompts

If a prompt is longer than the context size Ollama is given, Ollama is known to drop part of it without failing the
call, and the model then judges a patient or a list of rules it only partly saw. *Behaviour on his version (0.40.17) is
unverified.* The smoke test used a 4,096-token context (`00` §5.5). The largest test prompt is about 8,350 characters,
roughly 2,400 tokens, and the model's answer to the largest call (29 criteria) is about 2,000 tokens more before any
thinking. **4,096 is too small for the largest calls.**

**Mitigation:**
- **Set the context from the measured largest prompt plus its answer, with headroom**, the same for both local arms,
  and record it (`02` §2.3, already planned). Measure memory and speed at that size in the bake-off (`01` §4), because a
  larger context may push the model partly onto the CPU.
- **Check every local call for truncation:** compare the prompt tokens Ollama reports with the prompt's own token
  count, and fail the call if they differ. *(Patch to `02` §2.3, §9 below.)*

**Owner:** the model backends (`05`, first local phase), `07` (the context size).

### 1.6 MEDIUM — Choosing settings by peeking at the test set

The effort level, the prompt, the open model, the context size and the parse policy can all be tuned. Tuning any of
them while looking at test-set scores, even informally, biases the result in that arm's favour.

**Mitigation:** already the plan. The pilot (`03` §5) and the bake-off (`01` §4) use TREC 2021 patients only, the split
and settings are written and tagged in `07` before the first official run (`00` §4, principle 5), and anything changed
after official results are seen is published separately as exploratory. **Owner:** `07`.

### 1.7 MEDIUM — One run per arm hides run-to-run variation

The budget allows one official run per Claude arm. A model that thinks gives slightly different answers each time, so
a one-point gap between arms may be smaller than the gap between two runs of the same arm.

**Mitigation, proposed (deferred to the pilot, his call 2026-12-02):** run **Haiku 5.5 twice** (about 15 cents extra at the central guess, `03` §3.1) and report how
much it moved. *(The second local run was dropped, `07` §9, decided 2026-12-02: at temperature 0 it would be a copy.)* That gives a measured floor for "noise" without re-running Opus.
*Added 2026-12-03 (`08` §8 A6):* Musical Mycelium's measured lesson is that five runs is the floor, since three would
have recorded a coin as a reproducible failure; two runs give one difference, not a spread. Five Haiku runs is the
option to price at the pilot (`07` §9). **Owner:** `07`; any extra Haiku run is part of line 2 in `03` §4, inside its cap, not a new line (*patched
2026-12-03, `09` F3*: the caps total $29.97, leaving 3 cents for a new line).

### 1.8 MEDIUM — The arms do not think the same way

The Claude arms think by default, at an effort level fixed by the pilot (`03` §5). The open models may or may not think,
depending on a setting (the smoke test switched it off). Thinking on the laptop is slow, possibly many minutes per
call. Comparing a thinking Claude with a non-thinking local model is legitimate, but it has to be stated, because it is
part of why the arms differ.

**Mitigation:** `07` fixes thinking for the local arms: **off for both** (*decided 2026-12-03, `08` M2*, because the
teacher answers without thinking, so the student never learns to think), and the results page shows each arm's
setting beside its score (`00` §4, principle 10). **Owner:** `07`.

### 1.9 LOW — A model could change or be retired mid-project

Five weeks is short, and a dated model ID is recorded with every response (`02` §2.3). If a model is replaced before
the official runs, the plan uses whichever ID is current when `07` is tagged. **Owner:** `07`.

## 2. The fine-tuned arm (arm 5)

### 2.1 HIGH — Anthropic's terms may not allow training a model on Claude's answers (checked live 2026-12-02)

**Found while writing this register.** Anthropic's Commercial Terms (the API terms, effective 2025-06-17, read live
2026-12-02), section D.4, say a customer may not "access the Services to build a competing product or service,
including to train competing AI models," except as Anthropic expressly approves. The plan in `02` §2.5 and `03` §3.2
does exactly the thing the clause names: it sends prompts to a Claude model in order to train another model on the
answers, and then publishes the result.

**Whether a 4B research model fine-tuned for one benchmark counts as "competing" is not settled by the text,** and
this register does not try to settle it. What is clear is that the clause exists and that the project would be public.
D.4 also brings in the Usage Policy and the Service Specific Terms, which were not read on 2026-12-02 and may say more.

**DECIDED 2026-12-02, his: option A, an open-weights teacher.** What settled it was not a lawsuit, which is not a
realistic risk for a project like this. It was the small chance that a flagged or suspended Anthropic account takes
out the key the three Claude arms run on, and the tools the build depends on. There is no evidence that Anthropic
does this to research projects, so the chance is small, but avoiding it costs one design choice and nothing else.
The options as they were weighed:

- **A. An open-weights teacher** (*recommended; chosen*). A larger open model, run on the same rented GPU as the training or
  on the laptop, writes the teacher answers. The terms question goes away entirely. The fine-tune's question becomes
  "how much of a larger open model's accuracy can a 4B learn," which is still a clean question. The teacher would
  need its own score on the test set, which is free if it runs on rented or local hardware but adds GPU time. The
  Haiku teacher line in `03` (about $1.33) goes away, and GPU time goes up by an amount to be measured.
- **B. Keep a Claude teacher and ask Anthropic for approval first**, in writing. This keeps the "learn from Claude"
  story, but the answer may be slow or a no, and the cut line (§2.2) makes waiting expensive.
- **C. Keep a Claude teacher and do not publish the adapter.** This reduces exposure but does not answer the
  question, because the clause restricts the training, not only the sharing. *Not recommended.*

**What A leaves to settle:** which open model teaches (larger than the 4B student, a plain open license, run on TREC
2021 patients only, like the bake-off; *settled 2026-12-03, `08` H4:* the dense Qwen3.5-27B by default, `05` §5.2); where it runs (the rented GPU or the laptop) and
how long 3,000 calls take there; and its own score on the test set, reported beside the student's as the ceiling the
student is measured against (§2.3). **Owner:** `00` §9 item 3, `03` §3.2 and §4 (re-priced in `05` once the teacher is
picked), `07` (the teacher's score is a reference result, not a sixth arm).

### 2.2 HIGH — The cut line is the most likely line to be used

Every step of distillation is new to him (`00` §9, his own words on 2026-11-30): teacher answers, a training file, a
rented GPU, LoRA training (bf16, not QLoRA, `05` §4.5), converting the adapter so Ollama can load it. Two of those steps (the training library and the
adapter-to-Ollama path) were checked on paper on 2026-12-02 (`05` §4.5) but have never been run. Any one of them failing late pushes arm 5 to v1.1.

**Mitigation:**
- **Prove the whole pipe with a toy run first:** about 50 training examples, a few minutes of GPU, through to an
  adapter that loads in Ollama and answers one prompt. That costs well under a dollar and exposes every integration
  problem before the real run. *Proposed for `05`.*
- **A date by which arm 5 is either trained or cut**, written in `05`, so the decision happens on schedule, not by
  drift.
- **The cut line is a plan, not a failure.** Four arms with a measured cost per judgment is a complete v1.0 (`00` §8).

**Owner:** `05`.

### 2.3 MEDIUM — The student learns the teacher's mistakes

TREC 2021 has no criterion-level physician labels, so teacher answers cannot be filtered for correctness. The student
learns the teacher's wrong answers along with its right ones, so the teacher's score is roughly the student's
ceiling. Whatever the teacher, the student also learns only from the visible answer, not from any thinking behind it.

**Mitigation:** state it as the design, not a flaw. The question is how much of the teacher's accuracy the student
reaches, so the teacher's own test score is reported beside the student's. **Owner:** `07`, `06`.

### 2.4 MEDIUM — The fine-tune could make things worse

A small model fine-tuned on a few thousand examples can learn the output format and lose judgment, or overfit to TREC
2021's style. That is a result, and it ships (`00` §4, principle 6).

**Mitigation:** a held-out slice of the training file shows overfitting during training (`02` §2.5); the base and
fine-tuned arms use the identical prompt, context and settings, so the only difference is the adapter. **Owner:** `07`.

### 2.5 MEDIUM — A rented GPU left running

A forgotten 4090 bills by the hour. A night left on costs more than the whole fine-tune line.

**Mitigation:** prepaid credit only on the GPU provider, loaded with Phase 4's pooled cap ($8, `05` §5; *patched
2026-12-03*, this said the fine-tune line's $5 before lines 3 and 4 were pooled), so a forgotten machine stops when
the balance does (*whether the provider stops a running machine at a zero balance is to check in his account*); the training script shuts the machine down when it ends; a check of the
provider's dashboard is the last step of the phase. **Owner:** `05`.

## 3. The reader (the family-facing demo)

### 3.1 HIGH — It reads as advice, or as hope it cannot back

The reader may be a parent of a child with cancer. A rule marked "looks like a fit" can be read as "my child can get
into this trial," and a trial marked "looks like it rules out" can be read as a door closing. Either reading, acted on,
could cause real distress, and a screenshot of either would damage the project.

**Mitigation:**
- **Principle 1 on every page** (`00` §4): it informs, the trial team decides.
- **Wording rules in `06`:** no "eligible," "qualifies," "can enroll" or "cure"; labels phrased as what the story
  says, not what the child can do; every trial ends with questions for the care team, not a verdict.
- **Claude flags medical wording** in every draft he writes, with a neutral alternative (`00` §10).
- **A person reads every page a visitor can reach before launch.** The demo is four or five stories, so this is
  possible, and it is the check that catches what wording rules miss.

**Owner:** `06`.

### 3.2 HIGH — A clear explanation of a rule can still be wrong

The plain-language call rewrites each judgment for a parent (`02` §2.6). Two things can go wrong, and neither is
caught by the quote check: the explanation can misstate what the rule means, or it can disagree with the judgment it
is explaining. The quote check proves the trial's words are real. It does not prove the explanation is right. And
the pediatric stories carry no physician labels, so nothing scores them (`00` §6).

**Mitigation:**
- **A check in code that the explanation's label matches the judgment's label**, and flags any that don't. *Proposed;
  `02` §2.6 step 6 gains it.*
- **Claims first, prose second** (*added 2026-12-03, `08` §8 A6*): the judgment is checked in code before any
  explanation is written, and the explanation call sees only the checked judgment, the rule and the cited story
  sentences (`02` §2.6, steps 6-7). This is Musical Mycelium's grounding rule: there, prose written beside the claims
  could assert what no claim said.
- **A failed explanation never hides its rule** (`08` H1): the card shows the rule and "no explanation is available
  for this rule" (`06` §7).
- **A human review of every explanation shown**, or, if there are too many, a published sample with the rest marked
  as unreviewed. About 40 trials with many rules each may be several hundred explanations; `06` sets the number once
  the snapshot shows the real count. *Patched 2026-12-06 (his, Phase 5 scope doc decision 5):* **an explanation no
  person has read is not shown**; its card shows the rule, "no explanation is available for this rule" and the
  standing question, the same form as a failed check. How many he reads sets how many rules carry an explanation,
  never whether an unread one reaches a family. *Patched 2026-12-23 (his, Phase 5 Part B doc §11.1), replacing the 12/06
  patch:* the build has about 879. **Two models read every one**, Opus and one from another company; a serious finding that
  holds removes the explanation; he reads the disputed ones and 20 drawn at random; and **the site says who read what, with
  the counts.** *Patched again 2026-12-23, that evening (his; Part B doc §11.1, §18g):* **no person reads them.** A third model, from another
  company, settles what the two dispute, and the site says that no person and no doctor checked them. The remaining risk is larger
  than under either earlier rule, and is accepted knowingly.
- **"Not validated on children" on every pediatric page** (`00` §7, already planned).

**Owner:** `06` (review), `02` §2.6 (the label check).

### 3.3 MEDIUM — A misplaced rule reverses its meaning

ClinicalTrials.gov gives inclusion and exclusion as one block of text (`01` §3). If the splitter puts an exclusion rule
under inclusion, "has had a prior transplant" becomes a requirement instead of a bar, and every downstream judgment
and explanation for that rule is wrong.

**Mitigation, proposed:** **test the splitter against NIH's already-split trials.** NIH's files hold split criteria for
the trials they cover; the same trials' raw text can be fetched from ClinicalTrials.gov by NCT ID, so the splitter can
be scored against a known answer before it touches a pediatric trial. Split failures are logged and shown, never
guessed (`02` §2.6, already planned).

*Patched 2026-12-21 (his, Phase 5 Part A IMPLEMENTATION doc D1):* **the known answer is the current records that still
hold NIH's split text word for word** (147 of the 749 studies fetched 2026-12-21, after whitespace, bullet marks and
markdown escapes are normalized), not NIH's text joined back and re-split: they are in today's markdown form, the
one the stories' trials are in, and NIH's assignment of each paragraph to inclusion or exclusion is the answer. **Halved by a recorded seed; the splitter is developed on one half,
locked, and scored once on the other**, and that first score is the one published (`07` §12).

*Added 2026-12-03 (`08` M7, M8):* two more ways a rule's meaning shifts. **A rule for one group read as a rule for
all:** many pediatric protocols list rules per cohort, so the splitter keeps each rule's heading and the card shows
it, and the splitter's tests include real pediatric records with groups. **A waiting period read as a permanent
bar:** "at least 7 days since the last chemotherapy" is about timing, so the judgment marks timing rules and the card
asks "when would this rule be met?". **Owner:** the demo builder's tests (`05`).

### 3.4 MEDIUM — The trials go stale

Trials open, close and change their criteria. A snapshot that was right on its date can be wrong a month later.

**Mitigation:** the snapshot date on every trial page, a link to each trial's live record by NCT ID, and a line saying
the live record governs (`01` §3, already planned). A rebuild is budgeted (`03` §3.3). **Owner:** `06`.

### 3.5 MEDIUM — Families will write to him asking for help

A public page about trials for children with cancer will reach some parents who are looking for one. Some will write,
by email, LinkedIn or a GitHub issue, asking whether their child fits a trial. He is not a clinician, the tool is not
validated on children, and answering such a message case by case is beyond what the project can responsibly do.

**Mitigation:** a short, kind standing reply, drafted in his words before launch, that points to people whose job this
is: the child's care team, and a free trial-search service run by a cancer organization. Which services, and their
current contact details, are checked live when `06` is written. *Unverified.* The site carries the same pointer.
*Patched 2026-12-06 (his, Phase 7 scope doc decision 5):* **an issue on this public repo is public and indexed**, so a
parent describing a child there would put a real child's details where this project promised none would appear
(§3.6). Issues stay open for technical reports, behind a form whose first line asks people not to post any child's
medical details and links the help page; blank issues are off; the site lists no contact form. An issue that does
describe a child is answered with the standing reply, and the child's details are removed from it.
**Owner:** `06`.

### 3.6 MEDIUM — The made-up stories could resemble a real child

**Mitigation:** each story is built from how that cancer typically presents in public patient-education sources
(`01` §5), never from case reports, news stories or social media about a real child, and every story page says it is
made up. **Owner:** `06`.

### 3.7 LOW — The hard rules in code have their own edge cases

Ages come in years, months, weeks and days, and some trials have no maximum age; a unit mistake would silently set
aside the wrong trials. **Mitigation:** unit tests on real records from the snapshot, and set-aside trials are shown
with their reason (`02` §2.6, already planned). **Owner:** the demo builder's tests (`05`).

### 3.8 HIGH — A story's silence would read as reassurance (*added 2026-12-03, `08` H2*)

The physicians labeled exclusion rules that a note did not mention as "not excluded" far more often than as "not
enough information". *Measured 2026-12-03 on the 1,013:* **364 of the 482 "not excluded" labels cite no sentence of
the note at all**, against 94 "not enough information" labels with no sentence. A model using NIH's prompt learns that
habit, so a parent could be
told that a prior-treatment rule doesn't stand in the way when the story never mentioned prior treatment.
**Mitigation:** on the demo, "doesn't seem to stand in the way" needs a cited story sentence, or it is shown as "the
story doesn't say; ask the care team" (`06` §4.2); the benchmark keeps NIH's labels. **Owner:** `06`, `02` §2.6.

### 3.9 HIGH — An unexplained handful of trials reads as the list (*added 2026-12-03, `08` H3*)

The demo cannot judge every recruiting trial for a story (299 recruiting leukemia studies open to children, `03`
§2.3), so some are chosen. Chosen by an unwritten rule, the handful would look like the answer. And a study's
overall status can be "recruiting" with no US site recruiting: *measured 2026-12-03*, 15 of the first 20 recruiting
leukemia studies the API returned. **Mitigation:** recruiting read from US sites' own status; location shown, never
used to set a trial aside (`08` M9); then a seeded random sample of up to 8, with the page saying how many passed and
linking to the full search (`02` §2.6). **Owner:** `02` §2.6, `06` §7.

### 3.10 HIGH — A judgment about a real child (*added 2026-12-27*)

Until now every child on the site was made up. If a model labels a real child against a real trial, a wrong label reaches a family with nobody in between: Phase 5's reads withheld 26 of 862 labels, and a live page has no reads.
Anthropic's Usage Policy (in effect 2026-12-08) also asks that a qualified person review anything "determining eligibility for" a treatment before the individual sees it. **Mitigation:** no label on a visitor's situation. The model returns
only numbers, code shows the parent's own words beside the rule, and the question goes to the care team. The policy is read again before the launch (*his, 2026-12-27: Anthropic is not asked*). **Owner:** Phase 6.6.

### 3.11 HIGH — A real child's details leave the parent's device (*added 2026-12-27*)

**Mitigation:** consent on the page each time, saying who receives it and for how long; a list of what to leave out; a check on the device for phone numbers, emails, dates and long numbers; nothing stored or logged here; no model that
requires 30-day retention; a privacy page. Built to the main asks of Washington's health-data law, whether or not it applies (*not established; not legal advice*). **What is left:** up to 30 days at Anthropic, longer if flagged.
*Patched 2026-12-30:* **the words pass through Vercel too, whose free-plan terms allow it to train AI on what a site transmits unless that is turned off.** His setting is off, and Phase 7 looks again before the launch. The words are also kept in the reader's own tab until it is closed or they clear them (D4), which on a shared computer someone else could see; one quiet line says so.
**Owner:** Phase 6.6.

### 3.12 MEDIUM — A list of trials reads as a list of matches (*added 2026-12-27*)

**Mitigation:** the filters are named on the page, the same for everyone; set-aside trials are shown with their reasons; location groups and never removes; no ranking and no labels; the page says some trials will be missing and who can search by hand.
**Owner:** Phase 6.5.

### 3.13 MEDIUM — The plain words go stale (*added 2026-12-27*)

Of 535 recruiting trials, 119 had some field changed in the last 30 days (*measured*; how many changed a rule is not known). **Mitigation:** the page compares the live rules with the ones that were read, and hides the plain words if they differ.
**Owner:** Phase 6.5; what is rebuilt after the launch is Phase 7's.

## 4. Money, accounts and the laptop

### 4.1 MEDIUM — Thinking costs more than the plan assumed

Covered in `03`: the pilot measures it on non-test patients and `max_tokens` caps every call (`03` §5). *Patched
2026-12-03 (`08` M11, §8 A4):* the prepaid Anthropic balance stops only Anthropic spending, so spend is tracked in one
ledger across every provider, and the runner refuses a batch whose worst case would pass its line's cap, then asks
for a typed yes (`03` §4.1). Listed here only so the register is complete. **Owner:** `03`.

### 4.2 MEDIUM — Long laptop runs fail halfway

210 calls per local arm, each possibly a minute or more, means runs of hours, on a laptop that can sleep, update or
restart. **Mitigation:** the runner saves each response as it arrives and skips calls that already have a saved response,
so a restart resumes rather than starts over; the Ollama version is recorded per response, since a Windows-side update
could change it mid-run. **Owner:** the model backends (`05`).

### 4.3 LOW — An API key in a public repo

The repo is public from day one (`02` §3). **Mitigation:** the key lives only in his local environment, a CI check fails on
any key-shaped string (`02` §3, already planned), and the prepaid balance limits what a leaked key could spend.
*Patched 2026-12-27:* Phase 6.6's live key is a second one, in a workspace of its own with a monthly maximum, kept in Vercel's settings and never in the browser or the repo.
**Owner:** `02` §3.

### 4.4 LOW — Vercel's free-tier terms not re-checked

`03` §3.4 marks it. A static site of this size is very unlikely to hit a limit. **Owner:** checked before launch (`05`).
*Checked 2026-12-26 (Phase 6 Part A doc §2):* non-commercial use, 100 GB a month, and a site over its limit can be paused.
Read again in Phase 7.

### 4.5 MEDIUM — Strangers can spend the money (*added 2026-12-27*)

Phase 6.6 is the first thing here that costs money when someone else clicks. **Mitigation, in layers:** a limit by address, ~~a bot check,~~ a daily count, and the workspace's monthly maximum, which holds even if the others fail. (*2026-12-30, his: no bot check, because Vercel's puts a script nobody here can vouch for on the page where a parent types. The daily count may run a little low, and the address rule has to be seen to work on the free plan.*) The finder's plain words
are made in advance, so opening trials costs nothing. **What is left:** the feature can go dark for the rest of a month, and the page says so. **Owner:** Phase 6.6.

## 5. How it reads (narrative and reputation)

### 5.1 MEDIUM — "AI matches doctors" is the tempting headline, and it is wrong

If an arm scores near the physicians' 0.887-0.900, the easy line is that AI is as good as a doctor. It is not what was
measured: one task, on adult written case descriptions, possibly partly familiar to the models (§1.2), against
physicians whose own spread is reported beside every score (`00` §7). **Mitigation:** `06` wording rules, the same as
Horizon Compact's: the claim is always "on this benchmark, this model...". **Owner:** `06`.

### 5.2 MEDIUM — "It's just a re-run of NIH's paper"

TrialGPT already did criterion matching. A reader who knows the paper may see nothing new. **Mitigation:** say what is
new, and only that: cost and time per judgment, which the paper did not report; a free model on a laptop as a scored
arm; distillation into it; and a family-facing layer with measured reading level and checked quotes. The re-use of
NIH's benchmark is the point, since it is what makes the numbers comparable. **Owner:** `06`, the README.

### 5.3 LOW — It could look affiliated with NIH or ClinicalTrials.gov

The project leans heavily on both. **Mitigation:** cite them as sources, use no logos, and say plainly on the site that
the project is independent and not endorsed by either. **Owner:** `06`.

## 6. Building it (project risks)

### 6.1 HIGH — Five weeks, at about a quarter of the week, over the holidays, for two products

v1.0 is a benchmark and a demo (`00` §1), each with its own pipeline, plus a site with a different design direction from
Horizon Compact's. The target, about 2027-01-03, falls across Christmas and New Year. Arm 5 has a cut line; nothing
else does. *Patched 2026-12-06 (his, the calendar check):* the target is now **Sunday 2027-01-17**, from an estimate at
Horizon Compact's measured pace (`docs/phases/calendar-check.md` §3); the cut list and the 12/17 re-plan stay as the
levers, and arm 5's rule runs Monday 2027-01-04 (`05` §5.1).

**Mitigation, proposed:**
- **A second cut line for the demo:** three stories instead of four or five, with the rest in v1.1. It keeps the demo's
  shape and saves the most time. *His decision, §8 item 2.*
- **Build order in `05` so that something complete exists early:** the scorer and the Haiku arm first (cheapest, proves
  the pipeline end to end), then the other arms, then the demo. A late slip then cuts scope from the end, not the middle.
- **Re-plan at the halfway point** (about 2026-12-17), against `05`'s phase list, the same way `03` re-plans at $15.
- **A calendar check in week 1** (*added 2026-12-03, `08` §8 A1*), once every phase's scope doc is written. Horizon
  Compact's 8 planned phases became 14 when its scope docs were written, and it took about 7.5 weeks. Finding that
  here in week 1 leaves time to cut or move the date on purpose (`05` §5.1).

**Owner:** `05`.

### 6.2 MEDIUM — He has to be able to explain what he built

Quantization, LoRA, distillation and paired tests are all new to him. A finished project he cannot walk through cold is
worth less than a smaller one he can. **Mitigation:** teach by building (`00` §10): each piece explained in
plain words when it is first built, with a short check, and a short plain-English explanation written during each
phase, as the `start-a-phase` skill requires and both earlier projects did (`05` §5; *patched 2026-12-03:* `08` M13's
proposal to fold this into fewer docs is rejected); then one project-level plain-English doc at Phase 7, as Horizon
Compact had. **Owner:** every phase doc (`05`).

### 6.3 MEDIUM — The name is not chosen, and the repo is public from day one

A repo created under a working name and renamed later keeps the old name in early links and commit history.
**Mitigation:** restart naming after this register or after `05`, as he planned (`00`, header), and settle it before the
repo is created. If it slips, create the repo under a neutral working name; GitHub redirects renamed repos.
**Owner:** `09`.

## 7. Ordered pre-build checklist

1. **Pick the open-weights teacher** (§2.1, decided 2026-12-02: open weights), then re-price `03` §3.2 and §4 in `05`.
2. **No Claude output is ever used as training data** (§2.1). Nothing further to read in Anthropic's terms for this.
3. The 44 unmatched criteria checked by eye, a sample of the prefix matches checked, the 4 missing pairs found or
   excluded (§1.3).
4. The bake-off on TREC 2021 patients, now also measuring memory and speed at the real context size and with thinking
   on and off (§1.5, §1.8; `01` §4).
5. The `03` §6 checks before the first dollar: live prices, exact token counts, the account set up prepaid on the project's own key
   (*patched 2026-12-03, `09` F6*; this said "$15 prepaid").
6. `07` written and tagged: the paired test and its threshold, the parse policy, the context size, the exclusion list,
   the run counts (§1.1, §1.3-§1.8).
7. Before the fine-tune: the toy end-to-end run (§2.2), the GPU provider on prepaid credit (§2.5).
8. Before the demo: the splitter scored against NIH's split trials (§3.3), the label-match check (§3.2), the
   evidence rule (§3.8), the selection rule and US-site status (§3.9).
9. Before launch: every reachable page read by a person (§3.1), the standing reply drafted in his words (§3.5),
   ClinicalTrials.gov's current terms read (`01` §3), the independence statement (§5.3).

## 8. Decisions for him

1. ~~The teacher model (§2.1).~~ **Decided 2026-12-02: an open-weights teacher.** Which model is a live check.
2. **A second cut line for the demo: three stories if time runs short (§6.1).** *Provisionally yes, 2026-12-02*;
   confirmed or dropped in `05` when the schedule is set.
3. **The extra runs for noise: Haiku twice and both local arms twice (§1.7).** *Deferred, his call, 2026-12-02:* no
   spend is committed ahead of need. Decided after the pilot (`03` §5), when a Haiku run's real cost is known. If chosen, they are
   part of line 2 (`09` F3).

**Already decided, not re-opened here:** the five arms, the budget and its re-plan point, no AWS, the demo on Sonnet 5.5,
pediatric stories as demo-only, the repo public from day one.

## 9. Patches this register makes to earlier docs (applied 2026-12-02)

- `02` §2.4: the 0.873 check proves the scoring arithmetic, not the alignment; alignment gets its own check (§1.3).
- `02` §2.3: every local call is checked for a truncated prompt (§1.5).
- `02` §2.6, step 6: the explanation's label must match the judgment's label (§3.2).
- `00` §9, item 3; `02` §2.5; `03` §3.2, §4, §7: the teacher is an open-weights model, no longer Haiku 5.5 (§2.1).

**Applied 2026-12-03, from `08`:** this register's own changes are listed in its status line; the fixes they point to
land in `02`, `03`, `05`, `06` and `07`, each marked where it lands.

## 10. Bottom line

Nothing here says not to build it. Most of the risks are already handled by principles in `00` and the pilot in `03`,
and this register mostly names who checks each one and when.

**Three findings change the plan.** First, the Claude-teacher design runs into a clause in Anthropic's terms, so the
teacher is now an open-weights model (decided 2026-12-02). Second, the scorer's 0.873 check does not prove alignment,
so the 44 unmatched criteria need reading by eye before anything is scored. Third, the 4,096-token context from the
smoke test is too small for the largest test prompts, so the local arms need a measured context size and a truncation
check. **The risks that decide whether the project is worth showing are §1.1 (arms too close to separate), §1.2
(contamination) and §3.1-§3.2 (a frightened reader and an explanation that sounds right but is wrong).** The first two
are handled by saying plainly what the data can and cannot show. The last two need a person to read what the demo
says before anyone else does.
