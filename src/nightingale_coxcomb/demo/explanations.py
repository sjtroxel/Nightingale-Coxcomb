"""The checks on an explanation reply (Part B doc §8).

A failure means the explanation is not shown. A warning is marked on his sheet and he decides: a number that
is in neither the rule nor what it was given, a grade above 8, more than 80 words, or "the patient".

The "never" words are ``wording.check``'s, over the three parts as one entry in the site's own voice,
**except** its rule about the first "trial" on a page: that rule is a page's, and Phase 6 checks pages.

Standard library only.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from nightingale_coxcomb import wording
from nightingale_coxcomb.demo import reading
from nightingale_coxcomb.demo.judgments import whole_reply
from nightingale_coxcomb.demo.requests import DOES_NOT_APPLY, MAY_BE_IN_THE_WAY, NOT_SAID

PARTS = ("label", "means", "story", "ask")
MAX_WORDS = 80
MAX_GRADE = 8.0

_NUMBER = re.compile(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?")
_THE_PATIENT = re.compile(r"\bthe\s+patient\b", re.IGNORECASE)


@dataclass(frozen=True)
class Explained:
    """One line's explanation. ``failures`` empty means it passed; the parts are None if unreadable."""

    position: int
    failures: tuple[str, ...]
    means: str | None = None
    story: str | None = None
    ask: str | None = None
    warnings: tuple[str, ...] = ()
    grade: float | None = None

    @property
    def passed(self) -> bool:
        return not self.failures


def numbers(text: str) -> set[str]:
    """The digit strings in ``text``, thousands commas removed: "1,000" equals "1000"."""
    return {match.replace(",", "") for match in _NUMBER.findall(text)}


def never_words(text: str, where: str) -> list[str]:
    report = wording.check([wording.Entry(text=text, voice="own", where=where)])
    return [v.term for v in report.violations if v.term != wording.TRIAL]


def check_explanation(
    *,
    position: int,
    reply: Mapping[str, object] | None,
    model: str,
    label: str,
    timing: bool,
    sources: Sequence[str],
) -> Explained:
    """``label`` is the judgment's site label; ``sources`` are the texts its numbers may come from: the
    line, its headings and lead-ins, and the story."""
    value, why = whole_reply(reply, model)
    if why is not None:
        return Explained(position, (why,))
    if (
        not isinstance(value, Mapping)
        or set(value) != set(PARTS)
        or not all(isinstance(value[key], str) for key in PARTS)
    ):
        return Explained(position, ("the reply is not the JSON that was asked for",))
    means, story, ask = (str(value[key]).strip() for key in ("means", "story", "ask"))
    failures = []
    if str(value["label"]).casefold() != label.casefold():
        failures.append("label: not the one that was given")
    if not means:
        failures.append("means: blank")
    if not story:
        failures.append("story: blank")
    # Timing asks for a question only where the rule applies: "could a result change that?" about another
    # illness's rule is a question no family should be handed (dev-3).
    if not ask and (label in (MAY_BE_IN_THE_WAY, NOT_SAID) or (timing and label != DOES_NOT_APPLY)):
        failures.append("ask: blank where a question is needed")
    together = "\n".join(part for part in (means, story, ask) if part)
    failures += [f'never word "{term}"' for term in never_words(together, f"line {position}")]

    warnings = []
    unknown = sorted(numbers(together) - set().union(*(numbers(source) for source in sources)))
    if unknown:
        warnings.append(f"a number that is in none of its sources: {', '.join(unknown)}")
    parts = [part for part in (means, story, ask) if part]
    found = reading.pooled(parts)
    grade = reading.grade(found) if found.words else None
    if grade is not None and grade > MAX_GRADE:
        warnings.append(f"Flesch-Kincaid grade {grade:.1f}, above {MAX_GRADE:g}")
    if found.words > MAX_WORDS:
        warnings.append(f"{found.words} words, more than {MAX_WORDS}")
    if _THE_PATIENT.search(together):
        warnings.append('says "the patient"')
    return Explained(position, tuple(failures), means, story, ask, tuple(warnings), grade)
