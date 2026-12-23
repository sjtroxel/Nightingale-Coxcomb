"""The checks on an explanation: what fails it, and what only warns."""

from __future__ import annotations

from typing import Any

import pytest

from nightingale_coxcomb.demo import explanations, requests
from tests.demo.run_fixtures import explanation_text, message

MODEL = "claude-haiku-5-5"
SOURCES = ["At least 1,000 units within 14 days", "Sam is nine.", "Sam had 2 doses."]


def check(
    label: str = requests.NOT_IN_THE_WAY,
    timing: bool = False,
    stop: str = "end_turn",
    model: str = MODEL,
    text: str | None = None,
    **changes: str,
) -> explanations.Explained:
    saved: dict[str, Any] = {
        "result": {
            "type": "succeeded",
            "message": message(
                text if text is not None else explanation_text(label, **changes), model, stop=stop
            ),
        }
    }
    return explanations.check_explanation(
        position=3, reply=saved, model=MODEL, label=label, timing=timing, sources=SOURCES
    )


def test_a_good_explanation_passes_with_no_warning() -> None:
    result = check()
    assert result.passed and result.warnings == () and result.grade is not None


@pytest.mark.parametrize(
    "result",
    [
        explanations.check_explanation(
            position=3, reply=None, model=MODEL, label="x", timing=False, sources=[]
        ),
        check(stop="max_tokens"),
        check(model="claude-sonnet-5-5"),
        check(text="not json"),
        check(text='{"label": "x", "means": "m", "story": "s"}'),
        check(text='{"label": "x", "means": "m", "story": "s", "ask": 1}'),
    ],
)
def test_a_reply_that_is_not_whole_fails(result: explanations.Explained) -> None:
    assert not result.passed and result.means is None


def test_the_label_must_be_the_one_given_capitals_aside() -> None:
    assert check(text=explanation_text("DOESN'T SEEM TO STAND IN THE WAY")).passed
    failed = check(text=explanation_text(requests.DOES_NOT_APPLY))
    assert failed.failures == ("label: not the one that was given",)


@pytest.mark.parametrize("part", ["means", "story"])
def test_a_blank_part_fails(part: str) -> None:
    result = check(**{part: "  "})  # type: ignore[arg-type]
    assert f"{part}: blank" in result.failures


@pytest.mark.parametrize(
    ("label", "timing", "needed"),
    [
        (requests.MAY_BE_IN_THE_WAY, False, True),
        (requests.NOT_SAID, False, True),
        (requests.NOT_IN_THE_WAY, True, True),
        (requests.NOT_IN_THE_WAY, False, False),
        (requests.DOES_NOT_APPLY, False, False),
        (requests.DOES_NOT_APPLY, True, False),
    ],
)
def test_when_a_question_is_needed(label: str, timing: bool, needed: bool) -> None:
    result = check(label=label, timing=timing, ask="")
    assert result.passed is not needed


def test_a_never_word_in_any_part_fails() -> None:
    for part in ("means", "story", "ask"):
        result = check(**{part: "Is Sam eligible for this?"})  # type: ignore[arg-type]
        assert result.failures == ('never word "eligible"',), part


def test_a_bare_trial_is_allowed() -> None:
    assert check(ask="Could you ask about this trial?").passed


def test_numbers_must_come_from_the_sources_with_or_without_commas() -> None:
    assert not check(means="It asks for 1000 units in 14 days and 2 doses.").warnings
    warned = check(means="It asks for 99 units in 1,001 days.")
    assert warned.passed and warned.warnings[0].endswith("1001, 99")


def test_the_warnings_for_grade_length_and_the_patient() -> None:
    long = (
        "Comprehensive immunophenotypic characterization establishes neuroblastoma involvement. "
        * 12
    )
    warned = check(means=long, story="The patient had surgery.")
    said = " | ".join(warned.warnings)
    assert warned.passed
    assert "above 8" in said and "more than 80" in said and 'says "the patient"' in said
