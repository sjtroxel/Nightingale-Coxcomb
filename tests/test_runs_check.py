"""``runs-check`` in a temporary git repository: never the real one, never his identity (§5)."""

from __future__ import annotations

from pathlib import Path

import pytest

from nightingale_coxcomb.run import runs_check
from tests.runs import git

RECORD = "benchmark/runs/dev/skeleton/a__NCT00000001__inc.reply.json"
OTHER = "benchmark/runs/dev/skeleton/a__NCT00000002__inc.reply.json"


def repo_with(tmp_path: Path, *records: str) -> Path:
    git(tmp_path, "init", "-q", "-b", "main")
    (tmp_path / "README.md").write_text("hello\n")
    for record in records:
        write(tmp_path, record, f"{record}\n")
    git(tmp_path, "add", "-A")
    git(tmp_path, "commit", "-q", "-m", "start")
    return tmp_path


def write(repo: Path, relative: str, text: str) -> None:
    path = repo / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def commit(repo: Path, message: str = "change") -> None:
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", message)


def test_a_repository_with_no_commits_passes(tmp_path: Path) -> None:
    git(tmp_path, "init", "-q", "-b", "main")
    code, lines = runs_check.check(tmp_path)
    assert code == runs_check.EXIT_OK
    assert "no commits" in lines[0]


def test_added_records_pass_and_are_counted(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, RECORD)
    write(repo, OTHER, "two\n")
    commit(repo, "add another")
    code, lines = runs_check.check(repo)
    assert code == runs_check.EXIT_OK
    assert lines == ["runs-check: 2 tracked records, none modified or deleted, ever"]


def test_a_new_untracked_record_is_fine(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, RECORD)
    write(repo, OTHER, "new, not yet committed\n")
    assert runs_check.check(repo)[0] == runs_check.EXIT_OK


def test_a_new_staged_record_is_fine(tmp_path: Path) -> None:
    """A run's new records, staged before the commit, are an addition: the 2026-12-07 closing-commit bug."""
    repo = repo_with(tmp_path, RECORD)
    write(repo, OTHER, "new, staged, not yet committed\n")
    git(repo, "add", OTHER)
    assert runs_check.check(repo)[0] == runs_check.EXIT_OK


def test_a_record_renamed_and_staged_but_uncommitted_fails(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, RECORD)
    git(repo, "mv", RECORD, OTHER)
    code, lines = runs_check.check(repo)
    assert code == runs_check.EXIT_FAILED
    assert f"  working tree: {RECORD}" in lines


def test_a_record_modified_and_committed_fails(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, RECORD)
    write(repo, RECORD, "changed\n")
    commit(repo)
    code, lines = runs_check.check(repo)
    assert code == runs_check.EXIT_FAILED
    assert f"  in history: {RECORD}" in lines


def test_a_record_deleted_fails(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, RECORD)
    (repo / RECORD).unlink()
    commit(repo)
    code, lines = runs_check.check(repo)
    assert code == runs_check.EXIT_FAILED
    assert f"  in history: {RECORD}" in lines


def test_a_record_renamed_fails(tmp_path: Path) -> None:
    """A rename of a write-once record is a deletion of it: --no-renames makes git say so."""
    repo = repo_with(tmp_path, RECORD)
    git(repo, "mv", RECORD, OTHER)
    commit(repo, "rename")
    code, lines = runs_check.check(repo)
    assert code == runs_check.EXIT_FAILED
    assert f"  in history: {RECORD}" in lines


def test_a_record_modified_but_uncommitted_fails(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, RECORD)
    path = repo / RECORD
    path.chmod(0o644)
    path.write_text("changed, not committed\n")
    code, lines = runs_check.check(repo)
    assert code == runs_check.EXIT_FAILED
    assert f"  working tree: {RECORD}" in lines


def test_a_record_modified_and_staged_but_uncommitted_fails(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, RECORD)
    write(repo, RECORD, "staged\n")
    git(repo, "add", RECORD)
    code, lines = runs_check.check(repo)
    assert code == runs_check.EXIT_FAILED
    assert f"  working tree: {RECORD}" in lines


def test_a_record_deleted_in_the_working_tree_fails(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, RECORD)
    (repo / RECORD).unlink()
    assert runs_check.check(repo)[0] == runs_check.EXIT_FAILED


def test_files_outside_the_runs_folder_are_ignored(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, RECORD)
    write(repo, "README.md", "changed and committed\n")
    write(repo, "benchmark/runs-notes.md", "a sibling, not under benchmark/runs/\n")
    commit(repo)
    (repo / "README.md").unlink()
    commit(repo, "delete the readme")
    write(repo, "README.md", "modified again, uncommitted\n")
    code, _ = runs_check.check(repo)
    assert code == runs_check.EXIT_OK


def test_run_prints_and_returns_the_exit_code(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = repo_with(tmp_path, RECORD)
    assert runs_check.run(repo) == runs_check.EXIT_OK
    assert "1 tracked records" in capsys.readouterr().out
    write(repo, RECORD, "changed\n")
    commit(repo)
    assert runs_check.run(repo) == runs_check.EXIT_FAILED
    assert RECORD in capsys.readouterr().err


def test_a_folder_that_is_not_a_repository_is_exit_2(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    plain = tmp_path / "plain"
    plain.mkdir()
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path))  # git may not look above tmp_path
    assert runs_check.run(plain) == runs_check.EXIT_ERROR
    assert "COULD NOT RUN" in capsys.readouterr().err
