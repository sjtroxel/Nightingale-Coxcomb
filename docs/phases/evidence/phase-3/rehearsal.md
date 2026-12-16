# Phase 3 rehearsal (IMPLEMENTATION doc §9), 2026-12-16

Run 2026-12-16 9:09-9:36 AM CST, his terminal, at commit `cbad00d` (C2), lock `c1446de36bb0...` (`eval-v1`), the
scoring lock not yet written (as built, §16b item 2). TREC 2021 patients only: the pilot's 5 calls (`pilot.toml`).
**No test patient was sent; nothing official was sent.**

## What ran

| Step | Command | Result |
|---|---|---|
| models check | `models-check --out docs/phases/evidence/phase-3/models-check-2026-12-16.json` | Haiku, Sonnet, Opus 5.5 all `active` |
| base arm | `official-local --run rehearsal-base`, stopped once with Ctrl-C, run again | second run: sent 1, skipped 4 (already saved), no reply 0. All 5 `done_reason: stop`; longest 2,089 tokens, 41.5 s; no loop |
| probe | `official-probe --run rehearsal-probe` | sent 4, no reply 0; `trec-202111` not probeable by the frozen `split_note`. All 4 requests `raw: true`, `num_predict` 50; all 4 replies plain continuations of the note, `done_reason: length` at exactly 50 tokens |
| Haiku part 1 | `official-submit --run rehearsal-haiku --part 1`, then collect (twice: the first found it in progress, wrote nothing) | fresh Console reading asked for (last one 9 days old) and typed: balance $10.68, org month spend $0.21; worst case $0.0047; 3 replies; ledger $0.01, line 1 |
| Haiku part 2 | `official-submit --run rehearsal-haiku --part 2`, then collect | the gate accepted the ledger's appended rows (D6's exception) with no commit between halves; no fresh reading asked; worst case $0.0033; 2 replies; ledger $0.01, line 1 |
| status | `official-status` on all three folders | base: 5/5, parser `ok 5`; probe: 4 records; Haiku: 5/5, `end_turn 5`, parser `ok 5`, 2 Batches closed. Every reply: lock `c1446de36bb0`, commit `cbad00ddfd43` |
| record checks | `record-checks` | see finding 3 |
| assembly read | `assemble.read_run` over `rehearsal-haiku` and `rehearsal-base`, from a scratch script (read-only; there is no command for it) | 5/5 parsed `ok` each; usage, thinking counts, Batch times (120 s, 153 s), recorded prices and Ollama times all read without error |

**Spent:** $0.02 booked on line 1 (the ledger rounds each Batch up to the next cent; the billed tokens, 9,142 input
and 8,478 output at $0.05 / $0.25 per million, come to about $0.0026).

## Findings

1. **`record-checks` does not read the rehearsal folders** (§9's row "the checks pass on good records" is not met as
   built). It checks the fixed official run IDs only, so on the rehearsal it reported `Complete: NO` (no official
   folder exists, correct) and passed Model, Settings, Money, Local identity and Test patients on no records at all.
   The checks that read the whole repo (Lock, Frozen files, Records never edited: 357 tracked records) did run on
   real data. The per-run checks have met fakes only. **Fixed 2026-12-16 (IMPLEMENTATION doc §16d items 2-3):**
   `record-checks --rehearsal` reads `rehearsal-base`, `rehearsal-probe-2` and `rehearsal-haiku`, and every passing
   check now names what it read.
2. **`probe-run.json` records `num_predict` 8192** (the base arm's settings block) while every probe request sent
   50. The request files are right and the assembly reads them; the run record alone misleads. `run/probe.py` is
   run code, not frozen. **Fixed 2026-12-16 (§16d item 1):** the run record gains a `probe` key with the options
   the probe sends; the probe runs again as `rehearsal-probe-2`. `rehearsal-probe/` stays, superseded.
3. **Local replies record `git_clean: false`** because that morning's `models-check-<date>.json` is untracked when
   the run starts (and, on a resume, the run folder itself is). The gate's check 4 ignores untracked files, and the
   record checks do not read `git_clean`, so nothing depends on it; the Batch replies are false by construction
   (§3 item 5). Proposed: stated here and in the methods, no code change. **DECIDED 2026-12-16 ~12:57 PM (his), as
   proposed:** no code change; the methods say that `git_clean` is not read by any check and is false on every Batch
   reply by construction and on local replies whenever an untracked file sits in the tree.
4. **`make check` went red with the rehearsal's folders untracked on disk** (2 failed; found by Sonnet, 2026-12-16).
   Two real-file tests read every folder on disk, not what git holds: one expected `run.json` in a probe folder,
   one took the rehearsal's Batch records for Phase 1's. **Fixed (§16d item 4);** the second would also have broken
   on the official folders.

## The record checks, before the probe's rerun

`record-checks --rehearsal`, print only, 2026-12-16 ~10:10 AM, the fixes built and uncommitted. The two failures
are the expected ones: `rehearsal-probe-2` has not run, and the rehearsal's folders are not yet committed.

| Check | Passed | Found |
|---|---|---|
| Lock | yes | the scoring lock is not required for the rehearsal; commit cbad00ddfd43: frozen files match |
| Complete | **NO** | rehearsal-probe-2: no run folder |
| Model | yes | rehearsal-base: {'nc-qwen3.5-4b-base': 5}; rehearsal-haiku: {'claude-haiku-5-5': 5} |
| Settings | yes | rehearsal-base: pin matches the gate's settings; rehearsal-haiku: pin matches the gate's settings |
| After the tag | yes | rehearsal-base: 5 records read; rehearsal-haiku: 5 records read |
| Test patients only where they belong | yes | 392 files read in dev/, 0 in official/ |
| Local identity | yes | rehearsal-base: 5 replies, Ollama 0.40.22, digest 2270a565fa0d |
| Money | yes | rehearsal-haiku msgbatch_01Au19KEUkThnKniQYeyE5WG: $0.01, line 1; rehearsal-haiku msgbatch_01566QsXAxZctnZ7zVoeCZqN: $0.01, line 1 |
| Records never edited | **NO** | 26 rehearsal files are not committed (first: benchmark/runs/dev/rehearsal-base/run.json): runs-check cannot vouch for a record git has never held. Commit the run folders first |
| Frozen files | yes | 29 frozen files match the lock |

## The probe's rerun and the final record checks

2026-12-16 ~12:39-12:44 PM, his terminal, after his commit of the fixes and the rehearsal's records (`e1561e3`).

| Step | Command | Result |
|---|---|---|
| probe | `official-probe --run rehearsal-probe-2` | sent 4, skipped 0, no reply 0; `trec-202111` not probeable (the frozen rule), as before. `probe-run.json` now carries `probe: {num_predict: 50, raw: true, temperature: 0}` (finding 2's fix); all 4 replies `done_reason: length` at 50 tokens |
| status | `official-status --run rehearsal-probe-2` | 4 probe records; 0 failed attempts |
| commit | his, `a56f8ae` | 9 files: the run record, 4 requests, 4 replies |

`record-checks --rehearsal`, print only, ~12:44 PM, at `a56f8ae`. **Every check passed**, each naming what it read
(finding 1's fix):

| Check | Passed | Found |
|---|---|---|
| Lock | yes | the scoring lock is not required for the rehearsal; commit cbad00ddfd43: frozen files match; commit e1561e3a83a2: frozen files match |
| Complete | yes | rehearsal-base: 5 records; rehearsal-probe-2: 4 records; rehearsal-haiku: 5 records |
| Model | yes | rehearsal-base: {'nc-qwen3.5-4b-base': 5}; rehearsal-probe-2: {'nc-qwen3.5-4b-base': 4}; rehearsal-haiku: {'claude-haiku-5-5': 5} |
| Settings | yes | rehearsal-base: pin matches the gate's settings; rehearsal-probe-2: pin matches the base arm's settings and the probe's options; rehearsal-haiku: pin matches the gate's settings |
| After the tag | yes | rehearsal-base: 5 records read; rehearsal-probe-2: 4 records read; rehearsal-haiku: 5 records read |
| Test patients only where they belong | yes | 401 files read in dev/, 0 in official/ |
| Local identity | yes | rehearsal-base: 5 replies, Ollama 0.40.22, digest 2270a565fa0d; rehearsal-probe-2: 4 replies, Ollama 0.40.22, digest 2270a565fa0d |
| Money | yes | rehearsal-haiku msgbatch_01Au19KEUkThnKniQYeyE5WG: $0.01, line 1; rehearsal-haiku msgbatch_01566QsXAxZctnZ7zVoeCZqN: $0.01, line 1 |
| Records never edited | yes | runs-check: 401 tracked records, none modified or deleted, ever |
| Frozen files | yes | 29 frozen files match the lock |

`record-checks: every check passed`. The rehearsal is done; findings 1, 2 and 4 are fixed, finding 3 decided (no
code change, stated in the methods). Nothing official and no test patient was sent; the rehearsal's total stays $0.02, line 1.

## Observations, no action

- **The 29-criterion call ran longer than in the pilot.** `trec-202111__NCT00625846__exc` at `high`: 3,889 output
  tokens in the pilot (12/11), 4,786 here (3,184 thinking), on the same settings: 80% of the frozen `max_tokens`
  6,000. A reply that reaches the cap counts as cut off (`07` §6.1) and is reported; the value is frozen.
- **The base arm's own call time excludes the model load,** as built: the resumed call was 13.5 s wall, 3.7 s after
  its 9.8 s load.
- **The first collect after a submit** found the Batch in progress and wrote nothing; re-running it was safe.
