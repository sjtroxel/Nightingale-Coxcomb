# Tag record: `eval-v1`

Phase 2.5 IMPLEMENTATION doc §11 and §13, DoD 5-7; `planning/07` §14 and §14.1. Tag day ran 2026-12-14, about 8:01 to
8:50 AM CST (14:01 to 14:50 UTC). Every step that changes the repository or GitHub was his; Claude read each one back.
**No model was called on tag day** (`models-check` is `models.retrieve`, a read; `make doctor` reads Ollama's
`/api/version`). Every value below was read back from git, the GitHub API or the Software Heritage API at the time,
not copied from a terminal.

## 1. Before `P`

- **C6** `512d6fe16d17dd2d8c1f04530f47af9489dd1bb0` (`phase 2.5: outside review, resolutions, 07 patched (step 5)`),
  pushed 2026-12-13 ~1:05 PM; CI run **`49150909935`**, success. The review's brief, raw reply and resolutions are in
  commits before `P` (DoD 4).
- **`models-check`** (his terminal, ~8:06 AM): `docs/phases/evidence/phase-2.5/models-check.json`, written read-only,
  `checked_on` 2026-12-14. `claude-haiku-5-5`, `claude-sonnet-5-5`, `claude-opus-5-5`: each `active`,
  `deprecated_at` and `retires_at` null, `max_input_tokens` 1,000,000, `max_tokens` 128,000 (the settings' 6,000 fits).
- **Ollama:** "Auto-download updates" off (his word: he turned it off 2026-12-13). `make doctor`: "Ollama 0.40.22 at
  localhost:11434", equal to `eval-v1.toml`'s `ollama_version`; hooks installed (pre-commit, commit-msg).
- **His sign-off on `07`, ~8:14 AM, after a skim; the full text was not re-read.** Claude listed six decisions as the
  ones the tag makes permanent and he confirmed all six ("yes, all six I reckon"): effort `high` for the three Claude
  arms, Sonnet 5.5's zero thinking reported as a result; `max_tokens` 6,000; the local arm's model, quantization,
  Ollama version, context, reply cap, temperature 0 and thinking off, the reply cap kept despite the loop; P1-P3 at
  98.3% with "this benchmark can't tell" wording; no fallbacks, no re-draws, arm 5 scored once; the two methods-page
  caveats. Every filled value had his confirmation when it was filled (2026-12-09 to 12-13), and the outside review
  checked the file the day before. Horizon Compact's equivalent was a read of three corrected passages.
- **The dry run of the lock** (`lock`, no `--write`; free, nothing written), checked by Claude: each of the 29 file
  hashes equal to `sha256sum`'s; both set hashes recomputed outside the project's code (`sha256` over each member's
  path, a NUL, its bytes and a NUL, members sorted) and equal; 4 prompt files and 18 instrument files (16 `.py` under
  `instrument/`, plus `fetch.py` and `score.py`), none missing; no frozen path untracked or differing from `HEAD`; the
  identities equal to `eval-v1.toml`, the base digest equal to `benchmark/export/record.md`'s. Then **`lock --write`
  (his, ~8:15 AM)**: "lock: wrote benchmark/lock.json", every printed line identical to the dry run (a `diff`).
  `lock-check`: "29 frozen files match benchmark/lock.json". A second `lock --write` later refused, as built:
  "benchmark/lock.json already exists: a lock is never overwritten".

## 2. The lock commit `P`

| | |
|---|---|
| `P` | `948d16dc1d2a40d71bf0268e4ae74adcaaa89178`, `phase 2.5: the lock (P)`, 2026-12-14 08:34:14 -0600 |
| Files | 7: `benchmark/lock.json` (new, 63 lines, read-only), `docs/phases/evidence/phase-2.5/models-check.json` (new), `tests/test_gate.py`, `tests/test_precommit_config.py`, `.pre-commit-config.yaml`, the IMPLEMENTATION doc, `docs/KNOWN-GAPS.md`. No frozen file |
| `lock.json` SHA-256 | **`c1446de36bb04b43c61eb07cf1a2e2fbb812bff909f677546f029df4144b20ff`** (the value every reply will record) |
| `written_from_commit` | `512d6fe16d17dd2d8c1f04530f47af9489dd1bb0` (C6; the frozen files are byte-identical in `512d6fe` and `P`) |
| Set `prompt` | `ce8e5290a9d84df47a8624603c985ecbb6e37c8c63791fa3ad7f1318bce6f778` (4 files) |
| Set `instrument` | `9eeabff7955d8f375096565851b29865c6a10a10a3930263acf3d6ffdc311a57` (18 files) |
| Claude | `claude-haiku-5-5`, `claude-sonnet-5-5`, `claude-opus-5-5`; effort `high`; `max_tokens` 6000 |
| Local | `nc-qwen3.5-4b-base`, digest `2270a565fa0dc1321c0672e3975a9a07d66ab645c4222a65b903a91f3466dce1`, Ollama `0.40.22` |
| Record only | `uv.lock` `299947b5517b2f591cac42100fb1e1bc5a89f9c69a435c1c044e547ec6c9e160` (`R`'s version bump changes `uv.lock`; the gate never compares it) |
| `make check` | green, 2,738 tests (web 145); `lock-check` 29 match |
| CI on `P` | run **`49310503326`**, success, 14:34:24Z to 14:36:09Z; https://github.com/sjtroxel/Nightingale-Coxcomb/actions/runs/49310503326 |

The single files and their hashes:

| File | SHA-256 |
|---|---|
| `benchmark/alignment/alignment-v1.jsonl` | `9b31f1d19632b3d72146f80e5496b65680e4300179b9a6be4a330b90da02905d` |
| `benchmark/exclusions/exclusions-v2.toml` | `d33799a538f42e29f861143810de54bfc81424436e2afc6b4aa836f082b60248` |
| `benchmark/inputs/manifest.toml` | `d3372d879d2de35d7c11c0c332f0a2ddbc3532db9d2115e64839d8af0af14784` |
| `benchmark/settings/eval-v1.toml` | `80f74db0518dd247d5c278ce5e63a08bb9e02427341b6c6530c2ec4c23a0ed13` |
| `benchmark/testset/testset-v1.jsonl` | `f0dd0e1e357e160b68424e4dacd91f55e43acf2e55c064d42fe2d954bc31adc7` |
| `benchmark/testset/testset-v1.toml` | `90b1d79cb539688ef194d9eda540ad8767d314312e60fb1d87eb6ed5b779ad65` |
| `docs/planning/07-EVAL-SPEC.md` | `c73dd0aefbcb15c01e7026fa2f558c8e5a26140f0972d78c7abcd70f6b3acf1f` |

The members of both sets, each with its hash, are in `benchmark/lock.json`, the authority for every hash (`07` §14.1).

**Two changes in `P` the plan named, and one it did not.** The plan named the test that asserted "no lock"
(`test_the_real_lock_does_not_exist_yet`); writing the lock failed it (`make check`: 1 failed, 2,737 passed), and
Claude rewrote it as `test_the_real_lock_matches_the_real_files` (the real lock loads, says `eval-v1`, and the real
frozen files show no difference). It checks the lock against the files only, not the whole gate, since the gate also
refuses an uncommitted tree and a working checkout often is one. Not foreseen: **the end-of-file fixer crashed on the
read-only `lock.json`** (`PermissionError`, found by a hook run before the commit, not at it), as it had on
`models-check.json` (2026-12-07) and the settings file (2026-12-11). Both fixers now exclude `benchmark/lock.json`, and
`tests/test_precommit_config.py` lists it.

## 3. The ruleset

Created by him at 08:38:30 CST, before the tag. Read back with
`gh api repos/sjtroxel/Nightingale-Coxcomb/rulesets/29484871`:

| | |
|---|---|
| id, name | `29484871`, `eval tags` |
| target, enforcement | `tag`, `active` |
| conditions | include `refs/tags/eval-*`, exclude none |
| rules | `deletion`, `non_fast_forward`, `update` |
| bypass | `bypass_actors: []`, `current_user_can_bypass: "never"` |

Restrict creations was left off (with no bypass list it would refuse the tag itself). A ruleset is not absolute: a
repository admin can edit or delete it. The archive (§5) is the part no one here can change.

## 4. The tag

| | |
|---|---|
| Tag | `eval-v1`, annotated, tag object **`d3d1e09d4b69b5db0119f8696eaa08b892fa7e72`** |
| Points to | `948d16dc1d2a40d71bf0268e4ae74adcaaa89178` (`P`, a commit) |
| Message | `eval-v1: evaluation spec v1` |
| Tagger | sjtroxel, 2026-12-14 08:40:52 -0600 |
| On GitHub | `git ls-remote`: `refs/tags/eval-v1` `d3d1e09d`, peeled `948d16dc`; the refs API: `type: tag`, `sha d3d1e09d` |

The push printed `* [new tag] eval-v1 -> eval-v1`; the ruleset did not refuse it. This repository has no pre-push
hook (pre-commit and commit-msg only), so nothing was expected to run on the tag push.

## 5. The archive (Software Heritage)

The save API's page read live first (`archive.softwareheritage.org/api/1/origin/save/doc/`: `POST
/api/1/origin/save/(visit_type)/url/(origin_url)/`; GitHub origins accepted immediately). One `curl` POST (his) to
`https://archive.softwareheritage.org/api/1/origin/save/git/url/https://github.com/sjtroxel/Nightingale-Coxcomb/`;
Claude polled the request once a minute.

| | |
|---|---|
| Save request | `2761242`, `accepted`, task `succeeded`, visit `full` |
| `save_request_date` | `2026-12-14T14:42:21.451218+00:00` |
| `visit_date` | **`2026-12-14T14:42:27.986000+00:00`** |
| Snapshot | **`swh:1:snp:a8e0f151a650d9d74070ba8cc1fcc0232d15bd0a`** |
| In the snapshot | `refs/tags/eval-v1` -> release `d3d1e09d4b69b5db0119f8696eaa08b892fa7e72` -> revision `948d16dc1d2a40d71bf0268e4ae74adcaaa89178`, name `eval-v1`, message `eval-v1: evaluation spec v1`; `refs/heads/main` -> `948d16dc` |
| Status URL | https://archive.softwareheritage.org/api/1/origin/save/2761242/ |

The visit took about a minute (Horizon Compact's took seconds).

## 6. The release

https://github.com/sjtroxel/Nightingale-Coxcomb/releases/tag/eval-v1, made with `gh release create eval-v1
--verify-tag --title "eval-v1" --notes ""` (his). Release `481796607`: title `eval-v1`, body empty (his choice,
Horizon Compact's form), not a draft, not a pre-release, published 2026-12-14T14:43:25Z.

## 7. The gate's dry runs against the tag (DoD 6)

From a detached worktree of `eval-v1` (HEAD `948d16dc`, `git describe --exact-match`: `eval-v1`) with its own
environment (`uv sync --frozen`, `VIRTUAL_ENV` unset), so the package that ran and the root the gate hashed were the
tag's own. Run by Claude (free: no key asked for, nothing sent; the base arm reads Ollama's identity locally). Each
change was one byte (a lowercase letter near the file's middle made upper case), undone by restoring the saved copy
before the next, its hash checked equal; the worktree was clean at the end.

Command: `uv run --frozen python -m nightingale_coxcomb.run official --arm <arm> --dry-run`.

| # | Arm | Change | Result, verbatim | Exit |
|---|---|---|---|---|
| 1 | haiku | none | `official haiku: {"effort": "high", "max_tokens": 6000, "model": "claude-haiku-5-5"}` / `lock sha256: c1446de3...` / `test calls built and checked: 210` / `dry run: nothing sent` | 0 |
| 2 | sonnet | none | the same, `claude-sonnet-5-5`; 210; nothing sent | 0 |
| 3 | opus | none | the same, `claude-opus-5-5`; 210; nothing sent | 0 |
| 4 | base | none | `official base: {"host": "http://localhost:11434", "model": "nc-qwen3.5-4b-base", "num_ctx": 16384, "num_predict": 8192, "presence_penalty": 0.0, "seed": 20261202, "think": false, "top_k": 20, "top_p": 0.95}`; `lock sha256: c1446de3...`; 210; nothing sent | 0 |
| 5 | haiku | byte 26523 of `docs/planning/07-EVAL-SPEC.md` | `official refused: spec differs from eval-v1: docs/planning/07-EVAL-SPEC.md` / `official refused: a tracked file differs from HEAD: docs/planning/07-EVAL-SPEC.md` / `Nothing was sent.` | 1 |
| 6 | haiku | byte 66 of `benchmark/prompts/matching-v1/user.txt` | `official refused: prompt differs from eval-v1: benchmark/prompts/matching-v1/user.txt` / `official refused: a tracked file differs from HEAD: ...user.txt` / `Nothing was sent.` | 1 |
| 7 | haiku | byte 504312 of `benchmark/testset/testset-v1.jsonl` | `official refused: test set differs from eval-v1: benchmark/testset/testset-v1.jsonl` / `official refused: a tracked file differs from HEAD: ...testset-v1.jsonl` / `Nothing was sent.` | 1 |
| 8 | haiku | byte 794 of `benchmark/settings/eval-v1.toml` | `official refused: settings differs from eval-v1: benchmark/settings/eval-v1.toml` / `official refused: the settings for haiku cannot be read: ... 2 validation errors for EvalSettings` (`local.gguf_sha256` missing, `local.gguf_Sha256` not permitted) / `official refused: a tracked file differs from HEAD: ...eval-v1.toml` / `Nothing was sent.` | 1 |
| 9 | haiku | byte 5327 of `src/nightingale_coxcomb/instrument/parser.py` | `official refused: instrument differs from eval-v1: src/nightingale_coxcomb/instrument/parser.py` / `official refused: a tracked file differs from HEAD: ...parser.py` / `Nothing was sent.` | 1 |

Each refusal line is printed after `REFUSED: `. In run 8 the changed byte fell in a key name, so the settings model
refused it as well; the hash refusal came first either way. The worktree was removed after the record was written.

## 8. No arm has seen a test patient (DoD 7)

Checked 2026-12-14 ~8:50 AM: `grep -rl "sigir-" benchmark/runs/` returns nothing; the run folders are all under
`benchmark/runs/dev/` (bake-off, pilot, skeleton, resume tests); `runs-check`: "357 tracked records, none modified or
deleted, ever"; `docs/spend-ledger.csv` has no line 2 row. **Spent:** line 1 $0.19, line 7 $0.57, line 0 $0.97;
**$1.73 of $30**.
