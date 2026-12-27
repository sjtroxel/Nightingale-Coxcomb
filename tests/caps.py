"""The line caps as they were while the benchmark's phases ran (planning/03 §4 before 2026-12-27).

Lines 1 to 6 were closed that day at what they had spent, so nothing more can be charged to them. The tests of
the runner's checks need a line with room in it, so they run against the caps those phases had. The closed
caps themselves are tested in ``test_ledger.py`` and ``test_spend.py``.
"""

from __future__ import annotations

from decimal import Decimal

from nightingale_coxcomb import ledger

WHILE_OPEN: dict[str, Decimal] = ledger.CAPS | {
    "1": Decimal("1.25"),
    "2": Decimal("9.50"),
    "3+4": Decimal("8.00"),
    "5": Decimal("0.50"),
    "6": Decimal("8.50"),
}
