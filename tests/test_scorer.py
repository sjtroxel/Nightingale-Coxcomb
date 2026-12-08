"""The scorer counts one prediction per judgment, correct or wrong of a kind, and refuses anything else.

These run on a made-up label set (three patients, 18 judgments, counted by hand in ``label_fixtures.py``), so
``planning/07`` §6.4 items 1-3 are proved with counts that follow from the construction and need no input
file. ``test_known_answers.py`` runs the same constructions on NIH's real file.

Mutation checks recorded in the Phase 1.5 IMPLEMENTATION doc §14a: a missing prediction scored as ``no reply``
fails ``test_a_judgment_with_no_prediction_is_refused``; an ``ok`` label outside its set counted as ``wrong
label`` fails ``test_an_ok_label_outside_its_kinds_four_is_refused``.
"""

from __future__ import annotations

import pytest

from nightingale_coxcomb.instrument.labels import Judgment
from nightingale_coxcomb.instrument.predictions import Prediction
from nightingale_coxcomb.instrument.scorer import (
    VERDICTS,
    ScoringError,
    Summary,
    score,
    summarize,
)
from tests.label_fixtures import (
    FAILURES,
    MADE_UP_FLOOR,
    MADE_UP_GPT4_CORRECT,
    MADE_UP_N,
    Failure,
    floor_predictions,
    made_up_gpt4,
    made_up_judgments,
    ok_predictions,
)


def failing(judgments: tuple[Judgment, ...], outcome: Failure) -> list[Prediction]:
    return [Prediction(j.annotation_id, outcome, None, None) for j in judgments]


def mixed_failures(judgments: tuple[Judgment, ...]) -> list[Prediction]:
    return [
        Prediction(j.annotation_id, FAILURES[i % len(FAILURES)], None, None)
        for i, j in enumerate(judgments)
    ]


# --- 07 §6.4 items 1-3, on the made-up set -------------------------------------


def test_the_made_up_set_is_what_the_tests_below_assume() -> None:
    judgments = made_up_judgments()
    assert len(judgments) == MADE_UP_N
    assert {j.patient_id for j in judgments} == {"p1", "p2", "p3"}
    assert summarize(score(judgments, ok_predictions(judgments))).n == MADE_UP_N
    inclusion = [j for j in judgments if j.kind == "inclusion"]
    assert (len(inclusion), len(judgments) - len(inclusion)) == (9, 9)


@pytest.mark.parametrize("outcome", FAILURES)
def test_item_1_an_arm_that_answers_nothing_scores_zero(outcome: Failure) -> None:
    judgments = made_up_judgments()
    summary = summarize(score(judgments, failing(judgments, outcome)))
    assert summary.correct == 0
    assert summary.n == MADE_UP_N
    assert summary.counts[outcome] == MADE_UP_N
    assert sum(summary.counts.values()) == summary.n


def test_item_1_a_mix_of_all_six_failure_kinds_scores_zero_with_each_judgment_in_one_kind() -> None:
    judgments = made_up_judgments()
    results = score(judgments, mixed_failures(judgments))
    summary = summarize(results)
    assert summary.correct == 0
    assert all(result.verdict != "correct" for result in results)
    assert dict(summary.counts) == {
        "correct": 0,
        "wrong label": 0,
        "unparseable": 3,
        "missing": 3,
        "invalid label": 3,
        "cut off": 3,
        "refused": 3,
        "no reply": 3,
    }
    assert sum(summary.counts.values()) == MADE_UP_N


def test_item_2_the_constant_per_type_script_scores_the_floor_exactly() -> None:
    judgments = made_up_judgments()
    summary = summarize(score(judgments, floor_predictions(judgments)))
    assert summary.correct == MADE_UP_FLOOR == 9
    assert summary.counts["wrong label"] == MADE_UP_N - MADE_UP_FLOOR


def test_item_3_copying_the_consensus_scores_every_judgment() -> None:
    judgments = made_up_judgments()
    summary = summarize(score(judgments, ok_predictions(judgments)))
    assert (summary.correct, summary.n) == (MADE_UP_N, MADE_UP_N)


def test_item_3_copying_gpt4s_made_up_labels_scores_what_they_got_right() -> None:
    judgments = made_up_judgments()
    summary = summarize(score(judgments, made_up_gpt4(judgments)))
    assert summary.correct == MADE_UP_GPT4_CORRECT == 14
    assert summary.counts["wrong label"] == 4


def test_the_summary_by_rule_kind() -> None:
    judgments = made_up_judgments()
    results = score(judgments, made_up_gpt4(judgments))
    inclusion = summarize(results, "inclusion")
    exclusion = summarize(results, "exclusion")
    assert inclusion.n == exclusion.n == 9
    assert inclusion.n + exclusion.n == MADE_UP_N
    assert inclusion.correct + exclusion.correct == MADE_UP_GPT4_CORRECT
    for kind in VERDICTS:
        assert inclusion.counts[kind] + exclusion.counts[kind] == summarize(results).counts[kind]


# --- wrong label, and each failure kind ----------------------------------------


def test_a_wrong_label_is_its_own_kind_and_each_failure_is_its_own() -> None:
    judgments = made_up_judgments()[: 1 + len(FAILURES)]
    predictions = [
        Prediction(judgments[0].annotation_id, "ok", "not applicable", None),
        *[
            Prediction(j.annotation_id, outcome, None, None)
            for j, outcome in zip(judgments[1:], FAILURES, strict=True)
        ],
    ]
    verdicts = [result.verdict for result in score(judgments, predictions)]
    assert verdicts == ["wrong label", *FAILURES]


def test_a_right_label_is_correct_and_carries_its_prediction() -> None:
    judgments = made_up_judgments()[:2]
    predictions = ok_predictions(judgments)
    results = score(judgments, predictions)
    assert [r.verdict for r in results] == ["correct", "correct"]
    assert [r.prediction for r in results] == predictions
    assert [r.judgment for r in results] == list(judgments)


def test_results_follow_the_judgments_order_whatever_the_predictions_order() -> None:
    judgments = made_up_judgments()
    forward = score(judgments, ok_predictions(judgments, frozenset({3})))
    backward = score(judgments, list(reversed(ok_predictions(judgments, frozenset({3})))))
    assert [r.judgment.annotation_id for r in forward] == list(range(MADE_UP_N))
    assert forward == backward
    shuffled = score(reversed(judgments), ok_predictions(judgments))
    assert [r.judgment.annotation_id for r in shuffled] == list(reversed(range(MADE_UP_N)))


# --- refusals --------------------------------------------------------------------


def test_a_judgment_with_no_prediction_is_refused() -> None:
    judgments = made_up_judgments()
    predictions = ok_predictions(judgments)[:-1]
    with pytest.raises(ScoringError, match=r"no prediction for annotation_id \[17\]"):
        score(judgments, predictions)


def test_a_prediction_for_an_id_that_is_not_a_judgment_is_refused() -> None:
    judgments = made_up_judgments()
    predictions = [*ok_predictions(judgments), Prediction(99, "no reply", None, None)]
    with pytest.raises(ScoringError, match=r"annotation_id \[99\], which are not judgments"):
        score(judgments, predictions)


def test_two_predictions_for_one_judgment_are_refused_even_if_they_agree() -> None:
    judgments = made_up_judgments()
    predictions = ok_predictions(judgments)
    with pytest.raises(
        ScoringError, match=r"two predictions for one judgment, annotation_id \[4\]"
    ):
        score(judgments, [*predictions, predictions[4]])


def test_two_judgments_with_one_id_are_refused() -> None:
    judgments = made_up_judgments()
    with pytest.raises(ScoringError, match="judged twice"):
        score([*judgments, judgments[0]], ok_predictions(judgments))


def test_an_ok_label_outside_its_kinds_four_is_refused() -> None:
    """An inclusion label on an exclusion rule never reaches the scorer from the parser (it files it as
    ``invalid label``); if one does, it is a bug upstream and is surfaced, not counted."""
    judgments = made_up_judgments()
    exclusion = next(j for j in judgments if j.kind == "exclusion")
    predictions = ok_predictions(judgments)
    predictions[exclusion.annotation_id] = Prediction(
        exclusion.annotation_id, "ok", "included", None
    )
    with pytest.raises(
        ScoringError, match=f"annotation_id {exclusion.annotation_id}: an `ok` label outside"
    ):
        score(judgments, predictions)


@pytest.mark.parametrize("label", ["Included", " included", "included ", "not  included", ""])
def test_a_label_the_parser_would_have_normalized_is_still_outside_the_set_here(label: str) -> None:
    judgments = made_up_judgments()
    predictions = ok_predictions(judgments)
    predictions[0] = Prediction(0, "ok", label, None)
    with pytest.raises(ScoringError):
        score(judgments, predictions)


def test_a_refusal_scores_nothing() -> None:
    """The error is raised before any result is returned: there is no partial score to misread."""
    judgments = made_up_judgments()
    with pytest.raises(ScoringError):
        score(judgments, ok_predictions(judgments)[:-1])


# --- the summary ---------------------------------------------------------------


def test_a_summary_whose_counts_do_not_add_up_is_refused() -> None:
    counts = dict.fromkeys(VERDICTS, 0)
    counts["correct"] = 2
    with pytest.raises(ScoringError, match="add up to N"):
        Summary(3, counts)


def test_a_summary_that_leaves_a_kind_out_is_refused() -> None:
    counts = dict.fromkeys(VERDICTS[:-1], 0)
    with pytest.raises(ScoringError, match="every kind"):
        Summary(0, counts)


def test_an_empty_summary_is_zero_of_zero() -> None:
    summary = summarize([])
    assert (summary.n, summary.correct) == (0, 0)
    assert tuple(summary.counts) == VERDICTS
