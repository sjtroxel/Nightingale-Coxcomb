"""``finder/rules.py``. web/src/site/finder/rules.test.ts holds the browser's copy to the same answers."""

from __future__ import annotations

from typing import Any

import pytest

from nightingale_coxcomb.demo import ctgov, hard_rules
from nightingale_coxcomb.demo.settings import load_settings
from nightingale_coxcomb.finder import rules
from nightingale_coxcomb.finder.cancers import load_cancers
from tests.demo.builders import study

LISTED = load_cancers()
CANCER = {cancer.id: cancer for cancer in LISTED.cancers}


def ages(minimum: str | None, maximum: str | None) -> list[int]:
    read = rules.read(study(minimum=minimum, maximum=maximum))
    return [years for years in rules.AGES if rules.takes_age(read, years)]


@pytest.mark.parametrize(
    ("minimum", "maximum", "taken"),
    [
        ("18 Months", "3 Years", [1, 2, 3]),
        ("12 Months", "17 Months", [1]),
        ("365 Days", "1 Year", [0, 1]),  # a day short of 365.25
        (None, "6 Months", [0]),
        ("21 Years", None, [21]),
        ("22 Years", "90 Years", []),
        ("N/A", "N/A", list(rules.AGES)),
    ],
)
def test_an_age_is_set_aside_only_when_no_day_of_it_fits(
    minimum: str | None, maximum: str | None, taken: list[int]
) -> None:
    assert ages(minimum, maximum) == taken


@pytest.mark.parametrize(
    ("condition", "cancer", "is_named"),
    [
        ("Non-Hodgkin Lymphoma", "hodgkin", False),
        ("Non-Hodgkin Lymphoma", "nhl", True),
        ("Hodgkin and Non-Hodgkin Lymphoma", "hodgkin", True),
        ("Non-Rhabdomyosarcoma Soft Tissue Sarcoma", "rms", False),
        ("Non-Rhabdomyosarcoma Soft Tissue Sarcoma", "sts", True),
        ("ALL", "all", True),
        ("All", "all", False),
        ("Pediatric ALL", "all", False),
    ],
)
def test_naming_a_cancer(condition: str, cancer: str, is_named: bool) -> None:
    read = rules.read(study(title="An invented study", conditions=[condition]))
    assert rules.names(read, CANCER[cancer]) == is_named


def test_who_is_only_for_adults_and_what_has_a_page() -> None:
    def read(**change: Any) -> rules.Study:
        return rules.read(study(**{"conditions": ["Neuroblastoma"], **change}))

    assert rules.adults_only(read(minimum="18 Years"))
    assert not rules.adults_only(read(minimum="17 Years"))
    assert not rules.adults_only(read(minimum=None))
    assert rules.has_a_page(read(minimum="1 Year"), LISTED)
    assert not rules.has_a_page(read(minimum="18 Years"), LISTED)
    assert not rules.has_a_page(read(minimum="1 Year", conditions=["Asthma"]), LISTED)
    assert not rules.has_a_page(read(minimum="1 Year", locations=[]), LISTED)


def test_puerto_rico_is_listed_with_the_states_and_other_countries_are_not() -> None:
    def site(country: str, state: str | None, status: str = "RECRUITING") -> dict[str, Any]:
        return {"country": country, "state": state, "status": status, "city": "x", "facility": "y"}

    record = study()
    record["protocolSection"]["contactsLocationsModule"]["locations"] = [
        site("United States", "Ohio"),
        site("United States", "Iowa", "COMPLETED"),
        site("Puerto Rico", None),
        site("Canada", "Ontario"),
    ]
    read = rules.read(record)
    assert (read.states, read.sites) == (("Ohio", "Puerto Rico"), 2)


def test_a_malformed_field_is_refused_by_name() -> None:
    with pytest.raises(rules.StudyError, match="NCT00000001: `minimumAge`"):
        rules.read(study(minimum="six"))


def test_on_the_four_stories_the_finder_says_what_phase_5_says() -> None:
    settings = load_settings()
    folder = ctgov.latest_snapshot()
    assert folder is not None
    snapshot = ctgov.load_snapshot(folder)
    for story in settings.stories:
        for record in snapshot.studies[story.id]:
            read = rules.read(record)
            ours = (
                rules.takes_age(read, story.age_years),
                rules.names(read, CANCER[story.id]),
                read.sites > 0,
            )
            theirs = tuple(rule(record, story, settings) is None for _, rule in hard_rules.RULES)
            assert ours == theirs, read.nct_id
