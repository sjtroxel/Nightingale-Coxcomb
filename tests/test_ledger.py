"""The spend ledger check, against the real ledger and against ledgers written by the tests."""

from __future__ import annotations

import re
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
    assert "charges total $0.97" in capsys.readouterr().out


def test_the_caps_match_the_cost_model() -> None:
    """The caps in code are 03 §4's, lines 3 and 4 pooled; a change to either side without the other fails."""
    table = (ROOT / "docs/planning/03-COST-MODEL.md").read_text(encoding="utf-8")
    caps = {
        line: Decimal(cap)
        for line, cap in re.findall(r"^\| (\d) \|[^\n]*\| \$[\d.]+ \| \$([\d.]+) \|$", table, re.M)
    }
    assert sorted(caps) == [str(n) for n in range(8)]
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


@pytest.mark.parametrize("line", ["", "8", "3+4", "-1", "two"])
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


def test_a_line_over_its_cap_is_printed_and_passes(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run_text(tmp_path, csv_of(FIRST, charge("1.30", line="1"))) == ledger.EXIT_OK
    out = capsys.readouterr().out
    pilot = next(line for line in out.splitlines() if "pilot" in line)
    assert "$  1.30 of $ 1.25" in pilot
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
