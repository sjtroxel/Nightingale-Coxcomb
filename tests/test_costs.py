"""Cost and time, from numbers handed in: worked out by hand on three calls, and checked against the
runner's own arithmetic (``run/prices.py`` and ``run/spend.py``), which this test may import and
``costs.py`` may not.

The three calls (tokens), at Haiku 5.5's real prices, in USD per million:

- Batch: input 0.05, output 0.25. Standard: input 0.10, output 0.50.
- call 1: input 1,000, output 200
- call 2: input 3,000, output 800, cache read 500, cache write 100
- call 3: input 2,000, output 50

Billed input is input plus both cache fields, all at the input price: 1,000 + (3,000 + 500 + 100) + 2,000 =
6,600; billed output is 200 + 800 + 50 = 1,050. At the Batch price: 6,600 x 0.05 = 330 and 1,050 x 0.25 =
262.5 millionths of a dollar, so 592.5 millionths = 0.0005925 USD. At the standard price: 660 + 525 = 1,185
millionths = 0.001185 USD. Over n = 6 scored judgments (not the 3 calls): Batch 0.00009875 a judgment and
0.09875 per 1,000; standard 0.0001975 a judgment and 0.1975 per 1,000.

Mutation checks recorded in the Phase 1.5 IMPLEMENTATION doc §14a.
"""

from __future__ import annotations

import dataclasses
import decimal
import math
from decimal import Decimal
from typing import Any

import pytest

from nightingale_coxcomb.instrument.costs import (
    BatchTime,
    ClaudeCost,
    Cost,
    CostError,
    LocalTime,
    OneTimeCost,
    OneTimeCosts,
    Price,
    Usage,
    arm_cost,
    batch_time,
    claude_cost,
    local_time,
)
from nightingale_coxcomb.run import prices as pricing
from nightingale_coxcomb.run import spend
from tests.runs import a_call, anthropic_message, reply_record

BATCH = Price(Decimal("0.05"), Decimal("0.25"))
STANDARD = Price(Decimal("0.10"), Decimal("0.50"))
USAGES = (
    Usage(1_000, 200),
    Usage(3_000, 800, cache_read_tokens=500, cache_write_tokens=100),
    Usage(2_000, 50),
)
N = 6


# --- the cost, by hand --------------------------------------------------------------


def test_the_batch_cost_by_hand() -> None:
    cost = arm_cost(USAGES, BATCH, N)
    assert cost.total == Decimal("0.0005925")
    assert cost.per_judgment == Decimal("0.00009875")
    assert cost.per_1000 == Decimal("0.09875")
    assert (cost.calls, cost.n) == (3, 6)


def test_the_standard_cost_by_hand() -> None:
    cost = arm_cost(USAGES, STANDARD, N)
    assert cost.total == Decimal("0.001185")
    assert cost.per_judgment == Decimal("0.0001975")
    assert cost.per_1000 == Decimal("0.1975")


def test_a_claude_arm_is_costed_at_both_prices_from_the_same_usages() -> None:
    both = claude_cost(USAGES, BATCH, STANDARD, N)
    assert isinstance(both, ClaudeCost)
    assert both.batch == arm_cost(USAGES, BATCH, N)
    assert both.standard == arm_cost(USAGES, STANDARD, N)
    assert both.standard.total == 2 * both.batch.total  # Batch is half the standard price


def test_per_judgment_is_over_the_judgments_not_the_calls() -> None:
    """Three calls and six judgments: dividing by the calls would give 0.0001975 for the Batch arm."""
    cost = arm_cost(USAGES, BATCH, N)
    assert cost.per_judgment != cost.total / 3
    assert cost.per_judgment * 6 == cost.total
    assert cost.per_1000 == cost.total * 1000 / 6


def test_cache_tokens_are_charged_at_the_input_price() -> None:
    without = arm_cost((Usage(3_000, 800),), BATCH, 1)
    with_cache = arm_cost(
        (Usage(3_000, 800, cache_read_tokens=500, cache_write_tokens=100),), BATCH, 1
    )
    assert with_cache.total - without.total == Decimal(600) * BATCH.input / 1_000_000
    read_only = arm_cost((Usage(0, 0, cache_read_tokens=1_000_000),), BATCH, 1)
    write_only = arm_cost((Usage(0, 0, cache_write_tokens=1_000_000),), BATCH, 1)
    assert read_only.total == write_only.total == Decimal("0.05")  # one million at 0.05 a million


def test_thinking_is_inside_output_and_is_charged_there() -> None:
    assert arm_cost((Usage(0, 1_000_000),), BATCH, 1).total == Decimal("0.25")


def test_a_division_that_does_not_end_is_correct_to_fifty_digits_whatever_the_ambient_context() -> (
    None
):
    wide = decimal.Context(prec=60)  # the checks themselves must not round at the ambient 28 digits
    plain = arm_cost(USAGES, BATCH, 7)
    assert abs(wide.subtract(wide.multiply(plain.per_judgment, Decimal(7)), plain.total)) < Decimal(
        "1e-53"
    )
    assert abs(
        wide.subtract(plain.per_1000, wide.multiply(plain.per_judgment, Decimal(1000)))
    ) < Decimal("1e-50")
    with decimal.localcontext(decimal.Context(prec=5, rounding=decimal.ROUND_DOWN)):
        squeezed = arm_cost(USAGES, BATCH, 7)
    assert squeezed == plain


def test_the_total_is_exact_for_large_counts() -> None:
    big = Usage(123_456_789_012, 987_654_321_098)
    expected = (
        Decimal(123_456_789_012) * Decimal("0.05") + Decimal(987_654_321_098) * Decimal("0.25")
    ) / 1_000_000
    assert arm_cost((big,), BATCH, 1).total == expected


# --- the agreement test ------------------------------------------------------------


def runner_total(usages: tuple[Usage, ...], price: Price) -> Decimal:
    """What the runner charges for the same usages, unrounded: each as a saved reply's ``usage``, read by
    ``spend.billed_tokens`` and priced by ``prices.cost``."""
    rates = pricing.Rates.model_validate({"input": str(price.input), "output": str(price.output)})
    total = Decimal(0)
    for index, usage in enumerate(usages):
        record = reply_record(a_call(f"NCT{index:08d}"))
        reply: dict[str, Any] = {
            **anthropic_message(),
            "usage": {
                "input_tokens": usage.input_tokens,
                "output_tokens": usage.output_tokens,
                "cache_read_input_tokens": usage.cache_read_tokens,
                "cache_creation_input_tokens": usage.cache_write_tokens,
            },
        }
        billed_in, billed_out = spend.billed_tokens(record.model_copy(update={"reply": reply}))
        total += pricing.cost(rates, billed_in, billed_out)
    return total


@pytest.mark.parametrize("price", [BATCH, STANDARD], ids=["batch", "standard"])
def test_the_instrument_and_the_runner_charge_the_same_usages_exactly_alike(price: Price) -> None:
    assert arm_cost(USAGES, price, N).total == runner_total(USAGES, price)


def test_they_agree_on_many_calls_and_awkward_prices() -> None:
    usages = tuple(
        Usage(1_000 + 37 * i, 90 + 11 * i, cache_read_tokens=3 * i, cache_write_tokens=i)
        for i in range(210)
    )
    awkward = Price(Decimal("0.3333"), Decimal("1.0417"))
    for price in (BATCH, STANDARD, awkward):
        assert arm_cost(usages, price, 1_013).total == runner_total(usages, price)


# --- the refusals --------------------------------------------------------------------


@pytest.mark.parametrize(
    "bad",
    [-1, True, 1.0, "5", None],
    ids=["negative", "bool", "float", "string", "none"],
)
def test_a_usage_refuses_a_count_that_makes_no_sense(bad: Any) -> None:
    for field in ("input_tokens", "output_tokens", "cache_read_tokens", "cache_write_tokens"):
        with pytest.raises(CostError, match=field):
            Usage(**{"input_tokens": 1, "output_tokens": 1, field: bad})


@pytest.mark.parametrize(
    "bad",
    [0.05, 1, "0.05", Decimal("0"), Decimal("-0.05"), Decimal("NaN"), Decimal("Infinity"), None],
    ids=["float", "int", "string", "zero", "negative", "nan", "infinite", "none"],
)
def test_a_price_must_be_a_positive_finite_decimal(bad: Any) -> None:
    with pytest.raises(CostError, match="price"):
        Price(bad, Decimal("0.25"))
    with pytest.raises(CostError, match="price"):
        Price(Decimal("0.05"), bad)


@pytest.mark.parametrize(
    "bad", [0, -3, True, 6.0, None], ids=["zero", "negative", "bool", "float", "none"]
)
def test_n_is_a_positive_int(bad: Any) -> None:
    with pytest.raises(CostError, match="n "):
        arm_cost(USAGES, BATCH, bad)


def test_an_arm_with_no_usage_or_a_wrong_type_is_refused() -> None:
    with pytest.raises(CostError, match="at least one"):
        arm_cost((), BATCH, N)
    with pytest.raises(CostError, match="Usage"):
        arm_cost((Usage(1, 1), (1, 1)), BATCH, N)  # type: ignore[arg-type]
    with pytest.raises(CostError, match="Price"):
        arm_cost(USAGES, (Decimal("0.05"), Decimal("0.25")), N)  # type: ignore[arg-type]


def test_the_cost_has_no_rounded_field() -> None:
    assert [f.name for f in dataclasses.fields(Cost)] == [
        "total",
        "per_judgment",
        "per_1000",
        "calls",
        "n",
    ]


# --- time for a local arm ------------------------------------------------------------


def test_a_local_arms_time_by_hand_with_the_load_apart() -> None:
    """Four calls of 1, 2, 3 and 4 seconds: 10 in all, 2.5 a call, and over 5 judgments 2.0 each. The
    30-second model load is carried beside them and is in none of the three."""
    time = local_time([1.0, 2.0, 3.0, 4.0], 30.0, "RTX 4060 Laptop", 5)
    assert isinstance(time, LocalTime)
    assert time.total_seconds == 10.0
    assert time.per_call_seconds == 2.5
    assert time.per_judgment_seconds == 2.0
    assert time.load_seconds == 30.0
    assert time.device == "RTX 4060 Laptop"
    assert (time.calls, time.n) == (4, 5)


def test_the_load_changes_nothing_but_itself() -> None:
    quick = local_time([1.0, 2.0], 0.0, "x", 2)
    slow = local_time([1.0, 2.0], 99.0, "x", 2)
    assert dataclasses.replace(slow, load_seconds=0.0) == quick


def test_the_total_does_not_depend_on_the_order_of_the_calls() -> None:
    seconds = [0.1] * 10 + [1e-9, 3.3, 7.7, 1e6]
    forward = local_time(seconds, 1.0, "x", 14)
    backward = local_time(list(reversed(seconds)), 1.0, "x", 14)
    assert forward.total_seconds == backward.total_seconds == math.fsum(seconds)


@pytest.mark.parametrize("bad", [-1.0, float("nan"), float("inf"), True, "3", None])
def test_a_calls_seconds_must_be_a_finite_non_negative_number(bad: Any) -> None:
    with pytest.raises(CostError):
        local_time([1.0, bad], 1.0, "x", 2)
    with pytest.raises(CostError):
        local_time([1.0], bad, "x", 2)


def test_a_local_time_refuses_the_rest() -> None:
    with pytest.raises(CostError, match="at least one"):
        local_time([], 1.0, "x", 1)
    with pytest.raises(CostError, match="device"):
        local_time([1.0], 1.0, "  ", 1)
    with pytest.raises(CostError, match="device"):
        local_time([1.0], 1.0, 7, 1)  # type: ignore[arg-type]
    for n in (0, -1, True, 1.5):
        with pytest.raises(CostError, match="n "):
            local_time([1.0], 1.0, "x", n)  # type: ignore[arg-type]


# --- time for a Claude arm -----------------------------------------------------------


def test_a_claude_arms_time_is_each_batchs_turnaround_and_nothing_per_call() -> None:
    time = batch_time([3_600.0, 7_200.5])
    assert isinstance(time, BatchTime)
    assert time.batch_seconds == (3_600.0, 7_200.5)


def test_nothing_per_call_or_per_judgment_can_be_read_off_a_batch_time() -> None:
    time = batch_time([3_600.0])
    assert [f.name for f in dataclasses.fields(BatchTime)] == ["batch_seconds"]
    for name in (
        "per_call_seconds",
        "per_judgment_seconds",
        "seconds_per_call",
        "seconds_per_judgment",
        "per_call",
        "per_judgment",
        "total_seconds",
        "calls",
        "n",
    ):
        assert not hasattr(time, name), name
    with pytest.raises(AttributeError):
        time.per_call_seconds = 1.0  # type: ignore[attr-defined]
    assert not hasattr(time, "__dict__")  # slots: no place to put one either


@pytest.mark.parametrize("bad", [[], [-1.0], [float("nan")], [True], ["1"]])
def test_a_batch_time_refuses_what_makes_no_sense(bad: Any) -> None:
    with pytest.raises(CostError):
        batch_time(bad)


def test_a_batch_time_cannot_be_built_from_a_list() -> None:
    with pytest.raises(CostError, match="tuple"):
        BatchTime([1.0])  # type: ignore[arg-type]


# --- one-time costs ------------------------------------------------------------------


def test_one_time_costs_are_labelled_amounts_carried_apart_and_never_divided() -> None:
    costs = OneTimeCosts(
        (
            OneTimeCost("teacher GPU time", Decimal("3.50")),
            OneTimeCost("training run", Decimal("1.25")),
        )
    )
    assert [(c.label, c.usd) for c in costs.items] == [
        ("teacher GPU time", Decimal("3.50")),
        ("training run", Decimal("1.25")),
    ]
    assert costs.total_usd == Decimal("4.75")
    assert [f.name for f in dataclasses.fields(OneTimeCosts)] == ["items"]
    for name in ("per_judgment", "per_1000", "n", "calls"):
        assert not hasattr(costs, name), name


def test_one_time_costs_refuse_what_makes_no_sense() -> None:
    with pytest.raises(CostError, match="Decimal"):
        OneTimeCost("x", 3.5)  # type: ignore[arg-type]
    with pytest.raises(CostError, match="not negative"):
        OneTimeCost("x", Decimal("-1"))
    with pytest.raises(CostError, match="not negative"):
        OneTimeCost("x", Decimal("NaN"))
    with pytest.raises(CostError, match="label"):
        OneTimeCost(" ", Decimal("1"))
    assert OneTimeCost("a free step", Decimal("0")).usd == 0
    with pytest.raises(CostError, match="at least one"):
        OneTimeCosts(())
    with pytest.raises(CostError, match="repeated"):
        OneTimeCosts((OneTimeCost("x", Decimal("1")), OneTimeCost("x", Decimal("2"))))
    with pytest.raises(CostError, match="OneTimeCost"):
        OneTimeCosts(("x",))  # type: ignore[arg-type]
