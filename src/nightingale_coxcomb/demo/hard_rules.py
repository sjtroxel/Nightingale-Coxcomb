"""The hard rules, in code (Part A IMPLEMENTATION doc §9.1): which recruiting trials a story is shown.

Every failing rule is recorded with words the site can show, not only the first. A field that is present and
not of the expected form is refused, naming the study and the field, never guessed. No model is involved.

Each rule is a function ``(study, story, settings)`` that returns None when the study passes, else the words.
They are listed in ``RULES`` in the order they apply.
"""

from __future__ import annotations

import calendar
import datetime
import re
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from nightingale_coxcomb.demo import DemoError, splitter
from nightingale_coxcomb.demo.ctgov import nct_id_of
from nightingale_coxcomb.demo.settings import Settings, Story

_AGE = re.compile(r"([0-9]+) (Year|Month|Week|Day|Hour|Minute)s?")
_SITE_FIELDS = ("facility", "city", "state", "status")  # never a contact field

NO_US_SITE = "no US site is recruiting"
NOT_PLACEABLE = (
    "its rules aren't separated into the trial's own inclusion and exclusion lists, "
    "so this site can't read it rule by rule"
)


class RuleError(DemoError):
    """A field a rule reads is malformed."""


def _malformed(nct_id: str, name: str, wanted: str) -> RuleError:
    return RuleError(f"{nct_id}: `{name}` is not {wanted}")


def _table(parent: dict[str, Any], key: str, nct_id: str, name: str) -> dict[str, Any]:
    """A nested object; an absent one is empty."""
    value = parent.get(key, {})
    if not isinstance(value, dict):
        raise _malformed(nct_id, name, "an object")
    return value


def _tables(parent: dict[str, Any], key: str, nct_id: str, name: str) -> list[dict[str, Any]]:
    """A list of objects; an absent one is empty."""
    value = parent.get(key, [])
    if not isinstance(value, list) or not all(isinstance(item, dict) for item in value):
        raise _malformed(nct_id, name, "a list of objects")
    return value


def _text(table: dict[str, Any], key: str, nct_id: str, name: str) -> str | None:
    """A string field, or None when absent."""
    if key not in table:
        return None
    value = table[key]
    if not isinstance(value, str):
        raise _malformed(nct_id, name, "a string")
    return value


def _protocol(study: dict[str, Any], nct_id: str) -> dict[str, Any]:
    return _table(study, "protocolSection", nct_id, "protocolSection")


# --- rule 1: age -------------------------------------------------------------


@dataclass(frozen=True)
class Limit:
    number: int
    unit: str  # "year", "month", "week", "day", "hour" or "minute"
    written: str  # as the record has it, lower-case


def birth_date(reference: datetime.date, years: int, months: int) -> datetime.date:
    """``reference`` minus the years and months, by calendar; a day the month lacks is its last day."""
    index = reference.year * 12 + (reference.month - 1) - (years * 12 + months)
    year, month = index // 12, index % 12 + 1
    return datetime.date(year, month, min(reference.day, calendar.monthrange(year, month)[1]))


def age_in(unit: str, story: Story, reference: datetime.date) -> int:
    """The story's age in completed units of ``unit``."""
    if unit == "year":
        return story.age_years
    if unit == "month":
        return story.age_years * 12 + story.age_months
    days = (reference - birth_date(reference, story.age_years, story.age_months)).days
    return {"week": days // 7, "day": days, "hour": days * 24, "minute": days * 24 * 60}[unit]


def _limit(module: dict[str, Any], key: str, nct_id: str) -> Limit | None:
    name = f"eligibilityModule.{key}"
    value = _text(module, key, nct_id, name)
    if value is None or value == "N/A":
        return None
    found = _AGE.fullmatch(value)
    if found is None:
        raise _malformed(nct_id, name, "a number and a unit of age, or N/A")
    return Limit(int(found.group(1)), found.group(2).lower(), value.lower())


def age_rule(study: dict[str, Any], story: Story, settings: Settings) -> str | None:
    nct_id = nct_id_of(study, "age rule")
    module = _table(_protocol(study, nct_id), "eligibilityModule", nct_id, "eligibilityModule")
    low = _limit(module, "minimumAge", nct_id)
    high = _limit(module, "maximumAge", nct_id)
    reference = settings.age_reference_date
    passes = (low is None or low.number <= age_in(low.unit, story, reference)) and (
        high is None or age_in(high.unit, story, reference) <= high.number
    )
    if passes:
        return None
    if low is not None and high is not None:
        return f"open to ages {low.written} to {high.written}"
    if low is not None:
        return f"open to ages {low.written} and older"
    assert high is not None  # a study with no limit passes
    return f"open to ages up to {high.written}"


# --- rule 2: the trial names the cancer ------------------------------------------
#
# *Changed 2026-12-27 (Phase 6.5 IMPLEMENTATION doc §3 item 1 and D6):* until then NLM's index decided (Part A
# doc D2). Measured on the live data, it hid trials that name the cancer ("B-cell ALL" is filed under Burkitt
# lymphoma) and passed trials that do not (Ewing sarcoma sits under osteosarcoma, and "Pediatric ALL", meaning
# all children, is filed as leukemia). The old rule is in git at ``b5c71c8``.
#
# *Corrected 2026-12-28 (its §13.2):* a name right after "non" does not count ("non-Hodgkin lymphoma" does
# not name Hodgkin lymphoma), and an exact name counts only as a whole condition or keyword, in the trial's
# own capitals: "ALL" is the leukemia; "All" and "Pediatric ALL" are not.


def plain(text: str) -> str:
    """Lower case, every run of anything but ``a-z`` and ``0-9`` one space, a space at each end."""
    return f" {re.sub(r'[^a-z0-9]+', ' ', text.lower()).strip()} "


def says(text: str, name: str) -> bool:
    """A text ``plain`` wrote holds the name as whole words, somewhere other than right after "non"."""
    return re.search(rf"(?<! non) {re.escape(name)} ", text) is not None


def own_titles(study: dict[str, Any]) -> list[str]:
    """What the trial calls itself."""
    nct_id = nct_id_of(study, "own words")
    protocol = _protocol(study, nct_id)
    identification = _table(protocol, "identificationModule", nct_id, "identificationModule")
    found = [
        _text(identification, key, nct_id, f"identificationModule.{key}")
        for key in ("briefTitle", "officialTitle")
    ]
    return [text for text in found if text is not None]


def own_conditions(study: dict[str, Any]) -> list[str]:
    """What the trial says it studies: its conditions and keywords."""
    nct_id = nct_id_of(study, "own words")
    module = _table(_protocol(study, nct_id), "conditionsModule", nct_id, "conditionsModule")
    found: list[str] = []
    for key in ("conditions", "keywords"):
        value = module.get(key, [])
        if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
            raise _malformed(nct_id, f"conditionsModule.{key}", "a list of strings")
        found += value
    return found


def condition_rule(study: dict[str, Any], story: Story, settings: Settings) -> str | None:
    """The trial's own title, conditions or keywords name the story's cancer, as whole words."""
    conditions = own_conditions(study)
    texts = [plain(text) for text in (*own_titles(study), *conditions)]
    if any(says(text, name) for name in story.names for text in texts):
        return None
    if any(text.strip() in story.exact for text in conditions):
        return None
    return f"it doesn't name {story.display_name} in its title, conditions or keywords"


# --- rule 3: a US site recruiting (planning/08 M9) ---------------------------


def us_sites(study: dict[str, Any]) -> list[dict[str, str | None]]:
    """Every US location's facility, city, state and status, in the record's order. Nothing else."""
    nct_id = nct_id_of(study, "US sites")
    module = _table(
        _protocol(study, nct_id), "contactsLocationsModule", nct_id, "contactsLocationsModule"
    )
    sites = []
    for location in _tables(module, "locations", nct_id, "contactsLocationsModule.locations"):
        if _text(location, "country", nct_id, "locations.country") != "United States":
            continue
        sites.append(
            {key: _text(location, key, nct_id, f"locations.{key}") for key in _SITE_FIELDS}
        )
    return sites


def us_site_rule(study: dict[str, Any], story: Story, settings: Settings) -> str | None:
    """At least one US location whose own status is RECRUITING; the study's overall status is not read."""
    if any(site["status"] == "RECRUITING" for site in us_sites(study)):
        return None
    return NO_US_SITE


# --- rule 4: the rules can be placed (D5) ------------------------------------


def placeable_rule(study: dict[str, Any], story: Story, settings: Settings) -> str | None:
    """The splitter places every rule on the inclusion or the exclusion list, and finds at least one."""
    nct_id = nct_id_of(study, "placeable rule")
    module = _table(_protocol(study, nct_id), "eligibilityModule", nct_id, "eligibilityModule")
    name = "eligibilityModule.eligibilityCriteria"
    block = _text(module, "eligibilityCriteria", nct_id, name)
    if block is None:
        return NOT_PLACEABLE
    found = splitter.split(block)
    if not splitter.placeable(found) or not any(unit.kind == splitter.RULE for unit in found.units):
        return NOT_PLACEABLE
    return None


# --- all of them -------------------------------------------------------------

Rule = Callable[[dict[str, Any], Story, Settings], str | None]

# Rule 4 applies only under a splitter lock that matches (``selection.py`` chooses the tuple and writes
# ``rules_applied`` from it). It is last, so its count shows apart from the other three.
RULES: tuple[tuple[int, Rule], ...] = ((1, age_rule), (2, condition_rule), (3, us_site_rule))
RULES_WITH_SPLITTER: tuple[tuple[int, Rule], ...] = (*RULES, (4, placeable_rule))


@dataclass(frozen=True)
class Judged:
    nct_id: str
    brief_title: str
    reasons: tuple[tuple[int, str], ...]  # (rule, words), in rule order; empty when it passed
    us_sites: tuple[dict[str, str | None], ...]

    @property
    def passed(self) -> bool:
        return not self.reasons


def judge(
    study: dict[str, Any],
    story: Story,
    settings: Settings,
    rules: tuple[tuple[int, Rule], ...] = RULES,
) -> Judged:
    nct_id = nct_id_of(study, "selection")
    identification = _table(
        _protocol(study, nct_id), "identificationModule", nct_id, "identificationModule"
    )
    title = _text(identification, "briefTitle", nct_id, "identificationModule.briefTitle")
    if not title:
        raise _malformed(nct_id, "identificationModule.briefTitle", "present")
    reasons = tuple(
        (number, words)
        for number, rule in rules
        if (words := rule(study, story, settings)) is not None
    )
    return Judged(nct_id, title, reasons, tuple(us_sites(study)))
