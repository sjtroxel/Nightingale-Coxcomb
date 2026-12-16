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
- **No Claude Batch has been submitted.** Spent: $1.75 of $30, unchanged.
