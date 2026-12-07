# The guardrails, explained

Written 2026-12-05, during Phase 0. What the project's guardrails protect, how each one works, what none of them can
do, and what to do when one blocks you. The design is in `docs/phases/phase-0-scaffold-and-guardrails.md`; the
as-built record is its IMPLEMENTATION doc.

## Why they came before any code

Three things can go wrong in this project that cannot be undone afterwards:

1. **A key gets published.** The repository has been public since its first commit. An API key that is committed is
   a key that is published: anyone can copy it before it is deleted, and deleting a file does not remove it from the
   history. Automated scanners watch public repositories for exactly this.
2. **The inputs change underneath the study.** The benchmark's files live on GitHub and Hugging Face. If NIH edits a
   file next month, a result measured on the old file and a re-run on the new one would disagree, and nobody could
   tell why.
3. **The money runs past $30.** Spending is spread across three providers. No single account shows the total.

Each guardrail below answers one of these. They had to exist before the code that could cause the problem.

## 1. The key check and the hooks

**What a git hook is.** A small program git runs at a set moment, such as just before a commit is made. If the
program fails, git stops. Hooks live in `.git/hooks/`, a folder git never copies, so **a fresh clone has no hooks**
until `make setup` installs them. The `pre-commit` tool manages them from one config file,
`.pre-commit-config.yaml`.

**What the key check looks for.** Each provider puts a fixed prefix on its keys: Anthropic's start `sk-ant-`,
OpenRouter's `sk-or-`, Hugging Face's `hf_`, GitHub's `ghp_` and its relatives, RunPod's `rpa_`. The check looks for
those prefixes followed by a long run of key characters. It also looks for any long value written right after a key's
variable name, such as `ANTHROPIC_API_KEY=`. There is no "any long random string" rule, because a check that raises
false alarms all day is a check people learn to skip.

**When it runs.**

| When | What it reads |
|---|---|
| Each commit (the `pre-commit` hook) | Every file being added or changed, read from what is staged, plus every file's name |
| Each commit message (the `commit-msg` hook) | The message |
| `make check`, locally and in CI | Every tracked file, then **every version of every file in the whole history** |

The history scan matters because a key committed and then deleted is still in the history, and still published.

**It never prints the key.** A report says the file, the line and the kind of key, then `sk-ant-[redacted]`. A key
printed into a terminal or a CI log would be a second leak.

**It fails closed.** If the check cannot run, for example outside a git repository, it refuses rather than passes.

**What the bootstrap's `detect-private-key` hook does not do.** It looks for private-key file headers (`-----BEGIN
... PRIVATE KEY-----`), not API keys. On 2026-12-05 it passed a file holding a fake Anthropic key that the key check
refused. That gap is why the key check exists.

## 2. CI and `make check`

**What CI is.** Continuous integration: GitHub runs a set of checks on its own machines every time code is pushed,
and shows a green or red mark. Here it runs one thing, `make check`: formatting and lint (ruff), strict type checking
(mypy), the tests, the key check over the whole history, the root-folder cap, the ledger check and the manifest check.

**Why it is the same command locally.** If the laptop and GitHub ran different checks, a green laptop would predict
nothing. The one difference is `doctor`, which checks that this clone's hooks are installed. A CI machine never has
hooks, so CI skips `doctor` and prints `SKIPPED in CI: doctor` by name, so the skip is never silent.

**What CI adds that the hooks cannot.** A hook can be skipped with `git commit --no-verify`. CI cannot: every push is
scanned on GitHub's side, history included. But CI runs after the push, so a key it finds is already public.

## 3. The pinned fetch and its hashes

**Pinning.** A link to a file "on `main`" gives whatever the file says today. A link that names one **commit** gives
the file exactly as it was at that commit, forever. Every URL in `benchmark/inputs/manifest.toml` names a commit (for
NIH's GitHub files) or a revision (for Hugging Face's). `make manifest-check` fails if any URL stops naming its pin,
so a later edit that points a URL at `main` turns CI red. This check reads the URLs, not the files: it fails even
when today's bytes still match, because a pin is a promise about tomorrow.

**A hash.** A hash is a fixed-length fingerprint computed from a file's bytes. Change one bit anywhere in the file and
the fingerprint changes completely. Two different files getting the same fingerprint by accident does not happen in
practice. So "the file's hash is X" is a short, checkable way to say "the file is exactly these bytes".

**A git blob id** is git's own fingerprint for one version of one file. Git computes it with SHA-1 over a short
header, the word `blob`, the file's size and a zero byte, followed by the file's bytes. GitHub shows these ids for
every file at every commit. That is useful here, because we could read each file's blob id from NIH's commit **before
downloading anything**. When our download hashes to the same blob id, its bytes are exactly what NIH's commit holds,
not merely what the server sent us. (On 2026-12-05, one flipped bit in a downloaded file changed its blob id from
`21ef0c00...` to `40b47306...`. Its size did not change at all, which is why a size check alone would have missed
it.)

**SHA-256** is the fingerprint the project uses everywhere else. It is the stronger of the two: SHA-1, under git's
blob ids, can be made to collide on purpose by someone with a large computing budget, and SHA-256 cannot, as far as
anyone knows. The blob id proves the download matches NIH's commit; the SHA-256 is the lasting record. Each file's SHA-256 was recorded in the manifest
only after the file had matched its blob id, or, for the physician labels, the SHA-256 that `planning/07` was measured
on.

**How `make fetch` uses them.** It downloads each file to a temporary `.part` file, checks its size, blob id and
SHA-256, and only then gives it its real name. A failed check deletes the `.part` file and stops. A file that is
already there is checked, and **never downloaded over**: if it no longer matches, the fetch fails and names it,
because a changed input is something to look at, not to quietly replace.

**The test set rule.** The fetch downloads the SIGIR test patients along with everything else, but it only hashes
them. It never opens or prints their contents. No model sees a test patient before `eval-v1` is tagged
(`planning/05` §2).

## 4. The spend ledger

`docs/spend-ledger.csv` holds every charge, from every provider, with its date and its budget line from
`planning/03` §4. It also holds balances read from the accounts. `make ledger-check` adds up the charges and shows
each line beside its cap. **It fails past $30.00. At $15.00 it prints the re-plan line and passes,** because the
re-plan point is a meeting, not a stop. It reads amounts as exact decimals: as ordinary computer floats, $0.97 +
$4.11 + $24.92 adds up to 30.000000000000004, just past the limit.

The ledger records spending; it does not prevent it. Preventing it is the runner's job from Phase 1: before any paid
batch, it projects the cost, checks the worst case against the balance, and asks for a typed yes.

## What none of this can do

- **Text typed into GitHub itself**, such as issues, pull requests or the repository description, never passes
  through git on the laptop, so no hook or CI check sees it.
- **A key from a provider not on the list**, or in a format none of the rules expect.
- **A key inside a binary file**, such as an image or a PDF. The key check reports binary files as not scanned.
- **A clone where `make setup` was never run.** It has no hooks. `make check` fails on `doctor` until setup runs.
- **A key that is not committed.** Pasting a key into a chat or a screenshot is outside git entirely.

## When something blocks you

- **The key check refuses a commit.** The message names the file, the line and the kind of key. Remove the key from
  the file and unstage it; the key belongs only in the local environment. The commit never happened, so the key
  never left the laptop. Never skip the hook to get past it.
- **`make check` or CI finds a key in the history.** It reached a commit. **Revoke it at the provider now,** before
  anything else, then deal with the history. If it was pushed, it is public.
- **A file hook says "files were modified by this hook".** It fixed trailing spaces or a missing final newline. Run
  `git add -A` and commit again.
- **`make fetch` says a file does not match.** Something changed it. If you know why, delete the file and run
  `make fetch` again. If you do not, find out before anything reads it.

## Commands

| Command | Does |
|---|---|
| `make setup` | Once per clone: installs the dependencies and the two hooks, then runs `doctor` |
| `make doctor` | Confirms the hooks are installed; reports Ollama's version (never a failure) |
| `make check` | Everything CI runs, plus `doctor` when not in CI |
| `make keys` | The key check over every tracked file, then the whole history |
| `make fetch` | Downloads the pinned inputs (about 60 MB; 56 MB in Phase 0, Punkt's data added in Phase 1) and verifies every hash |
| `make manifest-check` | The manifest is well formed and every URL names its pin (offline) |
| `make ledger-check` | The ledger's total against $30, and each line against its cap |

The code is in `src/nightingale_coxcomb/` (`keycheck.py`, `doctor.py`, `fetch.py`, `ledger.py`), standard library
only, so it runs before any other dependency is installed and a dependency update cannot break it.

## A short check

1. You run `git commit --no-verify` with a real key in a file. The hooks do not run. What catches it, and why is the
   key already a problem by then?
2. A teammate changes one URL in the manifest from the pinned commit to `main`, and the file there is identical
   today. What fails, and why is that the right outcome even though the bytes match?
3. The ledger total reaches $15.20 in the middle of Phase 3. Does `make check` turn red? What happens instead?
