"""The spend ledger check: one ledger across every provider, read against the $30 limit.

``docs/spend-ledger.csv`` holds one row per event, in date order (Phase 0 IMPLEMENTATION doc, §7): each
charge with its budget line from ``docs/planning/03`` §4, and each balance read from an account. The $30 limit
and the $15 re-plan point are read against the charges' total, never against one account (``03`` §4.1, item
1).

The check fails if the total passes $30.00. At or above $15.00 it prints the re-plan line and passes, because
the re-plan point is a meeting, not a stop (``00`` §4, principle 11). A line over its own cap is printed and
passes: the per-line caps are soft (``09`` F1), and the re-plan point exists to catch an overrun. Checking the
ledger before a paid batch is the runner's job, from Phase 1.

Amounts are read as ``Decimal``, never ``float``. Standard library only.

Exit codes: 0 the ledger is good; 1 it is malformed or over $30; 2 it cannot be read.
"""

from __future__ import annotations

import argparse
import csv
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
KINDS = ("charge", "balance")
PROVIDERS = ("anthropic", "openrouter", "gpu")

HARD_LIMIT = Decimal("30.00")
REPLAN_POINT = Decimal("15.00")

# docs/planning/03 §4, the cap column. Lines 3 and 4 (the teacher's answers and the fine-tune, both GPU time)
# share one pooled cap of $8.00 (05; Phase 0 IMPLEMENTATION doc §7). tests/test_ledger.py reads 03's table and
# fails if these drift from it.
CAPS: dict[str, Decimal] = {
    "0": Decimal("0.97"),
    "1": Decimal("1.25"),
    "2": Decimal("13.00"),
    "3+4": Decimal("8.00"),
    "5": Decimal("0.50"),
    "6": Decimal("5.00"),
    "7": Decimal("1.25"),
}
LINE_NAMES = {
    "0": "outside review of 00-07",
    "1": "pilot",
    "2": "criterion test, three Claude arms",
    "3+4": "teacher answers and fine-tune GPU (pooled)",
    "5": "demo prompt development",
    "6": "demo, two Sonnet builds",
    "7": "pre-launch outside review",
}
POOLS = {"3": "3+4", "4": "3+4"}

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
    if kind == "charge" and line not in {"0", "1", "2", "3", "4", "5", "6", "7"}:
        raise LedgerError(f"{where}: a charge needs its 03 §4 line, 0 to 7 (found {line!r})")
    if kind == "balance" and line:
        raise LedgerError(f"{where}: a balance has no line (found {line!r})")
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


def summarize(rows: Sequence[Row]) -> Summary:
    by_line = dict.fromkeys(CAPS, Decimal("0"))
    balances: dict[str, Row] = {}
    for row in rows:
        if row.kind == "charge":
            by_line[POOLS.get(row.line, row.line)] += row.amount
        else:
            balances[row.provider] = row
    return Summary(sum(by_line.values(), Decimal("0")), by_line, balances)


def report(summary: Summary) -> tuple[int, list[str]]:
    """The exit code and the lines to print."""
    lines = [f"ledger: charges total ${summary.total:.2f} of the ${HARD_LIMIT:.2f} limit"]
    for key, cap in CAPS.items():
        spent = summary.by_line[key]
        flag = "  OVER ITS CAP (soft, 09 F1)" if spent > cap else ""
        lines.append(f"  line {key:<4} ${spent:>6.2f} of ${cap:>5.2f}  {LINE_NAMES[key]}{flag}")
    for provider, row in sorted(summary.balances.items()):
        lines.append(f"  balance  {provider}: ${row.amount:.2f} on {row.date} ({row.source})")
    if summary.total > HARD_LIMIT:
        lines.append(f"ledger FAILED: the total passes the ${HARD_LIMIT:.2f} hard limit (03 §4.1)")
        return EXIT_FAILED, lines
    if summary.total >= REPLAN_POINT:
        lines.append("RE-PLAN POINT REACHED ($15, 00 §4 principle 11)")
    return EXIT_OK, lines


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
