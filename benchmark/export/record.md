# The export record: Qwen3.5-4B, publisher's weights to q4_k_m GGUF to Ollama

Phase 2 step 4, 2026-12-09 (Opus, with him), by `benchmark/export/export.sh` (Phase 2 IMPLEMENTATION doc §8; its
§8.2 as patched 2026-12-09). **Passed:** the exported copy loads fully on the GPU and parses in full on both of the
skeleton's TREC 2021 calls. The 20-call "parses like" check is step 5's bake-off. No test patient was sent anywhere.

## Inputs

- **Weights:** `Qwen/Qwen3.5-4B` at revision `851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a`, all 14 files, each size equal
  to the Hugging Face tree's. The three LFS files (both safetensors shards and `tokenizer.json`) matched the tree's
  SHA-256; the SHA-256 of every file is in `weights-sha256.txt`.
- **llama.cpp `b12931`**, commit `cdaf1d9e8741c7e859ff88ed99d737737d3e2a64`, released 2026-12-02 21:19 UTC: the newest
  build at least 7 days old on 2026-12-09 whose `conversion/qwen.py` registers `Qwen3_5ForConditionalGeneration` (§8.1
  step 2). `convert_hf_to_gguf.py` SHA-256 `e816a9d7a0d10433009a2fa594e95e8d942f5ba5a40a57d3747708bd43884133`.
  `llama-b12931-bin-ubuntu-x64.tar.gz` SHA-256 `f4c0dab286fa2fa5a9ed515f19d518c05eaf819ff2b06a86844e71b66418a92f`,
  equal to the release's published digest; `llama-quantize` from it.
- **The converter's environment:** Python 3.12.3, a throwaway venv outside `uv.lock`, from the tag's
  `requirements-convert_hf_to_gguf.txt`: torch 2.11.0+cpu, transformers 4.57.6, numpy 2.2.6, sentencepiece 0.2.3,
  protobuf 4.25.9, tokenizers 0.22.2 (`pip-freeze.txt`, 28 packages). The converter imports the tag's own `gguf-py`.
- **The machine:** WSL2 with 7 GB of RAM and 2 GB of swap (no `.wslconfig` memory line was needed), RTX 4050 Laptop
  GPU (6,141 MiB), Ollama 0.40.21 (the Windows app), driven from WSL through `ollama.exe`.

## The session (clock from the first converter command: 17:20:52 to 17:41:23, about 21 minutes of three hours)

| Step | Result |
|---|---|
| Convert to bf16, text model only (no `--mmproj`) | 58 s; **peak resident memory 5,370,816 KB (5.1 GiB)**, under WSL's 7 GB; 393 tensors; `base-bf16.gguf` 8,665,617,600 bytes. No vision tensor written. |
| Quantize to `Q4_K_M` | 42 s; peak 4,301,800 KB; `base-q4_k_m.gguf` **2,815,884,480 bytes, SHA-256 `added93fb73e9a0db709b49e8373d7d684b45e15f14e8a1f37061b32a5cc8718`**; 5.19 bits a weight by llama-quantize's count |
| Inspect (the tag's `gguf-py` reader) | architecture `qwen35`; 393 tensors; **4,326,350,848 weights, exactly the library copy's count**; F32 184, Q4_K 174, Q6_K 35 |
| Load (`ollama create nc-qwen3.5-4b-base`, the committed `Modelfile`) | success; manifest digest `2270a565fa0dc1321c0672e3975a9a07d66ab645c4222a65b903a91f3466dce1`; its parameters layer is the library's own (`9371364b...`, reused byte for byte) |
| Smoke check (`smoke.py`, the skeleton's pair) | see below |

## The two files compared

- **The same:** the tokenizer's tokens, merges and token types; the template (`{{ .Prompt }}`), renderer and parser
  (`qwen3.5`); the parameter values; the weight count; file type 15 (`Q4_K_M`); runner `llamacpp`.
- **Expected differences:** no vision capability or projector (text model only; the library blob carries 393 vision
  tensors); no license layer and no `requires` line in the created model; extra `general.*` metadata from the
  converter. Its `general.base_model` names `Qwen3.5-4B-Base`: that is the model card's lineage field, copied by the
  converter. The weights are `Qwen/Qwen3.5-4B` at the revision above.
- **The tensor layout differs.** llama.cpp `b12931` fuses each linear-attention layer's `attn_qkv` and `attn_gate` into
  `attn_qkv_gate`, and its `ssm_beta` and `ssm_alpha` into `ssm_beta_alpha`; it names `ssm_dt` as `ssm_dt.bias`; and it
  stores the multi-token-prediction layer as block 32 (`nextn.*`) where Ollama's file has `mtp.*`. The RoPE sections
  are the same values (`[11, 11, 10, 0]`) under llama.cpp's key, `qwen35.rope.dimension_sections`. The quantizer's
  per-tensor choices follow the layout, so the text weights take 2,804,918,272 bytes against the library's
  2,710,300,672 (more Q6_K tensors; four `attn_v` tensors at Q4_K where the library has Q6_K). **Ollama 0.40.21 loads
  this layout** (§18's first uncertainty, closed for this version).

## The smoke check (the skeleton's pair, TREC 2021: `trec-20212` with `NCT02917525`)

Request bodies equal byte for byte except the model name; `num_ctx` 16,384, `num_predict` 4,096, seed 20261207,
temperature 0, thinking off.

| Copy | Options | Inclusion (3 criteria) | Exclusion (11) |
|---|---|---|---|
| library `qwen3.5:4b` | the Modelfile's (`presence_penalty` 1.5) | **unparseable**, 352 tokens | ok, 11 of 11 |
| exported | the Modelfile's | **ok, 3 of 3**, 211 tokens | ok, 11 of 11 |
| library `qwen3.5:4b` | D3's (`presence_penalty` 0, `top_k` 20, `top_p` 0.95) | **unparseable**, 380 tokens | ok, 11 of 11 |
| exported | D3's | **ok, 3 of 3**, 301 tokens | ok, 11 of 11 |

- **The exported copy:** fully on the GPU (`/api/ps`: 3,419,469,250 bytes, all in VRAM, context 16,384); loaded in
  11.4 s; about 51 tokens a second; its replies in NIH's format.
- **The library copy's failure is not new.** Its inclusion reply is malformed JSON (each answer opens with `[` and
  closes with `}`). Phase 1's saved reply for the same call (`benchmark/runs/dev/skeleton-local`, Ollama 0.40.17) is
  unparseable too, and its exclusion reply parses, as here.
- **The rule's letter (both copies in full) failed on the library copy. His call, 2026-12-09 ~5:41 PM: the export's
  part is recorded as passed** (as recommended), with the letter's failure and its reason here; the fair head-to-head
  is step 5's 20-call bake-off, where §8.2's fallback rule still applies.
- **Label agreement between the copies** (for the record, not a score): 0 of 3 and 5 of 11, at both option sets. Two
  q4 files of different layout and quantizer choices are different numbers; at temperature 0 one different token
  early in a reply changes the rest. The bake-off's 20 calls give the figure that is reported.

## What is kept where

Committed: `export.sh`, `Modelfile`, `smoke.py`, `weights-sha256.txt`, `pip-freeze.txt`, this record. Kept in
`~/nc-export/` only (never committed, `.gitignore`: `*.gguf`): the weights, both GGUFs, the logs, the four smoke
replies per option set. Phase 4 runs the same steps on the rented machine for the fine-tuned weights, at the same
llama.cpp tag (`export.sh` pins this revision; Phase 4 points it at the merged weights).
