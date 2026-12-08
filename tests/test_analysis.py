"""The per-arm figures: each worked out by hand on a made-up set, then GPT-4's saved answers on the real file.

The constructed tests use the made-up three-patient set of ``label_fixtures.py`` (18 judgments, annotation IDs
0 to 17; its spec is in that file) and small sets of their own where a figure needs one. The made-up set's
counts, worked out by hand from ``MADE_UP_SPEC``:

- inclusion rules 9 (p1 3, p2 2, p3 4), exclusion rules 9 (p1 3, p2 4, p3 2);
- consensus labels, inclusion: included 3 (IDs 0, 12, 15), not included 1 (2), not enough information 4
  (1, 6, 7, 14), not applicable 1 (13); exclusion: excluded 2 (5, 11), not excluded 5 (3, 4, 8, 16, 17), not
  enough information 1 (9), not applicable 1 (10);
- "not enough information" consensus: IDs 1, 6, 7, 9, 14, so 5;
- ruling-out consensus: IDs 2 ("not included", p1), 5 ("excluded", p1), 11 ("excluded", p2): 3, none on p3;
- every judgment cites exactly one consensus sentence, its position within its patient (0 to 5).

The real-file tests read the pinned label file through the label reader (eight columns, no note); they run
in CI.

Mutation checks recorded in the Phase 1.5 IMPLEMENTATION doc §14a.
"""

from __future__ import annotations

import dataclasses
import functools
from collections import Counter

import pytest

from nightingale_coxcomb.instrument import analysis
from nightingale_coxcomb.instrument.analysis import (
    FAILURE_KINDS,
    FIGURES,
    LABEL_ORDER,
    RATE_KINDS,
    RULING_OUT,
    AnalysisError,
    ArmFigures,
    ConfusionMatrix,
    analyse,
    figure_counts,
    floor_predictions,
)
from nightingale_coxcomb.instrument.comparisons import ComparisonError
from nightingale_coxcomb.instrument.exclusions import apply, load_exclusions
from nightingale_coxcomb.instrument.intervals import Interval, Redraws, make_redraws
from nightingale_coxcomb.instrument.labels import Judgment
from nightingale_coxcomb.instrument.parser import LABELS
from nightingale_coxcomb.instrument.predictions import Prediction
from nightingale_coxcomb.instrument.request_builder import KINDS, Kind
from nightingale_coxcomb.instrument.scorer import VERDICTS, Scored, score
from tests import label_fixtures
from tests.label_fixtures import EXCLUSIONS_V1, made_up_judgments, real_labels

PATIENTS = ("p1", "p2", "p3")


@functools.cache
def redraws() -> Redraws:
    return make_redraws(PATIENTS)


def pair(figure: Interval) -> tuple[int, int]:
    return figure.numerator, figure.denominator


def copy_with_sentences(judgments: tuple[Judgment, ...]) -> list[Prediction]:
    """An arm that copies the consensus, labels and sentences."""
    return [
        Prediction(j.annotation_id, "ok", j.consensus, j.consensus_sentences) for j in judgments
    ]


def half_cut_off(judgments: tuple[Judgment, ...]) -> list[Prediction]:
    """Copies the consensus on the even IDs and is ``cut off`` on the odd ones."""
    return [
        Prediction(j.annotation_id, "ok", j.consensus, j.consensus_sentences)
        if j.annotation_id % 2 == 0
        else Prediction(j.annotation_id, "cut off", None, None)
        for j in judgments
    ]


def scored_made_up(predictions: list[Prediction]) -> tuple[Scored, ...]:
    return score(made_up_judgments(), predictions)


def not_drawn(index: int) -> int:
    """How many of the made-up re-draws never draw the patient at this index, counted from the draws."""
    return sum(1 for drawn in redraws().draws if index not in drawn)


# --- the constants -----------------------------------------------------------------


def test_each_label_order_is_the_parsers_four_labels_of_that_kind() -> None:
    for kind in KINDS:
        assert len(LABEL_ORDER[kind]) == 4
        assert set(LABEL_ORDER[kind]) == LABELS[kind]


def test_the_orders_are_fixed() -> None:
    assert LABEL_ORDER["inclusion"] == (
        "included",
        "not included",
        "not enough information",
        "not applicable",
    )
    assert LABEL_ORDER["exclusion"] == (
        "excluded",
        "not excluded",
        "not enough information",
        "not applicable",
    )


def test_the_ruling_out_label_is_one_of_its_kinds_four() -> None:
    assert RULING_OUT == {"inclusion": "not included", "exclusion": "excluded"}
    for kind in KINDS:
        assert RULING_OUT[kind] in LABEL_ORDER[kind]


def test_the_failure_kinds_and_rates_follow_the_scorers_order() -> None:
    assert (
        FAILURE_KINDS
        == VERDICTS[2:]
        == (
            "unparseable",
            "missing",
            "invalid label",
            "cut off",
            "refused",
            "no reply",
        )
    )
    assert VERDICTS[1:] == RATE_KINDS
    assert len(RATE_KINDS) == 7


# --- an arm that copies the consensus ----------------------------------------------


def test_an_arm_that_copies_the_consensus_scores_one_on_every_figure() -> None:
    figures = analyse(scored_made_up(copy_with_sentences(made_up_judgments())), redraws())
    assert figures.n == 18
    assert pair(figures.accuracy) == (18, 18)
    assert pair(figures.inclusion) == (9, 9)
    assert pair(figures.exclusion) == (9, 9)
    assert pair(figures.parsed_only) == (18, 18)
    for figure in (figures.accuracy, figures.inclusion, figures.exclusion, figures.parsed_only):
        assert (figure.estimate, figure.low, figure.high) == (1.0, 1.0, 1.0)
    assert tuple(figures.rates) == RATE_KINDS
    assert all(pair(rate) == (0, 18) and rate.estimate == 0.0 for rate in figures.rates.values())
    assert pair(figures.nei_recall) == (5, 5)
    assert pair(figures.ruling_out_recall) == (3, 3)
    assert pair(figures.ruling_out_precision) == (3, 3)
    assert figures.evidence.rows == 18
    assert pair(figures.evidence.precision) == (18, 18)
    assert pair(figures.evidence.recall) == (18, 18)


def test_the_copying_arms_matrices_are_diagonal_and_add_up() -> None:
    figures = analyse(scored_made_up(copy_with_sentences(made_up_judgments())), redraws())
    none = (0,) * 6
    inclusion, exclusion = figures.confusion["inclusion"], figures.confusion["exclusion"]
    # rows: included 3, not included 1, not enough information 4, not applicable 1
    assert inclusion.cells == (
        (3, 0, 0, 0, *none),
        (0, 1, 0, 0, *none),
        (0, 0, 4, 0, *none),
        (0, 0, 0, 1, *none),
    )
    # rows: excluded 2, not excluded 5, not enough information 1, not applicable 1
    assert exclusion.cells == (
        (2, 0, 0, 0, *none),
        (0, 5, 0, 0, *none),
        (0, 0, 1, 0, *none),
        (0, 0, 0, 1, *none),
    )
    assert inclusion.total == 9
    assert exclusion.total == 9
    assert inclusion.rows == LABEL_ORDER["inclusion"]
    assert inclusion.columns == (*LABEL_ORDER["inclusion"], *FAILURE_KINDS)


def test_the_copying_arm_has_a_ruling_out_precision_interval_and_the_left_out_count_beside_it() -> (
    None
):
    """Ruling-out labels sit on p1 (IDs 2 and 5) and p2 (ID 11) only. A re-draw leaves the figure out when it
    draws neither of them, so the count is read off the draws (here 370, under D6's 500: an interval)."""
    figures = analyse(scored_made_up(copy_with_sentences(made_up_judgments())), redraws())
    expected = sum(1 for drawn in redraws().draws if set(drawn) == {2})
    for figure in (figures.ruling_out_recall, figures.ruling_out_precision):
        assert figure.left_out == expected
        assert 0 < expected <= 500
        assert figure.low is not None and figure.high is not None
        assert figure.low == figure.high == 1.0
    # p3 has no ruling-out judgment, and no ruling-out prediction either
    assert figure_counts(scored_made_up(copy_with_sentences(made_up_judgments())), redraws())[
        "ruling_out_precision"
    ] == {"p1": (2, 2), "p2": (1, 1), "p3": (0, 0)}


# --- an arm that is ok on half and cut off on the rest -----------------------------


def test_an_arm_ok_on_the_even_ids_and_cut_off_on_the_odd_ones() -> None:
    """Even IDs are copied (9 judgments, the odd 9 cut off), so by construction: accuracy 9 of 18, parsed
    answers 9 of 9, ``cut off`` 9 of 18 and every other rate 0. By kind: inclusion even IDs 0, 2, 6, 12, 14
    (5 of 9); exclusion even IDs 4, 8, 10, 16 (4 of 9)."""
    figures = analyse(scored_made_up(half_cut_off(made_up_judgments())), redraws())
    assert pair(figures.accuracy) == (9, 18)
    assert pair(figures.parsed_only) == (9, 9)
    assert figures.parsed_only.estimate == 1.0
    assert pair(figures.inclusion) == (5, 9)
    assert pair(figures.exclusion) == (4, 9)
    assert {kind: pair(rate) for kind, rate in figures.rates.items()} == {
        "wrong label": (0, 18),
        "unparseable": (0, 18),
        "missing": (0, 18),
        "invalid label": (0, 18),
        "cut off": (9, 18),
        "refused": (0, 18),
        "no reply": (0, 18),
    }
    assert figures.accuracy.numerator + sum(r.numerator for r in figures.rates.values()) == 18
    # not enough information: IDs 1, 6, 7, 9, 14, of which the even 6 and 14 were answered
    assert pair(figures.nei_recall) == (2, 5)
    # ruling-out consensus IDs 2, 5, 11: only the even 2 was answered, the arm's one ruling-out answer
    assert pair(figures.ruling_out_recall) == (1, 3)
    assert pair(figures.ruling_out_precision) == (1, 1)
    # evidence: 18 rows cite one sentence; the 9 ok answers copy theirs, the cut-off ones cite nothing
    assert figures.evidence.rows == 18
    assert pair(figures.evidence.precision) == (9, 9)
    assert pair(figures.evidence.recall) == (9, 18)


def test_the_half_cut_off_arms_matrices_by_hand() -> None:
    figures = analyse(scored_made_up(half_cut_off(made_up_judgments())), redraws())

    def cut(n: int) -> tuple[int, ...]:
        """The six failure columns with ``n`` in the fourth, "cut off"."""
        return (0, 0, 0, n, 0, 0)

    none = cut(0)
    # included: 0, 12 ok, 15 cut off; not included: 2 ok; not enough information: 6, 14 ok and 1, 7 cut off;
    # not applicable: 13 cut off
    assert figures.confusion["inclusion"].cells == (
        (2, 0, 0, 0, *cut(1)),
        (0, 1, 0, 0, *none),
        (0, 0, 2, 0, *cut(2)),
        (0, 0, 0, 0, *cut(1)),
    )
    # excluded: 5, 11 cut off; not excluded: 4, 8, 16 ok and 3, 17 cut off; not enough information: 9 cut off;
    # not applicable: 10 ok
    assert figures.confusion["exclusion"].cells == (
        (0, 0, 0, 0, *cut(2)),
        (0, 3, 0, 0, *cut(2)),
        (0, 0, 0, 0, *cut(1)),
        (0, 0, 0, 1, *none),
    )
    for matrix in figures.confusion.values():
        assert matrix.total == 9


def test_a_wrong_label_is_in_the_matrix_off_the_diagonal_and_in_its_own_rate() -> None:
    wrong = frozenset({0, 3})  # ID 0 inclusion "included", ID 3 exclusion "not excluded"
    predictions = label_fixtures.ok_predictions(made_up_judgments(), wrong)
    figures = analyse(scored_made_up(predictions), redraws())
    assert pair(figures.accuracy) == (16, 18)
    assert pair(figures.rates["wrong label"]) == (2, 18)
    other_inclusion = label_fixtures.other_label(made_up_judgments()[0])
    other_exclusion = label_fixtures.other_label(made_up_judgments()[3])
    included_row = figures.confusion["inclusion"].cells[0]
    assert included_row[figures.confusion["inclusion"].columns.index(other_inclusion)] == 1
    not_excluded_row = figures.confusion["exclusion"].cells[1]
    assert not_excluded_row[figures.confusion["exclusion"].columns.index(other_exclusion)] == 1


def test_an_arm_that_answers_nothing_has_no_parsed_accuracy_and_zero_everywhere_else() -> None:
    """Every judgment "no reply": accuracy 0 of 18 (a real zero), parsed answers 0 of 0 ("none predicted",
    all 10,000 re-draws left out), ``no reply`` 18 of 18, every other rate 0, and each matrix row entirely in
    the last column (consensus counts by hand: inclusion 3, 1, 4, 1; exclusion 2, 5, 1, 1)."""
    judgments = made_up_judgments()
    nothing = [Prediction(j.annotation_id, "no reply", None, None) for j in judgments]
    figures = analyse(scored_made_up(nothing), redraws())
    assert pair(figures.accuracy) == (0, 18)
    assert (figures.accuracy.estimate, figures.accuracy.low, figures.accuracy.high) == (
        0.0,
        0.0,
        0.0,
    )
    assert pair(figures.parsed_only) == (0, 0)
    assert (figures.parsed_only.estimate, figures.parsed_only.low) == (None, None)
    assert figures.parsed_only.left_out == 10_000
    assert pair(figures.rates["no reply"]) == (18, 18)
    assert all(pair(rate) == (0, 18) for kind, rate in figures.rates.items() if kind != "no reply")
    assert pair(figures.nei_recall) == (0, 5)
    assert figures.ruling_out_precision.estimate is None
    assert figures.evidence.rows == 18
    assert pair(figures.evidence.recall) == (0, 18)
    last = (
        3 + FAILURE_KINDS.index("no reply") + 1
    )  # the "no reply" column: four labels, then the failures
    row_sums_by_kind: dict[Kind, tuple[int, ...]] = {
        "inclusion": (3, 1, 4, 1),
        "exclusion": (2, 5, 1, 1),
    }
    for kind, row_sums in row_sums_by_kind.items():
        cells = figures.confusion[kind].cells
        assert all(row[:last] == (0,) * last for row in cells)
        assert tuple(row[last] for row in cells) == row_sums


# --- an arm that never gives, or gives once, a ruling-out label ---------------------


def test_an_arm_that_never_rules_out_has_no_precision_and_never_a_zero_or_a_one() -> None:
    """The floor never says "excluded" or "not included": ruling-out precision is "none predicted", its
    estimate ``None``, with every one of the 10,000 re-draws left out; recall is 0 of 3, a real zero."""
    figures = analyse(scored_made_up(list(floor_predictions(made_up_judgments()))), redraws())
    precision = figures.ruling_out_precision
    assert pair(precision) == (0, 0)
    assert (precision.estimate, precision.low, precision.high) == (None, None, None)
    assert precision.left_out == 10_000
    assert pair(figures.ruling_out_recall) == (0, 3)
    assert figures.ruling_out_recall.estimate == 0.0
    # the floor cites no sentence: evidence recall is 0 of 18, precision has nothing to divide
    assert figures.evidence.rows == 18
    assert pair(figures.evidence.recall) == (0, 18)
    assert figures.evidence.precision.estimate is None


def test_an_arm_that_rules_out_once_shows_dees_left_out_count() -> None:
    """The floor, except ID 2 (p1, inclusion, consensus "not included") is answered "not included": the one
    ruling-out answer, on the one patient p1. Every re-draw without p1 is left out; that is far over 500, so
    no interval, only the count and the estimate."""
    predictions = list(floor_predictions(made_up_judgments()))
    predictions[2] = Prediction(2, "ok", "not included", None)
    figures = analyse(scored_made_up(predictions), redraws())
    precision = figures.ruling_out_precision
    assert pair(precision) == (1, 1)
    assert precision.estimate == 1.0
    assert precision.left_out == not_drawn(0)
    assert precision.left_out > 500
    assert (precision.low, precision.high) == (None, None)


# --- the evidence figures ----------------------------------------------------------


def j(annotation_id: int, patient: str, sentences: tuple[int, ...]) -> Judgment:
    return Judgment(annotation_id, patient, "NCT00000001", "inclusion", "included", sentences)


def evidence_figures(judgments: list[Judgment], cited: list[tuple[int, ...] | None]) -> ArmFigures:
    predictions = [
        Prediction(judgment.annotation_id, "ok", "included", sentences)
        for judgment, sentences in zip(judgments, cited, strict=True)
    ]
    patients = sorted({judgment.patient_id for judgment in judgments})
    return analyse(score(judgments, predictions), make_redraws(patients))


def test_a_sentence_cited_twice_is_one_piece_of_evidence() -> None:
    """ID 0 (p1): the consensus cites {0, 1, 2, 9}; the arm lists 0, 0, 1, 5, so as a set {0, 1, 5}: 2 shared
    of 3 cited, 2 of 4 consensus. ID 1 (p2): one sentence, cited and agreed. ID 2 (p2): the consensus cites
    nothing, so the arm's two sentences are outside both figures. Pooled: precision 3 of 4, recall 3 of 5, on
    2 rows. (As lists the first row would be 3 shared of 4 cited, and precision 4 of 5.)"""
    judgments = [j(0, "p1", (0, 1, 2, 9)), j(1, "p2", (4,)), j(2, "p2", ())]
    cited: list[tuple[int, ...] | None] = [(0, 0, 1, 5), (4,), (3, 4)]
    figures = evidence_figures(judgments, cited)
    assert figures.evidence.rows == 2
    assert pair(figures.evidence.precision) == (3, 4)
    assert pair(figures.evidence.recall) == (3, 5)
    scored = score(
        judgments,
        [Prediction(i, "ok", "included", s) for i, s in enumerate(cited)],
    )
    counts = figure_counts(scored, make_redraws(["p1", "p2"]))
    assert counts["evidence_precision"] == {"p1": (2, 3), "p2": (1, 1)}
    assert counts["evidence_recall"] == {"p1": (2, 4), "p2": (1, 1)}


def test_a_prediction_with_no_sentences_cites_none_where_the_consensus_cites() -> None:
    judgments = [j(0, "p1", (0, 1)), j(1, "p2", (3,))]
    figures = evidence_figures(judgments, [None, (3,)])
    assert figures.evidence.rows == 2
    assert pair(figures.evidence.precision) == (1, 1)
    assert pair(figures.evidence.recall) == (1, 3)


def test_an_arm_citing_on_a_row_whose_consensus_cites_none_is_outside_both_figures() -> None:
    judgments = [j(0, "p1", ()), j(1, "p2", (3,))]
    figures = evidence_figures(judgments, [(7, 8, 9), (3,)])
    assert figures.evidence.rows == 1
    assert pair(figures.evidence.precision) == (1, 1)
    assert pair(figures.evidence.recall) == (1, 1)


# --- every figure's counts key every patient ---------------------------------------


@pytest.mark.parametrize(
    "predictions",
    [
        copy_with_sentences(made_up_judgments()),
        half_cut_off(made_up_judgments()),
        list(floor_predictions(made_up_judgments())),
    ],
    ids=["copy", "half cut off", "floor"],
)
def test_every_figures_counts_key_every_patient_of_the_redraws(
    predictions: list[Prediction],
) -> None:
    counts = figure_counts(scored_made_up(predictions), redraws())
    assert tuple(counts) == FIGURES
    for name, per_patient in counts.items():
        assert set(per_patient) == set(PATIENTS), name
        assert all(
            0 <= numerator <= denominator for numerator, denominator in per_patient.values()
        ), name


def test_a_patient_with_none_of_a_figures_denominator_is_an_explicit_zero_zero() -> None:
    counts = figure_counts(scored_made_up(copy_with_sentences(made_up_judgments())), redraws())
    # p3 has no ruling-out judgments; p2's one inclusion rule count; p3 has the 4 inclusion rules, 2 exclusion
    assert counts["ruling_out_recall"] == {"p1": (2, 2), "p2": (1, 1), "p3": (0, 0)}
    assert counts["inclusion"] == {"p1": (3, 3), "p2": (2, 2), "p3": (4, 4)}
    assert counts["exclusion"] == {"p1": (3, 3), "p2": (4, 4), "p3": (2, 2)}
    assert counts["nei_recall"] == {"p1": (1, 1), "p2": (3, 3), "p3": (1, 1)}
    # a patient whose every inclusion rule is an exclusion one has (0, 0), explicitly
    only_exclusion = [
        Judgment(0, "p1", "NCT00000001", "exclusion", "excluded", (0,)),
        Judgment(1, "p2", "NCT00000002", "inclusion", "included", (0,)),
    ]
    scored = score(only_exclusion, copy_with_sentences(tuple(only_exclusion)))
    assert figure_counts(scored, make_redraws(["p1", "p2"]))["inclusion"] == {
        "p1": (0, 0),
        "p2": (1, 1),
    }


def test_the_builder_refuses_a_judgment_whose_patient_is_not_among_the_redraws() -> None:
    scored = scored_made_up(copy_with_sentences(made_up_judgments()))
    with pytest.raises(AnalysisError, match="p3"):
        analysis._pooled(scored, make_redraws(["p1", "p2"]), lambda s: (1, 1))


def test_analyse_refuses_judgments_for_patients_not_among_the_redraws() -> None:
    scored = scored_made_up(copy_with_sentences(made_up_judgments()))
    with pytest.raises(ComparisonError, match="p3"):
        analyse(scored, make_redraws(["p1", "p2"]))


def test_analyse_refuses_redraws_that_do_not_fit_the_results() -> None:
    """A re-draws patient with no judgment: ``accuracy_counts`` refuses it, so no figure is built on re-draws
    that do not fit."""
    scored = scored_made_up(copy_with_sentences(made_up_judgments()))
    with pytest.raises(ComparisonError, match="p4"):
        analyse(scored, make_redraws(["p1", "p2", "p3", "p4"]))


# --- the shapes refuse what makes no sense -----------------------------------------


def test_the_figures_refuse_rates_that_do_not_add_up_to_n() -> None:
    figures = analyse(scored_made_up(half_cut_off(made_up_judgments())), redraws())
    with pytest.raises(AnalysisError, match="add up to N"):
        dataclasses.replace(figures, accuracy=dataclasses.replace(figures.accuracy, numerator=8))


def test_the_figures_refuse_a_wrong_n_or_a_missing_rate() -> None:
    figures = analyse(scored_made_up(half_cut_off(made_up_judgments())), redraws())
    with pytest.raises(AnalysisError, match="add up to N"):
        dataclasses.replace(figures, n=17)
    with pytest.raises(AnalysisError, match="every kind but `correct`"):
        dataclasses.replace(
            figures, rates={k: v for k, v in figures.rates.items() if k != "cut off"}
        )


def test_the_rates_and_matrices_are_read_only() -> None:
    figures = analyse(scored_made_up(half_cut_off(made_up_judgments())), redraws())
    with pytest.raises(TypeError):
        figures.rates["cut off"] = figures.accuracy  # type: ignore[index]
    with pytest.raises(TypeError):
        figures.confusion["inclusion"] = figures.confusion["exclusion"]  # type: ignore[index]


def test_a_matrix_refuses_other_rows_columns_or_cells() -> None:
    good = analyse(scored_made_up(half_cut_off(made_up_judgments())), redraws()).confusion[
        "inclusion"
    ]
    with pytest.raises(AnalysisError):
        ConfusionMatrix("inclusion", tuple(reversed(good.rows)), good.columns, good.cells)
    with pytest.raises(AnalysisError):
        ConfusionMatrix("inclusion", good.rows, good.columns[:-1], good.cells)
    with pytest.raises(AnalysisError):
        ConfusionMatrix("exclusion", good.rows, good.columns, good.cells)
    with pytest.raises(AnalysisError):
        ConfusionMatrix("inclusion", good.rows, good.columns, good.cells[:-1])
    with pytest.raises(AnalysisError):
        ConfusionMatrix("inclusion", good.rows, good.columns, ((-1,) * 10, *good.cells[1:]))


# --- the floor ---------------------------------------------------------------------


def test_the_floor_is_nine_of_eighteen_and_equals_the_fixtures() -> None:
    judgments = made_up_judgments()
    mine = floor_predictions(judgments)
    assert list(mine) == label_fixtures.floor_predictions(judgments)
    figures = analyse(scored_made_up(list(mine)), redraws())
    assert pair(figures.accuracy) == (label_fixtures.MADE_UP_FLOOR, 18)
    assert pair(figures.parsed_only) == (9, 18)


def test_the_floors_predictions_are_ok_with_no_sentences() -> None:
    for prediction in floor_predictions(made_up_judgments()):
        assert prediction.outcome == "ok"
        assert prediction.sentences is None


# --- the real file -----------------------------------------------------------------


@functools.cache
def real_sets() -> dict[str, tuple[tuple[Judgment, ...], tuple[Prediction, ...]]]:
    """GPT-4's saved answers on the 1,015 (no exclusion applied) and on the 1,013 (exclusions-v1 applied)."""
    data = real_labels()
    kept = apply(data.judgments, load_exclusions(EXCLUSIONS_V1)).kept
    ids = {judgment.annotation_id for judgment in kept}
    return {
        "1015": (data.judgments, data.gpt4),
        "1013": (kept, tuple(p for p in data.gpt4 if p.annotation_id in ids)),
    }


@functools.cache
def real_figures(name: str) -> ArmFigures:
    judgments, predictions = real_sets()[name]
    return analyse(score(judgments, predictions), make_redraws({j.patient_id for j in judgments}))


def test_the_real_file_is_1015_and_1013() -> None:
    assert [len(real_sets()[name][0]) for name in ("1015", "1013")] == [1015, 1013]


def test_gpt4s_known_answers_on_1015() -> None:
    figures = real_figures("1015")
    assert figures.n == 1015
    assert pair(figures.accuracy) == (886, 1015)
    assert pair(figures.inclusion) == (320, 356)
    assert pair(figures.exclusion) == (566, 659)
    assert pair(figures.parsed_only) == (886, 1015)
    assert pair(figures.ruling_out_recall) == (28, 33)
    assert pair(figures.ruling_out_precision) == (28, 42)
    assert figures.evidence.rows == 405
    assert pair(figures.evidence.precision) == (519, 519)
    assert pair(figures.evidence.recall) == (519, 627)


def test_gpt4s_known_answers_on_1013_are_the_same_where_the_two_excluded_rows_change_nothing() -> (
    None
):
    """Both excluded rows are exclusion rules, cite no sentence on either side and were answered correctly
    ("not excluded") by GPT-4, so accuracy and the exclusion figure drop by exactly two and the rest hold."""
    figures = real_figures("1013")
    assert figures.n == 1013
    assert pair(figures.accuracy) == (884, 1013)
    assert pair(figures.inclusion) == (320, 356)
    assert pair(figures.exclusion) == (564, 657)
    assert pair(figures.ruling_out_recall) == (28, 33)
    assert pair(figures.ruling_out_precision) == (28, 42)
    assert figures.evidence.rows == 405
    assert pair(figures.evidence.precision) == (519, 519)
    assert pair(figures.evidence.recall) == (519, 627)


@pytest.mark.parametrize("name", ["1015", "1013"])
def test_gpt4s_other_figures_against_independent_counts(name: str) -> None:
    """Recall of "not enough information" and both confusion matrices, against plain comprehensions over the
    ``Judgment`` and ``Prediction`` fields (not the module)."""
    judgments, predictions = real_sets()[name]
    label = {p.annotation_id: p.label for p in predictions}
    figures = real_figures(name)

    nei = [j for j in judgments if j.consensus == "not enough information"]
    caught = [j for j in nei if label[j.annotation_id] == "not enough information"]
    assert pair(figures.nei_recall) == (len(caught), len(nei))
    assert len(nei) == 293
    assert len(caught) == 255

    for kind in KINDS:
        counts = Counter((j.consensus, label[j.annotation_id]) for j in judgments if j.kind == kind)
        matrix = figures.confusion[kind]
        for row, consensus in enumerate(matrix.rows):
            for column, answered in enumerate(matrix.columns[:4]):
                assert matrix.cells[row][column] == counts[(consensus, answered)], (
                    kind,
                    row,
                    column,
                )
            assert all(
                count == 0 for count in matrix.cells[row][4:]
            )  # GPT-4's answers are all `ok`
            assert sum(matrix.cells[row]) == sum(
                1 for j in judgments if j.kind == kind and j.consensus == consensus
            )
        assert matrix.total == sum(1 for j in judgments if j.kind == kind)


@pytest.mark.parametrize("name", ["1015", "1013"])
def test_gpt4s_kinds_add_up_to_n(name: str) -> None:
    figures = real_figures(name)
    assert (
        figures.accuracy.numerator + sum(r.numerator for r in figures.rates.values()) == figures.n
    )
    assert pair(figures.rates["wrong label"]) == (figures.n - figures.accuracy.numerator, figures.n)
    for kind in FAILURE_KINDS:
        assert pair(figures.rates[kind]) == (0, figures.n)


def test_gpt4s_intervals_carry_the_estimates_and_leave_nothing_out() -> None:
    figures = real_figures("1015")
    for interval_ in (
        figures.accuracy,
        figures.inclusion,
        figures.exclusion,
        figures.nei_recall,
        figures.ruling_out_recall,
        figures.ruling_out_precision,
    ):
        assert interval_.estimate == interval_.numerator / interval_.denominator
        assert interval_.low is not None and interval_.high is not None
        assert interval_.low <= interval_.estimate <= interval_.high
        assert interval_.left_out == 0


def test_the_floor_on_the_real_file_is_656_of_1013_and_equals_the_fixtures() -> None:
    judgments, _ = real_sets()["1013"]
    mine = floor_predictions(judgments)
    assert list(mine) == label_fixtures.floor_predictions(judgments)
    figures = analyse(score(judgments, mine), make_redraws({j.patient_id for j in judgments}))
    assert pair(figures.accuracy) == (656, 1013)
    assert pair(figures.parsed_only) == (656, 1013)


def test_the_floor_on_all_1015_matches_the_fixtures_too() -> None:
    judgments, _ = real_sets()["1015"]
    assert list(floor_predictions(judgments)) == label_fixtures.floor_predictions(judgments)
