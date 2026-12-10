# Quantization and the export, explained

Written 2026-12-09, at the close of Phase 2. How the open model on the laptop was made: what the publisher ships
(`bf16`), the file Ollama runs (GGUF), what quantizing to `Q4_K_M` did to it, why this project made its own copy
instead of using Ollama's, why every sampling option is sent in every request, and how the prompts were counted
without the model. It picks up where `docs/local-inference-explained.md` (Phase 1) left off, and revisits that
explainer's second question. Every number below was measured in Phase 2 unless it says otherwise. The as-built record
is `docs/phases/phase-2-test-set-and-local-model-IMPLEMENTATION.md` (§2, §8, §9, §10, §14a); the export's record is
`benchmark/export/record.md`.

## Where Phase 1 left off

Phase 1 ran `qwen3.5:4b` from Ollama's library as a stand-in and asked why it fits in 3.4 GB rather than about 8.7.
The answer was quantization, mostly taught rather than answered. Phase 2 did the quantizing itself, so each step can
now be pointed at a file and a size.

## `bf16`: what the publisher ships

A model's weights are numbers. The publisher, Qwen, ships Qwen3.5-4B as **`bf16`** ("brain float 16"): each weight in
16 bits, 1 for the sign, 8 for the size (the exponent) and 7 for the digits (the fraction). It covers the same range
of sizes as a 32-bit number with far fewer digits, about two to three significant figures, which is enough for
training and running a model, at half the memory.

- The publisher's files hold **4,659,865,088 weights** in two files, 9.3 GB together: 2 bytes a weight.
- Qwen3.5-4B is a **vision-language model**: it can read images too. **4,326,350,848** of those weights are the text
  model; the other 333,514,240 are the vision part, which this project never uses.

At 16 bits, the text model alone is about 8.7 GB. The graphics card has 6 GB.

## GGUF: the file llama.cpp and Ollama read

The publisher's files are **safetensors**: the weights and little else, with the tokenizer, the chat template and the
settings in files beside them. **GGUF** is llama.cpp's format: one file holding the weights and everything needed to
run them (the architecture, the tokenizer, the template). Ollama runs GGUF files.

llama.cpp's converter turned the publisher's folder into a GGUF in step 4: **text model only** (the vision part is
written only when asked for), still `bf16`, 8,665,617,600 bytes, in 58 seconds, using at most 5.1 GiB of the
laptop's 7 GB.

## Quantizing to `Q4_K_M`

`llama-quantize` then rewrote that file at about 4 to 6 bits a weight (what each letter means is in Phase 1's
explainer: `Q4` most weights in 4 bits, `K` blocks with their own scales, `M` the medium mix that keeps sensitive
parts at 6 bits). In 42 seconds:

| File | Bytes | Bits a weight |
|---|---|---|
| The text model in `bf16` | 8,665,617,600 | 16 |
| **The export in `Q4_K_M`** | **2,815,884,480** | **5.19** (`llama-quantize`'s count) |

It is not byte for byte the file Ollama's library ships, though both are `Q4_K_M` with the same weight count to the
last one. The llama.cpp build used here lays some tensors out differently from the one Ollama's file was made with (it
fuses some pairs of tensors into one), and `Q4_K_M`'s per-tensor choices follow the layout, so this copy keeps more of
its tensors at 6 bits: its text tensors take 2,804,918,272 bytes against the library copy's 2,710,300,672, read from
both files the same way. Ollama 0.40.21 loads both layouts. (That library figure is larger than the library's whole
model layer as its registry lists it, 2,648,593,216 bytes, below. The two readings are not yet reconciled; the
export's figure does not depend on either.)

**What is given up** is a little accuracy, by an amount not measured here: no full-precision run was made to compare
against (one was offered, not run). What *was* measured is how much the details of a 4-bit file matter for a model
this small: on the bake-off's 21 calls, **the two `Q4_K_M` copies of the same model agreed on 60 of 124 criteria**.
Two 4-bit files made by different tools are different numbers, and at temperature 0 one different token early in a
reply changes the rest of it.

## Why Ollama's listed size looked larger: the vision projector

`ollama list` shows `qwen3.5:4b` at 3.4 GB, which looks like more than 4.9 bits a weight. Its registry entry has two
layers: the model, 2,648,593,216 bytes (4.90 bits a weight over the text model's count), and a **vision projector**,
675,569,120 bytes. The
projector is the part that turns an image into something the language model can read. This project sends text only,
so the export leaves it out and the exported model reports no vision capability. Phase 1's explainer was right about
the 4.9; the listed size counts the projector too.

## Why the project made its own copy

Two arms run on the laptop: the open model as published, and the same model fine-tuned on a larger open model's
answers (Phase 4). The fine-tune trains a small set of added weights (an adapter) on the publisher's `bf16` weights,
merges them in, and then goes through the same steps as above: the same converter at the same llama.cpp build, the
same `Q4_K_M`.

If the first arm were Ollama's ready-made copy instead, the two arms would differ in two ways at once: the
fine-tune, and the file. The bake-off measured how large the second is: the 60-of-124 agreement above, and on the
skeleton's inclusion call, the library copy gives malformed JSON every time while the export parses. A difference
between the arms could then be the file and not the training. **Through one path, the adapter is the only thing
that differs.** That is why step 4 ran first, timeboxed at three hours, with a fallback ready if the export did not
work (it took 21 minutes).

## The sampling options, pinned

At each step the model has a spread of likely next tokens, and the sampling options decide how one is picked:

- **`temperature`**: how much chance plays a part. At **0** the most likely token is taken every time.
- **`seed`**: fixes whatever chance is left.
- **`top_k` 20** and **`top_p` 0.95**: consider only the 20 likeliest tokens, and only the likeliest that together
  cover 95% of the chance. At temperature 0 they change nothing.
- **`presence_penalty`**: lowers the chance of a token the reply has already used. Ollama's library ships it at
  **1.5**.

Ollama fills in any option a request leaves out from the model's **Modelfile**, its settings file, which can change
when the model is pulled again. So **every option is sent in every request** (D3), and the saved request records them
all. `top_k` and `top_p` are sent even though they are inert, so no Modelfile can change them. `presence_penalty` is
set to **0**: a 29-criterion reply must repeat the same label words 29 times, and a penalty on repetition works
against exactly that. The bake-off ran the library copy both ways: 18 of 21 calls parsed in full at 0, and 18 of 21
at 1.5. The setting is chosen on reasoning, not on that measurement.

## Counting the prompts without the model

The test prompts may not be sent to any model before the evaluation is frozen (Phase 2.5's tag), but their size had
to be known to set the context window. So step 6 counted them with the model's own tokenizer, pinned and checked like
every other input, and wrote the chat form Ollama sends (the system turn, the user turn, the opened reply with
thinking off) out in code.

- **The check:** on the 42 bake-off calls already sent to Ollama, the code's count equals Ollama's
  `prompt_eval_count` **exactly, every time**, including calls whose start Ollama had cached.
- **The result:** the longest test prompt is **1,930 tokens**. With the reply cap of 8,192, that is 10,122 of the
  16,384-token window.
- **The proof** (§10.3): a TREC call of exactly 1,930 tokens was sent to the export at that window. It was not
  refused, Ollama counted 1,930, and the window check passed. Its reply ran to the 8,192 cap (214 seconds), which on a
  test call is scored "cut off".

## A short check

1. The publisher's files are 9.3 GB, the export is 2.8 GB, and Ollama lists its own copy at 3.4 GB. Account for each
   number: what is `bf16`, what does `Q4_K_M` do, and what is in Ollama's 3.4 GB that the export does not have? (Phase
   1's second question, revisited.)
2. Why is the base arm made from the publisher's weights by this project's own export, rather than taken ready-made
   from Ollama, and which bake-off number shows why it matters?
3. At temperature 0, `top_k` and `top_p` change nothing. Why are they sent in every request anyway, and why is
   `presence_penalty` 0 rather than the library's 1.5?
4. The longest test prompt is 1,930 tokens by the code and the reply cap is 8,192. Why is a 16,384 window then
   enough, why can the code's count be trusted without sending a test prompt to the model, and how is a reply that
   reaches 8,192 scored?

## His answers

Not yet given (2026-12-09).
