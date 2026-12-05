"""The doctor, against temporary repositories made by the tests, with a fake in place of Ollama.

No test here touches the network: every call passes a fake opener. Nothing touches this project's repository.
"""

from __future__ import annotations

import os
import stat
import subprocess
import sys
import urllib.error
from pathlib import Path

import pytest

from nightingale_coxcomb import doctor

HOOK_SCRIPT = b"#!/usr/bin/env bash\n" + doctor.HOOK_MARKER + b"\nexec true\n"


@pytest.fixture(autouse=True)
def isolated_git(tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch) -> None:
    """No global or system git config (a global core.hooksPath would change every answer here)."""
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("HOME", str(tmp_path_factory.mktemp("home")))
    monkeypatch.setenv("PRE_COMMIT_HOME", str(tmp_path_factory.mktemp("pre-commit-home")))


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    path = tmp_path / "repo"
    path.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=path, check=True)
    return path


def install(repo: Path, hook: str, content: bytes = HOOK_SCRIPT, executable: bool = True) -> None:
    script = repo / ".git" / "hooks" / hook
    script.write_bytes(content)
    script.chmod(0o755 if executable else 0o644)


class FakeOllama:
    """Stands in for the network. Records each call; answers with a body or raises."""

    def __init__(
        self, body: bytes | None = b'{"version":"0.40.17"}', error: Exception | None = None
    ):
        self.body = body
        self.error = error
        self.calls: list[tuple[str, float]] = []

    def __call__(self, url: str, timeout: float) -> bytes:
        self.calls.append((url, timeout))
        if self.error is not None:
            raise self.error
        assert self.body is not None
        return self.body


UNREACHABLE = FakeOllama(error=urllib.error.URLError("connection refused"))


# --- hooks -------------------------------------------------------------------


def test_fails_with_no_hooks(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert doctor.run(repo, FakeOllama()) == doctor.EXIT_HOOKS_MISSING
    err = capsys.readouterr().err
    assert "hooks not installed: run `make setup`" in err
    assert "pre-commit" in err
    assert "commit-msg" in err


def test_fails_with_one_hook_missing_and_names_it(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    install(repo, "pre-commit")
    assert doctor.run(repo, FakeOllama()) == doctor.EXIT_HOOKS_MISSING
    assert "(missing: commit-msg)" in capsys.readouterr().err


def test_passes_with_both_hooks(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    install(repo, "pre-commit")
    install(repo, "commit-msg")
    assert doctor.run(repo, FakeOllama()) == doctor.EXIT_OK
    assert "hooks installed (pre-commit, commit-msg)" in capsys.readouterr().out


def test_fails_on_a_hook_that_is_not_pre_commits(repo: Path) -> None:
    install(repo, "pre-commit")
    install(repo, "commit-msg", b"#!/bin/sh\n# a hand-written hook\nexit 0\n")
    assert doctor.run(repo, FakeOllama()) == doctor.EXIT_HOOKS_MISSING


def test_fails_on_gits_sample_hooks(repo: Path) -> None:
    """`git init` writes *.sample files; a sample copied into place is not pre-commit's hook."""
    hooks = repo / ".git" / "hooks"
    for hook in doctor.HOOK_TYPES:
        sample = hooks / f"{hook}.sample"
        if sample.exists():
            install(repo, hook, sample.read_bytes())
    assert doctor.missing_hooks(hooks) == list(doctor.HOOK_TYPES)


@pytest.mark.skipif(os.name != "posix", reason="the executable bit is a POSIX permission")
def test_fails_on_a_hook_that_is_not_executable(repo: Path) -> None:
    """Git silently skips a hook it cannot execute, so a hook without its executable bit guards nothing."""
    install(repo, "pre-commit")
    install(repo, "commit-msg", executable=False)
    assert not (repo / ".git" / "hooks" / "commit-msg").stat().st_mode & stat.S_IXUSR
    assert doctor.run(repo, FakeOllama()) == doctor.EXIT_HOOKS_MISSING


def test_follows_core_hooks_path(repo: Path) -> None:
    """With core.hooksPath set, git runs hooks from there, so hooks in .git/hooks do not count."""
    install(repo, "pre-commit")
    install(repo, "commit-msg")
    elsewhere = repo / "elsewhere"
    elsewhere.mkdir()
    subprocess.run(["git", "config", "core.hooksPath", str(elsewhere)], cwd=repo, check=True)
    assert doctor.run(repo, FakeOllama()) == doctor.EXIT_HOOKS_MISSING


def test_works_from_a_subdirectory(repo: Path) -> None:
    install(repo, "pre-commit")
    install(repo, "commit-msg")
    sub = repo / "src" / "deep"
    sub.mkdir(parents=True)
    assert doctor.run(sub, FakeOllama()) == doctor.EXIT_OK


def test_accepts_what_the_real_pre_commit_install_writes(repo: Path) -> None:
    """The marker must match the locked pre-commit's own hook script, not a copy of it written here."""
    subprocess.run(
        [sys.executable, "-m", "pre_commit", "install",
         "--hook-type", "pre-commit", "--hook-type", "commit-msg"],
        cwd=repo, check=True, capture_output=True,
    )  # fmt: skip
    assert doctor.run(repo, FakeOllama()) == doctor.EXIT_OK


def test_not_a_git_repository_exits_2(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    outside = tmp_path / "not-a-repo"
    outside.mkdir()
    # GIT_CEILING_DIRECTORIES stops git from finding a repository above the temporary directory.
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path))
    assert doctor.run(outside, FakeOllama()) == doctor.EXIT_ERROR
    assert "COULD NOT RUN" in capsys.readouterr().err


# --- Ollama ------------------------------------------------------------------


def test_reports_ollamas_version(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    doctor.run(repo, FakeOllama())
    assert "doctor: Ollama 0.40.17 at localhost:11434" in capsys.readouterr().out


def test_asks_the_version_endpoint_with_a_two_second_timeout() -> None:
    fake = FakeOllama()
    doctor.ollama_version(fake)
    assert fake.calls == [("http://localhost:11434/api/version", 2.0)]


@pytest.mark.parametrize(
    "fake",
    [
        UNREACHABLE,
        FakeOllama(error=TimeoutError("timed out")),
        FakeOllama(error=ConnectionResetError("reset")),
        FakeOllama(body=b"<html>not ollama</html>"),
        FakeOllama(body=b'{"status":"ok"}'),
        FakeOllama(body=b'{"version":""}'),
        FakeOllama(body=b'{"version":42}'),
        FakeOllama(body=b'["0.40.17"]'),
    ],
    ids=["refused", "timeout", "reset", "not-json", "no-version", "empty", "number", "list"],
)
def test_anything_but_a_version_is_not_reachable(fake: FakeOllama) -> None:
    assert doctor.ollama_version(fake) is None
    assert doctor.ollama_line(fake) == "doctor: Ollama not reachable (needed from Phase 1)"


def test_ollama_down_never_fails_the_doctor(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    install(repo, "pre-commit")
    install(repo, "commit-msg")
    assert doctor.run(repo, UNREACHABLE) == doctor.EXIT_OK
    assert "Ollama not reachable (needed from Phase 1)" in capsys.readouterr().out


def test_ollama_up_never_passes_missing_hooks(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert doctor.run(repo, FakeOllama()) == doctor.EXIT_HOOKS_MISSING
    out = capsys.readouterr().out
    assert "Ollama 0.40.17" in out  # reported even when the hooks fail


def test_main_runs_in_the_current_directory(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    install(repo, "pre-commit")
    install(repo, "commit-msg")
    monkeypatch.chdir(repo)
    assert doctor.main([], UNREACHABLE) == doctor.EXIT_OK
    assert "hooks installed" in capsys.readouterr().out
