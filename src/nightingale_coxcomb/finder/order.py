"""The order the trials are explained in, so that stopping anywhere is safe (§9.5). Standard library only.

(1) trials of a treatment that take nobody over 30; (2) other studies with that limit; (3) trials of a
treatment that take nobody over 40; (4) the rest. Inside a group, the youngest upper limit first, then the
trial's number.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from nightingale_coxcomb.finder import rules

GROUPS = 4


def _group(study: rules.Study) -> int:
    def up_to(years: int) -> bool:
        return study.too_old is not None and study.too_old <= (years + 1) * rules.YEAR

    if up_to(30):
        return 1 if study.treats else 2
    return 3 if study.treats and up_to(40) else 4


def groups(studies: Mapping[str, dict[str, Any]], placed: Iterable[str]) -> list[list[str]]:
    """The four groups, in order. ``placed`` are the trials whose rules are on two lists."""
    read = [rules.read(studies[nct_id]) for nct_id in placed]
    built: list[list[rules.Study]] = [[] for _ in range(GROUPS)]
    for study in read:
        built[_group(study) - 1].append(study)
    no_limit = max((s.too_old for s in read if s.too_old is not None), default=0) + 1
    return [
        [s.nct_id for s in sorted(group, key=lambda s: (s.too_old or no_limit, s.nct_id))]
        for group in built
    ]
