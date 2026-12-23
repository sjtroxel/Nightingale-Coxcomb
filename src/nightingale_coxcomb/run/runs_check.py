"""``runs-check``: no record under ``benchmark/runs/`` or ``demo/runs/`` was ever modified, deleted or
retyped in git.

Records are write-once on disk (``run/store.py``); this is the same rule held in the repository
(Phase 1 IMPLEMENTATION doc §5, scope decision 7), and it is part of ``make check``, so CI runs it:

- **History:** ``git log --no-renames --diff-filter=DMT --name-only --format=`` over both folders. Any path it
  lists is a failure. ``--no-renames`` makes a rename show as a deletion, which it is for a write-once record.
- **Working tree:** ``git diff --no-renames --diff-filter=DMT --name-only HEAD`` over both folders (staged or
  not). Any path is a failure: a committed record modified, deleted or retyped since ``HEAD``. New records,
  untracked or staged, are fine: adding is what a run does (without the filter a staged addition failed
  ``make check`` until committed; found and fixed 2026-12-08). ``--no-renames`` as above: an uncommitted
  ``git mv`` of a record is its deletion.

A repository with no commits passes. Exit codes, as ``ledger.py``'s: 0 passed, 1 failed, 2 could not run.
Standard library only.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path

EXIT_OK = 0
EXIT_FAILED = 1
EXIT_ERROR = 2

# The demo's runs (added 2026-12-23, Phase 5 Part B) are records under the same rule.
RUNS = ("benchmark/runs/", "demo/runs/")


class GitError(Exception):
    """git could not be run, or this is not a repository."""


def _git(args: Sequence[str], cwd: Path) -> tuple[int, str]:
    try:
        done = subprocess.run(
            ["git", *args], cwd=cwd, capture_output=True, text=True, timeout=120, check=False
        )
    except (OSError, subprocess.SubprocessError) as error:
        raise GitError(f"cannot run git: {error}") from error
    return done.returncode, done.stdout if done.returncode == 0 else done.stderr


def _lines(text: str) -> list[str]:
    return sorted({line for line in text.splitlines() if line})


def check(cwd: Path) -> tuple[int, list[str]]:
    """The exit code and the lines to print for the repository at ``cwd``."""
    code, out = _git(["rev-parse", "--is-inside-work-tree"], cwd)
    if code != 0:
        raise GitError(f"{cwd} is not a git repository: {out.strip()}")
    code, _ = _git(["rev-parse", "--verify", "--quiet", "HEAD"], cwd)
    if code != 0:
        return EXIT_OK, ["runs-check: no commits yet, nothing to check"]

    code, out = _git(
        ["log", "--no-renames", "--diff-filter=DMT", "--name-only", "--format=", "--", *RUNS], cwd
    )
    if code != 0:
        raise GitError(f"git log failed: {out.strip()}")
    in_history = _lines(out)

    code, out = _git(
        ["diff", "--no-renames", "--diff-filter=DMT", "--name-only", "HEAD", "--", *RUNS], cwd
    )
    if code != 0:
        raise GitError(f"git diff failed: {out.strip()}")
    in_tree = _lines(out)

    problems: list[str] = []
    if in_history:
        problems.append("runs-check FAILED: committed records were modified, deleted or retyped:")
        problems.extend(f"  in history: {path}" for path in in_history)
    if in_tree:
        problems.append("runs-check FAILED: tracked records differ from HEAD in the working tree:")
        problems.extend(f"  working tree: {path}" for path in in_tree)
    if problems:
        return EXIT_FAILED, problems

    code, out = _git(["ls-files", "--", *RUNS], cwd)
    if code != 0:
        raise GitError(f"git ls-files failed: {out.strip()}")
    tracked = len(_lines(out))
    return EXIT_OK, [f"runs-check: {tracked} tracked records, none modified or deleted, ever"]


def run(cwd: Path) -> int:
    try:
        code, lines = check(cwd)
    except GitError as error:
        print(f"runs-check COULD NOT RUN: {error}", file=sys.stderr)
        return EXIT_ERROR
    for line in lines:
        print(line, file=sys.stderr if code else sys.stdout)
    return code


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m nightingale_coxcomb.run.runs_check",
        description="Fail if any record under benchmark/runs/ or demo/runs/ was modified or deleted.",
    )
    parser.add_argument("--repo", type=Path, default=Path(), help="the repository (default: .)")
    return run(parser.parse_args(argv).repo)


if __name__ == "__main__":
    sys.exit(main())
