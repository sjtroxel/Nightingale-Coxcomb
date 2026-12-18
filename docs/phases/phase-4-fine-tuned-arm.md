# Phase 4 — The Fine-Tuned Arm (v0.4, the cut line)

> **Scope doc.** Written 2026-12-06, before any Phase 4 code, from `planning/05` §2, §3.1, §4.5, §5 (Phase 4's row),
> §5.1, §5.2 and §5.3, `planning/07` §3 and §10, `planning/04` §2.1-§2.5, `planning/03` §3.5, §4 and §6 check 4,
> `planning/02` §2.5, `planning/01` §6, `planning/09` F4, §4 and §10 (Phase 4's row), the scope docs for Phases 1-3,
> and the Phase 0 key check's RunPod rule. Live checks that day are marked *checked live 2026-12-06*; secondary
> sources are named as such.
> **APPROVED 2026-12-06 (his)**, with all five decisions at the end taken as recommended. The amendments and patches
> it lists were applied the same day: the Phase 2.5 doc (the lock accepts an arm-5 addendum), the Phase 1 doc's
> amendment block (the Ollama backend's address from config), `planning/07` §3 and §10, and `planning/05` §5.1.
>
> **Amended 2026-12-06 (his, the calendar check, no decision here changes):** the rule's date moves from Monday 12/28
> to **Monday 2027-01-04**, and "Part 2 can start by 12/29" reads "by 01/05". Where this doc says 12/28, read
> 2027-01-04 (`planning/05` §5.1).
>
> **Amended 2026-12-17 (his, the Part 1 IMPLEMENTATION doc `phase-4-fine-tuned-arm-part-1-IMPLEMENTATION.md`, D1-D6
> as recommended, ~7:59 AM):** (1) **the rule is applied as soon as Part 1's record is complete, no later than Monday
> 2027-01-04**, by the same five conditions; "Part 2 can start by 01/05" reads "Part 2's doc can be approved within a
> day" (D1). (2) **The prerequisite "the lock and gate amended to accept the arm-5 addendum" was met in the Phase 2.5
> doc only**; the gate still refuses `fine`. The gate's acceptance and the scoring assembly's reading of the teacher's
> and arm 5's runs are Part 2's, before its first official call (finding 1). (3) **Delivers 3's sample "matching the mix
> of trial-level relevance labels the test set's pairs hold" is superseded by `07` §10.1 as locked** (made exact
> 2026-12-13): equal numbers of calls from each of TREC 2021's three labels (finding 2). (4) **The addendum is three
> write-once, hashed stages** (before the teacher's first call; after the toy run; after the export), not one file
> completed later (finding 4; deviations log entry 6). (5) **The teacher's file is a Q4_K_M GGUF at a pinned Hugging
> Face revision, checked by SHA-256** (D2). (6) **Delivers 2's RunPod key is not made** unless a later step needs one:
> the console and the pod's own key suffice (smaller choice 1). (7) The toy run also passes only with the **zero-step
> identity check** (D6), and every pod carries a **dead-man timer** (D5).
>
> **Amended 2026-12-18 (his, the Part 2 IMPLEMENTATION doc `phase-4-fine-tuned-arm-part-2-IMPLEMENTATION.md`, D1-D7 as
> recommended, ~11:18 AM):** (1) **Delivers 10's export runs on the laptop, not on the rented machine** (D1): the toy
> run found the pod's export of unchanged weights differs from the base arm's in 21 `ssm_a` tensors, 1 ULP, from the
> machine alone (`evidence/phase-4/toy-run.md` §8). So the merged weights come down from the pod and Phase 2's path
> runs where the base arm's export ran; "on the same machine" now means the base arm's machine, and a tensor check
> against the base arm's GGUF passes only if every differing tensor is a LoRA target. `planning/05` §4.5 and §5's
> Phase 4 row patched the same day. (2) **Delivers 9's "Committed" and decision 5 (a)'s training file are superseded**
> (D4): about 25 MB at 3,000 calls, over the large-file hook, so the file is rebuilt byte for byte from the committed
> raw replies by the committed builder; its summary with both files' SHA-256 is committed, and the file itself rides on
> the release beside the adapter. (3) The teacher runs in one rental and training in a second (D2); the teacher's and
> arm 5's results go to new files, leaving Phase 3's `eval-v1.json` unchanged (D3). (4) Delivers 7's and 11's "from a
> checkout of the tag" read as Phase 3 ran it: from a commit matching `lock.json` and a scoring lock
> (`lock-scoring-2.json` here; `planning/05` patched 2026-12-15).
>
> **The sixth scope doc of the series.** Phases 5-7 follow, one at a time, then the calendar check.

## What this phase is for

**The fifth arm, or a clean cut.** A larger open-weights model (the teacher) answers TREC 2021 calls on a rented GPU;
its answers become a training file; a bf16 LoRA adapter is trained on the open base model; the merged model is
exported by the same path as the base arm, loaded into Ollama on the laptop, and scored on the test set once. P2
(fine-tuned vs base) is then the third primary comparison (`planning/07` §7.2), with the teacher's own test score
beside it as the student's rough ceiling. If the pipeline cannot be made to work in time, arm 5 moves to v1.1 by a
rule written now, and four arms with a measured cost per judgment is a complete v1.0 (`planning/00` §8).

**The test of a good Phase 4:** the training file can be shown to hold no test patient and no Claude output; arm 5's
settings were written and hashed before the teacher answered and before training; it was scored once; the GPU was
terminated the moment each job ended, and the provider's dashboard shows nothing running; and if arm 5 was cut, the
record shows a rule cut it, not a score.

## What scoping found

1. **`planning/07` §10 has a contradiction the lock would freeze.** §10.1 takes teacher answers "on TREC 2021 calls,
   excluding the held-out slice's 10 patients", while §10.3 and §10.4 change settings and stop training on "the
   held-out slice's loss". A loss needs targets: the teacher's answers on those 10 patients. As written, the stopping
   rule has nothing to measure. The intent is plain from §3 ("never used for training"): the held-out patients'
   teacher answers are the validation set, used for the loss and never trained on. `07` is frozen at Phase 2.5's
   lock, so the patch belongs before it. Decision 4.

2. **Arm 5's settings do not exist at the lock, so the gate needs a place for them.** Phase 2.5 finding 7 already
   says arm 5's teacher sample and training settings are written in this phase as a dated, hashed addendum, never as
   a change to `eval-v1`. But Phase 2.5's gate accepts an official run only when every frozen file matches the lock,
   and arm 5's model, and the teacher's, are in no lock. **The lock's format and the gate must accept an arm-5
   addendum**, written and hashed here before the teacher's first answer, and completed with the exported model's
   digest before arm 5 is scored. An amendment to the Phase 2.5 doc, made with this doc's approval.

3. **The order of the teacher's runs can save the whole training spend.** `planning/07` §10.7 reports arm 5 as
   uninterpretable if the teacher does not beat the base arm (the 95% interval of the paired difference not wholly
   above zero), "whatever the student scores". That rule needs the teacher's test score and the base arm's (Phase 3).
   **Run the teacher's 210 test calls before its TREC answers,** and the rule is known before the larger spend: if
   the teacher does not beat the base arm, training a student that could only be reported as uninterpretable buys
   nothing. The rule was fixed before any score existed, so applying it early is not a forking path; and arm 5's
   settings are hashed before the teacher's test run (finding 2), so seeing its score cannot move them. Decision 3.

4. **The teacher's test score only means something if it is the same teacher.** The student learns from the teacher's
   answers as produced: one model file, one quantization, one runtime, thinking off, temperature 0. If the teacher's
   test score came from a different quantization or runtime than its training answers, "the teacher beats the base"
   would describe a different teacher. **The addendum fixes the teacher's file, quantization, runtime and settings,
   and both its test run and its TREC answers use them.**

5. **The teacher's runtime and card, checked live.** *Checked live 2026-12-06 (search results from vLLM's recipe and
   Unsloth's docs):* vLLM now runs Qwen3.5-27B (from version 0.17.0), but its recipe puts FP8 on a single 40 GB card
   and bf16 on two 80 GB cards, so **on a 24 GB 4090 the teacher runs at 4-bit in Ollama or llama.cpp**, as
   `planning/05` §5.2 proposed. *Secondary sources only:* a 27B at `Q4_K_M` is reported at about 46 tokens a second for
   one request on a 4090, and its file at 17 to 21 GB. A 48 GB card (an RTX A6000 is listed on RunPod's pages at
   $0.33 an hour on its community cloud, the same as a 4090, though RunPod's own pages disagree) would allow FP8 and
   more parallel requests. **The 20-call timing run settles the card and runtime by cost per valid answer**, never by
   accuracy, which TREC cannot show (Phase 2 finding 2). Running the teacher in Ollama also lets Phase 1's Ollama
   backend call it, at the rented machine's address instead of `localhost`.

6. **RunPod's billing, checked live** (*2026-12-06, RunPod's docs through search results*): a 4090 is listed at **$0.34
   an hour on community cloud and $0.69 on secure cloud** (RunPod's own pages, some showing older figures); **pods stop
   automatically when the balance reaches $0**, which answers `planning/04` §2.5's open check from the docs (confirmed
   in his account before the first rental); and **a stopped pod still bills for its volume disk**, so only
   *terminating* a pod ends every charge. So the rule is terminate, never stop. RunPod's new API keys start `rpa_`,
   which Phase 0's key check already refuses.

7. **Free notebook GPUs are out.** `planning/05` §5.2 left a ten-minute check: Kaggle's T4 and P100 cards are not
   known for bf16. *Checked live 2026-12-06:* Unsloth's Qwen3.5 page also says its custom kernels make training
   noticeably slower on T4 cards, and it needs transformers v5. With bf16 required as well, the free route is closed.

8. **The 12/28 cut needs a rule that reads no score** (Phase 3 decision 2). `planning/05` §5.1 sets a "cut-or-keep
   decision for arm 5 on Monday 12/28"; by then arms 1-4 are likely scored, and a judgment taken then could be moved by
   arm 4's result. Decision 2.

9. **The budget, roughly, on secondary-source speeds.** The pooled cap is **$8** (lines 3 and 4, `planning/05` §5;
   less anything Phase 2 spent on an export rental). At $0.34 an hour: the timing run and the toy run, about an hour;
   the teacher's 210 test calls, under an hour at one request at a time; 3,000 TREC answers, about 11 hours at one
   request at a time and a few hours with parallel requests; training, one to two hours (`planning/03` §3.5); the
   export, under an hour. **Roughly $2 to $6 in all**, inside $8, with the sample sized to what is left (`planning/05`
   §5.2). Every figure here is replaced by the timing run's measurement.

## Delivers

In run order, in two parts, each with its own IMPLEMENTATION doc (decision 1).

**Part 1: checks, the addendum, the timing run and the toy run** (before 12/28)

1. **The checks before any rental** (`planning/03` §6 check 4, `planning/09` §4): RunPod's 4090 price in his console;
   the zero-balance stop and terminate-only billing confirmed in his account (finding 6); Qwen3.5-27B's license read on
   its own model card (`planning/01` §6); the versions of Unsloth, transformers and Ollama on the rented image.
2. **His GPU account:** RunPod, prepaid with the pooled $8 less anything Phase 2 spent, never more (`planning/04`
   §2.5); a new key (`rpa_`), in his password manager, typed into a hidden prompt as the Anthropic key is; the starting
   balance in the ledger.
3. **The arm-5 addendum, written and hashed before any teacher call** (finding 2, `planning/07` §10): the teacher (the
   dense Qwen3.5-27B, `planning/05` §5.2), its file, quantization, runtime and settings (finding 4; thinking off,
   temperature 0, fixed seed, its context size counted as Phase 2 counted the base arm's); **the held-out slice**, 10
   of the 75 TREC patients drawn by seed `20261202` (`planning/07` §3); **the stratified sample's design and seed**,
   matching the mix of trial-level relevance labels the test set's pairs hold (`planning/07` §10.1); **the sample-size
   rule** (as many calls as the money left after the other steps buys at the timing run's measured rate, at most 3,000
   and at least 1,000, or arm 5 is cut); the training settings from Unsloth's Qwen3.5 guide in bf16, and the stopping
   rule (`planning/07` §10.3-§10.4); the export path, the one Phase 2 used.
4. **The timing run** (`planning/05` §5.2): 20 TREC calls, outside the held-out slice, through the teacher on the rented
   card, measuring valid output and cost per valid answer with parallel requests; the MoE model replaces the 27B only
   if the 27B cannot run or cannot answer validly (`planning/07` §10.1). The card and runtime are chosen by cost per
   valid answer (finding 5) and recorded in the addendum. Then the sample size follows from the rule.
5. **The toy run** (`planning/04` §2.2): about 50 teacher answers on TREC calls, outside the held-out slice, to a bf16
   LoRA adapter on the rented card, merged, **exported by Phase 2's path**, loaded into Ollama on the laptop, and
   answering one TREC call that parses. The pod is terminated when it ends. The toy adapter is never scored and never
   published as arm 5.
6. **The cut-or-keep on Monday 12/28, by decision 2's rule**, recorded with each condition's evidence.

**Part 2: the run** (from 12/28, if kept)

7. **The teacher's test score first** (finding 3, decision 3): its 210 test calls under the lock and the addendum,
   scored by the frozen analysis from a checkout of the tag; **the teacher-beats-base rule applied** (`planning/07`
   §10.7). If it fails, the pod is terminated, arm 5 is reported as uninterpretable with the teacher's score, and the
   phase goes to its last step.
8. **The teacher's TREC answers:** the stratified sample, the held-out patients' calls included as the validation set
   (decision 4), parallel requests, every reply raw, write-once, with provenance, through Phase 1's backend. The pod
   is terminated as soon as the last reply is on disk.
9. **The training file** (`planning/05` §4.5): built by a builder that **refuses any SIGIR patient and any record whose
   provenance does not name the open-weights teacher** (`planning/05` §3.1), drops replies that fail to parse by
   `planning/07` §6.1 and counts them (§10.2), and splits training from validation by the held-out slice. Committed
   (decision 5).
10. **Training** on the rented card: bf16 LoRA with Unsloth, the held-out loss recorded at every epoch, stopping at
    the lowest (`planning/07` §10.4); the adapter merged and **exported to `q4_k_m` GGUF by Phase 2's path** on the same
    machine (`planning/05` §4.5); the pod terminated.
11. **Arm 5 scored once** (`planning/07` §10.5): loaded into Ollama on the laptop with the base arm's chat template,
    context size and settings; a TREC call parsing as a check; its digest written into the addendum; then its 210 test
    calls under the lock and the addendum, with the truncation check on every call; scored by the frozen analysis
    from a checkout of the tag, **P2** with its 98.3% interval, and the teacher's score beside it (§10.6). Any re-train
    after this score is seen is exploratory (`planning/05` §2).
12. **The provider's dashboard checked last** (`planning/04` §2.5): no pod running or stopped, no volume left, the
    final balance in the ledger.
13. **What is published** (decision 5).
14. **The plain-English explanation:** **LoRA and distillation**: what an adapter is, what "learning from a teacher's
    answers" can and cannot teach (only the visible answer, never the thinking, `planning/04` §2.3), and why a held-out
    slice stops training. With a short check.

## The rules this phase must not break

- **No test patient is ever training data, and no Claude output is ever training data** (`planning/05` §3.1). The
  training-file builder refuses both, and a test proves it; the teacher's own test answers are never written to a
  training file.
- **Arm 5's settings are hashed before the teacher's first answer** (Delivers 3) and change only on the held-out loss,
  before arm 5 is scored (`planning/07` §10.3).
- **Arm 5 is scored once.** A re-train after its score is seen is exploratory and labeled so (`planning/05` §2).
- **The cut is made by decision 2's rule, never by a score.** The teacher-beats-base rule is the only score-based
  rule, and it was written before any score existed.
- **A rented pod is terminated, never stopped, the moment its job ends** (finding 6), and the balance is never loaded
  past the pooled cap.
- **The base and fine-tuned arms differ only by the adapter** (`planning/05` §3.1): the same publisher's weights, the
  same export path, the same quantization, chat template, context and settings.

## Explicitly not in this phase

- **A Claude teacher**, in any form (`planning/04` §2.1; `planning/05` §6 lists it for after v1.0, only with written
  approval from Anthropic).
- **A second student size, retraining after the score, or tuning on the test set.** After v1.0, if ever (`planning/05`
  §6), and exploratory.
- **The demo, the site and the write-up.** Phases 5-7. P2's place on the results page is Phase 6's.
- **Publishing the merged GGUF** (decision 5): it is rebuilt from the publisher's weights and the adapter by the
  published path.

## Definition of done

Either **arm 5 is scored**:

1. The addendum was written and hashed before the teacher's first call, and completed with the exported model's digest
   before arm 5's first test call.
2. The toy run passed, and the 12/28 rule's conditions are recorded as met.
3. The teacher's test score exists, and the teacher-beats-base rule was applied before its TREC answers.
4. The training file holds no SIGIR patient and no record without open-weights teacher provenance, by test and by a
   check of the committed file; its dropped-reply count is recorded.
5. Arm 5 was trained, exported by Phase 2's path, and scored once under the lock and the addendum; P2 and the
   teacher's reference score are computed by the frozen analysis.

Or **arm 5 is cut**, by decision 2's rule on 12/28 or by the teacher-beats-base rule, with the condition that cut it
recorded, and arm 5 moved to v1.1 in `ROADMAP.md` (`planning/05` §5.3, item 1).

Either way:

6. **No pod is running or stopped, and no volume is left,** by the provider's dashboard, checked last; the ledger
   holds every GPU charge, inside the pooled $8.
7. **`make check` and CI are green,** and the plain-English explanation of LoRA and distillation exists.

## Prerequisites

- **Phase 2 closed with a working export** (`planning/09` F4: if Phase 2 took the fallback, arm 5 is already in v1.1,
  and this phase does not start).
- **Phase 2.5 closed,** with the lock and gate amended to accept the arm-5 addendum (finding 2).
- **Phase 3's base arm scored,** for the teacher-beats-base rule (Part 2 only).
- **His:** the RunPod account, its prepaid balance and key; his typed yes before each rental; the dashboard check.

## Cost

**The pooled lines 3 and 4: central about $4.30, cap $8.00** (`planning/03` §4, `planning/05` §5), less anything
Phase 2 spent on an export rental. Roughly $2 to $6 on secondary-source speeds (finding 9), replaced by the timing
run's measurement. The teacher's test run, the toy run and the export all come from this pool; the laptop's scoring
runs are free.

## Known risks

- **This is the most likely line to be cut** (`planning/04` §2.2), and that is a plan, not a failure.
- **A pod left running.** Prepaid only, terminate-only, the zero-balance stop as the backstop, the dashboard checked
  last (finding 6).
- **The teacher does not beat the base arm.** Then arm 5 is reported as uninterpretable by a rule fixed in advance, and
  the training spend is saved (decision 3).
- **The teacher is slower than the secondary sources suggest.** The sample-size rule shrinks the sample, down to its
  floor of 1,000 calls; below that, arm 5 is cut by decision 2's rule.
- **The fine-tune makes things worse** (`planning/04` §2.4). That is a result, and it ships.
- **The export path behaves differently on the rented machine.** It is the path Phase 2 proved on the base arm, run on
  a different machine; the toy run finds out first.
- **Calendar.** Part 1 sits in week 3 (Christmas) and Part 2 in week 4 (`planning/05` §5.1). Most of each part is
  waiting on a pod; the decision on 12/28 is by rule.

## Decisions for him

Recommendations are Claude's; each decision is his. All five decided 2026-12-06 (his), as recommended; each keeps its
original framing under *Was:* as the record.

1. **DECIDED 2026-12-06 (his): (a), one phase, two IMPLEMENTATION docs.** *Was:* **One phase or two.**
   - (a) **Recommended: one phase, two IMPLEMENTATION docs** (Part 1 before 12/28, Part 2 after it), as Horizon
     Compact's Phase 4 had two (`planning/05` §5). The 12/28 rule sits between them, and Part 2 exists only if Part 1
     passes, so a separate phase number would add a doc without adding a decision point.
   - (b) Split into Phase 4 (Part 1) and Phase 4.5 (Part 2).
2. **DECIDED 2026-12-06 (his): (a).** `planning/05` §5.1 patched. *Was:* **Arm 5's 12/28 rule** (finding 8; Phase 3
   decision 2).
   - (a) **Recommended: kept only if every one of these is true on Monday 12/28, each shown by a recorded fact, and none
     reads an arm's test score:** Phase 2's export worked; the toy run passed (an adapter exported by Phase 2's path
     loads in Ollama on the laptop and its reply to a TREC call parses); the timing run produced valid answers and the
     sample-size rule gives at least 1,000 calls with the money left; the projected cost to finish fits what remains of
     the pooled $8 and the $30 projection; and Part 2 can start by 12/29. **Otherwise arm 5 moves to v1.1**, with the
     failed condition recorded.
   - (b) A judgment on 12/28, as `planning/05` §5.1 reads, with the methods page saying it was made after arms 1-4
     were scored.
3. **DECIDED 2026-12-06 (his): (a), yes.** `planning/07` §10.6-§10.7 patched. *Was:* **The teacher's test score before
   its TREC answers** (finding 3).
   - (a) **Recommended: yes.** The teacher answers the test set first, under the lock and the addendum; the
     teacher-beats-base rule is applied; if it fails, the pod is terminated and arm 5 is reported as uninterpretable
     with the teacher's score, and no training money is spent. A dated patch to `planning/07` §10 (order of items 1 and
     6).
   - (b) As `planning/07` §10 reads: teacher answers, training and the student's score first, the teacher's score as a
     reference afterwards. The same rule, applied after the training spend.
4. **DECIDED 2026-12-06 (his): (a), the validation set.** `planning/07` §3 and §10.1 patched, before any lock. *Was:*
   **The held-out slice's teacher answers** (finding 1).
   - (a) **Recommended: the teacher answers the held-out patients' calls too, as the validation set**, used for the
     loss and the stopping epoch and never trained on. That is what §10.3-§10.4 need and what §3 means.
   - (b) No validation answers: training runs a fixed number of epochs from Unsloth's guide, and §10.3-§10.4 are
     rewritten to say so. Simpler, but overfitting goes unwatched (`planning/04` §2.4).
5. **DECIDED 2026-12-06 (his): (a).** *Was:* **What is published from arm 5.**
   - (a) **Recommended:** **committed to the repo:** the addendum, the training file (the teacher's answers on TREC
     2021, a few megabytes, with Qwen's Apache-2.0 notice, `planning/01` §6), the held-out losses, and arm 5's raw test
     replies (`planning/07` §13); **the adapter as a GitHub release asset** with the same notice, because it is too
     large for the repo's large-file check and a reader needs it to rebuild arm 5 (`planning/05` Phase 6: the methods
     page lets a reader re-run every arm). The merged GGUF is not published: the publisher's weights, the adapter and
     the published export path rebuild it.
   - (b) The training file and raw replies only; the adapter kept private. Smaller, but nobody else can run arm 5.

## Amendments this doc made (applied 2026-12-06, on approval)

- **The Phase 2.5 doc:** the lock's format and the gate accept a dated, hashed arm-5 addendum (finding 2).
- **The Phase 1 doc's amendment block:** the Ollama backend's server address comes from config, never fixed to
  `localhost`, and provenance records the host, so the same backend calls the teacher on the rented machine (finding 5).
- **`planning/07` §3 and §10** (decisions 3 and 4), before the lock; **`planning/05` §5.1** (decision 2).

## Left for the IMPLEMENTATION docs

Part 1: the rented image, its versions and the checks on it; the addendum's format and hash; the teacher's file and
how it is pulled; the timing run's 20 calls and the cost-per-valid-answer comparison; how the laptop reaches the pod
(a tunnel, not a public port); the toy run's 50 calls and steps; the terminate step in every script; the 12/28
record. Part 2: the sample's draw; the parallel request count; the training script, its settings and how the loss is
logged; the merge and export commands; the release asset; the order of his commits.
