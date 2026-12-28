"""The spend checks and the charge (IMPLEMENTATION doc §9, items 1-7 and 5a), all against fakes.

No test sends a request, asks for a key or touches the real ledger: every ledger here is written (or copied)
into ``tmp_path``, and ``input()`` is a list of canned answers. Every refusal is checked to have refused
**before** the typed ``yes`` was asked for.
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest

from nightingale_coxcomb import ledger
from nightingale_coxcomb.instrument.request_builder import MatchingCall
from nightingale_coxcomb.run import prices as pricing
from nightingale_coxcomb.run import spend
from nightingale_coxcomb.run.records import ReplyRecord
from tests import caps, old_prices
from tests.runs import a_call, anthropic_message, provenance, reply_record

ROOT = Path(__file__).resolve().parents[1]
HEADER = "date,kind,provider,line,amount_usd,source,note"
TODAY = date(2026, 12, 8)
# The real price file was read 2026-12-10 (Phase 2.5), after this module's TODAY: loaded as of its own day.
PRICES = pricing.load_prices(old_prices.PATH, today=date(2026, 12, 10))
MODEL = "claude-haiku-5-5"
YES_PROMPT = "Type yes to spend: "
BALANCE_PROMPT = "Prepaid credit balance now: $"
MONTH_PROMPT = "The organization's spend so far this month: $"

OPENROUTER = "2026-12-02,charge,openrouter,0,0.97,OpenRouter activity,08 review"
BALANCE = "2026-12-05,balance,anthropic,,10.85,Console,start"
MONTH = "2026-12-07,month_spend,anthropic,,5.00,Console,read"
ROOMY = (OPENROUTER, BALANCE, MONTH)

# One request: 1,000 counted input tokens and the settings' max_tokens of 8,000.
ONE = [spend.Counted("r1", 1000, 8000)]
# Its worst case at the standard price: ((1000 x 1.05 + 100) x 0.10 + 8000 x 0.50) / 1e6.
ONE_WORST = Decimal("0.004115")


CLOSED_CAPS = dict(ledger.CAPS)  # the real ones, read before the fixture below replaces them


@pytest.fixture(autouse=True)
def the_caps_these_phases_had(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ledger, "CAPS", caps.WHILE_OPEN)


def write_ledger(tmp_path: Path, *rows: str) -> Path:
    path = tmp_path / "ledger.csv"
    path.write_text("\n".join([HEADER, *rows]) + "\n", encoding="utf-8")
    return path


@dataclass
class Run:
    """What an ``authorize`` call did: the prompts it showed, the lines it said, and the ledger it read."""

    path: Path
    asked: list[str] = field(default_factory=list)
    said: list[str] = field(default_factory=list)
    figures: spend.Figures | None = None

    def rows(self) -> list[ledger.Row]:
        return ledger.read_rows(self.path)

    @property
    def screen(self) -> str:
        return "\n".join(self.said)


def authorize(
    tmp_path: Path,
    rows: Sequence[str] = ROOMY,
    *,
    counted: Sequence[spend.Counted] = ONE,
    typed: Sequence[str] = ("yes",),
    today: date = TODAY,
    mode: pricing.Mode = "standard",
    ask: Any = None,
    line: str = "1",
    projected: Decimal | None = None,
) -> Run:
    run = Run(write_ledger(tmp_path, *rows))
    answers = iter(typed)

    def default_ask(prompt: str) -> str:
        run.asked.append(prompt)
        return next(answers)

    run.figures = spend.authorize(
        counted=counted,
        model=MODEL,
        mode=mode,
        prices=PRICES,
        ledger_path=run.path,
        today=today,
        ask=ask or default_ask,
        say=run.said.append,
        label="test run",
        line=line,
        projected=projected,
    )
    return run


def refused(tmp_path: Path, rows: Sequence[str], **kwargs: Any) -> tuple[Run, str]:
    """Run ``authorize`` expecting a refusal; return the run's record and the refusal's text."""
    run = Run(write_ledger(tmp_path, *rows))
    typed: Iterator[str] = iter(kwargs.pop("typed", ()))

    def ask(prompt: str) -> str:
        run.asked.append(prompt)
        return next(typed)

    with pytest.raises(spend.SpendRefused) as caught:
        spend.authorize(
            counted=kwargs.pop("counted", ONE),
            model=MODEL,
            mode=kwargs.pop("mode", "standard"),
            prices=PRICES,
            ledger_path=run.path,
            today=kwargs.pop("today", TODAY),
            ask=ask,
            say=run.said.append,
            label="test run",
            line=kwargs.pop("line", "1"),
            projected=kwargs.pop("projected", None),
        )
    return run, str(caught.value)


# --- item 1: the key variables ---------------------------------------------------------


@pytest.mark.parametrize("name", ["ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"])
def test_a_set_key_variable_is_refused_and_its_value_is_never_printed(name: str) -> None:
    secret = "not-a-real-value-for-the-refusal-test"
    with pytest.raises(spend.SpendRefused) as caught:
        spend.refuse_key_in_environment({name: secret, "PATH": "/usr/bin"})
    assert name in str(caught.value)
    assert secret not in str(caught.value)
    assert "Nothing was sent" in str(caught.value)


def test_both_variables_set_are_both_named() -> None:
    with pytest.raises(spend.SpendRefused) as caught:
        spend.refuse_key_in_environment({"ANTHROPIC_API_KEY": "a", "ANTHROPIC_AUTH_TOKEN": "b"})
    assert "ANTHROPIC_API_KEY and ANTHROPIC_AUTH_TOKEN" in str(caught.value)


def test_a_variable_set_to_the_empty_string_is_still_set() -> None:
    with pytest.raises(spend.SpendRefused):
        spend.refuse_key_in_environment({"ANTHROPIC_API_KEY": ""})


def test_an_environment_without_them_passes() -> None:
    spend.refuse_key_in_environment({"PATH": "/usr/bin", "ANTHROPIC_BASE_URL": "https://x.test"})
    spend.refuse_key_in_environment({})


# --- the arithmetic --------------------------------------------------------------------


def test_the_worst_case_of_one_request() -> None:
    rates = PRICES.rates(MODEL, "standard")
    assert spend.worst_case(ONE, rates) == ONE_WORST


def test_the_batch_price_halves_both() -> None:
    rates = PRICES.rates(MODEL, "batch")
    assert spend.worst_case(ONE, rates) == ONE_WORST / 2


def test_the_figures_add_across_requests() -> None:
    rates = PRICES.rates(MODEL, "standard")
    three = [spend.Counted(f"r{n}", 1000, 8000) for n in range(3)]
    assert spend.worst_case(three, rates) == ONE_WORST * 3


@pytest.mark.parametrize(
    ("counted", "padded"), [(1000, 1150), (1, 102), (0, 100), (95_142, 100_000)]
)
def test_the_padded_input_is_the_count_times_1_05_rounded_up_plus_100(
    counted: int, padded: int
) -> None:
    assert spend.padded_input(counted) == padded


def test_the_padding_rounds_up_never_down() -> None:
    assert spend.padded_input(10) == 111  # 10.5 -> 11, plus 100


# --- the rooms, from the ledger ----------------------------------------------------------


def rows_of(*lines: str) -> list[ledger.Row]:
    return ledger.parse_ledger("\n".join([HEADER, *lines]) + "\n")


def test_line_1s_room_is_its_cap_less_line_1s_charges() -> None:
    assert spend.line_room(rows_of(OPENROUTER)) == Decimal("1.25")
    rows = rows_of(
        OPENROUTER,
        "2026-12-06,charge,anthropic,1,0.30,runner,a",
        "2026-12-06,charge,openrouter,1,0.10,runner,b",  # line 1 counts whoever the provider
        "2026-12-06,charge,anthropic,2,5.00,runner,c",  # another line does not
    )
    assert spend.line_room(rows) == Decimal("0.85")


def test_the_computed_balance_is_the_last_reading_less_the_projects_charges_after_it() -> None:
    rows = rows_of(
        "2026-12-04,charge,anthropic,2,7.00,runner,before the reading: not counted",
        BALANCE,
        "2026-12-06,charge,anthropic,1,0.25,runner,a",
        "2026-12-06,charge,anthropic,2,0.50,runner,another line counts",
        "2026-12-06,charge,openrouter,0,0.97,OpenRouter,another provider: not counted",
    )
    row, balance, since = spend.balance_reading(rows)
    assert row is not None and row.amount == Decimal("10.85")
    assert since == Decimal("0.75")
    assert balance == Decimal("10.10")


def test_only_the_last_balance_reading_counts() -> None:
    rows = rows_of(
        BALANCE,
        "2026-12-06,charge,anthropic,1,0.25,runner,a",
        "2026-12-07,balance,anthropic,,9.00,Console,fresh",
    )
    _, balance, since = spend.balance_reading(rows)
    assert (balance, since) == (Decimal("9.00"), Decimal("0"))


def test_no_balance_reading_means_no_computed_balance() -> None:
    assert spend.balance_reading(rows_of(OPENROUTER)) == (None, None, Decimal("0"))


def test_after_a_reading_is_the_ledgers_order_not_the_date() -> None:
    """Rows of one date: a charge listed before the reading was already in it; one listed after was not."""
    before = rows_of(
        "2026-12-07,charge,anthropic,1,0.25,runner,listed before",
        "2026-12-07,balance,anthropic,,10.00,Console,r",
    )
    after = rows_of(
        "2026-12-07,balance,anthropic,,10.00,Console,r",
        "2026-12-07,charge,anthropic,1,0.25,runner,listed after",
    )
    assert spend.balance_reading(before)[1] == Decimal("10.00")
    assert spend.balance_reading(after)[1] == Decimal("9.75")
    org_after = rows_of(
        "2026-12-07,month_spend,anthropic,,1.00,Console,r",
        "2026-12-07,charge,anthropic,1,0.25,runner,listed after",
    )
    assert spend.organization_reading(org_after, TODAY)[1] == Decimal("18.75")
    assert spend.organization_reading(
        rows_of(
            "2026-12-07,charge,anthropic,1,0.25,runner,listed before",
            "2026-12-07,month_spend,anthropic,,1.00,Console,r",
        ),
        TODAY,
    )[1] == Decimal("19.00")


def test_the_organizations_room_is_20_less_the_reading_less_charges_after_it() -> None:
    rows = rows_of(MONTH, "2026-12-07,charge,anthropic,1,0.30,runner,a")
    row, room, since = spend.organization_reading(rows, TODAY)
    assert row is not None and row.amount == Decimal("5.00")
    assert since == Decimal("0.30")
    assert room == Decimal("14.70")  # 20 - 5.00 - 0.30


def test_the_organizations_room_never_uses_a_reading_from_an_earlier_month() -> None:
    rows = rows_of("2026-11-30,month_spend,anthropic,,5.00,Console,last month")
    row, room, _ = spend.organization_reading(rows, TODAY)
    assert row is not None and room is None


def test_no_month_spend_reading_means_no_organization_room() -> None:
    assert spend.organization_reading(rows_of(OPENROUTER), TODAY) == (None, None, Decimal("0"))


def test_the_limits_are_the_documented_constants() -> None:
    assert (Decimal("19"), Decimal("20")) == (spend.WORKSPACE_LIMIT, spend.ORGANIZATION_LIMIT)


# --- the workspace's 31 days -------------------------------------------------------------


def charge_on(day: date, amount: str = "2.00", provider: str = "anthropic") -> str:
    return f"{day.isoformat()},charge,{provider},2,{amount},runner,x"


def test_a_charge_31_days_ago_counts_in_the_workspaces_window() -> None:
    room, counted = spend.workspace_room(rows_of(charge_on(TODAY - timedelta(days=31))), TODAY)
    assert (counted, room) == (Decimal("2.00"), Decimal("17.00"))


def test_a_charge_32_days_ago_does_not() -> None:
    room, counted = spend.workspace_room(rows_of(charge_on(TODAY - timedelta(days=32))), TODAY)
    assert (counted, room) == (Decimal("0"), Decimal("19"))


def test_todays_charge_counts_and_so_does_one_dated_after_today() -> None:
    rows = rows_of(charge_on(TODAY, "1.00"), charge_on(TODAY + timedelta(days=1), "0.50"))
    assert spend.workspace_room(rows, TODAY) == (Decimal("17.50"), Decimal("1.50"))


def test_the_workspaces_room_counts_the_projects_anthropic_charges_only() -> None:
    rows = rows_of(charge_on(TODAY, "1.00", "openrouter"), charge_on(TODAY, "0.25"))
    assert spend.workspace_room(rows, TODAY) == (Decimal("18.75"), Decimal("0.25"))


def test_the_workspaces_room_ignores_readings() -> None:
    assert spend.workspace_room(rows_of(BALANCE, MONTH), TODAY) == (Decimal("19"), Decimal("0"))


def test_the_workspaces_room_is_checked_by_authorize_with_the_31_day_window(tmp_path: Path) -> None:
    """The window decides a real outcome: 31 days ago the room is gone, 32 days ago it is not."""
    big = [spend.Counted("r1", 1000, 100_000)]  # worst $0.050115 at the standard price
    almost_all = "18.99"  # room $0.01
    inside = (charge_on(TODAY - timedelta(days=31), almost_all), OPENROUTER, BALANCE, MONTH)
    _, message = refused(tmp_path, inside, counted=big)
    assert "workspace's room" in message
    outside = (charge_on(TODAY - timedelta(days=32), almost_all), OPENROUTER, BALANCE, MONTH)
    assert authorize(tmp_path, outside, counted=big).figures is not None


# --- authorize: the printout and the typed yes -------------------------------------------


def test_everything_passes_and_is_printed_before_the_yes_is_asked(tmp_path: Path) -> None:
    run = authorize(tmp_path)
    assert run.asked == [YES_PROMPT]
    assert run.figures is not None
    assert (run.figures.line, run.figures.worst) == ("1", ONE_WORST)
    screen = run.screen
    for expected in (
        f"Requests: 1 to {MODEL}, by the standard API",
        "Prices: $0.10 in, $0.50 out, per million tokens",
        "2026-12-10 from https://platform.claude.com/docs/en/about-claude/pricing",
        "Line 1's check is the true worst case",
        "Worst case     $0.0041",
        "Line 1's room $1.2500",
        "computed balance          $10.8500  (reading of 2026-12-05 less $0.0000 charged since)",
        "workspace's room          $19.0000  (limit $19.0000 less $0.0000 charged in the last 31 days)",
        "organization's room       $15.0000  (limit $20.0000 less $5.0000 read 2026-12-07",
    ):
        assert expected in screen, expected
    assert "Expected cost" not in screen and "4,000 output tokens" not in screen


def test_a_batch_says_so_and_prints_the_batch_price(tmp_path: Path) -> None:
    run = authorize(tmp_path, mode="batch")
    assert "by the Batch API (half price)" in run.screen
    assert "Prices: $0.05 in, $0.25 out" in run.screen
    assert run.figures is not None and run.figures.worst == ONE_WORST / 2


def test_only_exactly_yes_passes(tmp_path: Path) -> None:
    assert authorize(tmp_path, typed=["yes"]).figures is not None


@pytest.mark.parametrize("answer", ["", "y", "YES", "Yes", "yes ", " yes", "yes\n", "no", "yess"])
def test_anything_but_exactly_yes_stops_it(tmp_path: Path, answer: str) -> None:
    with pytest.raises(spend.Declined) as caught:
        authorize(tmp_path, typed=[answer])
    assert "Nothing was sent" in str(caught.value)
    assert isinstance(caught.value, spend.SpendRefused)


def test_no_terminal_to_type_at_is_a_refusal(tmp_path: Path) -> None:
    def no_terminal(prompt: str) -> str:
        raise EOFError

    with pytest.raises(spend.SpendRefused, match="no terminal"):
        authorize(tmp_path, ask=no_terminal)


def test_no_requests_is_a_programming_error_not_a_spend(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="no requests"):
        authorize(tmp_path, counted=[])


def test_a_model_the_price_file_does_not_name_is_refused(tmp_path: Path) -> None:
    with pytest.raises(pricing.PriceError):
        spend.authorize(
            counted=ONE,
            model="claude-nonesuch-9",
            mode="standard",
            prices=PRICES,
            ledger_path=write_ledger(tmp_path, *ROOMY),
            today=TODAY,
            ask=lambda _p: "yes",
            say=lambda _l: None,
            label="x",
            line="1",
        )


# --- the refusals: each one says which, by how much, and asks for no yes -----------------


def test_the_worst_case_over_line_1s_room_is_refused_though_an_expected_cost_would_fit(
    tmp_path: Path,
) -> None:
    """Line 1's room is $0.0040: the worst case ($0.004115) is over it by $0.0001, while the old expected cost
    ($0.0021, 4,000 output tokens assumed) would have fitted."""
    rows = (OPENROUTER, "2026-12-03,charge,anthropic,1,1.246,runner,room is 0.004", BALANCE, MONTH)
    run, message = refused(tmp_path, rows)
    assert "the worst case $0.0041 is over line 1's room $0.0040 by $0.0001" in message
    assert "nothing was sent" in message
    assert YES_PROMPT not in run.asked


def test_the_worst_case_exactly_at_line_1s_room_passes(tmp_path: Path) -> None:
    rows = (
        OPENROUTER,
        "2026-12-03,charge,anthropic,1,1.245885,runner,room is exactly the worst case",
        BALANCE,
        MONTH,
    )
    run = authorize(tmp_path, rows)
    assert run.asked == [YES_PROMPT]
    assert run.figures is not None and run.figures.line_room == run.figures.worst == ONE_WORST


def test_a_closed_line_refuses_the_smallest_request(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Line 1 was closed on 2026-12-27 at the $0.21 it had spent (planning/03 §4): it has no room left."""
    monkeypatch.setattr(ledger, "CAPS", CLOSED_CAPS)
    rows = (OPENROUTER, "2026-12-03,charge,anthropic,1,0.21,runner,all it spent", BALANCE, MONTH)
    run, message = refused(tmp_path, rows)
    assert "over line 1's room $0.0000" in message
    assert YES_PROMPT not in run.asked


@pytest.mark.parametrize("line", ["0", "3", "7", "", "one"])
def test_any_line_but_1_and_2_is_refused_before_the_ledger_is_read(
    tmp_path: Path, line: str
) -> None:
    path = tmp_path / "does-not-exist.csv"  # never read: the refusal comes first
    with pytest.raises(spend.SpendRefused, match=r"only lines 1 and 2 are checked here"):
        spend.authorize(
            counted=ONE,
            model=MODEL,
            mode="standard",
            prices=PRICES,
            ledger_path=path,
            today=TODAY,
            ask=lambda _p: "yes",
            say=lambda _l: None,
            label="x",
            line=line,
        )
    assert not path.exists()


def test_the_other_three_checks_still_govern_line_1(tmp_path: Path) -> None:
    """The organization's room (here $0.01) refuses a worst case that line 1's own room ($1.25) would hold."""
    rows = (OPENROUTER, BALANCE, "2026-12-07,month_spend,anthropic,,19.99,Console,org nearly full")
    big = [spend.Counted("r1", 1000, 100_000)]  # worst $0.050115
    run, message = refused(tmp_path, rows, counted=big, typed=["10.85", "19.99"])
    assert "over the organization's room" in message
    assert "over line 1's room" not in message
    assert YES_PROMPT not in run.asked


def test_the_worst_case_over_the_computed_balance_is_refused_even_after_a_fresh_reading(
    tmp_path: Path,
) -> None:
    """The old balance is thin, so the reading is asked for; he types $0.00; the check is redone on it."""
    rows = (OPENROUTER, "2026-12-05,balance,anthropic,,0.003,Console,thin", MONTH)
    run, message = refused(tmp_path, rows, typed=["0.00", "5.00"])
    assert run.asked == [BALANCE_PROMPT, MONTH_PROMPT]
    assert "the worst case $0.0041 is over the computed balance $0.0000 by $0.0041" in message
    assert YES_PROMPT not in run.asked


def test_no_computed_balance_cannot_pass(tmp_path: Path) -> None:
    """With no balance row the prompt comes; if the typed reading could not be used the check still fails."""
    run, message = refused(tmp_path, (OPENROUTER, MONTH), typed=["0", "5.00"])
    assert "over the computed balance $0.0000" in message
    assert run.asked == [BALANCE_PROMPT, MONTH_PROMPT]


def test_the_worst_case_over_the_workspaces_room_is_refused_with_the_fix(tmp_path: Path) -> None:
    # The charge predates the balance reading, so only the workspace's window sees it.
    rows = (OPENROUTER, "2026-12-03,charge,anthropic,2,18.999,runner,x", BALANCE, MONTH)
    run, message = refused(tmp_path, rows)
    assert "the worst case $0.0041 is over the workspace's room $0.0010 by $0.0031" in message
    assert "raise the workspace's monthly limit in the Console" in message
    assert "dated edit to WORKSPACE_LIMIT in run/spend.py (now $19.0000)" in message
    assert (
        "computed balance" not in message and "organization's room" not in message
    )  # only this one
    assert run.asked == []  # no reading was due, and the yes was never asked


def test_the_worst_case_over_the_organizations_room_is_refused_with_the_fix(tmp_path: Path) -> None:
    rows = (OPENROUTER, BALANCE, "2026-12-07,month_spend,anthropic,,19.99,Console,nearly all")
    big = [spend.Counted("r1", 1000, 100_000)]  # worst $0.050115; the room is $0.01
    run, message = refused(tmp_path, rows, counted=big, typed=["10.85", "19.99"])
    assert "is over the organization's room $0.0100 by $0.0401" in message
    assert "raise the organization's monthly limit in the Console" in message
    assert "dated edit to ORGANIZATION_LIMIT in run/spend.py (now $20.0000)" in message
    assert YES_PROMPT not in run.asked


def test_every_check_that_fails_is_named_in_one_refusal(tmp_path: Path) -> None:
    rows = (
        OPENROUTER,
        "2026-12-03,charge,anthropic,1,1.249,runner,line 1 nearly full",
        "2026-12-04,charge,anthropic,2,18.99,runner,workspace nearly full",
        "2026-12-05,balance,anthropic,,0.001,Console,thin",
        "2026-12-07,month_spend,anthropic,,19.99,Console,org nearly full",
    )
    big = [spend.Counted("r1", 1000, 100_000)]
    _, message = refused(tmp_path, rows, counted=big, typed=["0.00", "19.99"])
    for fragment in (
        "line 1's room",
        "computed balance",
        "workspace's room",
        "organization's room",
    ):
        assert fragment in message


def test_a_request_that_could_pass_the_price_tier_is_refused_before_anything_is_read(
    tmp_path: Path,
) -> None:
    just_over = [spend.Counted("big-one", 95_143, 8000)]  # padded 100,001
    run, message = refused(tmp_path, ROOMY, counted=just_over)
    assert "big-one" in message and "100,000" in message and "price changes" in message
    assert run.asked == [] and run.said == []


def test_a_request_exactly_at_the_price_tier_passes(tmp_path: Path) -> None:
    assert authorize(tmp_path, counted=[spend.Counted("edge", 95_142, 8000)]).asked == [YES_PROMPT]


# --- the fresh-reading rule -------------------------------------------------------------


def prompted(run: Run) -> bool:
    return run.asked[:1] == [BALANCE_PROMPT]


def typed_then_yes(balance: str = "10.85", month: str = "5.00") -> list[str]:
    return [balance, month, "yes"]


def test_all_fresh_and_roomy_asks_for_no_reading(tmp_path: Path) -> None:
    run = authorize(tmp_path)
    assert not prompted(run) and run.asked == [YES_PROMPT]
    assert run.figures is not None and not run.figures.asked_for_readings
    assert len(run.rows()) == 3  # nothing appended


@pytest.mark.parametrize(
    ("rows", "today", "why"),
    [
        pytest.param(
            ("2026-11-30,balance,anthropic,,10.85,Console,old", OPENROUTER, MONTH),
            TODAY,
            "the last balance reading is 8 days old",
            id="balance-8-days-old",
        ),
        pytest.param(
            (
                OPENROUTER,
                "2026-12-12,month_spend,anthropic,,5.00,Console,old",
                "2026-12-19,balance,anthropic,,10.85,Console,fresh",
            ),
            date(2026, 12, 20),
            "the last month_spend reading is 8 days old",
            id="month-spend-8-days-old",
        ),
        pytest.param(
            (
                "2026-11-30,month_spend,anthropic,,5.00,Console,last month",
                OPENROUTER,
                "2026-12-02,balance,anthropic,,10.85,Console,r",
            ),
            date(2026, 12, 3),
            "is from an earlier calendar month",
            id="month-spend-from-last-month-though-3-days-old",
        ),
        pytest.param((OPENROUTER, BALANCE), TODAY, "no month_spend reading", id="no-month-spend"),
        pytest.param((OPENROUTER, MONTH), TODAY, "no balance reading", id="no-balance"),
        pytest.param((OPENROUTER,), TODAY, "no balance reading", id="neither"),
        pytest.param(
            (OPENROUTER, "2026-12-05,balance,anthropic,,0.007,Console,thin", MONTH),
            TODAY,
            "more than half of the computed balance",
            id="thin-balance",
        ),
    ],
)
def test_a_fresh_reading_is_asked_for_when(
    tmp_path: Path, rows: tuple[str, ...], today: date, why: str
) -> None:
    run = authorize(tmp_path, rows, typed=typed_then_yes(), today=today)
    assert run.asked == [BALANCE_PROMPT, MONTH_PROMPT, YES_PROMPT]
    assert why in run.screen
    assert run.figures is not None and run.figures.asked_for_readings


def test_a_thin_organization_room_alone_asks_for_a_reading(tmp_path: Path) -> None:
    """Balance fresh and roomy, both readings fresh: only half of the organization's room is crossed."""
    rows = (OPENROUTER, BALANCE, "2026-12-07,month_spend,anthropic,,19.99,Console,thin")
    big = [spend.Counted("r1", 1000, 100_000)]  # worst $0.050115 > half of the $0.01 room
    run, message = refused(tmp_path, rows, counted=big, typed=["10.85", "19.99"])
    assert run.asked == [BALANCE_PROMPT, MONTH_PROMPT]
    assert "more than half of the organization's room $0.0100" in run.screen
    assert "organization's room" in message


@pytest.mark.parametrize(
    ("rows", "today"),
    [
        pytest.param(
            (
                "2026-12-01,balance,anthropic,,10.85,Console,7 days",
                "2026-12-01,month_spend,anthropic,,5.00,Console,7 days",
                OPENROUTER,
            ),
            TODAY,
            id="exactly-7-days-old",
        ),
        pytest.param(
            (
                OPENROUTER,
                "2026-12-05,balance,anthropic,,0.00823,Console,double the worst case",
                MONTH,
            ),
            TODAY,
            id="worst-case-exactly-half-the-balance",
        ),
        pytest.param(
            (OPENROUTER, BALANCE, "2026-12-07,month_spend,anthropic,,19.99,Console,room 0.01"),
            TODAY,
            id="worst-case-under-half-the-organization-room",
        ),
    ],
)
def test_a_fresh_reading_is_not_asked_for_at_the_boundary(
    tmp_path: Path, rows: tuple[str, ...], today: date
) -> None:
    run = authorize(tmp_path, rows, today=today)
    assert run.asked == [YES_PROMPT]


def test_the_reading_is_one_prompt_for_both_numbers_and_both_rows_are_appended(
    tmp_path: Path,
) -> None:
    run = authorize(tmp_path, (OPENROUTER,), typed=["$10.80", "4.20", "yes"])
    assert run.asked == [BALANCE_PROMPT, MONTH_PROMPT, YES_PROMPT]
    first, second = run.rows()[-2:]
    assert (first.kind, first.provider, first.line, first.amount, first.date) == (
        "balance",
        "anthropic",
        "",
        Decimal("10.80"),
        TODAY,
    )
    assert (second.kind, second.amount, second.date) == ("month_spend", Decimal("4.20"), TODAY)
    assert "typed at the runner's prompt before test run" in first.note
    assert "Console" in first.source and "Console" in second.source


def test_the_figures_are_recomputed_from_the_ledger_after_the_reading(tmp_path: Path) -> None:
    rows = (
        "2026-11-20,balance,anthropic,,0.001,Console,stale and tiny",
        "2026-11-20,month_spend,anthropic,,19.99,Console,stale",
        OPENROUTER,
    )
    run = authorize(tmp_path, rows, typed=typed_then_yes("10.00", "1.00"))
    assert run.figures is not None
    assert run.figures.balance == Decimal("10.00")
    assert run.figures.organization_room == Decimal("19.00")
    assert "$10.0000" in run.screen and "$19.0000" in run.screen


def test_the_reading_is_asked_at_most_once_even_if_still_thin(tmp_path: Path) -> None:
    rows = (OPENROUTER, "2026-12-05,balance,anthropic,,0.001,Console,thin", MONTH)
    run, _ = refused(tmp_path, rows, typed=["0.00", "5.00"])
    assert run.asked.count(BALANCE_PROMPT) == 1


@pytest.mark.parametrize("bad", ["abc", "", "-1", "1e2", "10,85", "1.234", "nan", ".5", "5."])
def test_an_amount_that_is_not_plain_is_asked_for_again_then_refused(
    tmp_path: Path, bad: str
) -> None:
    run, message = refused(tmp_path, (OPENROUTER,), typed=[bad, bad, bad])
    assert "no usable amount" in message
    assert run.asked == [BALANCE_PROMPT] * 3
    assert len(run.rows()) == 1  # nothing was appended


def test_a_second_try_is_accepted(tmp_path: Path) -> None:
    run = authorize(tmp_path, (OPENROUTER,), typed=["ten", "10.85", "5.00", "yes"])
    assert run.asked == [BALANCE_PROMPT, BALANCE_PROMPT, MONTH_PROMPT, YES_PROMPT]
    assert any("not an amount" in line for line in run.said)


def test_nothing_is_appended_if_the_second_amount_is_never_typed(tmp_path: Path) -> None:
    run, _ = refused(tmp_path, (OPENROUTER,), typed=["10.85", "x", "x", "x"])
    assert [row.kind for row in run.rows()] == ["charge"]


def test_a_ledger_with_a_row_after_today_is_refused_before_any_prompt(tmp_path: Path) -> None:
    # Was a LedgerError from the reading's append; since Opus's review (2026-12-07) it is refused first,
    # because the charge, dated today, could not be appended after it either.
    rows = (OPENROUTER, "2026-12-09,charge,anthropic,1,0.01,runner,from tomorrow")
    path = write_ledger(tmp_path, *rows)
    before = path.read_bytes()
    asked: list[str] = []

    def ask(prompt: str) -> str:
        asked.append(prompt)
        return "yes"

    with pytest.raises(spend.SpendRefused, match="row 2 is dated 2026-12-09, after today"):
        spend.authorize(
            counted=ONE,
            model=MODEL,
            mode="standard",
            prices=PRICES,
            ledger_path=path,
            today=TODAY,
            ask=ask,
            say=lambda _l: None,
            label="x",
            line="1",
        )
    assert asked == [] and path.read_bytes() == before


def test_a_row_dated_today_is_not_after_today(tmp_path: Path) -> None:
    spend.refuse_rows_after_today(
        ledger.parse_ledger(f"{HEADER}\n{TODAY},balance,anthropic,,1.00,x,y\n"), TODAY
    )


def test_a_malformed_ledger_is_never_read_past(tmp_path: Path) -> None:
    run = Run(write_ledger(tmp_path, "not,a,row"))
    with pytest.raises(ledger.LedgerError):
        spend.authorize(
            counted=ONE,
            model=MODEL,
            mode="standard",
            prices=PRICES,
            ledger_path=run.path,
            today=TODAY,
            ask=lambda _p: "yes",
            say=lambda _l: None,
            label="x",
            line="1",
        )


# --- item 7: the charge ------------------------------------------------------------------

CALL = a_call()


def with_usage(
    usage: object, *, backend: str = "anthropic-standard", call: MatchingCall = CALL
) -> ReplyRecord:
    record = reply_record(call, backend)
    reply: dict[str, Any] = {**anthropic_message()}
    if usage is None:
        del reply["usage"]
    else:
        reply["usage"] = usage
    return record.model_copy(update={"reply": reply})


def no_reply(call: MatchingCall) -> ReplyRecord:
    return ReplyRecord(
        request_id=call.request_id,
        outcome="no reply",
        reply=None,
        provenance=provenance("anthropic-standard", answering_model=None),
    )


def test_a_charge_is_computed_from_the_billed_usage_at_the_recorded_price() -> None:
    charge = spend.charge_for(
        [with_usage({"input_tokens": 100_000, "output_tokens": 200_000})], PRICES
    )
    assert (charge.amount, charge.replies, charge.input_tokens, charge.output_tokens) == (
        Decimal("0.11"),  # 0.01 + 0.10, exactly
        1,
        100_000,
        200_000,
    )
    assert charge.unreadable == ()


def test_a_charge_is_rounded_up_to_the_cent() -> None:
    tiny = spend.charge_for([with_usage({"input_tokens": 10, "output_tokens": 5})], PRICES)
    assert tiny.amount == Decimal("0.01")  # 3.5e-6 dollars
    over = spend.charge_for(
        [with_usage({"input_tokens": 100_000, "output_tokens": 200_001})], PRICES
    )
    assert over.amount == Decimal("0.12")  # 0.1100005


SONNET = pricing.Rates.model_validate({"input": "1", "output": "5"})


def test_cached_input_is_charged_at_its_own_prices() -> None:
    """1.25 times to write for five minutes, 0.05 times to read on Sonnet 5.5, 0.1 on a model not listed."""
    usage = {
        "input_tokens": 1000,
        "cache_creation_input_tokens": 2000,
        "cache_read_input_tokens": 4000,
        "cache_creation": {"ephemeral_5m_input_tokens": 2000, "ephemeral_1h_input_tokens": 0},
        "output_tokens": 100,
    }
    # 1000 + 2500 + 200 input-priced tokens at $1, 100 out at $5
    assert spend.usage_cost(usage, "claude-sonnet-5-5", SONNET) == Decimal("0.0042")
    assert spend.usage_cost(usage, "another", SONNET) == Decimal("0.0044")
    assert spend.usage_tokens(usage) == (7000, 100)  # the count itself is still every token read


def test_written_input_of_unknown_lifetime_is_charged_as_the_dearer_kind() -> None:
    usage = {"input_tokens": 0, "cache_creation_input_tokens": 1000, "output_tokens": 0}
    assert spend.usage_cost(usage, "claude-sonnet-5-5", SONNET) == Decimal("0.002")
    impossible = usage | {"cache_creation": {"ephemeral_5m_input_tokens": 1001}}
    with pytest.raises(ValueError, match="1,001 tokens were cached of 1,000 written"):
        spend.usage_cost(impossible, "claude-sonnet-5-5", SONNET)


def test_without_caching_the_cost_is_the_plain_one() -> None:
    usage = {
        "input_tokens": 123,
        "output_tokens": 45,
        "cache_creation_input_tokens": None,
        "cache_read_input_tokens": 0,
        "cache_creation": None,
    }
    assert spend.usage_cost(usage, "claude-sonnet-5-5", SONNET) == pricing.cost(SONNET, 123, 45)


def test_the_total_is_rounded_once_not_per_reply() -> None:
    """Two replies of 3.5e-6 dollars are one cent together, not two."""
    other = a_call("NCT00000002")
    charge = spend.charge_for(
        [
            with_usage({"input_tokens": 10, "output_tokens": 5}),
            with_usage({"input_tokens": 10, "output_tokens": 5}, call=other),
        ],
        PRICES,
    )
    assert (charge.amount, charge.replies) == (Decimal("0.01"), 2)


def test_a_batch_reply_is_priced_at_the_batch_price() -> None:
    usage = {"input_tokens": 100_000, "output_tokens": 200_000}
    standard = spend.charge_for([with_usage(usage)], PRICES)
    batch = spend.charge_for([with_usage(usage, backend="anthropic-batch")], PRICES)
    assert (standard.amount, batch.amount) == (Decimal("0.11"), Decimal("0.06"))  # 0.055 rounded up


def test_a_charge_prices_cache_tokens_at_their_own_prices_and_counts_them_all() -> None:
    """40,000 plain, 30,000 written (lifetime not said: twice the price), 30,000 read at a tenth."""
    usage = {
        "input_tokens": 40_000,
        "cache_creation_input_tokens": 30_000,
        "cache_read_input_tokens": 30_000,
        "output_tokens": 0,
    }
    charge = spend.charge_for([with_usage(usage)], PRICES)
    assert (charge.amount, charge.input_tokens) == (Decimal("0.02"), 100_000)  # 0.0103


def test_null_cache_fields_are_zero_as_the_sdk_writes_them() -> None:
    usage = {
        "input_tokens": 10,
        "output_tokens": 5,
        "cache_creation_input_tokens": None,
        "cache_read_input_tokens": None,
    }
    assert spend.charge_for([with_usage(usage)], PRICES).replies == 1


def test_a_no_reply_record_costs_nothing() -> None:
    charge = spend.charge_for([no_reply(CALL)], PRICES)
    assert (charge.amount, charge.replies, charge.unreadable) == (Decimal("0.00"), 0, ())


def test_a_local_reply_is_never_charged() -> None:
    with pytest.raises(ValueError, match="costs nothing"):
        spend.charge_for([reply_record(CALL, "ollama")], PRICES)


@pytest.mark.parametrize(
    "usage",
    [
        None,
        "lots",
        [],
        {},
        {"output_tokens": 5},
        {"input_tokens": 10},
        {"input_tokens": "10", "output_tokens": 5},
        {"input_tokens": 10.5, "output_tokens": 5},
        {"input_tokens": True, "output_tokens": 5},
        {"input_tokens": -1, "output_tokens": 5},
        {"input_tokens": 10, "output_tokens": None},
        {"input_tokens": 10, "output_tokens": 5, "cache_read_input_tokens": "many"},
        {"input_tokens": 10, "output_tokens": 5, "cache_creation_input_tokens": -5},
        {"input_tokens": 100_001, "output_tokens": 5},  # past the price file's tier
    ],
    ids=[
        "absent",
        "a-string",
        "a-list",
        "empty",
        "no-input",
        "no-output",
        "input-a-string",
        "input-a-float",
        "input-a-bool",
        "input-negative",
        "output-null",
        "cache-read-a-string",
        "cache-creation-negative",
        "past-the-tier",
    ],
)
def test_a_usage_that_cannot_be_read_is_listed_not_defaulted_to_zero(usage: object) -> None:
    charge = spend.charge_for([with_usage(usage)], PRICES)
    assert charge.replies == 0 and charge.amount == Decimal("0.00")
    assert len(charge.unreadable) == 1 and CALL.request_id in charge.unreadable[0]


def new_ledger(tmp_path: Path) -> Path:
    return write_ledger(tmp_path, *ROOMY)


def record(
    path: Path,
    records: Sequence[ReplyRecord],
    *,
    batch_id: str | None = None,
    run_id: str = "dev-1",
) -> ledger.Row | None:
    return spend.record_charge(
        ledger_path=path,
        today=TODAY,
        records=records,
        prices=PRICES,
        run_id=run_id,
        batch_id=batch_id,
    )


def test_the_charge_is_one_row_on_line_1_with_the_run_id(tmp_path: Path) -> None:
    path = new_ledger(tmp_path)
    row = record(path, [with_usage({"input_tokens": 10, "output_tokens": 5})])
    assert row is not None
    assert (row.kind, row.provider, row.line, row.amount, row.date) == (
        "charge",
        "anthropic",
        "1",
        Decimal("0.01"),
        TODAY,
    )
    assert row.source == "runner, billed usage"
    assert "run dev-1" in row.note and "1 billed reply" in row.note and "batch" not in row.note
    assert ledger.read_rows(path)[-1] == row
    assert ledger.summarize(ledger.read_rows(path)).by_line["1"] == Decimal("0.01")


def test_a_batch_charge_names_the_batch_in_its_note(tmp_path: Path) -> None:
    row = record(
        new_ledger(tmp_path),
        [with_usage({"input_tokens": 10, "output_tokens": 5}, backend="anthropic-batch")],
        batch_id="msgbatch_01abc",
    )
    assert row is not None and "batch msgbatch_01abc" in row.note


def test_nothing_billed_adds_no_row(tmp_path: Path) -> None:
    path = new_ledger(tmp_path)
    assert record(path, []) is None
    assert record(path, [no_reply(CALL)]) is None
    assert len(ledger.read_rows(path)) == 3


def test_a_batch_already_in_the_ledger_is_not_charged_again(tmp_path: Path) -> None:
    path = new_ledger(tmp_path)
    records = [with_usage({"input_tokens": 10, "output_tokens": 5}, backend="anthropic-batch")]
    assert record(path, records, batch_id="msgbatch_1") is not None
    assert record(path, records, batch_id="msgbatch_1") is None
    assert record(path, records, batch_id="msgbatch_1") is None
    charges = [
        r for r in ledger.read_rows(path) if r.kind == "charge" and r.provider == "anthropic"
    ]
    assert len(charges) == 1


def test_a_different_batch_is_charged_and_a_longer_id_is_not_mistaken_for_a_shorter(
    tmp_path: Path,
) -> None:
    path = new_ledger(tmp_path)
    records = [with_usage({"input_tokens": 10, "output_tokens": 5}, backend="anthropic-batch")]
    assert record(path, records, batch_id="msgbatch_10") is not None
    assert record(path, records, batch_id="msgbatch_1") is not None  # not a match inside _10
    assert record(path, records, batch_id="msgbatch_10") is None


def test_a_reading_row_that_mentions_a_batch_id_does_not_stop_its_charge(tmp_path: Path) -> None:
    path = write_ledger(
        tmp_path, *ROOMY, "2026-12-07,balance,anthropic,,10.00,Console,before collecting msgbatch_1"
    )
    records = [with_usage({"input_tokens": 10, "output_tokens": 5}, backend="anthropic-batch")]
    assert record(path, records, batch_id="msgbatch_1") is not None


def test_an_unreadable_usage_is_raised_after_the_readable_replies_are_charged(
    tmp_path: Path,
) -> None:
    path = new_ledger(tmp_path)
    good = with_usage({"input_tokens": 10, "output_tokens": 5})
    bad_call = a_call("NCT00000002")
    bad = with_usage({"input_tokens": "ten", "output_tokens": 5}, call=bad_call)
    with pytest.raises(spend.UnreadableUsage) as caught:
        record(path, [good, bad])
    message = str(caught.value)
    assert bad_call.request_id in message and CALL.request_id not in message
    assert "readable ones: 1 reply, $0.01" in message and "by hand" in message
    last = ledger.read_rows(path)[-1]
    assert (last.kind, last.amount) == (
        "charge",
        Decimal("0.01"),
    )  # the readable one was charged first


def test_an_unreadable_usage_alone_charges_nothing_and_says_so(tmp_path: Path) -> None:
    path = new_ledger(tmp_path)
    with pytest.raises(spend.UnreadableUsage, match="Nothing else was charged"):
        record(path, [with_usage(None)])
    assert len(ledger.read_rows(path)) == 3


def test_an_unreadable_usage_is_raised_again_on_a_re_collect_though_not_charged_twice(
    tmp_path: Path,
) -> None:
    path = new_ledger(tmp_path)
    records = [
        with_usage({"input_tokens": 10, "output_tokens": 5}, backend="anthropic-batch"),
        with_usage(None, backend="anthropic-batch", call=a_call("NCT00000002")),
    ]
    with pytest.raises(spend.UnreadableUsage):
        record(path, records, batch_id="msgbatch_1")
    with pytest.raises(spend.UnreadableUsage):
        record(path, records, batch_id="msgbatch_1")
    assert (
        len([r for r in ledger.read_rows(path) if r.kind == "charge"]) == 2
    )  # the review + one charge


# --- line 2: the projection (Phase 3 IMPLEMENTATION doc §6.3) ---------------------------------------


@pytest.mark.parametrize(("line", "projected"), [("2", None), ("1", Decimal("0.01"))])
def test_line_2_needs_a_projection_and_line_1_takes_none(
    tmp_path: Path, line: str, projected: Decimal | None
) -> None:
    path = tmp_path / "does-not-exist.csv"  # never read: the refusal comes first
    with pytest.raises(spend.SpendRefused, match="projection: this is a bug in the caller"):
        spend.authorize(
            counted=ONE,
            model=MODEL,
            mode="standard",
            prices=PRICES,
            ledger_path=path,
            today=TODAY,
            ask=lambda _p: "yes",
            say=lambda _l: None,
            label="x",
            line=line,
            projected=projected,
        )
    assert not path.exists()


def test_the_projection_is_the_pilots_cost_per_call_times_requests_times_one_and_a_half() -> None:
    assert spend.projection(Decimal("0.0108868"), 105) == Decimal("1.71467100")
    assert spend.projection(Decimal("0.00047242"), 210) == Decimal("0.14881230")
    with pytest.raises(ValueError, match="at least one request"):
        spend.projection(Decimal("0.01"), 0)
    with pytest.raises(spend.SpendRefused, match="not positive"):
        spend.projection(Decimal("0"), 210)


def test_line_2_is_checked_by_its_projection_against_its_own_room(tmp_path: Path) -> None:
    """Line 2's room ($9.50 less its charges, here $9.49) holds a projection of $9.49, not $9.4901."""
    rows = (*ROOMY, "2026-12-08,charge,anthropic,2,0.01,runner,an earlier arm")
    run = authorize(tmp_path, rows, line="2", projected=Decimal("9.49"))
    assert run.asked == [YES_PROMPT]
    assert run.figures is not None
    assert run.figures.line == "2" and run.figures.projected == Decimal("9.49")
    assert run.figures.line_room == Decimal("9.49")
    assert "Line 2's check is the projection" in run.screen
    (tmp_path / "over").mkdir()
    _, message = refused(tmp_path / "over", rows, line="2", projected=Decimal("9.4901"))
    assert "the projection $9.4901 is over line 2's room $9.4900 by $0.0001" in message


def test_line_2s_room_ignores_line_1s_charges_and_line_1s_ignores_line_2s(tmp_path: Path) -> None:
    rows = (*ROOMY, "2026-12-08,charge,anthropic,1,1.20,runner,line 1 nearly full")
    run = authorize(tmp_path, rows, line="2", projected=Decimal("1.00"))
    assert run.figures is not None and run.figures.line_room == Decimal("9.50")
    # The line 2 charge sits before the balance reading, so the computed balance is the reading itself.
    rows = (
        OPENROUTER,
        "2026-12-04,charge,anthropic,2,9.49,runner,line 2 nearly full",
        BALANCE,
        MONTH,
    )
    (tmp_path / "b").mkdir()
    run = authorize(tmp_path / "b", rows)
    assert run.figures is not None and run.figures.line_room == Decimal("1.25")


def test_on_line_2_the_worst_case_still_governs_the_balance(tmp_path: Path) -> None:
    """A projection well inside line 2 is refused when the worst case is over the computed balance."""
    rows = (OPENROUTER, "2026-12-07,balance,anthropic,,0.004,Console,nearly empty", MONTH)
    # The worst case is over half the balance, so a fresh reading is asked for first: he types $0.00.
    run, message = refused(
        tmp_path, rows, line="2", projected=Decimal("0.001"), typed=("0.00", "5.00")
    )
    assert run.asked == [BALANCE_PROMPT, MONTH_PROMPT]
    assert "the worst case $0.0041 is over the computed balance $0.0000" in message
    assert "line 2's room" not in message  # the projection fits its line; only the balance refuses
