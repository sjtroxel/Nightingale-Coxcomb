# Local inference, explained

Written 2026-12-07, at the close of Phase 1. What happens when the runner asks the model on the laptop for an
answer: what Ollama does, what the model file is, what `Q4_K_M` means, what a context window is, and why a prompt can
be cut off without an error, and what this project does about it. Every number below was measured on this laptop in
Phase 1 unless it says otherwise. The as-built record is `docs/phases/phase-1-walking-skeleton-IMPLEMENTATION.md`; the
measurements are in `docs/phases/evidence/phase-1/`.

## Why there is a local model at all

Two of the five arms run on the laptop: the open model as published, and the same model fine-tuned on a larger open
model's answers (`planning/00`). They cost nothing per call, so they show what a judgment costs when you own the
hardware. In Phase 1 the local model is a stand-in, `qwen3.5:4b` from Ollama's library; Phase 2's bake-off picks the
real one, and both local arms will come from the publisher's own weights through one export path, so they are
compared like for like.

## What Ollama does

Ollama is a program that runs on the laptop. It loads a model file into memory and answers requests sent to
`http://localhost:11434`: "localhost" means this machine, so nothing leaves it. The runner sends the same kind of
message it sends Claude (a system prompt and the user's text) to Ollama's `/api/chat`, and gets back the reply with
its counts and timings:

| Field in the reply | What it is | The skeleton's inclusion call |
|---|---|---|
| `prompt_eval_count` | tokens in the prompt | 1,230 |
| `eval_count` | tokens in the reply | 323 |
| `done_reason` | why it stopped: `stop` (it finished) or `length` (it ran out of room) | `stop` |
| `load_duration` | time to load the model into memory | 10.1 s the first time; 0.01 s after |

Under Ollama, the work is done by llama.cpp (Ollama reports its runner as `llamacpp`). On this laptop the whole model
sits in the graphics card's memory (an RTX 4050 with 6 GB): 3.55 GB loaded, at the window this project uses.

## The model file

A model is a very long list of numbers, its **weights**, which the arithmetic of each answer multiplies through.
`qwen3.5:4b` has **4,326,350,848** of them (its own metadata says so). Stored at full working precision, 16 bits each,
that is about 8.7 GB: more than the graphics card's 6 GB.

**Quantization** stores each weight in fewer bits. The file Ollama lists is 3.4 GB. The trade is a small, measured
loss of quality for a large saving in memory and speed.

## What `Q4_K_M` means

The name is llama.cpp's, read left to right (from llama.cpp's own documentation):

- **`Q4`**: most weights are stored in about **4 bits**: 16 possible values instead of 65,536.
- **`K`**: a **k-quant**. Weights are grouped in blocks of 32, and each block carries its own scale and offset, so a
  block of small numbers and a block of large ones each get their 16 steps spread over their own range. Blocks are
  grouped again into super-blocks. Counting the scales, a `Q4_K` weight costs about 4.5 bits.
- **`M`**: the **medium** mix. Not every part of the model is equally sensitive, so some parts are kept at 6 bits
  (`Q6_K`, sometimes `Q5_K`). The smaller `Q4_K_S` keeps fewer.

On llama.cpp's own reference model (Llama 3.1 8B) `Q4_K_M` averages **about 4.9 bits a weight**, against 16 unquantized,
and its loss of quality is small but real. What that loss is for this model is not measured here. It is one reason
both local arms must be quantized the same way: a difference between them should come from the fine-tune, not the
file format.

## Tokens

Models read and write **tokens**, pieces of words. Each model cuts text its own way, so the same text has a different
count in each:

- The skeleton's inclusion call, the same text sent to both: **1,230 tokens** by `qwen3.5:4b`, **1,885** by Haiku
  5.5 (each count includes the model's own framing of the message).
- On this project's prompts, `qwen3.5:4b` averages about **4 characters a token** (3.92 to 4.13, step 6).

**Reading is fast and writing is slow.** The model takes in the whole prompt at once (about 1,500 to 2,300 tokens a
second here) but writes its reply one token at a time (about 36 to 52 a second). So a call's time is mostly its
reply's length: the 38-criterion call wrote 2,565 tokens and took about a minute (58 and 72 seconds in two runs); a
3-criterion call took about 7 seconds.

## The context window

The **context window** is how many tokens the model can hold for one call: **the prompt and the reply together**.
Past it, there is no room.

- `qwen3.5:4b` can take up to 262,144 tokens (its metadata), but Ollama sets aside memory only for the window it is
  asked for, `num_ctx`. A bigger window costs more memory whether or not it is used.
- This project asks for **16,384** (`benchmark/settings/skeleton.toml`). The largest TREC 2021 prompt is 5,760
  tokens; with the 4,096-token reply cap (`num_predict`), that is 60% of the window.
- **Ollama quietly raises any window under 2,048 to 2,048** (measured, step 6), so the settings refuse a `num_ctx`
  below 2,048: a setting that is not the one in force would be a lie in the provenance.

## Why a prompt can be cut off without an error

When a prompt is longer than the window, a server has two choices: refuse, or **drop part of the prompt** (usually
the start) and answer anyway. The second is the dangerous one: the reply looks normal, but the model never saw what
was dropped. Here that could be the instructions, or the first sentences of a patient's note, and the answer would
be scored as if the model had read everything. Nothing in the reply would say so.

The planning assumed Ollama cut prompts this way. **Measured on Ollama 0.40.17, it does not:** an over-long prompt
is refused with an error (HTTP 400), and a reply that runs out of room stops with `done_reason: "length"`
(`evidence/phase-1/ollama-truncation.md`). The runner still does not rely on that, because a later version could
behave differently. Three checks:

1. **It asks Ollama to refuse:** `"truncate": false` in every request.
2. **It checks every reply,** after saving it: if the prompt and the reply together reach the window, the run
   **stops** as a fault of the instrument. It is not scored as a cut-off answer, and the run cannot be resumed past it.
3. **It refuses a window under 2,048**, the size Ollama would silently use instead.

A reply that stops because it reached `num_predict` (the reply cap, not the window) is different: that is the model
running long, and the parser scores it "cut off", as `planning/07` says.

## Repeatable answers

Each token is picked from a spread of likely next tokens. **Temperature** controls how much chance plays a part; at
**0**, the model takes the most likely token every time. A fixed **seed** fixes whatever chance is left. With both
(temperature 0, seed 20261207), **the same request gave byte-identical replies in all three local runs** (step 8).

Claude is sent no temperature (on the API version this project uses, `2026-10-21`, sending one is an error), and its
answers vary
a little: the same request by the standard API and by Batch gave 13 of 14 labels the same (step 10). Repeatable is
not the same as right: the local model gives the same malformed reply to the skeleton's inclusion call every time.

**Ollama also keeps the last prompts' work in memory** (`prompt_eval_cached_count`). When a prompt repeats, the
shared start is not read again: in the resume test, prompts the earlier run had just read came back at 20,000 tokens
a second or more. It saves time and does not change the answer.

## A short check

1. A request's prompt is 15,000 tokens, `num_ctx` is 16,384, and the model starts a 2,000-token answer. What does
   Ollama do, what is saved, and what does the runner do next? Is the reply scored?
2. Why does `qwen3.5:4b` fit in 3.4 GB rather than about 8.7, what does each letter of `Q4_K_M` stand for, and what
   is given up for the saving?
3. Ollama 0.40.17 refuses an over-long prompt instead of cutting it. Why does the runner still check the window after
   every reply?
4. The local model gave the same reply three times; Haiku changed one label out of 14 between two runs. Which two
   settings make the local model repeatable, and why does that say nothing about which one is more accurate?
