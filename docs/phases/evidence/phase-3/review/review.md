# Phase 3 steps 1-2: the second Opus's review (2026-12-15)

Reviewer: a separate Opus session, which did not write the code. Scope: everything `git status` shows as new or
changed for steps 1-2 (no commit). Nothing was sent, no key was used, no tracked or new file was edited. Work
files: `scratch/p3-review-mutate.py` (the mutation harness; it restores every file and asserts the bytes are
back) and this file. The source and test trees were hashed before the harness and compared after it (§4).
No test patient's note, criterion or label was printed. `make check` after the harness: green, 2,798 passed,
web 145 (the same as before).

**Bottom line:** I found no path that sends an official Batch without the gate, the scoring lock, the order
check and the three money checks, and none that puts a TREC call in an official folder or a test call in a dev
one. What should be settled **before `lock-scoring --write` freezes `assemble.py`**: F1 (prices), F2 (his
call, or a log entry), F5, F8, and the `assemble.py` test gaps in §2. F3, F4, F6, F7 and F9 are run code and can
be fixed any time before the first official send.

"Confirmed" means shown by running something; "by reading" means traced in the code and not run.

## 1. Findings, most severe first

### F1. The published cost, and `make check` after the reveal, depend on an unfrozen price file that must be re-read every 30 days (medium-high; by reading)

- **Where:** `assemble.py` `build()` → `read_prices(paths.prices, result_id)` for each Claude arm's cost, and
  `"prices_date_read": date_read` in the extras; `run/prices.py:28` (`MAX_AGE_DAYS = 30`, the runner refuses an
  older file); `benchmark/prices.toml` (`date_read = "2026-12-10"`); the Makefile puts `results-check` inside
  `check`.
- **Failure scenario:** the reveal writes `eval-v1.json` and `eval-v1-extras.json` (write-once) with costs at
  the price file as it stands that day and `prices_date_read` 2026-12-10. Any later paid call (the demo's Sonnet
  builds, lines 5-6, after 2027-01-09) needs the price file re-read, so `date_read` changes. From then on
  `make results-check` rebuilds the extras with the new date (and, if a price moved, a new cost), the bytes
  differ, and **`make check` and CI are red for good**: the results files cannot be rewritten, and the fix
  for the red check would be the opposite of the freeze. The same goes for any price change between the
  Haiku run and the reveal: every arm is priced at the reveal-day file, not "at the Batch price on the run
  date (read live and recorded)" (`07` §8). `record_checks`' Money check has the same dependence (it
  recomputes each charge at the file as of the check day, so a changed price is a false failure there).
- **Fix (suggested):** record the rates actually used at submit (or collect) with each Batch, e.g. copy the
  model's two rates and `date_read` into the Batch record or a write-once `prices-used.json` in the run folder,
  and have the assembly and the Money check read those. Drop `prices_date_read` from the extras or take it
  from that record. This is assembly code, so it has to be settled before `lock-scoring --write`.

### F2. "A reply from another model" is scored "no reply" on first sight, without §6.2's retries, and no deviations-log entry records the rule (medium; by reading)

- **Where:** `assemble.py` `view_of` / `is_other_model` (rule 2); `run/backends.py` `_check_answer` (the run goes
  on); `benchmark/deviations-eval-v1.md` (three entries, none for this).
- **What `07` says:** §5 "Fallbacks": such a reply "is an error, not an answer". §6.2: "Transport failures are
  retried ... an API error ... These are not answers. At most 3 retries ... after that, the call is 'no reply'."
  Read together, an error that is not an answer is retried up to three times before it becomes "no reply". The
  build skips the retries: one wrong-model reply makes the call "no reply" for good.
- **Failure scenario:** a transient server-side routing fault answers 5 Opus requests from another model. They
  are scored wrong on every criterion as "no reply", where `07`'s retry rule would have resent them and very
  likely scored real answers. The arm's headline moves by up to the criteria in those 5 calls.
- **Why it matters now:** it is a scoring rule frozen into `assemble.py`, and it narrows a frozen spec. Even if
  his call is "no retry" (smaller choice 6, approved), the deviations log exists exactly for this and has no
  entry. Also minor: the extras' token statistics (`read.thinking`, `read.visible`) include those replies'
  tokens, though rule 2 treats them as no reply.
- **Fix (suggested):** either (a) treat a wrong-model Batch result like `expired`: an attempt record, resent by
  the next `official-submit`, "no reply" after the 4th; or (b) keep the build and add a deviations-log entry
  (what, why, effect "none: never happened"). His call; (a) is the literal reading of `07`.

### F3. A resubmission does not require its own run's earlier Batches to be charged, so the money checks can read a ledger that is short (medium-low; by reading)

- **Where:** `run/cli.py` `official_submit` (the order check looks only at parts *before* the target in
  `CLAUDE_ORDER`); `run/official.py` `incomplete_reason`; `spend.authorize` reads the ledger as it stands.
- **Failure scenario:** Opus part 1 is collected; 4 requests expired; the charge for the 101 replies is not
  appended (`ChargeNotRecorded`: the ledger could not be written, and the hand row the message asks for is not
  added, or `UnreadableUsage` left part of it out). He runs `official-submit --run eval-v1-opus --part 1` to
  resend the 4. Nothing checks that batch-1 is charged: the line room, the computed balance and the two
  monthly rooms are all about $1.70 too generous. The same holds for the last run, `eval-v1-haiku-run5`, which
  no later order check ever looks at (only the record checks, after the fact).
- **Fix (suggested):** at the start of `official_submit` (before the key), refuse if any collected Batch *in the
  target folder* with succeeded replies is not named in a charge row (the same test `incomplete_reason` makes),
  or run `_charge_collected_batches` first. Same in the dev `_plan`, if wanted.

### F4. The recovery the moved-HEAD refusal prints leads straight into a second refusal (low-medium; confirmed)

- **Where:** `run/official.py` `refuse_moved_head`, the message "undo it with `git reset --soft <commit>`
  (nothing is lost), then collect".
- **Confirmed:** in a throwaway repo, `git reset --soft HEAD~1` leaves the undone commit's changes **staged**;
  `git status --porcelain --untracked-files=no` shows `M  f.txt`. Gate check 4 (`_tree_failures`) refuses any
  such entry but an appended ledger, so `official-collect` is refused again ("a tracked file differs from HEAD").
- **Worse case:** the obvious next step, `git stash`, also stashes the ledger's appended rows (the fresh Console
  reading written at submit, earlier charges); the collect then appends its charge to `HEAD`'s ledger, and
  `git stash pop` conflicts on the ledger.
- **Fix (suggested):** print the whole recovery: `git reset --soft <commit>`, then `git stash push -- <the
  paths other than docs/spend-ledger.csv>` (or `git restore --staged` + stash of those paths), collect, then
  `git stash pop`. Or make the message say "stop and ask" and put the steps in the runbook.

### F5. A probe reply from another model, or from a changed Ollama, is scored as a continuation (low-medium; by reading)

- **Where:** `run/probe.py` `_probe_one` writes the reply, then raises `OllamaChanged` on a model mismatch; on
  rerun `run_probe` skips any patient whose reply file exists. `assemble.read_probe` checks the first half and
  the lock hash, never `answering_model` or the Ollama identity. `record_checks`: for the probe, a mismatch goes
  into "Model" `found`, not `problems`; "Local identity" does check version and digest.
- **Failure scenario:** the probe's 3rd call is answered under another model name (the reply is kept and the run
  stops); he reruns `official-probe`, which skips that patient; record checks pass (Model lists it, does not fail);
  the reveal runs `match_continuation` on that reply and publishes it as the base model's probe result.
- **Fix (suggested):** in `read_probe`, treat a reply whose `answering_model` is not `requested_model` as not
  probed (named, as `probe_unanswered` is), or refuse; and make it a record-check problem for the probe run.

### F6. The reveal does not require the record checks, and the assembly does not check what the record checks check (low; by reading)

- **Where:** `run/cli.py` `reveal` runs `gate.check_scoring`, then `assemble.run_write`. `assemble.read_run`
  checks the lock hash and the request ID per record, but not that `requested_model` is the arm's, not the
  commit, not the settings pin.
- **Failure scenario:** a folder holds a record whose `requested_model` is not the arm's (it would take a bug
  or a hand copy; the run pin makes it unlikely). The runbook says record checks first, but nothing enforces
  it, and the scoring happens once.
- **Fix (suggested):** `reveal` runs `record_checks.run_checks` and refuses on any failure (it is free and
  reads no label), or `read_run` checks `requested_model` against `ARM_RUNS`' model.

### F7. Record checks that pass without checking what their name says (low; by reading)

- **"Records never edited"** is `runs_check.check`, which reads git history and tracked differences only. Run
  before the official folders are committed (backup commits are "recommended, not required", §6.6), it passes
  and reports the tracked count, having checked none of the official records. Fix: refuse (or fail) when any
  file under `benchmark/runs/official/` is untracked.
- **"Lock"** checks each reply commit's frozen files against `lock.json`, not that `lock-scoring.json` was
  committed at that commit with a matching `assemble.py` hash, which is the claim §10.4 makes ("no official
  reply can exist before the assembly is fixed"). The gate enforces it at send; the record check does not
  evidence it. Fix: `bytes_at(commit, "benchmark/lock-scoring.json")` and `assemble.py` per commit.
- **"Test patients only where they belong"** looks at file names only: a `sigir-` ID inside a dev
  `batch-<n>.json` or `run.json` passes. Low; the guard in `check_calls` is the real protection.

### F8. Thinking tokens default to 0 when the usage field is absent (low; by reading)

- **Where:** `assemble.read_run`: `details.get("thinking_tokens", 0)`, `usage.get("output_tokens_details") or {}`.
  `run/pilot.py:381-399` treats the same field as **required** and refuses without it.
- **Failure scenario:** a model's replies omit `output_tokens_details`; the extras publish thinking 0 and all
  output as visible, silently. (Sonnet's pilot replies carry `thinking_tokens: 0`, so the field is present
  today; I checked one pilot Sonnet reply's usage.) Fix: require it, as `pilot.py` does.

### F9. `models-check` on the morning of each Batch day is not enforced (low; by reading)

`official-submit` reads no models-check file. §6.1, §13 item 4 and §14 step 2 rely on him running it. Fix
(optional): refuse unless `docs/phases/evidence/phase-3/models-check-<today>.json` exists with all three IDs
`active`.

### F10. Smaller points (low; by reading)

- A request rejected with `invalid_request_error` has no reply file, so the next `official-submit` resends it
  (§6.7 says the run stops). It is not billed and the run can never complete anyway, but the command should
  refuse while any attempt record of the run has `error_type == "invalid_request_error"`.
- `official-collect` asks for the key even when no Batch is open (it then only charges). Harmless.
- `_numbered_sentences` cuts at `"\n{k+1}. "`; a sentence holding a line break followed by the next number (a
  numbered list inside a note) would be cut early. The build says the 53 test notes read identically either
  way; I did not re-check that (it means reading the notes).

## 2. The tests: what has no test that would fail if it broke

**Confirmed by running:** 57 one-line mutations (`scratch/p3-review-mutate.py`), each run against 13 test files
(`test_official`, `test_assemble`, `test_probe`, `test_record_checks`, `test_spend`, `test_gate`,
`test_backends_batch`, `test_backends_ollama`, `test_lock`, `test_cli`, `test_records`, `test_run_resume`,
`test_architecture`), each file restored; the source and test trees hashed before and after: identical.
**26 caught, 31 survived.** The survivors, sorted by what they mean:

**T1. Real gaps: the code could regress here and every test stays green.**

| Mutation that survived | Where | Why it matters |
|---|---|---|
| the scoring lock need not be committed in `HEAD` | `lock_scoring.check` | **The most important one.** D2's guarantee ("no official reply before the assembly is frozen") rests on it: an untracked `lock-scoring.json` passes gate check 4 (`--untracked-files=no`). `test_an_official_batch_is_refused_until_the_scoring_lock_is_committed` only tests *no* scoring lock, so its name says more than it tests |
| the scoring lock's `lock_sha256` never compared | `lock_scoring.differences` | a scoring lock carried beside another `lock.json` passes |
| an earlier part's Batch record with no `git_commit` passes the collect | `official.refuse_moved_head` | the refusal is untested |
| an earlier part with an open Batch counts as complete | `official.incomplete_reason` | not equivalent: after an interrupted collect that wrote every reply but not `collected.json`, that Batch is neither "open" (mutated) nor "collected", so it is never checked for a charge, and the next run goes without one |
| the line 2 projection computed for 1 request instead of the pending ones | `cli.official_submit` | no test checks the projected amount an official submit prints or checks |
| the key-variable refusal removed from `official-submit` / `official-collect` | `cli` | nothing later checks it again (unlike the others below) |
| cost leaves out the cache fields | `assemble.read_run` | the fixtures' usage has no cache fields |
| the cold load is the first call's, not the largest | `assemble.build` | the fixtures' first load is the largest |
| "all five agree" counts only all-correct | `assemble.build` (D4's figure) | the definition the deviations log publishes is untested |
| token median replaced by the mean | `assemble._tokens` | |
| the probe's first-half check removed | `assemble.read_probe` | the check §10.2 promises |
| the probe reply's lock hash not checked | `assemble.read_probe` | rule 3, for the probe |
| a reply record naming another request accepted | `assemble._reply_record` | |
| Money: the amount not compared; the line not compared | `record_checks` | the one Money test deletes the row; a wrong amount or a line 1 row passes |
| Model: the requested model not compared | `record_checks` | |
| Complete: an open Batch not checked | `record_checks` | |
| Settings: `run.json` and `probe-run.json` not compared | `record_checks` | both untested |
| a `trec-` file under `official/` not flagged | `record_checks` | the `sigir-`-under-`dev/` half is tested |

**T2. Checks that refuse early, before the key, and are repeated later.** Money stays safe, but nothing tests
the "before the key" promise of §6.1: the open-Batch check, `refuse_rows_after_today` and `precheck_resume` in
`official_submit` (`batch_submit` and `authorize` repeat them after the key and the `yes`).

**T3. Equivalent, or as good as equivalent:** the `sigir-` prefix in the official `check_calls` (the official
IDs are all `sigir-`); the `"D"` test in gate check 4 (a deleted ledger fails `ledger_only_appended` anyway); a
"contains" in place of "starts with" in the ledger rule survived only because the test's changed byte is in the
ledger's last 40 bytes (the real `startswith` is right; a test that edits an early row and appends one would pin it).

**Caught (sound):** an uncharged earlier Batch; the Opus halves swapped; same-run parts skipped in the order;
the official collect charging line 1; an Opus part sending all 210; the official context without
`official_ids`; the probe before the base arm is complete; no lock hash in the Batch record or the provenance;
line 2 by worst case, headroom 1.0, line 1's room; load not subtracted; "no reply" with usage; Batch turnarounds
dropped; another model's reply parsed; the range; thinking counted as visible; After the tag; Local identity;
`sigir-` under dev; a commit's frozen files; the probe's `raw`, 50 tokens, temperature, `presence_penalty`, the
identity re-read, the other-model stop, the probe's lock hash; `lock-scoring --write` on a modified assembly.

**Before `lock-scoring --write`, the tests most worth adding:** T1's first row; the four `assemble.py` rows (the
file is frozen next, so its tests should pin every rule its docstring states); Money's amount and line.

## 3. Checked and found sound

- **`official_submit`'s order of checks** (traced line by line): key-variable refusal; `spec_for` (only the
  fixed run IDs, of the command's kind); `check_part`; the gate (`check_official`: lock committed, frozen files,
  arm settings, tree clean with D6's exception, Ollama for base); `check_scoring_lock` for every official run;
  the 210 calls read through the one reader with the test set's hash compared with the lock's;
  `check_official_calls`; the official context's `check_calls`; the order check; prices; `precheck_resume`;
  rows after today; resume; the open-Batch check; the projection; then the key, the live counts (with retries),
  `authorize` (line 2 projection against line 2's room; worst case against balance, workspace, organization;
  fresh reading), the typed `yes`, `batch_submit` (which repeats `check_calls`, the pin, the re-check and the
  open-Batch check). No path found that skips the gate, the scoring lock or the money checks: a resubmission,
  Opus part 2, an extra Haiku run and a rerun after a refusal all go through the same code. (F3 is the one gap.)
- **TREC vs test folders:** an official context has `official_ids` set and empty `trec_ids`, so a TREC call is
  refused; the rehearsal context has the TREC guard and its folder is under `benchmark/runs/dev/`; run IDs are
  only the fixed set, so no free text reaches a path. The probe's notes come from calls already checked.
- **Opus parts:** `part_ids` gives the first 105 / the rest in file order; `batch_submit` gets only the part's
  calls; part 2 waits for part 1 complete and charged (mutations caught).
- **D6:** only `docs/spend-ledger.csv`, only when `HEAD`'s bytes are a prefix of the file on disk, never for a
  deletion; any other tracked change still closes the gate. `-z --no-renames` porcelain parsing is right.
- **Commit traceability:** the Batch record carries `git_commit` and `lock_sha256` at submit; `refuse_moved_head`
  runs before the key on every collect while a Batch is open, including after an interrupted collect (no
  `collected.json` yet); with HEAD unmoved and the tree clean, the collect-time `git_state` and lock hash equal
  the submit's, so every reply records the submit's commit. Local and probe replies record the commit at start.
- **Charging:** `_charge_collected_batches(line=...)` charges every collected Batch not yet named, once, from
  `collected.succeeded` (replies written by an interrupted collect included); line 2 for official folders,
  line 1 for the rehearsal; the batch-name match is word-bounded; the order check blocks the next run until
  the charge row exists.
- **The scoring lock:** written only from a clean, committed `assemble.py`, beside a committed `lock.json`,
  never overwritten, numbered without gaps; checked (committed, bytes, `lock.json` hash) by every official
  command and the reveal; `lock-check` checks it once it exists.
- **The assembly's rules 1, 3, 5, 6 and 7** do what the docstring says; the GPT-4 known answer (842 of 959) and
  the floor (624) run end to end over the real test set, map, exclusions and labels; nothing in the build is
  non-deterministic (sorted globs, `fmean`, `median`, frozen `serialize`; no time, path or host in the extras).
  `notes_from_prompts` requires every call of a patient to show one note ending in the consent sentence.
- **The probe request** matches §8: `/api/generate`, `raw: true`, `stream: false`, `num_predict` 50,
  temperature 0, the base arm's seed, `top_k`, `top_p`, `presence_penalty` and `num_ctx`; identity read before
  and after every call; write-once request, reply and attempt records; the 4th failure is "no reply". The
  sampled patients are the same in the runner and the assembly (`probe_patients(sorted(notes))` both), and
  `read_probe` checks the sent first half equals `" ".join(split_note(...)[0])`.
- **`official-status`** prints counts of stop reasons and parse outcomes per call, never a label.
