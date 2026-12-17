# Phase 4 Part 1 — the checks before any rental

Phase 4 Part 1 IMPLEMENTATION doc §9.1 and §16a step 1. Each line dated; nothing here is a model call, and nothing was
sent anywhere but public reads.

## Claude's checks, 2026-12-17 ~8:20 AM CST (public Hugging Face and Ollama endpoints, from the laptop)

| Check | Found | Read from |
|---|---|---|
| **The teacher's file (D2)** | `bartowski/Qwen_Qwen3.5-27B-GGUF` at revision **`d7b113c40283f4d99f4eb0ec20d126ad653cc736`** (last modified 2026-05-19), not gated, card license **apache-2.0**, card `base_model` `Qwen/Qwen3.5-27B`. File **`Qwen_Qwen3.5-27B-Q4_K_M.gguf`, 17,984,872,928 bytes, SHA-256 `81657841d62f1821c748d0fea6c260b7d3508844fe4e9250253ef81c4e4d9edf`** (the tree's LFS hash; the pod's download is checked against it). The repo also holds the vision projectors (`mmproj-*`), which are not used: the teacher reads text only | `huggingface.co/api/models/bartowski/Qwen_Qwen3.5-27B-GGUF` and its tree at the revision |
| The repo has no `LICENSE` file | Only the card's `license: apache-2.0`. The publisher's `LICENSE` (Apache-2.0, 11,343 bytes) is in `Qwen/Qwen3.5-27B`; the committed training file in Part 2 carries Qwen's notice from there (scope decision 5) | the two trees |
| **The publisher's 27B** | `Qwen/Qwen3.5-27B` at `81a287ca484a5e71148f5beb7f367bb5286d70f9` (2026-11-20), apache-2.0. Since 2026-02-25 its commits change only `README.md`, `LICENSE` and a `new_version` pointer, **to Qwen3.6-27B** (commit `81a287ca`, "Add new_version pointer to Qwen3.6-27B"). *Correction: the doc's §2 first said "Qwen3.8-27B", from a fetched summary; the commit log says Qwen3.6.* `07` names Qwen3.5-27B and is frozen, so the teacher is unchanged | `api/models/Qwen/Qwen3.5-27B` and its commits |
| **The tokenizer (finding 8)** | The 27B's `tokenizer.json`: 12,807,982 bytes, **SHA-256 `5f9e4d4901a92b997e463c1f46055088b6cca5ca61a6522d1b9f64c4bb81cb42`, equal to the 4B's** (`local-token-counts.json`, `tokenizer.sha256`). So the existing counter counts the teacher's prompts too; the timing run still checks every call's `prompt_eval_count` against it. Its `chat_template.jinja` is 7,756 bytes, the 4B's size (not used: Ollama's `qwen3.5` renderer renders the prompt for both) | the 27B's tree at `81a287ca` |
| **Ollama 0.40.22 on the pod** | `https://ollama.com/install.sh` reads `OLLAMA_VERSION` (line 42: `DOWNLOAD_PARAM="?version=$OLLAMA_VERSION"`); the release asset `ollama-linux-amd64.tar.zst` for `v0.40.22` exists (HTTP 302 to the download) | the script; GitHub releases |

## His checks (§9.1), to do before the terminate test

1. **Price:** the 4090's community and secure hourly rates in his RunPod console, that day: _____
2. **Deposit:** prepaid **$8.00, no more**, auto-pay off. The console's minimum deposit: _____ (if above $8, his call)
3. **The zero-balance rule** as his console or billing page states it: _____
4. **SSH:** a new `ed25519` key (`~/.ssh/nc-runpod`), its public half on the console's credentials page; whether
   community 4090 listings show a public IP with TCP 22: _____
5. **The ledger:** a `balance` row for `gpu` with the deposit.

## The dashboard, after each rental

_____
