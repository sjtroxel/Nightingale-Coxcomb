"""The price file, read into a frozen model, and the arithmetic that uses it.

``benchmark/prices.toml`` holds each model's standard and Batch price, input and output, in USD per million
tokens, with the page it was read from and the date. **It fails closed** (Phase 1 IMPLEMENTATION doc §9):

- a missing key, an unknown key, or a price that is not a positive decimal written as a string is an error;
- a model the file does not name is an error (``PriceError``), never a default;
- **a file whose ``date_read`` is more than 30 days before today is refused**, naming the page to re-read; so
  is one dated in the future (a typo, or a clock that is wrong).

Today is passed in, so a test never reads the clock. Amounts are ``Decimal``, never ``float``. A charge is
rounded
**up** to the cent (``round_up_to_cent``), so it can only over-count.
"""

from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_CEILING, Decimal
from pathlib import Path
from typing import Any, Literal, Self

from pydantic import BaseModel, ConfigDict, ValidationError, field_validator, model_validator

PRICES = Path("benchmark/prices.toml")
MAX_AGE_DAYS = 30
PER_MILLION = Decimal(1_000_000)
CENT = Decimal("0.01")

Mode = Literal["standard", "batch"]

# What cached input costs, as a multiple of the input price, read 2026-12-23 from
# https://platform.claude.com/docs/en/build-with-claude/prompt-caching ("Pricing"). They stack with the Batch
# price. Only the demo's build asks for caching (Phase 5 Part B doc §10.5).
CACHE_WRITE_5M = Decimal("1.25")
CACHE_WRITE_1H = Decimal("2")
CACHE_READ = Decimal("0.1")
# Sonnet 5.6's was read from the pricing page on 2026-12-28.
CACHE_READ_BY_MODEL = {
    "claude-sonnet-5-5": Decimal("0.05"),
    "claude-sonnet-5-6": Decimal("0.05"),
    "claude-opus-5-5": Decimal("0.05"),
}

_PRICE = re.compile(r"[0-9]+(\.[0-9]+)?")


class PriceError(Exception):
    """The price file cannot be trusted, or does not price what was asked. Nothing is spent."""


class _Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class Rates(_Frozen):
    """USD per million tokens, as exact decimals."""

    input: Decimal
    output: Decimal

    @field_validator("input", "output", mode="before")
    @classmethod
    def _a_plain_decimal_string(cls, value: Any) -> Decimal:
        if not isinstance(value, str) or not _PRICE.fullmatch(value):
            raise ValueError(
                f'a price is a plain decimal written as a string, such as "0.10": {value!r}'
            )
        price = Decimal(value)
        if price <= 0:
            raise ValueError(f"a price must be above zero: {value!r}")
        return price


class ModelPrices(_Frozen):
    max_prompt_tokens: int  # the prices below hold for prompts up to this long (Haiku 5.5: 100,000)
    standard: Rates
    batch: Rates

    @model_validator(mode="after")
    def _positive(self) -> Self:
        if self.max_prompt_tokens <= 0:
            raise ValueError("max_prompt_tokens must be positive")
        return self


class PriceFile(_Frozen):
    source_url: str
    date_read: date
    models: dict[str, ModelPrices]

    @model_validator(mode="after")
    def _has_a_source_and_a_model(self) -> Self:
        if not self.source_url.startswith("https://"):
            raise ValueError(
                f"source_url must be the https page the prices were read from: {self.source_url!r}"
            )
        if not self.models:
            raise ValueError("the price file names no model")
        return self

    def for_model(self, model: str) -> ModelPrices:
        """The model's prices. ``PriceError`` if the file does not name it: a price is never guessed."""
        try:
            return self.models[model]
        except KeyError:
            raise PriceError(
                f"the price file names no price for {model!r} (it names {sorted(self.models)}): add it "
                f"from {self.source_url}, with the date read"
            ) from None

    def rates(self, model: str, mode: Mode) -> Rates:
        prices = self.for_model(model)
        return prices.batch if mode == "batch" else prices.standard


def load_prices(path: Path = PRICES, *, today: date) -> PriceFile:
    """Read the price file, or raise ``PriceError``. Refuses a file read more than 30 days before
    ``today``."""
    try:
        raw = tomllib.loads(path.read_text(encoding="utf-8"))
    except OSError as error:
        raise PriceError(f"cannot read the price file {path}: {error}") from error
    except tomllib.TOMLDecodeError as error:
        raise PriceError(f"the price file {path} is not valid TOML: {error}") from error
    try:
        prices = PriceFile.model_validate(raw)
    except ValidationError as error:
        raise PriceError(f"the price file {path} is not well formed: {error}") from error
    age = (today - prices.date_read).days
    if age < 0:
        raise PriceError(
            f"the price file {path} says it was read on {prices.date_read}, which is after today "
            f"({today}): fix the date, or the clock"
        )
    if age > MAX_AGE_DAYS:
        raise PriceError(
            f"the price file {path} was read on {prices.date_read}, {age} days ago (the limit is "
            f"{MAX_AGE_DAYS}): re-read {prices.source_url}, update the prices and the date, then run again. "
            "Nothing was sent"
        )
    return prices


def cost(rates: Rates, input_tokens: int | Decimal, output_tokens: int | Decimal) -> Decimal:
    """USD for these token counts at these rates, exact (not rounded)."""
    return (
        Decimal(input_tokens) * rates.input + Decimal(output_tokens) * rates.output
    ) / PER_MILLION


@dataclass(frozen=True)
class CachedInput:
    """One reply's input, split by what it was billed at."""

    plain: int
    write_5m: int
    write_1h: int
    read: int

    def at_input_price(self, model: str) -> Decimal:
        """The same money as this many plain input tokens."""
        return (
            Decimal(self.plain)
            + self.write_5m * CACHE_WRITE_5M
            + self.write_1h * CACHE_WRITE_1H
            + self.read * CACHE_READ_BY_MODEL.get(model, CACHE_READ)
        )


def round_up_to_cent(amount: Decimal) -> Decimal:
    """Round up to the cent: a charge may be a fraction of a cent too high, never too low."""
    return amount.quantize(CENT, rounding=ROUND_CEILING)
