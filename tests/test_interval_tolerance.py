"""The interval code on NIH's saved GPT-4 answers: the tolerance check, and this code's figure kept.

Phase 1.5 IMPLEMENTATION doc §8 and D2. The planning figure, **0.834 to 0.907** (95%, GPT-4's 1,015 rows),
was measured 2026-12-02 by code that left no script. The pass rule was set before ``intervals.py`` existed:
**each endpoint within 0.003 of the planning value.** The check was run once, by Opus, 2026-12-08, after the
step 3a review, and passed (0.834101 to 0.906578); the record is
``docs/phases/evidence/phase-1.5/known-answers.md``.

Once it passed, this code's figure became the reference: the second test pins it, and the 98.3% and 1,013
figures beside it, to float rounding. A change to the generator, the percentile, the ratio estimator or the
scorer that moves any of them fails here. **A failure is investigated and recorded; the seed and the code are
never changed until the figure agrees** (§8).

These read the real label file, so they run in CI and never skip there (``tests/inputs.py``).
``test_intervals.py`` must still never read it.
"""

from __future__ import annotations

import functools
from collections import Counter
from collections.abc import Iterable

import pytest

from nightingale_coxcomb.instrument.exclusions import apply, load_exclusions
from nightingale_coxcomb.instrument.intervals import (
    ALPHA_95,
    ALPHA_PRIMARY,
    Interval,
    Redraws,
    interval,
    make_redraws,
)
from nightingale_coxcomb.instrument.scorer import Scored, score
from tests.label_fixtures import EXCLUSIONS_V1, real_labels

PLANNING_95 = (0.834, 0.907)  # planning/07 §7.1, measured 2026-12-02
TOLERANCE = 0.003  # D2, set before the code existed

# This code's figures, recorded 2026-12-08 from the one run of the check (Python 3.13.14).
REFERENCE = {
    ("1015", ALPHA_95): (0.8341013824884793, 0.9065783450545893),
    ("1015", ALPHA_PRIMARY): (0.8242297953699876, 0.913707244683505),
    ("1013", ALPHA_95): (0.8337182448036952, 0.9063605043366527),
    ("1013", ALPHA_PRIMARY): (0.8237121542086235, 0.9135477127539152),
}


def per_patient_accuracy(scored: Iterable[Scored]) -> dict[str, tuple[int, int]]:
    correct: Counter[str] = Counter()
    total: Counter[str] = Counter()
    for s in scored:
        total[s.judgment.patient_id] += 1
        correct[s.judgment.patient_id] += s.verdict == "correct"
    return {p: (correct[p], total[p]) for p in total}


@functools.cache
def redraws() -> Redraws:
    return make_redraws({j.patient_id for j in real_labels().judgments})


@functools.cache
def gpt4_interval(n: str, alpha: float) -> Interval:
    data = real_labels()
    if n == "1015":
        scored = score(data.judgments, data.gpt4)
    else:
        kept = apply(data.judgments, load_exclusions(EXCLUSIONS_V1)).kept
        ids = {j.annotation_id for j in kept}
        scored = score(kept, [p for p in data.gpt4 if p.annotation_id in ids])
    return interval(per_patient_accuracy(scored), redraws(), alpha)


def test_the_95_interval_on_1015_is_within_the_tolerance_of_the_planning_figure() -> None:
    result = gpt4_interval("1015", ALPHA_95)
    assert (result.numerator, result.denominator, result.left_out) == (886, 1015, 0)
    assert result.low is not None and result.high is not None
    assert abs(result.low - PLANNING_95[0]) <= TOLERANCE
    assert abs(result.high - PLANNING_95[1]) <= TOLERANCE
    assert (round(result.low, 3), round(result.high, 3)) == PLANNING_95


@pytest.mark.parametrize(("n", "alpha"), list(REFERENCE))
def test_this_codes_figure_is_the_reference(n: str, alpha: float) -> None:
    result = gpt4_interval(n, alpha)
    expected = {"1015": (886, 1015), "1013": (884, 1013)}[n]
    assert (result.numerator, result.denominator, result.left_out) == (*expected, 0)
    low, high = REFERENCE[(n, alpha)]
    assert result.low == pytest.approx(low, rel=1e-12)
    assert result.high == pytest.approx(high, rel=1e-12)


def test_the_check_is_over_all_53_patients() -> None:
    assert len(redraws().patient_ids) == 53
    data = real_labels()
    kept = apply(data.judgments, load_exclusions(EXCLUSIONS_V1)).kept
    assert {j.patient_id for j in kept} == set(redraws().patient_ids)
