"""The interval code: seeded patient re-draws, the percentile interval, and its paired form.

``planning/07`` §7.1 and §7.2, as code (Phase 1.5 IMPLEMENTATION doc §8). This file decides every published
interval and, in ``comparisons.py`` later, every "distinguishable" wording. **Phase 2.5's lock freezes it**,
as part of ``instrument/``.

**The re-draws** are built once (``make_redraws``): the patients sorted by ID, one ``random.Random(SEED)``,
and for each of ``REDRAW_COUNT`` re-draws, one ``rng.randrange(n_patients)`` per patient, with replacement.
Nothing else draws from that generator. One ``Redraws`` serves every figure and every arm, and the paired
form takes exactly one, so two arms are compared on the same draws by construction.

**A figure is a ratio of per-patient sums** (the ratio estimator): each patient contributes
``(numerator, denominator)``, and a re-draw's value is the total numerator over the total denominator of the
re-drawn set, a patient drawn twice counting twice. Never the mean of patients' ratios.

**The percentile interval** takes the kept values sorted and interpolates linearly at position
``p * (k - 1)`` (Hyndman and Fan's type 7, numpy's default), at ``p = alpha / 2`` and ``1 - alpha / 2``. It
takes ``alpha``, not a level, so the primary comparisons' 98.3% is exactly ``1 - 0.05 / 3`` with no detour
through 0.983.

**A re-draw whose denominator is zero** is left out of that figure only (D6, as decided), and the number
left out is returned beside the interval. If more than ``MAX_LEFT_OUT`` are left out there is no interval,
only the count. A zero denominator on the data means no estimate and no interval: "none predicted", never 0
or 1.

Standard library only (``tests/test_architecture.py``): no numpy.
"""

from __future__ import annotations

import hashlib
import random
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from operator import mul

SEED = 20261202
REDRAW_COUNT = 10_000
ALPHA_95 = 0.05
ALPHA_PRIMARY = 0.05 / 3  # 98.3%, exactly 1 - 0.05/3: Bonferroni over the three primary comparisons
MAX_LEFT_OUT = 500  # D6: 5% of 10,000

Counts = Mapping[str, tuple[int, int]]


class IntervalError(Exception):
    """The inputs to an interval do not fit. Names patient IDs (never notes or text) and numbers only."""


@dataclass(frozen=True)
class Redraws:
    """The shared re-draws: who was drawn, in draw order, and how often each patient was drawn.

    ``patient_ids`` are sorted. ``draws[r]`` is re-draw ``r``'s indices into ``patient_ids``, in the order
    drawn; ``multiplicities[r][i]`` is how many times patient ``i`` was drawn in re-draw ``r``.
    """

    patient_ids: tuple[str, ...]
    seed: int
    count: int
    draws: tuple[tuple[int, ...], ...]
    multiplicities: tuple[tuple[int, ...], ...]

    def __post_init__(self) -> None:
        ids = self.patient_ids
        if not ids or list(ids) != sorted(set(ids)):
            raise IntervalError("re-draws need patient IDs that are non-empty, sorted and distinct")
        if not (len(self.draws) == len(self.multiplicities) == self.count > 0):
            raise IntervalError("re-draws: the draws and multiplicities must each number `count`")


@dataclass(frozen=True)
class Interval:
    """One figure: the pooled counts, the estimate, the percentile interval and the re-draws left out.

    ``estimate`` is ``None`` when the denominator on the data is zero ("none predicted"). ``low`` and ``high``
    are ``None`` when there is no estimate, or when more than ``MAX_LEFT_OUT`` re-draws were left out. The
    left-out count is returned with it, so a published interval can always carry the number beside it.
    """

    numerator: int
    denominator: int
    estimate: float | None
    alpha: float
    low: float | None
    high: float | None
    left_out: int


@dataclass(frozen=True)
class PairedInterval:
    """The difference a minus b of two figures: each arm's pooled counts, and the interval of the difference.

    Its own shape rather than ``Interval`` because a difference has two sets of counts to carry, and a
    reader of the result must be able to see which arm had a zero denominator.
    """

    numerator_a: int
    denominator_a: int
    numerator_b: int
    denominator_b: int
    estimate: float | None
    alpha: float
    low: float | None
    high: float | None
    left_out: int


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def make_redraws(patients: Iterable[str], count: int = REDRAW_COUNT, seed: int = SEED) -> Redraws:
    """``count`` re-draws, with replacement, of the sorted patients; one generator, one draw per patient."""
    ids = sorted(patients)
    if not ids:
        raise IntervalError("no patients to re-draw")
    repeated = sorted({p for p in ids if ids.count(p) > 1})
    if repeated:
        raise IntervalError(f"patient IDs repeated: {repeated[:10]}")
    if not _is_int(count) or count < 1:
        raise IntervalError(f"the re-draw count must be a positive int, not {count!r}")
    if not _is_int(seed):
        raise IntervalError(f"the seed must be an int, not {seed!r}")
    n = len(ids)
    rng = random.Random(seed)
    draws: list[tuple[int, ...]] = []
    multiplicities: list[tuple[int, ...]] = []
    for _ in range(count):
        drawn = tuple(rng.randrange(n) for _ in range(n))
        times = [0] * n
        for index in drawn:
            times[index] += 1
        draws.append(drawn)
        multiplicities.append(tuple(times))
    return Redraws(tuple(ids), seed, count, tuple(draws), tuple(multiplicities))


def draws_digest(redraws: Redraws, first: int = 100) -> str:
    """SHA-256 of the first ``first`` re-draws' indices, as comma-separated decimals in draw order.

    What the generator's pin test records, so a changed seed, draw order or ``randrange`` fails loudly.
    """
    text = ",".join(str(i) for drawn in redraws.draws[:first] for i in drawn)
    return hashlib.sha256(text.encode("ascii")).hexdigest()


def _vectors(counts: Counts, redraws: Redraws) -> tuple[list[int], list[int]]:
    """The numerators and denominators in ``redraws.patient_ids`` order; a patient with no row is (0, 0)."""
    known = set(redraws.patient_ids)
    unknown = sorted(set(counts) - known)
    if unknown:
        raise IntervalError(f"patients not among the re-draws: {unknown[:10]}")
    numerators: list[int] = []
    denominators: list[int] = []
    for patient in redraws.patient_ids:
        pair = counts.get(patient, (0, 0))
        if not isinstance(pair, tuple) or len(pair) != 2:
            raise IntervalError(
                f"patient {patient}: counts must be a (numerator, denominator) tuple"
            )
        numerator, denominator = pair
        if not (_is_int(numerator) and _is_int(denominator)):
            raise IntervalError(
                f"patient {patient}: counts must be ints (a bool is not one), got {pair!r}"
            )
        if numerator < 0 or denominator < 0:
            raise IntervalError(f"patient {patient}: a negative count, {pair!r}")
        if numerator > denominator:
            raise IntervalError(
                f"patient {patient}: the numerator is above the denominator, {pair!r}"
            )
        numerators.append(numerator)
        denominators.append(denominator)
    return numerators, denominators


def _check_alpha(alpha: float) -> None:
    if isinstance(alpha, bool) or not isinstance(alpha, int | float) or not 0 < alpha < 1:
        raise IntervalError(f"alpha must be strictly between 0 and 1, not {alpha!r}")


def percentile(sorted_values: Sequence[float], p: float) -> float:
    """Hyndman and Fan type 7: linear interpolation at position ``p * (k - 1)`` of the sorted values."""
    k = len(sorted_values)
    if k == 0:
        raise IntervalError("a percentile of no values")
    position = p * (k - 1)
    j = int(position)
    if j >= k - 1:
        return sorted_values[k - 1]
    low = sorted_values[j]
    # low + fraction * gap, not a weighted sum: equal neighbours give exactly that value (zero width).
    return low + (position - j) * (sorted_values[j + 1] - low)


def _endpoints(values: list[float], alpha: float) -> tuple[float, float]:
    values.sort()
    return percentile(values, alpha / 2), percentile(values, 1 - alpha / 2)


def interval(counts: Counts, redraws: Redraws, alpha: float = ALPHA_95) -> Interval:
    """One figure's estimate and percentile interval over the shared re-draws."""
    _check_alpha(alpha)
    numerators, denominators = _vectors(counts, redraws)
    numerator, denominator = sum(numerators), sum(denominators)
    values: list[float] = []
    left_out = 0
    for times in redraws.multiplicities:
        drawn_denominator = sum(map(mul, times, denominators))
        if drawn_denominator == 0:
            left_out += 1
        else:
            values.append(sum(map(mul, times, numerators)) / drawn_denominator)
    if denominator == 0:
        return Interval(numerator, denominator, None, alpha, None, None, left_out)
    estimate = numerator / denominator
    if left_out > MAX_LEFT_OUT:
        return Interval(numerator, denominator, estimate, alpha, None, None, left_out)
    low, high = _endpoints(values, alpha)
    return Interval(numerator, denominator, estimate, alpha, low, high, left_out)


def paired_values(
    counts_a: Counts, counts_b: Counts, redraws: Redraws
) -> tuple[tuple[float, ...], int]:
    """Each re-draw's difference a minus b of the two figures, in re-draw order, and how many were left out.

    A re-draw where either figure's denominator is zero is left out (D6) and counted. ``paired_interval``
    sorts a copy of these for its endpoints; the comparisons read them as they are, for the measured
    clustering factor, so the re-draw arithmetic lives here only.
    """
    num_a, den_a = _vectors(counts_a, redraws)
    num_b, den_b = _vectors(counts_b, redraws)
    values: list[float] = []
    left_out = 0
    for times in redraws.multiplicities:
        drawn_a = sum(map(mul, times, den_a))
        drawn_b = sum(map(mul, times, den_b))
        if drawn_a == 0 or drawn_b == 0:
            left_out += 1
        else:
            values.append(
                sum(map(mul, times, num_a)) / drawn_a - sum(map(mul, times, num_b)) / drawn_b
            )
    return tuple(values), left_out


def paired_interval(
    counts_a: Counts, counts_b: Counts, redraws: Redraws, alpha: float = ALPHA_95
) -> PairedInterval:
    """The difference a minus b of two figures, in each re-draw, on the same re-draws."""
    _check_alpha(alpha)
    num_a, den_a = _vectors(counts_a, redraws)
    num_b, den_b = _vectors(counts_b, redraws)
    total_a, total_b = (sum(num_a), sum(den_a)), (sum(num_b), sum(den_b))
    kept, left_out = paired_values(counts_a, counts_b, redraws)
    shape = (total_a[0], total_a[1], total_b[0], total_b[1])
    if total_a[1] == 0 or total_b[1] == 0:
        return PairedInterval(*shape, None, alpha, None, None, left_out)
    estimate = total_a[0] / total_a[1] - total_b[0] / total_b[1]
    if left_out > MAX_LEFT_OUT:
        return PairedInterval(*shape, estimate, alpha, None, None, left_out)
    low, high = _endpoints(list(kept), alpha)
    return PairedInterval(*shape, estimate, alpha, low, high, left_out)
