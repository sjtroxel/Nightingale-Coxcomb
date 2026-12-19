# Deviations from `eval-v1`

The deviations log `planning/07` §14 requires: every change, after the tag, to how the official runs are sent, stored or
scored, with its date, what changed, why, and **its effect on the runs**. Newest last. Published with the methods.

**Why this file exists, and why it is not in `07`:** `07` §14 says the log goes "in a deviations section at the end of
this file", but `docs/planning/07-EVAL-SPEC.md` is one of the files `benchmark/lock.json` hashes. Appending to it would
change its hash, fail `make lock-check`, and close the official gate for every arm. So the log is this file, beside the
lock it qualifies, and `07` is never edited again. This file is not frozen: it is an append-only record.

A run-code fix is made only for an infrastructure fault, never because of what a model answered. A change to any file
`lock.json` hashes is not a deviation: it is `eval-v2`.

---

## 1. 2026-12-15 — the deviations log lives here, not at the end of `07`

- **What:** this file, `benchmark/deviations-eval-v1.md`.
- **Why:** above. Found writing the Phase 3 IMPLEMENTATION doc (its finding 2); his approval 2026-12-15 ~9:02 AM.
- **Effect on the runs:** none. No official run existed when it was made.

## 2. 2026-12-15 — official scoring runs from a commit matching two locks, not from a checkout of the tag

- **What:** `07` §14 says "the official scoring runs only from a checkout of the tag". The tag (`eval-v1`, commit
  `948d16d`) holds every piece of the analysis (`instrument/`: the parser, the alignment applier, the scorer, the
  analysis, the comparisons, cost and time, the probe's match rule, the results writer), but **nothing that reads a run
  folder and joins those pieces**: `results_bytes` is called by nothing at the tag, and `score.py` scores only GPT-4's
  saved answers. That joining code, `src/nightingale_coxcomb/assemble.py`, is written in Phase 3. It is proved on
  GPT-4's saved answers end to end (it must reproduce 842 of 959) and **frozen by its own hash in
  `benchmark/lock-scoring.json` before the first official Batch**; every official command and the scoring refuse
  unless both `lock.json` and `lock-scoring.json` match. The scoring therefore runs from a commit whose frozen files
  match both, not from the tag.
- **Why:** the tag cannot run what it does not contain. Frozen before any official reply exists, the assembly is in
  the position the instrument was in at the tag. Phase 3 IMPLEMENTATION doc finding 1, D2 (a); his decision
  2026-12-15 ~9:02 AM.
- **Effect on the runs:** none. No official run existed when it was decided. `lock-scoring.json`'s commit and date
  are recorded here when it is written.

## 3. 2026-12-15 — the extra Haiku runs' spread, defined

- **What:** `07` §9 says the five Haiku runs measure Haiku's run-to-run spread, and does not define the figure. It is:
  each run's accuracy over N with its 95% interval (the frozen `analyse`); the range (largest less smallest accuracy
  over N); and the share of the N judgments on which all five runs agree (all correct or all wrong), with its count.
  Descriptive; no comparison uses it; the official Haiku figures everywhere else are run 1's.
- **Why:** a figure defined after the runs could be chosen by them. Phase 3 IMPLEMENTATION doc finding 6, D4 (a); his
  decision 2026-12-15 ~9:02 AM. Written by `assemble.py` into `benchmark/results/eval-v1-extras.json` and frozen with it.
- **Effect on the runs:** none. Defined before any official run.

## 4. 2026-12-15 — a reply from another model is "no reply" at once, without §6.2's retries

- **What:** `07` §5 ("Fallbacks") calls a reply whose answering model is not the one requested "an error, not an
  answer"; §6.2 retries an error that is not an answer up to 3 times before the call is "no reply". In the official
  runs, such a reply is **kept, never resent, and scored "no reply" the first time** (`assemble.py` rule 2;
  `run/backends.py` lets the run go on). It was billed, so its cost is counted in the arm's cost; its tokens are
  left out of the arm's token figures. A probe reply from another model is not counted (`assemble.py` rule 6).
- **Why:** it has never happened (every one of the skeleton's and the pilot's 32 Claude replies answered as
  requested, and no request carries `fallbacks`), and resending it would put new code into the collect-and-charge
  path, the most sensitive code in the project, for an event not expected. Found by the second Opus's review (its
  F2, which called option (a), resending, the literal reading of `07`); his decision 2026-12-15 ~10:09 AM: **(b)**,
  keep the rule and log it here, before any official run.
- **Effect on the runs:** none. Decided before any official run; the record checks name every such reply.

## 5. 2026-12-16 — the record entry 2 promised, and the runs against entries 2-4

Not a new deviation: the facts entries 2 and 4 said would be recorded, written at Phase 3's close.

- **Entry 2's scoring lock:** `benchmark/lock-scoring.json` written 2026-12-16 ~1:00 PM CST by `lock-scoring --write`
  from commit `a56f8ae`: `assemble.py` `03c84cc45b3d3c6a0e2eba2ab8781c3e9ae99d91d2d36aa0b9ba6f3c26d23e31`, `lock.json`
  `c1446de36bb04b43c61eb07cf1a2e2fbb812bff909f677546f029df4144b20ff`. Committed in `ea76a84` (C3), CI green, before the
  first official request (the base arm, 1:20 PM; the first Batch, 20:42:42Z). Every official reply carries the lock's
  hash. The reveal ran once, ~4:03 PM, at commit `d6c33be` (both locks matching, the tracked tree clean,
  every record check passing, as `gate.check_scoring` and the second review's F6 require).
- **Entry 3:** the spread was computed as defined: five Haiku runs, range 4.2 points, all five agreeing on 784 of 959
  judgments (`benchmark/results/eval-v1-extras.json`).
- **Entry 4:** never applied. Every official reply was answered by the model requested (all 1,470 Claude replies, seven runs of 210; record
  check "Model").
- **Run-code fixes during the runs: none.** No official run was stopped, resumed, resubmitted or retried; no attempt
  record exists.
- **Effect on the runs:** none.

## 6. 2026-12-17 — `07` §10 made exact by the arm-5 addendum

- **What:** `07` §10.1 puts arm 5's settings in "a dated addendum ... hashed before the teacher's first call, and
  completed with the exported model's digest before arm 5 is scored", and says "the addendum sets only the seed and the
  total". Read literally, that leaves unset three things the run cannot go without, and it describes one file where the
  scope doc's steps need three moments. Made exact, before any teacher call:
  - **the addendum is three write-once stages**, each hashed into its own lock record naming the previous one's hash
    (`benchmark/arm5/addendum-<n>.toml`, `benchmark/lock-arm5-<n>.json`): stage 1 before the teacher's first call (the
    teacher's file and settings, the draws, the size rule, the training settings and stopping rule, the export path);
    stage 2 after the toy run (only measurements on TREC calls, and the sample size the rule computes from them);
    stage 3 after the export (the student's identity). No stage-1 value can change after it is hashed;
  - **the stratified sample is the first N of a fixed ordering** (each label's calls shuffled by its own seed, then
    interleaved round-robin), so which calls are answered is fixed before N exists;
  - **the validation set is the first ceil(N / 10) calls** of the same ordering over the held-out slice's patients;
  - **training runs at most 3 epochs**, the validation loss read after each, and **one training setting is tried**
    (`07` §10.3 allows up to three).
- **Why:** each of these would otherwise be chosen during Phase 4, after some of its runs were seen. Phase 4 Part 1
  IMPLEMENTATION doc findings 3-4, D3 (a) and D4 (a); his decision 2026-12-17 ~7:59 AM.
- **Effect on the runs:** none on arms 1-4, scored 2026-12-16 before it. Arm 5 and the teacher's reference score have
  not run. No file `lock.json` hashes changes.

## 7. 2026-12-18 — stage 1's training script keeps the frozen base in bf16 (`lock-arm5-1-2.json`)

- **What:** `benchmark/arm5/train.py`, hashed by stage 1, now sets `UNSLOTH_LORA_BASE_INT8=0` before Unsloth is
  imported and records it in `losses.json` and `MERGE-RECORD.json`. Stage 1 is re-locked as
  `benchmark/lock-arm5-1-2.json`; `addendum-1.toml` and every other file it hashes are unchanged, and
  `lock-arm5-1.json` stays as the record of what was hashed before the teacher's first call.
- **Why:** on the Part 1 rental's RTX 3090, Unsloth 2026.12.10 ran a LoRA's frozen 16-bit base in int8 by default
  ("int8 LoRA base on 128 Linear layers"). Stage 1's `precision = "bf16"` (and `05`, which rejected a quantized base)
  does not allow it. The toy run set the variable by hand (`docs/phases/evidence/phase-4/toy-run.md` §6); the fix makes
  the script do what stage 1 already says. Expected at step 2's review (Part 1 IMPLEMENTATION doc §16b, "Noted, not
  changed").
- **Effect on the runs:** none. No setting changes; arms 1-4 do not use the script; the teacher's TREC answers were
  made before it; arm 5 has not been trained. Stage 2 (`lock-arm5-2.json`) names this lock as its previous stage.

## 8. 2026-12-18 — the scoring assembly gains the teacher's and arm 5's scorings (`lock-scoring-2.json`)

- **What:** `src/nightingale_coxcomb/assemble.py`, which `benchmark/lock-scoring.json` hashes, gains two scorings
  beside Phase 3's, never inside it: `build_teacher` (the base arm and the teacher; `07` §10.7's teacher-beats-base
  rule, by the frozen `compare`) and `build_arm5` (everything Phase 3 scored, the teacher and arm 5; P2). Each writes
  its own pair of files once (`benchmark/results/eval-v1-teacher.json` and `-extras.json`, `eval-v1-arm5.json` and
  `-extras.json`), from `run reveal-teacher` and `run reveal-fine`. Its rules 8-11 (the module's docstring) require
  every Part 2 record to carry the arm's highest arm-5 stage lock's hash and the Ollama version and digest the stages
  name, keep the teacher's per-call time out of `LocalTime` (it ran under parallel load), and fix arm 5's one-time
  costs by rule from the ledger's `gpu` charge rows. `build()` was refactored to share its setup; what it produces is
  unchanged. The new version is frozen as `benchmark/lock-scoring-2.json`, written from the commit that holds it and
  committed before the teacher's first official call; `lock-scoring.json` stays as the record of what scored arms 1-4.
- **Why:** Phase 3's assembly scored the four arms run under `eval-v1` and nothing else; the teacher's reference score
  and arm 5 (`07` §10) could not be scored without it. Phase 4 Part 2 IMPLEMENTATION doc §5.3 and §5.6; his decisions
  D1-D7, 2026-12-18 ~11:18 AM.
- **Effect on the runs:** none on arms 1-4. `ARM_RUNS` is unchanged, and `eval-v1.json` and `eval-v1-extras.json`
  rebuild byte for byte from the new file (`make results-check`, and a test with the teacher's and arm 5's run folders
  present). The teacher and arm 5 have not run. From the commit holding the new file until `lock-scoring-2.json` is
  committed, every official send and both reveals are refused (the scoring lock doing its job).

## 9. 2026-12-19 — the training file drops a prompt whose token gap NFC explains

- **What:** `src/nightingale_coxcomb/arm5/build_training.py` (in no lock) drops, counts as "tokenizer gap" and lists in
  `summary.json` a record whose rebuilt prompt is fewer tokens by the counter than Ollama's `prompt_eval_count`, when the
  prompt holds a character Unicode NFC changes. Any other difference still refuses, as the Part 1 IMPLEMENTATION doc
  §10.1 designed. `07` §10's item 2 drops only replies that fail to parse; this is a second, named drop.
- **Why:** the first build from rental A's sample refused on 3 of 3,300 prompts, each holding U+037E GREEK QUESTION
  MARK from trial text. The pinned `tokenizer.json` normalizes with NFC (it becomes ";", one token); Ollama's llama.cpp
  does not (two tokens). Each gap equals the character's count (1, 1, 5). The pod tokenizes with the pinned tokenizer,
  so those three would train arm 5 on prompt tokens it is never shown when Ollama serves it. An input fault, not a
  model's answer. His decision, 2026-12-19 ~9:28 AM. Record: `docs/phases/evidence/phase-4/training/training.md`.
- **Effect on the runs:** arm 5 trains on 2,798 records, at most three fewer than it would have (the three were dropped before parsing; validation unchanged, 285). None on arms 1-4, the
  teacher's score or any scoring: no test prompt holds such a character, and `eval-v1-base` and `eval-v1-teacher` match
  the counter on 210 of 210.
