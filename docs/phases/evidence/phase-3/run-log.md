# Phase 3 run log (the official runs)

The prose log `IMPLEMENTATION` doc §10.3 names; the counts are in the records and, at the reveal, in
`eval-v1-extras.json`. Counts only: never a label, a judgment or a score before the reveal. Times are CST, his laptop.

## 2026-12-16

- **C3 `ea76a84`** (the scoring lock, `projection.md`, the rehearsal's close) committed and pushed ~1:15 PM; CI green
  (run `49881955316`, 2m30s). The last commit before a test patient was sent.
- **`make doctor`:** hooks installed; Ollama 0.40.22 at localhost:11434.
- **`official-local --run eval-v1-base`**, his terminal, run 1:20:22 PM (`run.json`) to 2:18:27 PM (the last reply),
  about 58 minutes, one pass, no stop and no resume: `sent 210, skipped 0 (already saved), no reply 0`.
  `official-status`: 210 calls, 210 replies, 0 no reply, 0 failed attempts; lock hash `c1446de36bb0` and commit
  `ea76a849003d` on all 210; answering model `nc-qwen3.5-4b-base` 210; stop reason `stop` 209, `length` 1 (one loop to
  8,192 tokens, against about 10 expected); parser outcome per call `ok` 199, `cut off` 1, `unparseable` 10. The
  unparseable and cut-off replies are the arm's answers, scored as `07` §6.1 says, never retried.
- **`official-probe --run eval-v1-probe`**, ~2:31 PM: `sent 10, skipped 0, no reply 0`; not probeable: none.
  `official-status`: 10 probe records, 0 failed attempts. `probe-run.json` carries `num_predict` 50, `raw` true,
  temperature 0; all 10 replies `done_reason: length` at 50 tokens. Matched against the notes only at the reveal.
- No Claude Batch had been submitted by then. Spent: $1.75 of $30, unchanged.

## 2026-12-16, the Claude Batches

Before `eval-v1-haiku` (§13 items 3-5):

- Backup commit `9669f86` (base arm, probe, run log) pushed; tree clean.
- §13 item 3, ~2:40 PM: the pricing page (platform.claude.com/docs/en/about-claude/pricing) read live via the docs
  server: Haiku 5.5 (prompts up to 100,000 tokens) $0.10/$0.50 standard, $0.05/$0.25 Batch; Sonnet 5.5 $2/$10,
  $1/$5; Opus 5.5 $4/$20, $2/$10. All equal to `benchmark/prices.toml` (date_read 2026-12-10). Nothing edited.
- §13 item 4: `models-check-2026-12-16.json` (from the rehearsal's morning): Haiku, Sonnet, Opus 5.5 all `active`.
- §13 item 5: `make doctor` ~1:20 PM: Ollama 0.40.22 (before the base arm).

- **`eval-v1-haiku`**, submitted 2:42 PM at commit `9669f86`: live count 305,851 input tokens, equal to the Phase 2
  count; projection $0.1488, worst case $0.3321; no fresh reading asked (this morning's, $10.68). Batch
  `msgbatch_01M4RN3u1DoHPqUfqiw6iaiW`: created 20:42:42Z, ended 20:45:32Z (2 m 50 s), collected 20:47:32Z.
  210 replies, 0 to resubmit, 0 no reply. **Charged $0.09, line 2** (305,851 input and 297,306 output tokens).
  `official-status`: lock hash `c1446de36bb0` and commit `9669f86c5d23` on all 210; answering model
  `claude-haiku-5-5` 210; stop reason `end_turn` 209, `max_tokens` 1; parser outcome `ok` 207, `cut off` 1,
  `unparseable` 2.
- **`eval-v1-sonnet`**, submitted 2:56 PM at commit `9bb9176` (Haiku's backup commit): live count 305,851, equal to
  its Phase 2 count. **Fresh Console reading asked** (worst case $6.6422 over half the computed $10.57): balance
  **$10.59**, organization month spend **$0.31** (the ledger computed $10.57 and about $0.32: within the Console's
  own lag or rounding; no other project's spend visible). Projection $1.2302. Batch
  `msgbatch_01CUQB6hAUdUeWpHnG3r1SXT`: created 20:56:26Z, ended 20:57:53Z (1 m 27 s), collected 21:02:14Z. 210
  replies, 0 to resubmit, 0 no reply. **Charged $0.65, line 2** (305,851 input and 68,227 output tokens).
  `official-status`: lock hash `c1446de36bb0` and commit `9bb917668e63` on all 210; answering model
  `claude-sonnet-5-5` 210; stop reason `end_turn` 210; parser outcome `ok` 207, `unparseable` 3.
