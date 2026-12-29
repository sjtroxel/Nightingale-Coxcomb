"""``finder/plain.py``: what the writer and the reader are sent, and what their replies must pass.

The trials are invented but for the last section's. No test sends a request.
"""

from __future__ import annotations

import dataclasses
import json
import re
from typing import Any

import pytest

from nightingale_coxcomb import wording
from nightingale_coxcomb.finder import FINDER_DIR, plain, snapshot, trials
from nightingale_coxcomb.finder.plain import GAPS, READ, WRITE, Line, Setting, Trial

PROMPTS = FINDER_DIR / "prompts"
WRITER = plain.load_prompt(PROMPTS, WRITE, "plain-v1")
READER = plain.load_prompt(PROMPTS, READ, "read-v1")
GAPPER = plain.load_prompt(PROMPTS, GAPS, "gaps-v1")
HAIKU = Setting("claude-haiku-5-5", "high", 16000)
SONNET = Setting("claude-sonnet-5-6", "low", 16000)


def line(
    position: int, kind: str, section: str, text: str, *lead_ins: int, none: bool = False
) -> Line:
    return Line(position, kind, section, lead_ins, text, none)


INC, EXC = plain.LISTS
TRIAL = Trial(
    "NCT90000001",
    "A pretend study of {title}",
    ("Pretend illness", "Another"),
    (
        line(1, "section_heading", INC, "Inclusion Criteria:"),
        line(2, "heading", INC, "For Groups 4 and 5:"),
        line(3, "heading", INC, "Patients must meet all of these"),
        line(4, "lead_in", INC, "Must have recovered from {positions}, as follows:"),
        line(5, "rule", INC, "At least fifteen days since  the last dose", 4),
        line(6, "rule", INC, "4. Platelets ≥ 1,000 unless given a transfusion", 4),
        line(7, "rule", INC, "Signed form"),
        line(8, "section_heading", EXC, "Exclusion Criteria:"),
        line(9, "rule", EXC, "None", none=True),
        line(10, "rule", EXC, "Has a made-up infection"),
    ),
    "a" * 64,
)
INCLUSION, EXCLUSION = plain.write_calls(TRIAL, WRITER, HAIKU)


def entry(position: int, starts: str, **changes: Any) -> dict[str, Any]:
    base = {
        "position": position,
        "starts": starts,
        "kind": "rule",
        "means": "The child must have this made-up thing.",
        "ask": "Does your child have this made-up thing?",
    }
    return {**base, **changes}


GOOD = (
    entry(4, "Must have recovered from {positions},"),
    entry(5, "At least fifteen days since"),
    entry(6, "Platelets ≥ 1,000 unless given"),
    entry(7, "Signed form"),
)


def reply(value: Any, model: str, stop: str = "end_turn") -> dict[str, Any]:
    text = value if isinstance(value, str) else json.dumps(value)
    message = {"model": model, "stop_reason": stop, "content": [{"type": "text", "text": text}]}
    return {"result": {"type": "succeeded", "message": message}}


def words(means: str) -> plain.Written:
    return plain.Written(1, (), "rule", means, "Is that so?")


def written(*items: dict[str, Any], generation: int = 3) -> plain.WriteResult:
    return plain.check_written(
        TRIAL, INCLUSION, reply({"lines": list(items)}, HAIKU.model), HAIKU.model, generation
    )


def with_line(position: int, **changes: Any) -> plain.Written:
    """The good reply with one line changed: that line's result, and the others still pass."""
    items = [{**item, **changes} if item["position"] == position else item for item in GOOD]
    found = written(*items)
    assert all(not w.failures for p, w in found.lines.items() if p != position)
    return found.lines[position]


# --- what is sent -----------------------------------------------------------------------


def test_a_call_a_list_shows_every_heading_and_asks_about_every_line_but_none() -> None:
    assert (INCLUSION.request_id, INCLUSION.positions) == ("w-NCT90000001-inc-1", (4, 5, 6, 7))
    assert (EXCLUSION.request_id, EXCLUSION.positions) == ("w-NCT90000001-exc-1", (10,))
    user = INCLUSION.body["messages"][0]["content"]
    # Both of two headings in a row, though the splitter names only the second (§13.5 fault 1).
    assert "# For Groups 4 and 5:\n# Patients must meet all of these\n[4] Must have" in user
    assert "\n  [5] At least fifteen days since the last dose\n" in user
    assert "Do these positions, each once: 4, 5, 6, 7" in user
    assert "made-up infection" not in user  # the other list's


def test_a_slot_is_filled_once_and_a_brace_in_a_rule_stays_a_brace() -> None:
    user = INCLUSION.body["messages"][0]["content"]
    assert "A pretend study of {title}" in user and "recovered from {positions}" in user


def test_the_bodies_are_what_these_two_models_take() -> None:
    call = plain.read_call(TRIAL, written(*GOOD).lines, READER, SONNET)
    assert call is not None
    for body, setting in ((INCLUSION.body, HAIKU), (call.body, SONNET)):
        assert set(body) == {"model", "max_tokens", "system", "messages", "output_config"}
        assert body["model"] == setting.model and body["output_config"]["effort"] == setting.effort
        assert body["output_config"]["format"]["type"] == "json_schema"
    fields = plain.write_schema()["properties"]["lines"]["items"]
    assert list(fields["properties"]) == ["position", "starts", "kind", "means", "ask"]
    assert fields["additionalProperties"] is False


@pytest.mark.parametrize(("effort", "tokens"), [("max", 10), ("low", 0), ("low", True)])
def test_a_setting_that_is_not_one_is_refused(effort: str, tokens: int) -> None:
    with pytest.raises(plain.PlainError):
        Setting("m", effort, tokens)


def test_the_reader_sees_the_words_that_passed_and_the_whole_trial_and_no_sign_of_a_writer() -> (
    None
):
    items = [{**GOOD[0], "kind": "introduction"}, GOOD[1], {**GOOD[2], "ask": "No"}, GOOD[3]]
    call = plain.read_call(TRIAL, written(*items).lines, READER, SONNET)
    assert call is not None and call.positions == (5, 7)
    user = call.body["messages"][0]["content"]
    assert user.count("MEANS:") == user.count("ASK:") == 2
    assert "    MEANS: The child must have this made-up thing.\n    ASK: Does your child" in user
    assert "[6] 4. Platelets" in user and "[10] Has a made-up infection" in user
    said = (call.body["system"] + user).casefold()
    assert not re.search(r"haiku|sonnet|claude|anthropic|\bmodel\b|\bai\b", said)


def test_caching_marks_the_instructions_and_changes_no_word_of_them() -> None:
    plainly = plain.write_calls(TRIAL, WRITER, HAIKU)[0].body
    cached = plain.write_calls(TRIAL, WRITER, dataclasses.replace(HAIKU, cache=True))[0].body
    (block,) = cached["system"]
    assert block["text"] == plainly["system"] and block["cache_control"] == {"type": "ephemeral"}
    assert {**cached, "system": ""} == {**plainly, "system": ""}


def test_a_trial_with_no_words_is_not_sent_to_the_reader() -> None:
    failed = plain.check_written(TRIAL, INCLUSION, None, HAIKU.model, 4).lines
    assert plain.read_call(TRIAL, failed, READER, SONNET) is None


# --- the writer's reply --------------------------------------------------------------------


def test_a_good_reply_passes_and_its_reading_level_is_measured() -> None:
    found = written(*GOOD)
    assert found.failure is None and found.ignored == 0
    assert all(w.shown_to_reader and w.grade is not None for w in found.lines.values())


@pytest.mark.parametrize(
    ("bad", "why"),
    [
        (None, "no reply"),
        (reply({"lines": []}, "another-model"), "another model answered"),
        (reply({"lines": []}, HAIKU.model, "max_tokens"), "stopped with 'max_tokens'"),
        (reply("not json", HAIKU.model), "not JSON"),
        (reply({"rows": []}, HAIKU.model), "not the JSON that was asked for"),
        (reply({"lines": [{**GOOD[0], "position": True}]}, HAIKU.model), "not the JSON"),
        (reply({"lines": [{**GOOD[0], "kind": "maybe"}]}, HAIKU.model), "not the JSON"),
        (reply({"lines": [{**GOOD[0], "extra": 1}]}, HAIKU.model), "not the JSON"),
    ],
)
def test_a_reply_that_is_not_whole_fails_every_line(bad: Any, why: str) -> None:
    found = plain.check_written(TRIAL, INCLUSION, bad, HAIKU.model, 4)
    assert found.failure is not None and why in found.failure
    assert set(found.lines) == {4, 5, 6, 7}
    assert not any(w.shown_to_reader for w in found.lines.values())


def test_a_line_left_out_or_given_twice_fails_and_one_never_asked_about_is_counted() -> None:
    found = written(GOOD[1], GOOD[2], GOOD[2], GOOD[3], entry(10, "Has a made-up infection"))
    assert found.lines[4].failures == ("left out of the reply",)
    assert found.lines[6].failures == ("in the reply more than once",)
    assert found.ignored == 1 and 10 not in found.lines
    assert found.lines[5].shown_to_reader


@pytest.mark.parametrize(
    ("text", "starts", "same"),
    [
        ("4. Platelets ≥ 1,000 unless", "Platelets ≥ 1,000", True),
        ("4. Platelets ≥ 1,000 unless", "4. Platelets ≥ 1,000", True),
        ("Signed form", "signed  FORM", True),
        ("Consent", "Consent", True),
        ("Platelets above 5", "Platelets", False),  # too little to tell one line from another
        ("Platelets above 5", "Neutrophils above 5", False),
        ("Platelets above 5", "", False),
        ("At least 14 days", "At least 21 days", False),
    ],
)
def test_the_first_words_must_be_that_lines_own(text: str, starts: str, same: bool) -> None:
    assert plain.starts_with(text, starts) is same


def test_one_opening_label_may_be_left_out_from_plain_v4_on() -> None:
    text = "STEP 1: Patients must have a pretend score"
    assert not plain.starts_with(text, "Patients must have a pretend")
    assert plain.starts_with(text, "Patients must have a pretend", label=True)
    assert plain.starts_with(text, "STEP 1: Patients must have", label=True)
    assert not plain.starts_with(text, "must have a pretend score", label=True)


def test_three_point_oh_is_three_from_plain_v4_on() -> None:
    trial = dataclasses.replace(
        TRIAL, lines=(*TRIAL.lines[:6], line(7, "rule", INC, "ALT at most 3.0 times normal"))
    )
    item = entry(7, "ALT at most 3.0 times", means="ALT must be at most 3 times normal.")
    call = dataclasses.replace(INCLUSION, positions=(7,))
    sent = reply({"lines": [item]}, HAIKU.model)
    for generation, passes in ((3, False), (4, True)):
        found = plain.check_written(trial, call, sent, HAIKU.model, generation)
        assert found.lines[7].shown_to_reader is passes


LABELED = (
    "FOR PEOPLE WHO JOIN THE SECOND PRETEND STUDY (NCT90000002) FIRST: Pretend score of 5 or more"
)


@pytest.mark.parametrize(
    ("text", "starts", "passes"),
    [
        (LABELED, "Pretend score of 5 or", True),
        ("Pretend score of 5 or more", "[7] Pretend score of 5", True),
        ("Patients with a pretend score > 480", "Patients with a pretend score above", True),
        ("Has made-up pretend pills", "Has a made-up infection", False),  # line 10's words
        ("Pretend score of 5 or more", "pretend", False),
        ("Pretend score of 5 or more", "Something else said here", False),
    ],
)
def test_from_generation_5_the_first_words_need_only_be_this_lines_alone(
    text: str, starts: str, passes: bool
) -> None:
    lines = (*TRIAL.lines[:6], line(7, "rule", INC, text), *TRIAL.lines[7:])
    trial = dataclasses.replace(TRIAL, lines=lines)
    call = dataclasses.replace(INCLUSION, positions=(7,))
    item = entry(7, starts, means="The child has it.")
    sent = reply({"lines": [item]}, HAIKU.model)
    early, late = (
        plain.check_written(trial, call, sent, HAIKU.model, n).lines[7] for n in (4, plain.LATEST)
    )
    assert late.shown_to_reader is passes
    assert not early.shown_to_reader


def test_a_number_that_is_a_name_is_let_off_from_generation_5() -> None:
    item = entry(7, "Signed form", means="Test for COVID-19, in Table 3.")
    call = dataclasses.replace(INCLUSION, positions=(7,))
    sent = reply({"lines": [item]}, HAIKU.model)
    early, late = (
        plain.check_written(TRIAL, call, sent, HAIKU.model, n).lines[7] for n in (4, plain.LATEST)
    )
    assert late.shown_to_reader and not early.shown_to_reader


def test_words_that_are_another_lines_fail() -> None:
    assert with_line(7, starts="At least fifteen days since").failures == (
        "starts: not this line's own words",
    )


@pytest.mark.parametrize(
    ("changes", "why"),
    [
        ({"means": " "}, "means: blank"),
        ({"ask": "Ask about this."}, "ask: not a question"),
        ({"means": "A child who is eligible has this."}, 'never word "eligible"'),
        ({"ask": "Which arm is this?"}, 'never word "arm"'),
        (
            {"means": "The child must wait 21 days."},
            "a number that is not in the rule or above it: 21",
        ),
        ({"means": "A child must have this thing. " * 10}, "words, more than 60"),
    ],
)
def test_each_check_keeps_its_line_out(changes: dict[str, str], why: str) -> None:
    found = with_line(7, **changes)
    assert not found.shown_to_reader and any(why in failure for failure in found.failures)


@pytest.mark.parametrize(
    "means",
    [
        "The last dose must be at least 15 days ago.",  # the rule says "fifteen"
        "For groups 4 and 5, some time must pass.",  # a heading the splitter does not name
    ],
)
def test_a_number_may_come_from_the_rule_in_words_or_from_a_heading_above(means: str) -> None:
    assert with_line(5, means=means).shown_to_reader


def test_a_thousands_comma_is_not_another_number_and_the_next_rules_number_is() -> None:
    assert with_line(6, means="Platelets must be 1000 or more.").shown_to_reader
    assert "1,000".replace(",", "") in with_line(5, means="More than 1,000.").failures[0]


def test_a_line_that_is_not_a_rule_keeps_its_words_out() -> None:
    found = with_line(4, kind="introduction")
    assert not found.failures and not found.shown_to_reader and found.means == found.ask == ""
    assert found.warnings == ("words for a line that is not a rule, left out",)
    # Its words are not checked, because nobody sees them; whose line it is still is.
    assert not with_line(4, kind="note", means="eligible 99", ask="").failures
    assert with_line(4, kind="note", starts="Another line of it").failures


def test_your_child_is_for_the_question_only() -> None:
    assert with_line(7, means="Your child must sign.").warnings == ('means says "your"',)


@pytest.mark.parametrize(
    ("rule", "means", "gone"),
    [
        ("Age 6 months to 65 years", "The child must be at least 6 months old.", "the number 65"),
        ("Platelets ≥ 50 x 10^9/L", "Platelets must be 50 or more.", "the number 10"),
        ("STRATUM I: No relapse", "The cancer must not have come back.", "the group I"),
        ("Phase 2: DSRCT (Part B2): age 12 to 39", "They must be 12 to 39.", "the group 2, B2"),
        ("STEP 1: ALT ≤ 3 x ULN, or 5", "ALT must be at most 3 times normal.", "the number 5"),
        ("At least 14 days, or 21 if treated twice", "Wait 14 days, or longer.", "the number 21"),
    ],
)
def test_code_sees_a_number_or_a_group_that_is_gone(rule: str, means: str, gone: str) -> None:
    assert gone in plain.missing(line(1, "rule", INC, rule), words(means))


@pytest.mark.parametrize(
    ("rule", "means"),
    [
        ("Unable to reach 2nd remission", "They cannot reach a second remission."),
        ("At least 4 weeks (28 days) since antibodies", "At least 28 days must pass."),
        ("At least 7 days (1 week) before", "At least 7 days must pass."),
        ("STEP 1: Albumin >= 2 g/dL", "Albumin must be 2 g/dL or more."),
        ("GFR ≥ 70 mL/min/1.73 m^2", "GFR must be 70 mL/min/1.73 m² or more."),
        ("CD19-positive tumor per NCCN (Version 1.2020)", "The tumor has the CD19 marker."),
        ("WHO Classification (5th edition)", "The WHO classification names it."),
        ("One of: 1. Another illness 2. No donor", "Another illness, or no donor."),
        ("Cohorts 1 and 2: age over 6", "In Cohort 2 and Cohort 1, over 6."),
        ("Arm A: No strong inhibitors", "This group is for children who take none."),
        ("No fever for 2 days. Phase 1 only:", "There must be no fever for 2 days."),
        ("eGFR ≥ 70 The equation is: 0.413 x height", "eGFR must be 70 or more."),
        ("Must be 5 to 9, or 10 to 12", "It must be 5 to 9. The full rule lists more."),
        ("Must be fifteen or older", "The child must be 15 or older."),
        ("0 to 20 years", "From birth to 20 years."),
    ],
)
def test_code_lets_a_number_go_that_was_said_another_way(rule: str, means: str) -> None:
    assert plain.missing(line(1, "rule", INC, rule), words(means)) == ()


def test_more_to_read_never_excuses_a_group() -> None:
    rule = line(1, "rule", INC, "Stratum II: Alive and 20 or younger")
    assert plain.missing(rule, words("Alive. The full rule lists more.")) == ("the group II",)


@pytest.mark.parametrize(
    ("section", "text", "kept"),
    [
        (EXC, "All parents must sign the pretend form", True),
        (EXC, "Pretend heart trouble should all be < grade 2", True),
        (EXC, "Patients must not donate pretend cells during the study", True),
        (EXC, "A pretend test is required; the trial pays for it", True),
        (INC, "All parents must sign the pretend form", False),
        (EXC, "Patients must not have a pretend infection", False),
        (EXC, "Patients who must take pretend pills are not eligible", False),
        (EXC, "Pregnant; others must have a pretend test", False),
        (EXC, "Pretend steroids (the last dose must be a day before)", False),
        (EXC, "Pretend surgery within 28 days. Wounds must be healed", False),
        (EXC, "Anticipated need to give pretend cells", False),
        (EXC, "A pretend infection", False),
        (EXC, "3. People are eligible if they agree to pretend birth control", True),
        (EXC, "Pretend creams are permitted", True),
        (EXC, "1. No prior pretend treatment. Note: pills are allowed", True),
        (EXC, "No suitable pretend donor", False),
        (EXC, "A pretend infection (positive test). Past infections are allowed", False),
        (EXC, "People with a pretend illness are not eligible", False),
        (INC, "People with a pretend illness are eligible", False),
        (EXC, "4. Pretend scan at least 3 months before the trial", True),
        (EXC, "Pretend scan >= 2 weeks", True),
        (EXC, "People >= 547 days of age with a pretend illness", False),
        (EXC, "Pretend scan within 3 months", False),
        (EXC, "Able to give pretend consent", True),
        (EXC, "Pregnancy and birth. People must have a clear pretend scan", True),
        (EXC, "Pregnancy and birth. People with a bad pretend scan", False),
        (EXC, "Pretend illness. People must have a clear pretend scan", False),
        (EXC, "Age > 60 months", False),
        (EXC, "Donor meets the pretend rules", True),
        (EXC, "Negative pretend test", True),
        (EXC, "Pretend pills should not be given on days when the drug is taken", True),
        (EXC, "Pretend pills should not have been given", False),
        (EXC, "People who are enrolled on another pretend study", False),
    ],
)
def test_an_exclusion_line_that_asks_for_something_is_kept_back(
    section: str, text: str, kept: bool
) -> None:
    rule = line(1, "rule", section, text)
    assert plain.against(TRIAL, rule, words("The child has it.")) is kept
    note = dataclasses.replace(words(""), kind="against_list")
    assert not plain.against(TRIAL, rule, note)


@pytest.mark.parametrize(
    ("above", "text", "kept"),
    [
        ("Must have recovered as follows:", "Pretend radiation to the arm", True),
        ("Must have recovered as follows:", "Pretend surgery within 14 days", False),
        ("Must have recovered as follows:", "Patients who had pretend surgery", False),
        ("Do not meet these waits:", "14 days or more after pretend surgery", False),
        ("Do not meet these waits:", ">= 14 days after pretend surgery", False),
        ("Any of these illnesses:", "Pretend flu", False),
    ],
)
def test_a_line_is_read_under_the_line_above_it(above: str, text: str, kept: bool) -> None:
    opens = line(1, "lead_in", EXC, above)
    rule = line(2, "rule", EXC, text, 1)
    trial = dataclasses.replace(TRIAL, lines=(opens, rule))
    assert plain.against(trial, rule, words("The child has it.")) is kept


@pytest.mark.parametrize(
    ("text", "kept"),
    [
        ("2. Karnofsky for people >16yo and Lansky <16yo.", True),
        ("Performance Status:", True),
        ("Lansky score of 50 or more", False),
        ("ECOG 0 to 2 for people over 16 years", False),
        ("Inadequate performance status", False),
        ("People in a wheelchair count as walking for the performance score", False),
        ("9. Organ Function", True),
        ("2. Pretend testing/matching", True),
        ("Diagnosis", True),
        ("Adequate organ function", False),
        ("People without a pretend diagnosis", False),
        ("Pretend creatinine based on age/gender", True),
        ("Pretend creatinine based on age: 0.6 to 1.4", False),
        ("Pretend creatinine based on age as follows:", False),
        ("Prior therapies", True),
        ("Agree to undergo pretend testing", False),
        ("Additional requirements for pretend testing after the study", True),
        ("Other pretend criteria may apply", True),
        ("Pretend tumor", False),
    ],
)
def test_a_line_that_names_only_a_topic_is_kept_back(text: str, kept: bool) -> None:
    for section in plain.LISTS:
        rule = line(1, "rule", section, text)
        assert plain.unclear(TRIAL, rule, words("The child has it.")) is kept
        both = kept or plain.against(TRIAL, rule, words("The child has it."))
        assert plain.kept_back(TRIAL, rule, words("The child has it.")) is both
    opens = line(1, "lead_in", INC, text)
    assert not plain.unclear(TRIAL, opens, words("The child has it."))


@pytest.mark.parametrize(
    ("first", "second", "kept"),
    [
        ("Known trouble with the pretend", "medicine used before the cells", True),
        ("Known trouble with the pretend medicine.", "medicine used before the cells", False),
        ("known trouble with the pretend medicine", "medicine used before the cells", False),
        ("Known trouble with the pretend pill or", "medicine used before the cells", False),
        ("Known trouble with the pretend medicine", "Medicine used before the cells", False),
    ],
)
def test_the_second_half_of_a_sentence_is_unclear(first: str, second: str, kept: bool) -> None:
    halves = (line(1, "rule", EXC, first), line(2, "rule", EXC, second))
    trial = dataclasses.replace(TRIAL, lines=halves)
    assert plain.unclear(trial, halves[1], words("The child has it.")) is kept


def test_a_treatment_and_nothing_else_is_unclear_only_where_things_are_asked_for() -> None:
    said = words("The child has it.")
    for text in ("Corticosteroids", "3. Growth factors:", "Prior radiation therapy"):
        assert plain.unclear(TRIAL, line(1, "rule", INC, text), said)
        assert not plain.unclear(TRIAL, line(1, "rule", EXC, text), said)
    assert not plain.unclear(TRIAL, line(1, "rule", INC, "Pretend focal radiation"), said)


def test_a_line_without_shown_words_misses_nothing() -> None:
    rule = line(1, "rule", INC, "Age 6 to 65")
    failed = dataclasses.replace(words("Age 6."), failures=("too long",))
    note = dataclasses.replace(words("Age 6."), kind="note")
    assert plain.missing(rule, failed) == plain.missing(rule, note) == ()


# --- the second reader, who looks for what is gone ----


GAP_CALLS = plain.gaps_calls(TRIAL, written(*GOOD).lines, GAPPER, HAIKU)


def gap(position: int, **changes: Any) -> dict[str, Any]:
    base = {"position": position, "parts": ["a", "b"], "gone": [], "why": "", "serious": False}
    return {**base, **changes}


def gaps(*items: dict[str, Any]) -> dict[int, plain.Gap]:
    return plain.check_gaps(GAP_CALLS[0], reply({"lines": list(items)}, HAIKU.model), HAIKU.model)


def test_the_second_reader_is_asked_about_the_words_that_passed_and_not_shown_the_question() -> (
    None
):
    (call,) = GAP_CALLS  # the exclusion list has no words here
    assert (call.request_id, call.positions) == ("g-NCT90000001-inc-1", (4, 5, 6, 7))
    user = call.body["messages"][0]["content"]
    assert user.count("MEANS: ") == 4 and "ASK" not in user
    fields = call.body["output_config"]["format"]["schema"]["properties"]["lines"]["items"]
    assert list(fields["properties"]) == ["position", "parts", "gone", "why", "serious"]


def test_a_serious_gap_withholds_and_a_line_nobody_looked_at_is_withheld_too() -> None:
    found = gaps(gap(4), gap(5, gone=["the wait"], serious=True), gap(6, gone=["a name"]))
    assert [found[p].withholds for p in (4, 5, 6, 7)] == [False, True, False, True]
    assert found[7].failure == "left out of the reply"
    assert gaps(gap(4), gap(4))[4].withholds
    bad = gaps(gap(4, parts=[1]), gap(5), gap(6), gap(7))
    assert all(one.withholds for one in bad.values())


# --- the reader's reply ----------------------------------------------------------------------


READ_CALL = plain.read_call(TRIAL, written(*GOOD).lines, READER, SONNET)


def fault(position: int, name: str, serious: bool) -> dict[str, Any]:
    return {
        "position": position,
        "why": "It says  another thing.",
        "fault": name,
        "serious": serious,
    }


def read(*faults: dict[str, Any]) -> plain.ReadResult:
    assert READ_CALL is not None
    return plain.check_read(
        READ_CALL, reply({"faults": list(faults)}, SONNET.model), SONNET.model, "read-v1"
    )


def test_the_readers_serious_faults_are_the_ones_that_withhold() -> None:
    found = read(fault(5, "wider", True), fault(6, "wider", False), fault(10, "added", True))
    assert found.failure is None and found.ignored == 1  # nobody asked about 10
    assert found.serious(5) and not found.serious(6) and not found.serious(7)
    assert found.faults[0].why == "It says another thing."


@pytest.mark.parametrize("name", sorted(plain.ALWAYS_SERIOUS))
def test_a_rule_turned_round_is_serious_whatever_the_reader_calls_it(name: str) -> None:
    assert read(fault(5, name, False)).serious(5)


def test_a_clean_trial_was_read_and_a_reply_that_is_not_whole_was_not() -> None:
    assert read().failure is None
    assert READ_CALL is not None
    # Sonnet 5.6 can end this way, billed, with nothing usable in it.
    cut = reply({"faults": []}, SONNET.model, "schema_enforcement_failed")
    assert plain.check_read(READ_CALL, cut, SONNET.model, "read-v1").failure is not None
    assert plain.check_read(READ_CALL, None, SONNET.model, "read-v1").failure == "no reply"
    odd = reply({"faults": [fault(5, "ugly", True)]}, SONNET.model)
    assert plain.check_read(READ_CALL, odd, SONNET.model, "read-v1").failure is not None


def test_from_read_v4_the_choices_come_first_and_must_be_there() -> None:
    assert READ_CALL is not None
    fields = list(plain.read_schema("read-v4")["properties"])
    assert fields == ["choices", "faults"]

    def check(value: Any) -> plain.ReadResult:
        return plain.check_read(READ_CALL, reply(value, SONNET.model), SONNET.model, "read-v4")

    found = check({"choices": [5, 6], "faults": [fault(5, "together", True)]})
    assert found.choices == (5, 6) and found.serious(5)
    missing: dict[str, Any] = {"faults": []}
    for bad in (missing, {**missing, "choices": ["5"]}, {**missing, "choices": None}):
        assert check(bad).failure is not None


# --- the prompts ------------------------------------------------------------------------------


VERSIONS = sorted(path.name for path in PROMPTS.iterdir() if path.is_dir())
WRITERS = [plain.load_prompt(PROMPTS, WRITE, name) for name in VERSIONS if name.startswith("plain")]
READERS = [plain.load_prompt(PROMPTS, READ, name) for name in VERSIONS if name.startswith("read")]


def test_the_prompts_name_every_kind_and_fault_the_code_accepts_and_no_other() -> None:
    for prompt in WRITERS:
        kinds = re.findall(r'^- "([a-z_]+)": ', prompt.files["system.txt"], re.MULTILINE)
        assert tuple(kinds) == plain.KINDS, prompt.version
    for prompt in READERS:
        named = re.findall(r'^- "([a-z_]+)": ', prompt.files["system.txt"], re.MULTILINE)
        assert sorted(named) == sorted((*plain.FAULTS, "serious", "minor")), prompt.version


def test_the_writer_is_told_every_never_word_the_check_would_throw_its_words_away_for() -> None:
    # Nobody writes these about one trial's rule.
    apart = {"AI doctor", "as accurate as a doctor", "finds trials for you"}
    for prompt in WRITERS:
        text = prompt.files["system.txt"]
        warned = text[text.index("SOME WORDS ARE NEVER USED") :]
        for term in wording.TERMS:
            if term.name not in apart and not term.name.startswith("can "):
                assert term.pattern.search(warned), (prompt.version, term.name)
        assert "- join, " in warned


def test_the_prompts_know_no_story() -> None:
    for prompt in (*WRITERS, *READERS, GAPPER):
        everything = " ".join(prompt.files.values())
        assert not re.search(r"\b(?:Nora|Sam|Jess|Lily|Mia|story|stories)\b", everything)


def test_every_version_of_a_prompt_has_its_line_of_history() -> None:
    history = (PROMPTS / "CHANGES.md").read_text(encoding="utf-8")
    assert all(f"| `{version}` |" in history for version in VERSIONS)


@pytest.mark.parametrize("version", ["read-v1", "plain-v0", "plain", "../prompts/plain-v1"])
def test_a_prompt_that_is_not_the_stages_is_refused(version: str) -> None:
    with pytest.raises(plain.PlainError):
        plain.load_prompt(PROMPTS, WRITE, version)


# --- the real trials ----------------------------------------------------------------------------


def test_every_line_of_every_trial_is_asked_about_exactly_once_in_calls_of_at_most_25() -> None:
    found = snapshot.load(snapshot.latest())
    lines = calls = 0
    for path in sorted(trials.TRIALS.iterdir()):
        file = json.loads(path.read_text(encoding="utf-8"))
        if file["lines"] is None:
            with pytest.raises(plain.PlainError, match="not in two lists"):
                plain.load_trial(trials.TRIALS, found.studies[path.stem], path.stem)
            continue
        trial = plain.load_trial(trials.TRIALS, found.studies[path.stem], path.stem)
        asked = [
            p for section in plain.LISTS for chunk in plain.chunks(trial, section) for p in chunk
        ]
        wanted = [
            row["position"]
            for row in file["lines"]
            if row["kind"] in ("rule", "lead_in") and not row.get("says_none")
        ]
        assert sorted(asked) == wanted, path.stem
        built = plain.write_calls(trial, WRITER, HAIKU)
        assert all(0 < len(call.positions) <= 25 for call in built), path.stem
        for call in built:
            user = call.body["messages"][0]["content"]
            assert all(f"[{position}] " in user for position in call.positions), call.request_id
        lines += len(asked)
        calls += len(built)
    assert (lines, calls) == (15316, 1304)
