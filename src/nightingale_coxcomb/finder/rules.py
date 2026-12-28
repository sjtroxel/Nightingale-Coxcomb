"""What the finder lists, the same for every reader (§5.2). No model is involved.

``web/src/site/finder/rules.ts`` says the same in the reader's browser, and a test there holds it to
``demo/finder/expected.json``, which this module writes. Change both or neither.

An age is a whole number of years, because that is what a reader is asked for: a child of 1 is anywhere from
1 to nearly 2. So a trial is set aside for age only when no day of that year fits its limits. All of it is
integer arithmetic in minutes (a year is 365.25 days), so two languages cannot round differently.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from nightingale_coxcomb.demo import hard_rules
from nightingale_coxcomb.demo.ctgov import nct_id_of
from nightingale_coxcomb.finder import FinderError
from nightingale_coxcomb.finder.cancers import Cancer, Cancers, Group

AGES = range(22)  # 0 to 21, in whole years
ADULT = 18
YEAR = 525_960
_MINUTES = {
    "Year": YEAR,
    "Month": YEAR // 12,
    "Week": 10_080,
    "Day": 1_440,
    "Hour": 60,
    "Minute": 1,
}
_AGE = re.compile(r"([0-9]+) (Year|Month|Week|Day|Hour|Minute)s?")
COUNTRIES = ("United States", "Puerto Rico")  # ClinicalTrials.gov lists Puerto Rico as a country


class StudyError(FinderError):
    """A field a rule reads is malformed."""


@dataclass(frozen=True)
class Study:
    """What the rules read of one record."""

    nct_id: str
    titles: tuple[str, ...]
    conditions: tuple[str, ...]  # and keywords
    youngest: int | None  # the lowest age taken, in minutes
    too_old: int | None  # the first minute past the highest age taken
    states: tuple[str, ...]  # of the sites that are recruiting, in alphabetical order
    sites: int  # how many are recruiting in the United States
    treats: bool


def _limits(module: dict[str, Any], key: str, nct_id: str) -> tuple[int, int] | None:
    value = module.get(key)
    if value is None or value == "N/A":
        return None
    found = _AGE.fullmatch(value) if isinstance(value, str) else None
    if found is None:
        raise StudyError(f"{nct_id}: `{key}` is not a number and a unit of age, or N/A")
    unit = _MINUTES[found.group(2)]
    number = int(found.group(1))
    return number * unit, (number + 1) * unit


def _module(study: dict[str, Any], name: str, nct_id: str) -> dict[str, Any]:
    value = study["protocolSection"].get(name, {})
    if not isinstance(value, dict):
        raise StudyError(f"{nct_id}: `{name}` is not an object")
    return value


def read(study: dict[str, Any]) -> Study:
    nct_id = nct_id_of(study, "finder")
    eligibility = _module(study, "eligibilityModule", nct_id)
    low = _limits(eligibility, "minimumAge", nct_id)
    high = _limits(eligibility, "maximumAge", nct_id)
    locations = _module(study, "contactsLocationsModule", nct_id).get("locations", [])
    if not isinstance(locations, list) or not all(isinstance(site, dict) for site in locations):
        raise StudyError(f"{nct_id}: `locations` is not a list of objects")
    here = [
        site
        for site in locations
        if site.get("status") == "RECRUITING" and site.get("country") in COUNTRIES
    ]
    states = {
        site["country"] if site["country"] == "Puerto Rico" else site.get("state") for site in here
    }
    design = _module(study, "designModule", nct_id).get("designInfo", {})
    if not isinstance(design, dict):
        raise StudyError(f"{nct_id}: `designInfo` is not an object")
    return Study(
        nct_id=nct_id,
        titles=tuple(hard_rules.own_titles(study)),
        conditions=tuple(hard_rules.own_conditions(study)),
        youngest=None if low is None else low[0],
        too_old=None if high is None else high[1],
        states=tuple(sorted(state for state in states if isinstance(state, str))),
        sites=len(here),
        treats=design.get("primaryPurpose") == "TREATMENT",
    )


def _says_any(study: Study, phrases: tuple[str, ...]) -> bool:
    texts = [hard_rules.plain(text) for text in (*study.titles, *study.conditions)]
    return any(hard_rules.says(text, phrase) for text in texts for phrase in phrases)


def names(study: Study, cancer: Cancer) -> bool:
    """The trial's own title, conditions or keywords name the cancer."""
    if _says_any(study, cancer.names):
        return True
    return any(text.strip() in cancer.exact for text in study.conditions)


def names_group(study: Study, group: Group) -> bool:
    """They name the wider group. A trial that also names the cancer is in the first list, not this one."""
    return _says_any(study, group.wide)


def takes_age(study: Study, years: int) -> bool:
    """Some day of that year of life is within the trial's limits. A maximum of 17 years takes all of 17."""
    return (study.youngest is None or study.youngest < (years + 1) * YEAR) and (
        study.too_old is None or years * YEAR < study.too_old
    )


def adults_only(study: Study) -> bool:
    """Nobody under 18 is taken. The finder lists these from age 18, and has no page for them (§13.3)."""
    return study.youngest is not None and study.youngest >= ADULT * YEAR


def said_of(study: Study, listed: Cancers) -> dict[str, Any]:
    """Everything the rules say of one study: a row of ``expected.json``."""
    return {
        "named": [cancer.id for cancer in listed.cancers if names(study, cancer)],
        "wide": [group.id for group in listed.groups if names_group(study, group)],
        "ages": "".join("1" if takes_age(study, years) else "0" for years in AGES),
        "adults_only": adults_only(study),
        "states": list(study.states),
        "sites": study.sites,
        "treats": study.treats,
    }


def has_a_page(study: Study, listed: Cancers) -> bool:
    """The finder makes a page for a trial that names something listed, takes a child, and has a US site."""
    row = said_of(study, listed)
    return bool(row["named"] or row["wide"]) and study.sites > 0 and not adults_only(study)
