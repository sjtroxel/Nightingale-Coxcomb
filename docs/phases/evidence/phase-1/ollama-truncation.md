# Ollama 0.40.17: what it does with an over-long prompt, a repeated prefix and a reply cap

> **Evidence for Phase 1 step 6** (`docs/phases/phase-1-walking-skeleton-IMPLEMENTATION.md` §7). Measured
> **2026-12-07**, the final run starting **10:02 CST**, by Sonnet 5.5 from `scratch/p1-s4-6-records-backends-prompt.md`.
> Free: every call is to the local Ollama. **The truncation check is not built; no rule is picked here.** The last
> section names the candidates and what each needs, for him and Opus to choose from.

## What was measured, and against what

| | |
|---|---|
| Ollama | **0.40.17** at `http://localhost:11434` (WSL), runner `llamacpp` |
| Model | **`qwen3.5:4b`**, digest `96f38c742e0a10e194b237d2ffb8b55925ebfeed9d27df72688f565e773569e7`, `Q4_K_M` |
| Settings | `num_ctx` 16,384 and `num_predict` 4,096 (`benchmark/settings/skeleton.toml`); temperature 0, seed 20261207, `think: false` |
| The normal call | `trec-20211__NCT00002569__inc`: the first TREC 2021 pair's inclusion call, 44 criteria, 6,348 characters (system plus user), **1,537 prompt tokens** |
| The command | `uv run python -m nightingale_coxcomb.run measure-ollama` (`run/truncation.py`); raw numbers in `scratch/ollama-measure.json` (gitignored) |
| Every body | `ollama_body`'s own, plus only the fields named in each row (`truncate`, `shift`), at the top level or inside `options`. `num_predict` is 16 in (a) and (a2), 600 in (a3), 1 in (b) and (e), 64 in (d), so a measurement does not wait for a whole answer |

**One departure from the step 6 prompt, found by the first run.** The prompt asked for `num_ctx` 1,024 and a prompt twice
that. The first run (09:59 CST) returned HTTP 200 for all four variants with `prompt_eval_count` 1,976, more than the
1,024 requested. `/api/ps` explains it: **Ollama 0.40.17 raised the window to 2,048** (its `context_length`), so the
1,976-token prompt fitted and nothing over-long had been sent. The measurement was kept as (a), because it is itself
a finding, and two were added: **(a2)** a prompt twice the 2,048 window, and **(a3)** a prompt that fits with a reply
that does not. The command now reads `/api/ps` after every call and records it as `effective_ctx`.

## (a) A prompt about twice a requested `num_ctx` of 1,024

Sized by a calibration call at `num_ctx` 16,384 and `num_predict` 1: **1,976 tokens** (5,928 characters of the normal
call's user text; the call's own text repeated and cut). Sent at `num_ctx` **1,024**, `num_predict` 16.

| variant | HTTP | `effective_ctx` | `prompt_eval_count` | `prompt_eval_cached_count` | `eval_count` | `done_reason` |
|---|---|---|---|---|---|---|
| as `ollama_body` builds it | 200 | **2048** | 1976 | 0 | 16 | length |
| `truncate: false` (top level) | 200 | 2048 | 1976 | 1972 | 16 | length |
| `shift: false` (top level) | 200 | 2048 | 1976 | 1972 | 16 | length |
| both (top level) | 200 | 2048 | 1976 | 1972 | 16 | length |
| `truncate: false` (in `options`) | 200 | 2048 | 1976 | 1972 | 16 | length |
| `shift: false` (in `options`) | 200 | 2048 | 1976 | 1972 | 16 | length |
| both (in `options`) | 200 | 2048 | 1976 | 1972 | 16 | length |

Read: nothing was over-long, so nothing was refused or cut. **A requested `num_ctx` below 2,048 is not the window in
force.** Read ad hoc with `/api/ps` (`scratch/p1-s6-explore.py`, not committed) after a one-token call: requested 512,
1,024 and 2,048 all gave `context_length` 2,048; 4,096 gave 4,096; the settings' 16,384 gave 16,384 (this is also in
(b), (d) and (e) below).

## (a2) A prompt twice the 2,048 window

Calibrated **4,018 tokens** (13,637 characters). Sent at `num_ctx` **2,048** (`effective_ctx` 2,048), `num_predict` 16.

| variant | HTTP | error body | `prompt_eval_count` |
|---|---|---|---|
| as `ollama_body` builds it | **400** | the prompt is longer than the context length currently available to the model; shorten the prompt, adjust the context length in settings, or use a model with a longer context length | none (no reply) |
| `truncate: false` (top level) | **400** | request (4018 tokens) exceeds the available context size (2048 tokens), try increasing it | none |
| `shift: false` (top level) | **400** | the same text as the first row | none |
| both (top level) | **400** | the same text as the `truncate: false` row | none |
| `truncate: false` (in `options`) | **400** | the same text as the first row | none |
| `shift: false` (in `options`) | **400** | the same text as the first row | none |
| both (in `options`) | **400** | the same text as the first row | none |

The error response has one key, `error`. Read:

- **The plain body is already refused.** With no `truncate` or `shift` field at all, 0.40.17 answered HTTP 400 and cut
  nothing: no reply, no `prompt_eval_count`. The assumption in §7, that Ollama "cuts a prompt to fit", did not hold
  for this model and version on `/api/chat`.
- **`truncate` at the top level is accepted and changes the behaviour:** a different error, from a different code
  path, which states the token count and the window (4,018 against 2,048). **Inside `options` it changes nothing**
  (the first row's error, unchanged), so it is read only at the top level.
- **`shift` changed nothing that was observable** here, at either level: with it false the error text is the plain
  body's.

## (a3) A prompt that fits the window, with a reply that does not

Calibrated **1,783 tokens**. Sent at `num_ctx` 2,048, `num_predict` **600** (so the prompt and the reply would
together need 2,383 tokens). The normal 4B model writes about 1,700 tokens for a full answer, so the reply would not
fit either.

| variant | HTTP | `prompt_eval_count` | `eval_count` | `done_reason` | prompt plus reply |
|---|---|---|---|---|---|
| as `ollama_body` builds it | 200 | 1783 | **265** | **length** | 2,048 |
| `shift: false` (top level) | 200 | 1783 | 265 | length | 2,048 |
| `truncate: false` (top level) | 200 | 1783 | 265 | length | 2,048 |
| both (top level) | 200 | 1783 | 265 | length | 2,048 |

Read: with the plain body, generation **stopped at exactly the window** (1,783 + 265 = 2,048), well short of
`num_predict` 600, with `done_reason: "length"`. It did not shift the window and go on. That `done_reason` is the
signal `instrument/parser.py` already reads as "cut off", so a reply that runs out of window is a cut-off reply, not a
silent one.

## (b) The same normal prompt twice in a row, at `num_ctx` 16,384

| call | `prompt_eval_count` | `prompt_eval_cached_count` | `load_duration` | seconds |
|---|---|---|---|---|
| normal, first | 1537 | 0 | 7.08 s (the model reloaded after the 2,048 runs) | 8.32 |
| normal, second (straight after) | **1537** | **1533** | 0.01 s | 0.09 |
| a different inclusion call (`trec-20211__NCT00002620__inc`) after them, which shares the system prompt only | 1064 | 0 | 0.01 s | 0.59 |
| the normal prompt again (this is (d)'s call) | 1537 | 552 | 0.02 s | 1.83 |

**The response's full key list**, the same on every successful call: `created_at`, `done`, `done_reason`, `eval_count`,
`eval_duration`, `load_duration`, `message`, `model`, **`prompt_eval_cached_count`**, `prompt_eval_count`,
`prompt_eval_duration`, `total_duration`. The only key that mentions a cache is `prompt_eval_cached_count`, so **0.40.17
reports it**.

Read:

- **`prompt_eval_count` includes the cached part.** The second call's count is the same 1,537 as the first, with 1,533
  of them reported as cached. It does not fall on a repeated prefix. A rule that compared a count with a
  prefix-shortened number would cry wolf here; one that uses `prompt_eval_count` as it stands does not.
- The cached count varies with what the previous call left in memory (0, 1,533 and 552 for the same 1,537-token
  prompt). Why the different call, which shares the system prompt, found none cached, is not explained by these runs.

## (c) The stand-in's tokenizer: deferred

Not measured, as Opus recommended and he saw before pasting the prompt: **Phase 2 pins the real open model's
tokenizer** (Phase 2 finding 5), and the stand-in is replaced there, so a reference count from the stand-in's would be
discarded. Consequence for the rule: §7's first candidate (Ollama's count against a reference count) has no
reference in Phase 1.

## (d) The reply cap: `num_predict` 64

The normal prompt, `num_ctx` 16,384: **`done_reason: "length"`, `eval_count` 64**, `prompt_eval_count` 1,537. So a reply
that reaches `num_predict` ends with `"length"`, which is what the parser's Ollama "cut off" depends on. (In the live
call of step 5, the normal call at `num_predict` 4,096 wrote 1,761 tokens and ended with `done_reason: "stop"`.)

## (e) The largest TREC 2021 prompt

All **30,874** TREC 2021 calls were built (15,437 pairs, both kinds). The largest by characters (system plus user) is
**`trec-202154__NCT02834013__inc`**: 40 criteria, **22,579 characters**. Sent at `num_ctx` 16,384, `num_predict` 1:
**`prompt_eval_count` 5,760** against 16,384, which is 35% of the window. With the settings' `num_predict` of 4,096 the
prompt plus a full reply is 9,856, 60% of the window. The ratio is 3.92 characters per token here and 4.13 on the
normal call. This is TREC 2021 only: the SIGIR test set has not been opened (`planning/05` §2), so its largest prompt
is Phase 2's to measure.

## What the evidence supports

Facts first, for the candidates to rest on. On 0.40.17, with `qwen3.5:4b` through the `llamacpp` runner, via `/api/chat`:

1. **An over-long prompt is refused, not cut:** HTTP 400, no reply, even with the plain body (a2).
2. **A reply that runs out of window stops at the window with `done_reason: "length"`** and no shift (a3).
3. **`prompt_eval_count` includes the cached part**, and `prompt_eval_cached_count` exists (b).
4. **The window in force is not always `num_ctx`:** below 2,048 it is 2,048 (a), and `/api/ps` reports it. At the
   settings' 16,384 it is 16,384.
5. **`truncate` is read at the top level only**, and changes the refusal's path and text; `shift` changed nothing
   observable; neither does anything inside `options` (a2).
6. **No TREC 2021 prompt comes near the window:** the largest is 5,760 tokens against 16,384 (e).

These facts hold for this model and runner. Phase 2's model is a different one, exported to GGUF, and the Ollama
version can change, so any rule that leans on fact 1 or 2 depends on this measurement being **run again against the
Phase 2 model**, which `measure-ollama` already does.

**The candidate rules.** None is picked here.

**Rule 1 (§7's first): Ollama's `prompt_eval_count` equals a reference count from a pinned tokenizer.**
- Needs the open model's tokenizer pinned, which Phase 2 does and Phase 1 does not (c).
- With fact 3 it needs no cache arithmetic: `prompt_eval_count` already includes the cached part.
- What it would catch: a prompt Ollama silently cut. Facts 1 and 2 say 0.40.17 does not cut, so on this evidence it
  would catch nothing today, and it could not be built until Phase 2. It would also catch a tokenizer that differs
  from the reference.

**Rule 2 (§7's second): the prompt's total is below `num_ctx` minus the reply's room, else it is treated as cut.**
- Needs no tokenizer: only `prompt_eval_count` (which includes the cached part), `num_ctx` and `num_predict`.
- Its stated premise, "Ollama cuts a prompt to fit, so a prompt that filled the window is treated as cut", did not hold
  in (a2). What it would still catch is the case in (a3): the prompt fits and the reply is stopped by the window
  rather than by `num_predict`, which a window-based test sees and `done_reason` alone cannot tell apart from a reply
  that reached `num_predict`.
- It would need the window in force, not the requested number, so it would read `effective_ctx` (`/api/ps`) or refuse
  any `num_ctx` below 2,048 (fact 4). At the settings' values the check never fires on TREC 2021 (e).

**Rule 3 (a third, because 0.40.17 refuses an over-long prompt by itself): rely on the server's refusal, and make it
explicit.**
- The backend already turns an HTTP 4xx into an attempt record and `RequestRejected`, with no reply record
  (`run/backends.py`), so an over-long prompt stops a run today and is never scored as the arm's answer. The rule would
  be that this is the check: a test that an over-long prompt (a2's) is refused and stops the run, and no new code
  at all in the reply path.
- It could send `"truncate": false` at the top level (fact 5), so that the refusal is asked for and does not depend on
  the default of a future Ollama version. That adds a field to `ollama_body`, changing the request body and its hash,
  and the field joins what Phase 2.5's lock covers.
- It needs the measurement repeated on the Phase 2 model and on any Ollama update (the identity check of §6 already
  stops a run when the version changes).
- What it does not cover: (a3), a reply that stops at the window, which arrives as `done_reason: "length"` and so is
  already "cut off" in the parser, counted wrong for every criterion of that call and reported as its own kind.

**Questions for him and Opus that the evidence raises but does not answer:**
- Whether (a3)'s "cut off at the window" should be reported separately from "cut off at `num_predict`" (the parser has
  one kind), which only a rule that reads the window can do.
- Whether the Phase 1 test of the check should be (a2)'s prompt, as §7 planned ("the test is the oversized prompt from
  (a), refused by the check"), now sized to the 2,048 window and not the 1,024 one.

## The rule chosen (his, 2026-12-07)

Chosen 2026-12-07 ~10:19 AM, as Opus recommended: Rule 3, plus the part of Rule 2 that survives. Built 2026-12-07 by
Sonnet 5.5 from `scratch/p1-s6-truncation-rule-prompt.md`. "None is picked here" above was true when the evidence was
written; this section is the pick.

1. **Ask for the refusal (Rule 3).** `ollama_body` sends `"truncate": false` at the top level, and not inside `options`,
   where it does nothing (fact 5). An over-long prompt is then a 400 with no reply, which the backend already turns into
   an attempt record and `RequestRejected`. That is the check for a prompt longer than the window, and the field joins
   what Phase 2.5's lock covers.
2. **A window check after every Ollama reply (Rule 2's surviving part).** After the raw reply is saved, a reply with
   `prompt_eval_count + eval_count >= num_ctx` stops the run as an instrument fault (`WindowFilled`): the window ended it,
   not `num_predict`. `prompt_eval_count` includes the cached part (fact 3), so there is no cache arithmetic. A reply
   missing either count, or with one that is not a non-negative whole number, stops the run the same way
   (`WindowUnknown`): the check fails closed.
3. **`num_ctx` below 2,048 is refused in the settings (fact 4).** Ollama raises a smaller window to 2,048 silently, so the
   number recorded would not be the window in force, and the check above reads the recorded number.

**Rule 1 is deferred.** It needs the open model's tokenizer pinned, which Phase 2 does. Phase 2 also re-runs
`measure-ollama` on its own model: every fact above was measured on `qwen3.5:4b` and 0.40.17.

**Re-run, 2026-12-07 ~10:27 AM CST, after the body carries `truncate: false`** (`measure-ollama`, raw numbers in the
gitignored `scratch/ollama-measure-rerun-truncate-false.json`; the tables above are not rewritten): the body as
`ollama_body` now builds it still gets (a2)'s HTTP 400 ("request (4018 tokens) exceeds the available context size (2048
tokens), try increasing it", no `prompt_eval_count`); a normal call still returns HTTP 200 (1,537 prompt tokens;
`done_reason` `length` at the measurement's small `num_predict`, as in (b), (d) and (e), whose largest prompt is again 5,760).
Because `truncate: false` is now in every body, the first row of each of (a)-(a3) in a new run is the same request as
the `truncate=false (top level)` row.
