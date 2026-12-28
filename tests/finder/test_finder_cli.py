"""``python -m nightingale_coxcomb.finder``: ``check`` passes on what is committed, and fails on a change."""

from __future__ import annotations

from pathlib import Path

import pytest

from nightingale_coxcomb.finder import cancers, cli, expected


def test_check_passes_on_the_committed_files(capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(["check"]) == 0
    assert "expected.json: equals the rebuild" in capsys.readouterr().out


def test_check_fails_when_the_answers_are_not_what_the_rules_say(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(expected, "expected_bytes", lambda _: b"{}")
    assert cli.main(["check"]) == 1
    assert "FAILED" in capsys.readouterr().err


def test_a_refusal_is_one_line_and_no_traceback(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    def refuse() -> cancers.Cancers:
        raise cancers.CancersError("cannot read it")

    monkeypatch.setattr(cli, "load_cancers", refuse)
    assert cli.main(["check"]) == 1
    assert capsys.readouterr().err == "finder check: cannot read it\n"
