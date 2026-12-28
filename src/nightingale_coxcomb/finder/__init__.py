"""The trial finder's code (Phase 6.5 IMPLEMENTATION doc §4).

A reader picks a cancer, an age and a state, and their own browser asks ClinicalTrials.gov. The rules that
decide what the page lists are here in Python and in ``web/src/site/finder/rules.ts``, and
``demo/finder/expected.json`` holds the two equal. The trials' pages are made in advance from a dated
snapshot. Standard library only.
"""

from __future__ import annotations

from nightingale_coxcomb.demo import DEMO_DIR, DemoError

FINDER_DIR = DEMO_DIR / "finder"


class FinderError(DemoError):
    """A check refused: nothing is guessed, and nothing more is written."""
