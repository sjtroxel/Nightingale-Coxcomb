"""The terms guard: no ClinicalTrials.gov text in the repo before its terms are read and recorded.

Phase 5 Part A IMPLEMENTATION doc §5: "a test fails if any file exists under ``demo/snapshot/`` and
``DATA-LICENSES.md`` has no dated ClinicalTrials.gov terms entry. It makes 'read before the first commit
of trial text' a check, not a promise." The entry is the heading
``## ClinicalTrials.gov's terms, read YYYY-MM-DD``.

The rule is tested on temporary trees in both directions, so the guard is not vacuous while ``demo/`` does not
exist yet; then it is applied to the repository itself.
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

TERMS_HEADING = re.compile(
    r"^## ClinicalTrials\.gov's terms, read \d{4}-\d{2}-\d{2}$", re.MULTILINE
)


def terms_problem(root: Path) -> str | None:
    """Return why the tree breaks the guard, or None when it keeps it."""
    snapshot = root / "demo" / "snapshot"
    files = [p for p in snapshot.rglob("*") if p.is_file()] if snapshot.is_dir() else []
    if not files:
        return None
    licenses = root / "docs" / "DATA-LICENSES.md"
    text = licenses.read_text(encoding="utf-8") if licenses.is_file() else ""
    if TERMS_HEADING.search(text):
        return None
    return (
        f"{len(files)} file(s) under demo/snapshot/, but docs/DATA-LICENSES.md has no "
        '"## ClinicalTrials.gov\'s terms, read YYYY-MM-DD" entry'
    )


def _tree(tmp_path: Path, *, snapshot_file: bool, heading: str | None) -> Path:
    (tmp_path / "docs").mkdir()
    body = "# Data licenses\n\n" + (f"{heading}\n\nquoted terms\n" if heading else "")
    (tmp_path / "docs" / "DATA-LICENSES.md").write_text(body, encoding="utf-8")
    if snapshot_file:
        folder = tmp_path / "demo" / "snapshot" / "2026-12-22"
        folder.mkdir(parents=True)
        (folder / "nb.json").write_text("{}", encoding="utf-8")
    return tmp_path


def test_no_snapshot_needs_no_entry(tmp_path: Path) -> None:
    assert terms_problem(_tree(tmp_path, snapshot_file=False, heading=None)) is None


def test_snapshot_without_entry_fails(tmp_path: Path) -> None:
    problem = terms_problem(_tree(tmp_path, snapshot_file=True, heading=None))
    assert problem is not None and "demo/snapshot/" in problem


def test_snapshot_with_undated_entry_fails(tmp_path: Path) -> None:
    tree = _tree(tmp_path, snapshot_file=True, heading="## ClinicalTrials.gov's terms, read soon")
    assert terms_problem(tree) is not None


def test_snapshot_with_dated_entry_passes(tmp_path: Path) -> None:
    tree = _tree(
        tmp_path, snapshot_file=True, heading="## ClinicalTrials.gov's terms, read 2026-12-21"
    )
    assert terms_problem(tree) is None


def test_the_repository_keeps_the_guard() -> None:
    assert terms_problem(ROOT) is None


def test_the_terms_are_recorded() -> None:
    """Read 2026-12-21 (Part A step 1); the entry stays for as long as the repo holds any trial text."""
    text = (ROOT / "docs" / "DATA-LICENSES.md").read_text(encoding="utf-8")
    assert TERMS_HEADING.search(text)
