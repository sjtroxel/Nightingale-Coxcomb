# Nightingale Coxcomb: the single entry point for routine tasks.
# `make help` lists targets. `make check` is what CI runs, except the one check CI skips by name.
#
# Phase 0's modules run as `python -m nightingale_coxcomb.<module>` (no console command yet; IMPLEMENTATION doc §3).

.DEFAULT_GOAL := help
.PHONY: help install setup fmt lint typecheck test score score-check results-check requests-check testset testset-check align-sheet align-status align-map align-check count-local count-local-check wording-check keys root-check ledger-check runs-check manifest-check lock-check lock-arm5-check arm5-draws arm5-draws-check arm5-addendum demo-check finder-live story-check known-answer-check web-check pages-check screens-check screens-all check-tests-1 check-tests-2 check-web check-rest deploy-check preview-check doctor check fetch

PY := uv run --no-sync python -m nightingale_coxcomb
ROOT_CAP := 16

help: ## List available targets
	@grep -hE '^[a-zA-Z0-9_-]+:.*?## ' $(MAKEFILE_LIST) \
		| awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[1m%-14s\033[0m %s\n", $$1, $$2}'

install: ## Create the venv and install exactly what uv.lock and web/package-lock.json name
	@command -v uv >/dev/null || { echo "uv is not installed: https://docs.astral.sh/uv/"; exit 1; }
	@command -v npm >/dev/null || { echo "npm is not installed: web/ needs Node 22 (https://nodejs.org/)"; exit 1; }
	uv sync --locked
	npm --prefix web ci

setup: install ## Once per clone: install the pre-commit and commit-msg hooks, then doctor
	uv run --no-sync pre-commit install
	@$(PY).doctor

fmt: ## Format and auto-fix the code
	uv run --no-sync ruff format src tests
	uv run --no-sync ruff check --fix src tests

lint: ## Check formatting and lint without modifying anything
	uv run --no-sync ruff format --check src tests
	uv run --no-sync ruff check src tests

typecheck: ## Run mypy (strict)
	uv run --no-sync mypy

test: ## Run the test suite
	uv run --no-sync pytest

# CI runs the suite in two jobs at once (see `check` below). The slowest files, about half of the time, are named here;
# the other job runs every file but these, so a new file is in it without being named anywhere.
SLOW_TESTS := $(addprefix tests/test_, $(addsuffix .py, assemble_part2 assemble pilot official part2_runs cli_bakeoff results cli))

check-tests-1: ## The slowest test files (one of CI's four jobs)
	uv run --no-sync pytest $(SLOW_TESTS)

check-tests-2: ## Every other test file (one of CI's four jobs)
	uv run --no-sync pytest $(addprefix --ignore=, $(SLOW_TESTS))

score: ## Re-score NIH's saved GPT-4 answers and write the two committed result files (after any instrument/ edit)
	@$(PY).score write

score-check: ## The committed result files equal what the scorer produces, byte for byte (inside check; CI runs it)
	@$(PY).score check

# Phase 3 (IMPLEMENTATION doc §10): passes and says so until the reveal writes the official results; after it,
# both files must equal a fresh build from the committed replies, byte for byte (Phase 6 builds on this).
results-check: ## The official results equal a fresh build from the committed replies (inside check; CI runs it)
	@$(PY).assemble check

# Phase 6 Part B (IMPLEMENTATION doc §8). Sends nothing. The link between testset-check and results-check.
requests-check: ## Every official request equals the one the frozen test set and settings make (inside check; CI runs it)
	@$(PY).requests_check

# Write-once: refuses to overwrite either file (a change is testset-v2). Sends nothing to any model.
testset: ## Build the test set once: benchmark/testset/testset-v1.jsonl and .toml (refuses to overwrite)
	@$(PY).testset build

testset-check: ## The committed test set equals what the builder makes, byte for byte (inside check; CI runs it)
	@$(PY).testset check

# Write-once: he fills the sheet in, so it refuses to overwrite it. Reads the label file's criterion texts, never a label.
align-sheet: ## Write the label-blind alignment review sheet once (refuses to overwrite his answers); prints counts only
	@$(PY).testset align-sheet

# Not in `check`: the sheet changed as he filled it in, and this prints the status of the answers, not a pass or fail
# of committed files. `align-check` below is the one inside `check`, once the map is written (Phase 2 step 3c).
align-status: ## Read the sheet back: refuses if anything but an answer line changed; counts of answers, never a reason
	@$(PY).testset align-status

# Write-once, like align-sheet: refuses if either file exists. Reads the answered sheet; sends nothing; prints counts only.
align-map: ## Write the alignment map and exclusions-v2.toml once from the answered sheet (refuses to overwrite either)
	@$(PY).testset align-map

# Rebuilds both in memory from the committed sheet, so CI needs only the inputs testset-check already reads.
align-check: ## The committed map and exclusions-v2.toml equal what the sheet and the rules make, byte for byte (inside check)
	@$(PY).testset align-check

# Write-once, local only (CI does not fetch the tokenizer or TREC). Sends nothing to any model: it reads the pinned tokenizer,
# the test set, TREC 2021 and the saved bake-off records, and counts. Not in `check`; `count-local-check` recomputes it.
count-local: ## Count every test and TREC prompt in Qwen3.5-4B's tokenizer, calibrated on the bake-off; write the evidence once
	@$(PY).testset count-local

count-local-check: ## The committed local token counts equal the recomputation, byte for byte (local only; not in check)
	@$(PY).testset count-local --check

wording-check: ## No never word (planning/06 4.1) in the site's own words, web/src/copy.json (inside check; CI runs it)
	@$(PY).wording check

keys: ## The key check over every tracked file, then every object in the history
	@$(PY).keycheck tracked
	@$(PY).keycheck history

# Counts tracked AND untracked-but-not-ignored paths, so the cap holds before a commit, not only after.
root-check: ## Fail if the repo root has grown past its cap
	@files=$$(git ls-files --cached --others --exclude-standard); \
	count=$$(echo "$$files" | awk -F/ 'NF==1' | sort -u | wc -l); \
	dirs=$$(echo "$$files" | awk -F/ 'NF>1 {print $$1}' | sort -u | wc -l); \
	total=$$((count + dirs)); \
	echo "repo root: $$count files + $$dirs dirs = $$total entries (cap $(ROOT_CAP))"; \
	[ "$$total" -le $(ROOT_CAP) ] || { echo "Root cap exceeded: relocate something before raising the cap."; exit 1; }

ledger-check: ## The spend ledger is well formed; its total against the $30 limit and each line's cap
	@$(PY).ledger

runs-check: ## No record under benchmark/runs/ was ever modified, deleted or retyped in git
	@$(PY).run.runs_check

manifest-check: ## The input manifest is well formed and every URL names its pin (offline, never downloads)
	@$(PY).fetch check

lock-check: ## The frozen files equal benchmark/lock.json; passes before a lock exists (inside check; CI runs it)
	@$(PY).run lock-check

# Phase 4 (its IMPLEMENTATION doc §5-§6). Read-only here; writing is `python -m nightingale_coxcomb.arm5 ... --write`.
# `arm5-draws` and `arm5-draws-check` read TREC 2021, which CI does not fetch, so they are not in `check`.
lock-arm5-check: ## The arm-5 stage locks match the tree; passes before any exists (inside check; CI runs it)
	@$(PY).arm5 lock-arm5-check

arm5-draws: ## The held-out slice and orderings as counts and first IDs (writes nothing)
	@$(PY).arm5 draws

arm5-draws-check: ## The committed draws equal a rebuild, byte for byte (local only: needs TREC)
	@$(PY).arm5 draws --check

arm5-addendum: ## The stage-1 addendum as it would be written (writes nothing)
	@$(PY).arm5 addendum --stage 1

# Phase 5 (Part A IMPLEMENTATION doc §4.3). Sends nothing and calls no model: it reads committed files alone.
demo-check: ## The demo's snapshot, selection and frozen stories agree, the finder's files, and the made-up situations (inside check; CI runs it)
	@$(PY).demo check
	@$(PY).finder check
	@$(PY).situation check

# Phase 6.5. Network, about a minute, writes nothing: for the phase's close and launch week, never in `check`.
finder-live: ## Every search of the trial finder and every trial, read now and compared with its snapshot (network; not in check)
	@$(PY).finder live

# Not in `check`: CI has no Punkt.
story-check: ## Punkt, run again, cuts each frozen story as its record has it (local only; not in check)
	@$(PY).demo story-check

# Not in `check`: CI does not fetch NIH's trial file (1.17 GB).
known-answer-check: ## The splitter's known answer equals a fresh extract from NIH's file (local only; not in check)
	@$(PY).demo splitter-known-answer --check

# Almost last in `check` on purpose: every Python-side check reports before it, so while a placeholder of his is still in
# web/src/copy.json (the Vitest test "his words are written" fails by design) the run stops at its last step.
web-check: ## The page: Prettier, strict TypeScript, Vitest, the production build and check-dist.mjs (inside check)
	npm --prefix web run check

# After web-check, which builds web/dist/.
pages-check: ## No never word and no tally in any built page, explanations included (inside check; CI runs it)
	@$(PY).pages check

# After web-check too. It needs Playwright's browser once a machine: npx --prefix web playwright install chromium-headless-shell
screens-check: ## Every page type at 12 screen sizes, by keyboard and on paper, in Chromium (inside check; CI runs it)
	@cd web && node scripts/screens.mjs chromium

# Slower, and Safari's engine needs system libraries: before a part of the site closes, not in `check`.
screens-all: ## The same in Chromium, Firefox and Safari's engine, with sheets of pictures in scratch/screens/
	@cd web && node scripts/screens.mjs chromium firefox webkit --shots=../scratch/screens

# Not in `check`: it runs the Vercel build (network) and needs the folder linked. It never deploys; it prints the
# command he types (Phase 1.5 IMPLEMENTATION doc §12.7).
deploy-check: ## Clean, pushed tree; the Vercel build; noindex, the policy and the commit in its output (never deploys)
	@$(PY).deploy check

# Phase 6.6: what only he can open, signed in to Vercel. It may show words still marked as drafts.
preview-check: ## The same for a protected preview: a clean commit, pushed or not (never deploys)
	@$(PY).deploy check --preview

doctor: ## Check the hooks are installed; report Ollama's version (never a failure)
	@$(PY).doctor

# CI never has the hooks, so `doctor` is skipped there BY NAME, and says so (scope doc, decision 2).
# Everything else is identical, so a green local `make check` predicts a green check on GitHub.
#
# Since 2026-12-30 CI runs it as four jobs at once, because one after another took it nine minutes: check-tests-1,
# check-tests-2, check-web and check-rest. They and `check` are made of the same two lists, and
# tests/test_ci_jobs.py fails if a check of `check` is in none of the four.
CHECK_REST := score-check results-check requests-check testset-check align-check wording-check keys root-check ledger-check runs-check manifest-check lock-check lock-arm5-check demo-check
CHECK_WEB := web-check pages-check screens-check

check-web: $(CHECK_WEB) ## The site's checks (one of CI's four jobs)

check-rest: lint typecheck $(CHECK_REST) ## Everything but the tests and the site (one of CI's four jobs)
	@echo "SKIPPED in CI: doctor (no hooks are installed on a CI runner, by design)"

check: lint typecheck test $(CHECK_REST) $(CHECK_WEB) ## Everything CI runs, plus doctor when not in CI
ifdef CI
	@echo "SKIPPED in CI: doctor (no hooks are installed on a CI runner, by design)"
else
	@$(PY).doctor
endif

# The one target that uses the network. CI never runs it in Phase 0 (whether it does is Phase 1's call).
fetch: ## Download the pinned inputs (about 60 MB) and verify every checksum; never overwrites a file
	@$(PY).fetch fetch
