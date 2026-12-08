"""Cost and time (``planning/07`` §8), as pure functions of numbers handed in.

Phase 1.5 IMPLEMENTATION doc §7. **This file reads no price file and no run record, and never imports
``run/``**: the caller hands it each call's billed usage, a price per million tokens, the number of scored
judgments ``n`` and the measured seconds. Which attempts are official (retries included) is Phase 3's choice,
not this module's: every usage handed in is charged. **Phase 2.5's lock freezes this file**, as part of
``instrument/``.

**Cost of a Claude arm.** Input, output, and cache tokens: cache reads and writes are charged **at the input
price**, as ``run/spend.py``'s ``billed_tokens`` does (thinking is inside output, as the API reports it). At
the Batch price and at the standard price, each as the total, per judgment (total / n) and per 1,000
judgments (total x 1,000 / n), all ``Decimal`` and unrounded (rounding for display is the writer's). ``n`` is
the number of scored judgments, never the number of calls. A test charges the same usages through this module
and through ``run.prices.cost`` with ``billed_tokens``'s rule, and they must agree exactly.

**Why a fixed context.** Every sum and product is exact; a division by ``n`` is not, so every operation runs
in one ``Context`` of this module (50 digits), never the ambient one a caller might have changed. The total
is exact whenever it fits in 50 digits (it always does for any token count an API can bill); per judgment and
per 1,000 are the correctly rounded quotients at that precision. Per 1,000 is computed from the total, not
from the rounded per-judgment figure.

**Time.** A local arm: total seconds, seconds per call and per judgment (over ``n``), with the one-time model
load carried **apart, never added in**, and the device named. A Claude arm: each batch's turnaround and
**nothing per call or per judgment**: ``BatchTime`` has one field, so a per-call figure cannot be read off it
(``07`` §8: batch time is not latency). **One-time costs** (arm 5's teacher GPU time and training) are
labelled amounts carried apart; ``OneTimeCosts`` has no per-judgment field and no division.

Standard library only (``tests/test_architecture.py``): no numpy.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Context, Decimal

_CONTEXT = Context(prec=50)
PER_MILLION = Decimal(1_000_000)
PER_THOUSAND = Decimal(1_000)


class CostError(Exception):
    """Numbers that make no sense for a cost or a time. Names fields and values, never text from a note."""


def _count(value: object, name: str) -> int:
    if type(value) is not int:
        raise CostError(f"{name} must be an int (a bool or a float is not one), got {value!r}")
    if value < 0:
        raise CostError(f"{name} must not be negative, got {value!r}")
    return value


def _positive_count(value: object, name: str) -> int:
    count = _count(value, name)
    if count == 0:
        raise CostError(f"{name} must be above zero")
    return count


def _seconds(value: object, name: str) -> float:
    if type(value) is not float and type(value) is not int:
        raise CostError(f"{name} must be a number of seconds, got {value!r}")
    seconds = float(value)
    if not math.isfinite(seconds) or seconds < 0:
        raise CostError(f"{name} must be a finite number of seconds, not negative, got {value!r}")
    return seconds


def _amount(value: object, name: str, *, allow_zero: bool) -> Decimal:
    if not isinstance(value, Decimal):
        raise CostError(f"{name} must be a Decimal (a float or an int is not one), got {value!r}")
    if not value.is_finite() or value < 0 or (value == 0 and not allow_zero):
        what = "a finite amount, not negative" if allow_zero else "a finite amount above zero"
        raise CostError(f"{name} must be {what}, got {value!r}")
    return value


# --- cost -------------------------------------------------------------------------


@dataclass(frozen=True)
class Usage:
    """One call's billed usage, in tokens. Thinking is inside ``output_tokens``."""

    input_tokens: int
    output_tokens: int
    cache_read_tokens: int = 0
    cache_write_tokens: int = 0

    def __post_init__(self) -> None:
        for name in ("input_tokens", "output_tokens", "cache_read_tokens", "cache_write_tokens"):
            _count(getattr(self, name), name)

    @property
    def billed_input(self) -> int:
        """Input plus both cache fields, all at the input price (as ``run/spend.py`` does)."""
        return self.input_tokens + self.cache_read_tokens + self.cache_write_tokens


@dataclass(frozen=True)
class Price:
    """USD per million tokens, input and output, as ``Decimal`` above zero."""

    input: Decimal
    output: Decimal

    def __post_init__(self) -> None:
        _amount(self.input, "the input price", allow_zero=False)
        _amount(self.output, "the output price", allow_zero=False)


@dataclass(frozen=True)
class Cost:
    """One arm's cost at one price: exact total, per judgment and per 1,000 judgments, unrounded.

    ``calls`` and ``n`` are carried so a reader can see what the figures are over; ``n`` is the scored
    judgments, never the calls.
    """

    total: Decimal
    per_judgment: Decimal
    per_1000: Decimal
    calls: int
    n: int


@dataclass(frozen=True)
class ClaudeCost:
    """A Claude arm's cost at the Batch price and at the standard price, so Batch is never read as live."""

    batch: Cost
    standard: Cost


def arm_cost(usages: Sequence[Usage], price: Price, n: int) -> Cost:
    """Every usage handed in, charged at this price, over ``n`` scored judgments."""
    _positive_count(n, "n (the scored judgments)")
    if not usages:
        raise CostError("an arm's cost needs at least one call's usage")
    if not all(isinstance(usage, Usage) for usage in usages):
        raise CostError("every usage must be a Usage")
    if not isinstance(price, Price):
        raise CostError("the price must be a Price")
    billed_input = sum(usage.billed_input for usage in usages)
    billed_output = sum(usage.output_tokens for usage in usages)
    spent = _CONTEXT.add(
        _CONTEXT.multiply(Decimal(billed_input), price.input),
        _CONTEXT.multiply(Decimal(billed_output), price.output),
    )
    total = spent.scaleb(-6, _CONTEXT)  # exact: divides by one million
    divisor = Decimal(n)
    return Cost(
        total=total,
        per_judgment=_CONTEXT.divide(total, divisor),
        per_1000=_CONTEXT.divide(_CONTEXT.multiply(total, PER_THOUSAND), divisor),
        calls=len(usages),
        n=n,
    )


def claude_cost(usages: Sequence[Usage], batch: Price, standard: Price, n: int) -> ClaudeCost:
    """A Claude arm's cost at both prices, from the same usages."""
    return ClaudeCost(batch=arm_cost(usages, batch, n), standard=arm_cost(usages, standard, n))


# --- time -------------------------------------------------------------------------


@dataclass(frozen=True)
class LocalTime:
    """A local arm's time on a named device: the calls' seconds, and the one-time load apart.

    ``total_seconds`` is the sum of the calls' seconds only; ``load_seconds`` is never added into it, into
    ``per_call_seconds`` or into ``per_judgment_seconds``.
    """

    device: str
    total_seconds: float
    per_call_seconds: float
    per_judgment_seconds: float
    load_seconds: float
    calls: int
    n: int


def local_time(
    call_seconds: Sequence[float], load_seconds: float, device: str, n: int
) -> LocalTime:
    """Total, per-call and per-judgment seconds from each call's seconds; the load carried apart."""
    _positive_count(n, "n (the scored judgments)")
    if not call_seconds:
        raise CostError("a local arm's time needs at least one call's seconds")
    if not isinstance(device, str) or not device.strip():
        raise CostError("the device must be a non-empty name")
    load = _seconds(load_seconds, "the model load seconds")
    each = [_seconds(value, "a call's seconds") for value in call_seconds]
    total = math.fsum(each)  # exact to the last bit and independent of the order of the calls
    return LocalTime(
        device=device,
        total_seconds=total,
        per_call_seconds=total / len(each),
        per_judgment_seconds=total / n,
        load_seconds=load,
        calls=len(each),
        n=n,
    )


@dataclass(frozen=True, slots=True)
class BatchTime:
    """A Claude arm's time: each batch's total turnaround in seconds, and nothing else.

    Batch time is not latency (``07`` §8), so this type has no per-call and no per-judgment field, and
    nothing here can compute one: it does not even carry the number of calls or of judgments. It has no
    total either: batches may overlap, so a sum of turnarounds is not a duration and is not offered.
    """

    batch_seconds: tuple[float, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.batch_seconds, tuple) or not self.batch_seconds:
            raise CostError("a batch time needs a tuple of at least one batch's turnaround")
        for value in self.batch_seconds:
            _seconds(value, "a batch's turnaround seconds")


def batch_time(batch_seconds: Sequence[float]) -> BatchTime:
    """Each batch's turnaround, as given (seconds from submission to the last result)."""
    return BatchTime(
        tuple(float(_seconds(value, "a batch's turnaround seconds")) for value in batch_seconds)
    )


# --- one-time costs ---------------------------------------------------------------


@dataclass(frozen=True)
class OneTimeCost:
    """One labelled amount in USD, for example the teacher's GPU time or the training run."""

    label: str
    usd: Decimal

    def __post_init__(self) -> None:
        if not isinstance(self.label, str) or not self.label.strip():
            raise CostError("a one-time cost needs a label")
        _amount(self.usd, f"the amount of {self.label!r}", allow_zero=True)


@dataclass(frozen=True)
class OneTimeCosts:
    """Arm 5's one-time costs, carried apart: labelled amounts and their sum, never divided by anything.

    There is no per-judgment field and no ``n``: a one-time cost spread over the judgments would make arm 5
    look cheaper than it was (``07`` §8).
    """

    items: tuple[OneTimeCost, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.items, tuple) or not self.items:
            raise CostError("one-time costs need a tuple of at least one item")
        if not all(isinstance(item, OneTimeCost) for item in self.items):
            raise CostError("every one-time cost must be a OneTimeCost")
        labels = [item.label for item in self.items]
        repeated = sorted({label for label in labels if labels.count(label) > 1})
        if repeated:
            raise CostError(f"one-time cost labels repeated: {repeated}")

    @property
    def total_usd(self) -> Decimal:
        total = Decimal(0)
        for item in self.items:
            total = _CONTEXT.add(total, item.usd)
        return total
