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
        "   Kite group 1:",
        "   Kite group 2",
        "  --Kites that fly",
        "   3) Has a kite as follows:",
        "i. Red",
        "* Has a kite and",
        "string.",
    ]
    draw = random.Random(20261221)
    for _ in range(3000):
        block = "\n".join(draw.choice(pieces) for _ in range(draw.randint(0, 12)))
        check(block)


def test_the_version_is_v3() -> None:
    assert splitter.SPLITTER_VERSION == "v3"


# --- step 6, on the dev half (Part A IMPLEMENTATION doc §12.3's note) ----------------------------------


def lead_ins(found: Split) -> list[tuple[str, tuple[str, ...]]]:
    """Each item and the lead-ins it carries, by their text."""
    text = {unit.position: unit.text for unit in found.units}
    return [
        (unit.text, tuple(text[at] for at in unit.lead_ins))
        for unit in found.units
        if unit.kind in ("rule", "lead_in")
    ]


def test_the_next_number_is_beside_the_one_before_it_however_far_in_it_starts() -> None:
    found = check(
        "Inclusion Criteria:\n\n* 1\\. Age over nine;\n\n  2\\. Owns a kite of one kind:\n"
        "  * Red;\n  * Blue; or\n\n    3\\. Can draw\n\nExclusion Criteria:\n\n* Fish"
    )
    assert lead_ins(found)[:5] == [
        ("1. Age over nine;", ()),
        ("2. Owns a kite of one kind:", ()),
        ("Red;", ("2. Owns a kite of one kind:",)),
        ("Blue; or", ("2. Owns a kite of one kind:",)),
        ("3. Can draw", ()),
    ]
    assert found.units[1].kind == "rule"  # judged, not read as a lead-in
    assert failures(found) == []


def test_a_nested_list_keeps_its_own_numbers() -> None:
    found = check(
        "Inclusion Criteria:\n\n1. Kites:\n\n   1. Red\n   2. Blue\n2. Draws:\n\n   1. Cats\n   2. Dogs"
    )
    assert [above for _, above in lead_ins(found)] == [
        *((), ("1. Kites:",), ("1. Kites:",)),
        *((), ("2. Draws:",), ("2. Draws:",)),
    ]


def test_a_letter_goes_on_from_another_items_letters_without_leaving_its_own() -> None:
    found = check(
        "Inclusion Criteria:\n\n2. One of these:\n* Kites:\n\n  c) Red\n* Drawings:\n\n  d) Blue\n3. Walks"
    )
    assert lead_ins(found) == [
        ("2. One of these:", ()),
        ("Kites:", ("2. One of these:",)),
        ("c) Red", ("2. One of these:", "Kites:")),
        ("Drawings:", ("2. One of these:",)),
        ("d) Blue", ("2. One of these:", "Drawings:")),
        ("3. Walks", ()),
    ]


def test_a_flat_list_after_a_bullet_covers_its_first_item_and_is_logged() -> None:
    found = check(
        "Inclusion Criteria:\n\n* One of the following:\n* Red kite\n* Blue kite\n* Can draw"
    )
    assert lead_ins(found) == [
        ("One of the following:", ()),
        ("Red kite", ("One of the following:",)),
        ("Blue kite", ()),
        ("Can draw", ()),
    ]
    assert failures(found) == ["open_list"] and placeable(found)


def test_numbered_items_ending_in_a_colon_are_not_each_others_lead_ins() -> None:
    found = check("Inclusion Criteria:\n\n1. Cohort A: kites:\n2. Cohort B: drawings")
    assert [above for _, above in lead_ins(found)] == [(), ()]
    assert failures(found) == ["open_list"]


def test_bullets_back_at_the_parents_level_are_not_under_a_nested_number() -> None:
    found = check("Inclusion Criteria:\n\n* Kites\n  1. Red ones:\n* Can draw")
    assert lead_ins(found)[-1] == ("Can draw", ())


def test_a_colon_heading_ends_at_a_paragraph_after_its_list() -> None:
    found = check(
        "Inclusion Criteria:\n\nPart one\n\nKites:\n\n* Red\n\nMust be able to draw.\n\n* Walks"
    )
    assert [(u.text, u.headings) for u in found.units[3:]] == [
        ("Red", ("Part one", "Kites")),
        ("Must be able to draw.", ("Part one",)),
        ("Walks", ("Part one",)),
    ]


def test_a_heading_between_two_numbers_covers_its_own_list_only() -> None:
    found = check(
        "Exclusion Criteria:\n\nE1. Fish\n\nE2. Birds\n\nWho may bring a cat:\n\n* Owners\n\n"
        "E3. Dogs\n\nE4. Mice"
    )
    assert [(u.text, u.headings) for u in found.units[4:]] == [
        ("Owners", ("Who may bring a cat",)),
        ("E3. Dogs", ()),
        ("E4. Mice", ()),
    ]


def test_a_heading_whose_own_numbers_go_on_keeps_them() -> None:
    found = check(
        "Inclusion Criteria:\n\nPart A\n\n1. Kites\n2. Birds\n\nPart B\n\n3. Dogs\n4. Mice"
    )
    assert [u.headings for u in found.units if u.kind == "rule"] == [
        *(("Part A",), ("Part A",)),
        *(("Part B",), ("Part B",)),
    ]


def test_an_item_inside_a_headings_line_is_a_rule_of_its_own() -> None:
    found = check("Inclusion Criteria:\n\nKites • Must be red\n\n* Can draw")
    assert [(u.kind, u.text, u.headings) for u in found.units[1:]] == [
        ("heading", "Kites", ()),
        ("rule", "Must be red", ("Kites",)),
        ("rule", "Can draw", ("Kites",)),
    ]


def test_bullets_inside_an_items_line_are_under_it_and_the_next_line_is_not() -> None:
    found = check("Inclusion Criteria:\n\n* Kites: • Red • Blue\n* Can draw")
    assert lead_ins(found) == [
        ("Kites:", ()),
        ("Red", ("Kites:",)),
        ("Blue", ("Kites:",)),
        ("Can draw", ()),
    ]


def test_a_dot_between_numbers_is_not_a_bullet() -> None:
    assert len(check("Inclusion Criteria:\n\n* Cells above 2 • 10 per dish").units) == 2


def test_lettered_numbers_run_together_are_cut_in_order_only() -> None:
    found = check(
        "Inclusion Criteria:\n\nI-1. Has a kite, I-2. Can draw (see I-1. Kites) I-3. Walks"
    )
    assert [u.text for u in found.units[1:]] == [
        "I-1. Has a kite,",
        "I-2. Can draw (see I-1. Kites)",
        "I-3. Walks",
    ]
    assert len(check("Inclusion Criteria:\n\na) Has a kite; or b) Can draw").units) == 2


def test_a_footnote_does_not_take_the_headings_place() -> None:
    found = check("Inclusion Criteria:\n\nFlying part\\*\n\n\\*an old kite can be used\n\n* Walks")
    assert [(u.kind, u.headings) for u in found.units[1:]] == [
        ("heading", ()),
        ("rule", ("Flying part*",)),
        ("rule", ("Flying part*",)),
    ]


@pytest.mark.parametrize(
    ("line", "kind"),
    [
        ("1 year-50 years", "rule"),
        ("≥ 18 years", "rule"),
        ("2nd cohort", "heading"),
        ("12 to 17 years:", "heading"),
    ],
)
def test_a_quantity_on_its_own_line_is_a_rule(line: str, kind: str) -> None:
    assert check(f"Inclusion Criteria:\n\n{line}\n\n* Has a kite").units[1].kind == kind


# --- v2: a missed heading must not leave the rules after it on the other list (doc §12.3) ----------------


@pytest.mark.parametrize(
    "line",
    [
        "Exclusion Criteria for the Riders anyone with one of these exclusion criteria will not ride (at all).",
        "Exclusion Criteria anyone with one of these stays home.",
        "Key exclusion criteria, any one of which is enough.",
        "Exclusion criteria must all be absent.",
        "Inclusion and exclusion criteria apply to every rider.",
    ],
)
@pytest.mark.parametrize("after", ["1. Fish\n2. Birds", "Fish.\n\nBirds."])
def test_a_heading_run_into_a_sentence_leaves_nothing_on_the_other_list(
    line: str, after: str
) -> None:
    found = check(f"Inclusion Criteria:\n\n1. Has a kite\n\n{line}\n\n{after}")
    assert [u.section for u in found.units] == ["inclusion", "inclusion", None, None, None]
    assert not placeable(found)


@pytest.mark.parametrize(
    "line",
    [
        "Inclusion criteria must be met on the day.",
        "Absence of any exclusion criteria.",
        "Must meet no exclusion criteria.",
        "See the exclusion criteria below.",
        "* Exclusion criteria are read out to the rider",
    ],
)
def test_a_line_that_only_mentions_a_list_still_moves_nothing(line: str) -> None:
    found = check(f"Inclusion Criteria:\n\n* Has a kite\n\n{line}\n\n* Can draw")
    assert {u.section for u in found.units} == {"inclusion"} and placeable(found)


def test_full_width_punctuation_is_read_as_plain_and_shown_as_served() -> None:
    line = "Exclusion Criteria\uff1a\uff08any one of these\uff09"
    found = check(f"Inclusion Criteria\uff1a\n\n1. Has a kite\n\n{line}\n\n1. Fish\uff0c big")
    assert units(found) == [
        ("section_heading", "inclusion", "Inclusion Criteria\uff1a"),
        ("rule", "inclusion", "1. Has a kite"),
        ("section_heading", "exclusion", "Exclusion Criteria\uff1a"),
        ("heading", "exclusion", "\uff08any one of these\uff09"),
        ("rule", "exclusion", "1. Fish\uff0c big"),
    ]
    assert placeable(found)


@pytest.mark.parametrize("number", ["4.3", "5."])
def test_a_numbered_heading_glued_to_a_rule_is_cut_off(number: str) -> None:
    found = check(
        f"Inclusion Criteria:\n\n* Has a kite (a red one) {number} Exclusion Criteria\n\n* Fish"
    )
    assert units(found)[1:] == [
        ("rule", "inclusion", "Has a kite (a red one)"),
        ("section_heading", "exclusion", f"{number} Exclusion Criteria"),
        ("rule", "exclusion", "Fish"),
    ]
    assert found.units[-1].headings == ()


def test_a_reference_to_a_numbered_section_is_not_a_heading() -> None:
    found = check("Inclusion Criteria:\n\n* Is well (see 4.3 Exclusion Criteria)\n* Can draw")
    assert {u.section for u in found.units} == {"inclusion"}


# --- step 7, from the read of the sampled trials (Part A IMPLEMENTATION doc §13) -----------------------


def test_each_group_inside_an_item_carries_its_own_name_only() -> None:
    found = check(
        "Inclusion Criteria:\n\n1. Has a kite of one of these groups.\n\n   Group 1- Small kites:\n"
        "   * Red\n   * Blue\n\n   Group 2- Large kites\n   * Green\n\n   Group 3: No kite yet\n2. Can draw"
    )
    item = "1. Has a kite of one of these groups."
    assert lead_ins(found) == [
        (item, ()),
        ("Group 1- Small kites:", (item,)),
        ("Red", (item, "Group 1- Small kites:")),
        ("Blue", (item, "Group 1- Small kites:")),
        ("Group 2- Large kites", (item,)),
        ("Green", (item, "Group 2- Large kites")),
        ("Group 3: No kite yet", (item,)),
        ("2. Can draw", ()),
    ]
    assert found.units[-2].kind == "rule"


def test_a_group_over_one_paragraph_covers_that_paragraph_only() -> None:
    found = check(
        "Inclusion Criteria:\n\n4. Kites:\n\n   Red kites need the following:\n   * A tail\n\n"
        "   Blue kites fly alone.\n\n   Blue kites need the following:\n\n   A long string.\n\n   A calm day."
    )
    assert lead_ins(found)[2:] == [
        ("A tail", ("4. Kites:", "Red kites need the following:")),
        ("Blue kites fly alone.", ("4. Kites:",)),
        ("Blue kites need the following:", ("4. Kites:",)),
        ("A long string.", ("4. Kites:", "Blue kites need the following:")),
        ("A calm day.", ("4. Kites:",)),
    ]


def test_groups_named_after_dashes_are_beside_each_other_however_far_in() -> None:
    found = check(
        "Inclusion Criteria:\n\n* Has a kite\n\n  --Kites that fly\n  * Red\n\n    --Kites that do not\n"
        "  * Blue\n* Has string\n\n  --A long one\n* Can draw"
    )
    assert lead_ins(found) == [
        ("Has a kite", ()),
        ("--Kites that fly", ("Has a kite",)),
        ("Red", ("Has a kite", "--Kites that fly")),
        ("--Kites that do not", ("Has a kite",)),
        ("Blue", ("Has a kite", "--Kites that do not")),
        ("Has string\n\n  --A long one", ()),  # no list under it: the item's own words
        ("Can draw", ()),
    ]


def test_a_later_group_opened_at_the_end_of_a_rule_takes_the_rules_after_it() -> None:
    found = check(
        "Inclusion Criteria:\n\n1. Has a kite.\n\n   For red kites:\n   1. A tail\n   2. A string\n\n"
        "      For blue kites:\n   3. A frame"
    )
    assert lead_ins(found)[-2:] == [
        ("For blue kites:", ("1. Has a kite.",)),
        ("3. A frame", ("1. Has a kite.", "For blue kites:")),
    ]


def test_a_group_right_under_another_is_inside_it() -> None:
    found = check(
        "Inclusion Criteria:\n\n1. Has a kite.\n\n   Group 1:\n\n   Group 1a\n   * Red\n\n   Group 1b\n   * Blue"
    )
    assert lead_ins(found)[1:] == [
        ("Group 1:", ("1. Has a kite.",)),
        ("Group 1a", ("1. Has a kite.", "Group 1:")),
        ("Red", ("1. Has a kite.", "Group 1:", "Group 1a")),
        ("Group 1b", ("1. Has a kite.",)),
        ("Blue", ("1. Has a kite.", "Group 1b")),
    ]


def test_a_groups_list_ends_where_its_numbers_start_again() -> None:
    found = check(
        "Inclusion Criteria:\n\n1. Has a kite.\n\n   One of these:\n   1. Red\n   2. Blue\n   1. Can draw"
    )
    assert lead_ins(found)[-2:] == [
        ("2. Blue", ("1. Has a kite.", "One of these:")),
        ("1. Can draw", ("1. Has a kite.",)),
    ]


def test_a_short_line_inside_an_item_with_no_group_stays_a_rule() -> None:
    found = check("Inclusion Criteria:\n\n1. Kites\n   * Red\n   Can draw\n   * Blue")
    assert ("rule", "inclusion", "Can draw") in units(found)


def test_numbers_that_go_on_deeper_are_beside_the_item_they_go_on_from() -> None:
    found = check(
        "Exclusion Criteria:\n\n* 1\\. Has a fish 2. Has a frog\n\n  3\\. Has a newt\n\n  4\\. Has a toad"
    )
    assert [(unit.kind, unit.lead_ins) for unit in found.units[1:]] == [("rule", ())] * 3


def test_an_item_ending_in_a_colon_leads_a_list_numbered_in_another_style() -> None:
    found = check(
        "Inclusion Criteria:\n\n1. Has a string\n2. Has a kite as follows:\n\na. Red\nb. Long\n3. Can draw"
    )
    kite = "2. Has a kite as follows:"
    assert lead_ins(found) == [
        ("1. Has a string", ()),
        (kite, ()),
        ("a. Red", (kite,)),
        ("b. Long", (kite,)),
        ("3. Can draw", ()),
    ]
    assert failures(found) == []


def test_an_item_ending_in_a_colon_leads_the_paragraph_after_it_only() -> None:
    found = check(
        "Inclusion Criteria:\n\n* Kites\n  * Can fly a kite:\n\nNo fear of heights.\n\nHas string."
    )
    assert lead_ins(found)[1:] == [
        ("Can fly a kite:", ("Kites",)),
        ("No fear of heights.", ("Kites", "Can fly a kite:")),
        ("Has string.", ()),
    ]


def test_the_end_of_an_item_cut_onto_the_next_line_is_part_of_it() -> None:
    found = check("Inclusion Criteria:\n\n* Kites are allowed per PI\n\ndiscretion.\n* Can draw")
    assert [unit.text for unit in found.units[1:]] == [
        "Kites are allowed per PI\n\ndiscretion.",
        "Can draw",
    ]


@pytest.mark.parametrize(
    "line", ["exclusion criteria for kites", "excluded if a fish is owned", "not eligible if:"]
)
def test_a_line_that_may_open_the_other_list_is_never_joined_to_an_item(line: str) -> None:
    found = check(f"Inclusion Criteria:\n\n* Has a kite and\n\n{line}\n* Has a fish")
    assert found.units[1].text == "Has a kite and"


@pytest.mark.parametrize("before", ["* Has a kite", "    * Has a kite\nof string", "A kite"])
def test_a_bare_name_of_the_other_list_inside_an_item_places_nothing_after_it(before: str) -> None:
    found = check(f"Inclusion Criteria:\n\n{before}\n   Exclusion:\n   * Fish\n* Frog")
    assert [unit.section for unit in found.units if unit.text in ("Fish", "Frog")] == [None, None]
    assert not placeable(found)


def test_a_line_that_opens_the_other_list_is_never_absorbed_into_an_item() -> None:
    """On random blocks: whatever comes before it, nothing after such a line is on the first list."""
    lines = [
        "* Has a kite",
        "  * Red",
        "text that runs",
        "   Kite group 1:",
        "  --Dash",
        "1. One",
        "or",
    ]
    openers = ["   Exclusion:", "Not eligible:", "      Patients will be excluded if:"]
    draw = random.Random(20261222)
    for _ in range(2000):
        before = [draw.choice(lines) for _ in range(draw.randint(0, 5))]
        after = draw.choice(["* Fish", "   Fish", "  * Fish"])
        found = check("\n".join(["Inclusion Criteria:", *before, draw.choice(openers), after]))
        assert found.units[-1].text.endswith("Fish") and found.units[-1].section is None
