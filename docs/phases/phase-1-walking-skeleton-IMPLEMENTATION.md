# Phase 1 — Walking Skeleton (v0.1): IMPLEMENTATION

> **Plan, and the as-built record as the build goes.** Written 2026-12-06, immediately before the build, from the
> approved scope doc `phase-1-walking-skeleton.md` (its eight decisions and its amendment block, items 1-10), the
> calendar check (Phase 1 goes first) and `planning/07` §5-§6.2, with every version and outside fact below checked
> live that day. **APPROVED 2026-12-07 (his), D1-D3 all as recommended (§14).** The three versions re-checked on
> PyPI that morning: still the newest. Each step is marked `[done]` with its date when it lands. It may turn out
> wrong; it may not be silently wrong.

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
    then "no reply".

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

## 8. The parser

`planning/07` §6.1 exactly, in `instrument/parser.py`, reading a saved record, never a live reply:
- **The JSON object whose keys are exactly that call's criterion numbers is taken, the last one if there are
  several.** Each candidate is found by `json.JSONDecoder.raw_decode` at each `{`. Nothing else is repaired.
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
6. **Printed:** the requests, the expected cost against the line, the worst case against the balance, and the price
   file's date. Then **`Type yes to spend:`** waits. Anything but `yes` stops it.
7. **After the run,** each charge is computed from the billed `usage` at the recorded price and appended to the ledger
   on **line 1**, one row per command, with the run ID in the note. `make ledger-check` re-reads it.

**Prices** live in `benchmark/prices.toml` (model, standard and Batch input and output per million, the page and the
date read). The runner refuses a file older than 30 days until the prices are re-read.

**The ledger's names** (amendment item 6): line 1 becomes "skeleton and pilot", and line 7 "outside reviews, pre-tag
and pre-launch".

**The official gate** (`gate.py`): an official run needs a lock file whose hashes match the frozen files (amendment
item 3). No lock exists, so it refuses everything with "no lock: `eval-v1` is not tagged (Phase 2.5)". Tests show the
refusal, and that a SIGIR patient ID is refused before any backend is built.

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
| 3 | `parser.py` and its tests | Claude | C2 |
| 4 | `records.py`, `store.py`, `runs-check` in `make check`, the request hash | Claude | C3 |
| 5 | `backends.py` against fakes; the Ollama backend live, on one TREC call, free | Claude | C3 |
| 6 | **`measure-ollama`**, then `truncation.py` from what it shows; its test; the evidence | Claude (free, on the laptop) | C3 |
| 7 | `prices.toml`, `spend.py`, `gate.py`, `cli.py`, the ledger changes, their tests | Claude | C4 |
| 8 | `pick-pair`; the local skeleton run; **the resume test for real:** 3 seeded pairs (6 calls), interrupted with Ctrl-C after the second reply, started again: no re-send, no overwrite | Claude runs it; he watches the interrupt | C5 |
| 9 | **The first paid call:** `models-check`, then `standard`, both printing their checks; he types the key and `yes` | **him, in his terminal** | C5 |
| 10 | `batch-submit`, then `batch-collect` until it ends (minutes to hours) | **him** | C5 |
| 11 | Every reply parsed; run summaries to evidence; the ledger checked (`make check`) | Claude | C5 |
| 12 | The plain-English explanation of local inference, with its short check; `KNOWN-GAPS.md`, `ROADMAP.md`, version `0.1.0`; the DoD audit (§12a) | Claude; he answers the check | C6 |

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

### 12a. The audit (filled in at the close)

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
