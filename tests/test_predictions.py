"""A prediction carries a label if and only if it is ``ok``; sentence IDs are read only from a good triple.

Every case is built by hand. One test runs the real parser over three small replies, so ``from_answer`` is
shown on what the parser actually produces, not only on hand-built answers.
"""

from __future__ import annotations

import json
from typing import Any, get_args

import pytest

from nightingale_coxcomb.instrument.parser import CriterionAnswer, ReplyView, Status, parse
from nightingale_coxcomb.instrument.predictions import (
    OUTCOMES,
    Prediction,
    PredictionError,
    from_answer,
)

FAILURES: tuple[Status, ...] = (
    "missing",
    "invalid label",
    "unparseable",
    "cut off",
    "refused",
    "no reply",
)


def answer(status: Status, label: str | None, raw: Any) -> CriterionAnswer:
    return CriterionAnswer("0", status, label, raw)


def test_the_seven_outcomes_are_the_parsers_own() -> None:
    assert get_args(Status) == OUTCOMES
    assert set(FAILURES) | {"ok"} == set(OUTCOMES)


# --- from_answer -------------------------------------------------------------


def test_an_ok_answer_keeps_its_label_and_reads_its_sentences() -> None:
    prediction = from_answer(41, answer("ok", "included", ["because", [3, 1, 2], "Included"]))
    assert prediction == Prediction(41, "ok", "included", (3, 1, 2))


def test_an_ok_answer_that_cites_nothing_has_an_empty_tuple() -> None:
    assert from_answer(1, answer("ok", "included", ["because", [], "included"])).sentences == ()


@pytest.mark.parametrize("status", FAILURES)
def test_every_failure_passes_through_with_no_label_and_no_sentences(status: Status) -> None:
    # Even when the parser kept the raw value (an invalid label does), nothing of it is carried over.
    prediction = from_answer(7, answer(status, None, ["because", [1, 2], "maybe"]))
    assert prediction == Prediction(7, status, None, None)
    assert prediction.label is None
    assert prediction.sentences is None


@pytest.mark.parametrize(
    "second",
    [
        None,
        "1,2",
        "[1]",
        7,
        {"a": 1},
        [-1],
        [1, -2],
        [True],
        [False, 1],
        [1.0],
        [1.5],
        ["1"],
        [None],
        [[1]],
        [1, [2]],
    ],
)
def test_a_second_element_that_is_not_a_list_of_non_negative_integers_reads_as_none(
    second: Any,
) -> None:
    prediction = from_answer(3, answer("ok", "included", ["because", second, "included"]))
    assert prediction.outcome == "ok"
    assert prediction.label == "included"
    assert prediction.sentences is None


@pytest.mark.parametrize(
    "raw",
    [None, [], ["only one"], "not a list", {"1": [1]}, 5, ("because", [1], "included")],
)
def test_an_ok_answer_whose_raw_is_not_a_triple_reads_as_none_and_does_not_raise(raw: Any) -> None:
    """The parser only files a criterion as ok when raw is a list of exactly three; a hand-built answer might
    not be, and its label is still the answer's own."""
    prediction = from_answer(3, answer("ok", "included", raw))
    assert prediction == Prediction(3, "ok", "included", None)


def test_a_two_element_list_with_good_sentences_is_read() -> None:
    assert from_answer(3, answer("ok", "included", ["because", [4]])).sentences == (4,)


def test_an_ok_answer_with_no_label_is_refused() -> None:
    with pytest.raises(PredictionError, match="must carry a label"):
        from_answer(3, answer("ok", None, ["because", [1], "included"]))


def test_from_answer_on_what_the_parser_produces() -> None:
    reply = json.dumps(
        {
            "0": ["fine", [2, 5], "Included"],
            "1": ["odd", [1], "maybe"],
            # criterion 2 is left out
        }
    )
    call = parse(ReplyView(reply, "end"), kind="inclusion", criterion_count=3)
    predictions = [from_answer(i, a) for i, a in enumerate(call.answers)]
    assert predictions == [
        Prediction(0, "ok", "included", (2, 5)),
        Prediction(1, "invalid label", None, None),
        Prediction(2, "missing", None, None),
    ]
    stopped = parse(ReplyView("", "cut off"), kind="exclusion", criterion_count=1)
    assert from_answer(9, stopped.answers[0]) == Prediction(9, "cut off", None, None)


# --- construction ------------------------------------------------------------


def test_ok_without_a_label_is_refused() -> None:
    with pytest.raises(PredictionError, match="must carry a label"):
        Prediction(1, "ok", None, None)


@pytest.mark.parametrize("status", FAILURES)
def test_a_failure_with_a_label_is_refused(status: Status) -> None:
    with pytest.raises(PredictionError, match="must not carry a label"):
        Prediction(1, status, "included", None)


@pytest.mark.parametrize("status", FAILURES)
def test_a_failure_with_sentences_is_refused(status: Status) -> None:
    with pytest.raises(PredictionError, match="must not carry sentence IDs"):
        Prediction(1, status, None, (1,))


def test_an_unknown_outcome_is_refused() -> None:
    with pytest.raises(PredictionError, match="unknown outcome"):
        Prediction(1, "wrong label", "included", None)  # type: ignore[arg-type]


@pytest.mark.parametrize("bad", [(-1,), (True,), (1.0,), ("1",), [1]])
def test_bad_sentences_are_refused_at_construction(bad: Any) -> None:
    with pytest.raises(PredictionError, match="sentences must be"):
        Prediction(1, "ok", "included", bad)


@pytest.mark.parametrize("bad", [True, "1", 1.0, None])
def test_an_id_that_is_not_an_integer_is_refused(bad: Any) -> None:
    with pytest.raises(PredictionError, match="the ID must be an integer"):
        Prediction(bad, "ok", "included", None)
