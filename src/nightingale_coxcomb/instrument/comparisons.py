"""The comparisons: the three primaries and their wording, the secondaries, the teacher-beats-base rule.

``planning/07`` §7.2 and §10.7, as code (Phase 1.5 IMPLEMENTATION doc §9). **This file writes "distinguishable
on this benchmark" or "not distinguishable on this benchmark" beside every headline comparison**, and decides
whether arm 5 can be interpreted at all. **Phase 2.5's lock freezes it**, as part of ``instrument/``.

**What is compared is accuracy over N** (every failure counts as wrong), as proportions (a difference of
0.031, not 3.1 points: the results writer converts). Every result handed in must be scored over the same
judgments, in the same order (``check_paired``). Every comparison is the paired difference a minus b on
the one set of shared re-draws, so two arms are compared on the same draws by construction.

**Which comparisons exist.** The primaries P1-P3 at ``ALPHA_PRIMARY`` (98.3%), each with its wording chosen
by ``wording_of``: the interval excludes zero, or it does not; zero on an endpoint does not exclude it. A
primary whose arm is missing is recorded as absent with the missing IDs named, never dropped. Every other
comparison is descriptive, at 95%, and **has no wording**: ``Comparison`` has no such field, and only
``PrimaryResult`` carries one. Every comparison carries ``gpt4_anchoring``, true exactly when GPT-4's saved
answers are one side of it (``planning/07`` §2.1: the physicians graded GPT-4's answers, so the key leans
toward it), so no writer can lose the caveat.

**The smallest detectable difference** (D5, as decided): (z at ``1 - alpha/2`` + z at the power) x
``sqrt(k d / n)``, ``d`` the share of judgments where exactly one of the two is right and ``k`` the
clustering factor. Before any run it is computed at ``d = 0.10`` and ``k = 3`` (``07``'s assumptions); after,
from the measured ``d``, and ``k`` measured as the paired re-draws' variance over the variance independent
judgments would give. Both forms (with and without the power term) are returned.

Standard library only (``tests/test_architecture.py``): no numpy.
"""

from __future__ import annotations

import math
import statistics
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from itertools import combinations
from typing import Final, Literal

from nightingale_coxcomb.instrument.intervals import (
    ALPHA_95,
    ALPHA_PRIMARY,
    Interval,
    PairedInterval,
    Redraws,
    interval,
    paired_interval,
    paired_values,
)
from nightingale_coxcomb.instrument.scorer import Scored

OPEN_BASE: Final = "open-base"
OPEN_FINE_TUNED: Final = "open-fine-tuned"
# The five arms, in order. The Claude IDs are the model IDs (07 §5); the local model is not chosen until
# Phase 2's bake-off, so the local arms are named by role.
ARM_IDS: Final = (
    "claude-opus-5-5",
    "claude-sonnet-5-5",
    "claude-haiku-5-5",
    OPEN_BASE,
    OPEN_FINE_TUNED,
)
GPT4: Final = "gpt-4"  # NIH's saved answers: a reference, never an arm
TEACHER: Final = (
    "teacher"  # the teacher's own test score (07 §10.6): a reference, "not a sixth arm"
)
KNOWN_IDS: Final = (*ARM_IDS, GPT4, TEACHER)

# Each difference is the first minus the second (07 §7.2's "X vs Y" is X minus Y).
PRIMARY: Final = (
    ("P1", OPEN_BASE, "claude-haiku-5-5"),
    ("P2", OPEN_FINE_TUNED, OPEN_BASE),
    ("P3", "claude-opus-5-5", "claude-haiku-5-5"),
)

Wording = Literal["distinguishable on this benchmark", "not distinguishable on this benchmark"]
# The only two wording strings this module can produce (07 §7.2).
DISTINGUISHABLE: Final[Wording] = "distinguishable on this benchmark"
NOT_DISTINGUISHABLE: Final[Wording] = "not distinguishable on this benchmark"

# D5's assumptions, before any run (07 §7.2 "about 10%", "about three times the variance").
D_ASSUMED: Final = 0.10
K_ASSUMED: Final = 3
POWER: Final = 0.80


class ComparisonError(Exception):
    """The results do not fit a comparison. Names result IDs, patient IDs and annotation IDs, never text."""


# --- the shapes ------------------------------------------------------------------


@dataclass(frozen=True)
class Comparison:
    """The paired difference a minus b of two results' accuracy over N, and nothing about its wording.

    Every secondary comparison is exactly this. ``gpt4_anchoring`` is true exactly when one side is GPT-4's
    saved answers; construction refuses any other value, so a writer cannot lose or invent the caveat.
    """

    a: str
    b: str
    difference: PairedInterval
    gpt4_anchoring: bool

    def __post_init__(self) -> None:
        if self.a not in KNOWN_IDS or self.b not in KNOWN_IDS or self.a == self.b:
            raise ComparisonError(
                f"a comparison needs two different known result IDs, got {self.a!r}, {self.b!r}"
            )
        if self.gpt4_anchoring != (GPT4 in (self.a, self.b)):
            raise ComparisonError(
                f"{self.a} vs {self.b}: gpt4_anchoring must be true exactly when GPT-4 is one side"
            )


@dataclass(frozen=True)
class JointlyParsed:
    """Each result's accuracy over exactly the judgments both answered ``ok`` (07 §6.3), at 95%.

    ``n`` is the number of such judgments. A patient with none of them is (0, 0) in these counts.
    """

    n: int
    a: Interval
    b: Interval


@dataclass(frozen=True)
class MeasuredDetectable:
    """The smallest detectable difference from this pair's own disagreement, as proportions.

    ``d`` is the share of the N judgments where exactly one of the two is right. ``k`` is the paired
    re-draws' variance over the variance independent judgments would give, ``None`` when the two never
    disagree (nothing to divide by); then both figures are ``None`` too. ``with_power`` is D5's (a) and
    ``line_only`` its (b): the difference that would just reach the line.
    """

    d: float
    k: float | None
    with_power: float | None
    line_only: float | None


@dataclass(frozen=True)
class PrimaryResult:
    """A computed primary: the comparison, its wording (chosen by code), jointly parsed, detectability."""

    comparison: Comparison
    wording: Wording
    jointly_parsed: JointlyParsed
    detectable: MeasuredDetectable

    def __post_init__(self) -> None:
        # Construction refuses a wording or a level the code would not have chosen, as Comparison does for
        # the GPT-4 field: the wording is the interval's, at 98.3%, never a value carried in by hand.
        difference = self.comparison.difference
        if difference.alpha != ALPHA_PRIMARY:
            raise ComparisonError(
                f"{self.comparison.a} vs {self.comparison.b}: a primary is at ALPHA_PRIMARY, "
                f"not alpha {difference.alpha!r}"
            )
        if self.wording != wording_of(difference):
            raise ComparisonError(
                f"{self.comparison.a} vs {self.comparison.b}: the wording must be the interval's"
            )


@dataclass(frozen=True)
class Primary:
    """One of P1-P3: computed, or absent with the IDs that were missing named (never silently dropped)."""

    name: str
    a: str
    b: str
    missing: tuple[str, ...]
    result: PrimaryResult | None

    def __post_init__(self) -> None:
        if (self.name, self.a, self.b) not in PRIMARY:
            raise ComparisonError(f"{self.name}: not one of PRIMARY with these sides")
        if self.missing != tuple(rid for rid in (self.a, self.b) if rid in self.missing):
            raise ComparisonError(f"{self.name}: the missing IDs must be its own sides, in order")
        if (self.result is None) == (not self.missing):
            raise ComparisonError(
                f"{self.name}: a primary is computed or absent with its missing IDs named"
            )
        if self.result is not None and (self.result.comparison.a, self.result.comparison.b) != (
            self.a,
            self.b,
        ):
            raise ComparisonError(f"{self.name}: the result's sides are not the primary's")


@dataclass(frozen=True)
class TeacherRule:
    """The teacher-beats-base rule (07 §10.7): teacher minus base at 95%; ``holds`` only if ``low > 0``.

    No wording: if the rule fails, 07 reports arm 5 as uninterpretable, and carrying that into the results
    is the results writer's.
    """

    comparison: Comparison
    holds: bool

    def __post_init__(self) -> None:
        difference = self.comparison.difference
        if (self.comparison.a, self.comparison.b) != (TEACHER, OPEN_BASE):
            raise ComparisonError("the teacher rule is teacher minus the base arm")
        if difference.alpha != ALPHA_95:
            raise ComparisonError(f"the teacher rule is at 95%, not alpha {difference.alpha!r}")
        if difference.low is None:
            raise ComparisonError("the teacher against the base arm has no interval")
        if self.holds is not (difference.low > 0):
            raise ComparisonError(
                "the teacher rule holds exactly when the interval's low is above 0"
            )


@dataclass(frozen=True)
class BeforeRun:
    """The smallest detectable difference before any run, at D5's assumptions and the scored N."""

    n: int
    d: float
    k: float
    alpha: float
    power: float
    with_power: float
    line_only: float


@dataclass(frozen=True)
class Comparisons:
    """What ``compare`` returns: the primaries (computed or absent), the secondaries, the teacher rule."""

    n: int
    primaries: tuple[Primary, ...]
    secondaries: tuple[Comparison, ...]
    teacher_rule: TeacherRule | None
    before_run: BeforeRun


# --- the wording -----------------------------------------------------------------


def wording_of(difference: PairedInterval) -> Wording:
    """Distinguishable if the interval excludes zero; zero inside or exactly on an endpoint is not."""
    if difference.low is None or difference.high is None:
        raise ComparisonError(
            "a primary comparison has no interval, so there is no wording to choose"
        )
    if difference.low > 0 or difference.high < 0:
        return DISTINGUISHABLE
    return NOT_DISTINGUISHABLE


# --- the smallest detectable difference ------------------------------------------


def _number(value: object) -> bool:
    return isinstance(value, int | float) and not isinstance(value, bool) and math.isfinite(value)


def smallest_detectable_difference(
    d: float,
    k: float,
    n: int,
    alpha: float = ALPHA_PRIMARY,
    power: float | None = POWER,
) -> float:
    """(z at ``1 - alpha/2`` + z at ``power``) x sqrt(k d / n), as a proportion.

    ``power=None`` drops the power term (D5's option b): the line alone.
    """
    if not (_number(d) and 0 <= d <= 1):
        raise ComparisonError(f"d must be a share between 0 and 1, not {d!r}")
    if not (_number(k) and k >= 0):
        raise ComparisonError(f"k must be a non-negative number, not {k!r}")
    if not (isinstance(n, int) and not isinstance(n, bool) and n >= 1):
        raise ComparisonError(f"n must be a positive int, not {n!r}")
    if not (_number(alpha) and 0 < alpha < 1):
        raise ComparisonError(f"alpha must be strictly between 0 and 1, not {alpha!r}")
    if power is not None and not (_number(power) and 0 < power < 1):
        raise ComparisonError(f"power must be strictly between 0 and 1, or None, not {power!r}")
    normal = statistics.NormalDist()
    z = normal.inv_cdf(1 - alpha / 2)
    if power is not None:
        z += normal.inv_cdf(power)
    return z * math.sqrt(k * d / n)


def _before_run(n: int) -> BeforeRun:
    return BeforeRun(
        n,
        D_ASSUMED,
        K_ASSUMED,
        ALPHA_PRIMARY,
        POWER,
        smallest_detectable_difference(D_ASSUMED, K_ASSUMED, n),
        smallest_detectable_difference(D_ASSUMED, K_ASSUMED, n, power=None),
    )


# --- the counts ------------------------------------------------------------------


def accuracy_counts(
    scored: Sequence[Scored], redraws: Redraws, only: Collection[int] | None = None
) -> dict[str, tuple[int, int]]:
    """``(correct, judgments)`` per patient, with every patient of ``redraws`` present as a key.

    A judgment whose patient is not among the re-draws is refused. Without ``only``, a re-draws patient
    with no judgment is refused too: accuracy over N has no empty patient, and ``intervals`` would read a
    missing one as (0, 0), which here would be a silent mistake. With ``only`` (annotation IDs, for
    jointly parsed accuracy) the counts cover just those judgments, and a patient left with none is an
    explicit (0, 0). An ID in ``only`` that is not among the judgments is refused.
    """
    known = set(redraws.patient_ids)
    strangers = sorted({s.judgment.patient_id for s in scored} - known)
    if strangers:
        raise ComparisonError(f"judgments for patients not among the re-draws: {strangers[:10]}")
    wanted = None if only is None else set(only)
    if wanted is not None:
        absent = sorted(wanted - {s.judgment.annotation_id for s in scored})
        if absent:
            raise ComparisonError(
                f"`only` names annotation_id {absent[:10]}, which are not judgments"
            )
    correct = dict.fromkeys(redraws.patient_ids, 0)
    total = dict.fromkeys(redraws.patient_ids, 0)
    for s in scored:
        if wanted is not None and s.judgment.annotation_id not in wanted:
            continue
        total[s.judgment.patient_id] += 1
        correct[s.judgment.patient_id] += s.verdict == "correct"
    if wanted is None:
        empty = [patient for patient in redraws.patient_ids if total[patient] == 0]
        if empty:
            raise ComparisonError(
                f"patients with no judgment, which accuracy over N cannot count: {empty[:10]}"
            )
    return {patient: (correct[patient], total[patient]) for patient in redraws.patient_ids}


# --- the pairing check -----------------------------------------------------------


def check_paired(results: Mapping[str, Sequence[Scored]]) -> None:
    """Every result must be scored over the same judgments: same annotation IDs, same order, equal values.

    Refuses an ID outside ``KNOWN_IDS``, an empty result, and a repeated annotation ID; names the result
    ID and the first differing annotation ID. Results are compared with the first present in ``KNOWN_IDS``
    order.
    """
    unknown = sorted(str(rid) for rid in results if rid not in KNOWN_IDS)
    if unknown:
        raise ComparisonError(f"unknown result IDs {unknown}; the known IDs are {list(KNOWN_IDS)}")
    present = [rid for rid in KNOWN_IDS if rid in results]
    if not present:
        raise ComparisonError("no results to compare")
    reference_id = present[0]
    reference = tuple(results[reference_id])
    if not reference:
        raise ComparisonError(f"{reference_id}: no scored judgments")
    ids = [s.judgment.annotation_id for s in reference]
    if len(set(ids)) != len(ids):
        repeated = sorted({i for i in ids if ids.count(i) > 1})
        raise ComparisonError(
            f"{reference_id}: annotation_id {repeated[:10]} judged more than once"
        )
    for rid in present[1:]:
        other = tuple(results[rid])
        for mine, theirs in zip(reference, other, strict=False):
            if mine.judgment != theirs.judgment:
                raise ComparisonError(
                    f"{rid}: not scored over the same judgments as {reference_id}, "
                    f"first different at annotation_id {theirs.judgment.annotation_id}"
                )
        if len(other) != len(reference):
            longer = reference if len(reference) > len(other) else other
            first = longer[min(len(reference), len(other))].judgment.annotation_id
            raise ComparisonError(
                f"{rid}: {len(other)} judgments against {reference_id}'s {len(reference)}, "
                f"first extra at annotation_id {first}"
            )


# --- one comparison --------------------------------------------------------------


def _comparison(
    a: str,
    b: str,
    counts: Mapping[str, dict[str, tuple[int, int]]],
    redraws: Redraws,
    alpha: float,
) -> Comparison:
    difference = paired_interval(counts[a], counts[b], redraws, alpha)
    return Comparison(a, b, difference, GPT4 in (a, b))


def compare_pair(
    a: str,
    scored_a: Sequence[Scored],
    b: str,
    scored_b: Sequence[Scored],
    redraws: Redraws,
    alpha: float = ALPHA_95,
) -> Comparison:
    """One comparison, a minus b, after the pairing check: the same call ``compare`` makes for each pair."""
    check_paired({a: scored_a, b: scored_b})
    counts = {a: accuracy_counts(scored_a, redraws), b: accuracy_counts(scored_b, redraws)}
    return _comparison(a, b, counts, redraws, alpha)


def _jointly_parsed(
    scored_a: Sequence[Scored], scored_b: Sequence[Scored], redraws: Redraws
) -> JointlyParsed:
    """The judgments both answered ``ok`` (the outcome, not whether it was right), each accuracy over them."""
    joint = {
        x.judgment.annotation_id
        for x, y in zip(scored_a, scored_b, strict=True)
        if x.prediction.outcome == "ok" and y.prediction.outcome == "ok"
    }
    return JointlyParsed(
        len(joint),
        interval(accuracy_counts(scored_a, redraws, joint), redraws, ALPHA_95),
        interval(accuracy_counts(scored_b, redraws, joint), redraws, ALPHA_95),
    )


def _measured(
    scored_a: Sequence[Scored],
    scored_b: Sequence[Scored],
    counts_a: dict[str, tuple[int, int]],
    counts_b: dict[str, tuple[int, int]],
    redraws: Redraws,
) -> MeasuredDetectable:
    n = len(scored_a)
    only_a = sum(
        x.verdict == "correct" and y.verdict != "correct"
        for x, y in zip(scored_a, scored_b, strict=True)
    )
    only_b = sum(
        y.verdict == "correct" and x.verdict != "correct"
        for x, y in zip(scored_a, scored_b, strict=True)
    )
    disagree = only_a + only_b
    d = disagree / n
    # The variance of the mean of n independent judgments' differences, (d - estimate^2) / n with estimate
    # (only_a - only_b) / n, written in integers so "the two never disagree" is exactly zero, not near it.
    spread = disagree * n - (only_a - only_b) ** 2
    if spread == 0:
        return MeasuredDetectable(d, None, None, None)
    values, _ = paired_values(counts_a, counts_b, redraws)
    k = statistics.pvariance(values) / (spread / n**3)
    return MeasuredDetectable(
        d,
        k,
        smallest_detectable_difference(d, k, n),
        smallest_detectable_difference(d, k, n, power=None),
    )


def _primary(
    name: str,
    a: str,
    b: str,
    scored: Mapping[str, Sequence[Scored]],
    counts: Mapping[str, dict[str, tuple[int, int]]],
    redraws: Redraws,
) -> Primary:
    missing = tuple(rid for rid in (a, b) if rid not in scored)
    if missing:
        return Primary(name, a, b, missing, None)
    comparison = _comparison(a, b, counts, redraws, ALPHA_PRIMARY)
    return Primary(
        name,
        a,
        b,
        (),
        PrimaryResult(
            comparison,
            wording_of(comparison.difference),
            _jointly_parsed(scored[a], scored[b], redraws),
            _measured(scored[a], scored[b], counts[a], counts[b], redraws),
        ),
    )


# --- the entry point -------------------------------------------------------------


def compare(results: Mapping[str, Sequence[Scored]], redraws: Redraws) -> Comparisons:
    """Every comparison the spec asks for, over the results present; the pairing check runs first.

    Primaries at 98.3% (computed, or absent with the missing IDs named); every other pair of arms, each arm
    against GPT-4, and the teacher against the fine-tuned student, at 95%; the teacher-beats-base rule when
    both are present; and the smallest detectable difference before any run, at the scored N.
    """
    check_paired(results)
    scored = {rid: tuple(results[rid]) for rid in KNOWN_IDS if rid in results}
    counts = {rid: accuracy_counts(rows, redraws) for rid, rows in scored.items()}
    n = len(next(iter(scored.values())))

    primaries = tuple(_primary(name, a, b, scored, counts, redraws) for name, a, b in PRIMARY)

    taken = {frozenset((a, b)) for _, a, b in PRIMARY}
    present = [rid for rid in ARM_IDS if rid in scored]
    pairs: list[tuple[str, str]] = [
        (a, b) for a, b in combinations(present, 2) if frozenset((a, b)) not in taken
    ]
    pairs += [(rid, GPT4) for rid in present if GPT4 in scored]
    if TEACHER in scored and OPEN_FINE_TUNED in scored:
        pairs.append((TEACHER, OPEN_FINE_TUNED))
    secondaries = tuple(_comparison(a, b, counts, redraws, ALPHA_95) for a, b in pairs)

    rule: TeacherRule | None = None
    if TEACHER in scored and OPEN_BASE in scored:
        against_base = _comparison(TEACHER, OPEN_BASE, counts, redraws, ALPHA_95)
        low = against_base.difference.low
        if low is None:
            raise ComparisonError("the teacher against the base arm has no interval")
        rule = TeacherRule(against_base, low > 0)

    return Comparisons(n, primaries, secondaries, rule, _before_run(n))
