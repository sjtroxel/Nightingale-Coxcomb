# Phase 4 Part 1: the rental (the timing run, the toy run, the zero-step check)

> **The record of step 5** (Part 1 IMPLEMENTATION doc §12-§14), written 2026-12-18 from the running log Opus kept as
> each command was read back (`scratch/phase-4-rental-log.md`, not committed), the pod's files brought back to the
> laptop (`toy-run/`, beside this file), the run folders under `benchmark/runs/dev/arm5-*`, and `timing.json`. **Times
> are the laptop's (CST)**: the pod's own clock ran about 2 h 01 min slow (below). Where a figure was read back from
> the pod's screen and its file stayed on the pod, it says so.

**Outcome: the toy run passed, and the zero-step identity check passed** (stage 2's `[outcomes]`). Every piece of
arm 5's pipeline ran once on TREC calls: the teacher on a rented card through the tunnel, the training file, bf16
LoRA with the loss on the completion only, the merge, Phase 2's export, Ollama on the laptop, a reply that parses.
**Cost $0.80** (ledger line 4). **Two findings bind Part 2** (§9, items 1 and 2); the second is fixed now
(`lock-arm5-1-2.json`, deviations entry 7).

## 1. The pod

| | |
|---|---|
| Deployed | ~1:06 PM CST, 2026-12-17 (his note); pod `nc-part1`, ID `djslewcsinx14u` |
| Card | **community RTX 3090** (24 GB); 10 vCPU (EPYC 7452), 41 GB RAM. A 4090 at $0.34 and a 3090 Ti at $0.27 were gone before deploy |
| Price | **$0.22/hr compute + $0.017/hr container disk = $0.237/hr**, the console's, that day |
| Disk | container 120 GB, **no volume, no network volume** (smaller choice 4) |
| Image | `runpod-torch-v240`: Ubuntu 22.04.5, Python 3.11.10; driver 555.42.02, **CUDA 12.5** |
| Reached by | full SSH over the exposed TCP port; the tunnel `ssh -N -L 11435:127.0.0.1:11434`; nothing exposed publicly |
| Dead-man timer | armed first (~1:10 PM, `deadman 240`), re-armed `deadman 100` at ~4:00 PM and `done 45` after the toy export |
| Deleted | **4:28 PM CST by `bash /root/arm5/pod.sh _fire 0`: `DELETE pod djslewcsinx14u: HTTP 204`**; about 3 h 22 min |
| Console after | ~4:30 PM: Pods list empty, spend rate $0.000/hr, balance **$9.19** (rental **$0.80**); ledger rows written |

## 2. Bring-up (§12.1)

- **The pod's clock ran about 2 h 01 min slow** (`date -u` 17:10 at a real ~19:11 UTC). `apt` refused the security
  index as "not valid yet"; worked around with `apt-get -o Acquire::Check-Date=false update`. Every run record uses
  the laptop's clock, so no record is affected.
- **Ollama 0.40.22** by its install script with the version set (warnings: no systemd, no `lspci`). Its log: CUDA,
  RTX 3090, compute 8.6, 23.6 GiB total. `pod.sh`'s version poll printed a harmless `JSONDecodeError` before the
  server was up (cosmetic).
- **The teacher** (`pod.sh teacher`): the first try failed after 3 s (`curl: (7)`; huggingface.co itself answered
  200); the second downloaded 16.7 GiB in 2:06 (about 135 MB/s). **Size and SHA-256 equal stage 1's**
  (`81657841...`). `ollama create` succeeded; **manifest digest
  `7461781ef2c98ec46c8c5336a3f6c57419e8f0e6ce1f9596e335605095b8dfbd`**; its parameters layer (`9371364b...`) is the
  base arm's. Warm at `num_ctx` 16,384: size_vram 18,214,216,007 of 18,214,216,007, fully on the GPU.
- **The training environment** (`pod.sh train-env`) installed torch 2.14.1 built for CUDA 13.0, and
  `torch.cuda.is_available()` was **False** ("The NVIDIA driver on your system is too old (found version 12050)").
  Fixed at ~2:27 PM by the same torch version's CUDA 12.6 build: `pip install "torch==2.14.1+cu126"
  "torchvision==0.29.1+cu126" --index-url https://download.pytorch.org/whl/cu126` (torchvision 0.29.2 has no cu126
  build). The first freeze is kept (`toy-run/pip-freeze-train-cu130.txt`); the one trained with is
  `benchmark/arm5/pip-freeze-train.txt`: **unsloth 2026.12.10, transformers 5.18.0, trl 1.20.0, peft 0.22.0,
  bitsandbytes 0.51.0, torch 2.14.1+cu126, triton 3.8.0**.
- The publisher's 4B (`pod.sh weights`: 14 files checked, tokenizer `5f9e4d49...`) and the export tools (`export.sh
  tools`: the tarball and the converter `e816a9d7...` as in Phase 2).
- **The tunnel** at ~2:33 PM: `curl 127.0.0.1:11435/api/version` returned 0.40.22. The first SSH session had dropped
  while idle ("Broken pipe"); every later session used `-o ServerAliveInterval=30`.
- **Setup took 89 minutes**, from deploy (~1:06 PM) to the timing run's start (`arm5-timing-p1`, 20:35:04 UTC, 2:35
  PM CST), the torch fix and an unseen idle wait on `train-env` included. Stage 2 uses it as measured.

## 3. The timing run (§12.2) and the rest of the teacher's answers (§12.3)

Every number below is in `timing.json` and `timing.md`; the replies are under `benchmark/runs/dev/`.

| Run | P | Valid | Wall | s per valid answer |
|---|---|---|---|---|
| `arm5-timing-p1` | 1 | 19 of 20 | 344.8 s | 18.15 |
| `arm5-timing-p4` | 4 | 19 of 20 | 140.8 s | 7.41 |
| `arm5-toy-teacher` (calls 21-50, pooled at P=4) | 4 | 28 of 30 | 205.6 s | 7.34 |

- **The 27B passes `07` §10.1** (at least 18 of 20 valid at P=1), so the 35B-A3B replacement does not arise.
- **The rule chose parallel 4**: **7.37 s per valid answer**, the P=4 timing run and the toy calls pooled. At P=4
  the model and four slots used 21,906,126,274 bytes, fully on the GPU, about 3 GB free: under the 4 GB the doc asked
  for an 8-slot run, so **no `p8`** was run.
- **17 of 20 replies at P=4 differ from P=1 byte for byte** (recorded, not acted on; finding 10). Stage 2 fixes P=4
  for every later teacher call, the test run included.
- **The prompt counts:** Ollama's `prompt_eval_count` equals the laptop's count on every call (0 differences). No
  run's clock held a model load (largest `load_duration` 0.05 s).
- `arm5-toy-validation` (the validation ordering's first 5): 5 sent, 0 without a reply.

## 4. The training file (§10.1, §13.3), on the laptop

`arm5 build-training --training arm5-timing-p1 arm5-toy-teacher --validation arm5-toy-validation --teacher-digest
7461781e...` (`toy-run/build-training-summary.json`): **training 47 kept, 3 unparseable** (P=1's one and the toy
calls' two); **validation 5 kept**. No record was refused by either one-way door (every record TREC 2021, every reply
the teacher's digest, the held-out split exact).

## 5. The zero-step identity check (§13.2, D6): passed

- `train.py --steps 0`: Unsloth 2026.12.10, bf16 true, xformers not loaded (PyTorch attention), "Loading weights
  723/723". **The adapter reached the language layers only: `gate/up/down_proj` on all 32, `q/k/v/o_proj` on 8;
  21,233,664 trainable weights** (`toy-run/merge-record-zero.json`), as review item 3 computed. The merge wrote two
  shards; `restore_untouched.py` printed **NOTHING MISSING** (the merged save kept `mtp.*` and `model.visual.*`), so
  smaller choice 6's copy-back had nothing to do.
- **The merged weights, exported by `export.sh` at `b12931`, against the base GGUF rebuilt on the pod by the same
  script from the publisher's weights** (smaller choice 5: rebuilt, not uploaded): `zero-q4_k_m.gguf` `2cc08e1b...`,
  393 tensors, 4,326,350,848 weights, F32 184 / Q4_K 174 / Q6_K 35 (the base arm's Phase 2 record). **`compare_gguf`:
  393 tensors in both, every tensor equal; metadata differs in `general.name` only.** *Read back from the pod's
  screen; the zero GGUF was not brought down.* **So the merge changes no weight**, which is what D6 tests.
- Unsloth printed that the tokenizer's PAD/BOS/EOS differed from the model config and "aligned" the config;
  `train.py` copies the publisher's own `config.json` and tokenizer files over Unsloth's (`publisher_files_copied`,
  11 files), and the tensor comparison above is equal, so the change did not reach the export.

**But the pod's base export is not the laptop's** (finding 1, §9): see §8.

## 6. The toy adapter (§13.3)

- **The int8 base** (finding 2, §9). On the first load Unsloth printed *"LoRA's frozen 16-bit base runs in int8
  (rotated, int32 accumulation) ... UNSLOTH_LORA_BASE_INT8=0 keeps bfloat16"* and *"int8 LoRA base on 128 Linear
  layers"*. Stage 1 says bf16, and `05` rejected a quantized base. The zero-step merge read the original files and was
  unaffected; **the toy run was trained with `UNSLOTH_LORA_BASE_INT8=0` set by hand, and its log has no int8 line.**
- **Training** (`toy-run/losses.json`): 47 records, 1 epoch, batch 1 × accumulation 16, **3 optimizer steps**;
  **"the collator keeps the labels: the loss is on the completion only"** (the check before the first step passed);
  training loss 0.439, 0.439, 0.399; **validation loss 0.3227** on 5 records; train_runtime 111.0 s for 85,053 tokens,
  **766.5 tokens per second**, the evaluation pass included. *The first step took 79 s and the next two about 9 s
  each* (compilation and gradient-checkpoint setup on the first), so 766.5 understates the steady rate by about four
  times; stage 2 uses it as measured, which over-states training's cost.
- **Memory:** the trainer's peak reserved 18,406 MiB; `nvidia-smi` every 5 s (`toy-run/gpu-memory.csv`) peaked at
  **18,768 MiB** during training. *Correction to the running log:* the file's largest value, 21,237 MiB, is its first
  sample, taken while the 27B teacher was still loaded, not training.
- Unsloth also noted that `causal_conv1d` is not installed, so the linear-attention layers' convolution used its
  "much slower" reference PyTorch path, and that gradient checkpointing kept 3 of 32 layers' activations.
- **Merge** of epoch 1 (`toy-run/merge-record-toy.json`): two shards, 12 s; NOTHING MISSING again. Then `export.sh
  convert`, `quantize`, `inspect` as `toy`: **no log timed the export**; the running log's clock bounds it at about
  4 minutes (the merge ended about 4:12 PM, the downloads began about 4:16 PM). Phase 2's export of the same model took
  100 s on the laptop.
- **Adapter:** `adapter-epoch-1/adapter_model.safetensors`, 84,972,248 bytes, SHA-256
  `e663c72f768d4a4532e486556caa94ddef93a5595819e3b0fe9440f85569bfcf`. Kept on the laptop
  (`~/nc-arm5/toy-run/bring/`), **not committed** (over the 1 MB hook, and never arm 5).

## 7. The transfer and the laptop check (§13.3, §14)

- **Downloads, ~4:16-4:25 PM (about 9 minutes):** `bring/` (the adapter, 81 MB, at 9.8 MB/s), the pod's base Q4
  (2,685 MB in 4:08, 10.8 MB/s) and the toy Q4 (2,685 MB in 3:50, 11.7 MB/s). The toy GGUF's SHA-256
  `4936ffb1f4a573b772249e1e287bc8d59ef4ff961a048764ccb1846a557db094` and the base's `927f03e6...` equal the pod's prints.
- **`arm5-toy-check`** (`benchmark/runs/dev/arm5-toy-check/`): `ollama create nc-qwen3.5-4b-toy` from the toy GGUF
  and the base arm's Modelfile lines (manifest digest `04000eb070a2...`), then the skeleton's exclusion call
  `trec-20212__NCT02917525__exc` (11 criteria) with the base arm's settings: **outcome `reply`, and it parses under `07`
  §6.1**; 1,763 tokens out, 43.6 s, the model 3,416,417,894 bytes all in VRAM at `num_ctx` 16,384. No accuracy is read;
  a parse is the whole test.
- Then `ollama rm nc-qwen3.5-4b-toy` and the toy GGUF deleted. The pod's base GGUF is kept in `~/nc-arm5/toy-run/`
  as §8's evidence.

## 8. The export is not bit-portable across machines (finding 1)

The pod-built base GGUF (`927f03e6...`) is not the base arm's (`added93f...`, built on the laptop in Phase 2), though
both come from the same weights, the same `export.sh` and the same llama.cpp tag. Re-run on the laptop 2026-12-18:

```
$ compare_gguf.py compare ~/nc-arm5/toy-run/base-q4_k_m.gguf ~/nc-export/base-q4_k_m.gguf
tensors: 393 in A, 393 in B, 393 in both
differs (bytes): blk.0.ssm_a
... (21 lines, every one a blk.N.ssm_a)
TENSORS DIFFER                                         (exit 1; no metadata key differs)
```

Of the 24 `ssm_a` tensors (one per linear-attention layer, F32, 32 values each), **21 differ, in 35 of 768 values,
each by exactly 1 ULP** (largest relative difference 1.06e-07; counted on the laptop with the tag's `gguf-py`). The
other 372 tensors, the quantized ones included, are equal byte for byte. The converter computes `ssm_a = -exp(A_log)`
in float32, and the last bit of `exp` differs between the laptop's Intel Core Ultra 7 155H and the pod's AMD EPYC
7452 (Claude's reading of the converter; the tensors are the measurement).

**What it means:** the zero-step check passed, because it compared two exports from one machine, so the merge itself
changes nothing. But if Part 2 exports arm 5 on the pod, arm 5 and the base arm would differ in 35 values that LoRA
never touched (it does not adapt `A_log`), and P2 would measure the machine as well as the fine-tune, by a 1e-07
amount. **Part 2's doc must make arm 5's export match the base arm's.** Two ways, each Part 2's to choose:
(a) download the merged bf16 weights (about 9 GB, about 15 minutes at the measured rate) and convert on the laptop,
where the base arm was converted; or (b) take the `ssm_a` tensors from the base arm's GGUF. Claude's recommendation is
(a): no new code, the export path stays Phase 2's exactly (`05` §4.5), and the zero-step comparison can be re-run on
the laptop against the base arm's own file.

## 9. Findings for Part 2

1. **The export must be done where the base arm's was, or `ssm_a` taken from it** (§8). Part 2's doc decides.
2. **`UNSLOTH_LORA_BASE_INT8=0`:** fixed in `train.py` (it sets the variable before any Unsloth import and records it
   in `losses.json` and `MERGE-RECORD.json`), a new stage-1 lock `lock-arm5-1-2.json`, deviations entry 7. No setting
   changed: stage 1 already said bf16.
3. **The driver:** a host whose `nvidia-smi` shows CUDA below 13.0 needs the CUDA 12.6 torch swap above, typed by
   hand after `train-env` (`pod.sh` is not changed). Or a host with a newer driver.
4. **SSH:** `-o ServerAliveInterval=30` on every session. **The pod's clock** may be wrong: no record uses it.
5. **Part 2 is long.** At N = 3,000 (stage 2) the teacher answers 3,300 TREC calls and 210 test calls: about 7.2 h at
   7.37 s each. Training 3 epochs at the measured 766.5 tokens/s is about 6 h; at the steady rate (§6) nearer 1.5-2 h.
   That is past the 240-minute timer, so Part 2's doc plans the sittings and the timer for them.
6. **Longest examples not exercised:** the toy's examples averaged 1,810 tokens; the longest possible (a 5,760-token
   prompt with an 8,192-token reply) did not occur, so 18,768 MiB of 24,576 is not yet a bound for Part 2.
7. **`causal_conv1d`** is not installed (the reference path is slower, not different in kind); installing it is
   Part 2's choice, and would change the measured rate, never a setting.
8. **The card is not guaranteed:** 4090s and a 3090 Ti went while choosing. Stage 2 records the 3090 and its price;
   another card in Part 2 is a new timing measurement, by Part 2's doc.

## 10. What stage 2 records, and where each number comes from

`measurements.json` (beside this file) is what `arm5 addendum --stage 2` reads; `arm5 size` computes N from it.

| Key | Value | Source |
|---|---|---|
| `gpu`, `cloud` | RTX 3090, community | §1 |
| `price_usd_per_hour` | 0.237 | the console's two rates, that day (§1); the rental's $0.80 over 3 h 22 min is $0.238 |
| `teacher_manifest_digest` | `7461781e...` | `ollama create` on the pod (§2) |
| `parallel` | 4 | `timing.json`, the rule |
| `setup_minutes` | 89 | deploy to the first timed call (§2) |
| `seconds_per_valid_answer` | 7.370385... | `timing.json`, pooled |
| `train_tokens_per_second` | 766.53... | `toy-run/losses.json` (understates the steady rate, §6) |
| `mean_training_tokens` | 1,809.64 | 85,053 tokens over 47 records (`losses.json`) |
| `export_minutes` | 5 | **a bound, not a timer reading**: the running log's clock puts the toy export under about 4 minutes (§6) |
| `transfer_minutes`, `transfer_megabytes_per_second` | 9, 10.8 | §7: the downloads' wall time; the slower GGUF's rate |
| `peak_gpu_memory_mib` | 18,768 | `toy-run/gpu-memory.csv`, during training (§6) |
| `toy_run`, `zero_step` | passed, passed | §5-§7 |

## Files beside this one (`toy-run/`)

Copied byte for byte from the pod's `bring/` folder and the laptop's training-file folder: `losses.json`,
`merge-record-zero.json`, `merge-record-toy.json`, `gpu-memory.csv`, `pip-freeze-train-cu130.txt` (before the torch
swap), `pip-freeze-export.txt`, `build-training-summary.json`. The training freeze is `benchmark/arm5/pip-freeze-train.txt`
(§10.2). Not committed: the adapter (§6), `train.log` (progress bars; its lines are quoted above), `ollama.log`, the
training JSONL (TREC text, rebuilt from the committed runs by `arm5 build-training`).
