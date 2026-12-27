"""The hard rules and the splitter over the committed snapshot's own records (Part A IMPLEMENTATION doc §9.2).

Records are read from ``demo/snapshot/2026-12-21/`` in place, by NCT ID. A dated snapshot never changes, so
the expected words were worked out by hand from the fields named here. No assertion prints a trial's text.
"""

from __future__ import annotations

from typing import Any

import pytest

from nightingale_coxcomb.demo import ctgov, hard_rules, known_answer, splitter
from tests.demo.builders import ROOT, real_settings

SETTINGS = real_settings()
FOLDER = ROOT / "demo" / "snapshot" / "2026-12-21"
Studies = dict[str, dict[str, dict[str, Any]]]


@pytest.fixture(scope="module")
def snapshot() -> ctgov.Snapshot:
    return ctgov.load_snapshot(FOLDER)


@pytest.fixture(scope="module")
def studies(snapshot: ctgov.Snapshot) -> Studies:
    return {
        story_id: {ctgov.nct_id_of(study, "test"): study for study in found}
        for story_id, found in snapshot.studies.items()
    }


# The stories: all 4 years 5 months, medullo 9 years 2 months, nb 6 years 10 months, osteo 15 years 7 months.
@pytest.mark.parametrize(
    ("story_id", "nct_id", "minimum", "maximum", "words"),
    [
        # Years, on each side of a boundary.
        ("all", "NCT07203742", "4 Years", "12 Years", None),
        ("all", "NCT07522905", "5 Years", "12 Years", "open to ages 5 years to 12 years"),
        ("osteo", "NCT07662239", "15 Years", "39 Years", None),
        ("osteo", "NCT04515459", "16 Years", None, "open to ages 16 years and older"),
        ("nb", "NCT06942039", None, "6 Years", None),  # 6 years 10 months is still 6
        ("all", "NCT05327894", "1 Day", "1 Year", "open to ages 1 day to 1 year"),
        # Every other unit.
        ("medullo", "NCT05535166", None, "59 Months", "open to ages up to 59 months"),
        ("all", "NCT06395103", "6 Months", "25 Years", None),
        ("all", "NCT06529575", "4 Weeks", "18 Years", None),
        ("nb", "NCT01109394", "2 Weeks", None, None),
        ("all", "NCT06124157", "366 Days", "46 Years", None),
        ("all", "NCT05029531", "1 Day", "365 Days", "open to ages 1 day to 365 days"),
        ("all", "NCT06938009", "24 Hours", "18 Years", None),
        ("nb", "NCT03382158", "0 Minutes", "100 Years", None),
        # No limit at all.
        ("all", "NCT05326919", None, None, None),
    ],
)
def test_age(
    studies: Studies,
    story_id: str,
    nct_id: str,
    minimum: str | None,
    maximum: str | None,
    words: str | None,
) -> None:
    record = studies[story_id][nct_id]
    module = record["protocolSection"]["eligibilityModule"]
    assert (module.get("minimumAge"), module.get("maximumAge")) == (minimum, maximum)
    assert hard_rules.age_rule(record, SETTINGS.story(story_id), SETTINGS) == words


@pytest.mark.parametrize(
    ("story_id", "nct_id", "names_it"),
    [
        ("all", "NCT04546399", True),  # B-cell ALL, which NLM files under Burkitt lymphoma
        ("all", "NCT04276870", True),  # no index at all
        ("all", "NCT07159620", False),  # a T-cell leukemia of adults, filed under a parent term
        ("all", "NCT06529575", False),  # "Pediatric ALL": a skin color and oxygen sensor study
        ("all", "NCT02990572", False),  # "All": an Amish and Mennonite registry
        ("osteo", "NCT07188532", False),  # Ewing sarcoma, which NLM files under osteosarcoma
        ("osteo", "NCT06892678", True),
    ],
)
def test_the_trials_own_words_not_the_index(
    studies: Studies, story_id: str, nct_id: str, names_it: bool
) -> None:
    words = hard_rules.condition_rule(studies[story_id][nct_id], SETTINGS.story(story_id), SETTINGS)
    assert (words is None) == names_it


@pytest.mark.parametrize(
    ("story_id", "nct_id", "recruiting", "us_sites", "abroad"),
    [
        ("all", "NCT06051409", 0, 16, True),  # every US site "NOT_YET_RECRUITING"
        ("all", "NCT05929976", 0, 1, True),
        ("medullo", "NCT04978727", 1, 13, False),  # one open among 13
        ("all", "NCT05322850", 1, 4, None),
    ],
)
def test_us_sites(
    studies: Studies,
    story_id: str,
    nct_id: str,
    recruiting: int,
    us_sites: int,
    abroad: bool | None,
) -> None:
    record = studies[story_id][nct_id]
    sites = hard_rules.us_sites(record)
    assert len(sites) == us_sites
    assert sum(site["status"] == "RECRUITING" for site in sites) == recruiting
    if abroad is not None:
        locations = record["protocolSection"]["contactsLocationsModule"]["locations"]
        assert abroad == any(
            item["country"] != "United States" and item.get("status") == "RECRUITING"
            for item in locations
        )
    words = hard_rules.us_site_rule(record, SETTINGS.story(story_id), SETTINGS)
    assert words == (None if recruiting else "no US site is recruiting")


def test_the_splitter_loses_nothing_of_any_record(snapshot: ctgov.Snapshot) -> None:
    """§11.1: every non-blank character of every block is in exactly one unit, in order."""
    blocks = known_answer.blocks(snapshot)
    assert len(blocks) > 700
    lost = []
    for nct_id, block in blocks.items():
        taken = [
            index
            for unit in splitter.split(block).units
            for index in range(unit.start, unit.end)
            if not block[index].isspace()
        ]
        if taken != [index for index, char in enumerate(block) if not char.isspace()]:
            lost.append(nct_id)
    assert lost == []


def test_each_cohorts_rules_carry_their_own_cohort(snapshot: ctgov.Snapshot) -> None:
    """NCT04696029, a medulloblastoma trial: v2 put Cohort 2's rules under Cohort 1's name (§13)."""
    found = splitter.split(known_answer.blocks(snapshot)["NCT04696029"])
    text = {unit.position: unit.text for unit in found.units}
    cohorts = [
        [text[at][:8] for at in unit.lead_ins if text[at].startswith("Cohort")]
        for unit in found.units
        if unit.kind == splitter.RULE and unit.lead_ins and text[unit.lead_ins[0]].startswith("2.")
    ]
    assert cohorts == [["Cohort 1"]] * 3 + [["Cohort 2"]] * 3 + [[]]
