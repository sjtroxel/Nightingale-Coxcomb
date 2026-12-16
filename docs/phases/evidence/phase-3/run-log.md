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
- **`eval-v1-opus`, part 1** (the test set file's first 105 calls, D1), submitted 3:05 PM at commit `5635a24`
  (Sonnet's backup commit): live count 152,392, equal to Phase 2's. Fresh reading asked (worst case $6.6411 over half
  of $9.94): balance **$9.94**, month spend **$0.95**, both equal to the ledger. Projection $1.7147. Batch
  `msgbatch_01FKvwSd4kzU5ke5i5VqAGEJ`: created 21:05:17Z, ended 21:07:08Z (1 m 51 s), collected 21:21:12Z.
  105 replies, 0 to resubmit, 0 no reply. **Charged $0.95, line 2** (152,392 input and 64,504 output tokens).
- **`eval-v1-opus`, part 2** (the other 105), submitted 3:23 PM at the same commit `5635a24`, no commit between the
  parts (D6): live count 153,459, equal to Phase 2's. Fresh reading asked (worst case $6.6434 over half of $8.99):
  balance **$8.99**, month spend **$1.90**, both equal to the ledger. Projection $1.7147. Batch
  `msgbatch_017ZVmRi5VCv5DdBVBfy5ggS`: created 21:22:44Z, ended 21:24:21Z (1 m 37 s), collected 21:32:20Z. 105
  replies, 0 to resubmit, 0 no reply. **Charged $0.95, line 2** (153,459 input and 64,306 output tokens).
  `official-status` over both parts: 210 replies, 0 no reply; lock hash `c1446de36bb0` and commit `5635a240a475` on
  all 210; answering model `claude-opus-5-5` 210; stop reason `end_turn` 210; parser outcome `ok` 210.
- **`eval-v1-haiku-run2` to `-run5`** (`07` §9), each submitted at commit `a62659a` (Opus's backup commit), in order,
  no commit between them (D6); live count 305,851 each, equal to Phase 2's; projection $0.1488 and worst case $0.3321
  each; no fresh reading asked. Every one: 210 replies, 0 to resubmit, 0 no reply; lock hash `c1446de36bb0` and commit
  `a62659a3413e` on all 210; answering model `claude-haiku-5-5` 210; stop reason `end_turn` 210. **Charged $0.09
  each, line 2.**

  | Run | Batch | Created → ended (UTC) | Output tokens | Parser outcome |
  |---|---|---|---|---|
  | run2 | `msgbatch_01CsqhuXi6kYyg4C88dhXSTE` | 21:35:24 → 21:38:13 (2 m 49 s) | 292,264 | `ok` 208, `unparseable` 2 |
  | run3 | `msgbatch_01X3W58ZHMbHmjyogFDt826q` | 21:48:01 → 21:49:59 (1 m 58 s) | 287,228 | `ok` 209, `unparseable` 1 |
  | run4 | `msgbatch_017rinKBb9S9p3fKa7LJVeup` | 21:52:13 → 21:54:14 (2 m 1 s) | 290,954 | `ok` 207, `unparseable` 3 |
  | run5 | `msgbatch_013Li744DVudXtvg9z4tSvHC` | 21:56:53 → 21:58:29 (1 m 36 s) | 295,944 | `ok` 209, `unparseable` 1 |

  run3's first collect found the Batch in progress and wrote nothing; the second collected it.
- **Every official run is complete: 8 Batches, every one collected and charged, no resubmission, no "no reply".**
  **Line 2 spent: $3.00** (projected $5.40, cap $13.00). **v1 spent: $4.75 of $30.** Computed Anthropic balance
  about $7.68.

## 2026-12-16, the record checks and the reveal

- **His commit `d6c33be`** (runs 2-5, the run log, the docs; 1,696 files), pushed ~4:00 PM: every official folder
  tracked.
- **`record-checks`** (print), ~4:01 PM: **every check passed** (Lock: five commits, both locks matching each;
  Complete: every run; Model; Settings; After the tag; Test patients: 401 files in `dev/`, 3,405 in `official/`; Local
  identity; Money: all eight Batches; Records never edited: 3,806 tracked records; Frozen files: 29). Then
  **`record-checks --write`**: `docs/phases/evidence/phase-3/record-checks.md`, read-only.
- **`reveal`**, his terminal, ~4:03 PM at `d6c33be`, once: the record checks passed again inside it; wrote
  `benchmark/results/eval-v1.json` (69,600 bytes), `eval-v1-extras.json` (7,942 bytes) and
  `docs/phases/evidence/phase-3/summary.md`. **The first time anyone saw a score.** Claude's statement, made before it
  and true after: no score, label or judgment was computed or read before the reveal; what was read were counts of
  stop reasons, parser outcome kinds, tokens and costs.
- **What it showed** (`summary.md`): accuracy over N = 959 (95% interval): Haiku 74.0% (69.1-78.6), Sonnet 77.4%
  (72.8-81.5), Opus 79.1% (75.1-82.7), the open base model 58.7% (52.5-65.1); the floor 65.1%; GPT-4's saved answers
  87.8% (83.9-91.2), a reference with the anchoring caveat (`07` §2.1). **P1** (base minus Haiku) -15.3 points, 98.3%
  interval -22.8 to -7.6, **distinguishable on this benchmark**; **P2** not run in this phase; **P3** (Opus minus
  Haiku) +5.1 points, 1.2 to 9.2, **distinguishable on this benchmark**. Per 1,000 judgments at the Batch price: Haiku
  $0.09, Sonnet $0.67, Opus $1.98. The five Haiku runs: 72.3% to 76.4%, a range of 4.2 points. The probe: 10 notes
  probed, 0 matched.
