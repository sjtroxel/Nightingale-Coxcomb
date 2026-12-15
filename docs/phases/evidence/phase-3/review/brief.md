# Phase 3, steps 1-2: an independent review of the paid-path code

You are a second, separate Opus reviewing code another Opus session wrote today (2026-12-15) in
`~/nightingale-coxcomb`. You did not write it. **Your job is to find what is wrong, not to confirm it is right.**
The code sends paid Batch requests carrying test patients under a frozen evaluation (`eval-v1`); a mistake found
after the first official send may mean a run that cannot be repeated or money spent twice. Read the repo's
`CLAUDE.md` first and follow it: never run `git commit`, `git push` or `git tag`; never call a model or spend
money; never send a request with a key.

## Read first

1. `docs/KNOWN-GAPS.md`, the START HERE block.
2. `docs/phases/phase-3-official-runs-IMPLEMENTATION.md`: all of it, especially §3 (findings), §4 (the run set),
   §6-§11 (the design), §16b (as built, and **seven places the build departs from the doc**), §17 (his seven
   decisions, all taken as recommended).
3. `benchmark/deviations-eval-v1.md`.
4. `docs/planning/07-EVAL-SPEC.md` §5, §6, §8, §9, §11, §14 (frozen; never edit it).

## What to review (`git status` shows it; nothing is committed)

New: `src/nightingale_coxcomb/run/official.py`, `run/lock_scoring.py`, `run/probe.py`, `run/record_checks.py`,
`src/nightingale_coxcomb/assemble.py`; tests `tests/test_official.py`, `test_assemble.py`, `test_probe.py`,
`test_record_checks.py`. Changed: `run/backends.py`, `run/records.py`, `run/spend.py`, `run/gate.py`,
`run/lock.py`, `run/cli.py`, `Makefile`, `tests/test_spend.py`, `tests/test_architecture.py`. Use
`git diff` for the changed files.

## The questions that matter most, in order

1. **Can an official Batch be sent that should not be?** Trace `Runner.official_submit` line by line: the gate
   (`gate.check_official` with D6's ledger exception), the scoring lock, the official call check, the order check,
   resume, the open-Batch check, the projection, the three money checks and the typed `yes`. Is any check skipped
   on some path (a resubmission, Opus part 2, an extra Haiku run, a rerun after a refusal)? Can a TREC call reach an
   official folder, or a test call a dev folder?
2. **Can money be charged twice, charged to the wrong line, or not charged?** `official_collect`,
   `_charge_collected_batches(line=...)`, `spend.record_charge(line=...)`, interrupted collects, resubmitted Batches.
3. **Is every official reply traceable?** `lock_sha256` in provenance; the Batch record's `git_commit` and
   `lock_sha256` at submit; `refuse_moved_head` at collect. Is there a path where a reply records the wrong commit?
4. **Does the scoring assembly (`assemble.py`) apply exactly the rules its docstring states**, and are those the
   right rules for `07`? It is frozen by hash before the first official Batch, so a wrong rule here becomes a wrong
   published number. In particular: rule 2 (another model's reply as "no reply"), rule 4 (which usages are costed),
   rule 5 (local time less each call's own `load_duration`), rule 6 (the notes less the consent sentence; cut at
   each next number), rule 7 (the extras). Is anything it computes not deterministic?
5. **The probe** (`run/probe.py`, D5): a raw `/api/generate` completion, 50 tokens, temperature 0. Is the request
   what §8 says? Does `assemble.read_probe` check the sent first half against the frozen cut correctly?
6. **The record checks**: does each check test what its name says? Can a bad tree pass?
7. **The tests**: which of the above has no test that would fail if it broke? Try a few mutations yourself
   (change a line, run the one test file, restore it exactly; confirm with `git diff` that nothing is left).

## How to work

- Read code; run `make check` (it is green now, 2,798 passed); run single test files; write small throwaway
  scripts in `scratch/` only. **Do not edit tracked files or the new files**; report instead.
- Anything outside the frozen set may be read freely. Never print a test patient's note, criterion or label.
- Check claims against the code, not the docs: the docs were written by the same session that wrote the code.

## What to hand back

`scratch/p3-s1-2-review.md`: findings ranked most severe first, each with the file and line, a concrete failure
scenario (inputs, state, what goes wrong), and how sure you are (confirmed by running it, or by reading). Then a
short list of what you checked and found sound, so the coverage is visible. No praise, no summary of the design.
