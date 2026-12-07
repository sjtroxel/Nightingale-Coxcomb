# Phase 1 — Walking Skeleton (v0.1)

> **Scope doc.** Written 2026-12-06, before any Phase 1 code, from `planning/05` §1, §2, §3.1, §4.1-§4.3 and §5
> (Phase 1's row), `planning/09` §4 and §10 (Phase 1's checks and assignments), `planning/02` §2.3, §2.4, §2.7 and §3,
> `planning/03` §4, §4.1, §5 and §6, `planning/04` §1.4, §1.5, §4.2 and §4.3, `planning/07` §5, §6 and §7.1, the
> Phase 0 docs, `docs/KNOWN-GAPS.md`'s carried items, and Horizon Compact's Phase 1 and Phase 1.5 scope docs, read
> 2026-12-06. Live checks that day are marked *checked live 2026-12-06*.
> **APPROVED 2026-12-06 (his). CLOSED 2026-12-07**: DoD 1-9 met (the IMPLEMENTATION doc §12a); $0.02 spent. All eight decisions made 2026-12-06 (his): 1, 2 and 4-8 as recommended;
> 3 his own way (a balance reading now and then, not before every run). The planning patches decisions 3-5 need were
> applied the same day (`planning/03` §4 and §4.1, `planning/07` §5, §6.1 and §6.3).
>
> **Split 2026-12-06 (his, decision 1):** `planning/05`'s Phase 1 is now two phases. This doc covers the **run path**
> (TREC replies from all three backends, on disk, parsed, spend-checked). The **scoring and publishing path** (the
> scorer, the 0.873 check, the scorer's own tests, the first page) is **Phase 1.5 `score-and-publish`**,
> `docs/phases/phase-1.5-score-and-publish.md`. Both are done before Phase 2's code starts. The eight decisions were
> made on this doc before the split and are recorded here; decisions 6 and 8 are Phase 1.5's to build. Recorded in
> `planning/05`'s status line and `docs/ROADMAP.md` §3.
>
> **Amended 2026-12-06, after the Phase 2 and 2.5 scope docs (no decision here changes).** What those phases need
> from this one's code, written in now so its build does not have to be redone:
> 1. **The request builder takes a note's numbered sentences as input** and does not number them itself, so Phase 2
>    can give it the label file's numbering for test patients (Phase 2 decision 3) while TREC notes keep nltk's. It
>    records each call's criterion count (Phase 2 finding 9).
> 2. **The instrument lives in its own modules:** the request builder and the parser are kept apart from the run code
>    (backends, Batch polling, retries, storage), so Phase 2.5's lock can hash exactly the instrument (Phase 2.5
>    decision 2).
> 3. **The official gate is built to check a lock file of hashes**, which Phase 2.5 writes, not only a tag's name;
>    until the lock exists it refuses everything (Delivers 8).
> 4. **Provenance also records the git commit, whether the working tree was clean, and, once it exists, the lock's
>    hash** (Delivers 4; Phase 2.5 Delivers 9).
> 5. **The truncation check's reference count** (finding 7): the open model's own tokenizer file, pinned, is weighed
>    first, because Phase 2 counts the context size with it (Phase 2 finding 5).
> 6. **`ledger.py`'s names for lines 1 and 7 both change in this build** ("skeleton and pilot"; "outside reviews,
>    pre-tag and pre-launch", Phase 2 decision 5).
> 7. **From the Phase 3 scope doc (2026-12-06, his):** the runner's spend checks gain **a third check, each batch's
>    worst case against the month's room under the workspace's $19 and the organization's $20 monthly limits** (Phase 3
>    decision 3); a transport failure is retried **at most 3 times**, then recorded as the failure kind **"no reply"**,
>    which the parser's kinds include (Phase 3 decision 4); and the Ollama backend **stops a run if Ollama's version or
>    the model's digest changes mid-run** (Phase 3 Delivers 3).
> 8. **From the Phase 4 scope doc (2026-12-06, his):** the Ollama backend's server address comes from config, never
>    fixed to `localhost`, and provenance records the host, so the same backend calls the teacher on the rented machine
>    (through a tunnel). The training-file builder's two refusals (any SIGIR patient; any record whose provenance does
>    not name the open-weights teacher) rest on provenance fields this phase writes, so the teacher's identity is
>    a provenance field from the start.
> 9. **Found 2026-12-06, writing the Phase 5 scope doc:** the pre-commit fixers (`end-of-file-fixer`,
>    `trailing-whitespace`) have no exclusions, and a hook pass over `docs/planning/` that day stripped a trailing blank
>    line from `planning/08b`, the outside review's raw record (restored the same minute; never committed). **Before the
>    first raw reply is committed, the fixers exclude every write-once record**: the raw replies and snapshots under
>    `benchmark/` and `demo/`, and `docs/planning/08b-*`, so a commit can never rewrite a record's bytes; a test checks
>    the exclusion.
> 10. **From the Phase 6 scope doc (2026-12-06, his, decision 4):** provenance also records **the SHA-256 of each
>     request exactly as sent**, over one canonical serialization of its body (model, settings and messages), and
>     **each official request's body is saved beside its raw reply**, write-once like it. Phase 6's request
>     reconstruction rebuilds a sample of requests from the published inputs and compares them byte for byte; without
>     the body, a mismatch could be detected but not explained. A test proves the hash is stable across runs.
>
> **The first of the eight scope docs** (`planning/05` §5, and Phase 1.5's since the split): Phase 1.5's follows, then
> Phases 2-7, one at a time, then the calendar check, then this phase's IMPLEMENTATION doc, written and approved
> immediately before the build. No Phase 1 code before all of them are approved.

## What this phase is for

The run half of the walking skeleton (`planning/05` §1): **one TREC 2021 patient and one trial, sent through the real
model interface to Haiku 5.5 and to the local model, saved raw with provenance, and parsed by the real parser.** Phase
1.5 then adds the scorer and the public page. Every later phase adds content (prompts, arms, settings), not structure.
If Phase 2 has to add a component to the run path, this phase missed one.

**The test of a good Phase 1** (Horizon Compact's test, carried over): any saved reply can be traced to the exact
prompt file, input bytes, model and settings that produced it; an interrupted run resumes without re-sending or
overwriting anything; no run can spend past its checks or be labeled official; and no test patient can reach a model,
by any path.

**Nothing here is a result.** The skeleton runs a TREC 2021 patient, never a test patient (`planning/05` §2), and
nothing it produces reaches the site.

## What scoping found

1. **The row held two phases' worth of first contact.** `planning/05`'s Phase 1 row covered a Python run path (the
   model interface, three backends, write-once storage, resumable runs, the spend checks, the truncation check, the
   parser) and a scoring and publishing path (a parquet reader, the scorer, the 0.873 check, the scorer's own tests and
   the patient bootstrap in CI, a Vite site in `web/`, Node in CI, the Vercel project). They share almost nothing:
   the page needs the scorer, not the run path. Horizon Compact's Phase 1 split along this same line when it was
   scoped (2026-10-04: run path, then Phase 1.5 `publish-path`), and Phase 0's IMPLEMENTATION doc for a $0,
   standard-library phase ran to 617 lines. Decision 1: split.

2. **The keyless sign-in works, but it can bill this project for Claude Code itself.** *From the claude-api reference
   bundled with Claude Code (cached 2026-11-03) and Claude Code's authentication docs (checked live 2026-12-06):* the
   Python SDK resolves credentials in this order: `ANTHROPIC_API_KEY`, then `ANTHROPIC_AUTH_TOKEN`, then the profile
   `ant auth login` writes. A bare client reads that profile with no key set. The sign-in is bound to one organization
   and one workspace, picked in the browser, so it could stay inside `nightingale-coxcomb` and its $19 monthly limit.
   That answers the question `KNOWN-GAPS.md` carried. But Claude Code's docs name two paths onto his balance:
   - **The profile:** if Claude Code's own `/login` expires, "requests can use that credential instead, billed to
     its organization", and exporting `ANTHROPIC_PROFILE` makes Claude Code prefer the profile at its next launch.
     The profile is also machine-wide: any project's SDK code run without a key would bill this workspace.
   - **An exported key:** Claude Code asks once whether to use an `ANTHROPIC_API_KEY` it finds in the environment,
     remembers the answer, and in non-interactive mode (`-p`) uses it without asking.

   Either way, a session like this one could spend the project's balance. Decision 2.

3. **No API reports the prepaid balance to a regular key.** *From the claude-api reference (cached 2026-11-03):* the
   Usage and Cost Analytics API needs an admin credential, reports cost history with a delay of hours, and does not
   report the balance. That closes `planning/09` §4's "whether the API reports the prepaid balance": **it does not; the
   ledger and his readings from the Console are the source.** The balance is shared with his other projects' keys
   (`planning/09` F6), but those keys are his alone and rarely spend more than a cent or two between readings
   (his, 2026-12-06). Decision 3.

4. **The skeleton's calls had no budget line.** `planning/03` §4 started at line 1, the pilot. The caps already total
   $29.97, so a new line with a cap of its own could take at most the last 3 cents. The skeleton's worst case is under
   a cent (Haiku 5.5, four calls, about 2,500 input tokens and up to 4,000 output tokens each, at the prices in
   finding 8), and line 1 has room: the pilot's worst case is about $1.19 against a $1.25 cap (`planning/03` §5).
   Decision 4.

5. **`07` had no rule for a refusal, and the newer models can quietly answer with another model.** `planning/07`
   §6.1 listed four failure kinds (unparseable, missing, invalid label, cut off). A reply that stops with
   `stop_reason: "refusal"` is none of them. *From the claude-api reference (cached 2026-11-03):* Opus 5.5 and Sonnet
   5.5 accept a server-side `fallbacks` setting that re-answers a refused request on another model, and the reference
   recommends turning it on by default; Haiku 5.5 has none. In this project a fallback would put another model's
   answer under an arm's name. Decision 5.

6. **NIH numbers the patient's sentences with nltk.** `run_matching.py` (read from the pinned commit, 2026-12-06)
   splits each note with nltk's Punkt splitter (`sent_tokenize`), appends the consent sentence, and numbers from 0. So
   the request builder needs nltk and Punkt's data files, pinned and checksummed like every other input. A newer Punkt
   may split some notes differently from NIH's in 2023. For the skeleton's TREC calls the split only has to be
   deterministic and recorded. **Whether the 210 test prompts use the label file's own numbered notes, or a re-split,
   is Phase 2's question**, answered in the alignment review. Carried to the Phase 2 scope doc.

7. **The truncation check has no named reference count.** `planning/04` §1.5 fails a local call if "the prompt tokens
   Ollama reports" differ from "the prompt's own token count", but no doc says where the second number comes from.
   Two things are *unverified* on Ollama 0.40.17: whether it has an endpoint that counts tokens, and whether it reports
   only the newly evaluated tokens when it reuses a cached prompt prefix. If it does, consecutive calls with the same
   system prompt would trip a naive check every time, and a check that cries wolf gets loosened. **So this phase
   measures first, free, on the laptop: an oversized prompt, and the same prompt twice in a row. Then it builds the
   check against what it saw** (`planning/09` §4: Ollama's behaviour on an over-long prompt closes in Phase 1).

8. **The live facts Phase 1 rests on.** *Checked live 2026-12-06* on Anthropic's pricing page: per million tokens,
   input / output, standard and then Batch: **Haiku 5.5 $0.10 / $0.50 and $0.05 / $0.25** (for prompts up to 100,000
   tokens; the largest test prompt is about 2,500); **Sonnet 5.5 $2 / $10 and $1 / $5; Opus 5.5 $4 / $20 and $2 /
   $10.** Every Batch price matches `planning/03` §3, so no line is re-priced. The token-counting endpoint is **free**,
   with a rate limit, but its count is "an estimate" that "might differ by a small amount" from what is billed, so the
   worst-case check adds a margin. *From the claude-api reference (cached 2026-11-03), re-read in the IMPLEMENTATION
   doc:* the default effort differs by model (Haiku 5.5 and Opus 5.5 `medium`, Sonnet 5.5 `high`), so effort is
   always sent explicitly; a non-default `temperature` is refused on Haiku and Sonnet 5.5 and removed on Opus 5.5,
   which `planning/07` §5 already allows for; batches finish within 24 hours and their results are kept 29 days. Batch
   results are saved as soon as they arrive.

## Delivers

In build order (`planning/05` §4.1, `planning/09` §10 row 1).

1. **The prompt as a versioned file:** `benchmark/prompts/matching-v1`, NIH's matching prompt verbatim from
   `TrialGPT.py` at the pinned commit, hashed, never edited in place (`planning/05` §3.1). The consent sentence goes in
   as `run_matching.py` adds it.
2. **The request builder** for TREC 2021 pairs: the patient's note numbered as NIH numbers it (finding 6), the
   trial printed as NIH prints it, one inclusion call and one exclusion call per pair. **It refuses any patient ID not
   in TREC 2021's `queries.jsonl`** (`planning/05` §3.1: "development runs accept TREC patient IDs only"), so a test
   patient cannot be built into a request. nltk and Punkt's data arrive pinned, Punkt's through `make fetch`'s
   manifest.
3. **The model interface and three backends** (`planning/05` §4.1): the Anthropic standard API, the Message Batches
   API, and Ollama. Every request carries an ID, and Batch results are matched by ID, never by order. Effort and
   `max_tokens` are always sent explicitly; `temperature` never is; **no fallback and no forced output format for any
   arm** (decision 5, `planning/07` §5). The Anthropic SDK and `pydantic` arrive with the code that uses them.
4. **Raw replies, write-once, with provenance** (`planning/02` §2.3): the reply's text and the full `usage` object as
   returned, saved before any parsing, never overwritten, committed under `benchmark/` (decision 7). Provenance holds
   the model the request named **and the model the response says answered** (a mismatch is an error, `planning/07`
   §5), the API version, effort, `max_tokens`, the prompt's hash, the input files' hashes, the backend and SDK
   versions, the stop reason, seconds, and the date. For Ollama: its version, the model's digest and quantization, the
   context size, temperature and seed, and load time separately. `make check` fails if a committed reply is ever
   changed.
5. **Resumable runs** (`planning/04` §4.2): a request ID that already has a saved reply is skipped, so an interrupted
   run resumes rather than restarts.
6. **The truncation check** on every Ollama call (finding 7), built after Ollama 0.40.17's behaviour is measured.
   Thinking off and temperature 0 with a fixed seed on the local model (`planning/07` §5).
7. **The parser** by `planning/07` §6.1: the JSON object whose keys are the call's criterion numbers, the last one if
   there are several; labels normalized; every failure counted by kind, **including "refused"** (decision 5). Its tests
   include `planning/07` §6.4 item 4: an example object before the real one, a reply cut off mid-object, and a label
   from the other rule type's set.
8. **The runner and its spend checks** (`planning/03` §4.1 item 2, as decided in `planning/09` F1): before any paid
   call or batch, a projection against the line's remaining cap, and the true worst case (input tokens from the free
   counting endpoint, plus a margin, plus the full `max_tokens` on every request) against the Anthropic balance as
   decision 3 reads it. **It prints the expected cost, the projection against the line's cap and the worst case
   against the balance**, as Horizon Compact's preflight estimate and Musical Mycelium's confirmation prompt did, and
   asks for a typed yes. Before the pilot, the expected cost comes from the counted input tokens and an assumed reply
   length, stated as an assumption; from the pilot on, from measured cost per call. **The key is typed into a hidden
   prompt** and held in memory for that run only (decision 2). After the run the runner appends each charge to the
   ledger, on line 1 (decision 4; `ledger.py`'s name for line 1 changes here), computed from billed usage at the
   recorded price. **The official gate is built now and always closed:** an official run is refused unless the
   `eval-v1` hashes match (`planning/05` §3.1), and in this phase no tag exists, so every official run is refused with
   a message saying why. Prices live in a dated data file, never in code.
9. **The skeleton run:** one TREC 2021 pair, chosen by a recorded seed, through Haiku 5.5 on the standard API, through
   Haiku 5.5 by Batch, and through Ollama's library `qwen3.5:4b` (present on the laptop, `Q4_K_M`, checked
   2026-12-06). The bake-off and the export path are Phase 2's, so the library model is the honest stand-in here, and
   its provenance says so.
10. **The plain-English explanation** (the phase's third layer, `planning/05` §5): **local inference** (what Ollama
    does, what a context window is, what `Q4_K_M` means, and why a prompt can be cut off without an error), with a
    short check, since this is the first time it is built (`CLAUDE.md`, teach by building).

## The rules this phase must not break

- **No test patient reaches any backend.** The request builder refuses any ID outside TREC 2021, and the runner
  checks every request's patient ID again before it sends. Tests prove both.
- **Nothing official runs.** The official gate exists and refuses everything until Phase 2's tag.
- **No paid call without both checks and his typed yes**, and the first paid call is the skeleton's own
  (`planning/03` §4.1).
- **The key never touches a file**, a commit message, the shell history, his shell profile, or Claude's context
  (decision 2).
- **Raw replies are written once** and never overwritten, from the first call (`planning/05` §3.1).
- **No Claude output goes anywhere it could become training data.** Nothing in this phase builds a training file,
  and the replies are stored as run records only (`planning/05` §3.1).
- **No reply reaches the site.** Development replies are committed as records, never written into the site's JSON
  (`planning/05` §4.3).

## Explicitly not in this phase

- **The scorer, the 0.873 check, the scorer's own tests, the interval code, the site, Node in CI and the Vercel
  link.** Phase 1.5.
- **The 210 test prompts, the alignment review, the exclusion list, the missing 4 pairs and the FTP file.** Phase 2.
  The request builder is written so it can build them, and it refuses to until Phase 2 opens it, at the alignment
  review, which may read the test set's labels (`planning/05` §2, last row).
- **The bake-off, the export path, the pilot, and every `TBD-PILOT` and `TBD-BAKEOFF` value.** Phase 2. The
  skeleton's effort and `max_tokens` are its own, chosen for cost, and decide nothing about `planning/07` §5.
- **Sonnet 5.5 and Opus 5.5 calls.** Their first calls are the pilot's. The backend takes the model ID from config, so
  they need no new code. A free check that their IDs exist (the Models API) is allowed.
- **Opening the official gate, the `eval-v1` tag, and hashing the instrument.** Phase 2.
- **The teacher, the GPU account, training files.** Phase 4.
- **ClinicalTrials.gov and the demo.** Phase 5.
- **An admin key or the Usage and Cost API** (finding 3). An admin credential is a far stronger secret than this
  project needs.
- **Any change to Horizon Compact's or Musical Mycelium's repos.**

## Definition of done

1. **One TREC 2021 pair through each backend:** Haiku 5.5 on the standard API, Haiku 5.5 by Batch, and the local
   model. Each reply is on disk before it is parsed, with every provenance field in Delivers 4, and the parser has
   read it.
2. **Write-once and resume:** shown by tests, and once for real: a local run of a few TREC calls interrupted and
   started again re-sends nothing and overwrites nothing. `make check` fails on a changed committed reply, shown by a
   test.
3. **The spend checks work both ways:** tests show a projection over the cap refused and a worst case over the
   balance refused, and a stale balance reading prompting for a fresh one (decision 3). The first paid call printed
   the expected cost and both checks, and waited for his typed yes; its charges are in the ledger, on line 1.
4. **The guards hold:** a SIGIR patient ID is refused before any backend is called, and an official run is refused
   with a message saying why. Shown by tests.
5. **Ollama 0.40.17's behaviour on an over-long prompt is measured and recorded,** and the truncation check fails an
   oversized prompt, shown by a test and once for real.
6. **The parser's tests pass,** `planning/07` §6.4 item 4 and the refused kind included.
7. **`make check` and CI are green,** the root stays under its cap, and the key appears in no file, commit or
   message.
8. **The phase spent under $0.05,** by the ledger.
9. **The plain-English explanation of local inference exists.**

## Prerequisites

- **Phase 0 closed** (2026-12-05), with its final commit `ca390e0` green in CI, run `47572454697` (checked
  2026-12-06). Recorded in the first Phase 1 commit, as `KNOWN-GAPS.md` asks.
- **All the scope docs approved and the calendar check done** (`planning/05` §5).
- **Local, checked 2026-12-06:** Ollama 0.40.17 answering at `localhost:11434` from WSL, with `qwen3.5:4b`
  (`Q4_K_M`), `qwen3:8b` and `qwen3:14b` pulled; WSL shows 7 GB of memory. The pinned inputs are on the laptop
  (`make fetch`).
- **His:** the project's key, in his password manager (Phase 0), typed into the runner's hidden prompt (decision 2).
  A fresh Console balance reading only if the runner asks for one (decision 3); the ledger's 2026-12-05 reading,
  $10.85, is the starting point, and it will be more than 7 days old after 2026-12-12.

## Cost

**Under $0.05, on Haiku 5.5, from line 1** (decision 4). Four calls (one pair, inclusion and exclusion, standard and
Batch), about 2,500 input tokens and at most 4,000 output tokens each: under a cent in the worst case at the prices in
finding 8. The local model, the counting endpoint and the Models API cost nothing.

## Known risks

- **Week 1 holds the scope docs, the calendar check and this phase** (`planning/05` §5.1), and the split added one
  scope doc. Phase 1.5 does not depend on this phase (its own scope doc), so the calendar check can order the two
  either way.
- **A check that cries wolf gets loosened** (finding 7). The truncation check is built against measured behaviour,
  not the docs' assumption.
- **A Batch reply can take up to 24 hours.** The skeleton waits rather than re-submits: re-submitting would be a
  second request for the same ID, and `planning/07` §6.2 retries only transport failures.
- **Punkt drift** (finding 6). The pinned data file and its checksum make the split reproducible. Whether it matches
  NIH's 2023 split matters only for the test set, which is Phase 2's.
- **The thinking share may not be visible.** The pilot needs "how much of the output is thinking" (`planning/03` §5),
  and with thinking's display omitted by default the reply may report only total output tokens. Saving the whole
  `usage` object here lets Phase 2 see what is reported before it plans the pilot.
- **Claude Code and the project's credentials** (finding 2): the risk is a session like this one spending the
  project's balance. Decision 2 closes it.
- **A balance read from the ledger can be stale** (decision 3): another project's spending between readings goes
  unseen. Its size is a cent or two by his account, the workspace's $19 monthly limit is a backstop, and the large
  batches always ask for a fresh reading.

## Decisions for him

Recommendations are Claude's; each decision is his. All eight made 2026-12-06, on this doc before the split. Each keeps
its original framing under *Was:* as the record.

1. **DECIDED 2026-12-06 (his): (a), split.** This doc is Phase 1; the scoring and publishing path is Phase 1.5
   `score-and-publish`. `planning/05`'s status line and `docs/ROADMAP.md` §3 record it. *Was:* **One phase or two.**
   - (a) **Recommended: split.** **Phase 1 `walking-skeleton`** (v0.1: TREC replies through all three backends on
     disk, parsed, spend-checked) and **Phase 1.5 `score-and-publish`** (v0.1.5: the scorer, the 0.873 check, the
     scorer's tests, the page). Both are done before Phase 2's code starts. Each gets an IMPLEMENTATION doc written
     right before it, from what the previous part taught, as Horizon Compact's did.
   - (b) One phase, as `planning/05` has it.
2. **DECIDED 2026-12-06 (his): (a), the key typed in before each paid run.** *Was:* **How the runner gets the key.**
   - (a) **Recommended:** the plan's workspace key, which already exists, **typed into a hidden prompt by the runner
     each time it needs it** (Horizon Compact's hidden prompt, without its environment-variable route), held in memory
     for that run only. **No `ant auth login` for this project**, and the key is never exported in his shell profile,
     so Claude Code can never find it (finding 2). The cost is pasting the key from his password manager once per
     paid run (submitting a batch and collecting it later are two).
   - (b) The key from `ANTHROPIC_API_KEY`, set by hand in one terminal and unset after. Faster, but a Claude Code
     session started from that terminal is offered the key.
   - (c) The keyless `ant auth login`, bound to the `nightingale-coxcomb` workspace. No key at all, but the profile is
     machine-wide, and Claude Code falls back to it when its own login lapses.
3. **DECIDED 2026-12-06 (his): a reading now and then, not before every run.** His reason: his other projects'
   keys are his alone and rarely spend more than a cent or two between readings, so a fresh reading before every
   run buys almost nothing. **As decided:** the runner checks the worst case against **the last balance reading in
   the ledger minus this project's charges since**. It asks him to type a fresh reading from the Console, and writes
   it to the ledger, only when **the last reading is more than 7 days old, or the batch's worst case is more than
   half of that computed balance**. The skeleton and the pilot never trip the second rule; the official Opus batch,
   the one batch that could run the balance out partway, always does. The exact thresholds can be tuned in the
   IMPLEMENTATION doc. `planning/03` §4.1 patched the same day. *Was:* **Where the balance check's balance comes
   from.**
   - (a) *Was recommended:* before each paid run, the runner asks him to type the current balance from the Console
     dashboard, writes it to the ledger as a balance row, and checks the worst case against it.
   - (b) The last ledger reading minus this project's charges since, refused if the reading is more than a set
     number of days old. No typing, but another project's spending in between goes unseen.
4. **DECIDED 2026-12-06 (his): (a), line 1.** `planning/03` §4 patched the same day; `ledger.py`'s name for line 1
   changes in this phase's build, since no code lands before the scope docs are approved. *Was:* **Which budget line
   the skeleton spends from.**
   - (a) **Recommended:** **line 1, renamed "skeleton and pilot"**, cap unchanged at $1.25. The skeleton's worst case
     is under a cent and the pilot's is about $1.19, so both fit, and both are development calls on TREC patients.
   - (b) A new line for the skeleton with a $0.03 cap, the last 3 cents under the $30. It fits, but it uses up the
     only margin the caps have.
5. **DECIDED 2026-12-06 (his): (a).** `planning/07` §5, §6.1 and §6.3 patched the same day. *Was:* **How a refusal
   counts.**
   - (a) **Recommended:** **a refusal is a reply, so it is never retried** (`planning/07` §6.2: content is never
     retried), **and it counts as wrong for every criterion in that call, reported as its own kind, "refused"**,
     beside unparseable, missing, invalid label and cut off. **No arm ever sets a fallback**, and a reply whose
     answering model differs from the one requested is an error, not an answer.
   - (b) Treat a refusal as a transport failure and retry it. *Not recommended:* re-asking until a model answers is
     choosing the answer, which §6.2 forbids.
6. **DECIDED 2026-12-06 (his): (a). Built in Phase 1.5.** *Was:* **How CI gets the label file for the 0.873 check.**
   Phase 0 left this to Phase 1.
   - (a) **Recommended:** CI runs the existing fetch for **that one file only** (176 KB), checks its checksum, and
     caches it, keyed on the manifest, so a Hugging Face outage matters only when the cache is empty. It also runs
     the fetch code in CI for the first time.
   - (b) Commit a small derived file (each row's patient, rule type, consensus label and GPT-4's label, no patient
     text) and check it against the parquet locally. CI needs no network, but it adds a second copy of the answer key
     to keep in step.
7. **DECIDED 2026-12-06 (his): (a), committed.** *Was:* **Whether development replies are committed.**
   - (a) **Recommended: yes**, under `benchmark/`, write-once, as the official replies will be (`planning/07` §13),
     with a check in `make check` that a committed reply is never changed. They are small, they are TREC patients
     (public since 2021), and they are the skeleton's evidence. The pilot's are published anyway (`planning/03` §5).
     They never reach the site's JSON.
   - (b) Gitignored, kept on the laptop only. The public record would then begin at the pilot.
8. **DECIDED 2026-12-06 (his): (a), `noindex` until launch, every sentence his. Built in Phase 1.5.** *Was:* **How the
   first public page is shown.**
   - (a) **Recommended:** **`noindex` until launch**, the reader notice on the page as `planning/04` §3.1 requires
     on every page, `planning/07` §2.1's caveat beside the number, and **every sentence in his words** (`CLAUDE.md`:
     site copy is his). Claude builds the page and its numbers, and drafts nothing a reader would take as his. A
     search engine is the most likely way a worried parent would find a half-built site; `noindex` keeps it out of
     search results until Phase 7 has read every page.
   - (b) Indexed from the first deploy, as Horizon Compact's was. Its subject could not frighten anyone; this one can.

## Left for the IMPLEMENTATION doc

Every package and version (the Anthropic SDK, `pydantic`, nltk), each checked against its live registry; the API
version header to pin; the TREC pair, its seed, and the skeleton's effort and `max_tokens`; the request ID scheme; the
raw-reply file layout and how write-once is enforced on disk and in `make check`; the price file's format and how
stale it may get; the token-count margin; the hidden prompt and the typed yes; the balance thresholds (decision 3);
the truncation check's reference count, chosen after the measurement (finding 7); Punkt's data file and its manifest
entry; the order of his commits, with the exact files in each.
