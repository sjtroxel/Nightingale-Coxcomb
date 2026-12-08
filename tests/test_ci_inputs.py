"""What CI fetches, and which tests run there because of it (Phase 1.5 IMPLEMENTATION doc §12.6).

The workflow fetches each input in ``tests/inputs.py``'s ``IN_CI`` with ``fetch --only``; a test that needs
only those inputs runs in CI, and one that needs anything else is skipped there by name. These tests keep the
workflow and the constant equal, and pin both sides of the skip rule.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from tests import inputs

WORKFLOW = inputs.ROOT / ".github" / "workflows" / "ci.yml"


def test_the_workflow_fetches_exactly_the_inputs_ci_tests_rely_on() -> None:
    text = WORKFLOW.read_text(encoding="utf-8")
    fetched = set(re.findall(r"--only\s+([A-Za-z0-9_-]+)", text))
    assert fetched == set(inputs.IN_CI)


def test_the_workflow_fetches_before_make_check() -> None:
    text = WORKFLOW.read_text(encoding="utf-8")
    assert text.index("fetch --only") < text.index("run: make check")


def test_in_ci_a_test_needing_only_fetched_inputs_runs_and_fails_if_one_is_missing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("CI", "true")
    monkeypatch.setattr(inputs, "RAW", tmp_path)  # nothing is there
    # A skip would make this test skip rather than fail, so it is caught and turned into a failure: a CI that
    # skipped the known-answer checks must show red here, not grey.
    try:
        inputs.require(*sorted(inputs.IN_CI))
    except pytest.skip.Exception:
        pytest.fail("skipped in CI, though CI fetches every input it names")
    except pytest.fail.Exception as failed:
        assert "pinned inputs missing" in str(failed)
    else:
        pytest.fail("a missing input did not fail")


def test_in_ci_a_test_needing_any_other_input_is_skipped(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CI", "true")
    with pytest.raises(pytest.skip.Exception, match="SKIPPED in CI"):
        inputs.require(*sorted(inputs.IN_CI), "trec2021-queries")


def test_locally_a_missing_input_fails(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("CI", raising=False)
    monkeypatch.setattr(inputs, "RAW", tmp_path)
    with pytest.raises(pytest.fail.Exception, match="make fetch"):
        inputs.require("trec2021-queries")
