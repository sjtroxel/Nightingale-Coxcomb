# Phase 0 — Scaffold and Guardrails (v0.0)

> **Scope doc.** Written 2026-12-04, before any code, from `planning/05` §5 (Phase 0's row), `planning/09` §9-§10
> (the bootstrap and Phase 0's assignments), `planning/02` §2.1 and §3, `planning/03` §4.1 and §6, `planning/01` §6,
> and Horizon Compact's Phase 0 scope doc, Makefile, CI workflow and pre-commit config, read 2026-12-04.
> **APPROVED 2026-12-04 (his). CLOSED 2026-12-05**: DoD 1-9 met (the IMPLEMENTATION doc §12a). All five decisions made 2026-12-04: 1-4 as recommended; 5, the root kept
> uncluttered at 16 entries with the `benchmark/` and `demo/` layout. The planning patches decision 5 needs were
> applied the same day (`02` §3, `01` §6, `05` §3.1, `07` §14). The IMPLEMENTATION doc is written and approved after
> this one, immediately before step 1 is built.
>
> **Phase 0's two docs come first, then the build** (`planning/05` §5): the repo, its guards and its tooling must exist
> before anything else lands in it. The scope docs for Phases 1-7 follow the build, all of them before any Phase 1
> code, then the calendar check (`planning/05` §5.1).

## What this phase is for

A repo that can be built in without stopping to retrofit guardrails, with the one mistake that cannot be undone made
mechanically hard before any key exists.

**The mistake that cannot be undone** is an API key in a public commit (`planning/04` §4.3, `05` §3.1). A key pushed
to a public repo is exposed at once, and removing it from history does not un-expose it. The repo has been public
since its first commit, so the guard has to exist before the project's key does. Everything else in this phase is
ordinary setup and can be redone.

**The second thing it fixes in place is the inputs** (`05` §3.1, "pinned inputs with checksums"): NIH's files are
fetched by a script, pinned to a commit and a revision, and checksummed, so every later result can be traced to the
exact bytes it came from.

**The test of a good Phase 0 is negative** (Horizon Compact's test, kept): after it, no later phase stops to add a
lint config, CI, a dev runner, a guardrail, a doc convention or a ledger.

## Already done at the bootstrap (2026-12-03)

These are on `05`'s Phase 0 row but were done before this doc, by `09` §9. Recorded so this phase does not redo them:

- The public repo `sjtroxel/Nightingale-Coxcomb`, under the chosen name (`04` §6.3). `f48f5c4 bootstrap: guards`,
  then `ff5697d bootstrap: planning, claude.md, license, readme`.
- `CLAUDE.md` from `00` §10; `docs/planning/` copied in, with his disclosure line in its README; `LICENSE`.
- `.claude/settings.json` denying `git commit`, `git push` and `git tag` to Claude.
- `.gitignore` and a first `.pre-commit-config.yaml` (`detect-private-key`, `check-added-large-files`,
  `check-merge-conflict`).
- `docs/KNOWN-GAPS.md` with its START HERE block.

**What the bootstrap did not do:** install the hooks. **No hook is installed in this clone** (checked 2026-12-04:
`.git/hooks` holds only git's samples, and `pre-commit` is not on the machine), so both bootstrap commits went in
unchecked. Nothing in them needed a check, since they hold only docs and config, but **the guards in the first commit
have never run.**

## What this doc found while it was being written

1. **The bootstrap's key guard does not catch API keys.** `detect-private-key` (pre-commit-hooks v6.0.0, the version
   pinned here; read from its source on 2026-12-04) matches only PEM and SSH private-key headers, such as the
   RSA one (`BEGIN`, the key type, then `PRIVATE KEY`; *reworded 2026-12-05: the exact header, quoted here, tripped
   that same hook when this file was next committed*). An Anthropic key (`sk-ant-...`), an OpenRouter key or a Hugging Face token would pass
   it. So the first commit guards model files and private keys, not the secret this project actually holds, and
   `09` §9 step 2's "tested once with a fake key-shaped string" could not have passed with an API key. **The key
   check `02` §3 and `04` §4.3 describe still has to be built. It is this phase's first step** (decision 1).
2. **GitHub's own guard is on, as a second layer.** The repo's settings, read through the GitHub API on 2026-12-04:
   secret scanning **enabled**, push protection **enabled**. GitHub's pattern list includes an Anthropic API key
   (`anthropic_api_key`). *Whether push protection, not only alerting, covers that pattern is not confirmed* from
   its docs. Push protection works on GitHub's side at push time, so it is a backstop for the local check, not a
   replacement: a commit it refuses is still in the local history.
3. **The Console's workspace spend limit is monthly, not a project total.** Checked against Anthropic's docs on
   2026-12-04: a workspace can have its own spend limit, below the organization's, set in the Console, and a key can
   be confined to one workspace. That closes most of `09` F6's "to check, Phase 0". But the limit caps **monthly**
   spend, and this project runs across December and January, so a $19.78 limit would allow $19.78 in each month.
   **The limit is a per-month backstop. The ledger is still the only project-wide total** (`03` §4.1 item 1), and
   Phase 1's runner reads that ledger, not the workspace's limit.
4. **If his shared balance is already above $19.78, the balance alone is not a hard stop.** `03` §4.1 item 3 makes
   the $30 a hard stop by never loading the balance past about $19.78. The balance is shared with his other projects'
   keys (`09` F6), and its current size is unknown here. If it already holds more than the ceiling, the workspace's
   monthly limit and the ledger check carry the stop. Phase 0 records the starting balance, so this is known before
   Phase 1 spends anything.
5. **`02` §3's proposed layout would break a Horizon-Compact-sized root cap before Phase 7.** HC's cap was 16
   entries, and it finished at exactly 16. The layout proposed in `02` §3 (`src/`, `prompts/`, `data/`, `results/`,
   `demo/`, `web/`, `docs/`, `training/`), plus Phase 0's root files (`Makefile`, `pyproject.toml`, `uv.lock`,
   `DATA-LICENSES.md`, `.github/`, `tests/`) and the 7 entries already there, comes to **20**. Decision 5 settles
   it: the root stays at 16, by grouping, and `02` §3 and `01` §6 get dated patches.

## Delivers

In build order. Nothing here calls a model or spends money.

1. **The key check** (finding 1, decision 1): a check that refuses a commit containing a key-shaped string for each
   provider this project uses (Anthropic, OpenRouter, Hugging Face, GitHub; RunPod's format is checked in the
   IMPLEMENTATION doc), run as a pre-commit hook and in CI over every tracked file. Its tests prove it with **fake keys
   built at runtime from pieces**, so no key-shaped literal is ever committed: not in a test, not in a fixture, not in
   this doc's successors. A literal fake would trip this repo's own check, and maybe GitHub's push protection.
2. **The toolchain and dev runner:** `pyproject.toml` as the only tool config (ruff, strict mypy, pytest), `uv.lock`
   committed, a `Makefile` with `make help`, `make setup`, `make doctor`, `make check` and the targets `make check`
   runs. The package skeleton under `src/` with docstrings and no logic, and a `tests/` folder. **`make check` runs
   exactly what CI runs**, except one check CI skips by name (decision 2), so a green local check means a green
   check on GitHub.
3. **The full pre-commit set** (`02` §3, as Horizon Compact's): ruff format and lint (through `uv run`, so the hook,
   `make check` and CI use the one ruff version pinned in `uv.lock`), the key check, `detect-private-key`,
   `check-added-large-files`, `check-merge-conflict`, `check-toml`, `check-yaml`, `end-of-file-fixer`,
   `trailing-whitespace`. `pre-commit` itself arrives as a development dependency. **`make setup`** installs the hooks
   on a fresh clone; **`make doctor`** checks they are installed.
4. **The root cap** (`make root-check`, decision 5): **16 entries**, counting tracked and untracked-but-not-ignored
   paths, as Horizon Compact's did, so it holds before a commit and not only after one. Raised only for something
   that cannot live anywhere else, and then as a dated decision.
5. **CI:** one GitHub Actions workflow that runs `make check` on push to `main`, on pull requests, and by hand
   (Horizon Compact added the manual trigger after Musical Mycelium's push webhooks stopped arriving for hours during
   a GitHub incident, 2026-08-06). Actions pinned to
   exact versions, each checked against its live release page.
6. **The pinned fetch** (`02` §2.1, `01` §1-§2, decision 4): a script that downloads NIH's TrialGPT repo at commit
   `1b3242cd50c153a9c324661d4a0bd94fc68a4226` (2025-01-24; confirmed through the GitHub API on 2026-12-04, repo about
   38 MB) and the Hugging Face label file `ncbi/TrialGPT-Criterion-Annotations` at a pinned revision, into a
   gitignored folder under `benchmark/` (decision 5). A committed checksum file holds **the SHA-256 of each file the project uses, not of the
   downloaded archive**, because GitHub does not promise that an archive's bytes stay identical over time. A re-run
   from empty reproduces every checksum. A file that differs fails loudly and names itself.
7. **The spend ledger** (`03` §4.1 item 1, decision 3): one committed, machine-readable file under `docs/`, never at
   the root (decision 5), every provider in one
   place, one row per charge with its date, `03` §4 line, provider and source. **Its first row is the $0.97 already
   spent** on `08`'s review (OpenRouter, 2026-12-02). Then his starting Anthropic balance (step 9). `make check`
   validates it: every row well-formed, and the total under $30. Over $15, the check prints the re-plan warning
   without failing; over $30, it fails. **Enforcing the ledger before a paid batch is Phase 1's runner**, not this
   phase.
8. **The docs:** `docs/ROADMAP.md`, the version spine from `05` §5 with a status column and room for the split history,
   as Horizon Compact's was (`05` stays the design authority; the roadmap says where the build is against it).
   `docs/DATA-LICENSES.md` from `01` §6 (in `docs/`, not the root, decision 5), ClinicalTrials.gov's row still marked "terms not yet read". The
   KNOWN-GAPS START HERE block moved forward. A short plain-English explanation (the phase's third layer, `05` §5),
   covering what a pre-commit hook, CI, a pinned input and a checksum each do, and why this project needed them
   before any code.
9. **His, in parallel** (`03` §4.1 item 3, §6 check 3; `09` F6): in the Anthropic Console, prepaid credit with
   auto-reload off; **a workspace for this project**, with a monthly spend limit at the ceiling (about $19.78,
   finding 3); **a key of this project's own, in that workspace, created after the key check is installed**, stored
   outside the repo (Horizon Compact's way: read from `ANTHROPIC_API_KEY` or a hidden prompt, never written to a
   file); the balance read from the Console on the project's first day and entered in the ledger. Also his: claim
   `nightingale-coxcomb.vercel.app` (`09` §9 step 9).

**Ollama:** `05`'s row asks for Ollama reachable from WSL. *Checked 2026-12-04:* `localhost:11434` answers with
version **0.40.17**, as `02` §2.3 recorded. `make doctor` reports Ollama's version as one line, without failing on it
(decision 2), so a laptop where Ollama is closed for the evening can still commit.

## Explicitly not in this phase

- **Any model call**, paid or free, to any provider: no Anthropic call (not even the free model list or token
  counting), no inference on Ollama, no OpenRouter, no GPU. Asking Ollama for its version is not inference. The first
  model call is Phase 1's skeleton, which also checks live prices and model IDs.
- **The Anthropic SDK and `pydantic`**, and everything built on them: the model interface, the backends, raw-response
  storage, the runner and its spend checks. Phase 1. Each runtime dependency arrives with the code that uses it, as in
  Horizon Compact.
- **Anything read from the test set.** The fetch downloads and checksums NIH's files, which include the SIGIR test
  patients and the physicians' labels. It does not parse, print or build anything from them, and nothing in this
  phase sends any text to any model (`05` §2). Building the 210 prompts and the alignment review are Phase 2.
- **NIH's FTP files**, including `trial_info.json` (1.17 GB), which only the 4 missing test pairs might need. Phase 2,
  where those pairs are looked for (decision 4).
- **`prompts/`, the parser, the scorer and its 0.873 check.** Phase 1. Whether CI runs the fetch, which the scorer's
  check will need, is decided there. The fetch is written so CI can call it.
- **`web/`, the site, its checks in `make check`, and any Vercel deploy.** Phase 1. Only the placeholder claim is in
  this phase, and it is his.
- **ClinicalTrials.gov.** Phase 5.
- **Any change to Horizon Compact's or Musical Mycelium's repos.** They are read, not edited.

## Definition of done

1. **The key check refuses** a fake key-shaped string of each covered provider in staged content, and **CI's command
   fails** on one in a tracked file. It **passes** ordinary text, including words that start the same way. Shown by
   automated tests that build their fakes at runtime, and once by hand against the installed hook. **No fake key is
   ever pushed to the public repo:** CI's half is shown by running CI's exact command in a throwaway local repo, as
   Horizon Compact showed its path check.
2. **CI is green on the first push of Phase 0's code**, on the public repo.
3. **`make check` passes locally** and runs the same targets CI runs, except the one CI skips by name. The root is under
   its cap.
4. **`make setup` on a fresh clone installs every hook**, and `make doctor` reports them installed, with Ollama's
   version beside them.
5. **The fetch reproduces every checksum** on a second run into an empty download folder, and a deliberately altered file
   fails the check by name.
6. **The ledger exists**, `make check` validates it, and it holds the $0.97 row. His starting Anthropic balance is in it
   once step 9 is done. That step may land after the code, but **before Phase 1's first paid call**.
7. **`docs/ROADMAP.md`, `docs/DATA-LICENSES.md`, the plain-English explanation and the updated START HERE exist.**
8. **Claude's `git commit` is denied**, shown by an attempt in a session (the deny rule already exists; this shows it
   works).
9. **Nothing was spent and no model was called** by this phase.

## Prerequisites

- **Local tools, checked 2026-12-04:** `uv` 0.12.0 (the version Horizon Compact pinned in CI), Node 22.20.0 and npm
  11.6.2 (not needed until Phase 1), GNU Make 4.3, git 2.43.0, `gh` 2.45.0. System Python is 3.12.3. `uv` provisions
  the project's own Python, whose version the IMPLEMENTATION doc picks, checked live. WSL shows 7 GB of memory and 22
  cores. `pre-commit` arrives with the dev dependencies.
- **His, before step 1:** nothing. The repo and its remote exist. His step 9 runs alongside the build, with the key
  created only after step 1's hook is installed.

## Cost

**$0.** No model call, no rented machine. GitHub Actions runs free for public repos. The ledger's only row at the end
of the phase is the $0.97 spent before it.

## Known risks

- **Week 1 is the most loaded week of the plan** (`05` §5.1, `09` §11): Phase 0, seven scope docs, the calendar check
  and Phase 1. This phase has to stay small to leave room. Horizon Compact built its Phase 0 in one day (2026-10-03),
  with a harder guard than this one. Anything that tempts this phase to widen goes to a later phase's scope doc.
- **False positives push toward `--no-verify`** (Horizon Compact's lesson). A key check that blocks ordinary prose gets
  bypassed. So its patterns are provider-specific prefixes with a minimum length, not a generic "long random string"
  rule, and GitHub's push protection backs it up.
- **A fresh clone has no hooks.** Hooks are not cloned. `make setup` installs them, `CLAUDE.md` already says so, and
  under decision 2 `make check` fails locally if they are missing.
- **The fetch depends on two outside hosts.** If GitHub or Hugging Face moves or rewrites a file, the checksum
  catches it. Recovering is then a dated decision, never a silent re-pin.
- **The label file must be the one `07` was measured on.** `07`'s status line records it: revision
  `1cfcafde94a1560a33b4addc1638664fe28fc059`, file SHA-256 beginning `14c54718` and ending `4e5234` (measured
  2026-12-02). The fetch pins that revision, and the full SHA-256 it computes must match that prefix and suffix. If the
  revision is gone or the bytes differ, that is a dated decision before Phase 1, never a quiet re-pin, because every
  measured count in `01` and `07` came from those bytes. The IMPLEMENTATION doc also checks the file gives `01` §1's
  counts (1,015 rows, GPT-4 agreement 0.873). That check reads labels and GPT-4's answers only, never any arm's
  answers, so it stays inside `05` §2's rule.

## Decisions for him

Recommendations are Claude's; each decision is his. Decisions 1-4 were made 2026-12-04, all as recommended; each keeps
its original framing under *Was:* as the record.

1. **DECIDED 2026-12-04 (his): (a), a small standard-library script with its own tests.** *Was:* **How the key check
   is built.**
   - (a) **Recommended:** a small Python script in the repo, standard library only, run as a local pre-commit hook and
     by `make check` in CI, with its own tests. It is the shape Horizon Compact's name guard had. It is easy to
     explain line by line, and its patterns are this project's four providers and nothing else.
   - (b) `gitleaks`, an established secrets scanner with hundreds of patterns. It is broader, but it is a separate
     binary pinned in two places (the hook and CI), with its own allowlist format, and wider patterns mean more false
     positives (the risk above).
   - (c) GitHub's push protection alone. *Not recommended:* it works only at push, a refused commit stays in local
     history, and its coverage of Anthropic keys is not confirmed (finding 2).
2. **DECIDED 2026-12-04 (his): as recommended.** *Was:* **What `make check` and `make doctor` require locally.**
   - **Recommended, Horizon Compact's decision 5:** `make check` fails locally if the hooks are not installed, and CI
     skips that one check by name and prints that it did. **Ollama is reported by `make doctor`, never required by
     `make check`**: it is a Windows app that may be closed, and a commit should not wait on it. From Phase 1, the
     commands that use Ollama check for it themselves.
3. **DECIDED 2026-12-04 (his): (a), the balance readings in the committed ledger.** *Was:* **Whether his Anthropic
   balance goes in the public ledger.** `03` §4.1 says the ledger is committed and records the starting balance and
   every later reading. The repo is public, so that publishes his account's prepaid balance, a figure that also
   reflects his other projects' spending.
   - (a) **Recommended:** as written, the balance readings in the committed ledger. The figure is small and harmless,
     it is the evidence the $30 rule held, and no planning text changes.
   - (b) The committed ledger holds this project's charges only, and the balance readings go in a gitignored local
     file the runner also reads. This needs a dated patch to `03` §4.1.
4. **DECIDED 2026-12-04 (his): as recommended.** *Was:* **What the fetch covers in Phase 0.**
   - **Recommended:** NIH's repo at the pinned commit and the label file at the pinned revision, the two sources Phases
     1 and 2 need first. **The FTP's `trial_info.json` (1.17 GB) is added to the same script in Phase 2**, if the 4
     missing test pairs turn out to need it (`01` §2: they "probably" are there, *unverified*). The alternative is
     fetching it now, which means 1.17 GB on the laptop for 4 pairs that may resolve another way.
5. **The repo root. DECIDED 2026-12-04 (his): kept uncluttered, as in Horizon Compact and Musical Mycelium.** The
   reason is unchanged from 2026-07-29 (Musical Mycelium's `ROADMAP.md`): Patchwork Assurance and Heritage Odyssey
   each reached 26 root entries by accretion, with every addition looking reasonable when it was made. A cap makes the
   accretion visible, and a public repo's root is the first thing a reader sees. **A root entry is earned only if git
   needs it there, GitHub shows it from there, its tool cannot be configured from anywhere else, or the agent harness
   requires it** (Musical Mycelium's root-check test).

   **The layout, DECIDED 2026-12-04 (his), as proposed:** a cap of **16**, Horizon Compact's number, filled the way
   Horizon Compact's was. Ten entries must be at the root: `.claude/`, `.github/`, `.gitignore`,
   `.pre-commit-config.yaml`, `CLAUDE.md`, `LICENSE`, `README.md`, `Makefile`, `pyproject.toml`, `uv.lock`. Four are
   code and docs: `src/`, `tests/`, `docs/`, `web/` (reserved now, so the site's config files never land in the root;
   Musical Mycelium's largest single saving). **The last two are the project's two halves:**
   - **`benchmark/`** holds what `02` §3 spread over `prompts/`, `data/`, `results/` and `training/`: the versioned
     prompts, the input checksums (the downloads themselves in a gitignored folder inside it), the write-once raw
     responses, the results JSON, and the rented-GPU training script.
   - **`demo/`** holds the stories, the dated ClinicalTrials.gov snapshot and the demo records.

   That is 16 of 16 at v1.0, as Horizon Compact ended. A new root entry then means moving something out first, which
   is the point. Phase 0 itself reaches 14 (it creates `.github/`, `Makefile`, `pyproject.toml`, `uv.lock`, `src/`,
   `tests/` and `benchmark/`). **Moved off the root:** `DATA-LICENSES.md` to `docs/` (Musical Mycelium kept it at the
   root; by the test above it does not need to be there, and the README links to it), and the spend ledger to
   `docs/`. *The alternative,* one folder for both halves (as Horizon Compact's `experiment/`), leaves one spare slot
   but hides the two-halves shape a reader should see first.

   **Dated patches this needs, applied 2026-12-04:** `02` §3 (the layout bullet, and `DATA-LICENSES.md` "at the
   root"), `01` §6 (where the licenses file lives), and the prompts' path in `05` §3.1 and `07` §14 (`prompts/` to
   `benchmark/prompts/`). **In the build, not now:** `.gitignore`'s `data/raw/`,
   `data/cache/`, `models/` and `training/out/` lines move to the new folders (the IMPLEMENTATION doc writes them).

## Left for the IMPLEMENTATION doc

The Python version, read live, with an upper bound in `requires-python` (Musical Mycelium's lesson, kept by Horizon
Compact); every tool and action version, each checked against its live registry; the package and command names; the
key check's exact patterns, its minimum lengths and how its tests assemble fakes; the folders inside `benchmark/` and
`demo/`, and the `.gitignore` lines that follow them (decision 5); the ledger's format, location and columns; the checksum file's location; the Hugging
Face revision hash and the count check; the fetch's download method and whether it keeps the whole NIH repo or only
the files the project reads; the Makefile's targets; the order of his commits, with the exact files in each; the
plain-English explanation's file and topic.
