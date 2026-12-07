# Phase 1 — Walking Skeleton (v0.1): IMPLEMENTATION

> **Plan, and the as-built record as the build goes.** Written 2026-12-06, immediately before the build, from the
> approved scope doc `phase-1-walking-skeleton.md` (its eight decisions and its amendment block, items 1-10), the
> calendar check (Phase 1 goes first) and `planning/07` §5-§6.2, with every version and outside fact below checked
> live that day. **APPROVED 2026-12-07 (his), D1-D3 all as recommended (§14).** The three versions re-checked on
> PyPI that morning: still the newest. Each step is marked `[done]` with its date when it lands. It may turn out
> wrong; it may not be silently wrong.
> **CLOSED 2026-12-07.** All twelve steps done (with 6b, added); all nine DoD items met (§12a), item 7's CI run to be
> read on his closing commit; **$0.02 spent** ($0.0020 exact). Closed by his closing commit, which holds steps 9-12.

## 1. What this phase delivers

The run path, end to end, on one TREC 2021 pair. That covers:
- NIH's prompt as a hashed file, and the request builder that refuses any patient outside TREC 2021;
- three backends (Haiku 5.5 standard, Haiku 5.5 by Batch, Ollama), saving raw replies write-once with provenance;
- resumable runs, the truncation check built on measured behaviour, and the parser with every failure kind;
- the runner, with both spend checks, the hidden key prompt, his typed yes, the ledger entry, and the official gate,
  which stays closed.

**Under $0.05, from line 1.** The definition of done is the scope doc's nine items; §12 maps each to its proof. Phase
1.5 (the scorer and the page) follows directly (the calendar check, decision 3).

## 2. Versions and facts, checked live 2026-12-06

| Thing | Version or fact | Checked against |
|---|---|---|
| `anthropic` (Python SDK) | **2.17.0** (2026-12-03), `requires_python >=3.10`; built on `httpx2` | PyPI |
| API version | **`2026-10-21`**, the default the SDK sends from 2.0.0 (decision D1) | the claude-api reference bundled with Claude Code, "Set the version" |
| `pydantic` | **2.14.4** (2026-11-19) | PyPI |
| `nltk` | **3.10.4** (2026-10-21); `sent_tokenize` loads the `punkt_tab` model through `PunktTokenizer` | PyPI; `nltk/tokenize/__init__.py` at tag `v3.10.4` |
| Punkt's data | `packages/tokenizers/punkt_tab.zip` in `nltk/nltk_data`, branch `gh-pages`, last changed at commit **`4f15a3d89eefe9748ec1c05be495d91289197155`** (2025-02-17), **4,319,076 bytes** | GitHub API; a HEAD request |
| Ollama | **0.40.17** at `localhost:11434` from WSL | `/api/version` |
| The stand-in local model | **`qwen3.5:4b`**, digest `96f38c742e0a…`, `Q4_K_M`, 3,397,841,620 bytes, context length 262,144, capabilities include `thinking` | `/api/tags`, `/api/show` |
| Prices, per million tokens | Haiku 5.5 **$0.10 / $0.50** standard, **$0.05 / $0.25** Batch (prompts up to 100,000 tokens) | Anthropic's pricing page, read 2026-12-06 (scope doc finding 8) |
| TREC 2021 | 75 patients, **15,437** patient-trial pairs in `retrieved_trials.json` (labels 0, 1, 2); each trial has `NCTID`, `brief_title`, `diseases_list`, `drugs_list`, `brief_summary`, `inclusion_criteria`, `exclusion_criteria` | the pinned file, counted |

**API facts the code rests on** (the claude-api reference, cached 2026-11-03, bundled with Claude Code 2.1.337):
- Effort goes in `output_config: {"effort": ...}`, not at the top level. Haiku 5.5's default is `medium`, so it is
  always sent.
- Haiku 5.5 thinks adaptively by default; `thinking` is left out, and its display defaults to omitted.
- **On `2026-10-21`, any `temperature`, `top_p` or `top_k` is a 400 on every model.** `planning/07` §5 never sends
  them to a Claude arm, so nothing changes.
- A refusal is HTTP 200 with `stop_reason: "refusal"`. Haiku 5.5 has no server-side fallback, and the Batches API
  rejects the `fallbacks` parameter, so no arm can send one by accident.
- Batch results come back in any order, keyed by `custom_id` (1-64 characters, letters, digits, `_` and `-`). They
  are kept 29 days, and a batch ends within 24 hours.
- `count_tokens` is free, with a rate limit. Its count is an estimate.
- An explicit `api_key=` argument wins over every other credential source.

**The Ollama facts** (Ollama's API docs, main branch, through Context7, 2026-12-06):
- `/api/chat` takes `think: false` and `options` (`num_ctx`, `temperature`, `seed`).
- It reports `prompt_eval_count`, `eval_count`, `load_duration`, `total_duration` and `done_reason`, and the newer
  docs add **`prompt_eval_cached_count`**.
- *Whether 0.40.17 reports the cached count, and what it does with an over-long prompt, are measured in step 6,
  not assumed* (scope finding 7).

## 3. The layout

```
src/nightingale_coxcomb/
    instrument/                  Phase 2.5's lock hashes exactly this folder (amendment item 2)
        __init__.py
        sentences.py             Punkt from the pinned data only; numbering as run_matching.py does it
        request_builder.py       NIH's prompt rendered from benchmark/prompts/matching-v1; the TREC-only guard
        parser.py                planning/07 §6.1, every failure kind
    run/
        __init__.py
        records.py               pydantic models: the request, the raw-reply record, provenance
        store.py                 write-once files; resume by request ID
        backends.py              Anthropic standard, Anthropic Batch, Ollama
        truncation.py            built after step 6's measurement
        spend.py                 the projection, the worst case, the balance rule, the typed yes
        prices.py                reads benchmark/prices.toml; refuses a stale file
        gate.py                  the official gate, closed
        cli.py                   `python -m nightingale_coxcomb.run ...` (§9)
    ledger.py                    line names changed; a function that appends a charge
benchmark/
    prompts/matching-v1/         system-inclusion.txt, system-exclusion.txt, user.txt, consent.txt
    prices.toml                  dated, sourced
    settings/skeleton.toml       the skeleton's model, effort, max_tokens, seed, Ollama host and num_ctx
    runs/dev/<run-id>/           write-once: <request_id>.request.json, <request_id>.reply.json, batch.json
docs/
    local-inference-explained.md the plain-English layer
    phases/evidence/phase-1/     the Ollama measurement, the Models API check, the run summaries
```

**Nothing new at the root** (14 of 16). The runtime dependencies (`anthropic`, `pydantic`, `nltk`) arrive with step 1.
**`tests/test_architecture.py` changes by a dated edit, never by deletion.** `keycheck.py`, `fetch.py`, `ledger.py`
and `doctor.py` stay standard library only. **`instrument/` may not import `run/`**, so the lock's hash cannot depend
on run code. Only `run/backends.py` may import `anthropic`.

## 4. NIH's prompt, the sentences and the request builder

**The prompt files.** `TrialGPT.py` builds the prompt in code (f-strings in `get_matching_prompt`, `print_trial` and
`parse_criteria`). Its text goes into `benchmark/prompts/matching-v1/` as four files:
- the two system prompts;
- the user template, with `{patient}` and `{trial}` slots;
- `consent.txt`, the sentence `run_matching.py` appends.

The logic stays in `request_builder.py`. The prompt's hash is the SHA-256 of the four files in a fixed order, recorded
in every reply. The files are never edited in place: a change is `matching-v2`.

**Proof that it is NIH's prompt, not a copy that drifted.** A test reads `TrialGPT.py` from the pinned download. It
cannot import it, because the module builds an Azure client at import. Instead it extracts `parse_criteria`,
`print_trial` and `get_matching_prompt` with `ast`, runs them in an empty namespace, and checks that **for every
TREC 2021 pair, inclusion and exclusion, the system and user strings are byte-for-byte equal to the request
builder's.** That is 30,874 comparisons, run offline. The same way, the numbering is checked against
`run_matching.py`'s loop on every TREC 2021 note.

**The sentences** (`sentences.py`; amendment item 1). The request builder takes a note's numbered sentences as input
and never numbers them itself. For TREC notes, `sentences.py`:
- splits with `PunktTokenizer("english")`, loaded only from `benchmark/inputs/raw/nltk_data/`, never from the user's
  home folder or nltk's downloader, so an unpinned model cannot be picked up;
- appends `consent.txt`;
- numbers from 0, as `run_matching.py` does.

`punkt_tab.zip` joins `make fetch`'s manifest with its git blob and SHA-256. `make fetch` unpacks its `english/`
folder. *As built 2026-12-07: nothing is unpacked; the model is read from inside the checked zip (§11a).*

**The guards** (`planning/05` §3.1). `request_builder.build(...)` refuses any patient ID not in TREC 2021's
`queries.jsonl`, before any text is read. The runner checks each request's patient ID again before it sends. Each
request records its criterion count (the number of rules `parse_criteria` printed; amendment item 1).

**Request IDs** are `<patient>__<NCT ID>__<inc|exc>`, for example `trec-20211__NCT01234567__inc`: at most 29
characters on TREC 2021 (counted 2026-12-07; this said 31), a valid Batch `custom_id`. The run is named by its folder, never in the ID. Batch results are matched by this ID, never
by position.

**What is sent.**
- **Anthropic:** `model`, `max_tokens`, `system` (the system prompt), one `user` message, and `output_config.effort`.
  Never `temperature`, `thinking`, `fallbacks`, a stop sequence or an output format (scope decision 5).
- **Ollama:** `/api/chat` with a system message and a user message, `stream: false`, `think: false`, and `options`
  `{num_ctx, temperature: 0, seed}` (`planning/07` §5).

**The request's fingerprint** (amendment item 10). Each request body is serialized one canonical way (sorted keys, no
spaces, UTF-8) and hashed. The hash goes into provenance, and the body is saved as `<request_id>.request.json` beside
its reply (decision D3). A test proves the hash is stable across runs and processes.

## 5. Raw replies, write-once, with provenance

**The record** (`records.py`, pydantic). One JSON file per reply, `<request_id>.reply.json`, written **before** any
parsing. It holds:
- **the reply exactly as returned:** the full message object for Anthropic (content, `stop_reason`, `stop_details`,
  `model`, the full `usage`, the request ID header), or the full `/api/chat` response for Ollama;
- **provenance** (scope Delivers 4, amendment items 4 and 8): backend, requested model and **the model the reply says
  answered** (a mismatch is an error, not an answer), API version, SDK version, effort, `max_tokens`, the prompt's
  hash, the request's hash, every input file's SHA-256, the git commit and whether the tree was clean, the lock's
  hash (null until Phase 2.5), seconds, the date and time in UTC, and transport attempts. For Ollama it also holds
  the version, model digest, quantization, `num_ctx`, temperature, seed, host and `load_duration` as its own field.

**Write-once on disk:** each file is opened with exclusive create (`open(path, "x")`) and set read-only after
writing. A second write to the same ID is an error. **Resume:** a request ID that already has a reply file is
skipped, so an interrupted run resumes without re-sending (scope Delivers 5).

**Write-once in the repo** (scope decision 7: development replies are committed; `make check`): a check called `runs-check`
fails if any commit ever modified or deleted a file under `benchmark/runs/`, read from `git log --diff-filter=MD`. It
also fails if a tracked record differs from `HEAD` in the working tree. CI already checks out the full history, for
the key check (`fetch-depth: 0`). **The pre-commit fixers exclude `benchmark/runs/`, `demo/` and
`docs/planning/08b-*`** (amendment item 9), and a test reads `.pre-commit-config.yaml` and fails if the exclusion is
missing.

**The run record** *(as built 2026-12-07, step 6b)*. `run.json`, written once (`store.pin_run`) the first time any
backend command starts in a run folder, pins the run to one setup: the backend, its own settings section as validated
(every field), the prompt's version and hash, and the inputs' hashes (`created_utc` too, which is not compared). Every
later start, in every command, must produce an equal record or `RunSetupChanged` names each field that differs, old and
new: a changed setup is a new run ID, and a standard run and a Batch run never share a folder. The commit and the list
of calls are not pinned.

**The read-time check** *(as built 2026-12-07, step 6b)*. `records.check_reply` raises `ModelMismatch`, then, for an
Ollama reply, `WindowUnknown` or `WindowFilled` (read from the record's own `provenance.ollama.num_ctx`); `view_of`
calls it first, the backends call it right after every save, and `run_anthropic_standard`, `batch_submit` and
`run_ollama` call it on every saved reply before they send anything, so a run that stopped on one cannot be resumed
past it. The three share a base, `NotAnAnswer`, which is not a `RunStopped`.

## 6. The three backends

All three take a list of requests and a run folder, skip what is already saved, and save each reply as it arrives.

- **Anthropic standard.** `anthropic.Anthropic(api_key=<typed>, max_retries=0)`, then
  `messages.with_raw_response.create(...)`, so the `request-id` header is kept. **The SDK's own retries are off**, so
  every attempt is visible. The runner retries a transport failure (connection error, timeout, 5xx, 429) with the
  identical request **at most 3 times**, then records **"no reply"** (amendment item 7, `planning/07` §6.2). A reply
  that came back, whatever its `stop_reason`, is never retried.
- **Anthropic Batch.** Two commands, because a batch can take 24 hours:
  - **`batch-submit`** creates the batch and writes `batch.json` (its ID, the request IDs, the time), write-once.
  - **`batch-collect`** checks once and exits if the batch has not ended. When it has, it saves every result by
    `custom_id`. An `errored` or `expired` result is a transport failure, resubmitted in a new batch at most 3 times,
    then "no reply". *As built 2026-12-07 (step 6b): a collect that was interrupted can be run again, because each
    attempt file names the Batch that made it (`batch_id`): a reply file or an attempt of this Batch already on disk
    is counted, not written a second time.*

  Each command asks for the key (scope decision 2).
- **Ollama** (standard library `urllib`, no new dependency). The host comes from the settings file, never fixed to
  `localhost` (amendment item 8). Before the first call and after every call, the run reads Ollama's version and the
  model's digest. **If either changes mid-run, the run stops** (amendment item 7). A crashed or unreachable Ollama
  is a transport failure: the runner stops and says to restart it, and the next start retries the same request,
  counting the attempt.

## 7. The truncation check (measured first)

**Step 6 measures, on the laptop, for free:**
- (a) a prompt about twice as long as a small `num_ctx` (1,024): what `prompt_eval_count` and `done_reason` say, and
  whether anything errors;
- (b) the same normal prompt twice in a row: whether the second reports fewer `prompt_eval_count` tokens, and
  whether `prompt_eval_cached_count` exists on 0.40.17;
- (c) the prompt's length in the publisher's own tokenizer, if the file is small enough to pin (amendment item 5),
  against Ollama's count for the same prompt.

The record goes to `evidence/phase-1/ollama-truncation.md`.

**The rule is then chosen from what was seen,** in this order of preference:
1. Ollama's own count, cached part included, equals the reference count from the pinned tokenizer.
2. If no tokenizer can be pinned cheaply: the prompt's total, cached part included, is below `num_ctx` minus the
   reply's room. Ollama cuts a prompt to fit, so a prompt that filled the window is treated as cut.

The check runs on every Ollama call. A failure is recorded and stops the run (Phase 3 finding 6 treats it as an
instrument fault). The test is the oversized prompt from (a), refused by the check. **A check that cries wolf on
measurement (b) is wrong by construction,** which is why (b) is measured before the rule is written.

**As built, 2026-12-07 (his rule; Sonnet built it).** The premise of the second rule, "Ollama cuts a prompt to fit",
**did not hold on Ollama 0.40.17**: it refuses an over-long prompt with HTTP 400 and cuts nothing, and a reply that runs
out of window ends at the window with `done_reason: "length"` (`evidence/phase-1/ollama-truncation.md`). What was built
instead: (1) `ollama_body` sends `"truncate": false` at the top level (it does nothing inside `options`), so the 400 is
asked for, and the 400 is an attempt record and `RequestRejected` with no reply record: that is the check for an
over-long prompt, and its test is a fake Ollama answering (a2)'s 400 with its real error text; (2) after every Ollama reply is saved,
`prompt_eval_count + eval_count >= num_ctx` stops the run as an instrument fault (`WindowFilled`), and a reply missing
either count stops it too (`WindowUnknown`); there is no cache arithmetic, since `prompt_eval_count` includes the cached
part, and the check passes measurement (b); (3) `num_ctx` below 2,048 is refused in the settings, one constant
(`FLOOR_CTX`, in `run/records.py`). The first rule, the reference count, waits for Phase 2's pinned tokenizer.

## 8. The parser

`planning/07` §6.1 exactly, in `instrument/parser.py`, reading a saved record, never a live reply:
- ~~**The JSON object whose keys are exactly that call's criterion numbers is taken, the last one if there are
  several.**~~ *Corrected 2026-12-07 (his decision, before step 3): "exactly" made 07's "missing" kind impossible,
  since a reply that skipped one criterion would have been unparseable, wrong on every criterion.* **A candidate is
  any JSON object whose keys are a non-empty subset of the call's criterion numbers** (when the call has no
  criteria, only `{}`). A key outside the set (for example a 1-indexed numbering) disqualifies the object. **Of the
  candidates not nested inside another candidate, the one that starts last is taken.** A criterion number absent from
  it is "missing". Each candidate is found by `json.JSONDecoder.raw_decode` at each `{`. Nothing else is repaired.
- **Labels are normalized** (lower-case, outer spaces trimmed, inner spaces collapsed) and must belong to the call's
  own set: inclusion's four or exclusion's four.
- **The kinds:**
  - `ok`;
  - `unparseable` (no such object);
  - `missing` (per criterion);
  - `invalid label` (per criterion; another type's label counts as invalid);
  - `cut off` (`stop_reason` `max_tokens` on Anthropic, `done_reason` `length` on Ollama; the whole call);
  - `refused` (`stop_reason` `refusal`; the whole call);
  - `no reply` (the record of a request that never got one).

**Tests,** with `planning/07` §6.4 item 4 among them:
- an example object before the real one;
- a reply cut off mid-object;
- a label from the other type's set;
- a refusal;
- a "no reply" record;
- NIH's own fenced-JSON habit (NIH strips backticks and the word `json`; ours finds the object inside the fence
  instead, with no stripping).

## 9. The runner, its checks, and the commands

`uv run python -m nightingale_coxcomb.run <command>`. **The paid commands are run by him in his own terminal, never
through Claude Code** (no `!` prefix), so the key never passes through this conversation (scope decision 2).

| Command | Paid | What it does |
|---|---|---|
| `pick-pair` | no | Draws the skeleton's pair from the 15,437 TREC 2021 pairs, sorted, with seed **`20261207`**, and writes it to the settings file |
| `measure-ollama` | no | Step 6's three measurements, written to evidence |
| `local --run <id> [--pairs N]` | no | The local backend over the skeleton's pair, or N seeded pairs for the resume test |
| `models-check` | no (needs the key) | `models.retrieve` for the three Claude IDs; the result to evidence |
| `standard --run <id>` | yes | Haiku 5.5, standard API |
| `batch-submit --run <id>` / `batch-collect --run <id>` | yes / no | Haiku 5.5 by Batch |
| `official ...` | — | Always refused in this phase, with the reason |

**Before any paid call** (`spend.py`; `planning/03` §4.1 as `planning/09` F1 decided; scope decisions 3 and 4):
1. **It refuses if `ANTHROPIC_API_KEY` or `ANTHROPIC_AUTH_TOKEN` is set** in its environment. The key is never
   exported (scope decision 2), so either one being set means something is wrong.
2. **The key** is typed into `getpass` and held in memory for this command only.
3. **Input tokens** are counted with the free endpoint, per request.
4. **The expected cost** uses the counted input plus an assumed reply of **4,000 output tokens per call**, stated on
   screen as an assumption (no pilot yet), at the batch or standard price. It is checked against **line 1's room:
   $1.25 less line 1's charges in the ledger.**
5. **The worst case** is counted input × 1.05 + 100 tokens, plus the full `max_tokens`, for every request. It is
   checked against **the computed balance: the last balance reading in the ledger less this project's charges since.**
   **A fresh reading is asked for** (typed from the Console, written to the ledger as a balance row) when the last
   reading is more than **7 days** old, or the worst case is more than **half** the computed balance (scope decision 3).
5a. **The monthly limits** *(added 2026-12-07, his, at step 7: amendment item 7, `planning/03` §4.1 as patched
   2026-12-06; it was missing here)*. The same worst case is checked against two rooms, and the command **refuses**
   (the batch is held) if it passes either:
   - **the workspace's: $19 less this project's Anthropic charges in the ledger dated in the last 31 days.** The ledger
     alone is the source (the workspace holds only this project's key). 31 days, not the calendar month, because when
     the Console's monthly window starts, and in what time zone, is unverified (searched 2026-12-07; the docs say
     only "monthly"): a rolling 31 days covers any month boundary.
   - **the organization's: $20 less his last Console reading of the organization's spend this month, less this
     project's Anthropic charges after that reading in the ledger.** The reading is a new ledger row kind,
     `month_spend` (provider `anthropic`, no line), typed from the Console. It is asked for **together with the
     balance**, by item 5's rule widened: one prompt takes both numbers, and it comes when either reading is more
     than 7 days old, when the organization reading is from an earlier calendar month, or when the worst case is more
     than half of the computed balance or half of the computed organization room. (His other projects' keys spend
     a cent or two between readings, as item 5 assumes.)
   - The two limits are constants in `spend.py`, each with its source. **Raising one** (in the Console, if a batch
     needs it; Phase 3 decision 3) **is a dated edit to its constant**, never a flag. The balance ceiling, not these
     limits, keeps the $30 a hard stop.
6. **Printed:** the requests, the expected cost against the line, the worst case against the balance and against
   both monthly rooms, and the price file's date. Then **`Type yes to spend:`** waits. Anything but `yes` stops it.
7. **After the run,** each charge is computed from the billed `usage` at the recorded price and appended to the ledger
   on **line 1**, one row per command, with the run ID in the note. `make ledger-check` re-reads it.

**Prices** live in `benchmark/prices.toml` (model, standard and Batch input and output per million, the page and the
date read). The runner refuses a file older than 30 days until the prices are re-read.

**The ledger's names** (amendment item 6): line 1 becomes "skeleton and pilot", and line 7 "outside reviews, pre-tag
and pre-launch".

**The official gate** (`gate.py`): an official run needs a lock file whose hashes match the frozen files (amendment
item 3). No lock exists, so it refuses everything with "no lock: `eval-v1` is not tagged (Phase 2.5)". Tests show the
refusal, and that a SIGIR patient ID is refused before any backend is built.

**As built 2026-12-07 (step 7)**, where the build settled something §9 left open or differs from it:
- **The order of a paid command, and what it writes.** Key-variable refusal; settings; prices (stale refused); the
  calls built and `check_calls` (a test patient is refused here, before any prompt); the requests with no reply yet
  are found, and **if none is left the command says so and returns before it asks for a key**; `batch-submit` refuses
  an open Batch here too; `getpass`; the counts; the ledger and the checks; the printout and `yes`; the backend; the
  charge. **The run folder is not created until after the `yes`**, so a refused command writes nothing under
  `benchmark/runs/`.
- **Item 3.** `backends.count_input_tokens` sends `model`, `system`, `messages` and `output_config` to
  `messages.count_tokens` (SDK 2.17.0's own signature; `max_tokens` is not one of its parameters). A body with any
  other key is a `ValueError`, so nothing that could change the count is dropped silently. A failed call, or a count
  that is not a whole number, is `CountFailed` and refuses the command; there is no retry.
- **Items 4 and 5.** The padded input is rounded **up** to whole tokens (`ceil(count x 1.05) + 100`). **Haiku 5.5's
  price rises for a prompt over 100,000 tokens** (the pricing page, "Long context pricing"); `prices.toml` holds the
  tier up to 100,000 (`max_prompt_tokens`), so a request whose padded input could pass it is refused before anything
  is read, and a saved reply billed above it is listed as unreadable (item 7) and never priced at the lower rate.
- **Item 5a.** "The last 31 days" is `date >= today - 31 days`: a charge dated exactly 31 days ago counts and one 32
  days ago does not; a charge dated after today counts too (the rule only errs toward less room). A `month_spend`
  reading from an earlier calendar month gives **no** organization room (it is never used) and prompts. The prompt
  asks for the balance, then the organization's month; each is digits with up to two decimals (a leading `$` is
  allowed), three tries each. Both rows are appended only once both are typed, dated today; the figures are then
  recomputed **from the ledger**; the prompt is asked at most once per command, even if the figures are still thin.
- **Item 6.** The figures are printed **before** any refusal, so a refusal shows its numbers; every failing check is
  named in one refusal, each with how far over it is, and the two monthly refusals say the fix (raise that limit in the
  Console, then a dated edit to its constant). The prompt is `Type yes to spend: `, and the answer is compared with
  `== "yes"` and nothing else (no strip, no case folding). No terminal to type at is a refusal.
- **Item 7.** Cache tokens are priced at the full input price; a `null` or absent cache field is 0 (the SDK writes
  `null` when caching was not asked for), but a missing or non-whole-number `input_tokens` or `output_tokens` is an
  unreadable usage. A "no reply" record costs nothing, and **no row is written when nothing was billed**. The row's
  note is `run <id>; N billed replies, X input and Y output tokens`, plus `; batch <id>` for a Batch. `standard`
  appends in a `finally`. `batch-collect` charges **every collected Batch of the run whose ID no charge row's note
  names**, from that Batch's `succeeded` list, so a collect that was interrupted, or that died after writing its files
  and before the charge, is made good by the next one; an unreadable usage is raised after the readable ones are
  charged.
- **The price file** writes each price as a **string** (read as an exact decimal, never a float), under
  `[models."<id>"]` with `standard` and `batch` tables; the runner also refuses a file dated after today.
- **The gate** refuses a lock file that exists too, since Phase 1 cannot verify one; `benchmark/lock.json` is a
  placeholder path for Phase 2.5 to rename.
- **The settings model** gained an optional `[skeleton]` section (`patient_id`, `nct_id`, `seed`) so the file still
  loads once `pick-pair` has appended it. `pick-pair` appends the section, never redraws, and was not run against the
  real file; step 8 runs it.
- **Exits.** 0 done; 1 a check refused or the run cannot be resumed; 2 `RunStopped` (run it again to resume) or a
  command that could not run; 130 Ctrl-C. A `RequestRejected` says the API refused and that no reply was recorded for
  that request (it is not "nothing was sent": replies saved earlier in the run were kept and charged).
- **Changed at Opus's review, 2026-12-07** (§11a, step 7's review): two more refusals **before `getpass`**, after
  `check_calls`: (1) a **read-only resume check** (`backends.precheck_resume`): if the run folder exists, its
  `run.json` is compared with this setup and every saved reply re-checked, as the sending command does again after the
  `yes`; nothing is written; (2) **a ledger row dated after today is refused** (`spend.refuse_rows_after_today`; also
  in `batch-collect`, and again inside `authorize`), because the charge, dated today, could not be appended after it.
  And **a charge that cannot be written after sending is `ChargeNotRecorded`**, never "nothing was sent": it gives
  the amount and the exact row to add by hand (exit 1, "A PERSON MUST LOOK"). For a Batch the row names the Batch,
  so pasting it and collecting again never charges twice.

## 10. The tests

New tests, all offline, none calling a model or the network:
- the prompt equals NIH's, for every TREC 2021 pair (§4);
- the numbering equals `run_matching.py`'s, for every TREC 2021 note;
- the TREC-only guard (a SIGIR ID refused in the builder and again in the runner);
- request IDs are valid `custom_id`s;
- the request hash is stable;
- write-once (second write refused) and resume (saved IDs skipped);
- `runs-check` catches a modified record (in a temporary git repo);
- the fixers' exclusion is present;
- the parser's cases (§8);
- the spend checks: projection over the cap refused, worst case over the balance refused, a stale or thin balance
  prompting for a reading, anything but `yes` refused, a set `ANTHROPIC_API_KEY` refused;
- the stale price file refused;
- the backends against fakes, including `max_retries=0`, at most 3 transport retries then "no reply", a refusal never
  retried, a model mismatch an error, Batch results matched by `custom_id` in shuffled order, and an Ollama
  version or digest change stopping the run;
- the truncation check on the oversized prompt;
- the ledger's new line names and the appended charge;
- the architecture rules (§3).

## 11. Order of work

| Step | What | Who | Commit |
|---|---|---|---|
| 1 **[done 2026-12-07]** | Dependencies (`uv add anthropic==2.17.0 pydantic==2.14.4 nltk==3.10.4`), `uv.lock`; the architecture test's dated change; the fixers' exclusion and its test; `punkt_tab.zip` in the manifest; `make fetch` | Claude; he runs `make fetch` | C1 |
| 2 **[done 2026-12-07]** | The prompt files, `sentences.py`, `request_builder.py`, the NIH-equality tests, the guard | Claude | C1 |
| 3 **[done 2026-12-07: built by Sonnet, reviewed by Opus]** | `parser.py` and its tests | Claude | C2 |
| 4 **[done 2026-12-07: built by Sonnet, reviewed by Opus]** | `records.py`, `store.py`, `runs-check` in `make check`, the request hash | Claude | C3 |
| 5 **[done 2026-12-07: built by Sonnet, reviewed by Opus]** | `backends.py` against fakes; the Ollama backend live, on one TREC call, free | Claude | C3 |
| 6 **[done 2026-12-07: measured and built by Sonnet; 6b (resume fixes) done; steps 3-6 and 6b reviewed by Opus]** | **`measure-ollama`**, then `truncation.py` from what it shows; its test; the evidence | Claude (free, on the laptop) | C3 |
| 7 **[done 2026-12-07: built by Sonnet; reviewed by Opus, one fix made]** | `prices.toml`, `spend.py`, `gate.py`, `cli.py`, the ledger changes, their tests | Claude | C4 |
| 8 **[done 2026-12-07: run by Opus]** | `pick-pair`; the local skeleton run; **the resume test for real:** 3 seeded pairs (6 calls), interrupted with Ctrl-C after the second reply, started again: no re-send, no overwrite | Claude runs it; he watches the interrupt | C5 |
| 9 **[done 2026-12-07: his, $0.0014, charged $0.01]** | **The first paid call:** `models-check`, then `standard`, both printing their checks; he types the key and `yes` | **him, in his terminal** | C5 |
| 10 **[done 2026-12-07: his, $0.0006, charged $0.01]** | `batch-submit`, then `batch-collect` until it ends (minutes to hours) | **him** | C5 |
| 11 **[done 2026-12-07: Opus]** | Every reply parsed; run summaries to evidence; the ledger checked (`make check`) | Claude | C5 |
| 12 **[done 2026-12-07: Opus; his answers to the check pending]** | The plain-English explanation of local inference, with its short check; `KNOWN-GAPS.md`, `ROADMAP.md`, version `0.1.0`; the DoD audit (§12a) | Claude; he answers the check | C6 |

**The commits are his** (`git commit` is denied to Claude). There are six, `phase 1: ...`, each after `make check`
passes. The first one records Phase 0's last green CI run (`ca390e0`, run `47572454697`) in `KNOWN-GAPS.md`, as that
file asks. The exact files in each commit are listed when it is ready.

### 11a. As built (newest last)

**Steps 1-2, 2026-12-07.** Built as planned, with these differences, each for a reason found while building:
- **Punkt is read from inside the pinned zip; `make fetch` unpacks nothing** (this said it unpacks `english/` into
  `benchmark/inputs/raw/nltk_data/`). nltk 3.10.4 refuses any path outside its own data path (its `pathsec` sandbox),
  so loading from the repo meant either changing nltk's global path or unpacking a copy the manifest's checksum
  would no longer cover. Instead `sentences.py` reads the zip's bytes once, checks them against the manifest, and
  hands the four English model files to nltk's own `PunktDecoder`, in the order nltk's `load_punkt_params` uses.
  The numbering test proves the result equals `run_matching.py`'s loop run with nltk's own `sent_tokenize` (loading
  Punkt the ordinary way from a copy unpacked in a temporary folder) on all 75 TREC 2021 notes.
- **`fetch.read_verified(file_id)`** (standard library, in `fetch.py`): returns an input's bytes only after they match
  the manifest, so the builder parses exactly the bytes it hashed. The manifest gains a third source, `nltk-data`
  (pin `nltk_data_commit`, git blob required), and its twelfth file, `punkt_tab.zip`: git blob `5e5ff613...` read from
  `nltk/nltk_data`'s tree at `4f15a3d`, then the SHA-256 recorded from bytes that matched it.
- **The prompt files were written by running NIH's own three functions** (extracted with `ast`), not retyped. Each
  ends with exactly one newline, which is not part of the prompt (the fixers' convention, so a hook pass can never
  change a byte); the loader checks and strips it. The hash is over each file's name, length and bytes, in a fixed
  order. `matching-v1` is `d5dcd977...`, pinned in its test.
- **Tests that read the pinned inputs are skipped in CI by name, with the reason** (`tests/inputs.py`), as `make check`
  skips `doctor`. CI does not fetch the 46 MB TREC file. Locally they never skip: a missing input fails and names
  `make fetch`.
- **Teeth, shown by hand:** a single changed byte in the builder's trial printing failed the 30,874-comparison test.
  A changed consent sentence failed both the numbering test and the pinned hash. Both files were restored.
- **Found, for step 7:** amendment item 7's **third spend check** (the batch's worst case against the month's room
  under the workspace's $19 and the organization's $20 limits; `planning/03` §4.1 as patched 2026-12-06) is missing
  from §9. It is raised with him at step 7, before any spend code is written.

**Step 3, 2026-12-07 (Sonnet; reviewed by Opus 2026-12-07).** `instrument/parser.py` and `tests/test_parser.py`, built from
`scratch/p1-s3-parser-prompt.md` and §8 as corrected (subset, not exact). Standard library plus the builder's `Kind`
and `KINDS`; no model, network or file read except the two system prompts, which one test reads to check `LABELS`.
The API: `anthropic_view(message)`, `ollama_view(response)` and `NO_REPLY` make a `ReplyView(text, stop)` (an unknown
stop reason raises `UnknownStop`, naming it); `parse(view, kind=, criterion_count=)` returns a `ParsedCall(outcome,
answers)` with one `CriterionAnswer(number, status, label, raw)` per criterion number, in order. Built as the prompt
says, with two small additions: `parse` also raises `ValueError` for a `kind` outside `KINDS` (before the stop is
looked at, so the error does not depend on the reply), and `anthropic_view` and `ollama_view` raise `UnknownStop` for
a missing or null stop reason too, not a `KeyError`. **Mutation checks, by hand, each restored and re-run green:**
(a) taking the first top-level candidate instead of the last failed `test_an_example_object_before_the_real_one_loses`
at `tests/test_parser.py:140` (`assert labels_of(call) == ["included", "not included"]`) and
`test_the_last_of_several_top_level_objects_is_taken` at line 271; (b) deleting the cut-off rule failed
`test_a_max_tokens_stop_with_a_complete_object_is_still_cut_off` at line 179 (`assert call.outcome == "cut off"`)
and five more. A third, not asked for: dropping the nested-candidate filter failed
`test_a_candidate_nested_inside_another_is_dropped_though_it_starts_later`. `make check` exit 0: **302 passed**
(230 before, 72 added; the parser's tests are 72 cases). **Opus's review (2026-12-07) changed three things, all built in
the steps 4-6 session:** the scan now skips any position the decoder cannot take (`ValueError`, which covers
`JSONDecodeError` and Python's 4,300-digit integer limit, and `RecursionError`, which `{"0": ` followed by 100,000 `[`
raises on Python 3.13.14; both crashed `parse` before), and repairs nothing; `ParsedCall` gained a third field,
`candidates` (how many candidates were left after the nested filter; `None` when the stop decided first, `0` when
unparseable), a diagnostic that changes no score, with a test that pins the decided consequence (a full object followed
by a one-criterion fragment takes the fragment); and the unknown-stop test names `model_context_window_exceeded`, so
all four unmapped stop reasons are refused by name (the parser's tests are now 89). `planning/07` §6.1 now carries
the subset rule as a dated patch (Opus's edit).

**Step 4, 2026-12-07 (Sonnet; reviewed by Opus 2026-12-07).** Built as the prompt said, with these differences and choices:
- **`instrument/request_body.py` is not in §3's layout.** The body each backend sends (`anthropic_body`,
  `ollama_body`) and the hash over it (`canonical_bytes`, `body_sha256`) live in `instrument/`, so Phase 2.5's lock
  covers exactly what is sent (Opus's recommendation, which he saw). The serialization is pinned by a digest written
  literally in `tests/test_request_body.py` (`d9e8a551...`, computed with `sha256sum` over the literal bytes, not
  with this code). `anthropic_body` has exactly five keys and refuses an effort other than `medium` or `high`;
  `ollama_body` fixes temperature 0 in code. 17 tests.
- **`run/records.py`** holds the records (`Provenance` with its Anthropic or Ollama sub-model, `RequestRecord`,
  `ReplyRecord`, `AttemptRecord`; all frozen, `extra="forbid"`), `view_of` (raises `ModelMismatch`), `git_state()`,
  and `manifest_inputs()` (the three pinned inputs a request is built from, read from the manifest). **One field
  differs from the prompt:** `Provenance.seconds` is `float | None`, `None` for a Batch result, which has no per-request
  time (the Batch's times are in `batch-<n>.json`). **`git_state()` is taken once at the start of a run and passed
  down,** not asked per reply: from the second reply on, the run's own first file makes the tree "dirty". A reply that
  cannot be encoded as UTF-8 (a lone surrogate) is written with `\u` escapes instead of being lost, and `load` reads it
  back (pydantic's JSON reader refuses an escaped lone surrogate, so `load` falls back to `json.loads`; a truly
  invalid record still fails with the same error). Checked in the installed SDK: `Message.model_dump(mode="json")`
  keeps every field, an unknown extra field, `stop_details` and the full `usage` included.
- **The settings model's home is `run/records.py`** (`Settings`, `AnthropicSettings`, `OllamaSettings`,
  `load_settings`), read from `benchmark/settings/skeleton.toml`, which is dated and names D2. **`num_predict` is new,**
  4,096, as Opus recommended: Ollama's default is unlimited, so a looping model might never end with `"length"`. The
  model refuses `low`, an unknown key, a host that is not an `http(s)` URL, and a `num_predict` that leaves no room for
  a prompt. Step 8's `pick-pair` adds the pair; it is not there.
- **The attempt files:** each failed attempt is `<request_id>.attempt-<n>.json`, write-once, and attempts are counted
  by counting files, so the count survives a restart.
- **`run/store.py`**: `write_once` (exclusive create, `fsync`, `0o444`; a half-written file is removed), `RequestChanged`
  on resume, `saved_replies`, `attempt_count`. 11 tests.
- **`run/runs_check.py`** (not in §3's layout) and a `runs-check` target in `make check`, after `ledger-check`.
  It also takes `--repo`. A repository with no commits passes. 12 tests, in temporary git repositories.
- Tests added: **76** (17 + 36 + 11 + 12). **Mutation checks, by hand, each restored and re-run green:** (a) opening with
  `"wb"` in `write_once` failed `test_a_second_write_is_refused_and_the_bytes_are_unchanged` at `tests/test_store.py:30`
  (`store.write_once(path, b"second\n")`, which raised `PermissionError` and not `AlreadyWritten`: the `0o444` mode
  also stops a rewrite, so the mutation is caught by two layers) and two more; (c) dropping `--no-renames` from
  `runs_check`'s `git log` failed `test_a_record_renamed_fails` at `tests/test_runs_check.py:83`
  (`assert code == runs_check.EXIT_FAILED`, `assert 0 == 1`).

**Step 5, 2026-12-07 (Sonnet; reviewed by Opus 2026-12-07).** `run/backends.py`, the only module that imports `anthropic`:
- **§15's first item is settled:** the API version the SDK sends is `anthropic._constants.ANTHROPIC_API_VERSION`,
  `2026-10-21`. A test pins it and the SDK's `2.17.0`, so an upgrade that changes either fails loudly.
- **Every backend** takes a `Context` (the run folder, the settings, the TREC 2021 patient IDs, the git state, the
  inputs, and the injected `sleep`, `utc`, `clock` and `say`), checks all patient IDs before anything is written and
  each again just before its send, and refuses a repeated request ID. A test shows the second check with a list that
  looks clean the first time it is read. No test calls a method of a real client.
- **Anthropic standard:** `make_client` sets `max_retries=0`. A transport failure is a connection error or timeout, a
  429, or a status of 500 or more; each is an attempt file, then a wait of 5, 20 and 60 seconds, **4 attempts in all**,
  then a "no reply" record, and the run goes on. Any other `APIStatusError` is an attempt file and `RequestRejected`,
  with no reply record; **that includes 408 and 409, which the prompt's rule sends there too and which might be read
  as transport failures; flagged for Opus.** A reply is never retried; a reply from another model is saved, then
  `ModelMismatch` is raised.
- **The Batch file scheme:** `batch-<n>.json` (`BatchRecord`: `n`, the batch ID, the request IDs, the UTC time) and
  `batch-<n>.collected.json` (`CollectedRecord`: the IDs that succeeded, are to be resubmitted, became "no reply", were
  rejected, or were canceled), both write-once. `batch_submit` refuses while any batch lacks its collected file.
  `batch_collect` takes the calls as well (a `RequestRecord` does not hold the prompt's hash, which provenance needs)
  and saves every result, then the collected file, **and only then raises** (`RequestRejected` for an
  `invalid_request_error`, `BatchError` for a canceled result, `ModelMismatch`), so an error never costs a reply
  that was paid for. An unknown, absent or repeated `custom_id` is a `BatchError` before anything is written.
- **Ollama** (standard library `urllib`): identity is the version from `/api/version` and the digest and
  quantization from `/api/tags`' entry for the model (`details.quantization_level`; checked live, one endpoint carries
  both). It is read before the first call and after every call, and compared with the saved replies of a resumed run
  or else the first reading. A transport failure is an attempt file and `RunStopped` ("restart Ollama and run
  again"), no retry in-process; **the fourth failed attempt writes "no reply" and also stops the run.** An identity
  read that fails writes no attempt (no request was attempted). A 4xx is `RequestRejected`. The one test that opens a
  socket talks to a throwaway server on 127.0.0.1 and exists only to exercise `urllib_http`.
- **The live call** (free; `scratch/p1-s5-live.py`, not committed; records in the gitignored `scratch/p1-s5-live/`):
  the first pair's inclusion call, `trec-20211__NCT00002569__inc` (44 criteria, 6,348 characters): outcome `reply`,
  **`done_reason` `stop`, `prompt_eval_count` 1,537, `eval_count` 1,761, 46.5 seconds** (8.9 s of it the model loading).
  `parse` gave outcome `ok`, `candidates` 1, **28 criteria `invalid label` and 16 `missing`**: the 4B stand-in wrote each
  label as a quoted string inside the string (`"\"included\""`) and stopped after criterion 27. That is the stand-in's
  output, read by the rule (nothing is repaired), not a parser fault.
- Tests added: **68** (27 + 17 + 24). **Mutation check (b):** making `is_transport_failure` true for every `APIStatusError`,
  so a `BadRequestError` is retried, failed `test_any_other_http_error_is_a_rejection_not_a_failure_of_the_arm` for 400,
  401, 403, 404 and 413 at `tests/test_backends_anthropic.py:243` (`with pytest.raises(RequestRejected, ...)`); restored.

**Step 6, 2026-12-07 (Sonnet; measured, rule pending).** `run/cli.py` (one command, `measure-ollama`),
`run/__main__.py` and `run/truncation.py` (measuring only; the check arrives after the rule is chosen), with 11 tests.
The evidence is `docs/phases/evidence/phase-1/ollama-truncation.md`. **Built differently from the prompt, because the first
run showed its premise wrong:** Ollama 0.40.17 raised the requested `num_ctx` of 1,024 to 2,048, so the prompt "twice
that" fitted and nothing over-long had been sent. The 1,024 measurement was kept as (a), and (a2) (a prompt twice the
2,048 window) and (a3) (a prompt that fits with a reply that does not) were added, with `/api/ps` read after every call.
What was found: **an over-long prompt is refused with HTTP 400, even with the plain body**; a reply that runs out of window
stops at the window with `done_reason: "length"`; `prompt_eval_count` includes the cached part and
`prompt_eval_cached_count` exists; `truncate` is honoured at the top level (and changes the refusal's text) and not in
`options`; `shift` changed nothing observable; the largest TREC 2021 prompt is 5,760 tokens against 16,384. The
tokenizer measurement (c) is deferred (Phase 2 pins the real model's). The evidence names three candidate rules and
picks none.

**Step 6, the truncation check, 2026-12-07 (Sonnet; reviewed by Opus 2026-12-07).** Built from
`scratch/p1-s6-truncation-rule-prompt.md` after he chose the rule (the §7 paragraph above, and the evidence file's last
section). Built as the message said, with these things chosen or found that the message did not say:
- **A missing or unusable count is `WindowUnknown`, a sibling of `WindowFilled`** (both subclasses of `RunStopped`), not
  the same class: one message says the window was full, the other that it could not be checked. "Unusable" is absent,
  `None`, not an integer (a string, a float, and `True`, which Python counts as an int), or negative. A reply from the
  wrong model raises `ModelMismatch` first, so its counts are never read.
- **`measure-ollama` now measures a body that carries `truncate: false`:** the first row of (a)-(a3) in a new run is the
  same request as the `truncate=false (top level)` row. The evidence file's tables are the earlier run's and are not
  rewritten; the re-run (a2: still a 400; a normal call: 200) is noted under its last section. Its raw numbers are in
  `scratch/ollama-measure-rerun-truncate-false.json`, written with `--out` so the first run's
  `scratch/ollama-measure.json` was not overwritten.
- **A resumed run does not re-check a saved reply** (a finding, **not fixed**, reported to Opus). `run_ollama` skips
  every request ID that has a reply file (`run/backends.py`: `done = store.saved_replies(...)` at line 878 and `if
  call.request_id in done` at line 881), and the window check is inside `_ollama_call`, after the send, so a run that
  stopped on `WindowFilled`, started again, goes past the saved reply and finishes: the reply stays on disk and
  `view_of` reads it as "cut off". Checked with fakes (`prompt_eval_count` 1,783 + `eval_count` 265, `num_ctx` 2,048,
  `done_reason` `length`): the resumed run skipped it with the same settings and with `num_ctx` 16,384, and `parse` gave
  outcome `cut off`. Nothing else prevents it: `RequestChanged` (`run/store.py`, `save_request`) fires only for IDs that
  are sent, so a changed `num_ctx` does not refuse a resume past a saved reply; `_saved_identities` compares the version,
  digest and quantization only; `check_calls` never reads the store. **Fixed in step 6b, below.**
- **408 and 409 are transport failures** (step 5's paragraph above flagged them): `is_transport_failure` copies the
  installed SDK's own retry rule, `_should_retry` in `anthropic/_base_client.py` (the 408 branch at line 1021, the 409
  branch at line 1026), which our `max_retries=0` turns off. 400, 401, 403, 404 and 413 are still rejections.
- **`run/runs_check.py` joined the standard-library-only list** in `tests/test_architecture.py` (a dated note in its
  docstring).
- **`FLOOR_CTX` moved from `run/truncation.py` to `run/records.py`** (one definition, imported by both; its comment
  cites the evidence). `skeleton.toml`'s comment now says the measurement was made and `num_ctx` may not go below 2,048.
- Tests added: **24** (474 to 498): the body 1, the settings 2, 408 and 409 3, the refusal and the window check 18.
  **Mutation checks, by hand, each restored and re-run green:** (a) dropping `truncate` from `ollama_body` failed
  `tests/test_backends_ollama.py:326` (`KeyError: 'truncate'`), `tests/test_request_body.py:170` (the key set) and
  `tests/test_request_body.py:188`; (b) `>=` to `>` in the window check failed the (a3) test at
  `tests/test_backends_ollama.py:430`, the boundary test at `:474` (twice: a sum exactly `num_ctx`, and a prompt that is
  the whole window) and the settings' `num_ctx` test at `:486`, each `DID NOT RAISE WindowFilled`; (c) removing 408 from
  the retried statuses failed the 408 and 409 test at `tests/test_backends_anthropic.py:168` (`assert False`) and the
  408 case of the transport-failure test (a `RequestRejected`).

**C2 and C3 land as one commit (his, 2026-12-07).**

**Step 6b, the resume fixes, 2026-12-07 (Sonnet; reviewed by Opus 2026-12-07 ~12:20 PM: sound, as asked; nine further mutations all caught; two formatter-mangled comments moved above their lines).** Built from `scratch/p1-s6b-resume-fixes-prompt.md`
after Opus found three holes in steps 3-6, each reproduced against the fakes, and he approved fixes (a)-(d). Built as the
message said. Things chosen or found that it did not say:
- **(a) The read-time check.** `NotAnAnswer` is the base; `ModelMismatch`, `WindowFilled` and `WindowUnknown` live in
  `records.py` beside it and **no longer subclass `RunStopped`** (the step 6 entry above says they did). `_count` and the
  window check moved into `records.check_reply`; `backends._check_model` and `_check_window` are gone. Nothing is
  re-exported from `backends`: the tests import the exceptions from `records`. The messages keep the request ID, both
  counts, `num_ctx`, "the fix is the settings, not the arm", and now say the run cannot be resumed.
- **(b) The re-check** runs in `run_anthropic_standard`, `batch_submit` and `run_ollama` (`_recheck_saved`), right after
  the pin, and lets `check_reply`'s own exception through: its message already names the request ID and says the run
  cannot be resumed past it, so nothing wraps it. In `batch_submit` the order is pin, re-check, open-batch check.
- **(c) The pin.** `RunRecord` and `run_differences` are in `records.py`; `store.pin_run` and `RunSetupChanged` are in
  `store.py`; `_pin_run` in `backends.py` is called right after `check_calls` by all four commands. `settings` is a
  union of the two settings models, checked against the backend. **Calls carrying two prompt hashes (or versions), or
  none, are a `ValueError`, not `RunSetupChanged`** (nothing changed; it is the call list that is wrong), raised before
  anything is written. **A changed existing test:** `test_an_unreachable_server_stops_before_any_request_is_written` used
  to assert an empty folder; the pin comes before the identity read as asked, so it now asserts the folder holds
  `run.json` and nothing else (no request, reply or attempt file).
- **(d) `batch_id` on `AttemptRecord`**, required, no default; `store.attempts` reads one request's attempts in order of
  `n`. `batch_collect` checks, per request: a reply file already there is counted (`succeeded`, or `no_reply` for a "no
  reply" record) and written no more, and a non-answer among them (model or window) is still the one raised at the end;
  an attempt already saved with this Batch's ID is not written again, and the request is classified with the count as it
  stands. `_attempt_record` (standard, Ollama) sets `batch_id=None`; the Batch loop builds its own attempt record.
- **Tests added: 74** (498 to 572): (a) the read-time check 22 (`test_records.py`, with a helper in `tests/runs.py`); (b)
  the refused resumes 7; (c) the pin 34 (24 in the new `tests/test_run_resume.py`, 7 on the run record, 3 on `pin_run`);
  (d) the interrupted collect 11 (8 in `test_backends_batch.py`, 2 on `batch_id`, 1 on `store.attempts`). Interrupts are a
  `KeyboardInterrupt` raised right after a store write lands.
- **Mutation checks, by hand, each restored and re-run green:** (1) `view_of` no longer calling `check_reply` failed 20
  tests: the three backends' model-mismatch tests, the `view_of` model and window tests, the boundary, unreadable-count
  and absent-count cases in `test_records.py`; (2) `run_differences` ignoring `settings` failed 13: all eleven
  changed-setting resumes (Ollama 5, standard 3, Batch 3), the `run_differences` test and the `pin_run` test (the
  backend-change tests still passed, as `backend` is still compared); (3) the collect loop no longer skipping an attempt
  with this `batch_id` failed 4: the errored and expired interruptions, the fourth-attempt interruption and the
  `invalid_request_error` interruption; (4) removing `_recheck_saved` from `run_ollama` failed 3: the window, missing-count
  and model-mismatch resumes by Ollama.
- **Noticed, not changed:** (i) **a run that holds a non-answer cannot be resumed, by design, so a `ModelMismatch` on a
  paid Batch run strands the replies already paid for** (a new run ID would send them again); the rule is as approved,
  but Phase 2.5's official runs should decide what an official run does about it. (ii) The re-check reads every saved
  reply file at every start; at 6 calls that is nothing, at the official runs' scale it is a few seconds per start.
  (iii) `batch_collect` run first in an empty folder writes `run.json` (a Batch run) and then says "no open batch". (iv) A
  folder from before 6b has no `run.json`; the next start pins whatever setup it is then run with, unchecked against the
  replies already there (no record exists on disk yet, so it costs nothing now).

**Step 7, 2026-12-07 (Sonnet; reviewed by Opus, the next entry).** Built from `scratch/p1-s7-spend-gate-cli-prompt.md`: `benchmark/prices.toml`,
`run/prices.py`, `run/spend.py`, `run/gate.py`, the rest of `run/cli.py`, the ledger changes, and their tests. §9's "as
built 2026-12-07 (step 7)" block records what the build settled. Also changed: `backends.py` (`count_input_tokens`,
`retrieve_models`, `Client`, `CountFailed`, `ModelsCheckFailed`, and `open_batches` made public, so the CLI can refuse an
open Batch before it asks for a key), `records.py` (`Settings.skeleton`, optional) and `tests/fake_backends.py` (the
fake client answers `count_tokens` and `models.retrieve`; every existing fake is unchanged). `instrument/` was not touched.
- **Haiku 5.5's prices, read live 2026-12-07 from https://platform.claude.com/docs/en/about-claude/pricing:** standard
  **$0.10 / $0.50** per million input / output for prompts up to 100,000 tokens (**$0.50 / $2.50** above); Batch (the
  page: "a 50 percent discount on both input and output tokens") **$0.05 / $0.25** up to 100,000 (**$0.25 / $1.25**
  above). The same as §2's 2026-12-06 row. Only the lower tier is recorded; the higher one is refused, not priced.
- **`count_tokens`' parameters in the installed SDK 2.17.0:** `messages`, `model`, `cache_control`, `output_config`,
  `output_format`, `speed`, `system`, `thinking`, `tool_choice`, `tools`, `user_profile_id`, `workspace_id` (and the
  `extra_*` and `timeout` arguments), returning `MessageTokensCount(input_tokens: int)`. **`max_tokens` is not a
  parameter.** We send `model`, `system`, `messages` and `output_config`. `output_config` (the effort) is in the
  signature, so it is sent, to keep the count as near a real call's as the endpoint allows; whether the endpoint accepts
  it for Haiku 5.5 is **not verified** (no call was made): if it does not, the command refuses on the count before any
  spend, and the first paid run shows it. A test reads the signature (no call) and pins it.
- **Things chosen that the message did not say:** the figures print before a refusal; every failing check is named in
  one refusal; the padded input rounds up to whole tokens; the 31-day window includes the day exactly 31 ago and any
  future-dated charge; a `month_spend` reading from an earlier month yields no organization room; typed amounts take up
  to two decimals, three tries; the prompt is asked at most once per command; the run folder is created only after the
  `yes`; a command with nothing left to send returns before it asks for a key; the gate also refuses an existing lock
  file; `null` cache fields count as 0 while a missing `input_tokens` or `output_tokens` is unreadable; a usage whose
  input passes the price tier is unreadable; no ledger row for a command that billed nothing; `batch-collect` charges
  every collected-but-uncharged Batch of the run (not only the one it collected); the duplicate check looks at **charge**
  rows only, and matches a whole Batch ID, so a reading row that mentions an ID, or `msgbatch_1` beside `msgbatch_10`, is
  never mistaken for a charge; `models-check` writes all three results or none and will not overwrite its file; exit 130
  for Ctrl-C; `ledger._append` parses the new text in memory before it writes, then the file again after.
- **Tests added: 290** (572 to 862): `test_prices.py` 34; `test_spend.py` 111 (the key variables, the arithmetic, the
  rooms and the 31-day window, every refusal, the fresh-reading rule and its boundaries, the `yes` forms, the charge);
  `test_cli.py` 102 (the order, every refusal with the fake client seeing no `create`, Batch or paid call and the run
  folder untouched, a resume, the charge after Ctrl-C and after a stopping error, a Batch collected twice, an interrupted
  collect, the key never on the screen or in any file, the three kinds of stop, `official`, `local`, the seeded draw,
  `pick-pair`, `models-check`; one test reads the pinned inputs and is skipped in CI by name); `test_count_tokens.py` 20
  (the count, the SDK's signature, `models.retrieve`, the gate); `test_ledger.py` 23 (the new names, `month_spend`, the
  appends). An autouse fixture in `test_cli.py` fails any test that changes the real ledger or the real `benchmark/runs/`.
- **Mutation checks, by hand, each restored and re-run green:** (1) the workspace room ignoring charges failed 8 tests (the
  workspace-room refusal through both CLI commands, the 31-day, today and provider-only room tests, the authorize-window
  test, the workspace refusal and the all-checks refusal); (2) the fresh-reading rule ignoring the organization room failed 1,
  `test_a_thin_organization_room_alone_asks_for_a_reading`; (3) `yes` compared after `.strip().lower()` failed 9 (`YES` and
  `"yes "` through both commands, and `YES`, `Yes`, `"yes "`, `" yes"`, `"yes\n"` in `test_spend.py`); (4) the Batch
  charge's duplicate check removed failed 4 (a Batch collected twice, an ID already in the ledger, `msgbatch_1` beside
  `msgbatch_10`, and an unreadable usage re-raised without a second charge); (5) the `finally` around the standard charge
  removed failed 5 (Ctrl-C, a stopping error, the cannot-be-resumed exit, Ctrl-C's exit 130, and an unreadable usage after a stop).
- **Real wiring, run by hand, free:** `official --arm x` refused with the reason (exit 1); `standard --run smoke-test`
  refused for want of a `[skeleton]` pair before any prompt (exit 1); nothing under `benchmark/runs/` and no change to the
  ledger. The real seeded draw over the 15,437 sorted pairs (seed 20261207) gives **`trec-20212`, `NCT02917525`** as the
  skeleton's pair (not written: step 8 runs `pick-pair`), pinned by a test that reads the inputs.
- **Noticed, not changed:** (i) `count_tokens` is rate-limited and has no retry, so a 429 refuses the whole command (fail
  closed); Phase 3's 630 counts per arm will want a retry with back-off. (ii) A request in flight when Ctrl-C lands may be
  billed with no reply saved, and then it is in no charge; the ledger under-counts by at most one call until the next
  balance reading, which the fresh-reading rule asks for. (iii) The paid commands rebuild the skeleton's calls from the
  settings, so `batch-collect` can only collect a run of that pair; Phase 2.5 and 3 need a calls source per run.
  (iv) `tests/test_truncation.py::test_an_unknown_command_is_refused` still passes (`standard` without `--run` is a usage
  error, exit 2) but its name is now a little off; left alone. (v) `models-check` saves each model's whole `ModelInfo`,
  capabilities included. (vi) The "last 31 days" wording in §9 5a ("in the last 31 days", and "counting today") can be
  read two ways; the build counts the day exactly 31 ago, the more cautious reading, as the prompt's own test spec says.
  (vii) **A helper script I wrote to rewrap over-long docstring lines corrupted `spend.py` and `cli.py`; I deleted both and
  rewrote them from my own source, and ran every test and every mutation check after, so the figures above are for the
  rewritten files.** I also ran `git stash` and `git stash pop` once by mistake while counting tests; the stash list is empty
  and every file, yours and Opus's included, is as it was.

**Step 7's review, 2026-12-07 ~2:30 PM (Opus).** Sound as built, with **one real bug, fixed**. `make check` 872
passed (was 862).
- **Checked:** Haiku 5.5's prices against the live pricing page (Opus's own fetch, the same URL): $0.10 / $0.50
  standard and $0.05 / $0.25 Batch per million, for prompts up to 100,000 tokens, as `prices.toml` holds; the higher
  tier above 100,000 is real and only Haiku 5.5 carries it. `count_tokens`' parameters against the installed SDK
  2.17.0: as reported. The `git stash` slip: the stash list is empty, and the uncommitted `KNOWN-GAPS.md` START HERE
  (12:45 PM) and `planning/03` §4.1 patch are intact. The order of a paid command, as §9 says. Because `spend.py`
  and `cli.py` were rewritten mid-step, Opus ran six mutations of its own beyond Sonnet's five (the Batch duplicate
  check, the last-month reading reason, the workspace refusal, the line-1 refusal, the charge's price-tier check,
  rounding down instead of up): every one caught, files restored byte for byte.
- **The bug (reproduced against the fakes):** a ledger row dated after today, one typo, passed every check before
  sending; both requests went out and were saved; the charge's append was then refused for date order, and the
  command said **"REFUSED: ... Nothing was sent."** Running it again would not charge them, since the replies were
  saved. Any ledger failure after sending (a hand edit in another terminal) said the same. **Fixed:** (1)
  `spend.refuse_rows_after_today`, called before `getpass` in `_plan` and `batch-collect`, and in `authorize`; (2)
  `spend.ChargeNotRecorded`, raised by `record_charge` when the ledger cannot be read or appended to while billed
  replies wait to be charged, carrying the amount and the exact CSV row to paste (`ledger.format_row`, made public);
  the CLI prints it first, as "A PERSON MUST LOOK: THE CHARGE IS NOT IN THE LEDGER". Sonnet's
  `test_a_ledger_whose_last_row_is_after_today_cannot_take_a_reading` became a stricter test (refused before any
  prompt, nothing appended).
- **A smaller fix with it:** a run that cannot be resumed (a saved non-answer, a changed setup) used to be refused
  only after the key, the counts and the `yes` (6b's re-check runs inside the sending command). Now
  `backends.precheck_resume` checks both read-only before `getpass`; the sending command still checks again.
- **Tests added: 10 net** (`test_cli.py` 9, `test_spend.py` 1): the future row refused before the key prompt for
  `standard`, `batch-submit` and `batch-collect`; a charge that cannot be appended, for a future row and for a
  malformed row, saying so with a row that parses as the right charge, and never "Nothing was sent"; a Batch's row
  pasted by hand and then collected again, charged once; a non-answer and a changed setup refused before the key on
  resume; a fresh run's pre-check writes nothing. **Mutations:** each fix turned off in turn failed its own tests
  (the pre-check 2, the CLI's future-row checks 3, the `ChargeNotRecorded` wrap 3).
- **Accepted as built:** the 31-day window counts the day exactly 31 ago (the cautious reading, and Opus's own test
  spec); Sonnet's noticed (i)-(vi), all fine for Phase 1.
- **Carried to Phase 2.5 (KNOWN-GAPS):** an uncollected Batch in **another** run is in no room: `open_batches` looks
  in one run folder, and a Batch's charge reaches the ledger only at collect. Cents in Phase 1; at Phase 3's scale
  the checks must count every uncollected Batch's worst case, or refuse a submit while any run has one open.

**Step 8, 2026-12-07 ~3:05 PM (Opus).** Run as the table says; the log is
`docs/phases/evidence/phase-1/local-skeleton-and-resume.md`. Free; no key.
- **`pick-pair`** drew `trec-20212` / `NCT02917525` (as step 7's pinned test said) and appended `[skeleton]` to the
  settings file; the file's header comment, which said the pair was not there yet, was corrected (no setting changed).
- **The local skeleton run** (`skeleton-local`): 2 calls, 35 seconds.
- **The resume test**, at the second attempt (`resume-test-2`): Ctrl-C (SIGINT) after the second reply; exit 130, the
  in-flight call's request saved with no reply; started again: 2 skipped, 4 sent, and every file the interrupt left
  byte-identical. **The first attempt (`resume-test`) never received the signal**: Claude's script launched it with a
  plain `&`, which in a non-interactive shell starts the job with SIGINT ignored. Kept as a complete uninterrupted
  run; its replies match the resumed run's byte for byte.
- **Changed:** the Ctrl-C message no longer says a cost "was recorded in the ledger" without qualification (a local
  run is free): "a paid command also recorded what they cost in the ledger; a local run is free".
- **Two findings, recorded, not acted on** (the evidence file, KNOWN-GAPS): the stand-in model wrote malformed JSON for
  the skeleton's inclusion call (unparseable, correctly); and **a call with no criteria is sent**, 1,278 of the 30,874
  TREC 2021 calls (4.1%): his decision before the lock whether to skip or count them apart.
- **Tests changed by the pair's arrival, none loosened:** the CLI rig cut the real file's `[skeleton]` section off
  before adding each test's own (two would not parse: 76 tests failed until it did);
  `test_the_real_settings_file_has_no_pair_until_step_8_runs_pick_pair` became
  `test_the_real_settings_file_holds_the_pair_step_8_drew`; `test_the_committed_skeleton_settings_are_read` compares
  the fakes' copy without the pair and checks the pair apart. `make check` 872 passed.

**Steps 9 and 10, 2026-12-07 ~4:28-4:42 PM (his, in his own terminal; checked by Opus).** The screens, the replies and
the reconciliation are in `docs/phases/evidence/phase-1/first-paid-call.md`.
- **`models-check`:** all three Claude IDs resolve, `active` (`models-check.json`).
- **`standard --run skeleton-standard`:** the fresh-reading prompt came (no `month_spend` reading yet) and took $10.85
  and $0.04; every figure printed; `yes`; 2 replies, both parsed; **$0.0013613 exact, charged $0.01**.
- **`batch-submit` / `batch-collect --run skeleton-batch`:** the rooms carried the first charge; the first collect, while
  `in_progress`, wrote nothing; the second collected both and charged once; **$0.0006314 exact, charged $0.01**.
- **Found:** the Console says the organization's $20 limit **"resets Jan 1"**: its month is the calendar month (item 5a
  had that unverified; the time of day is still unread, and the 31-day window for the workspace stays, the cautious
  reading). **The same request gave one different label by Batch than by the standard API** (exclusion criterion 7),
  13 of 14 the same: Claude is sent no temperature and is not deterministic run to run, as the local model was.
  `git_clean: false` in the provenance of both runs: the only change in the tree was the untracked `models-check.json`.
- Line 1 now $0.02 of $1.25; the total $0.99 of $30. **DoD 1 and 3 are met in substance; step 11 writes the parse
  summary.**
- **Tests that pinned the real ledger's contents** (three, in `test_ledger.py`) failed once real spend was added:
  the real-ledger test now reads its total rather than pinning $0.97, and the append tests copy the real file's first
  three lines (header and Phase 0's rows, which an append-only ledger never changes). `make check` 872 passed.

**Steps 11 and 12, 2026-12-07 ~4:47-4:56 PM (Opus).**
- **Step 11:** all 18 saved replies, five runs, parsed from the records (`evidence/phase-1/parse-summary.md`): the four
  Claude calls `ok`, 14 of 14 criteria each time; the local model 9 `ok` and 5 unparseable, from the two causes step
  8 recorded; nothing cut off, refused, missing or off its label set. Every provenance field the scope doc's Delivers
  4 names is present; a Batch record has no `seconds` and no request-ID header, which a Batch result does not carry
  per request. `make ledger-check`: line 1 $0.02 of $1.25.
- **Step 12:** `docs/local-inference-explained.md`, with a four-question check for him; every number in it measured on
  the laptop in Phase 1, or taken from llama.cpp's own documentation (`Q4_K_M`, read through Context7), and the
  model's placement read from `/api/ps` (3.55 GB, all in the RTX 4050's memory). Version **`0.1.0`** in
  `pyproject.toml`, `__init__.py` and `uv.lock` (`uv lock --offline`, one line). `ROADMAP.md` and `KNOWN-GAPS.md`.
- **For the audit, the truncation check was run once for real** (DoD 5; it had been shown against fakes, and Ollama's
  own behaviour measured live): a 2,899-token prompt at `num_ctx` 2,048 refused with HTTP 400 and no reply; a reply
  that filled the window saved, then stopped as `WindowFilled` (`evidence/phase-1/local-skeleton-and-resume.md`,
  last section). Free, local, in the scratchpad. With it, the "refused by the API" message no longer says a local
  run's replies were "charged".

## 12. Definition of done, and the proof of each

| # | Scope doc item | Proof |
|---|---|---|
| 1 | One TREC 2021 pair through each backend, saved before parsing, with full provenance, parsed | the three replies' files under `benchmark/runs/dev/`; the parse summary in evidence |
| 2 | Write-once and resume, by tests and once for real; `make check` fails on a changed record | the tests (§10); step 8's run log in evidence; `runs-check`'s test |
| 3 | Both spend checks, both ways; the first paid call printed and waited; charges on line 1 | the tests; step 9's screen, which he pastes into evidence with no key; the ledger rows |
| 4 | A SIGIR ID refused before any backend; an official run refused with the reason | the tests |
| 5 | Ollama's over-long behaviour measured and recorded; the check fails an oversized prompt | `evidence/phase-1/ollama-truncation.md`; the test; once for real in step 6 |
| 6 | The parser's tests pass, §6.4 item 4 and "refused" included | the tests |
| 7 | `make check` and CI green; root under its cap; the key nowhere | CI's run on the last commit; `make keys` |
| 8 | Under $0.05, by the ledger | `make ledger-check` |
| 9 | The plain-English explanation of local inference exists | `docs/local-inference-explained.md` |

### 12a. The audit, 2026-12-07: all nine met

| DoD | Verdict | Evidence |
|---|---|---|
| 1 | **met** | One TREC 2021 pair (`trec-20212` / `NCT02917525`, drawn by seed 20261207) through Haiku 5.5 standard (`skeleton-standard`), Haiku 5.5 Batch (`skeleton-batch`) and `qwen3.5:4b` (`skeleton-local`), every reply saved raw before parsing, with every provenance field of the scope doc's Delivers 4, and parsed: `evidence/phase-1/parse-summary.md`. The local inclusion reply is unparseable (the model's malformed JSON): parsed, and recorded as what it is |
| 2 | **met** | The tests (`test_store.py`, `test_run_resume.py`, `test_cli.py`); **once for real**, step 8's `resume-test-2`: Ctrl-C after the second reply, then 2 skipped, 4 sent, every earlier file byte-identical (`evidence/phase-1/local-skeleton-and-resume.md`); `runs-check` fails a changed, deleted or renamed committed record (`test_runs_check.py`), and reads 31 committed records unchanged |
| 3 | **met** | Tests: line 1's room, the balance, the workspace's and the organization's rooms each refused (`test_spend.py`), a stale or absent reading prompting (`test_a_fresh_reading_is_asked_for_when`); the first paid call printed every figure and waited for his typed `yes` (`evidence/phase-1/first-paid-call.md`, his screens); two charges on line 1, reconciled with the billed tokens |
| 4 | **met** | A SIGIR patient refused before the key prompt, a client or a backend (`test_cli.py`: `test_a_test_patient_is_refused_before_the_key_prompt_the_client_or_a_backend`, `test_every_paid_command_refuses_a_test_patient_before_getpass`, the local command too; the builder's own refusals in `test_request_builder.py`); `official` refused with the reason (`test_count_tokens.py::test_the_official_gate_refuses_with_the_reason`, `test_cli.py`), and by hand in step 7 |
| 5 | **met** | Measured on Ollama 0.40.17 (`evidence/phase-1/ollama-truncation.md`); the tests (`test_backends_ollama.py`, `test_records.py`, `test_run_resume.py`); **once for real at this audit**: an over-long prompt refused (HTTP 400, no reply) and a window-filled reply stopped as `WindowFilled` (`local-skeleton-and-resume.md`, last section) |
| 6 | **met** | `test_parser.py`, `planning/07` §6.4 item 4's section and the refused kind included; `make check` 872 passed |
| 7 | **met locally; CI to be read on his closing commit** | `make check` exit 0, 872 passed; the root **14 of 16**; `make keys` clean over 131 tracked files and 255 in the history; no key prefix in any run folder. Every Phase 1 commit so far green in CI, the last `47920421152` |
| 8 | **met** | `make ledger-check`: line 1 **$0.02**, under $0.05; exact cost $0.0019927 |
| 9 | **met** | `docs/local-inference-explained.md`; his answers to its check pending (Phase 0's DoD 7 recorded them the same way) |

**Departures from this doc, each recorded where it happened (§11a):** step 6's measurement overturned §7's premise
(Ollama refuses rather than cuts), so the check was chosen from what it showed, his decision; **step 6b**, the resume
fixes, added after Opus's review of 3-6; **item 5a**, the third spend check and the `month_spend` row, added at step 7
by his decision, with `planning/03` patched; at step 7's review, the future-dated-row refusal, `ChargeNotRecorded`
and the read-only resume check before the key; at step 8, the first resume attempt that never received its signal,
kept as an uninterrupted run; the commits (steps 3-6 as one, 6b on its own, step 8 on its own, steps 9-12 together).
**Spent by Phase 1: $0.02 by the ledger, $0.0020 exact.**

## 13. Deliberately not in this phase

Everything in the scope doc's "Explicitly not in this phase", and also:
- **Sonnet 5.5 or Opus 5.5 calls** (the Models API check reads their IDs, for free);
- **any test patient** (the builder can number test notes from the label file's numbering only when Phase 2 opens it);
- **the publisher's weights and the export path** (Phase 2; `qwen3.5:4b` from Ollama's library is the stand-in, and
  its provenance says so).

## 14. Decisions for him

Recommendations are Claude's; each decision is his. **All three DECIDED 2026-12-07 (his): (a), as recommended.**

- **D1. The SDK and the API version.**
  - (a) **Recommended: `anthropic` 2.17.0, on API version `2026-10-21`,** the SDK's default. This is a new project
    with no code on the old version, and `planning/07` §5 never sends the sampling settings the new version refuses.
    Pinned exactly; an upgrade is a dated change.
  - (b) The newest 1.x on `2023-06-01`. *Not recommended:* it starts the project on a version already superseded.
- **D2. The skeleton's settings.**
  - (a) **Recommended: effort `medium`, `max_tokens` 8,000,** on Haiku 5.5. The scope doc's cost note assumed 4,000.
    A medium-effort reply that thinks before writing 10-20 criteria' reasoning may need more, and a cut-off reply
    tests less of the path. The worst case for all four calls is still about $0.02. It is never `low` (his
    preference, `planning/07` §5).
  - (b) Effort `medium`, `max_tokens` 4,000, as the scope doc assumed.
- **D3. Which request bodies are saved.**
  - (a) **Recommended: every request's body,** development and official alike, beside its reply. One rule, a few
    kilobytes each, and the skeleton tests the path the official runs will use (amendment item 10 named official runs
    only).
  - (b) Official runs only.

## 15. What is uncertain, named

- **Where SDK 2.17.0 exposes the API version it sends.** Provenance records it. It will be read from the client if
  the SDK exposes it; if not, it is a constant pinned beside the SDK version, with a test that checks the SDK's
  default against it. Settled in step 5.
- **Ollama 0.40.17's behaviour** on an over-long prompt and on a repeated prefix (step 6). The rule in §7 waits on it.
- **Whether the publisher's tokenizer file can be pinned cheaply** for the reference count. If not, §7's second rule
  applies.
- **How long a Batch takes.** Usually under an hour, at most 24. Step 10 waits; it never re-submits a request that is
  still processing.
- **Haiku 5.5's reply length at `medium`** on a TREC call. Step 9 measures it, and the pilot needs it (`planning/03`
  §5).

## Sources checked live 2026-12-06

PyPI's JSON API for `anthropic`, `pydantic` and `nltk`; `nltk/nltk` at tag `v3.10.4` (`nltk/tokenize/__init__.py`); the
GitHub API for `nltk/nltk_data`'s `gh-pages` history of `punkt_tab.zip`; Ollama's API docs through Context7
(`/ollama/ollama`); the local Ollama's `/api/version`, `/api/tags` and `/api/show`; the claude-api reference bundled
with Claude Code (models, effort, refusals, Batches, the 2026-10-21 version); the pinned `TrialGPT.py`,
`run_matching.py` and `retrieved_trials.json`.
