"""The comparisons: the primaries and their wording, the secondaries, jointly parsed accuracy, the smallest
detectable difference, the teacher-beats-base rule, and ``planning/07`` §6.4 item 5 on the real file.

Two kinds of test. The constructed ones build ``Judgment`` and ``Prediction`` values by hand (the made-up
three-patient set of ``label_fixtures.py``, 18 judgments, six per patient; and a 53-patient synthetic set for
95% against 98.3% case) and score them, so every figure follows from the construction. The real-file ones read
the pinned label file through the label reader (the eight columns; no note) after the tolerance check passed,
and use no model: NIH's saved GPT-4 answers, and arms built from the label file's own columns.

Mutation checks recorded in the Phase 1.5 IMPLEMENTATION doc §14a.
"""

from __future__ import annotations

import dataclasses
import functools
import statistics
from collections.abc import Collection, Mapping, Sequence

import pytest

from nightingale_coxcomb.instrument.comparisons import (
    ARM_IDS,
    D_ASSUMED,
    DISTINGUISHABLE,
    GPT4,
    K_ASSUMED,
    KNOWN_IDS,
    NOT_DISTINGUISHABLE,
    OPEN_BASE,
    OPEN_FINE_TUNED,
    POWER,
    PRIMARY,
    TEACHER,
    Comparison,
    ComparisonError,
    Comparisons,
    JointlyParsed,
    Primary,
    PrimaryResult,
    accuracy_counts,
    check_paired,
    compare,
    compare_pair,
    smallest_detectable_difference,
    wording_of,
)
from nightingale_coxcomb.instrument.exclusions import apply, load_exclusions
from nightingale_coxcomb.instrument.intervals import (
    ALPHA_95,
    ALPHA_PRIMARY,
    PairedInterval,
    Redraws,
    make_redraws,
    paired_interval,
    paired_values,
    percentile,
)
from nightingale_coxcomb.instrument.labels import Judgment
from nightingale_coxcomb.instrument.predictions import Prediction
from nightingale_coxcomb.instrument.scorer import Scored, score
from tests.label_fixtures import (
    EXCLUSIONS_V1,
    Failure,
    floor_predictions,
    made_up_judgments,
    ok_predictions,
    other_label,
    real_labels,
)

HAIKU = "claude-haiku-5-5"
OPUS = "claude-opus-5-5"
SONNET = "claude-sonnet-5-5"

# The constructed difference that is the same float in every re-draw: 1.0 - 2/3, which is not 1/3 as computed.
A_THIRD = 1.0 - 2 / 3


# --- builders ----------------------------------------------------------------------


@functools.cache
def three_redraws() -> Redraws:
    return make_redraws(("p1", "p2", "p3"))


def result(
    judgments: tuple[Judgment, ...],
    wrong: Collection[int] = (),
    failing: Mapping[int, Failure] | None = None,
) -> tuple[Scored, ...]:
    """The consensus copied, except wrong labels on ``wrong`` and the named failure kinds on ``failing``."""
    fails = failing or {}
    predictions = [
        Prediction(p.annotation_id, fails[p.annotation_id], None, None)
        if p.annotation_id in fails
        else p
        for p in ok_predictions(judgments, frozenset(wrong))
    ]
    return score(judgments, predictions)


def no_reply(ids: Collection[int]) -> dict[int, Failure]:
    return dict.fromkeys(ids, "no reply")


def made_up(
    wrong: Collection[int] = (), failing: Mapping[int, Failure] | None = None
) -> tuple[Scored, ...]:
    return result(made_up_judgments(), wrong, failing)


# Wrong on a third of each patient's six judgments (two each).
A_THIRD_WRONG = (0, 1, 6, 7, 12, 13)

# Seven results over the made-up set, all different (so no comparison is the degenerate identical one).
SEVEN: dict[str, tuple[int, ...]] = {
    OPUS: (),
    SONNET: (0,),
    HAIKU: (0, 6),
    OPEN_BASE: (0, 6, 12, 13),
    OPEN_FINE_TUNED: (0, 6, 12),
    GPT4: (1, 5, 10, 16),
    TEACHER: (3,),
}


def seven() -> dict[str, tuple[Scored, ...]]:
    return {rid: made_up(wrong) for rid, wrong in SEVEN.items()}


def primary(comparisons: Comparisons, name: str) -> Primary:
    return next(p for p in comparisons.primaries if p.name == name)


def computed(p: Primary) -> PrimaryResult:
    assert p.result is not None
    return p.result


def synthetic(patients: int = 53, per: int = 4) -> tuple[Judgment, ...]:
    """``patients`` patients with ``per`` inclusion judgments each, every consensus "included"."""
    return tuple(
        Judgment(i * per + j, f"p{i:02d}", f"NCT{j:08d}", "inclusion", "included", (0,))
        for i in range(patients)
        for j in range(per)
    )


# --- the wording -------------------------------------------------------------------


def interval_of(low: float | None, high: float | None) -> PairedInterval:
    return PairedInterval(1, 1, 0, 1, 0.0, ALPHA_PRIMARY, low, high, 0)


def test_the_wording_has_two_strings_and_no_others() -> None:
    assert DISTINGUISHABLE == "distinguishable on this benchmark"
    assert NOT_DISTINGUISHABLE == "not distinguishable on this benchmark"
    assert {wording_of(interval_of(*edge)) for edge in [(0.1, 0.2), (-0.2, -0.1), (-0.1, 0.1)]} == {
        DISTINGUISHABLE,
        NOT_DISTINGUISHABLE,
    }


@pytest.mark.parametrize(
    ("low", "high", "expected"),
    [
        (0.01, 0.2, DISTINGUISHABLE),
        (-0.2, -0.01, DISTINGUISHABLE),
        (0.0, 0.2, NOT_DISTINGUISHABLE),  # zero exactly on the low endpoint
        (-0.2, 0.0, NOT_DISTINGUISHABLE),  # zero exactly on the high endpoint
        (0.0, 0.0, NOT_DISTINGUISHABLE),  # a zero-width interval at zero
        (-0.1, 0.1, NOT_DISTINGUISHABLE),
        (-1e-300, 1e-300, NOT_DISTINGUISHABLE),
        (1e-300, 1e-299, DISTINGUISHABLE),
    ],
)
def test_the_wordings_edges(low: float, high: float, expected: str) -> None:
    assert wording_of(interval_of(low, high)) == expected


@pytest.mark.parametrize(("low", "high"), [(None, None), (None, 0.1), (0.1, None)])
def test_a_primary_with_no_interval_is_an_error_not_a_wording(
    low: float | None, high: float | None
) -> None:
    with pytest.raises(ComparisonError, match="no interval"):
        wording_of(interval_of(low, high))


# --- constructed differences -------------------------------------------------------


def test_two_identical_results_are_exactly_zero_with_a_zero_width_interval() -> None:
    same = made_up((0, 6, 12))
    out = compare({OPEN_BASE: same, HAIKU: same}, three_redraws())
    p1 = computed(primary(out, "P1"))
    difference = p1.comparison.difference
    assert (difference.estimate, difference.low, difference.high) == (0.0, 0.0, 0.0)
    assert difference.left_out == 0
    assert p1.wording == NOT_DISTINGUISHABLE


def test_a_difference_known_in_every_redraw_is_distinguishable_with_a_zero_width_interval() -> None:
    right, third_wrong = made_up(), made_up(A_THIRD_WRONG)
    out = compare({OPEN_BASE: right, HAIKU: third_wrong}, three_redraws())
    difference = computed(primary(out, "P1")).comparison.difference
    assert A_THIRD != 1 / 3  # as computed: the float of 1.0 - 2/3
    assert (difference.estimate, difference.low, difference.high) == (A_THIRD, A_THIRD, A_THIRD)
    assert difference.low == pytest.approx(1 / 3)
    assert computed(primary(out, "P1")).wording == DISTINGUISHABLE


def test_the_reverse_order_gives_the_negative_and_is_distinguishable_by_its_high_endpoint() -> None:
    right, third_wrong = made_up(), made_up(A_THIRD_WRONG)
    out = compare({OPEN_BASE: third_wrong, HAIKU: right}, three_redraws())
    difference = computed(primary(out, "P1")).comparison.difference
    assert (difference.estimate, difference.low, difference.high) == (-A_THIRD, -A_THIRD, -A_THIRD)
    assert difference.high is not None and difference.high < 0
    assert computed(primary(out, "P1")).wording == DISTINGUISHABLE


def test_a_pair_that_differs_but_overlaps_zero_is_not_distinguishable() -> None:
    teacher_misses_p1 = made_up(range(0, 6))
    base_misses_p2 = made_up(range(6, 12))
    out = compare({OPEN_BASE: teacher_misses_p1, HAIKU: base_misses_p2}, three_redraws())
    p1 = computed(primary(out, "P1"))
    assert p1.comparison.difference.low is not None and p1.comparison.difference.low < 0
    assert p1.comparison.difference.high is not None and p1.comparison.difference.high > 0
    assert p1.wording == NOT_DISTINGUISHABLE


# --- primaries: computed or absent -------------------------------------------------


def test_the_primaries_are_the_constants_in_order_and_a_minus_b() -> None:
    assert PRIMARY == (
        ("P1", OPEN_BASE, HAIKU),
        ("P2", OPEN_FINE_TUNED, OPEN_BASE),
        ("P3", OPUS, HAIKU),
    )
    out = compare(seven(), three_redraws())
    assert [(p.name, p.a, p.b) for p in out.primaries] == list(PRIMARY)
    for p in out.primaries:
        comparison = computed(p).comparison
        assert (comparison.a, comparison.b) == (p.a, p.b)


def test_with_arm_5_missing_p2_is_absent_with_its_missing_id_named_and_p1_p3_are_computed() -> None:
    results = {rid: made_up(SEVEN[rid]) for rid in (OPUS, HAIKU, OPEN_BASE)}
    out = compare(results, three_redraws())
    p2 = primary(out, "P2")
    assert (p2.result, p2.missing) == (None, (OPEN_FINE_TUNED,))
    assert primary(out, "P1").result is not None and primary(out, "P3").result is not None
    assert len(out.primaries) == 3


def test_with_one_of_p1s_arms_missing_p1_is_absent_and_names_it() -> None:
    results = {rid: made_up(SEVEN[rid]) for rid in (OPUS, HAIKU, OPEN_FINE_TUNED)}
    out = compare(results, three_redraws())
    assert (primary(out, "P1").result, primary(out, "P1").missing) == (None, (OPEN_BASE,))
    assert (primary(out, "P2").result, primary(out, "P2").missing) == (None, (OPEN_BASE,))
    assert primary(out, "P3").result is not None


def test_with_both_arms_of_a_primary_missing_both_are_named_in_the_primarys_order() -> None:
    out = compare({OPUS: made_up(), SONNET: made_up((0,))}, three_redraws())
    assert primary(out, "P1").missing == (OPEN_BASE, HAIKU)
    assert primary(out, "P2").missing == (OPEN_FINE_TUNED, OPEN_BASE)
    assert primary(out, "P3").missing == (HAIKU,)
    assert all(p.result is None for p in out.primaries)


def test_a_primary_is_computed_or_absent_never_both_or_neither() -> None:
    one = computed(primary(compare(seven(), three_redraws()), "P1"))
    with pytest.raises(ComparisonError, match="computed or absent"):
        Primary("P1", OPEN_BASE, HAIKU, (HAIKU,), one)
    with pytest.raises(ComparisonError, match="computed or absent"):
        Primary("P1", OPEN_BASE, HAIKU, (), None)
    with pytest.raises(ComparisonError, match="not the primary's"):
        Primary("P3", OPUS, HAIKU, (), one)


def test_a_primary_refuses_sides_or_missing_ids_that_are_not_its_own() -> None:
    with pytest.raises(ComparisonError, match="not one of PRIMARY"):
        Primary("P1", HAIKU, OPEN_BASE, (HAIKU,), None)
    with pytest.raises(ComparisonError, match="not one of PRIMARY"):
        Primary("P4", OPUS, SONNET, (OPUS,), None)
    with pytest.raises(ComparisonError, match="its own sides"):
        Primary("P1", OPEN_BASE, HAIKU, (OPUS,), None)
    with pytest.raises(ComparisonError, match="its own sides"):
        Primary("P1", OPEN_BASE, HAIKU, (HAIKU, OPEN_BASE), None)


def test_a_primary_result_refuses_a_wording_or_level_the_code_would_not_choose() -> None:
    one = computed(primary(compare(seven(), three_redraws()), "P1"))
    other = NOT_DISTINGUISHABLE if one.wording == DISTINGUISHABLE else DISTINGUISHABLE
    with pytest.raises(ComparisonError, match="the wording must be the interval's"):
        dataclasses.replace(one, wording=other)
    at_95 = dataclasses.replace(
        one.comparison,
        difference=dataclasses.replace(one.comparison.difference, alpha=ALPHA_95),
    )
    with pytest.raises(ComparisonError, match="ALPHA_PRIMARY"):
        dataclasses.replace(one, comparison=at_95)


def test_a_teacher_rule_refuses_an_outcome_level_or_sides_the_code_would_not_choose() -> None:
    rule = compare(
        {TEACHER: made_up(), OPEN_BASE: made_up(A_THIRD_WRONG)}, three_redraws()
    ).teacher_rule
    assert rule is not None and rule.holds is True
    with pytest.raises(ComparisonError, match="holds exactly when"):
        dataclasses.replace(rule, holds=False)
    difference = rule.comparison.difference
    with pytest.raises(ComparisonError, match="at 95%"):
        dataclasses.replace(
            rule,
            comparison=dataclasses.replace(
                rule.comparison, difference=dataclasses.replace(difference, alpha=ALPHA_PRIMARY)
            ),
        )
    with pytest.raises(ComparisonError, match="teacher minus the base arm"):
        dataclasses.replace(rule, comparison=Comparison(OPEN_BASE, TEACHER, difference, False))
    same = compare({TEACHER: made_up(), OPEN_BASE: made_up()}, three_redraws()).teacher_rule
    assert same is not None and same.comparison.difference.low == 0.0
    with pytest.raises(ComparisonError, match="holds exactly when"):
        dataclasses.replace(same, holds=True)


def test_every_comparison_carries_the_alpha_it_was_asked_for() -> None:
    out = compare(seven(), three_redraws())
    for p in out.primaries:
        comparison = computed(p).comparison
        assert comparison.difference.alpha == ALPHA_PRIMARY
        assert computed(p).jointly_parsed.a.alpha == ALPHA_95
        assert computed(p).jointly_parsed.b.alpha == ALPHA_95
    assert out.secondaries and all(c.difference.alpha == ALPHA_95 for c in out.secondaries)
    assert out.teacher_rule is not None and out.teacher_rule.comparison.difference.alpha == ALPHA_95
    assert ALPHA_PRIMARY == 0.05 / 3


def test_the_primaries_are_computed_at_98_3_and_equal_the_paired_interval_there() -> None:
    out = compare(seven(), three_redraws())
    p3 = computed(primary(out, "P3")).comparison.difference
    at_98 = paired_interval(
        accuracy_counts(made_up(SEVEN[OPUS]), three_redraws()),
        accuracy_counts(made_up(SEVEN[HAIKU]), three_redraws()),
        three_redraws(),
        ALPHA_PRIMARY,
    )
    assert p3 == at_98
    assert p3.alpha != ALPHA_95


# --- the secondaries ---------------------------------------------------------------


def test_with_all_five_arms_the_secondaries_are_the_seven_non_primary_pairs_earlier_arm_first() -> (
    None
):
    out = compare({rid: made_up(SEVEN[rid]) for rid in ARM_IDS}, three_redraws())
    pairs = [(c.a, c.b) for c in out.secondaries]
    expected = [
        (OPUS, SONNET),
        (OPUS, OPEN_BASE),
        (OPUS, OPEN_FINE_TUNED),
        (SONNET, HAIKU),
        (SONNET, OPEN_BASE),
        (SONNET, OPEN_FINE_TUNED),
        (HAIKU, OPEN_FINE_TUNED),
    ]
    assert pairs == expected
    taken = {frozenset((a, b)) for _, a, b in PRIMARY}
    assert all(frozenset(pair) not in taken for pair in pairs)
    for a, b in pairs:
        assert ARM_IDS.index(a) < ARM_IDS.index(b)


def test_no_secondary_has_a_wording_and_none_can_be_given_one() -> None:
    out = compare(seven(), three_redraws())
    assert out.secondaries
    names = {f.name for f in dataclasses.fields(Comparison)}
    assert "wording" not in names
    for c in out.secondaries:
        assert not hasattr(c, "wording")
        with pytest.raises(dataclasses.FrozenInstanceError):
            c.wording = DISTINGUISHABLE  # type: ignore[attr-defined]
    with pytest.raises(TypeError):
        Comparison(OPUS, HAIKU, out.secondaries[0].difference, False, wording=DISTINGUISHABLE)  # type: ignore[call-arg]
    assert "wording" in {f.name for f in dataclasses.fields(PrimaryResult)}


def test_the_full_set_has_every_secondary_kind() -> None:
    out = compare(seven(), three_redraws())
    pairs = [(c.a, c.b) for c in out.secondaries]
    assert sum(b == GPT4 for _, b in pairs) == 5
    assert [a for a, b in pairs if b == GPT4] == list(ARM_IDS)
    assert (TEACHER, OPEN_FINE_TUNED) in pairs
    assert (
        TEACHER,
        OPEN_BASE,
    ) not in pairs  # the teacher against base is the rule, not a secondary
    assert len(pairs) == 7 + 5 + 1


def test_the_teacher_pair_needs_both_and_the_gpt4_pairs_need_gpt4() -> None:
    no_gpt4 = {rid: made_up(SEVEN[rid]) for rid in (*ARM_IDS, TEACHER)}
    assert not any(GPT4 in (c.a, c.b) for c in compare(no_gpt4, three_redraws()).secondaries)
    no_student = {rid: made_up(SEVEN[rid]) for rid in (OPUS, HAIKU, TEACHER)}
    assert (TEACHER, OPEN_FINE_TUNED) not in [
        (c.a, c.b) for c in compare(no_student, three_redraws()).secondaries
    ]


# --- the GPT-4 caveat --------------------------------------------------------------


def test_gpt4_anchoring_is_true_exactly_on_the_comparisons_with_gpt4_on_one_side() -> None:
    out = compare(seven(), three_redraws())
    every = [
        *(computed(p).comparison for p in out.primaries),
        *out.secondaries,
        out.teacher_rule.comparison if out.teacher_rule else None,
    ]
    comparisons = [c for c in every if c is not None]
    assert len(comparisons) == 3 + 13 + 1
    assert [c for c in comparisons if c.gpt4_anchoring] == [
        c for c in comparisons if GPT4 in (c.a, c.b)
    ]
    assert sum(c.gpt4_anchoring for c in comparisons) == 5
    assert all(c.gpt4_anchoring == (GPT4 in (c.a, c.b)) for c in comparisons)


def test_the_gpt4_field_cannot_be_given_a_value_that_contradicts_the_sides() -> None:
    difference = interval_of(0.0, 0.1)
    with pytest.raises(ComparisonError, match="gpt4_anchoring"):
        Comparison(OPUS, GPT4, difference, False)
    with pytest.raises(ComparisonError, match="gpt4_anchoring"):
        Comparison(OPUS, HAIKU, difference, True)
    assert Comparison(OPUS, GPT4, difference, True).gpt4_anchoring
    assert Comparison(GPT4, OPUS, difference, True).gpt4_anchoring


def test_a_comparison_needs_two_different_known_ids() -> None:
    difference = interval_of(0.0, 0.1)
    with pytest.raises(ComparisonError, match="two different known"):
        Comparison(OPUS, OPUS, difference, False)
    with pytest.raises(ComparisonError, match="two different known"):
        Comparison(OPUS, "claude-opus-5-6", difference, False)


# --- jointly parsed ----------------------------------------------------------------


def test_jointly_parsed_is_the_judgments_both_answered_ok_and_each_accuracy_over_them() -> None:
    # A: no reply on 0, unparseable on 7, a wrong label on 1.
    # B: unparseable on 7, cut off on 13, wrong labels on 2 and 8.
    a = made_up(wrong=(1,), failing={0: "no reply", 7: "unparseable"})
    b = made_up(wrong=(2, 8), failing={7: "unparseable", 13: "cut off"})
    out = compare({OPEN_BASE: a, HAIKU: b}, three_redraws())
    joint = computed(primary(out, "P1")).jointly_parsed
    joint_ids = set(range(18)) - {0, 7, 13}  # answered ok by both, by hand
    assert joint.n == len(joint_ids) == 15
    # A is right on every joint judgment but 1; B is wrong on 2 and 8.
    assert (joint.a.numerator, joint.a.denominator) == (14, 15)
    assert (joint.b.numerator, joint.b.denominator) == (13, 15)
    assert joint.a.estimate == 14 / 15 and joint.b.estimate == 13 / 15
    assert joint.a.alpha == joint.b.alpha == ALPHA_95
    # A wrong label is an `ok` answer, so judgment 1 is in the set although A got it wrong.
    assert 1 in joint_ids


def test_jointly_parsed_is_not_each_results_own_ok_set() -> None:
    a = made_up(failing={0: "no reply"})
    b = made_up(failing={17: "no reply"})
    joint = computed(
        primary(compare({OPEN_BASE: a, HAIKU: b}, three_redraws()), "P1")
    ).jointly_parsed
    assert joint.a.denominator == joint.b.denominator == joint.n == 16  # not 17 each


def test_a_patient_with_no_jointly_parsed_judgment_is_zero_zero_and_does_not_raise() -> None:
    every_p3_fails = no_reply(range(12, 18))
    a = made_up(failing=every_p3_fails)
    b = made_up()
    joint_ids = {s.judgment.annotation_id for s in a if s.judgment.patient_id != "p3"}
    assert accuracy_counts(a, three_redraws(), joint_ids)["p3"] == (0, 0)
    joint = computed(
        primary(compare({OPEN_BASE: a, HAIKU: b}, three_redraws()), "P1")
    ).jointly_parsed
    assert joint.n == 12
    assert (joint.a.denominator, joint.b.denominator) == (12, 12)
    # D6 applies as built: the re-draws that draw only p3 have no denominator and are left out of this figure.
    assert joint.a.left_out > 0 and joint.a.left_out == joint.b.left_out
    assert (joint.a.low is None) == (joint.a.left_out > 500)


def test_nothing_jointly_parsed_is_none_predicted_not_a_number() -> None:
    a = made_up(failing=no_reply(range(0, 9)))
    b = made_up(failing=no_reply(range(9, 18)))
    joint = computed(
        primary(compare({OPEN_BASE: a, HAIKU: b}, three_redraws()), "P1")
    ).jointly_parsed
    assert joint.n == 0
    assert (joint.a.estimate, joint.a.low, joint.a.high) == (None, None, None)
    assert (joint.b.estimate, joint.b.low, joint.b.high) == (None, None, None)


# --- accuracy_counts ---------------------------------------------------------------


def test_accuracy_counts_keys_every_redraws_patient_and_counts_by_hand() -> None:
    counts = accuracy_counts(made_up((0, 1, 6)), three_redraws())
    assert list(counts) == ["p1", "p2", "p3"]
    assert counts == {"p1": (4, 6), "p2": (5, 6), "p3": (6, 6)}


def test_a_failure_counts_as_wrong_in_accuracy() -> None:
    counts = accuracy_counts(made_up(failing={0: "no reply", 6: "cut off"}), three_redraws())
    assert counts == {"p1": (5, 6), "p2": (5, 6), "p3": (6, 6)}


def test_a_judgment_for_a_patient_not_among_the_redraws_is_refused() -> None:
    with pytest.raises(ComparisonError, match="p3"):
        accuracy_counts(made_up(), make_redraws(("p1", "p2")))


def test_a_redraws_patient_with_no_judgment_is_refused_without_only() -> None:
    with pytest.raises(ComparisonError, match="p4"):
        accuracy_counts(made_up(), make_redraws(("p1", "p2", "p3", "p4")))


def test_with_only_a_patient_left_with_none_is_an_explicit_zero_zero() -> None:
    counts = accuracy_counts(made_up((0,)), make_redraws(("p1", "p2", "p3", "p4")), only={0, 1, 12})
    assert counts == {"p1": (1, 2), "p2": (0, 0), "p3": (1, 1), "p4": (0, 0)}
    assert accuracy_counts(made_up(), three_redraws(), only=set()) == {
        "p1": (0, 0),
        "p2": (0, 0),
        "p3": (0, 0),
    }


def test_an_only_id_that_is_not_a_judgment_is_refused() -> None:
    with pytest.raises(ComparisonError, match="99"):
        accuracy_counts(made_up(), three_redraws(), only={0, 99})


def test_accuracy_counts_is_what_intervals_expects_so_the_pooled_figure_is_over_n() -> None:
    counts = accuracy_counts(made_up(A_THIRD_WRONG), three_redraws())
    assert sum(c for c, _ in counts.values()) == 12 and sum(t for _, t in counts.values()) == 18


# --- the pairing check -------------------------------------------------------------


def test_results_over_different_judgments_are_refused_naming_the_result_and_the_annotation() -> (
    None
):
    changed = tuple(
        dataclasses.replace(j, consensus="included") if j.annotation_id == 7 else j
        for j in made_up_judgments()
    )
    other = result(changed)
    assert other[7].judgment != made_up()[7].judgment
    with pytest.raises(ComparisonError, match=rf"{OPEN_BASE}.*annotation_id 7"):
        check_paired({HAIKU: made_up(), OPEN_BASE: other})


def test_the_same_judgments_in_another_order_are_refused() -> None:
    base = made_up()
    reordered = (base[1], base[0], *base[2:])
    with pytest.raises(ComparisonError, match=rf"{OPEN_BASE}.*annotation_id 1"):
        check_paired({HAIKU: base, OPEN_BASE: reordered})


def test_a_result_with_fewer_or_more_judgments_is_refused() -> None:
    base = made_up()
    with pytest.raises(ComparisonError, match=rf"{OPEN_BASE}.*annotation_id 17"):
        check_paired({HAIKU: base, OPEN_BASE: base[:-1]})
    with pytest.raises(ComparisonError, match=rf"{OPEN_BASE}.*annotation_id 17"):
        check_paired({HAIKU: base[:-1], OPEN_BASE: base})


def test_an_id_outside_the_known_ones_is_refused_and_named() -> None:
    with pytest.raises(ComparisonError, match="claude-haiku-5-6"):
        check_paired({HAIKU: made_up(), "claude-haiku-5-6": made_up()})
    with pytest.raises(ComparisonError, match="claude-haiku-5-6"):
        compare({"claude-haiku-5-6": made_up()}, three_redraws())


def test_an_empty_result_a_repeated_annotation_and_no_results_are_refused() -> None:
    with pytest.raises(ComparisonError, match="no results"):
        check_paired({})
    with pytest.raises(ComparisonError, match=OPUS):
        check_paired({OPUS: ()})
    base = made_up()
    with pytest.raises(ComparisonError, match="more than once"):
        check_paired({OPUS: (*base, base[0])})


def test_a_pairing_failure_stops_compare_before_anything_is_computed() -> None:
    with pytest.raises(ComparisonError, match=OPEN_BASE):
        compare({HAIKU: made_up(), OPEN_BASE: made_up()[:-1]}, three_redraws())


def test_compare_refuses_redraws_that_do_not_fit_the_results() -> None:
    with pytest.raises(ComparisonError, match="p3"):
        compare({OPEN_BASE: made_up(), HAIKU: made_up()}, make_redraws(("p1", "p2")))
    with pytest.raises(ComparisonError, match="p4"):
        compare({OPEN_BASE: made_up(), HAIKU: made_up()}, make_redraws(("p1", "p2", "p3", "p4")))


def test_equal_results_in_a_different_input_order_compare_the_same() -> None:
    forward = compare(seven(), three_redraws())
    backward = compare(dict(reversed(list(seven().items()))), three_redraws())
    assert forward == backward


# --- d and k -----------------------------------------------------------------------


def test_d_and_k_by_hand_on_a_known_construction() -> None:
    a_wrong, b_wrong = {0, 1, 6}, {1, 7, 12, 13}
    out = compare({OPEN_BASE: made_up(a_wrong), HAIKU: made_up(b_wrong)}, three_redraws())
    measured = computed(primary(out, "P1")).detectable
    # Exactly one right: A right and B wrong on 7, 12, 13; A wrong and B right on 0, 6.  Both wrong on 1.
    n, only_a, only_b = 18, 3, 2
    d = (only_a + only_b) / n
    estimate = (only_a - only_b) / n
    assert measured.d == d == 5 / 18
    # The paired re-draws' variance, from the values and the hand-written counts, not from the module.
    a_counts = {"p1": (4, 6), "p2": (5, 6), "p3": (6, 6)}
    b_counts = {"p1": (5, 6), "p2": (5, 6), "p3": (4, 6)}
    values, left_out = paired_values(a_counts, b_counts, three_redraws())
    assert left_out == 0
    k = statistics.pvariance(values) / ((d - estimate**2) / n)
    assert measured.k == pytest.approx(k, rel=1e-12)
    assert measured.with_power == pytest.approx(smallest_detectable_difference(d, k, n), rel=1e-12)
    assert measured.line_only == pytest.approx(
        smallest_detectable_difference(d, k, n, power=None), rel=1e-12
    )
    assert measured.line_only is not None and measured.with_power is not None
    assert measured.line_only < measured.with_power


def test_k_is_none_when_the_two_never_disagree_and_so_are_both_figures() -> None:
    same = made_up((0, 6, 12))
    measured = computed(
        primary(compare({OPEN_BASE: same, HAIKU: same}, three_redraws()), "P1")
    ).detectable
    assert measured.d == 0.0
    assert (measured.k, measured.with_power, measured.line_only) == (None, None, None)


def test_k_is_none_when_every_judgment_is_a_disagreement_in_one_direction() -> None:
    # d = 1 and the estimate is 1: independent judgments would have no variance either.
    measured = computed(
        primary(compare({OPEN_BASE: made_up(), HAIKU: made_up(range(18))}, three_redraws()), "P1")
    ).detectable
    assert measured.d == 1.0
    assert (measured.k, measured.with_power, measured.line_only) == (None, None, None)


def test_k_follows_the_papers_variance_over_the_independent_judgments_variance() -> None:
    a, b = made_up((0, 1)), made_up((6, 7, 12))
    measured = computed(
        primary(compare({OPEN_BASE: a, HAIKU: b}, three_redraws()), "P1")
    ).detectable
    values, _ = paired_values(
        accuracy_counts(a, three_redraws()), accuracy_counts(b, three_redraws()), three_redraws()
    )
    d, estimate, n = 5 / 18, (16 / 18) - (15 / 18), 18
    literal = statistics.pvariance(values) / ((d - estimate**2) / n)
    assert measured.k == pytest.approx(literal, rel=1e-12)
    assert measured.k != pytest.approx(statistics.pvariance(values) / (d / n))  # not d / N


# --- the smallest detectable difference --------------------------------------------


def test_the_before_run_figure_is_5_6_points_and_4_1_without_the_power_term() -> None:
    assert (D_ASSUMED, K_ASSUMED, POWER) == (0.10, 3, 0.80)
    with_power = smallest_detectable_difference(0.10, 3, 1013)
    line_only = smallest_detectable_difference(0.10, 3, 1013, power=None)
    assert round(100 * with_power, 1) == 5.6 and round(with_power, 4) == 0.0557
    assert round(100 * line_only, 1) == 4.1 and round(line_only, 4) == 0.0412
    # Defaults: the primaries' alpha and 80% power.
    assert smallest_detectable_difference(0.10, 3, 1013, ALPHA_PRIMARY, 0.80) == with_power


def test_the_before_run_figure_is_in_compares_result_at_the_scored_n() -> None:
    before = compare(seven(), three_redraws()).before_run
    assert (before.n, before.d, before.k, before.alpha, before.power) == (
        18,
        D_ASSUMED,
        K_ASSUMED,
        ALPHA_PRIMARY,
        POWER,
    )
    assert before.with_power == smallest_detectable_difference(0.10, 3, 18)
    assert before.line_only == smallest_detectable_difference(0.10, 3, 18, power=None)


def test_it_falls_as_n_grows_and_rises_with_k_and_with_d() -> None:
    sizes = [smallest_detectable_difference(0.10, 3, n) for n in (100, 500, 1013, 5000)]
    assert sizes == sorted(sizes, reverse=True)
    spreads = [smallest_detectable_difference(0.10, k, 1013) for k in (1, 2, 3, 6)]
    assert spreads == sorted(spreads)
    shares = [smallest_detectable_difference(d, 3, 1013) for d in (0.05, 0.10, 0.20)]
    assert shares == sorted(shares)
    assert smallest_detectable_difference(
        0.10, 3, 1013, power=None
    ) < smallest_detectable_difference(0.10, 3, 1013)


def test_it_is_zero_with_no_disagreement_and_refuses_what_makes_no_sense() -> None:
    assert smallest_detectable_difference(0.0, 3, 1013) == 0.0
    for args in [(-0.1, 3, 1013), (1.1, 3, 1013), (0.1, -1, 1013), (0.1, 3, 0), (0.1, 3, 1.5)]:
        with pytest.raises(ComparisonError):
            smallest_detectable_difference(*args)  # type: ignore[arg-type]
    for bad in (0.0, 1.0, True, float("nan")):
        with pytest.raises(ComparisonError):
            smallest_detectable_difference(0.1, 3, 1013, alpha=bad)
    for bad_power in (0.0, 1.0, -0.5):
        with pytest.raises(ComparisonError):
            smallest_detectable_difference(0.1, 3, 1013, power=bad_power)


# --- the teacher-beats-base rule ---------------------------------------------------


def test_the_rule_holds_when_the_teacher_is_right_everywhere_and_the_base_wrong_on_a_third() -> (
    None
):
    out = compare({TEACHER: made_up(), OPEN_BASE: made_up(A_THIRD_WRONG)}, three_redraws())
    rule = out.teacher_rule
    assert rule is not None and rule.holds
    assert (rule.comparison.a, rule.comparison.b) == (TEACHER, OPEN_BASE)
    assert rule.comparison.difference.low == A_THIRD > 0
    assert rule.comparison.gpt4_anchoring is False


def test_the_rule_fails_on_two_identical_results_where_low_is_exactly_zero() -> None:
    same = made_up((3, 9))
    rule = compare({TEACHER: same, OPEN_BASE: same}, three_redraws()).teacher_rule
    assert rule is not None and not rule.holds
    assert rule.comparison.difference.low == 0.0


def test_the_rule_fails_when_the_interval_straddles_zero_and_when_the_teacher_is_worse() -> None:
    straddling = compare(
        {TEACHER: made_up(range(0, 6)), OPEN_BASE: made_up(range(6, 12))}, three_redraws()
    ).teacher_rule
    assert straddling is not None and not straddling.holds
    assert straddling.comparison.difference.low is not None
    assert straddling.comparison.difference.low < 0 < (straddling.comparison.difference.high or 0)
    worse = compare(
        {TEACHER: made_up(A_THIRD_WRONG), OPEN_BASE: made_up()}, three_redraws()
    ).teacher_rule
    assert worse is not None and not worse.holds


def test_the_rule_uses_95_not_98_3() -> None:
    # The base is wrong on two of four judgments for four of 53 patients; the teacher is right everywhere.
    judgments = synthetic()
    redraws = make_redraws({j.patient_id for j in judgments})
    teacher = result(judgments)
    wrong = {
        j.annotation_id for j in judgments if int(j.patient_id[1:]) < 4 and j.annotation_id % 4 < 2
    }
    base = result(judgments, wrong)
    rule = compare({TEACHER: teacher, OPEN_BASE: base}, redraws).teacher_rule
    assert rule is not None
    assert rule.comparison.difference.alpha == ALPHA_95
    assert rule.comparison.difference.low is not None and rule.comparison.difference.low > 0
    assert rule.holds
    # The same two results at 98.3% do not clear zero: the wrong level would fail the rule.
    at_98 = compare_pair(TEACHER, teacher, OPEN_BASE, base, redraws, ALPHA_PRIMARY)
    assert at_98.difference.low == 0.0


def test_the_rule_is_absent_without_both_and_has_no_wording() -> None:
    assert compare({TEACHER: made_up(), OPUS: made_up()}, three_redraws()).teacher_rule is None
    assert compare({OPEN_BASE: made_up(), OPUS: made_up()}, three_redraws()).teacher_rule is None
    rule = compare({TEACHER: made_up(), OPEN_BASE: made_up()}, three_redraws()).teacher_rule
    assert rule is not None
    assert not hasattr(rule, "wording") and not hasattr(rule.comparison, "wording")


# --- the one extraction in intervals.py --------------------------------------------


def test_paired_values_sorted_give_paired_intervals_endpoints_through_percentile() -> None:
    a = accuracy_counts(made_up((0, 1, 6)), three_redraws())
    b = accuracy_counts(made_up((1, 7, 12, 13)), three_redraws())
    for alpha in (ALPHA_95, ALPHA_PRIMARY):
        values, left_out = paired_values(a, b, three_redraws())
        ordered = sorted(values)
        out = paired_interval(a, b, three_redraws(), alpha)
        assert out.left_out == left_out == 0
        assert out.low == percentile(ordered, alpha / 2)
        assert out.high == percentile(ordered, 1 - alpha / 2)
        assert len(values) == three_redraws().count


def test_paired_values_are_in_redraw_order_not_sorted() -> None:
    a = accuracy_counts(made_up((0, 1, 6)), three_redraws())
    b = accuracy_counts(made_up((1, 7, 12, 13)), three_redraws())
    values, _ = paired_values(a, b, three_redraws())
    assert list(values) != sorted(values)


# --- the real file -----------------------------------------------------------------


@functools.cache
def real_1013() -> tuple[tuple[Judgment, ...], tuple[Prediction, ...]]:
    """The 1,013 judgments after exclusions-v1, and NIH's saved GPT-4 answers for exactly those."""
    data = real_labels()
    kept = apply(data.judgments, load_exclusions(EXCLUSIONS_V1)).kept
    ids = {j.annotation_id for j in kept}
    return kept, tuple(p for p in data.gpt4 if p.annotation_id in ids)


@functools.cache
def real_redraws() -> Redraws:
    return make_redraws({j.patient_id for j in real_1013()[0]})


@functools.cache
def real_gpt4() -> tuple[Scored, ...]:
    kept, gpt4 = real_1013()
    return score(kept, gpt4)


def real_consensus() -> list[Prediction]:
    kept, _ = real_1013()
    return [Prediction(j.annotation_id, "ok", j.consensus, j.consensus_sentences) for j in kept]


def test_item_5_gpt4_against_itself_is_exactly_zero_at_both_levels() -> None:
    """``planning/07`` §6.4 item 5, on NIH's saved GPT-4 answers (a copy of them stands in as an arm)."""
    gpt4 = real_gpt4()
    assert len(gpt4) == 1013
    for alpha in (ALPHA_95, ALPHA_PRIMARY):
        comparison = compare_pair(GPT4, gpt4, OPEN_BASE, gpt4, real_redraws(), alpha)
        difference = comparison.difference
        assert (difference.estimate, difference.low, difference.high) == (0.0, 0.0, 0.0)
        assert difference.left_out == 0
        assert (difference.numerator_a, difference.numerator_b) == (884, 884)
        assert difference.alpha == alpha
        assert wording_of(difference) == NOT_DISTINGUISHABLE
        assert comparison.gpt4_anchoring is True


def test_a_result_better_by_one_judgment_is_not_distinguishable_and_its_low_is_exactly_zero() -> (
    None
):
    kept, gpt4 = real_1013()
    wrong_ids = [s.judgment.annotation_id for s in real_gpt4() if s.verdict != "correct"]
    assert len(wrong_ids) == 1013 - 884
    fixed_id = wrong_ids[0]
    better = [
        Prediction(p.annotation_id, "ok", j.consensus, p.sentences)
        if p.annotation_id == fixed_id
        else p
        for j, p in zip(kept, gpt4, strict=True)
    ]
    improved = score(kept, better)
    comparison = compare_pair(OPEN_BASE, improved, GPT4, real_gpt4(), real_redraws(), ALPHA_PRIMARY)
    difference = comparison.difference
    assert (difference.numerator_a, difference.numerator_b) == (885, 884)
    assert difference.estimate == 885 / 1013 - 884 / 1013
    # The re-draws that miss the one patient give exactly 0.0, and they are over 1% of all of them.
    assert difference.low == 0.0
    assert difference.high is not None and difference.high > 0
    assert wording_of(difference) == NOT_DISTINGUISHABLE
    assert (
        compare_pair(OPEN_BASE, improved, GPT4, real_gpt4(), real_redraws()).difference.low == 0.0
    )


def real_arms() -> dict[str, tuple[Scored, ...]]:
    """All seven IDs from the label file's own columns; no model. The shape is tested, not any figure."""
    kept, gpt4 = real_1013()
    consensus = real_consensus()
    haiku = [
        Prediction(p.annotation_id, "unparseable", None, None) if i % 7 == 0 else p
        for i, p in enumerate(gpt4)
    ]
    student = [
        f if i % 2 == 0 else c
        for i, (f, c) in enumerate(zip(floor_predictions(kept), consensus, strict=True))
    ]
    teacher = [
        Prediction(c.annotation_id, "ok", other_label(j), None) if i % 5 == 0 else c
        for i, (j, c) in enumerate(zip(kept, consensus, strict=True))
    ]
    return {
        OPUS: score(kept, consensus),
        SONNET: score(kept, gpt4),
        HAIKU: score(kept, haiku),
        OPEN_BASE: score(kept, floor_predictions(kept)),
        OPEN_FINE_TUNED: score(kept, student),
        GPT4: real_gpt4(),
        TEACHER: score(kept, teacher),
    }


def test_all_seven_ids_on_the_real_1013_have_the_whole_shape() -> None:
    out = compare(real_arms(), real_redraws())
    assert out.n == 1013
    assert [(p.name, p.a, p.b) for p in out.primaries] == list(PRIMARY)
    for p in out.primaries:
        assert p.result is not None and p.missing == ()
        assert p.result.comparison.difference.alpha == ALPHA_PRIMARY
        assert p.result.wording in {DISTINGUISHABLE, NOT_DISTINGUISHABLE}
        assert isinstance(p.result.jointly_parsed, JointlyParsed)
    pairs = [(c.a, c.b) for c in out.secondaries]
    assert len(pairs) == 7 + 5 + 1
    assert len([pair for pair in pairs if pair[1] == GPT4]) == 5
    assert (TEACHER, OPEN_FINE_TUNED) in pairs
    assert all(c.difference.alpha == ALPHA_95 for c in out.secondaries)
    assert [c.gpt4_anchoring for c in out.secondaries] == [GPT4 in pair for pair in pairs]
    assert out.teacher_rule is not None
    assert out.teacher_rule.comparison.difference.alpha == ALPHA_95
    assert out.before_run.n == 1013
    assert round(out.before_run.with_power, 4) == 0.0557
    assert round(out.before_run.line_only, 4) == 0.0412
    # Haiku is not `ok` on every seventh judgment, so its jointly parsed set is smaller than 1,013.
    haiku_pair = computed(primary(out, "P3")).jointly_parsed
    assert haiku_pair.n == 1013 - len(range(0, 1013, 7))
    assert (*ARM_IDS, GPT4, TEACHER) == KNOWN_IDS


def test_the_real_arms_pass_the_pairing_check_and_a_dropped_judgment_would_not() -> None:
    arms = real_arms()
    check_paired(arms)
    arms[HAIKU] = arms[HAIKU][:-1]
    with pytest.raises(ComparisonError, match=HAIKU):
        check_paired(arms)


def test_a_sequence_of_scored_is_all_compare_needs() -> None:
    arms: Mapping[str, Sequence[Scored]] = {k: list(v) for k, v in real_arms().items()}
    assert compare(arms, real_redraws()) == compare(real_arms(), real_redraws())
