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
