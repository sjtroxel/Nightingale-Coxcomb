"""The splitter: each kind of unit, nesting, headings, sections, failures, and that nothing is lost.

Every block here is invented; its shapes follow the registry's markdown.
"""

from __future__ import annotations

import random

import pytest

from nightingale_coxcomb.demo import splitter
from nightingale_coxcomb.demo.splitter import Split, placeable, split


def units(found: Split) -> list[tuple[str, str | None, str]]:
    return [(unit.kind, unit.section, unit.text) for unit in found.units]


def failures(found: Split) -> list[str]:
    return [failure.kind for failure in found.failures]


def covered(block: str, found: Split) -> None:
    """Every non-whitespace character exactly once, in order, each unit a slice of the block."""
    taken = [
        index
        for unit in found.units
        for index in range(unit.start, unit.end)
        if not block[index].isspace()
    ]
    assert taken == [index for index, char in enumerate(block) if not char.isspace()]
    for unit in found.units:
        assert unit.text_as_served == block[unit.start : unit.end]
    assert [unit.position for unit in found.units] == list(range(1, len(found.units) + 1))
    assert all(a.end <= b.start for a, b in zip(found.units, found.units[1:], strict=False))


def check(block: str) -> Split:
    found = split(block)
    covered(block, found)
    return found


def test_sections_and_rules() -> None:
    found = check(
        "Inclusion Criteria:\n\n* Has a blue kite\n* Can draw\n\nExclusion Criteria:\n\n* Fish"
    )
    assert units(found) == [
        ("section_heading", "inclusion", "Inclusion Criteria:"),
        ("rule", "inclusion", "Has a blue kite"),
        ("rule", "inclusion", "Can draw"),
        ("section_heading", "exclusion", "Exclusion Criteria:"),
        ("rule", "exclusion", "Fish"),
    ]
    assert failures(found) == [] and placeable(found)


def test_nesting_two_and_three_deep_carries_lead_ins_in_order() -> None:
    found = check(
        "Inclusion Criteria:\n\n* Blood counts:\n\n  * Marrow:\n\n    * Cells above one\n"
        "    * Plates above two\n  * Liver is fine\n* Walks"
    )
    assert [(u.kind, u.lead_ins) for u in found.units[1:]] == [
        ("lead_in", ()),
        ("lead_in", (2,)),
        ("rule", (2, 3)),
        ("rule", (2, 3)),
        ("rule", (2,)),
        ("rule", ()),
    ]


def test_numbered_items_nest_and_keep_their_numbers() -> None:
    found = check(
        "Inclusion Criteria:\n\n1. Organs:\n\n   1. Heart\n   2. Lungs\n2. Age 3.4.1 rule"
    )
    assert [u.text for u in found.units[1:]] == [
        "1. Organs:",
        "1. Heart",
        "2. Lungs",
        "2. Age 3.4.1 rule",
    ]
    assert found.units[2].lead_ins == (2,)


def test_a_continuation_line_belongs_to_the_item_above_it() -> None:
    found = check("Inclusion Criteria:\n\n* A first line\n\n  and its second line\n* Next")
    assert [u.kind for u in found.units] == ["section_heading", "rule", "rule"]
    assert found.units[1].text == "A first line\n\n  and its second line"


def test_headings_stack_and_end() -> None:
    found = check(
        "Inclusion Criteria:\n\nStratum 1\n\nOrgan function:\n\n* A\n\nOther things:\n\n* B\n\n"
        "Stratum 2\n\n* C\n\nExclusion Criteria:\n\n* D"
    )
    quoted = {u.text: u.headings for u in found.units if u.kind == "rule"}
    assert quoted == {
        "A": ("Stratum 1", "Organ function"),
        "B": ("Stratum 1", "Other things"),
        "C": ("Stratum 2",),
        "D": (),
    }


@pytest.mark.parametrize(
    ("line", "section", "heading"),
    [
        ("Stratum 1 Inclusion Criteria:", "inclusion", "Stratum 1"),
        ("**Key Exclusion Criteria**", "exclusion", "Key"),
        ("Part B - Inclusion criteria", "inclusion", "Part B"),
        ("* INCLUSION CRITERIA:.", "inclusion", None),
        ("INCLUSION CRITERIA :", "inclusion", None),
        ("Non-Inclusion Criteria:", "exclusion", None),
        ("NON INCLUSION CRITERIA", "exclusion", None),
        ("Exclusion Criteria for all strata:", "exclusion", "Exclusion Criteria for all strata"),
        ("Inclusion Criteria - Group A", "inclusion", "Inclusion Criteria - Group A"),
        ("Exclusion:", "exclusion", None),
        ("Exclusion Criteria.", "exclusion", None),
        ("*Exclusion Criteria*", "exclusion", None),
        ("Exclusion Criterion:", "exclusion", None),
        ("Criteria for exclusion:", "exclusion", None),
        ("Exclusion Criteria are:", "exclusion", None),
        ("Exclusion Criteria [Part A]:", "exclusion", "Exclusion Criteria [Part A]"),
        ("Exclusion Criteria Cohort 2", "exclusion", "Exclusion Criteria Cohort 2"),
        ("Patients with one tumor - Inclusion Criteria", "inclusion", "Patients with one tumor"),
    ],
)
def test_section_headings(line: str, section: str, heading: str | None) -> None:
    other = "Exclusion Criteria" if section == "inclusion" else "Inclusion Criteria"
    found = check(f"{other}:\n\n* x\n\n{line}\n\n* A rule")
    assert found.units[2].kind == "section_heading"
    rule = found.units[-1]
    assert (rule.section, rule.headings) == (section, (heading,) if heading else ())


@pytest.mark.parametrize(
    "line",
    [
        "Patients who do not meet all inclusion criteria",
        "All patients must meet the inclusion criteria.",
        "No exclusion criteria",
        "* See the list of exclusion criteria in the appendix",
        "The above is a summary, other inclusion criteria details may apply.",
    ],
)
def test_a_sentence_about_criteria_does_not_change_the_list(line: str) -> None:
    found = check(f"Exclusion Criteria:\n\n* x\n\n{line}\n\n* y")
    assert found.units[-1].section == "exclusion"
    assert [u.kind for u in found.units].count("section_heading") == 1


@pytest.mark.parametrize(
    "line",
    [
        "Absence of any exclusion criteria",
        "None of the exclusion criteria",
        "Patients without exclusion criteria",
        "Organs working, except as in the exclusion criteria",
        "Meets all inclusion and exclusion criteria",
    ],
)
def test_an_item_that_mentions_the_other_list_moves_nothing(line: str) -> None:
    # Read as a heading, it would put every rule after it on the wrong list, with no failure logged.
    found = check(f"Inclusion Criteria:\n\n* a\n* {line}\n* b\n\nExclusion Criteria:\n\n* c")
    assert [u.section for u in found.units if u.kind == "rule"] == [*["inclusion"] * 3, "exclusion"]
    assert failures(found) == []


@pytest.mark.parametrize(
    "line",
    [
        "Patients who meet any of the following exclusion criteria:",
        "Patients will be excluded if:",
        "Ineligibility Criteria:",
        "Not eligible if:",
        "* Any of these exclusion criteria:",
        "Absence of any exclusion criteria",
        "Patients must meet the following inclusion and exclusion criteria:",
    ],
)
def test_a_line_that_opens_a_list_and_names_the_other_one_places_nothing(line: str) -> None:
    found = check(f"Inclusion Criteria:\n\n* a\n\n{line}\n\n* b\n\nExclusion Criteria:\n\n* c")
    assert [u.section for u in found.units if u.kind == "rule"] == ["inclusion", None, "exclusion"]
    assert not placeable(found)


def test_a_line_that_names_the_list_it_is_in_changes_nothing() -> None:
    found = check(
        "Inclusion Criteria:\n\nAll must meet the following inclusion criteria:\n\n* a\n\n"
        "Exclusion Criteria:\n\nPatients will be excluded if:\n\n* b"
    )
    assert [u.section for u in found.units if u.kind == "rule"] == ["inclusion", "exclusion"]
    assert [u.kind for u in found.units].count("section_heading") == 2


def test_an_introduction_to_both_lists_does_not_set_the_trial_aside() -> None:
    found = check(
        "The main inclusion and exclusion criteria include the following:\n\n"
        "Inclusion Criteria:\n\n* a\n\nExclusion Criteria:\n\n* b"
    )
    assert placeable(found) and failures(found) == ["empty_section"]


@pytest.mark.parametrize(
    "line",
    [
        "Inclusion and Exclusion Criteria:",
        "Inclusion and/or Exclusion Criteria",
        "Inclusion Criteria/Exclusion Criteria:",
        "Inclusion Criteria and Exclusion Criteria",
    ],
)
def test_a_heading_that_names_both_lists_places_nothing(line: str) -> None:
    found = check(f"Inclusion Criteria:\n\n* a\n\n{line}\n\n* b")
    assert found.units[-1].section is None and not placeable(found)


def test_a_section_heading_with_its_first_rule_on_the_same_line() -> None:
    found = check(
        "Inclusion Criteria: Had surgery and recovered.\n\nExclusion Criteria: Cannot walk. Has a cat."
    )
    assert units(found) == [
        ("section_heading", "inclusion", "Inclusion Criteria:"),
        ("rule", "inclusion", "Had surgery and recovered."),
        ("section_heading", "exclusion", "Exclusion Criteria:"),
        ("rule", "exclusion", "Cannot walk. Has a cat."),
    ]


@pytest.mark.parametrize(
    "line", ["Had surgery. Exclusion Criteria:", "Had surgery. Exclusion Criteria: Fish."]
)
def test_a_heading_glued_to_the_end_of_a_rule_is_cut_off(line: str) -> None:
    found = check(f"Inclusion Criteria:\n\n* {line}\n\n* Later")
    assert found.units[1].text == "Had surgery." and found.units[1].section == "inclusion"
    assert found.units[2].kind == "section_heading"
    assert found.units[-1].section == "exclusion"


@pytest.mark.parametrize(
    "line", ["Are not taken into the study General", "Ends here. Organ Function Requirements"]
)
def test_a_glued_heading_that_is_not_a_section_is_only_logged(line: str) -> None:
    found = check(f"Inclusion Criteria:\n\n* {line}")
    assert len(found.units) == 2 and failures(found) == ["glued_heading"] and placeable(found)


def test_an_empty_section_is_logged_and_still_placeable() -> None:
    found = check("Inclusion Criteria:\n\nExclusion Criteria:\n\n* a")
    assert failures(found) == ["empty_section"] and found.failures[0].position == 1
    assert placeable(found)
    assert failures(check("Exclusion Criteria:")) == ["empty_section"]


def test_a_block_with_no_headings_is_not_placeable() -> None:
    found = check("* A\n* B")
    assert failures(found) == ["unplaced_rule", "unplaced_rule"] and not placeable(found)


def test_rules_before_an_only_exclusion_heading_are_unplaced() -> None:
    found = check("* A\n* B\n\nExclusion Criteria:\n\n* C")
    assert [u.section for u in found.units] == [None, None, "exclusion", "exclusion"]
    assert not placeable(found)


@pytest.mark.parametrize(
    "line", ["HIV-positive", "Good performance status (60-100)", "Age 1 year to 50 years"]
)
def test_a_short_line_a_paragraph_follows_is_a_rule_not_a_heading(line: str) -> None:
    found = check(f"Inclusion Criteria:\n\n{line}\n\nMust be able to sign the forms.")
    assert [u.kind for u in found.units] == ["section_heading", "rule", "rule"]
    assert found.units[-1].headings == ()


def test_a_colon_line_over_a_paragraph_is_that_paragraphs_lead_in_only() -> None:
    found = check(
        "Exclusion Criteria:\n\nHeart disease, including:\n\nWeak pumping or odd rhythm\n\n"
        "Recent surgery: any major one."
    )
    assert [(u.kind, u.lead_ins) for u in found.units[1:]] == [
        ("lead_in", ()),
        ("rule", (2,)),
        ("rule", ()),
    ]


def test_an_item_above_a_nested_section_heading_stays_its_lead_in() -> None:
    found = check(
        "Inclusion Criteria:\n\n* Group A\n\n  * Inclusion Criteria:\n\n    * a\n\n* other"
    )
    assert [(u.kind, u.lead_ins) for u in found.units[1:]] == [
        ("lead_in", ()),
        ("section_heading", ()),
        ("rule", (2,)),
        ("rule", ()),
    ]


def test_escapes_leave_text_and_stay_in_text_as_served() -> None:
    found = check(
        "Inclusion Criteria:\n\n* Count \\> 5 \\[note\\] up to 6 months, M+ to the end\n"
        "* **Bold** words"
    )
    rule = found.units[1]
    assert rule.text == "Count > 5 [note] up to 6 months, M+ to the end"
    assert rule.text_as_served.startswith("* Count \\> 5 \\[note\\]")
    assert found.units[2].text == "**Bold** words"


def test_separators_and_comments_go_with_the_unit_before() -> None:
    found = check("<!-- -->\n\nInclusion Criteria:\n\n* a\n\n\\-\n\n* b\n\nOR\n\n* c\n\n<!-- -->")
    assert [u.text for u in found.units] == ["Inclusion Criteria:", "a", "b\n\nOR", "c"]
    check("\\-\n\n<!-- -->")
    assert split("").units == ()


def test_random_blocks_lose_nothing() -> None:
    pieces = [
        "Inclusion Criteria:",
        "Exclusion Criteria: none.",
        "* a rule",
        "  * a nested rule:",
        "    o deeper",
        "1. numbered",
        "Stratum 2",
        "plain paragraph.",
        "  an indented line",
        "\\-",
        "or",
        "<!-- -->",
        "* ",
        "End. Exclusion Criteria: rest. Inclusion Criteria:",
        "**Key Inclusion Criteria**",
        "\\[x\\] > y",
        "",
        "\t",
        "• • doubled",
        "Non-Inclusion Criteria",
        "* Absence of any exclusion criteria",
        "Patients will be excluded if:",
    ]
    draw = random.Random(20261221)
    for _ in range(3000):
        block = "\n".join(draw.choice(pieces) for _ in range(draw.randint(0, 12)))
        check(block)


def test_the_version_is_v1() -> None:
    assert splitter.SPLITTER_VERSION == "v1"
