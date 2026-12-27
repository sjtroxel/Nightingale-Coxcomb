"""The size rule (Phase 4 Part 1 IMPLEMENTATION doc §11): how many training calls, from measurements alone.

All money is ``Decimal``. **N = min(3,000, floor((R - F) / (1.1·a + t)))**; N under 1,000 cuts arm 5. Nothing
here reads a score: the rates come from TREC calls and the console's price, and R from the ledger.

- ``a``: the teacher's cost per valid answer at the chosen parallel count, plus a share of this rental's setup
  minutes spread over 1,000 calls, times the headroom 1.25.
- ``t``: the training cost per kept example: 3 epochs, and three validation passes over V = N/10 examples (one
  tenth of an example's tokens each), from the toy run's measured tokens per second and the sample's mean
  tokens, times 1.25.
- ``F``: Part 2's fixed costs: setup, the export and the transfer (minutes at the console's price), and the
  teacher's 210 test calls at ``a`` each.
- ``R``: the pooled $8.00 less every ``gpu`` charge in the ledger.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import ROUND_CEILING, ROUND_FLOOR, Decimal

from nightingale_coxcomb import ledger

MIN_CALLS = 1000
MAX_CALLS = 3000
VALIDATION_DIVISOR = 10  # V = ceil(N / 10)
HEADROOM = Decimal("1.25")  # on each per-call figure
VALIDATION_FACTOR = Decimal("1.1")  # the validation calls' teacher cost
SETUP_SHARE_CALLS = Decimal(1000)
TEST_CALLS = Decimal(210)  # the teacher's test calls
EPOCHS = Decimal(3)
VALIDATION_PASSES = Decimal(3)
# The pooled cap of lines 3 and 4 when this rule was applied (2026-12-18), not the closed line's.
CAP = Decimal("8.00")
HOUR = Decimal(3600)


class SizeError(Exception):
    """An input the rule needs is missing or is not usable. No number is invented."""


@dataclass(frozen=True)
class SizeInputs:
    price_usd_per_hour: Decimal
    seconds_per_valid_answer: Decimal
    setup_minutes: Decimal
    train_tokens_per_second: Decimal
    mean_training_tokens: Decimal
    export_minutes: Decimal
    transfer_minutes: Decimal


@dataclass(frozen=True)
class SizeResult:
    a: Decimal
    t: Decimal
    setup_cost: Decimal
    export_cost: Decimal
    transfer_cost: Decimal
    test_cost: Decimal
    fixed: Decimal
    spent: Decimal
    remaining: Decimal
    fits: int  # floor((R - F) / (1.1a + t)), before the 3,000 cap; 0 if R - F is not positive
    n: int
    validation: int
    viable: bool


def gpu_spent(rows: Sequence[ledger.Row]) -> Decimal:
    """Every ``gpu`` charge in the ledger (lines 3 and 4 are one pool); a balance row is not spend."""
    return sum(
        (row.amount for row in rows if row.kind == "charge" and row.provider == "gpu"),
        Decimal("0"),
    )


def compute(inputs: SizeInputs, spent: Decimal) -> SizeResult:
    for name in (
        "price_usd_per_hour",
        "seconds_per_valid_answer",
        "train_tokens_per_second",
        "mean_training_tokens",
    ):
        if not getattr(inputs, name) > 0:
            raise SizeError(f"{name} must be a positive number: {getattr(inputs, name)}")
    for name in ("setup_minutes", "export_minutes", "transfer_minutes"):
        if not getattr(inputs, name) >= 0:
            raise SizeError(f"{name} must not be negative: {getattr(inputs, name)}")
    if not spent >= 0:
        raise SizeError(f"the gpu spend must not be negative: {spent}")
    per_minute = inputs.price_usd_per_hour / 60
    per_second = inputs.price_usd_per_hour / HOUR
    setup_cost = inputs.setup_minutes * per_minute
    export_cost = inputs.export_minutes * per_minute
    transfer_cost = inputs.transfer_minutes * per_minute
    a = (inputs.seconds_per_valid_answer * per_second + setup_cost / SETUP_SHARE_CALLS) * HEADROOM
    passes = EPOCHS + VALIDATION_PASSES / VALIDATION_DIVISOR
    t = (
        passes
        * inputs.mean_training_tokens
        / inputs.train_tokens_per_second
        * per_second
        * HEADROOM
    )
    test_cost = TEST_CALLS * a
    fixed = setup_cost + export_cost + transfer_cost + test_cost
    remaining = CAP - spent
    room = remaining - fixed
    fits = 0
    if room > 0:
        fits = int((room / (VALIDATION_FACTOR * a + t)).to_integral_value(rounding=ROUND_FLOOR))
    n = min(MAX_CALLS, fits)
    validation = int((Decimal(n) / VALIDATION_DIVISOR).to_integral_value(rounding=ROUND_CEILING))
    return SizeResult(
        a=a,
        t=t,
        setup_cost=setup_cost,
        export_cost=export_cost,
        transfer_cost=transfer_cost,
        test_cost=test_cost,
        fixed=fixed,
        spent=spent,
        remaining=remaining,
        fits=fits,
        n=n,
        validation=validation,
        viable=n >= MIN_CALLS,
    )


def lines(result: SizeResult) -> list[str]:
    money = Decimal("0.000001")
    return [
        f"a (teacher cost per valid answer, x1.25): ${result.a.quantize(money)}",
        f"t (training cost per kept example, x1.25): ${result.t.quantize(money)}",
        f"setup ${result.setup_cost.quantize(money)}, export ${result.export_cost.quantize(money)}, "
        f"transfer ${result.transfer_cost.quantize(money)}, {TEST_CALLS} test calls "
        f"${result.test_cost.quantize(money)}",
        f"F (Part 2's fixed costs): ${result.fixed.quantize(money)}",
        f"R = ${CAP} - ${result.spent} gpu spent = ${result.remaining}",
        f"floor((R - F) / (1.1a + t)) = {result.fits}",
        f"N = min({MAX_CALLS}, that) = {result.n}; V = ceil(N / 10) = {result.validation}",
        f"N >= {MIN_CALLS}: {'yes' if result.viable else 'NO: arm 5 is cut by the rule'}",
    ]
