# Phase 0 — Scaffold and Guardrails (v0.0): IMPLEMENTATION

> **Plan, and the as-built record as the build goes.** Written 2026-12-04, immediately before the build, from the
> approved scope doc `phase-0-scaffold-and-guardrails.md` and its five decisions, with every version and outside fact
> below checked live that night. **APPROVED 2026-12-04 (his).** Each step is marked `[done]` with its date when it
> lands. It may turn out wrong; it may not be silently wrong.
> **CLOSED 2026-12-05.** All eleven steps done; all nine DoD items met (§12a); $0 spent. Closed by his final
> commit, which holds C4, C5 and step 11 (§11, step 9).

## 1. What this phase delivers

The key check, the toolchain, `make check`, CI, the pinned fetch, the spend ledger and the Phase 0 docs, so that every
commit after the guard commit goes through the key check, and the project's Anthropic key is created only once that
check is installed. **$0, and no model is called.** The definition of done is the scope doc's nine items. §12 maps
each to its proof.

## 2. Versions, checked live 2026-12-04

| Thing | Version | Checked against |
|---|---|---|
| Python | **3.13**, `requires-python = ">=3.13,<3.14"`; **3.13.14** already installed by uv | `uv python list` |
| uv | **0.12.0**, local, and CI pins the same | `uv --version`; PyPI's latest is 0.13.12 (2026-12-01) |
| pre-commit | 4.7.0 (2026-10-12) | PyPI |
| ruff | 0.17.6 (2026-11-19) | PyPI |
| mypy | 2.4.1 (2026-10-28) | PyPI |
| pytest | 9.2.0 (2026-10-27) | PyPI |
| pre-commit-hooks | `v6.0.0` (2025-08-09, still the latest; already pinned by the bootstrap) | GitHub releases |
| `actions/checkout` | `@v7` (floating major tag exists; latest v7.0.1) | GitHub tags |
| `astral-sh/setup-uv` | **`@v10.4.2`, exact** (no floating `v10` tag, as in Horizon Compact; v10.4.2 published 2026-12-03) | GitHub tags and releases |

**Why these choices:**
- **Python 3.13, not 3.14.** Both are installed, and 3.14 would very likely work. 3.13 is the version Horizon Compact
  ran for two months with the same kinds of libraries this project adds later (the Anthropic SDK, `pydantic`, `numpy`,
  `scipy`). The upper bound is Musical Mycelium's lesson: without it, uv picks the newest interpreter on the machine,
  which then disagrees with CI.
- **uv 0.12.0, not 0.13.12.** The local and CI versions must match, and 0.12.0 is what he has. Upgrading is fine
  later, as one change to both places at once. It is not part of this phase.
- **No `.python-version` file.** `uv python pin` would create one at the root. The `requires-python` bound already
  does its job, so the root does not pay for it.

Exact package versions are fixed by `uv.lock`, which is committed, and CI runs `uv sync --locked`.

## 3. The package and the layout

```
src/nightingale_coxcomb/
    __init__.py      the version, "0.0.0" (v0.0), kept equal to pyproject.toml by a test
    keycheck.py      the key check (§4)
    fetch.py         the pinned fetch (§6)
    ledger.py        the ledger check (§7)
    doctor.py        hooks installed? Ollama's version (§5)
tests/
benchmark/
    inputs/
        manifest.toml   committed: every input's URL, size, SHA-256, git blob id (§6)
        raw/            gitignored: the downloads themselves
docs/
    spend-ledger.csv    the ledger (§7)
```

- **Standard library only, all of Phase 0's code.** An architecture test enforces it, as Horizon Compact's did for its
  guard. The key check then runs before any dependency is installed or broken, and Phase 0 adds no runtime
  dependency. The Anthropic SDK and `pydantic` arrive in Phase 1 with the code that uses them.
- **No console command yet.** Modules run as `python -m nightingale_coxcomb.<module>`, from the Makefile. *Found while
  writing this:* the obvious short name, `nc`, is already **netcat**, a standard Unix tool. Phase 1 names the command,
  if one is wanted.
- **The build backend is hatchling,** as Horizon Compact's, so `uv sync` installs the package into `.venv` and
  `python -m` finds it.
- **The root after Phase 0: 14 of 16.** `.claude/`, `.github/`, `.gitignore`, `.pre-commit-config.yaml`, `CLAUDE.md`,
  `LICENSE`, `README.md`, `Makefile`, `pyproject.toml`, `uv.lock`, `benchmark/`, `docs/`, `src/`, `tests/`. `web/` and
  `demo/` come later (scope doc, decision 5).

## 4. The key check

**What it matches.** Each rule is a provider's own key prefix followed by a minimum run of key characters, and the
prefix must not follow a letter or a digit. **No generic "long random string" rule**, because that is what makes a
check noisy enough to get bypassed (scope doc, known risks).

| Rule | Pattern (Python regex) | Source of the format |
|---|---|---|
| `anthropic` | `sk-ant-[a-z0-9]{2,12}-[A-Za-z0-9_-]{20,}` | the `sk-ant-` prefix with a type tag, covering `api03`, `admin01` and the other tags; OpenRouter's secret-formats page and a GitLab rule both describe this shape. The rule is kept loose on purpose: it requires the prefix and a tag, not an exact length |
| `openrouter` | `sk-or-[a-z0-9]{1,4}-[A-Za-z0-9]{20,}` | OpenRouter's docs: `sk-or-v1-` plus 64 hex characters; loosened to any version tag |
| `huggingface` | `hf_[A-Za-z0-9]{30,}` | community rules disagree on length (30+ or exactly 34); 30+ catches both |
| `github` | `gh[pousr]_[A-Za-z0-9]{36,}` and `github_pat_[A-Za-z0-9_]{22,}` | GitHub's documented token prefixes |
| `runpod` | `rpa_[A-Za-z0-9]{20,}` | RunPod's docs and blog: new keys start `rpa_`. **Keys made before RunPod's scoped keys keep a legacy format**, which this rule cannot see; the next rule is the backstop, and Phase 2 or 4 creates a new key, which has the prefix |
| `assignment` | a variable named for one of these providers' keys or tokens (`ANTHROPIC_API_KEY`, `OPENROUTER_API_KEY`, `HF_TOKEN`, `HUGGING_FACE_HUB_TOKEN`, `RUNPOD_API_KEY`, `GITHUB_TOKEN`, `GH_TOKEN`), in any capitalization and optionally quoted, then `=` or `:`, then a value of **20 or more key characters that includes a digit** (*as built 2026-12-04, step 2: the plan said 16 or more; a placeholder such as `your_api_key_here` is 17 characters and would have matched, and real keys of this length carry digits*) | catches a key in any format, wherever it is pasted next to its name, as in a `.env` line |

**What it never matches, by construction:** a prefix with no key after it. So `sk-ant-...` in prose, `hf_token` as a
word, and `ANTHROPIC_API_KEY=` with no value or a short placeholder all pass. The tests check each of these.

**What it reports.** The file and line, or the git object and its path, plus the rule's name, and **never the matched
text**: the report shows only the prefix and `[redacted]`. A key printed into a terminal or a CI log is a second
leak. Exit codes: **0** clean, **1** a key found, **2** the check could not run (not a git repo, a git command
failed). **Exit 2 is a refusal too**: a check that cannot run must not pass quietly.

**Its modes** (`python -m nightingale_coxcomb.keycheck <mode>`):

| Mode | Run by | Scans |
|---|---|---|
| `staged` | the pre-commit hook | every staged path being added, copied, modified or renamed (`--diff-filter=ACMR`), **read from the index, not the working tree**, so the scan sees exactly what the commit will hold |
| `message <file>` | the commit-msg hook | the commit message |
| `tracked` | `make check`, locally and in CI | every file `git ls-files` lists (tracked or staged), from the working tree |
| `history` | `make check`, locally and in CI | **every object in the repository's history** (`git rev-list --objects --all`): every version of every file, every commit message, every annotated tag message. A key added and then deleted in a later commit is still in the history, and `tracked` alone would miss it |

**Binary files are skipped** (a NUL byte in the first 8 KB) and named in the output, so a skip is never silent. Phase
0 tracks no binary file.

**Why `history` runs in `make check`, beyond the scope doc's "every tracked file":** found while writing this. If a key
is committed with `--no-verify` and removed in the next commit, the tracked files are clean but the key is still in
the history, and a push would publish it. Running `history` on every `make check`, which `CLAUDE.md` says runs before
every commit, catches it before the push. In a repo this size it takes under a second. CI checks out the full history
(`fetch-depth: 0`) to run the same scan.

**Why there is no pre-push hook.** Horizon Compact found that pre-commit's pre-push stage silently skips some pushes
(its tag-only push, 2026-10-13), and fixed it with a hand-installed hook. For this project the cost is not worth it:
`--no-verify` is a deliberate bypass, `history` in `make check` catches what it lets through, and GitHub's push
protection is on for the repo (scope doc, finding 2). If he ever wants the pre-push layer, it is a small addition.

**No allowlist.** If a real false positive ever appears (in raw model output, for example), it is a dated decision
then. Nothing in the planned repo should trip a rule built this way.

## 5. Hooks, `make`, `doctor` and CI

**`.pre-commit-config.yaml`:** `default_install_hook_types: [pre-commit, commit-msg]`, so one `pre-commit install`
installs both. A `local` repo with:
- `key-check` (`staged`, `pass_filenames: false`, `always_run: true`);
- `key-check-message` (`message`, commit-msg stage, **`pass_filenames` left on**: pre-commit passes the message file as
  the hook's one "filename". Horizon Compact read this from pre-commit's source; it is re-checked against 4.7.0 in step
  4);
- `ruff-format` and `ruff-check`, through `uv run --no-sync`, so the hook, `make check` and CI use the one ruff in
  `uv.lock`.

Then pre-commit-hooks `v6.0.0`: `check-added-large-files` (1,024 KB), `check-merge-conflict`, `check-toml`,
`check-yaml`, `detect-private-key`, `end-of-file-fixer`, `trailing-whitespace`. No `no-commit-to-branch`, because he
commits to `main`.

**`Makefile`** (`make help` lists every target):

| Target | Does |
|---|---|
| `install` | `uv sync --locked` |
| `setup` | `install`, then `uv run --no-sync pre-commit install`, then `doctor`. Once per clone |
| `fmt` | ruff format and ruff check `--fix` |
| `lint` / `typecheck` / `test` | ruff format `--check` and ruff check / strict mypy / pytest |
| `keys` | the key check, `tracked` then `history` |
| `root-check` | counts tracked and untracked-but-not-ignored root entries; fails above **16** |
| `ledger-check` | the ledger check (§7) |
| `manifest-check` | the manifest is well-formed and pinned (§6); **offline, never downloads** |
| `doctor` | the hooks are installed; Ollama's version as one line, never a failure |
| `check` | `lint typecheck test keys root-check ledger-check manifest-check`, then `doctor` **unless `CI` is set**, in which case it prints `SKIPPED in CI: doctor` by name (decision 2) |
| `fetch` | the pinned fetch (§6); the one target that uses the network |

**`doctor`** fails if `.git/hooks/pre-commit` or `.git/hooks/commit-msg` is missing or is not pre-commit's, with
"hooks not installed: run `make setup`". It then asks Ollama for its version at `http://localhost:11434/api/version`
with a 2-second timeout and prints either the version or "Ollama not reachable (needed from Phase 1)". It does not
fail on Ollama (decision 2).

**`.github/workflows/ci.yml`:** one job, on push to `main`, pull requests and `workflow_dispatch`;
`permissions: contents: read`; `concurrency` cancels a superseded run. Steps: checkout `@v7` with `fetch-depth: 0`
(for `history`); setup-uv `@v10.4.2` with `version: "0.12.0"` and `enable-cache: true`; `uv sync --locked`;
`make check`. **CI never runs `make fetch`** in this phase. Whether it does is Phase 1's call (scope doc).

**`.claude/settings.json`:** unchanged. It already denies `git commit`, `git push` and `git tag`.

**`.gitignore`:** `data/raw/` and `data/cache/` become `benchmark/inputs/raw/`; `training/out/` becomes
`benchmark/training/out/`. `models/` and the rest stay as they are.

## 6. The pinned fetch

**Trust anchors.** Each file has a fact recorded *before* any download that the download must match:
- **NIH's GitHub files:** the **git blob id** each file has in the pinned commit's tree (read through the GitHub API on
  2026-12-04, below). The fetch recomputes git's own hash of each downloaded file (SHA-1 over `blob <size>\0` plus the
  bytes) and compares. A match proves the bytes are exactly what commit `1b3242c` holds. The SHA-256 the project uses
  everywhere else is then recorded from those verified bytes, once, in step 6.
- **The Hugging Face label file:** the SHA-256 that `07` was measured on (`14c54718...4e5234`). **Checked 2026-12-04:**
  the file downloaded tonight from revision `1cfcafde...` hashes to
  `14c547184fac9b013cd17441fd028845b40150c76b022e58334f5494077e5234`, 176,088 bytes, matching `07`'s prefix and
  suffix. That revision is still the dataset's `main`, and the dataset is not gated.

**The files.** These are the ones the project reads, not the whole repo. Each URL names the commit or revision,
never a branch:

| File | Bytes | Git blob id | Needed by |
|---|---|---|---|
| `LICENSE` | 1,238 | `9864e9af4fd53bccee0e1740274b8eababf71bef` | `DATA-LICENSES.md` |
| `README.md` | 11,146 | `b01373c604b3d246c3b980cbe03b7dcd9afa6bd9` | the citations (`01` §6) |
| `trialgpt_matching/TrialGPT.py` | 5,819 | `fe2ecbc02eb700ea2cab9db5a3aa937e0e2f419c` | the prompt (Phase 1) |
| `trialgpt_matching/run_matching.py` | 1,694 | `f4391d4dce141b06957977b307105b6890b6c1ba` | the consent sentence (Phase 1) |
| `dataset/trec_2021/queries.jsonl` | 66,463 | `b0d281bb0d85eea177db92f80873b03cbc094adc` | the skeleton and the pilot (Phases 1-2) |
| `dataset/trec_2021/retrieved_trials.json` | 46,084,987 | `fb3af02151a6b9e89ccb08522f4f41f442c84542` | the same, and the teacher's calls (Phase 4) |
| `dataset/trec_2021/qrels/test.tsv` | 927,345 | `21ef0c006822caada4a8b04e82362235ec2efb4b` | the teacher's stratified sample (Phase 4) |
| `dataset/sigir/queries.jsonl` | 31,247 | `f8c3f2cafaeecdf86c5edce3922cd896f2313d92` | the test set (Phase 2) |
| `dataset/sigir/retrieved_trials.json` | 8,599,810 | `2da41c0950db7b1fe53d409539837605797923d9` | the test set (Phase 2) |
| HF `data/train-00000-of-00001.parquet` | 176,088 | (SHA-256 above) | the answer key (Phases 1-2) |
| HF `LICENSE` | 1,237 | `8983a02d002565b5ff3aa97950939986a4ca0553` *(found 2026-12-05, step 6: Hugging Face's tree API publishes a git blob id for a file not stored in LFS, so this file gets an anchor recorded before download, like NIH's, instead of a SHA-256 measured after)* | `DATA-LICENSES.md` |

About 56 MB in all, from `https://raw.githubusercontent.com/ncbi-nlp/TrialGPT/<commit>/<path>` and
`https://huggingface.co/datasets/ncbi/TrialGPT-Criterion-Annotations/resolve/<revision>/<path>` (a test download of
`run_matching.py` returned 200 with the right size). The repo has no `.gitattributes`, so none of these is a Git LFS
pointer. **Not fetched:** TREC 2022, `sigir/corpus.jsonl`, the retrieval and ranking code, and the FTP's
`trial_info.json` (decision 4, Phase 2).

**`benchmark/inputs/manifest.toml`**, one `[[file]]` table per file: `id`, `source` (`nih-github` or `hf-labels`),
`url`, `dest` (relative to `raw/`), `bytes`, `sha256`, and `git_blob` for the GitHub files. Read with `tomllib`.

**`make fetch`**, for each file:
1. If the file exists, verify it. On a match, print `ok`. On a mismatch, **fail and name it**, never re-download over
   it: "delete it and run `make fetch` again if this is expected".
2. If it is missing, download it to `<dest>.part` with a 120-second timeout and a generic User-Agent
   (`nightingale-coxcomb-fetch`), check its size, git blob id (GitHub files) and SHA-256, then rename it into place.
   **A failed check deletes the `.part` file and stops**, naming the file and which check failed.
3. Finish with a summary line: `11 files, all checksums match`.

**`make manifest-check`** (offline, in `make check`): every table has its fields; every `sha256` is 64 hex
characters; every `git_blob` is 40; every URL contains the pinned commit or revision, and no URL names a branch such
as `main`. **This test is what makes the pin hold**: a later edit that points a URL at `main` fails CI.

**The test set rule** (`05` §2). The fetch downloads and hashes NIH's files, including the SIGIR test patients and
the physicians' labels. **It never parses or prints their contents**, and nothing in this phase sends any text to any
model.

## 7. The spend ledger

**`docs/spend-ledger.csv`**, one row per event, sorted by date. Columns:

| Column | Values |
|---|---|
| `date` | ISO date, `2026-12-02` |
| `kind` | `charge` or `balance` |
| `provider` | `anthropic`, `openrouter` or `gpu` |
| `line` | `03` §4's line number, `0` to `7`, for a charge; empty for a balance |
| `amount_usd` | a decimal; a charge is what was spent; a balance is what the account held when read |
| `source` | where the figure was read (for example, "Console usage, workspace nightingale-coxcomb"; "OpenRouter activity") |
| `note` | free text |

**Its first row:** `2026-12-02, charge, openrouter, 0, 0.97, OpenRouter activity, 08 review (Gemini 4 Carbon); the reply was empty`.
**The second, his** (step 10): `<date>, balance, anthropic, , <amount>, Console billing page, starting balance on a shared account (09 F6)`.

**`make ledger-check`** (`python -m nightingale_coxcomb.ledger`): the header is exact; every row parses; amounts are
read as `Decimal`, never `float`; dates are in order. It prints the charges total, and each line's total beside its
`03` §4 cap (lines 3 and 4 pooled at $8). **It fails if the total passes $30.00. At or above $15.00 it prints
`RE-PLAN POINT REACHED ($15, 00 §4 principle 11)` and passes**, because the re-plan point is a meeting, not a stop. A
line over its own cap is printed, not failed: the per-line caps are soft by `09` F1. Checking the ledger *before* a
paid batch is the runner's job in Phase 1.

## 8. The tests

All offline: no network, no model, and git only in temporary repos created by the tests.

- **`test_keycheck.py`** (pure): each rule matches a fake of its provider; each misses its near-misses (the bare
  prefix, `sk-ant-...`, `hf_token`, a short placeholder after `ANTHROPIC_API_KEY=`, a prefix glued to a preceding word);
  the report never contains the fake's body; binary detection.
- **`test_keycheck_git.py`** (temporary repos through `subprocess`): `staged` refuses a fake in staged content and reads
  the index, not the working tree; `message` refuses one in a message file; `tracked` finds one in a staged file;
  **`history` finds one committed and then deleted**, and one in a commit message; a clean repo passes all four; not a
  git repo exits 2.
- **`test_fetch.py`**: the manifest parses; the pin test fails on a `main` URL; the git blob hash matches `git
  hash-object` on the same bytes; with a fake opener in place of the network, a good download lands, and a wrong size,
  a wrong blob id or a wrong SHA-256 each leaves no file behind and exits non-zero naming the file; an existing altered
  file fails by name and is not overwritten.
- **`test_ledger.py`**: the real ledger passes; a bad header, a bad date, a `float`-style amount such as `1e2`, an
  unknown provider, a charge without a line, and dates out of order each fail; a total of $15.00 passes with the
  warning; $30.01 fails.
- **`test_version.py`**: `pyproject.toml` and `__init__.py` agree.
- **`test_architecture.py`**: everything under `src/nightingale_coxcomb/` imports only the standard library.
- **`test_doctor.py`** *(added at step 3, 2026-12-05; this list had no doctor tests)*: temporary repos and a fake
  in place of Ollama, never the network. Fails with no hooks, with one missing (named), with a hook that is not
  pre-commit's (a hand-written one, git's samples), with a hook that is not executable, and with good hooks in
  `.git/hooks` while `core.hooksPath` points elsewhere; passes on what the locked pre-commit's own `install` writes;
  asks `/api/version` with a 2-second timeout; anything but a version string reads as not reachable; Ollama never
  changes the exit code; not a git repo exits 2.

**Fake keys are assembled at runtime from pieces** (for example the prefix and the body joined in the test), so **no
key-shaped literal is ever written in a test file, this doc, or anywhere tracked.** A literal fake would trip this
repo's own `history` scan forever, and maybe GitHub's push protection.

**Teeth.** After the tests pass, each module is broken on purpose, one break at a time, and the tests must fail. For
example: read the working tree instead of the index; skip commit messages in `history`; drop the boundary before a
prefix; print the matched text; accept a `main` URL; skip the blob check; read amounts as `float`. Each break is
recorded with the test that caught it, then the code is restored. A test suite that passes no matter what is worth
nothing.

## 9. The docs

- **`docs/ROADMAP.md`:** where the build stands against the design, as Horizon Compact's was. It holds the priority
  stack (`09` §2), the version spine from `05` §5 with a status column (Phase 0 in progress, the rest not started), the
  split history (empty until a scope doc splits a phase), and the local toolchain with the versions in §2. `05` stays
  the design authority.
- **`docs/DATA-LICENSES.md`:** `01` §6's table, plus each fetched input's pinned commit or revision, from the manifest.
  ClinicalTrials.gov's row still says its current terms are unread (Phase 7).
- **`docs/guardrails-explained.md`:** the phase's plain-English explanation (`05` §5, third layer). It covers what a
  pre-commit hook is, what CI is, what pinning an input and checking its hash buys, and why this project needed all
  three before any code, ending with a short check of three questions for him. **Claude drafts it.** It explains the
  mechanism and is not his public prose (as Horizon Compact's `name-guard-explained.md` was), but it sits in a public
  repo, so he reads it before it is committed.
- **`docs/KNOWN-GAPS.md`:** START HERE kept current at every step.
- **`README.md`:** one line added that links `docs/DATA-LICENSES.md`. *That line points to a file; it is not prose
  about the project. The real README is his, in Phase 7.*

## 10. The commits

He runs every `git commit` and `git push`. Claude provides the commands, one at a time.

| # | Contents | Before it |
|---|---|---|
| C1, the plan | the scope doc, this doc, the planning patches (`01`, `02`, `05`, `07`), `docs/KNOWN-GAPS.md` | his approval of this doc. No hook exists yet, so Claude scans these files for the key prefixes first (expected: none) |
| C2, the guard commit | `pyproject.toml`, `uv.lock`, `src/`, `tests/`, `.pre-commit-config.yaml`, `Makefile`, `.github/workflows/ci.yml` | steps 1-5: `make check` green, the hooks installed by him, the by-hand check passed, the history scan clean |
| C3, inputs and money | `benchmark/inputs/manifest.toml`, the fetch, the ledger code, `docs/spend-ledger.csv`, their tests, the `.gitignore` change | steps 6-7 |
| C4, the docs | `docs/ROADMAP.md`, `docs/DATA-LICENSES.md`, `docs/guardrails-explained.md`, the README line, `docs/KNOWN-GAPS.md` | step 8; he has read the explainer |
| push | C1-C4 | then CI is watched to green |
| C5, his balance | the ledger's balance row | step 10, his Console steps |

*As built 2026-12-04 ~1:25 AM (his): a save point between C1 and C2.* He stopped after step 2 and committed steps 1-2
(`pyproject.toml`, `uv.lock`, `src/nightingale_coxcomb/__init__.py` and `keycheck.py`, `tests/`, this doc,
`KNOWN-GAPS.md` and the README's status line) as "phase 0: toolchain and key check (steps 1-2)", before any hook exists. Claude ran the key check
over every file in it first (`tracked` and `history`, both clean) and the suite (65 passed). **C2 at step 5 then holds
the rest:** `doctor.py`, the version and architecture tests, `.pre-commit-config.yaml`, `Makefile` and `ci.yml`. No CI
workflow exists before C2, so pushing the save point runs nothing.

C2 to C4 go through the hooks, so each is checked by the key check as it lands. **One push for C1 to C4** means
fewer CI runs and one look at the result. If he would rather push C2 alone first to see CI green early, that works
too; it is his call on the day.

## 11. Order of work

0. **[done 2026-12-04]** **He approves this doc. He commits C1.** *Result:* approved; C1 committed as `9600021`
   ("phase 0: scope/implementation docs, planning patched") and pushed the same night, ahead of the one push §10
   planned for C1-C4. Harmless: C1 is docs only, scanned for key prefixes before it was committed (none).
1. **[done 2026-12-04]** `pyproject.toml` (§2 versions, ruff, strict mypy and pytest configured as in Horizon Compact), the package skeleton,
   `uv lock`. Check: `uv sync --locked` from clean; `.venv` uses CPython 3.13.14; no `.python-version` appears.
   *Result:* 24 packages locked (`uv lock`, uv 0.12.0); a deleted `.venv` rebuilt by `uv sync --locked` on CPython
   3.13.14; ruff 0.17.6, mypy 2.4.1, pytest 9.2.0, pre-commit 4.7.0; the package imports as `0.0.0`; no
   `.python-version`. The `description` is the GitHub repo description, verbatim (his words).
2. **[done 2026-12-04]** `keycheck.py` and `test_keycheck.py`; then the git modes and `test_keycheck_git.py`; then the
   teeth breaks. *Result:*
   - **65 tests passing:** 46 pure (each rule finds its fake; the report never holds the key or a long piece of
     it; 14 near-misses pass, including `sk-ant-...` in prose, `hf_token`, a placeholder after
     `ANTHROPIC_API_KEY=`, a git blob id and a SHA-256; the boundary; line numbers; every match reported) and 19 in
     temporary git repos (staged reads the index and not the working tree; renames scanned, deletions not; binary
     files skipped and named; a key in a message; a staged new file; a key in a path; **a key committed and then
     deleted, found by `history` while `tracked` is clean**; a key in a commit message, an annotated tag message, and
     on another branch; an empty repo; exit 1 with the key redacted; exit 2 outside a repo). ruff format, ruff check
     and strict mypy clean. The fakes are assembled at runtime in `tests/fakes.py`.
   - **Teeth: nine breaks, nine caught**, each by at least one test, then the file restored byte for byte (`cmp`):
     staged reads the working tree; history skips commit and tag messages; no boundary before a prefix; the report
     prints the match; history walks `HEAD` only; the assignment rule accepts a value with no digit; binary
     detection always says text; staged drops renames; a git failure read as empty output.
   - **This repo under its own check:** `tracked` clean (30 files, counting the new code); `history` clean (30
     objects, every object in `f48f5c4`, `ff5697d` and `9600021`).
   - **One deviation from §4:** the `assignment` rule needs 20 or more characters including a digit, not 16 or more
     (the table in §4 is corrected and marked).
   - **Two early test runs were slow** (76 and 88 seconds of wall time, with 26 seconds of system time) though every
     test took milliseconds. Every run after them took about 0.6 seconds. One timer in the same minutes printed a
     negative duration, which points at the WSL clock or the host, not the tests. No cause was found; if it comes
     back, it is looked at before `make check` is relied on.
3. **[done 2026-12-05]** `doctor.py`, `test_version.py`, `test_architecture.py`. *Result:*
   - **92 tests passing** (65 before, 27 new): 23 for the doctor (`test_doctor.py`, added to §8), 3 architecture
     (the package passes; the scan sees `__init__.py`, `keycheck.py` and `doctor.py`, so it cannot pass on zero files;
     the checker itself catches plain, dotted, from- and nested third-party imports and lets relative ones through),
     1 version. ruff format, ruff check and strict mypy clean.
   - **The doctor finds hooks where git does,** through `git rev-parse --path-format=absolute --git-path hooks`, so
     `core.hooksPath` and a run from a subdirectory are handled. A hook counts only if it holds pre-commit's
     generated-file line (read from 4.7.0's `resources/hook-tmpl`) **and** is executable, since git silently skips a
     hook it cannot execute; both are Horizon Compact's checks. One test runs the real `pre-commit install` in a
     temporary repo (offline, `PRE_COMMIT_HOME` in the temporary directory), so a pre-commit upgrade that changes the
     line fails a test instead of the doctor. Ollama's line prints even when the hooks fail.
   - **Run on this clone:** exit 1, "hooks not installed: run `make setup` (missing: pre-commit, commit-msg)", then
     "Ollama 0.40.17 at localhost:11434", as decision 2 requires before step 5.
   - **Teeth: eleven breaks, eleven caught,** each file restored byte for byte: any file counts as a hook; the
     executable bit unchecked; `.git/hooks` hard-coded; Ollama down fails the doctor; a 30-second timeout; any JSON
     value taken as a version; commit-msg not required; the marker drifted from pre-commit's; the architecture check
     skips from-imports; it scans a wrong path; the two versions disagree.
   - **Run time:** every suite run took under a second (0.7 to 0.9 s); step 2's slow runs did not come back.
4. **[done 2026-12-05]** `.pre-commit-config.yaml`, `Makefile`, `ci.yml`. `pre-commit validate-config`. `commit-msg`'s `pass_filenames` checked
   against pre-commit 4.7.0's source. `setup-uv` v10.4.2's `version` and `enable-cache` inputs checked against its
   `action.yml` at that tag. Then:
   - `CI=true make check` green, with `doctor` skipped by name; plain `make check` **fails** with "hooks not
     installed", as decision 2 requires.
   - **The CI half of scope DoD 1, in a throwaway local repo** under the scratchpad (never the real repo, never
     pushed): a copy of the tree plus a file holding a runtime-built fake key, staged with `git add` and never
     committed. `CI=true make keys` must fail on it, naming the file and the rule, without printing the fake.
   *Result:*
   - **One deviation from §5's table, by order of work:** `ledger-check`, `manifest-check` and `fetch` are not in the
     Makefile yet, because `ledger.py` and `fetch.py` do not exist until steps 6-7. Each target arrives with its code
     (C3), and `check` gains the two checks then. A placeholder target would pass while checking nothing. So `make
     check` at step 4 is `lint typecheck test keys root-check`, then `doctor` unless `CI` is set.
   - **Checked at the source:** pre-commit 4.7.0's `commands/run.py` (`_all_filenames`) hands a commit-msg hook the
     message file as its one filename, and `pass_filenames: false` empties that list; so `key-check-message` leaves
     it on. `setup-uv` at `v10.4.2` (its `action.yml`, read through the GitHub API) has both `version` and
     `enable-cache` inputs; the `v10.4.2` and `checkout` `v7` tags exist. `pre-commit validate-config`: clean.
     `default_stages: [pre-commit]` added, as Horizon Compact's, so ruff and the file hooks never run at commit-msg.
   - **`CI=true make check`: green**, exit 0: lint, strict mypy, 92 tests, `keys` (`tracked` 30 files clean,
     `history` 42 objects clean), root 13 of 16, then "SKIPPED in CI: doctor". **Plain `make check` fails**, exit 2,
     on "hooks not installed: run `make setup` (missing: pre-commit, commit-msg)", with Ollama 0.40.17 reported.
   - **DoD 1's CI half:** a clone of the repo in the scratchpad, its remote removed, the working tree's uncommitted
     files copied in, its own `.venv` from `uv sync --locked --offline`. A runtime-built Anthropic fake staged in
     `config/settings.py`, never committed. `CI=true make keys` exit 2, reporting `[anthropic] config/settings.py:1:
     sk-ant-[redacted]`; neither the fake nor a 23-character piece of its body was in the output. The copy deleted.
   - **The root cap's teeth:** three untracked files at the root made 16 entries and passed; a fourth made 17 and
     failed with "Root cap exceeded". Removed; back to 13.
   - **The files C2 stages** have no trailing whitespace and each ends in a newline, so the new file hooks should
     not stop the commit.
5. **[done 2026-12-05]** **He runs `make setup`** (hooks installed, `doctor` green, Ollama's version shown). Then:
   - **The by-hand check, as Horizon Compact's:** Claude stages a scratch file holding a runtime-built fake and runs
     the **installed** hook script `.git/hooks/pre-commit` directly, which cannot create a commit. It must refuse,
     naming the file and the `anthropic` rule. A message file holding a fake goes through `.git/hooks/commit-msg` the
     same way. Then the file is unstaged and deleted, and `git status` is shown clean before and after.
   - **The history scan over `f48f5c4`, `ff5697d` and C1:** `make keys`. Expected clean. **If it finds anything, stop**:
     nothing more is committed or pushed until he decides.
   - **He commits C2**, through the hooks.
   *Result, 2026-12-05 (written before C2; the commit and push are the last bullet):*
   - **`make setup` (his, ~10:30 AM):** `uv sync --locked`; both hooks installed; "doctor: hooks installed
     (pre-commit, commit-msg)" and "doctor: Ollama 0.40.17 at localhost:11434".
   - **The by-hand check.** His uncommitted work (9 files) was backed up to the scratchpad first. pre-commit refuses
     to run with `.pre-commit-config.yaml` unstaged, so it was staged with the scratch file `hand-check.txt` (a
     runtime-built Anthropic fake after `ANTHROPIC_API_KEY=`). **`.git/hooks/pre-commit`: exit 1**, `key-check`
     failed with `[assignment]` and `[anthropic]` at `hand-check.txt:1`, both redacted; the other hooks passed,
     **`detect-private-key` among them**, on the same file (scope doc, finding 1, seen live). **`.git/hooks/commit-msg`
     on a message file holding a fake: exit 1**, `[anthropic]` at `commit message:3`; a clean message: exit 0, so
     the message file does reach the check. Neither output held the fake or a 23-character piece of its body.
     pre-commit stashed and restored his unstaged changes each run. Then the two files unstaged, the scratch file
     and the fakes deleted; `git status` identical before and after, nothing staged, all 9 files byte-identical to
     the backup, no commit made.
   - **`make keys`:** `tracked` clean (30 files), `history` clean (42 objects: `f48f5c4`, `ff5697d`, `9600021`,
     `4cb8c0a`).
   - **C2 committed by him through the hooks, `d6708ec`** ("phase 0: doctor, hooks, makefile and ci (steps 3-5)", 9
     files), **and pushed alone** (§10 left that to him). **CI's first run: green, 16 s, run `47543154244`**: ruff
     format and check clean, strict mypy clean, 92 passed, `tracked` clean (36 files), `history` clean (52 objects),
     root 13 of 16, "SKIPPED in CI: doctor". The local and CI results agree.
6. **[done 2026-12-05]** `fetch.py`, the manifest and `test_fetch.py`. Then `make fetch` (about 56 MB). Each GitHub file's blob id and the
   label file's SHA-256 must match before any SHA-256 is written into the manifest. Then the scope doc's DoD 5:
   - **from empty:** delete `benchmark/inputs/raw/`, run `make fetch` again, and every checksum matches;
   - **altered:** change one byte of one downloaded file; `make fetch` fails and names it; then restore it by
     deleting the file and fetching again.
   *Result:*
   - **The anchors, re-read live first:** NIH's tree at `1b3242c` (GitHub API, not truncated) gives all nine sizes and
     blob ids exactly as the table in §6, and still no `.gitattributes`. Hugging Face's `main` is still `1cfcafde...`,
     not gated; the parquet's LFS SHA-256 is `07`'s. The HF `LICENSE` has a published git blob id (§6's table, patched).
   - **The first download** went through `fetch.py`'s own download and hash functions, from a one-off script in the
     scratchpad that only hashed: each file matched its size and blob id (ten files) or SHA-256 (the parquet) **before**
     any SHA-256 was written into `benchmark/inputs/manifest.toml`. 55,907,074 bytes, eleven files, about 6 seconds.
   - **The manifest:** a `[pins]` table (the commit and the revision, each 40 hex characters) and eleven `[[file]]`
     tables. **`dest` is tied to the URL** (`<source>/<path at the pin>`), so a URL and its destination cannot drift
     apart. `git_blob` is required for NIH's files and optional for Hugging Face's, whose large files are LFS
     pointers in git. Both test-set files are commented as such.
   - **`.gitignore`:** `data/raw/` and `data/cache/` became `benchmark/inputs/raw/`; `training/out/` became
     `benchmark/training/out/`. Done before the first download; `git check-ignore` confirmed it.
   - **The Makefile** gained `manifest-check` (in `make check`) and `fetch`. `make fetch` stops at the first failure.
   - **146 tests passing** (92 before, 54 new, all with a fake in place of the network): the real manifest passes and
     holds `07`'s SHA-256; a URL at `main`, `master`, `refs/heads/main`, another commit, `http`, another owner, a
     branch after the pin or a query fails; a pin that is not 40 hex fails; fifteen malformed entries and duplicates
     fail; the blob id equals `git hash-object`; a good download lands; a wrong size, blob or SHA-256 leaves nothing
     and names the file and the check; an overlong download stops at the chunk that crosses the size; the first
     failure stops the fetch; a network error exits 2; an interrupt leaves no `.part`; a stale `.part` is replaced; a
     present good file is not downloaded; **an altered file fails by name and is not overwritten**; and no output
     ever holds a file's content (a marker in every fake body).
   - **DoD 5, from empty:** `benchmark/inputs/raw/` deleted, `make fetch`: "11 files, all checksums match (11
     downloaded, 0 already present)", about 4.5 seconds, no `.part` left. **Altered:** one bit of byte 1,000 of
     `trec_2021/qrels/test.tsv` (not a test-set file) flipped; `make fetch` exit 2 (make; the module's exit 1), "does
     not match the manifest (git blob id: expected `21ef0c00...`, found `40b47306...`). It was not overwritten";
     its SHA-256 unchanged after. Deleted and fetched again: "1 downloaded, 10 already present".
   - **Teeth: fifteen breaks, fifteen caught,** each restored byte for byte: the pin check off; a branch after the
     pin allowed; `dest` untied from the URL; blob ids optional for NIH; the size, blob and SHA-256 checks each
     skipped; the blob hash without git's header; no early stop; a present file downloaded over; the rename before
     the check; the `.part` kept on failure; going on after a failure; a 30-second timeout; content printed.
   - **The test set rule held:** nothing parsed or printed any input's content; the only reads were hashes.
   - **`make check`:** green locally (doctor included) and with `CI=true`; root **14 of 16**, as §3 planned.
7. **[done 2026-12-05]** `ledger.py`, `test_ledger.py`, `docs/spend-ledger.csv` with the $0.97 row. `make check` green. **He commits C3.**
   *Result:*
   - **The ledger:** the exact header and the one row in §7, `2026-12-02,charge,openrouter,0,0.97,...`. `make
     ledger-check` prints "charges total $0.97 of the $30.00 limit" and each line beside its cap, lines 3 and 4
     pooled at $8.00; balance rows are shown, latest per provider, and never count toward the total.
   - **The caps live in `ledger.py` and are tied to `03`:** a test reads `03` §4's table and fails if a cap in the
     code and a cap in the doc disagree, or if the caps stop summing to `03`'s $29.97. *Not in §8's list; added.*
   - **The checks** (§7): an exact header; a real `YYYY-MM-DD` date, rows in date order (the same day twice passes);
     kind `charge` or `balance`; one of the three providers; a charge needs line 0 to 7, a balance has none; an amount
     that is a plain decimal (`1e2`, `-1.00`, `+1.00`, `"1,000"`, `$0.97`, `nan`, `inf`, `.5`, `5.` and `0x10` all
     fail); a non-empty `source`. Exit 1 malformed or past $30.00; exit 2 unreadable.
   - **200 tests passing** (146 before, 54 new). The limits: $14.99 passes without the re-plan line; $15.00 passes with
     "RE-PLAN POINT REACHED ($15, 00 §4 principle 11)"; $30.00 passes; $30.01 fails. A line over its cap is printed,
     "OVER ITS CAP (soft, 09 F1)", and passes.
   - **Found while writing the float test:** the obvious trap, 300 charges of $0.10, is not one in Python 3.13:
     `sum()` adds floats with error compensation, so it gives exactly 30.0. A real one: $0.97 + $4.11 + $24.92 is
     exactly $30.00, and `sum()` over the floats gives 30.000000000000004. The first version of the test put two of
     the three on one line, and the module's order of addition (within each line, then across lines) then landed on
     30.0, so the float break was caught only by another test. Fixed: one amount per line; the float break now
     fails the float test itself.
   - **Teeth: fourteen breaks, fourteen caught,** each restored byte for byte: amounts as `float`; exponents
     accepted; date order unchecked; exactly $30.00 failing; the hard limit never failing; the re-plan line only
     above $15; a line over its cap failing; balances counted as charges; the header unchecked; a cap drifted from
     `03`; any provider; a charge with no line; an empty source; impossible dates accepted.
   - **`make check`** green locally (doctor included) and with `CI=true`: `ledger-check` and `manifest-check` are
     now in it, as §5's table has them. The step 4 note's gap is closed.
   - **C3 committed by him through the hooks, `6366cb7`** ("phase 0: pinned fetch and spend ledger (steps 6-7)", 10
     files), and pushed. **CI green, 15 s, run `47566983549`**: 200 passed, `tracked` clean (42 files), `history`
     clean (63 objects), root 14 of 16, the ledger at $0.97, the manifest's 11 files pinned, doctor skipped by name.
8. **[done 2026-12-05]** The docs in §9. **He reads `guardrails-explained.md`.** **He commits C4.**
   *Result, 2026-12-05:*
   - **`docs/ROADMAP.md`:** the priority stack (`09` §2), the version spine from `05` §5 with a status column (Phase 0
     in progress, steps 1-7; the rest not started), the split history (none yet) and the toolchain from §2.
   - **`docs/DATA-LICENSES.md`:** `01` §6's table with each input's pinned commit or revision; both `LICENSE` files
     read (NCBI's Public Domain Notice, identical in the two sources); the citations NCBI's README asks for, copied
     from it at the pin, with its "Willian" corrected to "William" in the two TREC entries (noted in the file); TREC
     2022 marked not used in v1; ClinicalTrials.gov's terms still unread (Phase 7).
   - **`docs/guardrails-explained.md`:** why the guardrails came first; hooks and the key check; CI and `make check`;
     pinning, hashes and git blob ids (with step 6's flipped-bit example, and why a size check alone misses it); the
     ledger and the float trap; what none of it can do; what to do when blocked; the commands; three questions.
     Three claims in Claude's first draft were corrected before he read it: an unsourced "bots find keys within
     minutes"; hashes said never to collide, without noting that SHA-1 can be made to collide on purpose; and advice
     to revoke a key the hook had refused, which never reached a commit.
   - **`README.md`:** one line linking `docs/DATA-LICENSES.md`.
   - The key check's own scanner over the four files: no findings. `make check` green.
   - **He read the explainer and answered its check** (~3:05 PM): question 3 right (the re-plan point passes with a
     warning); question 1 half right (history, yes, but `--no-verify` skips the hooks, and CI's scan comes after the
     push); question 2 missed (the hashes still match; `manifest-check` fails on the URL itself). Both misses pointed
     at the explainer: it never said plainly that CI runs after the push, or that pinning and hashing guard different
     things. **Two sentences added, his yes:** "But CI runs after the push, so a key it finds is already public", and
     "This check reads the URLs, not the files: it fails even when today's bytes still match, because a pin is a
     promise about tomorrow."
9. **[done 2026-12-05]** **He pushes C1-C4.** Before the push: `CI=true make check` and `make keys`. After it: CI watched to green, run ID
   recorded. Also: **Claude attempts `git commit --dry-run`** in a session and records the denial (scope DoD 8).
   *Result, step 9:* **pushed as they landed, not as one push** (his call, §10 allowed it): C1 `9600021` and the
   save point `4cb8c0a` before CI existed; **C2 `d6708ec`, CI's first run green, `47543154244`**; C3 `6366cb7`, green,
   `47566983549`. **C4 was not committed alone:** he chose one final commit holding C4, C5 and step 11 (2026-12-05,
   ~3:08 PM). Its CI run is recorded in the first Phase 1 commit. **DoD 8:** Claude ran `git commit --dry-run` in
   this session (2026-12-05, ~3:09 PM); the harness answered "Permission to use Bash with command git commit
   --dry-run has been denied."
10. **[done 2026-12-05]** **His Console steps, now that the key check is installed** (scope doc step 9): prepaid credit with auto-reload off;
    a workspace named for the project, with a **monthly** spend limit of **$19.78** (scope doc, finding 3); a key of
    the project's own, created in that workspace and kept in his password manager, never in a file in the repo; the
    balance read from the Console and given to Claude for the ledger's second row. **He commits C5 and pushes.** Also
    his: claim `nightingale-coxcomb.vercel.app`.
    *Result, step 10 (his, 2026-12-05, ~3:15-3:27 PM):*
    - **Balance, read from the Console dashboard: $10.85**, auto-reload already off. The organization already had a
      **$20 monthly limit** ($0.04 spent this month, his other projects'). The ledger's second row records it. It is
      under the $19.78 ceiling, so the balance itself is a hard stop today (scope doc finding 4 does not apply). It
      will not cover every Anthropic line: a top-up comes when a batch's worst case needs it, never past $19.78.
    - **Workspace `nightingale-coxcomb`, monthly limit $19.** It defaulted to the organization's $20; set
      explicitly so the project's cap does not move if the organization's does. The Console takes whole dollars, so
      $19, rounded down from $19.78 (`03` §4.1, patched). Email notifications left off.
    - **Key `nightingale-coxcomb`, in that workspace**, created through the Console's "Somewhere else" (API key)
      option and kept in his password manager; never pasted into the session or a file. The Console now also offers
      keyless sign-in through an `ant` CLI; **unchecked whether the SDK reads it or whether it stays inside the
      workspace and its limit**, so it is a question for the Phase 1 scope doc, checked live then.
    - **`nightingale-coxcomb.vercel.app` claimed**, as Horizon Compact's was: a new Vercel project
      `nightingale-coxcomb` (CLI 68.6.0 through `npx`, checked as the official package first), deployed from
      `~/nightingale-coxcomb-placeholder/`, outside the repo and not linked to GitHub. One page, the name only, with
      `noindex`; the public URL answers 200 with it. Phase 1 replaces it.
11. **[done 2026-12-05]** As-built notes in this doc; DoD audit (§12); `ROADMAP.md` and `KNOWN-GAPS.md` updated; Phase 0 closed. **Next:
    the scope docs for Phases 1-7, in order, then the calendar check.**

## 12. Definition of done, and the proof of each

| Scope DoD | Proof |
|---|---|
| 1. The key check refuses each provider's fake staged, and CI's command fails on one; passes ordinary text; no fake ever pushed | `test_keycheck.py`, `test_keycheck_git.py`; the by-hand check against the installed hooks (step 5); the throwaway-repo run of CI's command (step 4) |
| 2. CI green on the first push of Phase 0's code | the CI run ID (step 9) |
| 3. `make check` passes locally, same targets as CI except the one skipped by name; root under its cap | the Makefile; `make check` and `CI=true make check` output; `root-check` showing 14 of 16 |
| 4. `make setup` installs every hook; `doctor` reports them, with Ollama's version | `make setup` output (step 5) |
| 5. The fetch reproduces every checksum from empty; an altered file fails by name | step 6 output |
| 6. The ledger exists, is checked, holds the $0.97 row; his balance before Phase 1's first paid call | `docs/spend-ledger.csv`; `make ledger-check`; C5 |
| 7. `ROADMAP.md`, `DATA-LICENSES.md`, the explainer, START HERE | the files (C4) |
| 8. Claude's `git commit` denied | the recorded denial (step 9) |
| 9. Nothing spent, no model called | the ledger's charges unchanged at $0.97; no model client exists in the code; the only network use is `make fetch`'s downloads and `doctor`'s version request to the local Ollama |

### 12a. The audit, 2026-12-05: all nine met

| DoD | Verdict | Evidence |
|---|---|---|
| 1 | **met** | 65 key-check tests (each provider's fake found; 14 near-misses pass; the report never holds the key); the by-hand check, step 5 (`.git/hooks/pre-commit` refused a staged fake, `.git/hooks/commit-msg` a fake message); CI's command in a throwaway repo, step 4 (`CI=true make keys` exit 2, the fake redacted). No fake was ever committed or pushed: `history` clean over every push since |
| 2 | **met** | CI's first run, on C2's push, green: `47543154244`. (The save point `4cb8c0a` held code too, but no workflow existed until C2, so it ran nothing.) |
| 3 | **met** | `make check` green locally with `doctor` and with `CI=true` (`SKIPPED in CI: doctor`); the same targets, now with `ledger-check` and `manifest-check`; root **14 of 16** |
| 4 | **met** | His `make setup` on his clone, step 5; **and on a fresh clone of the public repo** in the scratchpad (2026-12-05): no hooks before, `make setup` installed both, "doctor: hooks installed (pre-commit, commit-msg)", Ollama 0.40.17. The clone deleted |
| 5 | **met** | Step 6: from empty, "11 files, all checksums match (11 downloaded, 0 already present)"; one flipped bit failed by name and was not overwritten |
| 6 | **met** | `docs/spend-ledger.csv`: the $0.97 charge and the $10.85 starting balance (2026-12-05), before any Phase 1 call; `make ledger-check` in `make check` |
| 7 | **met** | `docs/ROADMAP.md`, `docs/DATA-LICENSES.md`, `docs/guardrails-explained.md` (he read it and answered its check), START HERE current |
| 8 | **met** | The denial, step 9 |
| 9 | **met** | Charges unchanged at $0.97; the workspace shows $0.00 spent; `pyproject.toml` has no dependency; the only network calls in `src/` are `fetch.py`'s two pinned sources and `doctor.py`'s version request to `localhost:11434` |

**Departures from this doc, all recorded where they happened:** the `assignment` rule's 20-character minimum (§4,
step 2); `test_doctor.py` and the caps-against-`03` test added to §8's list (steps 3, 7); `ledger-check`,
`manifest-check` and `fetch` added at steps 6-7, not step 4 (step 4); the HF `LICENSE` anchored by its git blob id
(§6, step 6); C2 and C3 pushed as they landed, and C4, C5 and the close in one commit (step 9); the workspace limit
$19, not $19.78 (step 10). **Spent by Phase 0: $0.**

## 13. Deliberately not in this phase

Everything on the scope doc's list, and also:
- **No pre-push hook** (§4). **No allowlist** (§4).
- **No console command** (§3).
- **No upgrade of uv** to 0.13 (§2).
- **No parsing of any downloaded file** (§6): not the label file's rows, not the patients, not the prompt. The first
  code that reads them is Phase 1's.
- **No `web/` and no Node** in CI.

## 14. What is uncertain, named

- **The key formats are documented, not guaranteed.** The patterns are as loose as they can be while still needing a
  provider's prefix. A RunPod key in its legacy format has no prefix, so only the `assignment` rule can see it, and
  only when it sits next to its variable name.
- **pre-commit 4.7.0 is newer than the 4.6.2 Horizon Compact read.** The `commit-msg` file passing is re-checked
  against its source in step 4, not assumed.
- **`raw.githubusercontent.com` for a 46 MB file.** The test download was a small file. If the large one fails or is
  throttled, the fallback is GitHub's contents API at the same commit, verified by the same blob id. Nothing else
  changes.
- **setup-uv v10.4.2 is a day old.** If its first CI run misbehaves, v10.4.1 is the fallback, one line in `ci.yml`.
- **The workspace's monthly limit** is read from Anthropic's docs; the Console's own labels may differ (scope doc,
  finding 3). He sees the real page in step 10.

## Sources checked live 2026-12-04

PyPI (pre-commit, ruff, mypy, pytest, uv); the GitHub API (tags and releases of `actions/checkout`,
`astral-sh/setup-uv` and `pre-commit/pre-commit-hooks`; the tree of `ncbi-nlp/TrialGPT` at `1b3242c`); the Hugging Face
API (the dataset's revision, files and gated status) and a download of the label file; `uv python list`; RunPod's API
key docs (`docs.runpod.io/get-started/api-keys`) and its scoped-keys post; OpenRouter's secret-formats guide
(`openrouter.ai/docs/guides/features/guardrails/secret-formats`); GitLab's merge request adding an Anthropic key rule
(`gitlab.com/gitlab-org/security-products/analyzers/secrets/-/merge_requests/319`).
