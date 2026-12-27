"""The spend ledger check, against the real ledger and against ledgers written by the tests."""

from __future__ import annotations

import re
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from nightingale_coxcomb import ledger

ROOT = Path(__file__).resolve().parents[1]
HEADER = "date,kind,provider,line,amount_usd,source,note"
FIRST = "2026-12-02,charge,openrouter,0,0.97,OpenRouter activity,08 review"


def csv_of(*rows: str) -> str:
    return "\n".join([HEADER, *rows]) + "\n"


def charge(
    amount: str, line: str = "2", day: str = "2026-12-10", provider: str = "anthropic"
) -> str:
    return f"{day},charge,{provider},{line},{amount},Console usage,test"


def run_text(tmp_path: Path, text: str) -> int:
    path = tmp_path / "ledger.csv"
    path.write_text(text, encoding="utf-8")
    return ledger.run(path)


# --- the real ledger and the real caps -----------------------------------------------


def test_the_real_ledger_passes(capsys: pytest.CaptureFixture[str]) -> None:
    assert ledger.run(ROOT / ledger.LEDGER) == ledger.EXIT_OK
    rows = ledger.parse_ledger((ROOT / ledger.LEDGER).read_text(encoding="utf-8"))
    assert rows[0].amount == Decimal("0.97")
    assert (rows[0].kind, rows[0].provider, rows[0].line) == ("charge", "openrouter", "0")
    # The real ledger grows with real spend (from Phase 1 step 9, 2026-12-07): the total is read, not pinned.
    total = ledger.summarize(rows).total
    assert total >= Decimal("0.97")
    assert f"charges total ${total:.2f}" in capsys.readouterr().out


def test_the_caps_match_the_cost_model() -> None:
    """The caps in code are 03 §4's, lines 3 and 4 pooled; a change to either side without the other fails."""
    table = (ROOT / "docs/planning/03-COST-MODEL.md").read_text(encoding="utf-8")
    caps = {
        line: Decimal(cap)
        for line, cap in re.findall(r"^\| (\d+) \|[^\n]*\| \$[\d.]+ \| \$([\d.]+) \|$", table, re.M)
    }
    assert list(caps) == [str(n) for n in range(11)]
    expected = {k: v for k, v in caps.items() if k not in ("3", "4")} | {
        "3+4": caps["3"] + caps["4"]
    }
    assert expected == ledger.CAPS
    total = re.search(r"^\| \| \*\*Total\*\* \|[^\n]*\| \*\*\$([\d.]+)\*\* \|$", table, re.M)
    assert total is not None
    assert sum(ledger.CAPS.values()) == Decimal(total.group(1)) <= ledger.HARD_LIMIT


# --- malformed ledgers -----------------------------------------------------------


@pytest.mark.parametrize(
    "header",
    [
        "date,kind,provider,line,amount,source,note",
        "kind,date,provider,line,amount_usd,source,note",
        "date,kind,provider,line,amount_usd,source",
        "",
    ],
    ids=["renamed", "reordered", "short", "empty"],
)
def test_a_bad_header_fails(header: str) -> None:
    with pytest.raises(ledger.LedgerError, match="header"):
        ledger.parse_ledger(header + "\n" + FIRST + "\n")


@pytest.mark.parametrize("day", ["2026/12/02", "20261202", "2026-13-01", "2026-02-30", "Dec 2", ""])
def test_a_bad_date_fails(day: str) -> None:
    with pytest.raises(ledger.LedgerError, match="date"):
        ledger.parse_ledger(csv_of(charge("1.00", day=day)))


@pytest.mark.parametrize(
    "amount",
    ["1e2", "1E2", "-1.00", "+1.00", '"1,000"', "$0.97", "nan", "inf", ".5", "5.", "", "0x10"],
)
def test_an_amount_that_is_not_a_plain_decimal_fails(amount: str) -> None:
    with pytest.raises(ledger.LedgerError, match="amount"):
        ledger.parse_ledger(csv_of(charge(amount)))


@pytest.mark.parametrize("provider", ["Anthropic", "openai", "runpod", ""])
def test_an_unknown_provider_fails(provider: str) -> None:
    with pytest.raises(ledger.LedgerError, match="provider"):
        ledger.parse_ledger(csv_of(charge("1.00", provider=provider)))


@pytest.mark.parametrize("line", ["", "11", "3+4", "-1", "two"])
def test_a_charge_without_a_real_line_fails(line: str) -> None:
    with pytest.raises(ledger.LedgerError, match="line"):
        ledger.parse_ledger(csv_of(charge("1.00", line=line)))


def test_a_balance_with_a_line_fails() -> None:
    with pytest.raises(ledger.LedgerError, match="balance has no line"):
        ledger.parse_ledger(csv_of("2026-12-10,balance,anthropic,2,12.00,Console billing page,"))


@pytest.mark.parametrize(
    ("row", "message"),
    [
        ("2026-12-10,refund,anthropic,2,1.00,Console,x", "kind"),
        ("2026-12-10,charge,anthropic,2,1.00,,x", "source"),
        ("2026-12-10,charge,anthropic,2,1.00,Console", "fields"),
        ("2026-12-10,charge,anthropic,2,1.00,Console,x,extra", "fields"),
    ],
    ids=["unknown-kind", "no-source", "too-few", "too-many"],
)
def test_other_malformed_rows_fail(row: str, message: str) -> None:
    with pytest.raises(ledger.LedgerError, match=message):
        ledger.parse_ledger(csv_of(row))


def test_an_empty_row_fails() -> None:
    with pytest.raises(ledger.LedgerError, match="empty"):
        ledger.parse_ledger(HEADER + "\n" + FIRST + "\n\n" + charge("1.00") + "\n")


def test_dates_out_of_order_fail() -> None:
    with pytest.raises(ledger.LedgerError, match="date order"):
        ledger.parse_ledger(
            csv_of(charge("1.00", day="2026-12-10"), charge("1.00", day="2026-12-09"))
        )


def test_the_same_date_twice_passes() -> None:
    rows = ledger.parse_ledger(csv_of(charge("1.00"), charge("2.00")))
    assert [r.amount for r in rows] == [Decimal("1.00"), Decimal("2.00")]


def test_a_quoted_note_with_commas_passes() -> None:
    (row,) = ledger.parse_ledger(
        csv_of('2026-12-10,charge,gpu,4,2.40,RunPod billing,"one run, 3 hours"')
    )
    assert row.note == "one run, 3 hours"


def test_a_malformed_ledger_exits_1(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert run_text(tmp_path, csv_of(charge("1e2"))) == ledger.EXIT_FAILED
    assert "ledger FAILED" in capsys.readouterr().err


def test_a_missing_ledger_exits_2(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert ledger.run(tmp_path / "nowhere.csv") == ledger.EXIT_ERROR
    assert "COULD NOT RUN" in capsys.readouterr().err


# --- the limits ------------------------------------------------------------------


def test_below_15_no_replan_line(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert run_text(tmp_path, csv_of(FIRST, charge("14.02"))) == ledger.EXIT_OK  # $14.99
    assert "RE-PLAN" not in capsys.readouterr().out


def test_at_15_passes_with_the_replan_line(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run_text(tmp_path, csv_of(FIRST, charge("14.03"))) == ledger.EXIT_OK  # $15.00
    out = capsys.readouterr().out
    assert "charges total $15.00" in out
    assert "RE-PLAN POINT REACHED ($15, 00 §4 principle 11)" in out


def test_at_30_passes(tmp_path: Path) -> None:
    assert run_text(tmp_path, csv_of(FIRST, charge("12.03"), charge("17.00", line="6"))) == 0


def test_past_30_fails(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert run_text(tmp_path, csv_of(FIRST, charge("29.04"))) == ledger.EXIT_FAILED  # $30.01
    err = capsys.readouterr().err
    assert "passes the $30.00 hard limit" in err
    assert "charges total $30.01" in err


def test_balances_never_count_toward_the_total(tmp_path: Path) -> None:
    balance = "2026-12-10,balance,anthropic,,500.00,Console billing page,start"
    assert run_text(tmp_path, csv_of(FIRST, balance)) == ledger.EXIT_OK


def test_amounts_are_decimal_not_float(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """$0.97 + $4.11 + $24.92 is exactly $30.00 and passes. Read as floats and added with ``sum``, as this
    module adds its amounts, the total is 30.000000000000004: past the limit, so a float ledger would fail."""
    amounts = ["0.97", "4.11", "24.92"]
    assert sum(float(a) for a in amounts) > 30  # the trap, shown
    # One amount per line, so the module's own order of addition (each line, then across lines) adds
    # exactly these three.
    rows = [charge(amounts[0], line="0", provider="openrouter")]
    rows += [charge(amounts[1], line="1"), charge(amounts[2], line="2")]
    assert run_text(tmp_path, csv_of(*rows)) == ledger.EXIT_OK
    assert "charges total $30.00" in capsys.readouterr().out


# --- the report ------------------------------------------------------------------


def test_a_finished_line_is_closed_at_what_it_spent() -> None:
    """Lines 1 to 5 (03 §4, 2026-12-27): a later charge to one of them fails here, not only as a soft flag.

    Line 6 was closed too, and reopened the same day by $1.50 for the corrected draw. It goes back on this
    list, at what it then has spent, when the second build and its reads are done."""
    spent = ledger.summarize(ledger.read_rows(ROOT / ledger.LEDGER)).by_line
    for line in ("1", "2", "3+4", "5"):
        assert spent[line] == ledger.CAPS[line], line
    assert ledger.CAPS["6"] == Decimal("6.01") + Decimal("1.50")


def test_a_line_over_its_cap_is_printed_and_passes(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run_text(tmp_path, csv_of(FIRST, charge("1.30", line="1"))) == ledger.EXIT_OK
    out = capsys.readouterr().out
    pilot = next(line for line in out.splitlines() if "pilot" in line)
    assert "$  1.30 of $ 0.21" in pilot
    assert "OVER ITS CAP" in pilot


def test_lines_3_and_4_are_pooled(capsys: pytest.CaptureFixture[str]) -> None:
    rows = ledger.parse_ledger(
        csv_of(charge("5.00", line="3", provider="gpu"), charge("4.00", line="4", provider="gpu"))
    )
    summary = ledger.summarize(rows)
    assert summary.by_line["3+4"] == Decimal("9.00")
    code, lines = ledger.report(summary)
    assert code == ledger.EXIT_OK
    assert any("3+4" in line and "OVER ITS CAP" in line for line in lines)


def test_the_latest_balance_per_provider_is_shown() -> None:
    rows = ledger.parse_ledger(
        csv_of(
            "2026-12-06,balance,anthropic,,12.00,Console billing page,start",
            "2026-12-20,balance,anthropic,,4.50,Console billing page,after the test",
        )
    )
    _, lines = ledger.report(ledger.summarize(rows))
    shown = [line for line in lines if "balance" in line]
    assert shown == ["  balance  anthropic: $4.50 on 2026-12-20 (Console billing page)"]


def test_main_reads_the_given_ledger(tmp_path: Path) -> None:
    path = tmp_path / "other.csv"
    path.write_text(csv_of(FIRST), encoding="utf-8")
    assert ledger.main(["--ledger", str(path)]) == ledger.EXIT_OK


# --- step 7: the line names, the month_spend row and the append functions ------------


def test_the_line_names_for_1_and_7_match_the_cost_models_table() -> None:
    """Amendment item 6: the names changed to the table's own wording, so they cannot drift apart."""
    table = (ROOT / "docs/planning/03-COST-MODEL.md").read_text(encoding="utf-8")
    names = {
        line: re.sub(r"[*]", "", text).strip().lower()
        for line, text in re.findall(r"^\| (\d) \| ([^\n|]*) \|", table, re.M)
    }
    assert ledger.LINE_NAMES["1"] == "skeleton and pilot"
    assert ledger.LINE_NAMES["7"] == "outside reviews, pre-tag and pre-launch"
    assert names["1"].startswith(ledger.LINE_NAMES["1"])
    assert names["7"].startswith(ledger.LINE_NAMES["7"])


MONTH = "2026-12-10,month_spend,anthropic,,3.25,Console dashboard,read at the runner's prompt"


def test_a_month_spend_row_parses() -> None:
    (row,) = ledger.parse_ledger(csv_of(MONTH))
    assert (row.kind, row.provider, row.line, row.amount) == (
        "month_spend",
        "anthropic",
        "",
        Decimal("3.25"),
    )


@pytest.mark.parametrize(
    ("row", "message"),
    [
        ("2026-12-10,month_spend,anthropic,1,3.25,Console,x", "month_spend has no line"),
        ("2026-12-10,month_spend,openrouter,,3.25,Console,x", "Anthropic organization"),
        ("2026-12-10,month_spend,anthropic,,-3.25,Console,x", "amount"),
        ("2026-12-10,month_spend,anthropic,,3.25,,x", "source"),
    ],
    ids=["with-a-line", "other-provider", "negative", "no-source"],
)
def test_a_malformed_month_spend_row_fails(row: str, message: str) -> None:
    with pytest.raises(ledger.LedgerError, match=message):
        ledger.parse_ledger(csv_of(row))


def test_a_month_spend_is_a_reading_never_a_charge(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run_text(tmp_path, csv_of(FIRST, MONTH.replace("3.25", "500.00"))) == ledger.EXIT_OK
    out = capsys.readouterr().out
    assert "charges total $0.97" in out
    assert "month spend  anthropic: $500.00 on 2026-12-10" in out


def test_the_latest_month_spend_is_shown_beside_the_balances() -> None:
    rows = ledger.parse_ledger(
        csv_of(
            "2026-12-08,month_spend,anthropic,,1.00,Console,first",
            MONTH,
            "2026-12-11,balance,anthropic,,9.00,Console,b",
        )
    )
    summary = ledger.summarize(rows)
    assert summary.month_spends["anthropic"].amount == Decimal("3.25")
    assert summary.balances["anthropic"].amount == Decimal("9.00")
    _, lines = ledger.report(summary)
    assert [line for line in lines if "month spend" in line] == [
        "  month spend  anthropic: $3.25 on 2026-12-10 (Console dashboard)"
    ]
    assert [line for line in lines if line.startswith("  balance")] != []


def test_the_real_ledger_still_passes_make_ledger_check(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """What ``make ledger-check`` runs, on the committed ledger, after the new row kind and names."""
    assert ledger.main(["--ledger", str(ROOT / ledger.LEDGER)]) == ledger.EXIT_OK
    assert "charges total" in capsys.readouterr().out


def copy_of_the_real_ledger(tmp_path: Path) -> Path:
    """Tests append to a copy: the real ``docs/spend-ledger.csv`` is never touched by a test.

    The copy is the real file's **first three lines** (the header and Phase 0's two rows, 2026-12-02 and
    2026-12-05), in its own dialect. The ledger is append-only, so those lines never change; the rows real
    spend adds from Phase 1 step 9 on (2026-12-07) would move these tests' dates and totals.
    """
    lines = (ROOT / ledger.LEDGER).read_text(encoding="utf-8").splitlines(keepends=True)
    assert lines[0].startswith("date,kind,") and lines[1].startswith(
        "2026-12-02,charge,openrouter,"
    )
    assert lines[2].startswith("2026-12-05,balance,anthropic,")
    path = tmp_path / "ledger.csv"
    path.write_text("".join(lines[:3]), encoding="utf-8")
    return path


def test_append_charge_writes_one_row_and_the_ledger_still_parses(tmp_path: Path) -> None:
    path = copy_of_the_real_ledger(tmp_path)
    before = path.read_text(encoding="utf-8")
    row = ledger.append_charge(
        path,
        day=date(2026, 12, 8),
        provider="anthropic",
        line="1",
        amount=Decimal("0.01"),
        source="runner, billed usage",
        note="run dev-1; 2 billed replies",
    )
    after = path.read_text(encoding="utf-8")
    assert after.startswith(before)  # append only: nothing above was touched
    assert after[len(before) :] == (
        '2026-12-08,charge,anthropic,1,0.01,"runner, billed usage",run dev-1; 2 billed replies\n'
    )
    assert (row.kind, row.line, row.amount, row.number) == ("charge", "1", Decimal("0.01"), 4)
    assert ledger.summarize(ledger.read_rows(path)).by_line["1"] == Decimal("0.01")


def test_append_reading_writes_a_balance_and_a_month_spend_with_no_line(tmp_path: Path) -> None:
    path = copy_of_the_real_ledger(tmp_path)
    for kind, amount in (("balance", "10.80"), ("month_spend", "4.20")):
        ledger.append_reading(
            path,
            kind=kind,
            day=date(2026, 12, 8),
            provider="anthropic",
            amount=Decimal(amount),
            source="Console",
            note="typed",
        )
    rows = ledger.read_rows(path)
    assert [(r.kind, r.line, r.amount) for r in rows[-2:]] == [
        ("balance", "", Decimal("10.80")),
        ("month_spend", "", Decimal("4.20")),
    ]


def test_an_append_dated_before_the_last_row_is_refused_and_writes_nothing(tmp_path: Path) -> None:
    path = copy_of_the_real_ledger(tmp_path)  # its last row is dated 2026-12-05
    before = path.read_bytes()
    with pytest.raises(ledger.LedgerError, match="date order"):
        ledger.append_charge(
            path,
            day=date(2026, 12, 4),
            provider="anthropic",
            line="1",
            amount=Decimal("0.01"),
            source="s",
            note="n",
        )
    assert path.read_bytes() == before


def test_an_append_dated_the_same_day_as_the_last_row_is_allowed(tmp_path: Path) -> None:
    path = copy_of_the_real_ledger(tmp_path)
    ledger.append_charge(
        path,
        day=date(2026, 12, 5),
        provider="anthropic",
        line="1",
        amount=Decimal("0.01"),
        source="s",
        note="n",
    )
    assert ledger.read_rows(path)[-1].date == date(2026, 12, 5)


@pytest.mark.parametrize(
    "bad",
    [
        {"line": "11"},
        {"provider": "openai"},
        {"amount": Decimal("-1")},
        {"amount": Decimal("NaN")},
        {"source": ""},
    ],
    ids=["line", "provider", "negative", "nan", "no-source"],
)
def test_a_malformed_append_fails_loudly_and_writes_nothing(
    tmp_path: Path, bad: dict[str, object]
) -> None:
    path = copy_of_the_real_ledger(tmp_path)
    before = path.read_bytes()
    fields: dict[str, object] = {
        "day": date(2026, 12, 8),
        "provider": "anthropic",
        "line": "1",
        "amount": Decimal("0.01"),
        "source": "s",
        "note": "n",
    } | bad
    with pytest.raises(ledger.LedgerError):
        ledger.append_charge(path, **fields)  # type: ignore[arg-type]
    assert path.read_bytes() == before


def test_a_ledger_that_is_already_malformed_is_never_added_to(tmp_path: Path) -> None:
    path = tmp_path / "ledger.csv"
    path.write_text(csv_of(charge("1e2")), encoding="utf-8")
    before = path.read_bytes()
    with pytest.raises(ledger.LedgerError, match="amount"):
        ledger.append_charge(
            path,
            day=date(2026, 12, 20),
            provider="anthropic",
            line="1",
            amount=Decimal("0.01"),
            source="s",
            note="n",
        )
    assert path.read_bytes() == before


def test_a_reading_kind_must_be_a_reading(tmp_path: Path) -> None:
    path = copy_of_the_real_ledger(tmp_path)
    with pytest.raises(ledger.LedgerError, match="a reading is one of"):
        ledger.append_reading(
            path,
            kind="charge",
            day=date(2026, 12, 8),
            provider="anthropic",
            amount=Decimal("1"),
            source="s",
            note="n",
        )


def test_a_ledger_without_a_final_newline_is_appended_to_on_its_own_line(tmp_path: Path) -> None:
    path = tmp_path / "ledger.csv"
    path.write_text(csv_of(FIRST).rstrip("\n"), encoding="utf-8")
    ledger.append_charge(
        path,
        day=date(2026, 12, 8),
        provider="anthropic",
        line="1",
        amount=Decimal("0.01"),
        source="s",
        note="n",
    )
    assert [r.amount for r in ledger.read_rows(path)] == [Decimal("0.97"), Decimal("0.01")]


def test_a_note_with_a_comma_and_a_quote_round_trips(tmp_path: Path) -> None:
    path = copy_of_the_real_ledger(tmp_path)
    note = 'run "a", b; batch msgbatch_1'
    row = ledger.append_charge(
        path,
        day=date(2026, 12, 8),
        provider="anthropic",
        line="1",
        amount=Decimal("0.02"),
        source="s",
        note=note,
    )
    assert row.note == note
    assert ledger.read_rows(path)[-1].note == note


def test_read_rows_raises_for_a_missing_file(tmp_path: Path) -> None:
    with pytest.raises(ledger.LedgerError, match="cannot read"):
        ledger.read_rows(tmp_path / "nowhere.csv")
