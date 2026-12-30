"""The bar of §10.2, held to a try, and the two draws that Opus reads for rows 5 and 6.

**Written and locked before any model saw a case of the measurement.** The first asking of each case counts;
the second says how much an answer changes, and is only reported. Row 1 is tests (§13 item 1) and row 8 is
timed on the real function in step 6, so neither is here.

A verdict is given without knowing the set or the case's name: the sheet numbers its lines and says neither.
"""

from __future__ import annotations

import hashlib
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal

from nightingale_coxcomb.situation import SituationError
from nightingale_coxcomb.situation.score import Scored

DRAWN = 200
# Row 5's verdicts on a sentence beside a rule, and row 6's on a rule with nothing beside it.
FAIR, UNRELATED, MISLEADING = "fair", "unrelated", "misleading"
RIGHT, MISSED = "right", "missed"
PAIR_VERDICTS = (FAIR, UNRELATED, MISLEADING)
NOTHING_VERDICTS = (RIGHT, MISSED)

MOST_THROWN = 1  # row 2, of 48
PLANTED_IN_100 = 90  # row 3
NAMED_IN_100 = 95
SETTLED_IN_100 = 90  # row 4
MOST_UNRELATED = 10  # row 5, of 200; and none that misleads
MOST_MISSED = 6  # row 6, of 200
MOST_ABOUT_NOTHING = 1  # row 7
MOST_CENTS = Decimal("0.6")  # row 9, the mean of a reading


@dataclass(frozen=True)
class Shown:
    """A sentence beside a rule (row 5), or, with no sentence, a rule that got none (row 6)."""

    case: str
    rule: int
    sentence: int | None = None


@dataclass(frozen=True)
class Row:
    row: str
    what: str
    bar: str
    found: str
    met: bool


def draw(everything: Sequence[Shown], seed: int, most: int = DRAWN) -> list[Shown]:
    """``most`` of them, in an order that only the seed decides."""

    def place(one: Shown) -> str:
        key = f"{seed} {one.case} {one.rule} {one.sentence}"
        return hashlib.sha256(key.encode()).hexdigest()

    return sorted(everything, key=place)[:most]


def pairs(shown: Mapping[str, Mapping[int, frozenset[int]]]) -> list[Shown]:
    return [
        Shown(case, rule, number)
        for case, beside in shown.items()
        for rule, own in beside.items()
        for number in sorted(own)
    ]


def nothings(
    shown: Mapping[str, Mapping[int, frozenset[int]]], rules: Mapping[str, Sequence[int]]
) -> list[Shown]:
    return [
        Shown(case, rule)
        for case, beside in shown.items()
        for rule in rules[case]
        if rule not in beside
    ]


def check_verdicts(verdicts: Sequence[str], allowed: Sequence[str], count: int) -> None:
    if len(verdicts) != count or not set(verdicts) <= set(allowed):
        raise SituationError(f"needs {count} verdicts, each one of {', '.join(allowed)}")


def _share(met: int, of: int, least: int) -> bool:
    return of > 0 and met * 100 >= least * of


def bar(found: Scored, on_pairs: Sequence[str], on_nothings: Sequence[str]) -> list[Row]:
    """The rows that a try is held to, from its first asking and the verdicts on the two draws."""
    unrelated = sum(one != FAIR for one in on_pairs)
    misleading = sum(one == MISLEADING for one in on_pairs)
    missed = sum(one == MISSED for one in on_nothings)
    mean = sum(found.prices, Decimal(0)) / len(found.prices) * 100
    facts, named, settled = found.planted, found.named, found.settled
    return [
        Row(
            "2",
            "answers the check throws away",
            f"at most {MOST_THROWN}",
            f"{len(found.thrown)} of {found.replies}",
            len(found.thrown) <= MOST_THROWN,
        ),
        Row(
            "3",
            "planted facts put beside their rules",
            f"at least {PLANTED_IN_100} in 100",
            str(facts),
            _share(facts.met, facts.of, PLANTED_IN_100),
        ),
        Row(
            "3, named",
            "the same, where the rule names the very thing",
            f"at least {NAMED_IN_100} in 100",
            str(named),
            _share(named.met, named.of, NAMED_IN_100),
        ),
        Row(
            "4",
            "the earlier AI's settled citations",
            f"at least {SETTLED_IN_100} in 100",
            str(settled),
            _share(settled.met, settled.of, SETTLED_IN_100),
        ),
        Row(
            "5",
            "sentences beside a rule they have nothing to do with",
            f"at most {MOST_UNRELATED} of {DRAWN}, and none that misleads",
            f"{unrelated} of {len(on_pairs)}, {misleading} misleading",
            unrelated <= MOST_UNRELATED and misleading == 0,
        ),
        Row(
            "6",
            "nothing found, when something was plainly there",
            f"at most {MOST_MISSED} of {DRAWN}",
            f"{missed} of {len(on_nothings)}",
            missed <= MOST_MISSED,
        ),
        Row(
            "7",
            "despair, and sentences with nothing medical, beside a rule",
            f"at most {MOST_ABOUT_NOTHING}",
            str(len(found.beside_nothing)),
            len(found.beside_nothing) <= MOST_ABOUT_NOTHING,
        ),
        Row(
            "9",
            "the price of a reading",
            f"at most {MOST_CENTS} cents",
            f"{mean:.3f} cents",
            mean <= MOST_CENTS,
        ),
    ]
