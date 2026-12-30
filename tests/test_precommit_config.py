"""The pre-commit fixers never touch a write-once record (Phase 1 scope doc amendment item 9).

``end-of-file-fixer`` and ``trailing-whitespace`` rewrite the files they are given. A hook pass on
2026-12-06 stripped a trailing blank line from ``docs/planning/08b``, the outside review's raw record. A raw
reply has the same exposure, so both fixers exclude every write-once record, and this test fails if either
exclusion goes.

The file is read as text: the project has no YAML parser among its dependencies, and the shape checked here
(a hook's ``- id:`` line followed by its ``exclude:`` line) is simple enough to read directly.
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / ".pre-commit-config.yaml"

FIXERS = ("end-of-file-fixer", "trailing-whitespace")
# Paths that must be excluded, and one that must not be (so an exclusion of everything fails too).
RECORDS = (
    "benchmark/runs/dev/skeleton/trec-20211__NCT01234567__inc.reply.json",
    "demo/snapshots/NCT01234567.json",
    "demo/finder/snapshot/2026-12-28/studies-1.json",  # the trial finder's copy (Phase 6.5 step 2)
    "docs/planning/08b-REVIEW-RAW-gemini-4-carbon.md",
    "docs/phases/evidence/phase-1/models-check.json",  # written read-only by `models-check` (2026-12-07)
    "benchmark/testset/trials-from-trial-info-v1.json",  # write-once and hashed (Phase 2, 2026-12-09)
    "benchmark/testset/testset-v1.jsonl",  # the test set's calls, Phase 2 step 2
    "docs/phases/evidence/phase-2.5/pilot-summary.json",  # written read-only, once (2026-12-11)
    "benchmark/settings/eval-v1.toml",  # the official settings, written read-only, once (2026-12-11)
    "docs/phases/evidence/phase-2.5/review/test-call.raw.json",  # `review.py`'s saved replies (2026-12-13)
    "docs/phases/evidence/phase-2.5/review/review.meta.json",
    "docs/phases/evidence/phase-2.5/review/review.md",
    "benchmark/lock.json",  # the lock, written read-only, once (tag day, 2026-12-14)
    "benchmark/lock-scoring.json",  # the scoring lock, written read-only, once (2026-12-16)
    "benchmark/lock-scoring-2.json",  # a later scoring lock, the same
    "benchmark/results/eval-v1.json",  # the official results, checked byte for byte (2026-12-16)
    "benchmark/results/eval-v1-extras.json",
    "docs/phases/evidence/phase-3/record-checks.md",  # written read-only, once (2026-12-16)
    "docs/phases/evidence/phase-3/summary.md",  # the reveal's summary, written read-only, once
    "benchmark/arm5/held-out-v1.toml",  # Phase 4's draws, written once and hashed (2026-12-17)
    "benchmark/arm5/order-training-v1.txt",
    "benchmark/arm5/order-validation-v1.txt",
    "benchmark/arm5/addendum-1.toml",  # the arm-5 addendum's stages
    "benchmark/arm5/addendum-2.toml",
    "benchmark/arm5/addendum-3.toml",
    "benchmark/lock-arm5-1.json",  # the stage locks
    "benchmark/lock-arm5-1-2.json",
    "benchmark/lock-arm5-2.json",
    "docs/phases/evidence/phase-4/timing.json",
    "docs/phases/evidence/phase-4/timing.md",
    "docs/phases/evidence/phase-4/measurements.json",
    "benchmark/runs/dev/arm5-timing-p4/invocation-1.json",  # the parallel runner's wall clock
    # Phase 4 Part 2 (2026-12-18): the teacher's and arm 5's results, tables, summaries, stage 3's inputs.
    "benchmark/results/eval-v1-teacher.json",
    "benchmark/results/eval-v1-teacher-extras.json",
    "benchmark/results/eval-v1-arm5.json",
    "benchmark/results/eval-v1-arm5-extras.json",
    "docs/phases/evidence/phase-4/record-checks-teacher.md",
    "docs/phases/evidence/phase-4/summary-teacher.md",
    "docs/phases/evidence/phase-4/record-checks-arm5.md",
    "docs/phases/evidence/phase-4/summary-arm5.md",
    "docs/phases/evidence/phase-4/arm5-export.json",
    "docs/phases/evidence/phase-4/rentals.json",
    "docs/phases/evidence/phase-4/training/losses.json",
    "docs/phases/evidence/phase-4/training/MERGE-RECORD.json",
    "docs/phases/evidence/phase-4/training/summary.json",
    "docs/phases/evidence/phase-4/training/pip-freeze-train.txt",
    "benchmark/lock-arm5-3.json",  # stage 3's lock
)
NOT_A_RECORD = "docs/KNOWN-GAPS.md"


def hook_excludes(text: str) -> dict[str, str | None]:
    """Each hook id mapped to its ``exclude`` pattern, or None when it has none."""
    excludes: dict[str, str | None] = {}
    current: str | None = None
    for line in text.splitlines():
        hook = re.match(r"\s*- id:\s*(\S+)", line)
        if hook:
            current = hook.group(1)
            excludes[current] = None
            continue
        exclude = re.match(r"\s*exclude:\s*(\S+)\s*$", line)
        if exclude and current is not None:
            excludes[current] = exclude.group(1)
    return excludes


def test_both_fixers_exclude_every_write_once_record() -> None:
    excludes = hook_excludes(CONFIG.read_text(encoding="utf-8"))
    for fixer in FIXERS:
        assert fixer in excludes, f"{fixer} is not in the pre-commit config"
        pattern = excludes[fixer]
        assert pattern is not None, f"{fixer} has no exclude: it could rewrite a raw record"
        for record in RECORDS:
            assert re.search(pattern, record), f"{fixer} does not exclude {record}"
        assert not re.search(pattern, NOT_A_RECORD), f"{fixer} excludes ordinary docs too"


def test_only_the_demos_snapshot_and_runs_are_exempt_from_the_size_limit() -> None:
    """The snapshots and the runs of the demo, the finder and the situation box are committed raw."""
    pattern = hook_excludes(CONFIG.read_text(encoding="utf-8"))["check-added-large-files"]
    assert pattern == "^demo/(snapshot|runs|finder/(snapshot|runs)|situation/(requests|runs))/"
    assert re.search(pattern, "demo/snapshot/2026-12-22/all-1.json")
    assert re.search(pattern, "demo/runs/build-1/judgment-1.requests.json")
    assert re.search(pattern, "demo/finder/runs/dev-1/write-1.requests.json")
    assert not re.search(pattern, "demo/finder/trials/NCT01234567.json")
    for path in ("demo/selection/all.json", "demo/split/NCT01234567.json", "benchmark/demo/x.json"):
        assert not re.search(pattern, path), path


def test_the_reader_sees_a_missing_exclusion() -> None:
    text = "  - id: end-of-file-fixer\n  - id: trailing-whitespace\n    exclude: ^x/\n"
    assert hook_excludes(text) == {"end-of-file-fixer": None, "trailing-whitespace": "^x/"}
