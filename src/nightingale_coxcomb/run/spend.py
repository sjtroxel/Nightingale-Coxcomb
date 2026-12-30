"""The spend checks: from "the calls are built" to "the backend may send", and the charge after.

**This is the code that guards his money, and every check fails closed** (Phase 1 IMPLEMENTATION doc §9):
when a number cannot be read, a reading is stale, or anything is unclear, the command refuses and says why.
A missing number is never defaulted to zero. This module has no ``anthropic`` import and no I/O of its own:
the environment, ``input()``, today's date and the ledger's path are passed in, so every path is testable
without a terminal.

**Before a paid call** (``refuse_key_in_environment``, then ``authorize``):

1. refuse if ``ANTHROPIC_API_KEY`` or ``ANTHROPIC_AUTH_TOKEN`` is set at all (even empty);
2. refuse a request whose padded input could pass the price file's prompt-length tier (it would be priced
   at a rate the file does not hold);
3. **the line's own check.** **Line 1's is the true worst case** (Phase 2.5 IMPLEMENTATION doc finding 7,
   ``planning/03`` §4.1: "the pilot has nothing to project from, so it is checked by its true worst case"):
   the worst case below, against **line 1's room**, the $1.25 cap less line 1's charges. **Line 2's is the
   projection** (Phase 3 IMPLEMENTATION doc §6.3, ``planning/03`` §4.1): the pilot's measured cost per call
   for the arm x the Batch's requests x 1.5, handed in by the caller, against line 2's room, its cap
   less its charges ($13.00 when the arms ran; $9.50 since 2026-12-23).
   ``authorize`` takes the line as a parameter and **refuses any other line**. (Until
   Phase 2.5 this item checked an *expected* cost, counted input plus an assumed 4,000 output tokens a reply;
   that assumption, and the function that made it, are gone: nothing else used them);
4. the **worst case**, counted input x 1.05 + 100 plus the full ``max_tokens``, for every request, against
   **three rooms**: the computed balance (the last ``balance`` reading less this project's Anthropic charges
   after it, by the ledger's order); the **workspace's** (``WORKSPACE_LIMIT`` less this project's Anthropic
   charges dated in the last 31 days); and the **organization's** (``ORGANIZATION_LIMIT`` less the last
   ``month_spend`` reading less this project's Anthropic charges after it);
5. **the fresh-reading rule**: one prompt asks for the balance and the organization's spend this month,
   typed from the Console, when either reading is more than 7 days old, the ``month_spend`` reading is from
   an earlier calendar month, either is absent, or the worst case is more than half of the computed balance
   or half of the computed organization room. It is asked at most once; the figures are then recomputed
   from the ledger and checked again;
6. print everything, then ``Type yes to spend:``. Anything but exactly ``yes`` stops it, nothing sent.

**After the run** (``record_charge``): the charge is computed from the billed ``usage`` in the saved reply
records at the price file's price, rounded **up** to the cent, and appended to the line the caller names
(line 1 for the skeleton, the pilot and the rehearsal; line 2 for the official arms), one row per command or
Batch.

**The demo's lines** (Phase 5 Part B doc §10.1): **line 5** (development) is checked by the true worst case,
as line 1 is. **Line 6** (the Sonnet rehearsal and build) is checked by the worst case for a rehearsal
(``projected`` None) and by the caller's projection for a build. **Line 8** (the trial finder's plain words,
Phase 6.5 IMPLEMENTATION doc §9.6) is checked as line 6 is. **Line 9** (a family's own situation, Phase 6.6
IMPLEMENTATION doc §10.3) is checked by the true worst case, as line 5 is. The three money checks are the
worst case on every line. The demo's replies are not ``ReplyRecord``s, so ``charge_of`` and
``record_amount`` hold the charge's arithmetic and ledger rules for both.
"""

from __future__ import annotations

import math
import re
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any

from nightingale_coxcomb import ledger
from nightingale_coxcomb.run import prices as pricing
from nightingale_coxcomb.run.records import ReplyRecord

# The two monthly limits. Each is the figure set in the Anthropic Console, and **raising one is a dated edit
# to its constant, never a flag** (IMPLEMENTATION doc §9, item 5a): the balance ceiling, not these limits,
# keeps the $30 a hard stop.
#
# The workspace `nightingale-coxcomb` holds this project's key only. Its monthly limit is $19, not $19.78,
# because the Console takes whole dollars (planning/03 §4.1, patched 2026-12-05, Phase 0 step 10).
WORKSPACE_LIMIT = Decimal("19")
# The organization's monthly limit, $20, which takes in his other projects (planning/03 §4.1, patched
# 2026-12-05 for the figure and 2026-12-06 for its use as a third check, Phase 3 scope doc decision 3; how
# it is read, patched 2026-12-07, Phase 1 step 7).
ORGANIZATION_LIMIT = Decimal("20")

PROVIDER = "anthropic"
LINE = "1"  # the skeleton, the pilot and the Phase 3 rehearsal (planning/03 §4)
OFFICIAL_LINE = "2"  # the official Claude arms and the extra Haiku runs (planning/03 §4)
LINES = (LINE, OFFICIAL_LINE)  # the benchmark's lines
DEMO_DEV_LINE = "5"  # demo prompt development (planning/03 §4)
DEMO_BUILD_LINE = "6"  # the demo's Sonnet rehearsal and build (planning/03 §4)
FINDER_LINE = "8"  # the trial finder's plain words, development to build (planning/03 §4)
SITUATION_LINE = "9"  # a family's own situation, build and test (planning/03 §4)
DEMO_LINES = (DEMO_DEV_LINE, DEMO_BUILD_LINE, FINDER_LINE, SITUATION_LINE)
# These hold both kinds of run: tried first by the worst case, then built by what the trial run cost.
EITHER_CHECK_LINES = (DEMO_BUILD_LINE, FINDER_LINE)
CHECKED_LINES = (*LINES, *DEMO_LINES)  # every line this module checks and charges
PROJECTION_HEADROOM = Decimal("1.5")  # planning/03 §4.1: the pilot's cost per call x calls x 1.5
INPUT_MARGIN = Decimal("1.05")  # the count is an estimate: the worst case pads it by 5 %...
INPUT_PAD = 100  # ...and by 100 tokens (§9 item 5)
READING_MAX_AGE_DAYS = 7
# Not the calendar month: when the Console's month starts is unverified (§9 item 5a).
WORKSPACE_WINDOW_DAYS = 31
KEY_VARIABLES = ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")
YES = "yes"
MAX_TRIES = 3  # how many times a typed amount is asked for
CONSOLE_SOURCE_BALANCE = "Console dashboard, organization credits"
CONSOLE_SOURCE_MONTH = "Console dashboard, organization usage this month"
CHARGE_SOURCE = "runner, billed usage"

_TYPED_AMOUNT = re.compile(r"[0-9]+(\.[0-9]{1,2})?")


class SpendRefused(Exception):
    """A spend check refused. Nothing was sent. The message says which check, by how much, and the fix."""


class Declined(SpendRefused):
    """Everything passed, and he did not type exactly ``yes``. Nothing was sent."""


class UnreadableUsage(Exception):
    """A saved reply's billed ``usage`` cannot be read. Raised **after** the readable ones were charged."""


class ChargeNotRecorded(Exception):
    """Replies were sent and billed, and their charge could not be written to the ledger.

    Never "nothing was sent": the message carries the amount and the exact row to add by hand. Added
    2026-12-07 (Opus's review of step 7): a ledger row dated after today let every check pass, the
    replies go out, and then the append refuse, under a message that said nothing was sent.
    """


@dataclass(frozen=True)
class Counted:
    """One request that will be sent: its counted input tokens (free endpoint) and its full ``max_tokens``."""

    request_id: str
    input_tokens: int
    max_tokens: int


@dataclass(frozen=True)
class Figures:
    """Everything ``authorize`` printed and checked, for a test (or a later phase) to read."""

    requests: int
    mode: pricing.Mode
    model: str
    line: str
    worst: Decimal
    projected: (
        Decimal | None
    )  # line 2's or a build's projection; None where the worst case is checked
    line_room: Decimal
    balance: Decimal | None
    workspace_room: Decimal
    organization_room: Decimal | None
    asked_for_readings: bool


# --- the environment -----------------------------------------------------------------


def refuse_key_in_environment(environ: Mapping[str, str]) -> None:
    """Item 1: ``SpendRefused`` if either key variable is set at all. An empty value counts; a value is
    never printed.
    """
    found = [name for name in KEY_VARIABLES if name in environ]
    if found:
        raise SpendRefused(
            f"{' and '.join(found)} is set in this terminal's environment. The key is never exported "
            "(Phase 1 scope decision 2), so something is wrong; run `unset "
            f"{' '.join(found)}` and start again. Nothing was sent"
        )


# --- the ledger's figures --------------------------------------------------------------


def refuse_rows_after_today(rows: Sequence[ledger.Row], today: date) -> None:
    """``SpendRefused`` if any ledger row is dated after today.

    The charge is appended dated today, and the ledger refuses a row dated before its last one; so a
    future-dated row (a typo, or a wrong clock) would let a paid command send and then fail to record what
    it cost. It is refused before the key is asked for, while nothing has been sent.
    """
    later = [(number, row) for number, row in enumerate(rows, start=1) if row.date > today]
    if later:
        number, row = later[0]
        raise SpendRefused(
            f"the ledger's row {number} is dated {row.date}, after today ({today}), so this command's "
            "charge could not be added after it. Fix that row's date (or the clock), then run again. "
            "Nothing was sent"
        )


def _is_project_anthropic_charge(row: ledger.Row) -> bool:
    return row.kind == "charge" and row.provider == PROVIDER


def line_room(rows: Sequence[ledger.Row], line: str = LINE) -> Decimal:
    """A line's room: its cap less that line's charges, whoever the provider."""
    return ledger.CAPS[line] - ledger.summarize(rows).by_line[line]


def projection(cost_per_call: Decimal, requests: int) -> Decimal:
    """Line 2's projection (``planning/03`` §4.1): the pilot's measured cost per call x requests x 1.5."""
    if requests < 1:
        raise ValueError("a projection needs at least one request")
    if cost_per_call <= 0:
        raise SpendRefused(
            f"the pilot's cost per call {cost_per_call} is not positive: the projection cannot be made. "
            "Nothing was sent"
        )
    return cost_per_call * requests * PROJECTION_HEADROOM


def _last_index(rows: Sequence[ledger.Row], kind: str) -> int | None:
    for index in range(len(rows) - 1, -1, -1):
        if rows[index].kind == kind and rows[index].provider == PROVIDER:
            return index
    return None


def _charged_after(rows: Sequence[ledger.Row], index: int) -> Decimal:
    """This project's Anthropic charges **after** row ``index`` in the ledger's order, not by date."""
    return sum(
        (row.amount for row in rows[index + 1 :] if _is_project_anthropic_charge(row)), Decimal(0)
    )


def balance_reading(
    rows: Sequence[ledger.Row],
) -> tuple[ledger.Row | None, Decimal | None, Decimal]:
    """(the last balance row, the computed balance, the charges since). The balance is None if no reading."""
    index = _last_index(rows, "balance")
    if index is None:
        return None, None, Decimal(0)
    since = _charged_after(rows, index)
    return rows[index], rows[index].amount - since, since


def _month(day: date) -> tuple[int, int]:
    return (day.year, day.month)


def organization_reading(
    rows: Sequence[ledger.Row], today: date
) -> tuple[ledger.Row | None, Decimal | None, Decimal]:
    """(the last month_spend row, the organization's room, the charges since).

    The room is None when there is no reading, **or when the reading is from an earlier calendar month**:
    last month's spend says nothing about this month's room, so it is never used.
    """
    index = _last_index(rows, "month_spend")
    if index is None:
        return None, None, Decimal(0)
    row = rows[index]
    since = _charged_after(rows, index)
    if _month(row.date) < _month(today):
        return row, None, since
    return row, ORGANIZATION_LIMIT - row.amount - since, since


def workspace_room(rows: Sequence[ledger.Row], today: date) -> tuple[Decimal, Decimal]:
    """(the workspace's room, the charges counted).

    The limit less this project's Anthropic charges dated in the last 31 days. A charge dated exactly 31
    days ago counts and one dated 32 days ago does not; a charge dated after today counts too (the rule
    only ever errs toward less room).
    """
    oldest = today - timedelta(days=WORKSPACE_WINDOW_DAYS)
    counted = sum(
        (row.amount for row in rows if _is_project_anthropic_charge(row) and row.date >= oldest),
        Decimal(0),
    )
    return WORKSPACE_LIMIT - counted, counted


# --- the arithmetic --------------------------------------------------------------------


def padded_input(input_tokens: int) -> int:
    """The worst case's input tokens for one request: the count x 1.05, rounded up, plus 100."""
    return math.ceil(Decimal(input_tokens) * INPUT_MARGIN) + INPUT_PAD


def worst_case(counted: Sequence[Counted], rates: pricing.Rates) -> Decimal:
    return sum(
        (pricing.cost(rates, padded_input(c.input_tokens), c.max_tokens) for c in counted),
        Decimal(0),
    )


# --- the fresh-reading rule --------------------------------------------------------------


def reading_reasons(rows: Sequence[ledger.Row], today: date, worst: Decimal) -> list[str]:
    """Why a fresh reading is due (empty if none is). Each reason is printed."""
    reasons: list[str] = []
    balance_row, balance, _ = balance_reading(rows)
    month_row, organization_room, _ = organization_reading(rows, today)
    for name, row in (("balance", balance_row), ("month_spend", month_row)):
        if row is None:
            reasons.append(f"the ledger has no {name} reading")
            continue
        age = (today - row.date).days
        if age > READING_MAX_AGE_DAYS:
            reasons.append(
                f"the last {name} reading is {age} days old (the limit is {READING_MAX_AGE_DAYS})"
            )
    if month_row is not None and _month(month_row.date) < _month(today):
        reasons.append(
            f"the last month_spend reading ({month_row.date}) is from an earlier calendar month"
        )
    if balance is not None and worst * 2 > balance:
        reasons.append(
            f"the worst case ${worst:.4f} is more than half of the computed balance ${balance:.4f}"
        )
    if organization_room is not None and worst * 2 > organization_room:
        reasons.append(
            f"the worst case ${worst:.4f} is more than half of the organization's room "
            f"${organization_room:.4f}"
        )
    return reasons


def _ask(ask: Callable[[str], str], prompt: str) -> str:
    try:
        return ask(prompt)
    except EOFError:
        raise SpendRefused("there is no terminal to type at: nothing was sent") from None


def _ask_amount(ask: Callable[[str], str], say: Callable[[str], None], prompt: str) -> Decimal:
    """A dollar amount typed at a prompt: digits, optionally a point and one or two more. Asked 3 times."""
    for _ in range(MAX_TRIES):
        typed = _ask(ask, prompt).strip().removeprefix("$")
        if _TYPED_AMOUNT.fullmatch(typed):
            return Decimal(typed)
        say(f"  {typed!r} is not an amount such as 10.85; type digits, and a point for cents")
    raise SpendRefused(f"no usable amount was typed in {MAX_TRIES} tries: nothing was sent")


def _take_readings(
    *,
    ledger_path: Path,
    today: date,
    ask: Callable[[str], str],
    say: Callable[[str], None],
    reasons: Sequence[str],
    label: str,
) -> None:
    """One prompt for both numbers; both rows are appended only once both are typed."""
    say("A fresh Console reading is needed, because:")
    for reason in reasons:
        say(f"  - {reason}")
    say("Open the Console's billing page and type both figures, in dollars.")
    balance = _ask_amount(ask, say, "Prepaid credit balance now: $")
    month = _ask_amount(ask, say, "The organization's spend so far this month: $")
    note = f"typed at the runner's prompt before {label}"
    ledger.append_reading(
        ledger_path,
        kind="balance",
        day=today,
        provider=PROVIDER,
        amount=balance,
        source=CONSOLE_SOURCE_BALANCE,
        note=note,
    )
    ledger.append_reading(
        ledger_path,
        kind="month_spend",
        day=today,
        provider=PROVIDER,
        amount=month,
        source=CONSOLE_SOURCE_MONTH,
        note=note,
    )


# --- the authorization -----------------------------------------------------------------


def _usd(amount: Decimal) -> str:
    return f"${amount:,.4f}"


def authorize(
    *,
    counted: Sequence[Counted],
    model: str,
    mode: pricing.Mode,
    prices: pricing.PriceFile,
    ledger_path: Path,
    today: date,
    ask: Callable[[str], str],
    say: Callable[[str], None],
    label: str,
    line: str,
    projected: Decimal | None = None,
) -> Figures:
    """Items 3-6: refuse, or print everything and wait for the typed ``yes``. Returns what it checked.

    ``line`` is the ledger line the spend belongs to: **line 1** is checked by the worst case against its room
    (``projected`` must be None); **line 2** by ``projected`` (``projection(...)``) against its room, and
    ``projected`` is required. Any other line, or a mismatched ``projected``, is ``SpendRefused`` before
    anything is read. The three money checks (balance, workspace, organization) are the worst case on
    every line.

    Raises ``SpendRefused`` (a check failed: it says which, by how much, and the fix), ``Declined``
    (anything but exactly ``yes``), ``ledger.LedgerError`` (the ledger cannot be read or appended to) or
    ``pricing.PriceError`` (no price for the model). **Nothing is sent by this function in any case**: it
    only reads the ledger, and appends the two reading rows if a fresh reading was due and typed.
    """
    if line not in CHECKED_LINES:
        raise SpendRefused(
            f"line {line!r} is refused: only lines {' and '.join(LINES)} are checked here, and lines "
            f"{', '.join(DEMO_LINES)} for the demo. Nothing was sent"
        )
    if line not in EITHER_CHECK_LINES and (line == OFFICIAL_LINE) != (projected is not None):
        raise SpendRefused(
            f"line {line}'s check needs {'a' if line == OFFICIAL_LINE else 'no'} projection: "
            "this is a bug in the caller. Nothing was sent"
        )
    if not counted:
        raise ValueError("no requests: the caller says 'nothing to send' and spends nothing")
    model_prices = prices.for_model(model)
    rates = prices.rates(model, mode)
    longest = model_prices.max_prompt_tokens
    too_long = [c.request_id for c in counted if padded_input(c.input_tokens) > longest]
    if too_long:
        raise SpendRefused(
            f"{len(too_long)} request(s), the first {too_long[0]}, could pass {longest:,} input tokens, "
            "where this model's price changes and the price file holds only the lower tier. "
            "Nothing was sent"
        )
    worst = worst_case(counted, rates)

    rows = ledger.read_rows(ledger_path)
    refuse_rows_after_today(rows, today)  # the callers check this before the key prompt too
    asked = False
    reasons = reading_reasons(rows, today, worst)
    if reasons:
        _take_readings(
            ledger_path=ledger_path, today=today, ask=ask, say=say, reasons=reasons, label=label
        )
        asked = True
        rows = ledger.read_rows(
            ledger_path
        )  # recomputed from the ledger, never from what was typed

    room_line = line_room(rows, line)
    balance_row, balance, balance_since = balance_reading(rows)
    month_row, organization_room, organization_since = organization_reading(rows, today)
    room_workspace, workspace_charges = workspace_room(rows, today)
    figures = Figures(
        requests=len(counted),
        mode=mode,
        model=model,
        line=line,
        worst=worst,
        projected=projected,
        line_room=room_line,
        balance=balance,
        workspace_room=room_workspace,
        organization_room=organization_room,
        asked_for_readings=asked,
    )

    api = "the Batch API (half price)" if mode == "batch" else "the standard API"
    say("")
    say(f"Requests: {len(counted)} to {model}, by {api}")
    say(
        f"Prices: ${rates.input} in, ${rates.output} out, per million tokens; the file was read "
        f"{prices.date_read} from {prices.source_url}"
    )
    if projected is None:
        say(
            f"Line {line}'s check is the true worst case: it assumes nothing about a reply's length, every "
            "reply runs to its full max_tokens (planning/03 §4.1)."
        )
    else:
        if line in EITHER_CHECK_LINES:
            say(
                f"Line {line}'s check is the projection (planning/03 §4.1): the rehearsal's measured cost x "
                f"this build's size x {PROJECTION_HEADROOM}. The worst case governs the three money checks."
            )
        else:
            say(
                f"Line {line}'s check is the projection (planning/03 §4.1): the pilot's cost per call x "
                f"{len(counted)} requests x {PROJECTION_HEADROOM}. The worst case governs the three money "
                "checks."
            )
        say(f"Projection     {_usd(projected)}")
    say(
        f"Worst case     {_usd(worst)}   (counted input x 1.05 + 100, plus max_tokens, per request)"
    )
    say(
        f"Line {line}'s room {_usd(room_line)}   (the cap {_usd(ledger.CAPS[line])} less line {line}'s charges)"
    )
    if balance is not None and balance_row is not None:
        since = f"(reading of {balance_row.date} less {_usd(balance_since)} charged since)"
        say(f"  computed balance          {_usd(balance)}  {since}")
    else:
        say("  computed balance          NONE: no balance reading")
    say(
        f"  workspace's room          {_usd(room_workspace)}  (limit {_usd(WORKSPACE_LIMIT)} less "
        f"{_usd(workspace_charges)} charged in the last {WORKSPACE_WINDOW_DAYS} days)"
    )
    if organization_room is not None and month_row is not None:
        say(
            f"  organization's room       {_usd(organization_room)}  (limit {_usd(ORGANIZATION_LIMIT)} "
            f"less {_usd(month_row.amount)} read {month_row.date}, less "
            f"{_usd(organization_since)} charged since)"
        )
    else:
        say("  organization's room       NONE: no usable month_spend reading")

    failures: list[str] = []
    line_figure, line_name = (
        (worst, "worst case") if projected is None else (projected, "projection")
    )
    if line_figure > room_line:
        failures.append(
            f"the {line_name} {_usd(line_figure)} is over line {line}'s room {_usd(room_line)} by "
            f"{_usd(line_figure - room_line)} (the cap is {_usd(ledger.CAPS[line])}, less line {line}'s "
            "charges)"
        )
    if balance is None:
        failures.append("the balance cannot be computed: the ledger has no balance reading")
    elif worst > balance:
        failures.append(
            f"the worst case {_usd(worst)} is over the computed balance {_usd(balance)} by "
            f"{_usd(worst - balance)}"
        )
    if worst > room_workspace:
        failures.append(
            f"the worst case {_usd(worst)} is over the workspace's room {_usd(room_workspace)} by "
            f"{_usd(worst - room_workspace)}. The fix is to raise the workspace's monthly limit in the "
            f"Console, then a dated edit to WORKSPACE_LIMIT in run/spend.py (now {_usd(WORKSPACE_LIMIT)})"
        )
    if organization_room is None:
        failures.append(
            "the organization's room cannot be computed: the ledger has no usable month_spend reading"
        )
    elif worst > organization_room:
        failures.append(
            f"the worst case {_usd(worst)} is over the organization's room {_usd(organization_room)} by "
            f"{_usd(worst - organization_room)}. The fix is to raise the organization's monthly limit in "
            f"the Console, then a dated edit to ORGANIZATION_LIMIT in run/spend.py "
            f"(now {_usd(ORGANIZATION_LIMIT)})"
        )
    if failures:
        raise SpendRefused("REFUSED, nothing was sent: " + "; ".join(failures))

    answer = _ask(ask, "Type yes to spend: ")
    if answer != YES:
        raise Declined(f"stopped: {answer!r} is not exactly {YES!r}. Nothing was sent")
    return figures


# --- the charge ------------------------------------------------------------------------


@dataclass(frozen=True)
class Charge:
    """What a set of saved replies cost, rounded up to the cent. ``unreadable`` are request IDs, with why."""

    amount: Decimal
    replies: int  # readable replies that were billed
    input_tokens: int
    output_tokens: int
    unreadable: tuple[str, ...]


def _count(usage: Mapping[str, Any], key: str, *, required: bool) -> int:
    value = usage.get(key)
    if value is None and not required:
        return 0  # a cache field is null when no caching was asked for
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"usage.{key} is {value!r}, not a whole number of tokens")
    return value


def billed_tokens(record: ReplyRecord) -> tuple[int, int]:
    """(input tokens, output tokens) billed for one saved reply, from its own ``usage``.

    ``ValueError`` if ``usage`` cannot be read: ``input_tokens`` and ``output_tokens`` must be present
    whole numbers. Input is ``input_tokens`` plus both cache fields, all at the full input price (we never
    ask for caching, so the two should be 0; pricing them in over-counts rather than under-counts).
    """
    reply = record.reply
    if reply is None:
        raise ValueError("a 'no reply' record has no usage")
    return usage_tokens(reply.get("usage"))


def usage_tokens(usage: Any) -> tuple[int, int]:
    """(input tokens, output tokens) from a reply's ``usage`` object; ``ValueError`` if unreadable."""
    if not isinstance(usage, Mapping):
        raise ValueError(f"the reply has no usage object (found {usage!r})")
    billed_in = (
        _count(usage, "input_tokens", required=True)
        + _count(usage, "cache_creation_input_tokens", required=False)
        + _count(usage, "cache_read_input_tokens", required=False)
    )
    return billed_in, _count(usage, "output_tokens", required=True)


def usage_cost(usage: Any, model: str, rates: pricing.Rates) -> Decimal:
    """What one reply cost, exact, with cached input at its own prices.

    Without caching this is ``pricing.cost`` over ``usage_tokens``. Written input whose lifetime the reply
    does not say is priced as the dearer, one-hour kind, so a charge can only over-count.
    """
    _, billed_out = usage_tokens(usage)
    written = _count(usage, "cache_creation_input_tokens", required=False)
    split = usage.get("cache_creation")
    five = (
        _count(split, "ephemeral_5m_input_tokens", required=False)
        if isinstance(split, Mapping)
        else 0
    )
    if five > written:
        raise ValueError(f"usage says {five:,} tokens were cached of {written:,} written")
    billed_in = pricing.CachedInput(
        plain=_count(usage, "input_tokens", required=True),
        write_5m=five,
        write_1h=written - five,
        read=_count(usage, "cache_read_input_tokens", required=False),
    )
    return pricing.cost(rates, billed_in.at_input_price(model), billed_out)


@dataclass(frozen=True)
class Billed:
    """One billed reply as the charge needs it: its ID, the model asked, the price mode and its ``usage``."""

    request_id: str
    model: str
    mode: pricing.Mode
    usage: Any


def charge_of(billed: Iterable[Billed], prices: pricing.PriceFile) -> Charge:
    """The charge for these billed replies. A reply whose usage cannot be read, or whose input passes the
    price file's prompt-length tier (so the price on file is not the one it was billed at), is listed in
    ``unreadable`` and left out of the amount. The amount is the exact total, rounded **up** to the cent once.
    """
    total = Decimal(0)
    replies = tokens_in = tokens_out = 0
    unreadable: list[str] = []
    for item in sorted(billed, key=lambda b: b.request_id):
        try:
            billed_in, billed_out = usage_tokens(item.usage)
            tier = prices.for_model(item.model).max_prompt_tokens
            if billed_in > tier:
                raise ValueError(
                    f"{billed_in:,} input tokens passes the price file's {tier:,} tier"
                )
            total += usage_cost(item.usage, item.model, prices.rates(item.model, item.mode))
        except (ValueError, pricing.PriceError) as error:
            unreadable.append(f"{item.request_id} ({error})")
            continue
        replies += 1
        tokens_in += billed_in
        tokens_out += billed_out
    return Charge(
        pricing.round_up_to_cent(total), replies, tokens_in, tokens_out, tuple(unreadable)
    )


def charge_for(records: Iterable[ReplyRecord], prices: pricing.PriceFile) -> Charge:
    """The charge for these saved replies. A "no reply" record costs nothing (an error is not billed)."""
    billed: list[Billed] = []
    for record in records:
        if record.outcome == "no reply":
            continue
        provenance = record.provenance
        if provenance.backend == "ollama":
            raise ValueError(
                f"{record.request_id}: a local reply costs nothing and is never charged"
            )
        mode: pricing.Mode = "batch" if provenance.backend == "anthropic-batch" else "standard"
        reply = record.reply
        usage = None if reply is None else reply.get("usage")
        billed.append(Billed(record.request_id, provenance.requested_model, mode, usage))
    return charge_of(billed, prices)


def _names_batch(note: str, batch_id: str) -> bool:
    return re.search(rf"(?<![A-Za-z0-9_]){re.escape(batch_id)}(?![A-Za-z0-9_])", note) is not None


def batch_already_charged(rows: Sequence[ledger.Row], batch_id: str) -> bool:
    """True if a **charge** row's note names this Batch's ID: a re-collect never charges twice."""
    return any(row.kind == "charge" and _names_batch(row.note, batch_id) for row in rows)


def _plural(count: int) -> str:
    return "reply" if count == 1 else "replies"


def record_charge(
    *,
    ledger_path: Path,
    today: date,
    records: Iterable[ReplyRecord],
    prices: pricing.PriceFile,
    run_id: str,
    batch_id: str | None = None,
    line: str = LINE,
) -> ledger.Row | None:
    """Item 7: append this command's charge to ``line`` (line 1 unless named), one row. Returns the row, or
    None if none was added. See ``record_amount``.
    """
    return record_amount(
        ledger_path=ledger_path,
        today=today,
        charge=charge_for(records, prices),
        run_id=run_id,
        batch_id=batch_id,
        line=line,
    )


def record_amount(
    *,
    ledger_path: Path,
    today: date,
    charge: Charge,
    run_id: str,
    batch_id: str | None = None,
    line: str,
    collect_command: str = "batch-collect",
) -> ledger.Row | None:
    """Append a computed charge to ``line``, one row. Returns the row, or None if none was added.

    No row is added when no readable reply was billed (nothing to charge), or, for a Batch, when the ledger
    already holds a charge whose note names ``batch_id``. **The readable replies are charged first; then, if
    any reply's usage could not be read, ``UnreadableUsage`` names each request ID.** It is raised on a
    re-collect too, because the unreadable reply is still unreadable. If the ledger cannot be read or
    appended to while billed replies are waiting to be charged, ``ChargeNotRecorded`` carries the amount
    and the row to add by hand.
    """
    if line not in CHECKED_LINES:
        raise ValueError(
            f"line {line!r}: only lines {' and '.join(LINES)} are charged here, and lines "
            f"{', '.join(DEMO_LINES)} for the demo"
        )
    row: ledger.Row | None = None
    note = (
        f"run {run_id}; {charge.replies} billed {_plural(charge.replies)}, "
        f"{charge.input_tokens} input and {charge.output_tokens} output tokens"
    )
    if batch_id is not None:
        note += f"; batch {batch_id}"
    try:
        rows = ledger.read_rows(ledger_path)
        if batch_id is not None and batch_already_charged(rows, batch_id):
            pass  # this Batch was charged by an earlier collect
        elif charge.replies:
            row = ledger.append_charge(
                ledger_path,
                day=today,
                provider=PROVIDER,
                line=line,
                amount=charge.amount,
                source=CHARGE_SOURCE,
                note=note,
            )
    except (ledger.LedgerError, OSError) as error:
        if not charge.replies:
            raise  # nothing was billed, so nothing is lost: the plain ledger error is the truth
        hand_row = ledger.format_row(
            (
                today.isoformat(),
                "charge",
                PROVIDER,
                line,
                f"{charge.amount:.2f}",
                CHARGE_SOURCE,
                note,
            )
        ).rstrip("\n")
        again = (
            f" Or fix the ledger and run {collect_command} again: it charges a Batch the ledger does not "
            "name, and this row names it, so doing both never charges twice."
            if batch_id is not None
            else " Running the command again will NOT add it: those replies are now saved."
        )
        unread = f" Also unreadable: {'; '.join(charge.unreadable)}." if charge.unreadable else ""
        raise ChargeNotRecorded(
            f"{charge.replies} {_plural(charge.replies)} were sent and billed, and their charge, "
            f"${charge.amount}, could NOT be added to {ledger_path}: {error}. Add this row by hand, "
            f"at the end:\n{hand_row}\n{again.strip()}{unread}"
        ) from error
    if charge.unreadable:
        done = (
            f"Charged for the readable ones: {charge.replies} {_plural(charge.replies)}, ${charge.amount}. "
            if row is not None
            else "Nothing else was charged. "
        )
        raise UnreadableUsage(
            f"the billed usage of {len(charge.unreadable)} saved {_plural(len(charge.unreadable))} "
            f"cannot be read: {'; '.join(charge.unreadable)}. {done}"
            "Read the cost from the Console and add the missing charge to the ledger by hand"
        )
    return row
