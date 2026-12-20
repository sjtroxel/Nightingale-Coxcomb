# Arm 5's export and the tensor check (Phase 4 Part 2 IMPLEMENTATION doc §9.1-§9.2; 2026-12-20, laptop, Opus)

**Export** (`benchmark/export/export.sh`, Phase 2's path at llama.cpp `b12931`, on the machine the base arm's export ran
on; D1 (a)): `EXPORT_WEIGHTS=~/nc-arm5/part2/merged EXPORT_NAME=fine` `convert` (7:09, peak 5.30 GB; `fine-bf16.gguf`
8,665,617,600 bytes, the base's size), `quantize` (2:59, peak 4.30 GB; 2,674.98 MiB, 5.1867 bits a weight, as the base),
`inspect`: **`fine-q4_k_m.gguf` SHA-256 `624d2b6153716a9abf7ee562ccbbc5e62c44832795ee8ab4d16c3a039e157daa`**,
architecture `qwen35`, 393 tensors, 4,326,350,848 weights, F32 184 / Q4_K 174 / Q6_K 35 (the base arm's counts exactly).
The base arm's GGUF re-hashed the same day: `added93f...`, `record.md`'s. The base arm's Phase 2 logs were copied to
`~/nc-export/base-convert.log` and `base-quantize.log` first (`export.sh` rewrites `convert.log` and `quantize.log`).

**The check:** `compare_gguf.py compare --allow-from-publisher fine-q4_k_m.gguf base-q4_k_m.gguf` (exit 1: tensors
differ, as they must), then `check_export.py ... --base-sha256 added93f...`: **verdict passed** (`arm5-export.json`).
**128 tensors differ, every one a LoRA target**: `ffn_down`, `ffn_gate`, `ffn_up` in all 32 blocks and `attn_q`, `attn_k`,
`attn_v`, `attn_output` in the 8 full-attention blocks (32 x 3 + 8 x 4 = 128, the adapter's `adapted_modules` exactly).
**None outside them**; metadata differs in `general.name` only.

**Loaded** (§9.3): `ollama.exe create nc-qwen3.5-4b-fine -f Modelfile.fine` (a copy of `benchmark/arm5/Modelfile.fine`
in `~/nc-export`): manifest digest **`2bb9e8d1cafe751e1ff3f81532f979135b55307b5176add22e5a417bf52ed583`**; its model
layer is the GGUF above, its parameters layer the base arm's (`9371364b...`).

## The comparison's full output

```
tensors: 393 in A, 393 in B, 393 in both
differs (bytes): blk.0.ffn_down.weight
differs (bytes): blk.0.ffn_gate.weight
differs (bytes): blk.0.ffn_up.weight
differs (bytes): blk.1.ffn_down.weight
differs (bytes): blk.1.ffn_gate.weight
differs (bytes): blk.1.ffn_up.weight
differs (bytes): blk.10.ffn_down.weight
differs (bytes): blk.10.ffn_gate.weight
differs (bytes): blk.10.ffn_up.weight
differs (bytes): blk.11.attn_k.weight
differs (bytes): blk.11.attn_output.weight
differs (bytes): blk.11.attn_q.weight
differs (bytes): blk.11.attn_v.weight
differs (bytes): blk.11.ffn_down.weight
differs (bytes): blk.11.ffn_gate.weight
differs (bytes): blk.11.ffn_up.weight
differs (bytes): blk.12.ffn_down.weight
differs (bytes): blk.12.ffn_gate.weight
differs (bytes): blk.12.ffn_up.weight
differs (bytes): blk.13.ffn_down.weight
differs (bytes): blk.13.ffn_gate.weight
differs (bytes): blk.13.ffn_up.weight
differs (bytes): blk.14.ffn_down.weight
differs (bytes): blk.14.ffn_gate.weight
differs (bytes): blk.14.ffn_up.weight
differs (bytes): blk.15.attn_k.weight
differs (bytes): blk.15.attn_output.weight
differs (bytes): blk.15.attn_q.weight
differs (bytes): blk.15.attn_v.weight
differs (bytes): blk.15.ffn_down.weight
differs (bytes): blk.15.ffn_gate.weight
differs (bytes): blk.15.ffn_up.weight
differs (bytes): blk.16.ffn_down.weight
differs (bytes): blk.16.ffn_gate.weight
differs (bytes): blk.16.ffn_up.weight
differs (bytes): blk.17.ffn_down.weight
differs (bytes): blk.17.ffn_gate.weight
differs (bytes): blk.17.ffn_up.weight
differs (bytes): blk.18.ffn_down.weight
differs (bytes): blk.18.ffn_gate.weight
differs (bytes): blk.18.ffn_up.weight
differs (bytes): blk.19.attn_k.weight
differs (bytes): blk.19.attn_output.weight
differs (bytes): blk.19.attn_q.weight
differs (bytes): blk.19.attn_v.weight
differs (bytes): blk.19.ffn_down.weight
differs (bytes): blk.19.ffn_gate.weight
differs (bytes): blk.19.ffn_up.weight
differs (bytes): blk.2.ffn_down.weight
differs (bytes): blk.2.ffn_gate.weight
differs (bytes): blk.2.ffn_up.weight
differs (bytes): blk.20.ffn_down.weight
differs (bytes): blk.20.ffn_gate.weight
differs (bytes): blk.20.ffn_up.weight
differs (bytes): blk.21.ffn_down.weight
differs (bytes): blk.21.ffn_gate.weight
differs (bytes): blk.21.ffn_up.weight
differs (bytes): blk.22.ffn_down.weight
differs (bytes): blk.22.ffn_gate.weight
differs (bytes): blk.22.ffn_up.weight
differs (bytes): blk.23.attn_k.weight
differs (bytes): blk.23.attn_output.weight
differs (bytes): blk.23.attn_q.weight
differs (bytes): blk.23.attn_v.weight
differs (bytes): blk.23.ffn_down.weight
differs (bytes): blk.23.ffn_gate.weight
differs (bytes): blk.23.ffn_up.weight
differs (bytes): blk.24.ffn_down.weight
differs (bytes): blk.24.ffn_gate.weight
differs (bytes): blk.24.ffn_up.weight
differs (bytes): blk.25.ffn_down.weight
differs (bytes): blk.25.ffn_gate.weight
differs (bytes): blk.25.ffn_up.weight
differs (bytes): blk.26.ffn_down.weight
differs (bytes): blk.26.ffn_gate.weight
differs (bytes): blk.26.ffn_up.weight
differs (bytes): blk.27.attn_k.weight
differs (bytes): blk.27.attn_output.weight
differs (bytes): blk.27.attn_q.weight
differs (bytes): blk.27.attn_v.weight
differs (bytes): blk.27.ffn_down.weight
differs (bytes): blk.27.ffn_gate.weight
differs (bytes): blk.27.ffn_up.weight
differs (bytes): blk.28.ffn_down.weight
differs (bytes): blk.28.ffn_gate.weight
differs (bytes): blk.28.ffn_up.weight
differs (bytes): blk.29.ffn_down.weight
differs (bytes): blk.29.ffn_gate.weight
differs (bytes): blk.29.ffn_up.weight
differs (bytes): blk.3.attn_k.weight
differs (bytes): blk.3.attn_output.weight
differs (bytes): blk.3.attn_q.weight
differs (bytes): blk.3.attn_v.weight
differs (bytes): blk.3.ffn_down.weight
differs (bytes): blk.3.ffn_gate.weight
differs (bytes): blk.3.ffn_up.weight
differs (bytes): blk.30.ffn_down.weight
differs (bytes): blk.30.ffn_gate.weight
differs (bytes): blk.30.ffn_up.weight
differs (bytes): blk.31.attn_k.weight
differs (bytes): blk.31.attn_output.weight
differs (bytes): blk.31.attn_q.weight
differs (bytes): blk.31.attn_v.weight
differs (bytes): blk.31.ffn_down.weight
differs (bytes): blk.31.ffn_gate.weight
differs (bytes): blk.31.ffn_up.weight
differs (bytes): blk.4.ffn_down.weight
differs (bytes): blk.4.ffn_gate.weight
differs (bytes): blk.4.ffn_up.weight
differs (bytes): blk.5.ffn_down.weight
differs (bytes): blk.5.ffn_gate.weight
differs (bytes): blk.5.ffn_up.weight
differs (bytes): blk.6.ffn_down.weight
differs (bytes): blk.6.ffn_gate.weight
differs (bytes): blk.6.ffn_up.weight
differs (bytes): blk.7.attn_k.weight
differs (bytes): blk.7.attn_output.weight
differs (bytes): blk.7.attn_q.weight
differs (bytes): blk.7.attn_v.weight
differs (bytes): blk.7.ffn_down.weight
differs (bytes): blk.7.ffn_gate.weight
differs (bytes): blk.7.ffn_up.weight
differs (bytes): blk.8.ffn_down.weight
differs (bytes): blk.8.ffn_gate.weight
differs (bytes): blk.8.ffn_up.weight
differs (bytes): blk.9.ffn_down.weight
differs (bytes): blk.9.ffn_gate.weight
differs (bytes): blk.9.ffn_up.weight
metadata differs: general.name
differing or missing tensors outside the LoRA targets: 0
TENSORS DIFFER
```
