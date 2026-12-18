# Phase 4 — The Fine-Tuned Arm, Part 1 (checks, the addendum, the timing run, the toy run): IMPLEMENTATION

> **Plan, and the as-built record as the build goes.** Written 2026-12-17, immediately before the build, from the
> approved scope doc `phase-4-fine-tuned-arm.md` (its findings 1-9, Delivers 1-6, decisions 1-5, its amendment block
> and its "Left for the IMPLEMENTATION docs" list); `planning/07` §3, §5, §6.1, §7.2, §8 and §10 (as locked);
> `planning/05` §3.1, §4.5, §5.1, §5.2 and §5.3; `planning/04` §2.1-§2.5; `planning/03` §3.5, §4, §4.1 and §6;
> `planning/09` F4; the Phase 2 IMPLEMENTATION doc §8 (the export path) and `benchmark/export/` (all of it, its record
> included); the Phase 2.5 IMPLEMENTATION doc §9.3; the Phase 3 IMPLEMENTATION doc (its form, its §3 finding 2 and
> §16e); `benchmark/deviations-eval-v1.md`; `docs/phases/evidence/phase-2/local-token-counts.json`; and the code this
> part builds on (`run/gate.py`, `run/backends.py`'s Ollama path, `run/cli.py`'s `local` command,
> `instrument/request_builder.py`'s TREC loaders, `testset/tokens.py`, `ledger.py`, `keycheck.py`). Every outside fact
> below was checked live that morning unless it says otherwise (§2).
> **APPROVED 2026-12-17 ~7:59 AM (his), D1-D6 all as recommended (§17); the amendments of §3 applied the same
> morning (step 0).**
> Each step is marked `[done]` with its date when it lands. It may turn out wrong; it may not be silently wrong.
> **PART 1 CLOSED 2026-12-18** (§16c): every step done, DoD 1-8 met; **$0.81** of lines 3-4; the arm-5 rule applied:
> **kept**, N 3,000, V 300. Part 2's IMPLEMENTATION doc is next.

**The point of this part, in one line:** prove every piece of the fine-tuned arm's pipeline on TREC patients for
about a dollar or two, fix arm 5's settings in a hashed file before the teacher answers anything, and reach the cut
rule with recorded facts, so that the decision on arm 5 is made by evidence and a rule, never by a score.

**Why two IMPLEMENTATION docs** (the scope doc's decision 1, his, 2026-12-06): Part 2 exists only if the cut rule
keeps arm 5, so its doc is written and approved immediately before it, from what Part 1 measured. This doc fixes what
Part 2 inherits and cannot change: the addendum's first stage (§6) is hashed here.

## 1. What this part delivers

**A cut-rule record whose every condition is a recorded fact, and arm 5's settings hashed before the teacher's first
answer.** In detail:

- **the checks before any rental** (scope Delivers 1), his account opened and loaded (Delivers 2), recorded in
  `docs/phases/evidence/phase-4/checks.md` (§3, §9);
- **the held-out slice and the sample's ordering**, drawn by code from fixed seeds and committed before any teacher
  call (§5);
- **the arm-5 addendum, stage 1**, written and hashed into `benchmark/lock-arm5-1.json` and committed before the
  teacher's first call (scope Delivers 3; §6);
- **the code the runs need**: a parallel Ollama runner for the teacher over an SSH tunnel, the timing summary, the
  training-file builder with the two one-way doors as tests, the training script, the size rule, and the pod scripts
  (§7, §8, §10, §11), all on fakes first, $0;
- **the terminate test** on a throwaway pod, about two cents (§9.2, D5);
- **one rental** holding the timing run (scope Delivers 4), the toy run (Delivers 5) and the zero-step identity
  check (finding 6), the pod terminated when the files are on the laptop (§12, §13);
- **the addendum, stage 2**: the card, the parallel count, the measured rates and the sample size, from the
  rule (§6.3);
- **the cut-rule record** (Delivers 6; D1) and the plain-English explanation of LoRA and distillation (§15).

**Cost: about $1-2.50 of the pooled lines 3-4 ($8.00 cap; nothing spent from it yet)**: one rental of about two to
three and a half hours at $0.34-0.69 an hour, plus the terminate test. Its worst case is bounded by the dead-man
timer (§9.3): four hours at the secure-cloud rate, **$2.76**, plus pennies of disk. No Anthropic or OpenRouter money.

## 2. Facts checked live 2026-12-17

| Thing | Found | Checked against |
|---|---|---|
| **RunPod 4090 price** | **$0.34 an hour community cloud, $0.69 secure cloud** on RunPod's pricing page; other RunPod pages show up to $0.89; a third party lists $0.34 / $0.74. **Billed by the second**, compute and storage | runpod.io GPU pricing pages; docs.runpod.io/pods/pricing. *His console's figure is the one used* (§9.1) |
| **A zero balance** | "Pods are automatically stopped when your account balance reaches $0. Pods with a network volume are stopped and their data is preserved, **while Pods without a network volume are terminated and their data cannot be recovered**." Deploying needs at least one hour's credit | docs.runpod.io/pods/pricing |
| **Stop vs terminate** | A stopped pod keeps its volume disk and bills it at $0.20/GB/month; container disk is cleared and not billed. Terminate deletes everything not on a network volume. **So: no volume disk, no network volume, container disk only** (smaller choice 4), and terminate, never stop | docs.runpod.io/pods/manage-pods; /pods/pricing |
| **Inside a pod** | RunPod sets `RUNPOD_POD_ID` and **`RUNPOD_API_KEY`, "Pod-scoped API key"**; terminate is `DELETE https://api.runpod.io/v2/pods/$RUNPOD_POD_ID` (or `runpodctl pod delete`). **Whether the pod-scoped key may delete its own pod is not documented** (the docs' only self-referencing example is a `stop`): the terminate test settles it (§9.2) | docs.runpod.io/pods/references/environment-variables; /pods/manage-pods |
| **Reaching the pod** | Exposed HTTP ports go through RunPod's proxy and **"Your service becomes publicly accessible"**; none is exposed by default. Full SSH (`ssh root@IP -p PORT -i KEY`) needs a public IP and TCP port 22; the proxied "basic SSH" has no SCP. Public keys are added on the console's credentials page. Port forwarding is not documented: `ssh -L` over full SSH is standard OpenSSH, **unproved on RunPod until the rental** | docs.runpod.io/pods/configuration/use-ssh; /expose-ports |
| **Minimum deposit** | **Not found in RunPod's own docs** (an affiliate page says $10; the billing page offers custom amounts). If it is above $8, that is his call at §9.1 (the pooled cap is $8) | docs.runpod.io/accounts-billing/billing; a third-party page |
| **Unsloth's Qwen3.5 guide** | **"Please use transformers v5 for Qwen3.5. Older versions will not work."** bf16 LoRA VRAM: **4B: 10 GB**; 27B: 56 GB. QLoRA "not recommended ... due to higher than normal quantization differences". Its one text example (the 27B): `FastLanguageModel.from_pretrained(model_name="Qwen/Qwen3.5-27B", load_in_4bit=False, load_in_16bit=True)`, r 16, alpha 16, dropout 0, the seven projection modules, batch 1 × accumulation 4, warmup 10 steps, `adamw_8bit`, `max_seq_length` 2048 ("start small"). **No learning rate, weight decay or scheduler for Qwen3.5.** Saving: `save_pretrained_merged(..., save_method="merged_16bit")`. At inference "you must use the same chat template you trained with". The model is "Causal Language Model with Vision Encoder". No date shown | unsloth.ai/docs/models/qwen3.5/fine-tune |
| **Unsloth's LoRA guide** | learning rate **"we recommend `2e-4` as a starting point"** (LoRA); **1-3 epochs** ("more than 3 epochs offers diminishing returns"); r "Choose 16 or 32"; alpha r or 2r; dropout 0; weight decay **0.01**; warmup 5-10% of steps; scheduler linear or cosine; effective batch 16 recommended (4-16); training on completions only "can further increase accuracy"; "Evaluation early stopping" when eval loss rises | unsloth.ai/docs/get-started/fine-tuning-llms-guide/lora-hyperparameters-guide |
| **Qwen3.5-27B** | **Apache-2.0** (the card's metadata; no separate license section); "Causal Language Model with Vision Encoder", 64 layers in **16 × (3 × Gated DeltaNet → 1 × Gated Attention)**, 4 KV heads of 256 on the attention layers; thinking on by default, switched off by `enable_thinking: False` (no `/nothink` soft switch). The card's Highlights mention "sparse Mixture-of-Experts", which its own layer table contradicts (a plain FFN); `07` §10.1 calls it dense. **The card also points to a newer model** (*corrected at step 1: Qwen3.6-27B, by the repo's commit log; a fetched summary first said "Qwen3.8"*): `07` names Qwen3.5-27B and is frozen, so the teacher does not change | huggingface.co/Qwen/Qwen3.5-27B |
| **The teacher's file, candidates** | Ollama's `qwen3.5:27b-q4_K_M`: 17 GB, manifest `64ae5b1d651f`, model blob `c7e0e920a094` (26.9B, Q4_K_M) plus a 931 MB vision projector; "updated 2 months ago" on one listing, and the default `qwen3.5:27b` tag is a different manifest. **No Qwen-published GGUF of the 27B found**; `bartowski/Qwen_Qwen3.5-27B-GGUF` lists `Q4_K_M` at 17.98 GB. D2 | ollama.com/library/qwen3.5 tags; huggingface.co search |
| **Ollama** | Newest **0.40.23** (2026-12-14); **0.40.22** (2026-12-05), the laptop's pinned version, exists. 0.40.15's notes: "Recurrent and vision GGUF models can now serve more than one request at a time" (Qwen3.5 is recurrent), which is what the teacher's parallel requests need. How `OLLAMA_NUM_PARALLEL` sizes memory is not in the release notes | github.com/ollama/ollama/releases |
| **The ledger** | **$4.75 of $30 spent; lines 3-4 nothing** (Phase 2's export ran in WSL, $0, so the pooled $8 is whole) | `docs/spend-ledger.csv`; `make ledger-check` |
| **TREC 2021** | 75 patients, **15,437 pairs, 30,874 calls**: by TREC's trial-level label, **eligible (2) 4,550 pairs, excluded (1) 4,776, not relevant (0) 6,111** | `retrieved_trials.json` at the pinned commit, counted that morning |
| **The largest TREC prompt** | **5,760 tokens** (`trec-202154__NCT02834013__inc`, the 4B's tokenizer); plus the reply cap 8,192 is 13,952, **under 16,384: every TREC call fits the base arm's window**, so no call is excluded for length | `local-token-counts.json` (`trec_calls.largest`) |
| **The rendered prompt, thinking off** | system turn, user turn, then `<|im_start|>assistant`, newline, `<think>`, two newlines, `</think>`, two newlines; the code's count equals Ollama's `prompt_eval_count` on all 42 calibration calls (difference 0) | `local-token-counts.json` (`rendered_form`, `calibration`) |
| **The publisher's 4B** | `Qwen3_5ForConditionalGeneration` (a vision-language checkpoint), 4,659,865,088 weights; its exported GGUF holds **393 tensors, 4,326,350,848 weights (F32 184, Q4_K 174, Q6_K 35)**, including the multi-token-prediction block as `blk.32.nextn.*` | Phase 2 IMPLEMENTATION doc §8; `benchmark/export/record.md` |
| **The gate** | **refuses the arm `fine` outright** ("arm 5 is Phase 4's addendum", `gate.py` line 93); **nothing reads an addendum**; the scoring assembly maps only the four arms (`assemble.ARM_RUNS`). The frozen comparisons already carry the teacher rule and P2 (`instrument/comparisons.py`) | the code at `01d4e15` |
| **Not checked today** | His RunPod console (price, deposit, public IP on community pods): §9.1. The teacher file's revision and SHA-256, and whether the 27B's `tokenizer.json` equals the 4B's: §3 items 4-5, free, from the Hugging Face tree at step 1 | — |

## 3. What writing this doc found, and the amendments

1. **The scope doc's prerequisite "Phase 2.5 closed, with the lock and gate amended to accept the arm-5 addendum" was
   met on paper only.** The Phase 2.5 doc was amended (§9.3: "Arm 5's addendum is a second file beside it"); no code
   was written, and the gate refuses `fine`. Nothing in Part 1 needs the gate (every call here is a TREC call, a
   development run), so **the gate's acceptance of the addendum, and the scoring assembly's for the teacher and arm 5,
   are Part 2's** (§19), designed with the runs that use them. Part 1 fixes the files they will read (§6).

2. **The scope doc and the locked `07` disagree on the sample's design, and `07` governs.** The scope doc's Delivers 3
   says the sample matches "the mix of trial-level relevance labels the test set's pairs hold". `07` §10.1, made exact
   2026-12-13 (the outside review, finding 3) and locked the next day, says **"equal numbers of calls from each of
   TREC 2021's three trial-level labels ... the addendum sets only the seed and the total."** This doc follows `07`;
   the scope doc gets a dated amendment line.

3. **"The addendum sets only the seed and the total", read literally, leaves three things unset that the run cannot
   go without**: the validation set's size (`07` §3 and §10.1 say the held-out patients' calls are answered, not how
   many), the order in which a stratified sample is taken (so that "the first N" is defined before N is known), and
   the stopping rule's maximum epochs. Each is fixed here before any teacher call (§5, §6; D3), and a deviations-log
   entry records that `07` §10 is made exact by the addendum, as Phase 3's entry 3 did for the Haiku spread. **No
   frozen file changes**, and arms 1-4 are untouched.

4. **The addendum cannot be one file written once.** Scope Delivers 3 hashes it before the teacher's first call; Delivers
   4 records the card and runtime the timing run chooses "in the addendum"; Delivers 11 completes it with the exported
   model's digest. Three moments, each after the last. So the addendum is **three write-once stages**, each hashed into
   its own lock record that names the previous one's hash (§6): stage 1 before any teacher call (here), stage 2 after
   the toy run (here), stage 3 after the export (Part 2). Nothing in stage 1 can change after it is hashed; stages 2
   and 3 add only measurements and identities, never a training setting.

5. **The teacher's file must still exist in Part 2.** The teacher's test score and its training answers must come
   from one file (scope finding 4), and Part 2 is a new rental that downloads it again. Ollama's library tags are
   re-published (one listing says "updated 2 months ago", another "2 weeks ago"), so a tag pinned today may name
   other bytes in January. A GGUF at a pinned Hugging Face revision with its SHA-256 cannot move. **D2.**

6. **The base and fine-tuned arms must differ only by the adapter** (`05` §3.1), and nothing has yet shown that
   Unsloth's merged save of a vision-language checkpoint keeps every tensor the base arm's GGUF holds. The base GGUF
   carries the multi-token-prediction block (`blk.32.nextn.*`); a language-model class may not load it, and a merged
   save may then drop it, or change a dtype, or write a text-only architecture the pinned converter does not register.
   Any of these would make P2 a comparison of two different exports. **The zero-step identity check** (§13.2; D6):
   merge an *untrained* adapter (LoRA's B matrices start at zero, so the merged weights equal the publisher's), export
   it by `export.sh` at the same llama.cpp tag, and compare every tensor of the result with the base arm's GGUF.

7. **The student must be trained on exactly the text Ollama will show it.** The training text is rendered on the
   laptop in the form `local-token-counts.json` records (thinking off: an empty `<think>` block), the form whose token
   count already equals Ollama's `prompt_eval_count` on 42 calls. **The pod applies no chat template**: the training
   script receives the prompt and the completion as strings and learns only the completion (§10). The completion is
   the teacher's visible reply as Ollama returned it, followed by `<|im_end|>`, so the student learns to stop.

8. **The teacher's tokenizer is probably the 4B's, and that is checked, not assumed.** If the 27B's `tokenizer.json`
   at its revision has the 4B's SHA-256, the existing counter applies to the teacher too; the timing run then checks
   `prompt_eval_count` against it on every call (§12.2).

9. **The cut rule's date was a deadline, not a start.** Decision 2 (2026-12-06) lists five conditions, each a recorded
   fact and none a score. Part 1 can finish before Christmas; waiting for Monday 2027-01-04 to read the same facts
   would leave about two weeks idle in the part of the calendar that holds Phases 5-7. **D1.**

10. **Parallel requests change the runner, not the instrument.** `run_ollama` sends one call at a time. The teacher
    needs several at once (`05` §5.2; `08` M12). The request bodies stay the frozen builder's (`ollama_body`); the new
    code is the run loop: a fixed number of workers, each record still write-once, the identity read before and after,
    every reply checked as it lands (§7). And at temperature 0, a reply produced alongside others may differ from the
    same call alone (batched arithmetic); the timing run measures how often (§12.2), and stage 2 fixes the parallel count
    for every later teacher call, test run included, so the "same teacher" (finding 4 of the scope doc) includes it.

11. **A request to the pod never crosses a public port.** RunPod's exposed HTTP ports are public. The pod's Ollama
    listens on the pod's loopback only; the laptop reaches it through `ssh -L`. The runner refuses an Ollama host that
    is not a loopback address (§7.3), so a mistyped public URL cannot send a patient note in the clear. Every call
    here is TREC; in Part 2 the teacher's test run sends the 53 SIGIR patients (public data, NIH's) over the same
    tunnel.

**The amendments, applied at step 0 once he decides** (dated lines; no frozen file changes):
- **(A1)** the scope doc: an amendment block (findings 1, 2, 4; D1's date; D2's file; smaller choice 1's key).
- **(A2)** `benchmark/deviations-eval-v1.md`, entry 6: `07` §10 made exact by the arm-5 addendum (findings 3-4; D3,
  D4); effect on the runs: none, arms 1-4 scored before it.
- **(A3, D1)** `planning/05` §5.1 and `docs/ROADMAP.md`'s Phase 4 row: the rule is applied when Part 1's record is
  complete, no later than Monday 2027-01-04.
- **(A4)** `docs/KNOWN-GAPS.md` START HERE.

## 4. The run set, fixed now

| Run ID (`benchmark/runs/dev/<id>/`) | Model | Calls | Parallel | Where |
|---|---|---|---|---|
| `arm5-timing-p1` | the teacher | the first 20 of the training ordering (§5.2) | 1 | the pod, over the tunnel |
| `arm5-timing-p4` | the teacher | the same 20 | 4 (2 if 4 does not fit, §12.2) | the same |
| `arm5-timing-p8` | the teacher | the same 20, **only if** `p4` held 4 slots with room to spare | 8 | the same |
| `arm5-toy-teacher` | the teacher | the training ordering's calls 21-50, at the chosen parallel count | stage 2's | the same |
| `arm5-toy-validation` | the teacher | the validation ordering's first 5 (§5.3) | the same | the same |
| `arm5-toy-check` | the toy student (`nc-qwen3.5-4b-toy`) | the skeleton's exclusion call, `trec-20212__NCT02917525__exc` (11 criteria) | 1 | the laptop |

All TREC 2021; **no test patient is sent anywhere in Part 1** (`check_calls` refuses one before any request is built,
as in every development run). The toy student is never scored on anything, never published as arm 5, and removed
from the laptop's Ollama after its check (§14).

## 5. The draws, fixed before any teacher call

All three are code (`src/nightingale_coxcomb/arm5/draws.py`, run code, not frozen), each written once to a committed
file by a command that refuses to overwrite, each re-derived by a test from its seed.

### 5.1 The held-out slice (`07` §3)

**10 of the 75 TREC 2021 patients, seed `20261202`** (`eval-v1.toml`'s `[seeds] held_out_slice`): the 75 IDs sorted,
then 10 distinct positions drawn by `random.Random(20261202)` with the same written-out loop as `cli.draw_pairs`
(so the draw does not depend on Python's `random.sample`). Written to `benchmark/arm5/held-out-v1.toml` with the
seed, the IDs and the date. The other 65 are the training pool.

### 5.2 The training ordering (`07` §10.1: equal numbers from each label)

- **Population:** every TREC 2021 call (inclusion and exclusion, both from each pair) whose patient is in the
  training pool. A call's stratum is its pair's TREC label (`retrieved_trials.json`'s `"2"`, `"1"`, `"0"`).
- **Each stratum shuffled** by its own `random.Random` seeded `20261217 + label` (a new seed, written into stage 1;
  `07` §3: every draw's seed is written down), over its calls sorted by request ID.
- **Then interleaved, round-robin, eligible, excluded, not relevant, eligible, ...**, so **every prefix of the
  ordering holds equal numbers from each label, within one**, until a stratum runs out (it never does below 3,000:
  the smallest stratum, eligible, holds about 7,900 training-pool calls: 9,100 × 65/75, exact after the draw).
- **The sample is the first N of this ordering**, N from the size rule (§11). So which calls are answered is fixed
  now, before N exists; the timing run's 20 calls are its first 20, and the toy run's 50 its first 50.
- Written to `benchmark/arm5/order-training-v1.txt`, one request ID per line (about 26,000 lines, about 900 KB, under
  the 1,024 KB large-file hook; measured at build, and if it is over, the file holds the first 6,000, more than the
  rule can ever ask for, smaller choice 2).

### 5.3 The validation ordering

The same construction over the 10 held-out patients' calls, seed `20261218 + label`, written to
`benchmark/arm5/order-validation-v1.txt`. **The validation set is its first V calls, V = ceil(N / 10)** (D3 (a)).

## 6. The arm-5 addendum

### 6.1 The form

`benchmark/arm5/addendum-1.toml`, `addendum-2.toml` (Part 1) and `addendum-3.toml` (Part 2), each read by a pydantic
model that refuses an unknown or missing key (as `eval_settings` does). Each is written once by a command that refuses
to overwrite, then **locked by `lock-arm5 --stage n --write`** into `benchmark/lock-arm5-<n>.json`, which holds: the
addendum file's SHA-256; **every file it depends on** (stage 1: the held-out file and both orderings, the training
script, the pod script, `export.sh`, the Modelfiles); the SHA-256 of `lock.json`'s bytes; the previous stage's lock
hash (none for stage 1); and the commit. A lock is never overwritten; a fix is `lock-arm5-<n>-2.json` with an entry in
the deviations log, as the scoring lock's rule is (`run/lock_scoring.py`). `make check` gains `lock-arm5-check`: each
existing stage still matches.

### 6.2 Stage 1, hashed before the teacher's first call

| Key | Value | From |
|---|---|---|
| `teacher.repo`, `revision`, `file`, `sha256`, `bytes` | D2's file (recommended: a Q4_K_M GGUF at a pinned Hugging Face revision, read at step 1) | D2 |
| `teacher.ollama_version` | **0.40.22**, the laptop's, installed on the pod by Ollama's script with the version set | `07` §5 |
| `teacher.modelfile` | `benchmark/arm5/Modelfile.teacher`: `FROM` the file, and the export Modelfile's `TEMPLATE`, `RENDERER`, `PARSER` lines, so Ollama renders the prompt as it does for both local arms | finding 7 |
| `teacher.settings` | **the base arm's, every one**: `num_ctx` 16,384, `num_predict` 8,192, seed 20261202, `top_k` 20, `top_p` 0.95, `presence_penalty` 0, `think` false; temperature 0 from the frozen builder | scope Delivers 3; `07` §5 |
| `teacher.parallel_rule` | the parallel count with the lowest cost per valid answer in the timing run, among those whose 20 replies were valid at least 18 times (`07` §10.1's threshold) | finding 10 |
| `draws` | the held-out file, both orderings and their seeds (§5) | §5 |
| `sample.size_rule` | §11's formula, min 1,000, max 3,000 training calls; validation V = ceil(N / 10) | scope Delivers 3; D3 |
| `training_file` | the builder's rules (§10.1): TREC only, the teacher's digest only, §6.1's parse, dropped replies counted; verbatim completions with `<|im_end|>`; split by the held-out slice | `05` §3.1; `07` §10.2 |
| `training.settings` | **one setting** (D4): base `Qwen/Qwen3.5-4B` at `851bf6e...`, bf16, LoRA r 16, alpha 16, dropout 0, the seven projection modules (*reach recorded at review, §16b item 3: every layer's feed-forward block and 8 of 32 layers' attention*), bias none; learning rate 2e-4, linear schedule, warmup 5% of steps, weight decay 0.01, `adamw_8bit`, batch 1 × accumulation 16; loss on the completion only; max sequence 16,384; **at most 3 epochs**, validation loss after each, the adapter saved at each; seed 20261202 | Unsloth's guides (§2); `07` §10.3 |
| `training.stopping` | the epoch with the lowest validation loss; a tie goes to the earlier epoch | `07` §10.4 |
| `export` | `benchmark/export/export.sh` at llama.cpp `b12931`, run on the pod against the merged weights; `Q4_K_M`; the base arm's Modelfile lines | `05` §4.5 |

### 6.3 Stage 2, written after the toy run (still before any SIGIR call)

The card (GPU model, community or secure, the console's hourly price that day); the teacher's Ollama manifest digest
as created on the pod; the chosen parallel count by the rule; the measured rates (§12.3, §13.4); **N and V by §11**; the
toy run's outcome; the zero-step check's outcome. Every value is a measurement on TREC calls or a computation from
one, and **no stage-1 value appears in it**. If N comes out under 1,000, stage 2 is still written: it is the record
that cut arm 5.

### 6.4 Stage 3 (Part 2)

The exported student's GGUF SHA-256 and Ollama manifest digest, the adapter's SHA-256 and the chosen epoch, written
after the export and before arm 5's first test call.

## 7. The parallel teacher runner

### 7.1 The command

`local --settings benchmark/arm5/teacher-dev.toml --calls arm5-training --first 20 --parallel 4 --run arm5-timing-p4`,
the existing `local` command with three additions: `--calls arm5-training|arm5-validation` takes calls from a
committed ordering (§5) (`--calls` already takes `bakeoff`, and `--first` already keeps the first N), `--from K` starts
at the K-th (1-based), and `--parallel P` sends with P workers. *(Worded 2026-12-17 at step 2's prompt to match the
existing flags; the doc first wrote `--order training`.)* `teacher-dev.toml` is a
development settings file whose `[ollama]` block equals stage 1's teacher settings, with `host =
"http://127.0.0.1:11435"` (the tunnel's laptop end) and the teacher's model name. With no new argument, `local` is what
it was, byte for byte (a test).

### 7.2 What changes in `run/backends.py`

`run_ollama_parallel(http, calls, ctx, workers)`, beside `run_ollama`, which is untouched:

- the same `check_calls`, `_pin_run` (the parallel count joins the pinned setup, so a resume at another count is
  refused), `_recheck_saved` and identity read before the first call;
- a thread pool of `workers`; each worker runs the existing `_ollama_call` unchanged (request saved, raw reply saved
  before anything reads it, `check_reply` on every reply);
- **a stop in any worker stops new submissions**; calls in flight finish and are saved; the first exception is raised
  after the pool drains, with a count of what finished;
- the identity read again after the pool drains, compared as now;
- **timing:** each reply keeps its own `seconds` (from send to reply, which under parallel load is not the call's
  compute time), and the run record gains the wall-clock start and end of the whole run, which is what the cost per
  valid answer uses (§12.3).

### 7.3 Two guards

- **The loopback rule:** any run whose `[ollama] host` is not `localhost`, `127.0.0.1` or `[::1]` is refused before a
  request is built (finding 11). Every existing settings file already uses `localhost`.
- **The memory reading under parallel load** (`/api/ps`, read after each reply) is kept; a failed read stays a `None`.

## 8. The timing summary (`arm5 timing`)

Reads the timing runs and prints, then writes `docs/phases/evidence/phase-4/timing.json` and `timing.md`: per run, the
valid replies (parsed under `07` §6.1 by the frozen parser, not cut off) out of 20; wall seconds; **seconds per valid
answer**; visible tokens per reply (mean, median, largest); `prompt_eval_count` against the counter's count per call
(finding 8; any difference listed); the share of calls whose reply at P differs from the reply at P=1, byte for byte
(finding 10, recorded, not acted on); and the peak memory reading. Then the parallel rule of §6.2 picks P.

## 9. The account, the terminate test and the dead-man timer

### 9.1 His checks and account (scope Delivers 1-2), recorded in `checks.md`

1. **Price:** the 4090's community and secure hourly rates in his console, that day.
2. **Deposit:** RunPod prepaid with **$8.00, no more**, auto-pay off. If the console's minimum deposit is above $8, he
   decides there (load the minimum and treat $8 as the stop, or another provider); `03` §4.1's ceiling arithmetic
   assumed $8.
3. **The zero-balance rule** as his console states it (§2's quote).
4. **SSH:** his public key (a new `ed25519` key for this, smaller choice 1) added on the credentials page; whether
   community 4090 pods list a public IP with TCP 22 (full SSH; if not, secure cloud).
5. **The ledger:** a `balance` row for `gpu`, the starting $8.00 (or the deposit).

### 9.2 The terminate test (D5)

A throwaway pod, the cheapest GPU listed, container disk 5 GB, no volume. Inside it: `pod.sh deadman 2`, which starts
a background timer that, after 2 minutes, sends `DELETE https://api.runpod.io/v2/pods/$RUNPOD_POD_ID` with
`Authorization: Bearer $RUNPOD_API_KEY` and logs the HTTP status. **Passed if the pod disappears from the console by
itself.** Cost: about two cents. If the pod-scoped key may not delete, the timer's fallback is `runpodctl pod stop`
(tested the same way), and if neither works, D5 (b) applies: his manual terminate, a phone alarm at the timer's time,
and the zero-balance stop as the backstop.

### 9.3 The dead-man timer, on every pod

The first command in every pod (§12.1) is `pod.sh deadman <minutes>`: **240 for the Part 1 rental**, so the rental's
worst case is four hours at the price he chose ($2.76 at the secure rate). `pod.sh deadman` again re-arms it (the old
timer is killed). **No script terminates the pod on success**, because the files are still on it: at the end of each
job the script re-arms the timer at 45 minutes for the transfer, he terminates from the console once the files are
on the laptop, and the timer is what ends the pod if he does not.

## 10. The training file and the training script

### 10.1 The builder (`arm5 build-training`), on the laptop

- **Input:** run folders named on the command line. **Output:** `training.jsonl` and `validation.jsonl`, one record per
  kept reply: `{"request_id", "prompt", "completion", "provenance"}`, where `prompt` is the rendered text (finding 7),
  `completion` is the reply's `message.content` verbatim followed by `<|im_end|>`, and `provenance` carries the run ID,
  the backend, the model name, the manifest digest and the reply record's SHA-256.
- **It refuses, before writing a line** (`05` §3.1, both one-way doors): any record whose patient ID is not a TREC
  2021 ID (so any SIGIR patient); any record whose backend is not `ollama`, or whose model digest is not the teacher's
  in the addendum (so any Claude reply, and any local reply from another model); any training record whose patient is
  in the held-out slice, and any validation record whose patient is not. **A test for each refusal**, with a fake
  Claude record and a fake SIGIR record among the fixtures.
- **It drops**, and counts by kind: replies that do not parse under `07` §6.1 or were cut off (`07` §10.2). Kept
  replies are kept whole, including any criterion they skipped.
- **It checks** that each prompt's token count equals the counter's count for that request ID, and refuses a
  difference.
- Standard library plus the frozen parser and the counter; no new dependency.

### 10.2 The training script (`benchmark/arm5/train.py`), on the pod

Runs in its own venv on the pod (never in `uv.lock`, as the export's tools are not), from a requirements file whose
resolved versions are frozen to `benchmark/arm5/pip-freeze-train.txt` at the rental. It:

1. loads `Qwen/Qwen3.5-4B` at revision `851bf6e...` through Unsloth (`FastLanguageModel`, `load_in_16bit=True`,
   `load_in_4bit=False`), checking each downloaded file against `benchmark/export/weights-sha256.txt`;
2. tokenizes each record's `prompt` and `completion` separately and joins them, so the completion's tokens are
   exactly the ones masked in (loss on the completion only); checks the prompt's length against the record's count;
3. trains with stage 1's settings, evaluating the validation loss after every epoch, saving the adapter each time,
   writing `losses.json` (training loss per step, validation loss per epoch);
4. keeps the epoch with the lowest validation loss (§6.2), merges it with `save_pretrained_merged(...,
   "merged_16bit")`, and copies the publisher's non-weight files (tokenizer, configs) into the merged folder from the
   checked download, never Unsloth's copies;
5. with `--steps 0`, merges an untrained adapter: the zero-step identity check (§13.2).

How Unsloth and TRL take a prompt-and-completion pair and mask the prompt is checked against their current docs at
build (Context7), not assumed here.

## 11. The size rule (`arm5 size`)

From stage 2's measurements, all in dollars at the console's price, each per-call figure × 1.25 (headroom):

- `a` = the teacher's cost per valid answer at the chosen parallel count (§12.3), plus a share of the setup minutes
  measured on this rental, spread over 1,000 calls;
- `t` = the training cost per kept example for 3 epochs and the three validation passes, from the toy run's measured
  training tokens per second and the sample's mean tokens (§13.4);
- `F` = Part 2's fixed costs: setup (measured here), the export (measured here), the transfer, and the teacher's 210
  test calls at `a` each;
- `R` = $8.00 less every `gpu` charge in the ledger.

**N = min(3,000, floor((R − F) / (1.1·a + t)))**, the 1.1 paying for the validation calls (V = ceil(N / 10)). **If N
< 1,000, the rule's third condition fails and arm 5 is cut.** Tested on fixed inputs. The rates come only from TREC
calls; nothing here reads a score.

## 12. The rental, part A: the teacher

### 12.1 Bring-up (`benchmark/arm5/pod.sh`, one step at a time, as `export.sh` is)

The pod: a 4090 (the cheapest listing with a public IP and TCP 22), RunPod's PyTorch template, **container disk 120
GB, volume 0, no network volume**. Then, in his terminal, one command at a time:

1. `ssh` in; `pod.sh deadman 240`.
2. `pod.sh ollama`: installs Ollama 0.40.22 by its install script with the version set; starts `ollama serve` with
   `OLLAMA_HOST=127.0.0.1:11434`, `OLLAMA_NUM_PARALLEL=1`, `OLLAMA_KEEP_ALIVE=-1`; prints the version.
3. `pod.sh teacher`: downloads D2's file, checks its size and SHA-256 against stage 1, `ollama create
   nc-qwen3.5-27b-teacher -f Modelfile.teacher`, prints the manifest digest.
4. On the laptop: `ssh -N -L 11435:127.0.0.1:11434 ...` in a second terminal (the tunnel); `curl
   http://127.0.0.1:11435/api/version` prints 0.40.22.

### 12.2 The timing run

`arm5-timing-p1`, then `pod.sh ollama-restart 4` and `arm5-timing-p4`; `p8` only if `/api/ps` showed the model and
four slots fully on the GPU with at least 4 GB free. *Arithmetic, unverified:* the 27B's 16 attention layers × 2 × 4
KV heads × 256 × 2 bytes is about 64 KB a token, about 1 GB per 16,384-token slot, so four slots and a 17-18 GB file
fit 24 GB; eight may not. If `p4` does not fit, `p2`.

Then `arm5 timing` (§8). **If the 27B produces fewer than 18 valid replies of 20 at P=1**, `07` §10.1 replaces it with
Qwen3.5-35B-A3B: that is a new stage-1 addendum (`lock-arm5-1-2.json`, a deviations entry), written and committed
before its first call, and so not in this rental unless he chooses to stop and commit from the laptop mid-rental (the
pod idles meanwhile, at most a few cents).

### 12.3 The rest of the teacher's toy answers

`arm5-toy-teacher` (training calls 21-50) and `arm5-toy-validation` (validation calls 1-5), at the chosen parallel
count. Then `pod.sh ollama-stop` frees the GPU. **Measured and kept for stage 2:** minutes from pod start to the first
reply (setup), and seconds per valid answer at the chosen count (from the timing run at that count, the larger sample
being the 30 toy calls added to its 20).

## 13. The rental, part B: the toy run

### 13.1 The training environment

`pod.sh train-env`: a venv, Unsloth and its requirements (transformers v5), the freeze written; the 4B's files
downloaded at `851bf6e...` and checked. `pod.sh export-tools`: `export.sh tools`, unchanged (its own venv, transformers
4.57.6, llama.cpp `b12931`).

### 13.2 The zero-step identity check (D6)

`train.py --steps 0` writes `merged-zero/`; `EXPORT_WEIGHTS=merged-zero EXPORT_NAME=zero export.sh convert`, `quantize`,
`inspect`; then `arm5 compare-gguf` (gguf-py from the tag) against the base arm's GGUF, copied up from the laptop's
`~/nc-export/` (2.8 GB; or rebuilt on the pod from the publisher's weights by `export.sh` as it stands, whichever the
uplink makes quicker, smaller choice 5). **Passes if every tensor's name, type, shape and bytes are equal.** Metadata
keys may differ (the converter copies names from the config) and are listed.

**If only tensors that LoRA never touches are missing or different** (the multi-token-prediction block, the vision
tower's), **they are taken from the publisher's own shards** into the merged folder before conversion, and the check
is run again; the rule is written now so it is not chosen after a failure is seen (smaller choice 6). Any other
difference fails the toy run.

### 13.3 The toy adapter

`arm5 build-training` on the laptop from `arm5-timing-p1` (its 20 replies; P=1's are kept so the training answers are
unbatched where they can be), `arm5-toy-teacher` and `arm5-toy-validation`; `scp` the two files up. Then `train.py`
on the kept training records (up to 50) with stage 1's settings except **one epoch** (a toy run proves the path, not
the settings), validation loss logged; merge; `export.sh convert`, `quantize`, `inspect` as `toy`. `scp` down: the
toy GGUF, `losses.json`, the adapter, the logs, both freezes.

### 13.4 Measured for stage 2

Training tokens per second (from the trainer's log); the export's minutes; the transfer's minutes and megabytes per
second; peak GPU memory during training (`nvidia-smi` sampled by `pod.sh`).

Then he terminates the pod from the console, and checks the dashboard (§14).

## 14. Back on the laptop

1. `ollama create nc-qwen3.5-4b-toy` from the toy GGUF and the base arm's Modelfile lines (the `FROM` path changed).
2. `local --settings benchmark/arm5/toy-check.toml --run arm5-toy-check`: the skeleton's exclusion call on the toy
   model with the base arm's settings. **Passes if it replies and the reply parses under `07` §6.1** (no accuracy is
   read; a parse is the whole test), and `/api/ps` shows it fully on the GPU at 16,384.
3. `ollama rm nc-qwen3.5-4b-toy`. The toy GGUF is deleted; the adapter and losses are kept as evidence, uncommitted
   if over the large-file hook.
4. **The dashboard:** no pod running or stopped, no volume, no network volume; the balance read into the ledger as a
   `balance` row and the rental's cost as a `charge` row (line 4, the note naming both uses, smaller choice 3).

## 15. The plain-English explanation (`docs/lora-and-distillation-explained.md`)

Written as the toy run is built, the first time LoRA runs (`CLAUDE.md`: teach by building): what an adapter is (a
small set of added weights, trained while the model's own stay frozen, then folded in); what learning from a teacher's
answers can and cannot teach (only the visible answer, never the thinking, `04` §2.3; and the teacher's mistakes along
with its right answers, §2.3); why a held-out slice decides when training stops; why the zero-step check exists. With
a short check of three or four questions for him.

## 16. Definition of done, and the proof of each

| # | Scope item | Proof |
|---|---|---|
| 1 | The checks before any rental; his account loaded with no more than $8 | `evidence/phase-4/checks.md`; the ledger's `gpu` balance row |
| 2 | Stage 1 written and hashed **before the teacher's first call** | `lock-arm5-1.json` in a commit dated before the first `arm5-timing-p1` reply's `started_utc`; `lock-arm5-check` green in CI |
| 3 | The timing run: the card, runtime and parallel count chosen by cost per valid answer; the 18-of-20 rule applied | `timing.md`, `timing.json`; the runs |
| 4 | The toy run passed: the zero-step identity check; the toy adapter merged, exported by `export.sh`, loaded on the laptop, one TREC reply parsing | `toy-run.md` with the comparison's output and the check run |
| 5 | Stage 2 written, with N by the rule | `addendum-2.toml`, `lock-arm5-2.json` |
| 6 | The cut rule's five conditions recorded, each with its evidence, and the outcome | `evidence/phase-4/cut-rule.md`; if cut, `ROADMAP.md` moves arm 5 to v1.1 |
| 7 | No pod running or stopped, no volume; every GPU charge in the ledger, inside $8 | `checks.md`'s dashboard line, dated after the last rental; `make ledger-check` |
| 8 | `make check` and CI green; the LoRA and distillation explanation exists | CI on the close commit; the file |

## 16a. Order of work

| Step | What | Who | Commit |
|---|---|---|---|
| 0 **[done 2026-12-17 ~8:10 AM]** | He takes D1-D6; the amendments (§3) applied | him; Opus | ~~C1~~ **folded into C2** (his call, 2026-12-17 ~8:05 AM: nothing between them needs a clean tree) |
| 1 **[done 2026-12-17: Claude's part ~8:20 AM; his §9.1 items ~10:50-11:30 AM, `evidence/phase-4/checks.md`: $10 deposited (the console's minimum; $8 stays the stop, his call), community 4090 $0.34, full SSH through a public IP proved]** | The free checks: the teacher file's revision, SHA-256 and license notice; the 27B's tokenizer hash against the 4B's; Ollama's install script takes a version; his console (§9.1); his SSH key | Opus; him | in C2 |
| 2 **[done 2026-12-17 ~9:15 AM: built by Sonnet (report `scratch/p4-s2-report.md`), reviewed by Opus, three fixes at review, §16b]** | The code: `arm5/draws.py`, the addendum models and `lock-arm5`, `run_ollama_parallel` and `local`'s three flags, the loopback rule, `arm5 timing`, `arm5 build-training`, `arm5 size`, `arm5 compare-gguf`, `train.py`, `pod.sh`, `export.sh`'s two variables (defaults unchanged, so `export.sh` with none set is the Phase 2 path), the large-file and fixer excludes for the new write-once files; tests on fakes | **Sonnet, from a `scratch/` prompt**; a **separate Opus reviews** | C2 |
| 3 **[done 2026-12-17 ~9:15 AM: draws and stage 1 in his C2 `9ff6faf`; `lock-arm5-1.json` written from it, his C3 `5f37f92`, pushed, CI green (run 50085143659)]** | The draws run; stage 1 written; `lock-arm5 --stage 1 --write` | Opus; him reads stage 1 | **C2 carries the draws and stage 1** (`lock-arm5 --write` refuses a file not committed in `HEAD`, so the lock cannot share their commit); **C3 is the lock alone, pushed, CI green: the last commit before any teacher call** (review finding 4, his, 2026-12-17) |
| 4 **[done 2026-12-17 ~11:40 AM: PASSED, $0.01; `checks.md`]** | The terminate test (§9.2) | him; Opus reads back | ledger rows, with step 6's commit |
| 5 **[done 2026-12-17 ~1:06-4:28 PM, $0.80, community RTX 3090; running log `scratch/phase-4-rental-log.md`, to become `toy-run.md`]** | The rental (§12-§13), one command at a time | him; Opus reads back each | backup commit of the run folders after the pod is gone |
| 6 **[done 2026-12-18 ~9:30 AM; laptop check 2026-12-17 ~4:35 PM]** | The laptop check (§14), stage 2, `lock-arm5 --stage 2 --write`, the cut-rule record, the explanation, START HERE, ROADMAP; *added:* the `train.py` bf16 fix and `lock-arm5-1-2.json` (deviations entry 7), `toy-run.md` from the running log | Opus; him (measurements read and the dashboard checked ~9:15 AM) | **two commits, his call 2026-12-18:** C-A `2da3bfe` (stage 2, the records, the fix; `lock-arm5-check` red there by design, since a lock is written only from committed files) and C-close `1170949` (both locks, these docs, Part 2's draft). *As it ran:* C-A was pushed alone first, so CI ran on it and failed on exactly that check (run 50326442951, the only failure); C-close's run is **green** (50330865547) |

**The commits are his**, each after `make check`, `phase 4: ...`. **Model choice:** Sonnet for step 2's code (his
practice since 12/07, and the 12/15 memory), Opus for the review, the rental read-backs and anything that goes wrong
on the pod. **Version:** no bump at Part 1's close; 0.4.0 at Phase 4's close (Part 2, or the cut).

**Against the calendar:** the calendar check put Part 1 in week 3 (12/21-12/27). Starting 12/17: step 2 is about a
session, steps 3-4 a short one, the rental one sitting of about three hours with him at the terminal. **Part 1 can
close around 12/20-12/23.** With D1 (a), Part 2 can start as soon as its own doc is approved, and Phase 5's stories
fill the rental's waits.

## 16b. Step 2's review (Opus, 2026-12-17 ~8:45-9:15 AM)

Sonnet built step 2 from the prompt; its report is `scratch/p4-s2-report.md`. Opus read this doc, the report, every
changed file and every new one (`pod.sh` and `train.py` by eye, as asked), and re-ran `make check`: green, 3,002
Python tests and 145 web. **No defect in the laptop code.** Sonnet's departures from the prompt (its report's list)
are all accepted. Checked live: RunPod's v2 terminate is `DELETE https://api.runpod.io/v2/pods/{id}` and needs the
`pods:write` scope (whether the pod's own key has it is what the terminate test settles, §9.2); Ollama keeps a loaded
runner when a request's runner options match (`server/sched.go`, `reloadReason`); TRL's current collator keeps a
`labels` column.

**Fixed at review** (his yes, 2026-12-17 ~8:54 AM), before stage 1 was written, since stage 1 hashes these files (items 1-3; item 4 came later that morning):

1. **The loss on the completion only was an assumption about TRL's version.** Current TRL keeps a dataset's `labels`;
   older releases rebuilt them from `input_ids`, which would have trained on the prompt too, silently, and `pod.sh
   train-env` installs whatever version Unsloth allows. `train.py` now passes `DataCollatorForSeq2Seq` (keeps the
   labels given, pads them with -100), and **before the first step runs the first training and validation examples
   through the trainer's own collator and refuses unless the labels come out exactly as built** (`mask_problems`, tested).
2. **The timing run's wall clock held the 17 GB model's load** after each `ollama-restart`: the same fixed cost on a
   short run at P=4 as on a long one at P=1, so it leaned the rule toward fewer parallel calls. `pod.sh warm` (run by
   `teacher` and `ollama-restart`) now loads the teacher at `num_ctx` 16,384 before any timed call; stage 1's
   `parallel_rule` says so; `timing.md` flags any run with a reply whose load took over 5 s.
3. **What the seven target names reach is recorded, not assumed.** The 4B's 32 layers are 24 linear-attention layers
   (`in_proj_qkv`, `in_proj_z`, `in_proj_a`, `in_proj_b`, `out_proj`) and 8 full-attention layers (`q/k/v/o_proj`),
   with `gate/up/down_proj` on all 32 (the local `model.safetensors.index.json`). **His call: keep the guide's seven
   names** (D4: one setting, the guide's, written for this model family): every layer's feed-forward block is
   adapted, and the attention of 8. By arithmetic from the config, not run: about 21 million adapter weights; the
   linear-attention projections would add about 11 million. `train.py` now writes the adapted modules by part and
   name, and the trainable weight count, into `losses.json` and `MERGE-RECORD.json`; Phase 6's methods page states it.

4. **Smaller choice 6 had a rule and no code** (found 2026-12-17 ~11:45 AM writing the rental runbook): step 2
   built only the report of which tensors differ (`compare_gguf.py --allow-from-publisher`), not the copy-back the
   rule names. **Built by Opus at his call (~11:48 AM), before the rental:** `benchmark/arm5/restore_untouched.py`
   (standard library only, run on the pod's Python): every tensor the publisher's checked download holds and a
   merged folder lacks is copied **byte for byte** into `model-restored.safetensors` and named in the folder's
   index (llama.cpp `b12931`'s converter reads the index when present, else every `model*.safetensors`:
   `conversion/base.py`, read that day); **only `mtp.` and `model.visual.` names may be restored**, any other
   missing tensor refuses and writes nothing; `RESTORE-RECORD.json` lists each one with its SHA-256. Run after every
   merge (a no-op when nothing is missing), so the rule is applied the same way whatever the merge does. Tests on
   fake folders (`tests/test_arm5_restore.py`, 9); a read-only check on the laptop's real 4B (738 tensors, 312 in
   the untouched parts: "NOTHING MISSING"). A new file, so stage 1's lock is unchanged; Part 2's stage 3 hashes it.
   Expected to matter: by Claude's knowledge, unverified, the transformers model class does not load `mtp.*`, so a
   merged save may lack it.

**Noted, not changed:** stage 1 hashes `pod.sh`, `train.py` and `compare_gguf.py`, none of which has run on a pod,
so a fix there makes `lock-arm5-1-2.json` and a deviations entry (cheap and honest; expect one). `addendum-1.toml` is
write-once under a fixed name, so §12.2's 35B replacement has no write path yet; built only if the 27B misses 18 of
20. The zero-step check's risk is the multi-token-prediction block alone: the export already drops the vision tower
(`benchmark/export/record.md`, "text model only").

## 16c. Part 1's close (2026-12-18): the definition of done, checked

| # | Met? | The proof |
|---|---|---|
| 1 | yes | `evidence/phase-4/checks.md`; the ledger's `gpu` balance rows ($10.00 deposited, the console's minimum; $8 stays the stop, his call) |
| 2 | yes | `lock-arm5-1.json` in `5f37f92`, before `arm5-timing-p1`'s first reply (20:35:04 UTC, 2026-12-17); CI green on it |
| 3 | yes | `timing.md`, `timing.json`: P=4, 7.37 s per valid answer; 19 of 20 valid at P=1 and P=4 |
| 4 | yes | `evidence/phase-4/toy-run.md` §5-§8 (the zero-step comparison read back from the pod; the cross-machine comparison re-run on the laptop and quoted); `runs/dev/arm5-toy-check/` |
| 5 | yes | `addendum-2.toml` (N 3,000, V 300, by `arm5 size`), `lock-arm5-2.json`, naming `lock-arm5-1-2.json` |
| 6 | yes | `evidence/phase-4/cut-rule.md`: all five conditions hold, **arm 5 kept**; ROADMAP unchanged on that point |
| 7 | yes | `checks.md`'s dashboard lines, the last 2026-12-18 ~9:15 AM (no pods, no network volumes, $0.000/hr, $9.19); `make ledger-check`: lines 3-4 $0.81 of $8 |
| 8 | yes | `make check` green on C-close; **CI green on `1170949` (run 50330865547)**; `docs/lora-and-distillation-explained.md` |

**What Part 2's doc inherits** (`toy-run.md` §9): arm 5's export must match the base arm's (`ssm_a`, 1 ULP across
machines; Claude recommends converting on the laptop); the driver's CUDA and the torch swap; Part 2 runs about 7 h of
teacher calls and some hours of training, past the 240-minute timer; the longest examples are not yet measured in
memory; the gate's and the scoring assembly's acceptance of the teacher and arm 5 (§19).

## 17. Decisions for him

Recommendations are Claude's; each decision is his. **All six decided 2026-12-17 ~7:59 AM (his), as recommended**;
each keeps its original framing under *Was:* as the record.

**D1. DECIDED 2026-12-17 (his): (a).** *Was:* **When the cut rule is applied** (finding 9).
- (a) **Recommended: as soon as Part 1's record is complete, and no later than Monday 2027-01-04**, by the same five
  conditions, with "Part 2 can start by 01/05" read as "Part 2's doc can be approved within a day". The rule reads no
  score, so its date was only a deadline: applying it early changes nothing it can see. A dated patch to `planning/05`
  §5.1 and the ROADMAP row.
- (b) On Monday 2027-01-04, as written. About two weeks idle between Part 1 and Part 2, over the holidays.

**D2. DECIDED 2026-12-17 (his): (a).** *Was:* **The teacher's file** (finding 5).
- (a) **Recommended: a Q4_K_M GGUF at a pinned Hugging Face revision, checked by SHA-256** (the candidate is
  `bartowski/Qwen_Qwen3.5-27B-GGUF`'s `Q4_K_M`; its revision, hash and license notice read at step 1, and if anything
  there is wrong, (b)), loaded into Ollama with the base arm's template lines. Anyone can fetch the same bytes forever,
  which is the project's rule for inputs (`05` §3.1, pinned inputs), and Part 2 gets the file Part 1 timed.
- (b) Ollama's `qwen3.5:27b-q4_K_M`, pinned by its manifest digest. One command, but if the tag is re-published before
  Part 2, the gate's digest check refuses and the teacher must be re-timed.
- (c) The publisher's 27B through `export.sh`. The one-export-path rule binds the two local arms, not the teacher; this
  costs a 54 GB download and a large conversion on rented time for no gain in validity.

**D3. DECIDED 2026-12-17 (his): (a).** *Was:* **The validation set's size** (finding 3; `07` §3, §10.1).
- (a) **Recommended: V = ceil(N / 10), the first V of the validation ordering** (100-300 calls), stratified as the
  training sample is. About 10% more teacher time; enough calls for a stable loss.
- (b) A fixed 200, whatever N is.
- (c) Every held-out call (about 4,100): more teacher time than the whole training sample.

**D4. DECIDED 2026-12-17 (his): (a).** *Was:* **How many training settings are tried** (`07` §10.3 allows up to three, "the guide's first").
- (a) **Recommended: one, the guide's** (§6.2), with the stopping rule choosing the epoch. Each extra setting is
  another training run on rented time, and choosing among settings by the validation loss is itself a choice the
  methods page would have to explain.
- (b) Up to three, the second and third written into stage 1 now (for example learning rate 1e-4; rank 32, alpha 32),
  tried only if the first's lowest validation loss is at epoch 1 (it overfits at once). Costs up to two more training
  runs.

**D5. DECIDED 2026-12-17 (his): (a).** *Was:* **The pod's safety design** (§9).
- (a) **Recommended: the dead-man timer on every pod, using the pod's own key, proved first on a two-minute throwaway
  pod**; no script terminates on success (the files are still on it); he terminates after the transfer, and the
  dashboard check is last. The zero-balance stop is the backstop behind the timer.
- (b) No timer: his manual terminate and the zero-balance stop only. Simpler, and a forgotten pod runs until $8 is gone.

**D6. DECIDED 2026-12-17 (his): (a).** *Was:* **The zero-step identity check as a pass condition of the toy run** (finding 6).
- (a) **Recommended: yes**, with smaller choice 6's rule for tensors LoRA never touches. If the merged save changes the
  base weights in any other way, P2 would measure the export as well as the fine-tune, and the toy run is the cheap
  place to learn it. Costs about 10 minutes of the rental.
- (b) No: the toy run passes when the toy model loads and one reply parses, as the scope doc wrote it. The structural
  `inspect` comparison (tensor count, types, weights) still runs and is recorded.

## 18. Smaller choices made in this doc (any of them his to overrule)

1. **No RunPod account key on the laptop.** Scope Delivers 2 planned a new `rpa_` key. Every action here goes through
   the console or the pod's own key, so the laptop holds no RunPod secret; a key is made only if a later step needs
   one. A new SSH key (`~/.ssh/nc-runpod`) is the only credential, its public half on RunPod.
2. **The orderings are committed whole** if they fit the large-file hook, else their first 6,000 lines.
3. **Ledger lines:** a rental serving both the teacher and the toy is one `charge` on line 4 with the uses in its note;
   lines 3 and 4 are pooled, so the split changes no check. The amount is the console's spend for the pod (or the
   balance difference), never an estimate.
4. **Container disk only, no volume:** 120 GB (the teacher 18, the 4B 9, merged weights 9 twice, two bf16 GGUFs 9
   each, two Q4 files 3 each, venvs about 15). Terminate and the zero-balance stop then leave nothing billing.
5. **The base GGUF for the comparison** is uploaded from the laptop or rebuilt on the pod, whichever is quicker on the
   day (his upload speed is unknown).
6. **Tensors LoRA never touches** (the vision tower, the multi-token-prediction block) are taken from the publisher's
   own shards if the merged save drops or changes them (§13.2). The adapter's modules are the projections of the
   language layers only.
7. **The toy run trains one epoch** and keeps P=1's 20 replies in its training file (§13.3).
8. **The timing run's 20 calls are the training ordering's first 20**, so they are representative of the sample by
   construction; Part 2 answers its whole sample afresh, these included.

## 19. Deliberately not in this part

- **Any SIGIR call**: the teacher's test run and arm 5's are Part 2's.
- **The gate's acceptance of the addendum** for the arms `teacher` and `fine`, and **the scoring assembly's** reading
  of their runs (a second scoring lock, `lock-scoring-2.json`, with `eval-v1.json` reproduced byte for byte for arms
  1-4): Part 2, before its first official call (finding 1).
- **The real training run, the real sample, stage 3, P2, the release asset**: Part 2.
- **A second teacher candidate** unless the 18-of-20 rule forces it (§12.2).
- **Publishing anything of the toy run** but its record: the toy adapter is never arm 5.
- **Phase 5** (the stories), which runs alongside, in the waits.

## 20. What is uncertain, named

- **Whether Unsloth's merged save of this checkpoint converts at llama.cpp `b12931` into the base arm's tensors**
  (finding 6): the whole reason for the zero-step check.
- **Whether the pod's own key may delete its pod** (§9.2): the terminate test answers it for two cents.
- **Whether community 4090s offer full SSH**, and whether `ssh -L` works through it: step 1 and the rental's first
  minutes. Secure cloud is the fallback at about twice the price.
- **The teacher's speed and parallel behavior on Qwen3.5's hybrid layers:** all figures before the timing run are
  secondary sources or arithmetic.
- **Training memory at the longest examples** (prompt up to 5,760 tokens plus a reply up to 8,192): Unsloth's 10 GB
  is for its own default sequence length; the toy run's longest example and the `nvidia-smi` peak show it.
- **How TRL masks a prompt-and-completion pair under Unsloth's current versions:** read from their docs at build.
- **His upload and download speeds** for the GGUF transfers.
- **RunPod's minimum deposit**, against the $8 cap.

## Sources checked live 2026-12-17

RunPod: runpod.io GPU pricing pages; docs.runpod.io/pods/pricing, /pods/manage-pods,
/pods/references/environment-variables, /pods/configuration/use-ssh, /pods/configuration/expose-ports,
/accounts-billing/billing. Unsloth: unsloth.ai/docs/models/qwen3.5/fine-tune;
unsloth.ai/docs/get-started/fine-tuning-llms-guide/lora-hyperparameters-guide. Qwen: huggingface.co/Qwen/Qwen3.5-27B.
Ollama: ollama.com/library/qwen3.5 (tags, `27b-q4_K_M`); github.com/ollama/ollama/releases. Hugging Face search for
27B GGUFs (bartowski, unsloth). The repo at `01d4e15`.
