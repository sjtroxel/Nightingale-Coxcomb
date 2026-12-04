"""The key check's git modes, against temporary repositories made by the tests.

Each test builds its own throwaway repo under pytest's temporary directory, isolated from his git config, and
commits there through `subprocess`. Nothing here touches this project's repository or any remote.
"""

from __future__ import annotations

import os
import subprocess
from collections.abc import Iterator
from pathlib import Path

import pytest

from nightingale_coxcomb import keycheck
from tests import fakes

CLEAN_TEXT = "Nothing secret here.\nThe key lives in his local environment, never in a file.\n"


@pytest.fixture(autouse=True)
def isolated_git(tmp_path_factory: pytest.TempPathFactory) -> Iterator[None]:
    """No global or system git config, no hooks, no signing: each repo behaves the same on any machine."""
    home = tmp_path_factory.mktemp("home")
    saved = {k: os.environ.get(k) for k in ("GIT_CONFIG_GLOBAL", "GIT_CONFIG_NOSYSTEM", "HOME")}
    os.environ["GIT_CONFIG_GLOBAL"] = os.devnull
    os.environ["GIT_CONFIG_NOSYSTEM"] = "1"
    os.environ["HOME"] = str(home)
    yield
    for key, value in saved.items():
        if value is None:
            os.environ.pop(key, None)
        else:
            os.environ[key] = value


def git(repo: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid", "-c", "commit.gpgsign=false",
         *args],
        cwd=repo, check=True, capture_output=True,
    )  # fmt: skip


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    path = tmp_path / "repo"
    path.mkdir()
    git(path, "init", "-q", "-b", "main")
    return path


def write(repo: Path, name: str, text: str) -> None:
    file = repo / name
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(text)


def commit_all(repo: Path, message: str) -> None:
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "--no-verify", "-m", message)


def rules(result: keycheck.Result) -> list[str]:
    return [f.rule for f in result.findings]


# --- staged ------------------------------------------------------------------


def test_staged_refuses_a_key_in_staged_content(repo: Path) -> None:
    write(repo, "config.py", "KEY = '" + fakes.anthropic() + "'\n")
    git(repo, "add", "config.py")
    result = keycheck.scan_staged(repo)
    assert rules(result) == ["anthropic"]
    assert result.findings[0].location == "config.py"


def test_staged_reads_the_index_not_the_working_tree(repo: Path) -> None:
    write(repo, "a.txt", fakes.openrouter() + "\n")
    git(repo, "add", "a.txt")
    write(
        repo, "a.txt", CLEAN_TEXT
    )  # cleaned in the working tree only; the commit would still hold the key
    assert rules(keycheck.scan_staged(repo)) == ["openrouter"]

    write(repo, "b.txt", CLEAN_TEXT)
    git(repo, "add", "b.txt")
    write(
        repo, "b.txt", fakes.runpod()
    )  # a key only in the working tree is not what the commit holds
    assert "runpod" not in rules(keycheck.scan_staged(repo))


def test_staged_passes_clean_content_and_ignores_deletions(repo: Path) -> None:
    write(repo, "old.txt", CLEAN_TEXT)
    commit_all(repo, "first")
    write(repo, "new.txt", CLEAN_TEXT)
    git(repo, "add", "new.txt")
    git(repo, "rm", "-q", "old.txt")
    result = keycheck.scan_staged(repo)
    assert result.findings == []
    assert result.scanned == 1


def test_staged_scans_a_renamed_file(repo: Path) -> None:
    write(repo, "notes.txt", fakes.huggingface() + "\n")
    commit_all(repo, "first")
    git(repo, "mv", "notes.txt", "renamed.txt")
    assert rules(keycheck.scan_staged(repo)) == ["huggingface"]


def test_staged_skips_a_binary_file_and_says_so(repo: Path) -> None:
    (repo / "blob.bin").write_bytes(b"\x00\x01" + fakes.anthropic().encode())
    git(repo, "add", "blob.bin")
    result = keycheck.scan_staged(repo)
    assert result.skipped_binary == ["blob.bin"]


# --- message -------------------------------------------------------------------


def test_message_refuses_a_key_in_a_commit_message(tmp_path: Path) -> None:
    message = tmp_path / "COMMIT_EDITMSG"
    message.write_text("phase 0: add config\n\nkey was " + fakes.github_classic() + "\n")
    result = keycheck.scan_message(message)
    assert rules(result) == ["github"]
    assert result.findings[0].line == 3


def test_message_passes_a_clean_message(tmp_path: Path) -> None:
    message = tmp_path / "COMMIT_EDITMSG"
    message.write_text("phase 0: key check and its tests\n")
    assert keycheck.scan_message(message).findings == []


def test_message_with_no_file_is_an_error(tmp_path: Path) -> None:
    with pytest.raises(keycheck.KeyCheckError):
        keycheck.scan_message(tmp_path / "missing")


# --- tracked -----------------------------------------------------------------


def test_tracked_finds_a_key_in_a_staged_new_file(repo: Path) -> None:
    write(repo, "clean.md", CLEAN_TEXT)
    commit_all(repo, "first")
    write(repo, ".env.local.example", fakes.assignment_env() + "\n")
    git(repo, "add", ".env.local.example")
    assert rules(keycheck.scan_tracked(repo)) == ["assignment"]


def test_tracked_ignores_untracked_files(repo: Path) -> None:
    write(repo, "clean.md", CLEAN_TEXT)
    commit_all(repo, "first")
    write(repo, "untracked.txt", fakes.anthropic())
    assert keycheck.scan_tracked(repo).findings == []


def test_tracked_finds_a_key_in_a_path(repo: Path) -> None:
    write(repo, f"dir/{fakes.huggingface()}.txt", CLEAN_TEXT)
    git(repo, "add", "-A")
    (finding,) = keycheck.scan_tracked(repo).findings
    assert finding.rule == "huggingface"
    assert finding.location.startswith("path ")


# --- history -----------------------------------------------------------------


def test_history_finds_a_key_committed_then_deleted(repo: Path) -> None:
    write(repo, "clean.md", CLEAN_TEXT)
    commit_all(repo, "first")
    write(repo, "oops.py", "TOKEN = '" + fakes.anthropic_admin() + "'\n")
    commit_all(repo, "second")
    git(repo, "rm", "-q", "oops.py")
    commit_all(repo, "third: removed it")

    assert keycheck.scan_tracked(repo).findings == []  # today's files are clean...
    result = keycheck.scan_history(
        repo
    )  # ...but the key is still in the history, and a push would publish it
    assert rules(result) == ["anthropic"]
    assert result.findings[0].location.endswith("(oops.py)")


def test_history_finds_a_key_in_a_commit_message(repo: Path) -> None:
    write(repo, "clean.md", CLEAN_TEXT)
    commit_all(repo, "pasted by mistake: " + fakes.openrouter())
    (finding,) = keycheck.scan_history(repo).findings
    assert finding.rule == "openrouter"
    assert finding.location.startswith("commit ")


def test_history_finds_a_key_in_an_annotated_tag_message(repo: Path) -> None:
    write(repo, "clean.md", CLEAN_TEXT)
    commit_all(repo, "first")
    git(repo, "tag", "-a", "v0", "-m", "release " + fakes.runpod())
    (finding,) = keycheck.scan_history(repo).findings
    assert finding.rule == "runpod"
    assert finding.location.startswith("tag ")


def test_history_finds_a_key_on_another_branch(repo: Path) -> None:
    write(repo, "clean.md", CLEAN_TEXT)
    commit_all(repo, "first")
    git(repo, "switch", "-q", "-c", "side")
    write(repo, "side.txt", fakes.github_fine_grained())
    commit_all(repo, "side work")
    git(repo, "switch", "-q", "main")
    assert rules(keycheck.scan_history(repo)) == ["github"]


def test_history_passes_a_clean_history_and_an_empty_repo(repo: Path) -> None:
    assert keycheck.scan_history(repo).findings == []  # no commits yet
    write(repo, "clean.md", CLEAN_TEXT)
    commit_all(repo, "first")
    write(repo, "clean.md", CLEAN_TEXT + "more\n")
    commit_all(repo, "second")
    result = keycheck.scan_history(repo)
    assert result.findings == []
    # Two versions of the file and two commits, each scanned once.
    assert result.scanned == 4


# --- the command line -----------------------------------------------------------------


def test_main_exit_codes_and_redaction(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(repo)
    write(repo, "clean.md", CLEAN_TEXT)
    git(repo, "add", "-A")
    assert keycheck.main(["staged"]) == keycheck.EXIT_CLEAN
    assert "clean" in capsys.readouterr().out

    write(repo, "leak.txt", fakes.anthropic())
    git(repo, "add", "-A")
    assert keycheck.main(["staged"]) == keycheck.EXIT_FOUND
    captured = capsys.readouterr()
    assert "KEY FOUND [anthropic] leak.txt:1:" in captured.err
    assert fakes.anthropic() not in captured.err + captured.out
    assert fakes.BODY_MIXED[:12] not in captured.err + captured.out


def test_main_outside_a_repo_refuses_with_exit_2(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    outside = tmp_path / "not-a-repo"
    outside.mkdir()
    monkeypatch.chdir(outside)
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path))
    for mode in ("staged", "tracked", "history"):
        assert keycheck.main([mode]) == keycheck.EXIT_ERROR
    assert "COULD NOT RUN" in capsys.readouterr().err


def test_main_message_mode_needs_its_file(capsys: pytest.CaptureFixture[str]) -> None:
    assert keycheck.main(["message"]) == keycheck.EXIT_ERROR
    assert "COULD NOT RUN" in capsys.readouterr().err
