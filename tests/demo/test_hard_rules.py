"""Rules 1-3 over invented records: every boundary, every unit, and every refusal."""

from __future__ import annotations

import datetime
import json
from typing import Any

import pytest

from nightingale_coxcomb import wording
from nightingale_coxcomb.demo import hard_rules
from nightingale_coxcomb.demo.settings import Story
from tests.demo.builders import US, real_settings, study

SETTINGS = real_settings()
ALL = SETTINGS.story("all")  # 4 years 5 months on 2026-12-21: born 2022-07-21
NB = SETTINGS.story("nb")

# Its age in completed units of each unit, worked out by hand: 2022-07-21 to 2026-12-21 is 1,614 days.
AGES = {"Year": 4, "Month": 53, "Week": 230, "Day": 1614, "Hour": 38736, "Minute": 2324160}


def test_the_birth_date_and_the_age_in_each_unit() -> None:
    reference = SETTINGS.age_reference_date
    assert hard_rules.birth_date(reference, 4, 5) == datetime.date(2022, 7, 21)
    assert hard_rules.birth_date(datetime.date(2026, 3, 31), 0, 1) == datetime.date(2026, 2, 28)
    assert hard_rules.birth_date(datetime.date(2026, 1, 15), 0, 1) == datetime.date(2025, 12, 15)
    for unit, number in AGES.items():
        assert hard_rules.age_in(unit.lower(), ALL, reference) == number, unit


@pytest.mark.parametrize("unit", AGES)
@pytest.mark.parametrize("plural", ["", "s"])
def test_each_limit_at_its_boundary(unit: str, plural: str) -> None:
    age = AGES[unit]
    written = f"{unit}{plural}"

    def passes(minimum: int | None = None, maximum: int | None = None) -> bool:
        record = study(
            minimum=None if minimum is None else f"{minimum} {written}",
            maximum=None if maximum is None else f"{maximum} {written}",
        )
        return hard_rules.age_rule(record, ALL, SETTINGS) is None

    assert passes(minimum=age - 1) and passes(minimum=age) and not passes(minimum=age + 1)
    assert passes(maximum=age + 1) and passes(maximum=age) and not passes(maximum=age - 1)
    assert passes(minimum=age, maximum=age)


def test_a_maximum_in_years_admits_the_whole_year() -> None:
    teen = Story("x", "q", ("t",), (), ("NCT00000009",), "d", "r", 18, 11)
    assert hard_rules.age_rule(study(maximum="18 Years"), teen, SETTINGS) is None
    assert hard_rules.age_rule(study(maximum="17 Years"), teen, SETTINGS) is not None


@pytest.mark.parametrize("value", [None, "N/A"])
def test_an_absent_or_na_limit_is_no_limit(value: str | None) -> None:
    assert hard_rules.age_rule(study(minimum=value, maximum=value), ALL, SETTINGS) is None
    record = study()
    del record["protocolSection"]["eligibilityModule"]
    assert hard_rules.age_rule(record, ALL, SETTINGS) is None


@pytest.mark.parametrize("field", ["minimumAge", "maximumAge"])
@pytest.mark.parametrize(
    "value",
    ["18", "Years", "1.5 Years", "18 years old", "", "n/a", " 18 Years", "18  Years", "-1 Years",
     "18 Fortnights", "18 years", "١٨ Years", None, 18],
)  # fmt: skip
def test_a_malformed_age_is_refused_naming_the_study_and_field(field: str, value: object) -> None:
    record = study()
    record["protocolSection"]["eligibilityModule"][field] = value
    with pytest.raises(hard_rules.RuleError, match=rf"NCT00000001: `eligibilityModule\.{field}`"):
        hard_rules.age_rule(record, ALL, SETTINGS)


@pytest.mark.parametrize(
    ("minimum", "maximum", "words"),
    [
        ("12 Years", "39 Years", "open to ages 12 years to 39 years"),
        ("1 Year", "6 Months", "open to ages 1 year to 6 months"),
        ("12 Years", None, "open to ages 12 years and older"),
        ("12 Years", "N/A", "open to ages 12 years and older"),
        (None, "6 Months", "open to ages up to 6 months"),
    ],
)
def test_the_age_words(minimum: str | None, maximum: str | None, words: str) -> None:
    record = study(minimum=minimum, maximum=maximum)
    assert hard_rules.age_rule(record, ALL, SETTINGS) == words


@pytest.mark.parametrize(
    "named",
    [
        {"title": "Relapsed neuroblastoma: an invented study"},
        {"official": "A Study of High-Risk NEUROBLASTOMA"},
        {"conditions": ["Solid Tumor", "Neuroblastoma (High-Risk)"]},
        {"keywords": ["neuroblastomas"]},
    ],
)
def test_the_trials_own_words_name_the_cancer(named: dict[str, Any]) -> None:
    record = study(**{"conditions": ["Solid Tumor"], **named})
    assert hard_rules.condition_rule(record, NB, SETTINGS) is None


@pytest.mark.parametrize(
    "conditions", [["Glioma"], ["Esthesioneuroblastoma"], ["Neuro", "blastoma"], []]
)
def test_a_trial_that_does_not_name_it_is_set_aside(conditions: list[str]) -> None:
    words = hard_rules.condition_rule(study(conditions=conditions), NB, SETTINGS)
    assert words == "it doesn't name neuroblastoma in its title, conditions or keywords"


@pytest.mark.parametrize(
    ("condition", "passes"),
    [
        ("B-Cell ALL", True),
        ("T Cell ALL", True),
        ("B-ALL", True),
        ("ALL, Childhood", True),
        ("Relapsed Pediatric ALL", True),
        ("Leukemia, Lymphocytic, Acute", True),
        ("Pediatric ALL", False),  # trials use it for "all children"
        ("ALL", True),  # the whole condition, in capitals
        ("Acute Lymphatic Leukemia", True),
        ("Acute Lymphoblastic Leukaemias (ALL)", True),
        ("Non-B-ALL", False),
        ("All", False),  # a registry open to everyone
        ("Acute Leukemia", False),
        ("Burkitt Lymphoma", False),
    ],
)
def test_the_names_of_the_leukemia(condition: str, passes: bool) -> None:
    record = study(conditions=[condition])
    assert (hard_rules.condition_rule(record, SETTINGS.story("all"), SETTINGS) is None) == passes


def test_a_name_right_after_non_does_not_count() -> None:
    text = hard_rules.plain("Non-Hodgkin Lymphoma")
    assert hard_rules.says(text, "non hodgkin lymphoma")
    assert not hard_rules.says(text, "hodgkin lymphoma")
    both = hard_rules.plain(
        "Hodgkin and non-Hodgkin lymphoma; non-Hodgkin lymphoma or Hodgkin lymphoma"
    )
    assert hard_rules.says(both, "hodgkin lymphoma")
    assert hard_rules.says(hard_rules.plain("Xenon Hodgkin lymphoma"), "hodgkin lymphoma")


def test_an_exact_name_in_a_title_does_not_count() -> None:
    record = study(title="ALL", conditions=["Acute Leukemia"])
    assert hard_rules.condition_rule(record, SETTINGS.story("all"), SETTINGS) is not None


def test_two_conditions_are_never_read_as_one_name() -> None:
    record = study(conditions=["Acute Leukemia", "Acute Lymphoblastic Lymphoma"])
    assert hard_rules.condition_rule(record, SETTINGS.story("all"), SETTINGS) is not None


@pytest.mark.parametrize("module", [[], {"conditions": "x"}, {"conditions": [3]}, {"keywords": {}}])
def test_malformed_conditions_are_refused(module: object) -> None:
    record = study(title="An invented study")
    record["protocolSection"]["conditionsModule"] = module
    with pytest.raises(hard_rules.RuleError, match="NCT00000001: `conditionsModule"):
        hard_rules.condition_rule(record, NB, SETTINGS)


@pytest.mark.parametrize(
    ("locations", "passes"),
    [
        ([(US, "RECRUITING")], True),
        ([("Canada", "RECRUITING"), (US, "NOT_YET_RECRUITING"), (US, "COMPLETED")], False),
        ([(US, "COMPLETED"), (US, "RECRUITING"), (US, "WITHDRAWN")], True),
        ([(US, None)], False),
        ([("Canada", "RECRUITING")], False),
        ([("United States Minor Outlying Islands", "RECRUITING")], False),
        ([], False),
    ],
)
def test_a_us_site_recruiting(locations: list[tuple[str, str | None]], passes: bool) -> None:
    record = study(locations=locations)
    assert record["protocolSection"]["statusModule"]["overallStatus"] == "RECRUITING"
    words = hard_rules.us_site_rule(record, NB, SETTINGS)
    assert words == (None if passes else "no US site is recruiting")


def test_no_contacts_module_means_no_us_site_and_a_malformed_one_is_refused() -> None:
    record = study()
    del record["protocolSection"]["contactsLocationsModule"]
    assert hard_rules.us_site_rule(record, NB, SETTINGS) == "no US site is recruiting"
    record["protocolSection"]["contactsLocationsModule"] = {"locations": "many"}
    with pytest.raises(hard_rules.RuleError, match="locations"):
        hard_rules.us_site_rule(record, NB, SETTINGS)
    record["protocolSection"]["contactsLocationsModule"] = {"locations": [{"country": 1}]}
    with pytest.raises(hard_rules.RuleError, match=r"locations\.country"):
        hard_rules.us_site_rule(record, NB, SETTINGS)


def test_us_sites_keep_four_fields_and_no_contact_ever_comes_out() -> None:
    record = study(
        locations=[(US, "RECRUITING"), ("Canada", "RECRUITING"), (US, None)], with_contacts=True
    )
    judged = hard_rules.judge(record, NB, SETTINGS)
    assert judged.us_sites == (
        {"facility": "Invented Hospital 1", "city": "Somewhere", "state": "Nowhere",
         "status": "RECRUITING"},
        {"facility": "Invented Hospital 3", "city": "Somewhere", "state": "Nowhere",
         "status": None},
    )  # fmt: skip
    out = json.dumps([judged.us_sites, judged.reasons, judged.brief_title])
    for secret in ("SECRET", "555-0100", "secret@", "contact", "zip"):
        assert secret not in out


def test_every_failing_rule_is_recorded_in_rule_order() -> None:
    record = study(minimum="30 Years", conditions=["Glioma"], locations=[("Canada", "RECRUITING")])
    judged = hard_rules.judge(record, NB, SETTINGS)
    assert not judged.passed
    assert judged.reasons == (
        (1, "open to ages 30 years and older"),
        (2, "it doesn't name neuroblastoma in its title, conditions or keywords"),
        (3, "no US site is recruiting"),
    )
    assert hard_rules.judge(study(), NB, SETTINGS).passed
    assert [number for number, _ in hard_rules.RULES] == [1, 2, 3]


def test_a_study_without_a_brief_title_is_refused() -> None:
    record = study()
    del record["protocolSection"]["identificationModule"]["briefTitle"]
    with pytest.raises(hard_rules.RuleError, match="briefTitle"):
        hard_rules.judge(record, NB, SETTINGS)


def test_the_reasons_pass_the_word_check() -> None:
    words = [
        hard_rules.NO_US_SITE,
        "open to ages 12 years to 39 years",
        "open to ages 12 years and older",
        "open to ages up to 6 months",
        *(
            f"it doesn't name {s.display_name} in its title, conditions or keywords"
            for s in SETTINGS.stories
        ),
    ]
    entries = [wording.Entry(text=text, voice="own", where=text) for text in words]
    assert wording.check(entries).violations == ()
