"""The checks on a judgment reply: each failure, the site's labels, the evidence rule and the warning."""

from __future__ import annotations

import json
from collections.abc import Mapping
from typing import Any

import pytest

from nightingale_coxcomb.demo import judgments, requests, roles
from tests.demo.run_fixtures import DEV_TRIALS, SENTENCES, item, message, trial

NCT = DEV_TRIALS[0]
MODEL = "claude-haiku-5-5"
TRIAL = trial(NCT, roles.DEVELOPMENT)


def call(section: str = "inclusion", positions: tuple[int, ...] = (2, 3, 4, 5)) -> requests.Call:
    return requests.Call("j-x-1", "judgment", NCT, section, positions, {"model": MODEL})


def reply(text: str, model: str = MODEL, stop: str = "end_turn") -> dict[str, Any]:
    return {
        "custom_id": "j-x-1",
        "result": {"type": "succeeded", "message": message(text, model, stop=stop)},
    }


def items(*listed: Mapping[str, Any]) -> str:
    return json.dumps({"lines": list(listed)})


def good(position: int, **changes: Any) -> dict[str, Any]:
    section = TRIAL.line(position).section
    label = "included" if section == "inclusion" else "excluded"
    base = item(position, TRIAL.line(position).text, label, [1])
    return {**base, **changes}


def check(text: str, a_call: requests.Call | None = None) -> judgments.CallResult:
    return judgments.check_call(a_call or call(), reply(text), TRIAL, len(SENTENCES))


# --- the whole call ------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("saved", "why"),
    [
        (None, "no reply"),
        ({"result": {"type": "errored"}}, "no reply"),
        (reply(items(), stop="max_tokens"), "max_tokens"),
        (reply(items(), model="claude-sonnet-5-5"), "another model"),
        (reply('{"lines": ['), "not JSON"),
        (reply("[1]"), "not the JSON"),
        (reply('{"lines": [], "more": 1}'), "not the JSON"),
        (reply('{"lines": [{"position": true}]}'), "not the JSON"),
        (reply('{"lines": [{"position": "3"}]}'), "not the JSON"),
        (reply('{"lines": [], "lines": []}'), "not JSON"),
    ],
)
def test_a_call_that_is_not_whole_fails_every_line(saved: Any, why: str) -> None:
    result = judgments.check_call(call(), saved, TRIAL, len(SENTENCES))
    assert result.failure is not None and why in result.failure
    assert sorted(result.lines) == [2, 3, 4, 5]
    assert all(not x.passed and x.label is None for x in result.lines.values())


# --- each line on its own -------------------------------------------------------------------


@pytest.mark.parametrize(
    ("change", "why"),
    [
        ({"label": "excluded"}, "label"),
        ({"label": None}, "label"),
        ({"quote": "Some other rule"}, "quote"),
        ({"quote": "pretend type a"}, "quote"),
        ({"sentences": [3]}, "sentences"),
        ({"sentences": [-1]}, "sentences"),
        ({"sentences": [True]}, "sentences"),
        ({"sentences": "1"}, "sentences"),
        ({"timing": "no"}, "timing"),
        ({"option": 0}, "option"),
        ({"reason": None}, "reason"),
        ({"extra": 1}, "extra"),
    ],
)
def test_one_bad_line_fails_alone(change: dict[str, Any], why: str) -> None:
    result = check(items(good(2), {**good(3), **change}, good(4), good(5)))
    assert result.failure is None
    failed = result.lines[3]
    assert not failed.passed and str(failed.failure).startswith(why) and failed.label is None
    assert all(result.lines[p].passed for p in (2, 4, 5))


def test_the_first_failure_wins() -> None:
    result = check(
        items({**good(3), "label": "x", "quote": "y", "sentences": [9]}), call(positions=(3,))
    )
    assert str(result.lines[3].failure).startswith("label")


def test_a_missing_or_doubled_position_fails_alone_and_others_are_ignored() -> None:
    result = check(items(good(2), good(3), good(3), good(5), good(8)))
    assert result.lines[4].failure == "position: missing from the reply"
    assert result.lines[3].failure == "position: given twice"
    assert result.lines[2].passed and result.lines[5].passed
    assert result.ignored == 1


def test_labels_are_compared_without_regard_to_capitals_and_stored_canonical() -> None:
    result = check(items(good(3, label="Not Enough Information")), call(positions=(3,)))
    assert result.lines[3].model_label == "not enough information"
    assert result.lines[3].label == requests.NOT_SAID


def test_the_quote_is_compared_once_whitespace_is_evened() -> None:
    result = check(
        items(item(8, "  Has a made-up thing ", "excluded", [0])), call("exclusion", (8,))
    )
    assert result.lines[8].passed


@pytest.mark.parametrize(
    ("text", "quote", "same"),
    [
        ("4. Age of 1 year or more", "Age of 1 year or more", True),
        ("4. Age of 1 year or more", "4. Age of 1 year or more", True),
        ("b) Hepatitis B or C.", "Hepatitis B or C.", True),
        ("(iii) No infection", "No infection", True),
        ("4. Age of 1 year or more", "5. Age of 1 year or more", False),
        ("4. Age of 1 year or more", "Age of 1 year", False),
        ("1. 2. Two marks", "Two marks", False),
        ("1.5 mg a day or less", "5 mg a day or less", False),
        ("No infection", "infection", False),
        ("4. ", "", False),
    ],
)
def test_a_quote_may_leave_out_only_the_trials_own_number(
    text: str, quote: str, same: bool
) -> None:
    assert judgments._is_the_line(quote, text) is same


def test_cited_sentences_lose_duplicates_and_keep_their_order() -> None:
    result = check(items(good(3, sentences=[2, 0, 2])), call(positions=(3,)))
    assert result.lines[3].sentences == (2, 0)


# --- the site's label ---------------------------------------------------------------------


@pytest.mark.parametrize(
    ("section", "label", "site"),
    [
        ("inclusion", "included", "Doesn't seem to stand in the way"),
        ("inclusion", "not included", "May stand in the way"),
        ("inclusion", "not enough information", "The story doesn't say. Ask the care team."),
        ("inclusion", "not applicable", "Doesn't seem to apply to this story"),
        ("exclusion", "excluded", "May stand in the way"),
        ("exclusion", "not excluded", "Doesn't seem to stand in the way"),
        ("exclusion", "not enough information", "The story doesn't say. Ask the care team."),
        ("exclusion", "not applicable", "Doesn't seem to apply to this story"),
    ],
)
def test_the_site_label_for_every_list_and_label(section: str, label: str, site: str) -> None:
    position = 3 if section == "inclusion" else 8
    line = TRIAL.line(position)
    result = judgments.judge_line(
        item(position, line.text, label, [0]), line, section, len(SENTENCES)
    )
    assert result.label == site and not result.changed
    assert set(judgments.SITE_LABEL) == {
        (s, label_) for s, labels in requests.MODEL_LABELS.items() for label_ in labels
    }


@pytest.mark.parametrize("label", ["included", "not included", "not applicable"])
def test_a_label_with_no_sentence_becomes_the_story_does_not_say(label: str) -> None:
    result = check(items(good(3, label=label, sentences=[], option=True)), call(positions=(3,)))
    judged = result.lines[3]
    assert judged.label == requests.NOT_SAID and judged.changed
    assert judged.model_label == label and judged.option is False


def test_not_enough_information_with_no_sentence_is_not_a_change() -> None:
    result = check(
        items(good(3, label="not enough information", sentences=[])), call(positions=(3,))
    )
    assert result.lines[3].passed and not result.lines[3].changed


def test_coded_lines_are_labelled_by_code() -> None:
    coded = judgments.coded(TRIAL.line(9))
    assert coded.label == requests.NOT_SAID and coded.decided_by == "roles"
    assert coded.sentences == () and coded.passed and not coded.changed


# --- the warning about a group -------------------------------------------------------------


def results(labels: dict[int, str]) -> dict[int, judgments.Judged]:
    found = check(
        items(*[good(p, label=label) for p, label in labels.items()]), call(positions=tuple(labels))
    )
    return dict(found.lines)


def test_every_line_under_a_lead_in_not_applicable_is_warned() -> None:
    marked = judgments.mark_groups(TRIAL, results({3: "not applicable", 4: "not applicable"}))
    assert marked[3].warnings and marked[4].warnings and marked[3].passed


def test_one_line_that_applies_or_one_missing_means_no_warning() -> None:
    assert not judgments.mark_groups(TRIAL, results({3: "not applicable", 4: "included"}))[
        3
    ].warnings
    assert not judgments.mark_groups(TRIAL, results({3: "not applicable"}))[3].warnings


@pytest.mark.parametrize("label", ["excluded", "not excluded", "not applicable"])
def test_an_uncited_label_on_the_other_list_becomes_the_story_does_not_say_too(label: str) -> None:
    result = check(items(good(8, label=label, sentences=[])), call("exclusion", (8,)))
    assert result.lines[8].label == requests.NOT_SAID and result.lines[8].changed
