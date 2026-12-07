# The first paid calls: `models-check`, `standard`, then the Batch

> **Evidence for Phase 1 steps 9 and 10** (`docs/phases/phase-1-walking-skeleton-IMPLEMENTATION.md` §11; Definition
> of done, items 1 and 3: "one TREC 2021 pair through each backend", "the first paid call printed and waited"). Run
> **2026-12-07, ~4:28-4:42 PM CST, by him, in his own terminal**, from commit `495756a`; the key typed hidden at the
> prompt, never exported, never on the screen. Checked
> by Opus 5.5 afterwards. **Step 9 cost $0.0013613 exact, charged $0.01; step 10 (the Batch), $0.0006314 exact,
> charged $0.01** (each rounded up to the cent, once per command).

## `models-check` (free; needs the key)

`env | grep -c ANTHROPIC` gave `0` first (no key in the environment). Then:

```
(nightingale-coxcomb) sjtroxel@MSI:~/nightingale-coxcomb$ uv run --no-sync python -m nightingale_coxcomb.run models-check
Anthropic API key (typed hidden, used for this command only):
  claude-haiku-5-5: Claude Haiku 5.5, active, max_input_tokens 1000000, max_tokens 128000
  claude-sonnet-5-5: Claude Sonnet 5.5, active, max_input_tokens 1000000, max_tokens 128000
  claude-opus-5-5: Claude Opus 5.5, active, max_input_tokens 1000000, max_tokens 128000
models-check: 3 models read; the result is in docs/phases/evidence/phase-1/models-check.json
```

All three arms' model IDs resolve and are active. The full `ModelInfo` of each is in `models-check.json`.

## The Console, read just before (his paste)

`Organization credits $10.85`; `Spend this month $0.04 of $20 limit resets Jan 1`. **"Resets Jan 1" settles half of
item 5a's open question:** the organization's monthly limit follows the calendar month. When in the day it resets
(the time zone) is still unread, and the workspace's limit was not shown. The 31-day rolling window for the
workspace's room stays as built: it is the cautious reading either way.

## `standard` (paid), the screen as he pasted it

```
(nightingale-coxcomb) sjtroxel@MSI:~/nightingale-coxcomb$ uv run --no-sync python -m nightingale_coxcomb.run standard --run skeleton-standard
Anthropic API key (typed hidden, used for this command only):
A fresh Console reading is needed, because:
  - the ledger has no month_spend reading
Open the Console's billing page and type both figures, in dollars.
Prepaid credit balance now: $10.85
The organization's spend so far this month: $0.04

Requests: 2 to claude-haiku-5-5, by the standard API
Prices: $0.10 in, $0.50 out, per million tokens; the file was read 2026-12-07 from https://platform.claude.com/docs/en/about-claude/pricing
Assumption: each reply is 4,000 output tokens (there is no pilot to measure it from). The worst case assumes nothing: every reply runs to its full max_tokens.
Expected cost  $0.0044   line 1's room $1.2500
Worst case     $0.0084   (counted input x 1.05 + 100, plus max_tokens, per request)
  computed balance          $10.8500  (reading of 2026-12-07 less $0.0000 charged since)
  workspace's room          $19.0000  (limit $19.0000 less $0.0000 charged in the last 31 days)
  organization's room       $19.9600  (limit $20.0000 less $0.0400 read 2026-12-07, less $0.0000 charged since)
Type yes to spend: yes
ledger: charged $0.01 to line 1 for run skeleton-standard
standard skeleton-standard: sent 2, skipped 0, no reply 0
```

## What came back (`benchmark/runs/dev/skeleton-standard/`, parsed from the saved records)

| Request | Criteria | Billed input / output | Seconds | Stop | Parsed |
|---|---|---|---|---|---|
| `trec-20212__NCT02917525__inc` | 3 | 1,885 / 238 | 1.7 | `end_turn` | ok: included, not included, included |
| `trec-20212__NCT02917525__exc` | 11 | 2,023 / 1,703 | 7.3 | `end_turn` | ok: 9 not excluded, 1 excluded, 1 not applicable |

- **Both answered by `claude-haiku-5-5`** (the reply's `model` equals the requested one), `service_tier` `standard`,
  `inference_geo` `global` (so no regional price multiplier applies), both cache fields `0`.
- **The charge reconciles:** (3,908 x $0.10 + 1,941 x $0.50) / 1,000,000 = **$0.0013613**, rounded up to **$0.01**,
  one row on line 1, its note naming the run and the tokens. The expected cost was $0.0044: the replies used 1,941
  output tokens against the 8,000 assumed, which is what the pilot exists to measure.
- **The two readings** he typed were appended as `balance` and `month_spend` rows dated 2026-12-07; `make
  ledger-check` reads line 1 at $0.01 of $1.25 and the total at $0.98 of $30.
- **Provenance:** commit `495756a`, `git_clean: false`. The only change in the tree at the time was the untracked
  `models-check.json`, written by the command just before; nothing the run used. A run's provenance says so plainly
  rather than hiding it.
- The key appears in no file of the run folder (searched for the key prefix) and was never on the screen.

## Step 10: the Batch (`batch-submit`, then `batch-collect`), the screens as he pasted them

```
(nightingale-coxcomb) sjtroxel@MSI:~/nightingale-coxcomb$ uv run --no-sync python -m nightingale_coxcomb.run batch-submit --run skeleton-batch
Anthropic API key (typed hidden, used for this command only):

Requests: 2 to claude-haiku-5-5, by the Batch API (half price)
Prices: $0.05 in, $0.25 out, per million tokens; the file was read 2026-12-07 from https://platform.claude.com/docs/en/about-claude/pricing
Assumption: each reply is 4,000 output tokens (there is no pilot to measure it from). The worst case assumes nothing: every reply runs to its full max_tokens.
Expected cost  $0.0022   line 1's room $1.2400
Worst case     $0.0042   (counted input x 1.05 + 100, plus max_tokens, per request)
  computed balance          $10.8400  (reading of 2026-12-07 less $0.0100 charged since)
  workspace's room          $18.9900  (limit $19.0000 less $0.0100 charged in the last 31 days)
  organization's room       $19.9500  (limit $20.0000 less $0.0400 read 2026-12-07, less $0.0100 charged since)
Type yes to spend: yes
submitted batch-1.json: msgbatch_01CQPRv7ztrbt7qTyAnKEX5u, 2 requests
batch-submit skeleton-batch: msgbatch_01CQPRv7ztrbt7qTyAnKEX5u; collect it with `batch-collect --run skeleton-batch`
(nightingale-coxcomb) sjtroxel@MSI:~/nightingale-coxcomb$ uv run --no-sync python -m nightingale_coxcomb.run batch-collect --run skeleton-batch
Anthropic API key (typed hidden, used for this command only):
batch 1 (msgbatch_01CQPRv7ztrbt7qTyAnKEX5u) is in_progress: processing 2, succeeded 0, errored 0, expired 0, canceled 0. Nothing written.
```

About six minutes later (~4:42 PM):

```
(nightingale-coxcomb) sjtroxel@MSI:~/nightingale-coxcomb$ uv run --no-sync python -m nightingale_coxcomb.run batch-collect --run skeleton-batch
Anthropic API key (typed hidden, used for this command only):
collected batch 1: 2 replies, 0 to resubmit, 0 no reply, 0 rejected, 0 canceled
ledger: charged $0.01 to line 1 for batch msgbatch_01CQPRv7ztrbt7qTyAnKEX5u
```

- **The rooms carried step 9's charge**, as built: line 1's room $1.24, the computed balance $10.84, the workspace's
  $18.99, the organization's $19.95. No fresh reading was asked for (both from today, the rooms wide).
- **The first collect, while the Batch was `in_progress`, wrote nothing** (the folder held only the requests,
  `run.json` and `batch-1.json`; the ledger had no new row). The second wrote both replies and
  `batch-1.collected.json`, and appended the charge once, its note naming the Batch.

| Request | Criteria | Billed input / output | Stop | Parsed |
|---|---|---|---|---|
| `trec-20212__NCT02917525__inc` | 3 | 1,885 / 210 | `end_turn` | ok: included, not included, included (as standard) |
| `trec-20212__NCT02917525__exc` | 11 | 2,023 / 1,534 | `end_turn` | ok: **one label differs from standard** (below) |

- Both answered by `claude-haiku-5-5`, `service_tier` `batch`, `inference_geo` `global`, cache fields `0`; the
  provenance carries the `batch_id`.
- **The charge reconciles:** (3,908 x $0.05 + 1,744 x $0.25) / 1,000,000 = **$0.0006314**, rounded up to **$0.01**.
  The billed input equals standard's exactly (the same request bodies).
- **The same request gave one different answer.** Exclusion criterion 7: **"not excluded"** by the standard API,
  **"not enough information"** by Batch; the other 13 labels agree. The local model gave byte-identical content run
  to run (step 8); Claude, sent no temperature (none is in the request body), does not. Recorded as a fact about
  repeat runs, for the pilot and Phase 2.5 to weigh; it argues nothing about either mode.
- **After both:** `make ledger-check` reads line 1 at **$0.02 of $1.25** and the total at **$0.99 of $30**. The exact
  cost of steps 9 and 10 together is **$0.0020**; the cent rounding, once per command, charged $0.02.
