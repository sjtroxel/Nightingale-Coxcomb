"""The interval code: pinned re-draws, type 7 percentiles, the ratio estimator, D6, the paired form, refusals.

Every count here is built by hand. **Nothing in this file reads the label file, NIH's GPT-4 answers or any
scored result** (Phase 1.5 step 3a's rule): the one-time tolerance check against 0.834 to 0.907 is Opus's,
run once after review, and it has not been run by this file or by anything that fed it.

Independent checks used throughout: ``statistics.quantiles(..., method="inclusive")`` (the standard library's
own type 7) for the interpolation, and a re-draw's values recomputed from ``Redraws.draws`` (the indices in
draw order) with plain Fractions-free arithmetic, where the code under test sums over ``multiplicities``.

Mutation checks recorded in the Phase 1.5 IMPLEMENTATION doc §14a.
"""

from __future__ import annotations

import functools
import inspect
import math
import random
import statistics

import pytest

from nightingale_coxcomb.instrument.intervals import (
    ALPHA_95,
    ALPHA_PRIMARY,
    MAX_LEFT_OUT,
    REDRAW_COUNT,
    SEED,
    Interval,
    IntervalError,
    PairedInterval,
    Redraws,
    draws_digest,
    interval,
    make_redraws,
    paired_interval,
    percentile,
)

# SHA-256 of the first 100 re-draws' indices (comma-separated decimals, draw order) for 53 patients at SEED,
# recorded 2026-12-08 from Python 3.13.14's ``random.Random(20261202).randrange(53)``. A changed seed, draw
# order or ``randrange`` fails ``test_the_generator_is_pinned``.
PINNED_DIGEST = "88a7e569371ff864ccac038a7f8932aa237ee6233c64bf3da4bec0cb9c8d0078"

# Seeds found 2026-12-08 for the D6 boundary: with patients p00, p01, p02 the only ones with a denominator, a
# re-draw is left out when it draws none of them. Seed 424 leaves out exactly 500 of 10,000; seed 567, 501.
SEED_LEAVING_500 = 424
SEED_LEAVING_501 = 567

IDS = tuple(f"p{i:02d}" for i in range(53))  # 53, as the benchmark has; sorted as written


@functools.cache
def standard() -> Redraws:
    return make_redraws(IDS)


def varied_counts() -> dict[str, tuple[int, int]]:
    """53 patients with different denominators and ratios, none zero."""
    return {p: ((i * 7) % (5 + i % 11), 5 + i % 11) for i, p in enumerate(IDS)}


def pooled_values(counts: dict[str, tuple[int, int]], redraws: Redraws) -> list[float]:
    """Each re-draw's pooled ratio, from the draws (not the multiplicities); zero denominators left out."""
    values = []
    for drawn in redraws.draws:
        picked = [counts.get(redraws.patient_ids[i], (0, 0)) for i in drawn]
        denominator = sum(d for _, d in picked)
        if denominator:
            values.append(sum(n for n, _ in picked) / denominator)
    return values


def oracle_endpoints(values: list[float], n: int) -> tuple[float, float]:
    """The first and last cut points of ``n``-quantiles: p = 1/n and 1 - 1/n, type 7 (inclusive)."""
    cuts = statistics.quantiles(values, n=n, method="inclusive")
    return cuts[0], cuts[-1]


# --- the generator is pinned ----------------------------------------------------------------------


def test_the_constants_are_what_the_docs_say() -> None:
    assert (SEED, REDRAW_COUNT, ALPHA_95, MAX_LEFT_OUT) == (20261202, 10_000, 0.05, 500)
    assert MAX_LEFT_OUT == REDRAW_COUNT // 20  # D6: 5% of the re-draws
    assert ALPHA_PRIMARY == 0.05 / 3  # 98.3%, exactly 1 - 0.05/3


def test_the_generator_is_pinned() -> None:
    redraws = standard()
    assert (redraws.count, redraws.seed, len(redraws.patient_ids)) == (10_000, SEED, 53)
    assert draws_digest(redraws) == PINNED_DIGEST


def test_the_draws_are_n_calls_of_randrange_n_per_redraw_in_order() -> None:
    redraws = standard()
    rng = random.Random(SEED)
    for r in range(3):
        assert redraws.draws[r] == tuple(rng.randrange(53) for _ in range(53))
    # Each re-draw is exactly 53 draws, so the third re-draw starts 106 draws in: the generator is shared.
    rng = random.Random(SEED)
    flat = [rng.randrange(53) for _ in range(53 * 3)]
    assert [i for drawn in redraws.draws[:3] for i in drawn] == flat


def test_multiplicities_are_how_often_each_patient_was_drawn() -> None:
    redraws = standard()
    for drawn, times in zip(redraws.draws[:200], redraws.multiplicities[:200], strict=True):
        assert sum(times) == 53
        assert times == tuple(drawn.count(i) for i in range(53))
    assert any(
        max(times) >= 2 for times in redraws.multiplicities[:200]
    )  # a patient drawn twice exists


def test_patients_are_sorted_before_drawing() -> None:
    forward = make_redraws(["c", "a", "b"], count=50)
    backward = make_redraws(["b", "c", "a"], count=50)
    assert forward == backward
    assert forward.patient_ids == ("a", "b", "c")


def test_the_same_inputs_give_the_same_intervals_twice() -> None:
    counts = varied_counts()
    first = interval(counts, make_redraws(IDS, count=500))
    second = interval(counts, make_redraws(IDS, count=500))
    assert first == second
    assert paired_interval(counts, counts, standard()) == paired_interval(
        counts, counts, standard()
    )


def test_another_seed_gives_other_draws() -> None:
    assert make_redraws(IDS, count=20, seed=SEED + 1).draws != make_redraws(IDS, count=20).draws


# --- the percentile: type 7 -----------------------------------------------------------------------


def test_percentile_by_hand() -> None:
    # [1, 2, 3, 4, 5]: k - 1 = 4. p = 0.25 -> position 1.0 -> 2. p = 0.1 -> position 0.4 -> 1 + 0.4 * (2 - 1)
    # = 1.4. p = 0.9 -> position 3.6 -> 4 + 0.6 * (5 - 4) = 4.6. p = 0 -> 1. p = 1 -> position 4 -> 5.
    values = [1.0, 2.0, 3.0, 4.0, 5.0]
    assert percentile(values, 0.25) == 2.0
    assert percentile(values, 0.1) == pytest.approx(1.4)
    assert percentile(values, 0.9) == pytest.approx(4.6)
    assert percentile(values, 0.0) == 1.0
    assert percentile(values, 1.0) == 5.0
    # [10, 20, 40]: k - 1 = 2. p = 0.75 -> position 1.5 -> 20 + 0.5 * (40 - 20) = 30.
    assert percentile([10.0, 20.0, 40.0], 0.75) == 30.0
    # One value: every p gives it.
    assert percentile([7.0], 0.025) == 7.0
    assert percentile([7.0], 0.975) == 7.0


def test_percentile_is_not_nearest_rank() -> None:
    # Nearest rank would give 2.0 or 3.0 here; type 7 gives the point between them.
    assert percentile([1.0, 2.0, 3.0, 4.0], 0.5) == 2.5  # position 1.5 -> 2 + 0.5 * (3 - 2)


@pytest.mark.parametrize("length", [2, 7, 40, 41, 100, 101, 1000, 9999, 10_000])
def test_percentile_agrees_with_the_standard_librarys_type_7(length: int) -> None:
    rng = random.Random(length)  # a constructed list, no real data
    values = sorted(rng.random() for _ in range(length))
    for n, p_low, p_high in (
        (40, 0.025, 0.975),  # 0.025 = 1/40: the first cut point of n=40; 0.975 the last
        (120, 0.05 / 6, 1 - 0.05 / 6),  # the 98.3% level: the first and last cut points of n=120
    ):
        low, high = oracle_endpoints(values, n)
        assert percentile(values, p_low) == pytest.approx(low, rel=1e-12)
        assert percentile(values, p_high) == pytest.approx(high, rel=1e-12)


def test_percentile_at_a_whole_number_position() -> None:
    # k = 41: 0.025 * 40 = 1.0, so the endpoint is exactly the second value; 0.975 * 40 = 39.0, the 40th.
    values = [float(i * i) for i in range(41)]
    assert percentile(values, 0.025) == pytest.approx(1.0, rel=1e-12)
    assert percentile(values, 0.975) == pytest.approx(39.0 * 39.0, rel=1e-12)


def test_the_intervals_endpoints_are_the_independent_oracles_on_the_redraw_values() -> None:
    counts = varied_counts()
    values = pooled_values(counts, standard())
    assert len(values) == 10_000
    for alpha, n in ((ALPHA_95, 40), (ALPHA_PRIMARY, 120)):
        low, high = oracle_endpoints(values, n)
        result = interval(counts, standard(), alpha)
        assert result.low == pytest.approx(low, rel=1e-12)
        assert result.high == pytest.approx(high, rel=1e-12)
        assert result.left_out == 0


# --- the ratio, not the mean ----------------------------------------------------------------------


def test_the_estimate_is_the_pooled_ratio_not_the_mean_of_ratios() -> None:
    # A: 1 of 1 (ratio 1.0). B: 0 of 9 (ratio 0.0). Pooled: 1 of 10 = 0.1; the mean of the two ratios is 0.5.
    counts = {"A": (1, 1), "B": (0, 9)}
    redraws = make_redraws(["A", "B"], count=2000)
    result = interval(counts, redraws)
    assert (result.numerator, result.denominator) == (1, 10)
    assert result.estimate == 0.1
    # Each re-draw is a/(a + 9b), A drawn a times and B b times: 2 draws give (2,0), (1,1) or (0,2).
    assert set(pooled_values(counts, redraws)) == {1.0, 0.1, 0.0}
    low, high = oracle_endpoints(pooled_values(counts, redraws), 40)
    assert result.low == pytest.approx(low)
    assert result.high == pytest.approx(high)
    # One of each is 1 of 10 = 0.1, where a mean of the patients' ratios would give 0.5.
    assert 0.5 not in pooled_values(counts, redraws)


def test_a_patient_drawn_twice_counts_twice() -> None:
    redraws = make_redraws(["A", "B"], count=500)
    twice_a = next(r for r, times in enumerate(redraws.multiplicities) if times == (2, 0))
    counts = {"A": (1, 3), "B": (4, 4)}
    picked = [counts[redraws.patient_ids[i]] for i in redraws.draws[twice_a]]
    assert picked == [(1, 3), (1, 3)]  # A twice: 2 of 6, which is 1/3
    assert sum(n for n, _ in picked) / sum(d for _, d in picked) == 1 / 3
    # The code's endpoints are the oracle's on values built from the draws (A twice, B twice, one each).
    assert set(pooled_values(counts, redraws)) == {1 / 3, 5 / 7, 1.0}
    low, high = oracle_endpoints(pooled_values(counts, redraws), 40)
    result = interval(counts, redraws)
    assert result.low == pytest.approx(low)
    assert result.high == pytest.approx(high)


# --- known widths ---------------------------------------------------------------------------------


def test_every_patient_with_the_same_ratio_gives_a_zero_width_interval_at_it() -> None:
    # Ratio 1/2 on denominators 2, 4, 6, ...: every re-draw is exactly 0.5.
    counts = {p: (i + 1, 2 * (i + 1)) for i, p in enumerate(IDS)}
    result = interval(counts, standard())
    assert (result.estimate, result.low, result.high) == (0.5, 0.5, 0.5)
    assert result.left_out == 0


def test_one_patient_gives_a_zero_width_interval() -> None:
    result = interval({"only": (3, 4)}, make_redraws(["only"], count=100))
    assert (result.estimate, result.low, result.high) == (0.75, 0.75, 0.75)


def test_a_proper_interval_has_width_and_contains_its_estimate_here() -> None:
    result = interval(varied_counts(), standard())
    assert result.low is not None
    assert result.high is not None
    assert result.estimate is not None
    assert result.low < result.estimate < result.high


# --- D6: a re-draw whose denominator is zero -----------------------------------------------------------


def sparse_counts() -> dict[str, tuple[int, int]]:
    """Only p00, p01 and p02 have a denominator; a re-draw is left out when it draws none of them."""
    return {"p00": (1, 2), "p01": (2, 3), "p02": (0, 1)}


def left_out_by_hand(redraws: Redraws) -> int:
    return sum(1 for drawn in redraws.draws if all(i >= 3 for i in drawn))


def test_the_left_out_count_is_the_redraws_that_miss_every_patient_with_a_denominator() -> None:
    redraws = make_redraws(IDS, count=2000)
    result = interval(sparse_counts(), redraws)
    assert result.left_out == left_out_by_hand(redraws) > 0


@pytest.mark.parametrize(("seed", "left_out"), [(SEED_LEAVING_500, 500), (SEED_LEAVING_501, 501)])
def test_the_seeds_the_boundary_tests_rely_on_leave_out_what_they_say(
    seed: int, left_out: int
) -> None:
    assert left_out_by_hand(make_redraws(IDS, seed=seed)) == left_out


def test_exactly_500_left_out_still_has_an_interval() -> None:
    redraws = make_redraws(IDS, seed=SEED_LEAVING_500)
    result = interval(sparse_counts(), redraws)
    assert result.left_out == MAX_LEFT_OUT == 500
    assert result.low is not None
    assert result.high is not None
    # From the 9,500 kept values only, as the independent oracle has them.
    low, high = oracle_endpoints(pooled_values(sparse_counts(), redraws), 40)
    assert len(pooled_values(sparse_counts(), redraws)) == 9500
    assert result.low == pytest.approx(low, rel=1e-12)
    assert result.high == pytest.approx(high, rel=1e-12)


def test_501_left_out_has_no_interval_only_the_count_and_the_estimate() -> None:
    result = interval(sparse_counts(), make_redraws(IDS, seed=SEED_LEAVING_501))
    assert result.left_out == 501
    assert (result.low, result.high) == (None, None)
    assert result.estimate == 3 / 6
    assert (result.numerator, result.denominator) == (3, 6)


def test_far_more_than_500_left_out_has_no_interval() -> None:
    result = interval(
        {"p00": (1, 2)}, standard()
    )  # one live patient: about 36% of re-draws miss it
    assert result.left_out > 3000
    assert (result.low, result.high) == (None, None)
    assert result.estimate == 0.5


def test_a_zero_denominator_on_the_data_is_none_predicted_never_0_or_1() -> None:
    for counts in ({}, dict.fromkeys(IDS, (0, 0))):
        result = interval(counts, standard())
        assert (result.numerator, result.denominator) == (0, 0)
        assert (result.estimate, result.low, result.high) == (None, None, None)
        assert result.left_out == REDRAW_COUNT


def test_a_patient_with_no_row_counts_as_zero_zero() -> None:
    redraws = make_redraws(IDS, count=300)
    assert interval(sparse_counts(), redraws) == interval(
        {**sparse_counts(), **dict.fromkeys(IDS[3:], (0, 0))}, redraws
    )


def test_left_out_redraws_are_left_out_of_that_figure_only() -> None:
    redraws = make_redraws(IDS, seed=SEED_LEAVING_500)
    sparse = interval(sparse_counts(), redraws)
    full = interval(varied_counts(), redraws)  # the same re-draws; every patient has a denominator
    assert sparse.left_out == 500
    assert full.left_out == 0
    assert len(pooled_values(varied_counts(), redraws)) == 10_000


def test_a_zero_denominator_redraw_is_not_counted_as_zero() -> None:
    # Every patient has numerator = denominator, so every kept re-draw is exactly 1.0. A re-draw counted as 0
    # instead of left out would drag the low end below 1.
    counts = {"p00": (2, 2), "p01": (3, 3), "p02": (1, 1)}
    result = interval(counts, make_redraws(IDS, seed=SEED_LEAVING_500))
    assert (result.estimate, result.low, result.high) == (1.0, 1.0, 1.0)


# --- the paired form ------------------------------------------------------------------------------


def test_identical_arms_give_exactly_zero_in_every_redraw_and_a_zero_width_interval() -> None:
    counts = varied_counts()
    for alpha in (
        ALPHA_95,
        ALPHA_PRIMARY,
        1e-12,
    ):  # 1e-12 reaches the smallest and largest re-draws
        result = paired_interval(counts, counts, standard(), alpha)
        assert (result.estimate, result.low, result.high) == (0.0, 0.0, 0.0)
        assert result.left_out == 0


def test_where_every_patients_difference_is_the_same_it_is_that_in_every_redraw() -> None:
    # a is right on every judgment (ratio 1.0), b on exactly half (0.5): a - b = 0.5 whatever is drawn.
    a = {p: (2 * (i + 1), 2 * (i + 1)) for i, p in enumerate(IDS)}
    b = {p: (i + 1, 2 * (i + 1)) for i, p in enumerate(IDS)}
    for alpha in (ALPHA_95, ALPHA_PRIMARY, 1e-12):
        result = paired_interval(a, b, standard(), alpha)
        assert (result.estimate, result.low, result.high) == (0.5, 0.5, 0.5)


def test_the_sign_is_a_minus_b() -> None:
    a = {p: (2 * (i + 1), 2 * (i + 1)) for i, p in enumerate(IDS)}
    b = {p: (i + 1, 2 * (i + 1)) for i, p in enumerate(IDS)}
    forward = paired_interval(a, b, standard())
    backward = paired_interval(b, a, standard())
    assert forward.estimate == 0.5
    assert backward.estimate == -0.5
    assert (backward.low, backward.high) == (-0.5, -0.5)
    assert (forward.numerator_a, forward.denominator_a) == (
        sum(2 * (i + 1) for i in range(53)),
    ) * 2
    assert (forward.numerator_b, forward.denominator_b) == (
        sum(i + 1 for i in range(53)),
        sum(2 * (i + 1) for i in range(53)),
    )


def test_a_paired_interval_is_the_oracle_on_the_differences_of_the_two_pooled_ratios() -> None:
    a = varied_counts()
    b = {p: (max(0, n - (i % 3)), d) for i, (p, (n, d)) in enumerate(a.items())}
    differences = [
        x - y
        for x, y in zip(pooled_values(a, standard()), pooled_values(b, standard()), strict=True)
    ]
    low, high = oracle_endpoints(differences, 40)
    result = paired_interval(a, b, standard())
    assert result.low == pytest.approx(low, rel=1e-9, abs=1e-12)
    assert result.high == pytest.approx(high, rel=1e-9, abs=1e-12)
    assert result.estimate == pytest.approx(
        sum(n for n, _ in a.values()) / sum(d for _, d in a.values())
        - sum(n for n, _ in b.values()) / sum(d for _, d in b.values())
    )


def test_either_arms_zero_denominator_leaves_a_redraw_out() -> None:
    redraws = make_redraws(IDS, seed=SEED_LEAVING_500)
    full = varied_counts()
    for a, b in ((full, sparse_counts()), (sparse_counts(), full)):
        result = paired_interval(a, b, redraws)
        assert result.left_out == 500
        assert result.low is not None
        assert result.high is not None
    both = paired_interval(sparse_counts(), {"p05": (1, 1), "p06": (0, 2)}, redraws)
    # A re-draw is left out if it misses {p00, p01, p02} or misses {p05, p06}.
    expected = sum(
        1 for drawn in redraws.draws if all(i >= 3 for i in drawn) or not ({5, 6} & set(drawn))
    )
    assert both.left_out == expected > 500
    assert (both.low, both.high) == (None, None)


def test_a_paired_zero_denominator_on_the_data_for_either_arm_gives_no_estimate() -> None:
    nothing: dict[str, tuple[int, int]] = {}
    for a, b in ((nothing, varied_counts()), (varied_counts(), nothing), (nothing, nothing)):
        result = paired_interval(a, b, standard())
        assert (result.estimate, result.low, result.high) == (None, None, None)


def test_the_paired_form_takes_exactly_one_set_of_redraws() -> None:
    parameters = list(inspect.signature(paired_interval).parameters)
    assert parameters == ["counts_a", "counts_b", "redraws", "alpha"]


# --- 98.3% ----------------------------------------------------------------------------------------


def test_the_primary_level_is_exactly_one_minus_005_over_3_and_at_least_as_wide() -> None:
    assert ALPHA_PRIMARY == 0.05 / 3
    wide = interval(varied_counts(), standard(), ALPHA_PRIMARY)
    narrow = interval(varied_counts(), standard(), ALPHA_95)
    assert wide.low is not None
    assert wide.high is not None
    assert narrow.low is not None
    assert narrow.high is not None
    assert wide.low <= narrow.low
    assert wide.high >= narrow.high
    assert (wide.low, wide.high) != (narrow.low, narrow.high)
    assert math.isclose(1 - ALPHA_PRIMARY, 0.98333333333, abs_tol=1e-9)


def test_the_primary_level_is_wider_for_the_paired_form_too() -> None:
    a = varied_counts()
    b = {p: (max(0, n - (i % 3)), d) for i, (p, (n, d)) in enumerate(a.items())}
    wide = paired_interval(a, b, standard(), ALPHA_PRIMARY)
    narrow = paired_interval(a, b, standard(), ALPHA_95)
    assert wide.low is not None
    assert wide.high is not None
    assert narrow.low is not None
    assert narrow.high is not None
    assert wide.low <= narrow.low
    assert wide.high >= narrow.high


# --- refusals -------------------------------------------------------------------------


def test_no_patients_is_refused() -> None:
    with pytest.raises(IntervalError, match="no patients"):
        make_redraws([])


def test_a_repeated_patient_is_refused_and_named() -> None:
    with pytest.raises(IntervalError, match=r"repeated: \['b'\]"):
        make_redraws(["a", "b", "b", "c"])


def test_a_bad_count_or_seed_is_refused() -> None:
    for count in (0, -1, True, 2.5):
        with pytest.raises(IntervalError, match="re-draw count"):
            make_redraws(IDS, count=count)  # type: ignore[arg-type]
    for seed in (True, 1.5, "7"):
        with pytest.raises(IntervalError, match="seed"):
            make_redraws(IDS, seed=seed)  # type: ignore[arg-type]


def test_hand_built_redraws_that_do_not_fit_are_refused() -> None:
    with pytest.raises(IntervalError, match="sorted and distinct"):
        Redraws(("b", "a"), SEED, 1, ((0, 1),), ((1, 1),))
    with pytest.raises(IntervalError, match="number `count`"):
        Redraws(("a", "b"), SEED, 2, ((0, 1),), ((1, 1),))


def test_a_patient_not_among_the_redraws_is_refused_and_named() -> None:
    with pytest.raises(IntervalError, match=r"not among the re-draws: \['stranger'\]"):
        interval({"p00": (1, 2), "stranger": (1, 1)}, standard())
    with pytest.raises(IntervalError, match=r"\['other'\]"):
        paired_interval({"p00": (1, 2)}, {"other": (1, 1)}, standard())


def test_a_negative_count_is_refused() -> None:
    with pytest.raises(IntervalError, match=r"patient p00: a negative count"):
        interval({"p00": (-1, 2)}, standard())
    with pytest.raises(IntervalError, match=r"patient p00: a negative count"):
        interval({"p00": (0, -2)}, standard())


def test_a_numerator_above_its_denominator_is_refused() -> None:
    with pytest.raises(IntervalError, match=r"patient p01: the numerator is above the denominator"):
        interval({"p01": (3, 2)}, standard())


def test_a_bool_or_non_int_count_is_refused() -> None:
    bad_ints: list[tuple[object, object]] = [(True, 1), (0, True), (1.0, 2), (1, 2.0), ("1", 2)]
    for bad in bad_ints:
        with pytest.raises(IntervalError, match="must be ints"):
            interval({"p00": bad}, standard())  # type: ignore[dict-item]
    bad_shapes: list[object] = [(1,), (1, 2, 3), [1, 2], 5]
    for shape in bad_shapes:
        with pytest.raises(IntervalError, match="tuple"):
            interval({"p00": shape}, standard())  # type: ignore[dict-item]


@pytest.mark.parametrize("alpha", [0, 0.0, 1, 1.0, -0.1, 1.5, float("nan"), True, "0.05", None])
def test_an_alpha_outside_zero_one_is_refused(alpha: object) -> None:
    with pytest.raises(IntervalError, match="alpha must be strictly between 0 and 1"):
        interval(varied_counts(), standard(), alpha)  # type: ignore[arg-type]
    with pytest.raises(IntervalError, match="alpha must be strictly between 0 and 1"):
        paired_interval(varied_counts(), varied_counts(), standard(), alpha)  # type: ignore[arg-type]


def test_a_percentile_of_no_values_is_refused() -> None:
    with pytest.raises(IntervalError, match="no values"):
        percentile([], 0.5)


def test_the_result_shapes_are_frozen_values() -> None:
    result = interval(varied_counts(), standard())
    assert isinstance(result, Interval)
    with pytest.raises(AttributeError):
        result.low = 0.0  # type: ignore[misc]
    paired = paired_interval(varied_counts(), varied_counts(), standard())
    assert isinstance(paired, PairedInterval)
