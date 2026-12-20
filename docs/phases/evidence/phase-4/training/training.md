# The training file (Phase 4 Part 2, step 5; 2026-12-19)

Built on the laptop, free, from the committed sample (Part 2 IMPLEMENTATION doc §7; D4 (a): the JSONL is not
committed, it is rebuilt and checked against the hashes below, and rides on the release beside the adapter).

```
uv run python -m nightingale_coxcomb.arm5 build-training \
  --training arm5-teacher-training --validation arm5-teacher-validation --out ~/nc-arm5/part2-data
```

Built from `ea260a5` plus the tokenizer-gap change below (the commit that holds this file). The teacher's digest is
read from `addendum-2.toml` (`7461781e...`).

## What it holds

| Split | Replies | Kept | Unparseable | Cut off | Refused | No reply | Tokenizer gap |
|---|---|---|---|---|---|---|---|
| training | 3,000 | **2,798** | 195 | 4 | 0 | 0 | 3 |
| validation | 300 | **285** | 15 | 0 | 0 | 0 | 0 |

The doc expected about 2,800 and 280. Every refusal of Part 1 held (no SIGIR patient, no other model's reply, no
held-out patient in training, no other patient in validation).

## The files (SHA-256, added by hand, D4)

| File | Bytes | SHA-256 |
|---|---|---|
| `training.jsonl` | 23,203,336 | `155d21ba74a8e7ec7dbddccd3a8c4e72886a35451a2ce50f478079b08aaaf1de` |
| `validation.jsonl` | 2,340,505 | `2b83445152e0326ca75a395d92675b9eb3b931e0af4378f12d4ee035dac40dcf` |
| `summary.json` (this folder's copy, byte for byte) | 1,357 | `b4a3d0c28940532515a72d0a5d5b85a562c413b4df0f31a41330b52567b8bbb1` |

**Rebuilt once into a second folder: all three files byte-identical** (`cmp`). D4's "anyone can rebuild it and check
the hash" holds.

## The tokenizer gap (found at this step; deviations log entry 9)

The first build refused: `trec-202159__NCT03269318__exc: the prompt is 1303 tokens by the counter and 1304 by
Ollama`. That check (Part 1 IMPLEMENTATION doc §10.1) proves the pod tokenizes each prompt as the teacher read it.

- **3 of 3,300 prompts differ, all in training:** `trec-202159__NCT03269318__exc` (+1), `trec-202175__NCT02786433__exc`
  (+1), `trec-20219__NCT03321240__inc` (+5); Ollama always counts more. Every other sample call, and every Part 1
  call, matches exactly.
- **The cause:** each holds U+037E GREEK QUESTION MARK, from the trial's own text (it looks exactly like ";"). The pinned
  `tokenizer.json` (`5f9e4d49...`) has an NFC normalizer, which makes it ";" (one token, id 26); Ollama's llama.cpp
  applies no normalizer and reads its two bytes as two tokens. **Each gap equals the character's count in the prompt**
  (1, 1, 5), and these are the only sample prompts NFC changes.
- **No completion** among the 3,300 holds a character NFC changes.
- **No score is touched:** none of the 210 test prompts holds such a character, and `eval-v1-base` and `eval-v1-teacher`
  match the counter on 210 of 210. Ollama refuses an over-long prompt rather than cutting it (`truncate: false`), so an
  undercount could not have cut a prompt silently.
- **The change** (`arm5/build_training.py`, his decision 2026-12-19 ~9:28 AM): a record whose counts differ **and** whose
  prompt NFC changes **and** for which Ollama counted more is dropped, counted as "tokenizer gap", and listed in
  `summary.json`'s `tokenizer_gaps` with both counts. Any other difference still refuses. Kept (had they parsed), those three would train
  the student on tokens it is never shown at scoring time. Three tests (the drop; a gap NFC does not explain; an NFC
  prompt the counter counts higher), each shown failing or guarding before the change. The file is in no lock.

## Rental B: the training (2026-12-20, Part 2 step 6)

One rental, about 8:12-11:12 AM CST, **$0.70** (the ledger's balance difference, $7.14 to $6.44; $0.02 of it was gone
before the deploy and is unexplained). Run from `scratch/phase-4-part-2-runbook-B.md` (untracked), him at the terminal,
Opus reading back every output. **No test patient was on the pod**: the files up were the training file, the
validation file and the probe's two files, all TREC, each checked against the SHA-256s above.

| | |
|---|---|
| Card | community RTX 3090, 24,576 MiB, driver 580.126.09 (CUDA 13.0); $0.22/hr + $0.011/hr disk = **$0.231/hr**; 30 GB RAM, 8 vCPU; image `runpod/pytorch:2.4.0-py3.11-cuda12.4.1-devel-ubuntu22.04`, Python 3.11.10 |
| Venv | the pin alone, two passes (116 from PyPI, then torch and torchvision from the cu126 index); **`pip freeze` equals `benchmark/arm5/pip-freeze-train.txt` byte for byte**, before and after the fix below; `torch 2.14.1+cu126`, CUDA 12.6, available |
| Weights | the publisher's 4B, 14 files, every size and SHA-256 as `benchmark/arm5/weights-sha256.txt` |
| Probe | 16 records (the 8 longest, to 9,474 tokens, and 8 at the median), 1 epoch: 74,141 tokens in 87.1 s, **peak 18,222 MiB** (nvidia-smi; trainer reserved 18,034), no int8 line, merged; passed, its merge deleted |
| Training | `train.py` with `addendum-1.toml`, no `--epochs` (3): **525 steps in 1:34:16** (10.77 s/step; 5,656.6 s of training, 2,642.5 tokens/s), 4,982,542 training tokens per epoch, **peak 18,504 MiB reserved (18,874 by nvidia-smi)**, no int8 line, adapter as the toy's (21,233,664 weights) |
| Validation loss | epoch 1 **0.289450**, epoch 2 **0.280650**, epoch 3 **0.288113**; **epoch 2 kept** (the lowest, `train.py`'s rule); mean training loss over the run 0.2597 |
| Merge | epoch 2 into the publisher's 16-bit weights; `restore_untouched.py restore`: **nothing missing**, nothing written |
| Down | `rsync` 255 MB of records, then the merged folder (9,342,909,694 bytes, 17 files) in 18:47 at 7.90 MB/s; **every file checked** against the pod's SHA-256 lists (20 and 17). On the laptop: `~/nc-arm5/part2/` |
| Ended | `pod.sh _fire 0`, HTTP 204, 17:12:12 UTC; console: no pod, $0.000/hr |

**The adapters' SHA-256** (`adapter_model.safetensors`; all three came down, the release asset is epoch 2's):

```
db344ea8d6a25c8b16d63b6550adfd15974f006a63bdc6110bfcabb698601b09  adapter-epoch-1
fb65d6557900726abadd2df0c90aa7f1912ffe7bd9b999d9dc9e4c622ab76edb  adapter-epoch-2 (kept)
ae3d636b7a850d5eb2ae62778b0696956a6489410753c368ed4b2c0df42787fd  adapter-epoch-3
```

**Committed beside this file** (copied from the pod's `/root/nc/bring`, unchanged): `losses.json` (per-step training
loss, validation by epoch, `chosen_epoch` 2), `MERGE-RECORD.json` (epoch 2, the adapter's modules, the versions) and
`pip-freeze-train.txt` (rental B's freeze, equal to the pin). The two rentals' cards: `../rentals.json`.

**What changed from the doc's §8, and why** (Opus's, in the runbook; his approval 2026-12-20 ~8:07 AM):

1. **No `pod.sh train-env`**: it installs today's newest Unsloth first, whose extra packages would stay and break the
   freeze stage 3 compares. The venv was built from the pin alone, in two passes, because one pass with both indexes
   takes `torchao 0.18.0+cu126` from the PyTorch index for the pin's `torchao==0.18.0` (found by a dry resolve, 12/19).
2. **A memory probe** before the long run (finding 10: the toy's longest example was 3,614 tokens, this file's 9,474).
3. **Training detached** on the pod; **the merged folder came down by `rsync`**, checked file by file; **all three
   epochs' adapters** came down.

**Found on the day:**

- **The pin cannot carry `setuptools`, `wheel` or `pip`**: on Python 3.11, `pip freeze` leaves them out. A venv from
  the pin alone had the image's setuptools 65.5.0 and no wheel (`pip check`: torch asks setuptools>=77.0.3, Unsloth
  and unsloth-zoo ask for wheel); Part 1's `train-env` resolved dependencies and had current ones. With his yes,
  **setuptools 84.2.1 and wheel 0.48.0** were installed into the venv before the probe; the freeze was compared again
  and was still the pin, byte for byte. Part 1's own versions of the two were never recorded. Not a deviation from
  `eval-v1` (nothing sent, stored or scored changes); named here because it is a difference from Part 1 the pin cannot
  show.
- **Two helper bugs, both Opus's, neither touching the run:** `podb.sh prep` stopped after `rsync --version | head -n 1`
  (`pipefail` and a broken pipe; fixed with `sed -n 1p`, re-sent before anything else ran), and `podb.sh status`
  showed the timer log's first line, not its last, so it read 22:17 after the re-arm to 22:50 (checked with `pgrep`:
  one timer, 28,800 s).
