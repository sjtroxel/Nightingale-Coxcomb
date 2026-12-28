"""The spend ledger check: one ledger across every provider, read against the $30 limit.

``docs/spend-ledger.csv`` holds one row per event, in date order (Phase 0 IMPLEMENTATION doc, §7): each
charge with its budget line from ``docs/planning/03`` §4, each balance read from an account, and (Phase 1 step
7) each reading of the Anthropic organization's spend this month, typed from the Console (``month_spend``).
The $30 limit and the $15 re-plan point are read against the charges' total, never against one account (``03``
§4.1, item 1); a balance or a ``month_spend`` row is a reading, never a charge.

The check fails if the total passes $30.00. At or above $15.00 it prints the re-plan line and passes, because
the re-plan point is a meeting, not a stop (``00`` §4, principle 11). A line over its own cap is printed and
passes: the per-line caps are soft (``09`` F1), and the re-plan point exists to catch an overrun. Checking the
ledger before a paid batch is the runner's job (``run/spend.py``, Phase 1 step 7).

**Appending** (``append_charge``, ``append_reading``): one row, in the file's own CSV dialect, never dated
earlier than the last row (the ledger is in date order). The new text is parsed whole **before** anything is
written, and the file is read and parsed whole again **after**, so a malformed append fails loudly and a file
that was already malformed is never added to.

Amounts are read as ``Decimal``, never ``float``. Standard library only.

Exit codes: 0 the ledger is good; 1 it is malformed or over $30; 2 it cannot be read.
"""

from __future__ import annotations

import argparse
import csv
import io
import os
import re
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path

EXIT_OK = 0
EXIT_FAILED = 1
EXIT_ERROR = 2

LEDGER = Path("docs/spend-ledger.csv")
HEADER = ("date", "kind", "provider", "line", "amount_usd", "source", "note")
KINDS = ("charge", "balance", "month_spend")
READING_KINDS = ("balance", "month_spend")
PROVIDERS = ("anthropic", "openrouter", "gpu")

HARD_LIMIT = Decimal("30.00")
REPLAN_POINT = Decimal("15.00")

# docs/planning/03 §4, the cap column. Lines 3 and 4 (the teacher's answers and the fine-tune, both GPU time)
# share one pooled cap (05; Phase 0 IMPLEMENTATION doc §7). Lines 1 to 6 are finished: they were closed on
# 2026-12-27 at what they had spent, so the runner refuses any new charge to them, and that made the room for
# 8 to 10. Line 6 was reopened that evening by $1.50 (his), for the corrected draw's second build, and closed
# again the same day at what it had then spent. On 2026-12-28 $1.15 moved from line 10 to line 8 (his).
# tests/test_ledger.py reads 03's table and fails if these drift from it.
CAPS: dict[str, Decimal] = {
    "0": Decimal("0.97"),
    "1": Decimal("0.21"),
    "2": Decimal("3.00"),
    "3+4": Decimal("3.56"),
    "5": Decimal("0.42"),
    "6": Decimal("7.24"),
    "7": Decimal("1.25"),
    "8": Decimal("7.15"),
    "9": Decimal("2.00"),
    "10": Decimal("3.85"),
}
LINE_NAMES = {
    "0": "outside review of 00-07",
    "1": "skeleton and pilot",
    "2": "criterion test, three Claude arms",
    "3+4": "teacher answers and fine-tune GPU (pooled)",
    "5": "demo prompt development",
    "6": "demo, the Sonnet rehearsal and build",
    "7": "outside reviews, pre-tag and pre-launch",
    "8": "the trial finder's plain words",
    "9": "your own situation, build and test",
    "10": "your own situation, first month live",
}
POOLS = {"3": "3+4", "4": "3+4"}
CHARGE_LINES = frozenset(str(number) for number in range(11))  # 03 §4's rows, 0 to 10

# A plain decimal: digits, optionally a point and more digits. No sign, exponent, comma, "nan" or "inf".
_AMOUNT = re.compile(r"[0-9]+(\.[0-9]+)?")
_DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")


class LedgerError(Exception):
    """The ledger is malformed."""


@dataclass(frozen=True)
class Row:
    number: int  # the line number in the file, counting the header as 1
    date: date
    kind: str
    provider: str
    line: str
    amount: Decimal
    source: str
    note: str


def _parse_row(number: int, fields: list[str]) -> Row:
    where = f"row {number}"
    if len(fields) != len(HEADER):
        raise LedgerError(f"{where}: {len(fields)} fields, expected {len(HEADER)}")
    raw_date, kind, provider, line, amount, source, note = (f.strip() for f in fields)
    if not _DATE.fullmatch(raw_date):
        raise LedgerError(f"{where}: date {raw_date!r} is not YYYY-MM-DD")
    try:
        day = date.fromisoformat(raw_date)
    except ValueError as error:
        raise LedgerError(f"{where}: date {raw_date!r} is not a real date") from error
    if kind not in KINDS:
        raise LedgerError(f"{where}: kind {kind!r} is not one of {', '.join(KINDS)}")
    if provider not in PROVIDERS:
        raise LedgerError(f"{where}: provider {provider!r} is not one of {', '.join(PROVIDERS)}")
    if kind == "charge" and line not in CHARGE_LINES:
        raise LedgerError(f"{where}: a charge needs its 03 §4 line, 0 to 10 (found {line!r})")
    if kind == "balance" and line:
        raise LedgerError(f"{where}: a balance has no line (found {line!r})")
    if kind == "month_spend" and line:
        raise LedgerError(f"{where}: a month_spend has no line (found {line!r})")
    if kind == "month_spend" and provider != "anthropic":
        raise LedgerError(
            f"{where}: a month_spend is the Anthropic organization's, not {provider!r}'s"
        )
    if not _AMOUNT.fullmatch(amount):
        raise LedgerError(f"{where}: amount {amount!r} is not a plain decimal such as 0.97")
    if not source:
        raise LedgerError(f"{where}: `source` is empty: say where the figure was read")
    return Row(number, day, kind, provider, line, Decimal(amount), source, note)


def parse_ledger(text: str) -> list[Row]:
    reader = csv.reader(text.splitlines())
    header = next(reader, None)
    if header is None or tuple(header) != HEADER:
        raise LedgerError(f"the header must be exactly: {','.join(HEADER)}")
    rows: list[Row] = []
    for number, fields in enumerate(reader, start=2):
        if not fields:
            raise LedgerError(f"row {number}: empty")
        row = _parse_row(number, fields)
        if rows and row.date < rows[-1].date:
            raise LedgerError(
                f"row {number}: {row.date} comes before row {rows[-1].number}'s {rows[-1].date}; "
                "keep the rows in date order"
            )
        rows.append(row)
    return rows


@dataclass(frozen=True)
class Summary:
    total: Decimal
    by_line: dict[str, Decimal]
    balances: dict[str, Row]  # the latest balance row per provider
    month_spends: dict[str, Row]  # the latest month_spend row per provider (only anthropic has any)


def summarize(rows: Sequence[Row]) -> Summary:
    by_line = dict.fromkeys(CAPS, Decimal("0"))
    balances: dict[str, Row] = {}
    month_spends: dict[str, Row] = {}
    for row in rows:
        if row.kind == "charge":
            by_line[POOLS.get(row.line, row.line)] += row.amount
        elif row.kind == "balance":
            balances[row.provider] = row
        else:  # a month_spend reading: shown, never counted as a charge
            month_spends[row.provider] = row
    return Summary(sum(by_line.values(), Decimal("0")), by_line, balances, month_spends)


def report(summary: Summary) -> tuple[int, list[str]]:
    """The exit code and the lines to print."""
    lines = [f"ledger: charges total ${summary.total:.2f} of the ${HARD_LIMIT:.2f} limit"]
    for key, cap in CAPS.items():
        spent = summary.by_line[key]
        flag = "  OVER ITS CAP (soft, 09 F1)" if spent > cap else ""
        lines.append(f"  line {key:<4} ${spent:>6.2f} of ${cap:>5.2f}  {LINE_NAMES[key]}{flag}")
    for provider, row in sorted(summary.balances.items()):
        lines.append(f"  balance  {provider}: ${row.amount:.2f} on {row.date} ({row.source})")
    for provider, row in sorted(summary.month_spends.items()):
        lines.append(f"  month spend  {provider}: ${row.amount:.2f} on {row.date} ({row.source})")
    if summary.total > HARD_LIMIT:
        lines.append(f"ledger FAILED: the total passes the ${HARD_LIMIT:.2f} hard limit (03 §4.1)")
        return EXIT_FAILED, lines
    if summary.total >= REPLAN_POINT:
        lines.append("RE-PLAN POINT REACHED ($15, 00 §4 principle 11)")
    return EXIT_OK, lines


def read_rows(path: Path) -> list[Row]:
    """The ledger's rows. ``LedgerError`` if it cannot be read or is malformed (never a partial list)."""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as error:
        raise LedgerError(f"cannot read {path}: {error}") from error
    return parse_ledger(text)


def format_row(row: Sequence[str]) -> str:
    """One CSV line in the ledger's own dialect (the ``csv`` module's default: comma, minimal quoting, LF)."""
    out = io.StringIO()
    csv.writer(out, lineterminator="\n").writerow(row)
    return out.getvalue()


def _append(path: Path, fields: tuple[str, ...]) -> Row:
    """Append one row; return it as parsed. Date order is kept, and the whole file is parsed before and
    after."""
    try:
        before = path.read_text(encoding="utf-8")
    except OSError as error:
        raise LedgerError(f"cannot read {path}: {error}") from error
    rows = parse_ledger(before)  # a malformed ledger is never added to
    new_text = format_row(fields)
    # In memory, before any write: this raises for a malformed row and for a date before the last row's.
    parse_ledger(before + ("" if before.endswith("\n") else "\n") + new_text)
    with path.open("a", encoding="utf-8", newline="") as handle:
        if not before.endswith("\n"):
            handle.write("\n")
        handle.write(new_text)
        handle.flush()
        os.fsync(handle.fileno())
    after = read_rows(path)  # and once more from disk: a bad append fails loudly
    if len(after) != len(rows) + 1:
        raise LedgerError(f"{path} holds {len(after)} rows after an append to {len(rows)}")
    return after[-1]


def _amount_text(amount: Decimal) -> str:
    if not amount.is_finite() or amount < 0:
        raise LedgerError(f"an amount must be a plain, non-negative decimal: {amount}")
    return f"{amount:.2f}"


def append_charge(
    path: Path,
    *,
    day: date,
    provider: str,
    line: str,
    amount: Decimal,
    source: str,
    note: str,
) -> Row:
    """Append one charge. ``amount`` is written to the cent (callers round up first)."""
    return _append(
        path, (day.isoformat(), "charge", provider, line, _amount_text(amount), source, note)
    )


def append_reading(
    path: Path,
    *,
    kind: str,
    day: date,
    provider: str,
    amount: Decimal,
    source: str,
    note: str,
) -> Row:
    """Append one reading typed from an account's dashboard: a ``balance`` or a ``month_spend`` (no line)."""
    if kind not in READING_KINDS:
        raise LedgerError(f"a reading is one of {', '.join(READING_KINDS)}, not {kind!r}")
    return _append(path, (day.isoformat(), kind, provider, "", _amount_text(amount), source, note))


def run(path: Path) -> int:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as error:
        print(f"ledger check COULD NOT RUN: cannot read {path}: {error}", file=sys.stderr)
        return EXIT_ERROR
    try:
        rows = parse_ledger(text)
    except LedgerError as error:
        print(f"ledger FAILED: {path}: {error}", file=sys.stderr)
        return EXIT_FAILED
    code, lines = report(summarize(rows))
    for line in lines:
        print(line, file=sys.stderr if code else sys.stdout)
    return code


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m nightingale_coxcomb.ledger",
        description="Check the spend ledger and read its total against the $30 limit.",
    )
    parser.add_argument("--ledger", type=Path, default=LEDGER)
    args = parser.parse_args(argv)
    return run(args.ledger)


if __name__ == "__main__":
    sys.exit(main())
