"""The price file: read exactly, refused when stale, never guessed (IMPLEMENTATION doc §9, "Prices").

No test touches the network. The real file is read once, to pin what step 7 recorded from Anthropic's page.
"""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

import pytest

from nightingale_coxcomb.run import prices as pricing

ROOT = Path(__file__).resolve().parents[1]
TODAY = date(2026, 12, 8)

GOOD = """
source_url = "https://example.test/pricing"
date_read = "2026-12-07"

[models."m1"]
max_prompt_tokens = 100000

[models."m1".standard]
input = "0.10"
output = "0.50"

[models."m1".batch]
input = "0.05"
output = "0.25"
"""


def write(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "prices.toml"
    path.write_text(text, encoding="utf-8")
    return path


# --- the real file -------------------------------------------------------------------


def test_the_real_file_holds_haiku_5_5s_prices_as_read_from_the_page() -> None:
    prices = pricing.load_prices(ROOT / pricing.PRICES, today=date(2026, 12, 28))
    assert prices.date_read == date(2026, 12, 28)
    assert prices.source_url == "https://platform.claude.com/docs/en/about-claude/pricing"
    haiku = prices.for_model("claude-haiku-5-5")
    assert haiku.max_prompt_tokens == 100_000
    assert (haiku.standard.input, haiku.standard.output) == (Decimal("0.10"), Decimal("0.50"))
    assert (haiku.batch.input, haiku.batch.output) == (Decimal("0.05"), Decimal("0.25"))


def test_the_real_file_prices_the_three_claude_arms_and_the_finders_reader() -> None:
    prices = pricing.load_prices(ROOT / pricing.PRICES, today=date(2026, 12, 28))
    assert sorted(prices.models) == [
        "claude-haiku-5-5",
        "claude-opus-5-5",
        "claude-sonnet-5-5",
        "claude-sonnet-5-6",
    ]


def test_the_real_file_holds_sonnet_and_opus_as_read_on_2026_12_28() -> None:
    prices = pricing.load_prices(ROOT / pricing.PRICES, today=date(2026, 12, 28))
    sonnet, opus = prices.for_model("claude-sonnet-5-5"), prices.for_model("claude-opus-5-5")
    assert (sonnet.standard.input, sonnet.standard.output) == (Decimal("2"), Decimal("10"))
    assert (sonnet.batch.input, sonnet.batch.output) == (Decimal("1"), Decimal("5"))
    assert (opus.standard.input, opus.standard.output) == (Decimal("4"), Decimal("20"))
    assert (opus.batch.input, opus.batch.output) == (Decimal("2"), Decimal("10"))
    assert prices.for_model("claude-sonnet-5-6") == sonnet
    # No prompt-length tier: the limit is the 1M context window.
    assert sonnet.max_prompt_tokens == opus.max_prompt_tokens == 1_000_000


def test_sonnet_and_opus_are_never_refused_by_the_tier_check_below_the_context_window() -> None:
    """spend.authorize refuses a request whose padded input could pass `max_prompt_tokens`."""
    from nightingale_coxcomb.run import spend

    prices = pricing.load_prices(ROOT / pricing.PRICES, today=date(2026, 12, 28))
    for model in ("claude-sonnet-5-5", "claude-opus-5-5"):
        limit = prices.for_model(model).max_prompt_tokens
        # The largest test prompt is 2,832 tokens and the largest TREC one about 6,500: far below.
        assert spend.padded_input(500_000) < limit
        assert spend.padded_input(6_455) < limit
        assert spend.padded_input(950_000) < limit  # 997,600
        assert spend.padded_input(952_381) > limit  # the first count the tier check would refuse


# --- a good file ---------------------------------------------------------------------


def test_a_good_file_is_read_into_exact_decimals(tmp_path: Path) -> None:
    prices = pricing.load_prices(write(tmp_path, GOOD), today=TODAY)
    standard = prices.rates("m1", "standard")
    assert standard.input == Decimal("0.10") and isinstance(standard.input, Decimal)
    assert prices.rates("m1", "batch").output == Decimal("0.25")


def test_the_model_is_never_guessed(tmp_path: Path) -> None:
    prices = pricing.load_prices(write(tmp_path, GOOD), today=TODAY)
    with pytest.raises(pricing.PriceError, match="no price for 'claude-opus-5-5'"):
        prices.rates("claude-opus-5-5", "standard")
    with pytest.raises(pricing.PriceError, match="names no price"):
        prices.for_model("")


# --- staleness: the 30-day rule ------------------------------------------------------


@pytest.mark.parametrize(("age", "refused"), [(0, False), (30, False), (31, True), (400, True)])
def test_a_file_more_than_30_days_old_is_refused_and_names_the_page(
    tmp_path: Path, age: int, refused: bool
) -> None:
    text = GOOD.replace("2026-12-07", (TODAY - timedelta(days=age)).isoformat())
    path = write(tmp_path, text)
    if not refused:
        assert pricing.load_prices(path, today=TODAY).date_read == TODAY - timedelta(days=age)
        return
    with pytest.raises(pricing.PriceError) as caught:
        pricing.load_prices(path, today=TODAY)
    assert "https://example.test/pricing" in str(caught.value)
    assert f"{age} days ago" in str(caught.value)


def test_a_file_dated_after_today_is_refused(tmp_path: Path) -> None:
    text = GOOD.replace("2026-12-07", "2026-12-09")
    with pytest.raises(pricing.PriceError, match="after today"):
        pricing.load_prices(write(tmp_path, text), today=TODAY)


def test_today_is_injected_not_read_from_the_clock(tmp_path: Path) -> None:
    path = write(tmp_path, GOOD)
    assert pricing.load_prices(path, today=date(2026, 12, 7)).date_read == date(2026, 12, 7)
    with pytest.raises(pricing.PriceError, match="re-read"):
        pricing.load_prices(path, today=date(2027, 6, 1))


# --- a file that is not well formed --------------------------------------------------


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ('input = "0.10"', "input = 0.10"),  # a float
        ('input = "0.10"', 'input = "ten cents"'),
        ('input = "0.10"', 'input = "-0.10"'),
        ('input = "0.10"', 'input = "0"'),
        ('input = "0.10"', 'input = "1e-1"'),
        ('input = "0.10"', ""),  # a missing key
        ('output = "0.25"', ""),
        ("max_prompt_tokens = 100000", ""),
        ("max_prompt_tokens = 100000", "max_prompt_tokens = 0"),
        ('date_read = "2026-12-07"', ""),
        ('date_read = "2026-12-07"', 'date_read = "last week"'),
        ('source_url = "https://example.test/pricing"', ""),
        ('source_url = "https://example.test/pricing"', 'source_url = "pricing page"'),
        ('input = "0.10"', 'input = "0.10"\ncached = "0.01"'),  # an unknown key
        ('[models."m1".batch]', '[models."m1".bulk]'),
    ],
    ids=[
        "float",
        "words",
        "negative",
        "zero",
        "exponent",
        "no-input",
        "no-output",
        "no-max-prompt",
        "zero-max-prompt",
        "no-date",
        "bad-date",
        "no-source",
        "bad-source",
        "unknown-key",
        "unknown-table",
    ],
)
def test_a_file_that_is_not_well_formed_is_refused(tmp_path: Path, old: str, new: str) -> None:
    assert old in GOOD
    with pytest.raises(pricing.PriceError, match="not well formed"):
        pricing.load_prices(write(tmp_path, GOOD.replace(old, new, 1)), today=TODAY)


def test_a_file_with_no_model_is_refused(tmp_path: Path) -> None:
    text = 'source_url = "https://example.test/pricing"\ndate_read = "2026-12-07"\n'
    with pytest.raises(pricing.PriceError):
        pricing.load_prices(write(tmp_path, text), today=TODAY)


def test_a_missing_or_unparseable_file_is_refused(tmp_path: Path) -> None:
    with pytest.raises(pricing.PriceError, match="cannot read"):
        pricing.load_prices(tmp_path / "nowhere.toml", today=TODAY)
    with pytest.raises(pricing.PriceError, match="not valid TOML"):
        pricing.load_prices(write(tmp_path, "this is = = not toml"), today=TODAY)


# --- the arithmetic ------------------------------------------------------------------


def test_cost_is_exact_decimal_arithmetic(tmp_path: Path) -> None:
    rates = pricing.load_prices(write(tmp_path, GOOD), today=TODAY).rates("m1", "standard")
    assert pricing.cost(rates, 1_000_000, 0) == Decimal("0.10")
    assert pricing.cost(rates, 0, 1_000_000) == Decimal("0.50")
    assert pricing.cost(rates, 1_000_000, 100_000) == Decimal("0.15")
    assert pricing.cost(rates, 3, 7) == Decimal("0.0000038")  # no float noise


@pytest.mark.parametrize(
    ("amount", "rounded"),
    [
        ("0", "0.00"),
        ("0.0000001", "0.01"),
        ("0.01", "0.01"),
        ("0.0100001", "0.02"),
        ("0.15", "0.15"),
        ("0.1500001", "0.16"),
    ],
)
def test_a_charge_is_rounded_up_to_the_cent_never_down(amount: str, rounded: str) -> None:
    assert pricing.round_up_to_cent(Decimal(amount)) == Decimal(rounded)
