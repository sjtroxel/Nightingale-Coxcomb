"""``demo/roles.json`` and the silence key, against the committed splits (Part B doc §4 and §9).

Which lines are judged is a reading, so no test can say a role is right. These prove the files are whole:
every trial is there, every position exists, each role sits on the kind of line it is for, and the development
trials are the next two in each story's draw order.
"""

from __future__ import annotations

import json
from typing import Any

import pytest

from nightingale_coxcomb.demo import ctgov, known_answer, roles, splitter
from tests.demo.builders import ROOT

DEMO = ROOT / "demo"
STORIES = ("all", "medullo", "nb", "osteo")
SHOWN_PER_STORY = 8
DEVELOPMENT_PER_STORY = 2
RULE_ROLES = {"note", "none", "against_list", "unclear"}

# position -> (kind, section); a line the splitter could not place has no section
Lines = dict[int, tuple[str, str | None]]


def _json(path: str) -> dict[str, Any]:
    body: dict[str, Any] = json.loads((DEMO / path).read_text(encoding="utf-8"))
    return body


ROLES = _json("roles.json")
KEY = _json("development/silence-key.json")


def _development() -> dict[str, str]:
    """Each story's next two passed trials after the first draw's eight, by draw value: NCT ID -> story.

    They stay the development trials whatever the corrected draw did: the prompts were developed on them."""
    found = {}
    for story in STORIES:
        drawn = _json(f"first-draw/sample/{story}.json")
        rest = [s for s in drawn["studies"] if not s["sampled"]]
        rest.sort(key=lambda s: s["draw_value"])
        found.update({s["nct_id"]: story for s in rest[:DEVELOPMENT_PER_STORY]})
        named = _json(f"sample/{story}.json")["development"]
        assert sorted(n for n, s in found.items() if s == story) == named
    return found


def _shown() -> set[str]:
    return {nct for story in STORIES for nct in _json(f"sample/{story}.json")["sampled"]}


@pytest.fixture(scope="module")
def lines() -> dict[str, Lines]:
    """Every line of the forty trials: the split files, and the locked splitter for the development ones."""
    found: dict[str, Lines] = {}
    for nct in _shown():
        units = _json(f"split/{nct}.json")["units"]
        found[nct] = {u["position"]: (u["kind"], u["section"]) for u in units}
    snapshot = ctgov.load_snapshot(DEMO / "snapshot" / ROLES["snapshot_date"])
    blocks = known_answer.blocks(snapshot)
    for nct in _development():
        found[nct] = {u.position: (u.kind, u.section) for u in splitter.split(blocks[nct]).units}
    return found


def _judged(nct: str, lines: Lines) -> set[int]:
    roles = {line["position"]: line["role"] for line in ROLES["trials"][nct]["lines"]}
    rules = {p for p, (kind, _) in lines.items() if kind == "rule" and p not in roles}
    return rules | {p for p, role in roles.items() if role == "requirement"}


def test_the_trials_are_the_shown_ones_and_the_next_two_of_each_story() -> None:
    uses = {nct: trial["use"] for nct, trial in ROLES["trials"].items()}
    assert {nct for nct, use in uses.items() if use == "shown"} == _shown()
    assert {nct for nct, use in uses.items() if use == "development"} == set(_development())
    assert len(uses) == len(STORIES) * (SHOWN_PER_STORY + DEVELOPMENT_PER_STORY)
    assert ROLES["splitter_version"] == splitter.SPLITTER_VERSION


def test_every_role_is_on_a_line_of_its_kind_once_with_a_reason(lines: dict[str, Lines]) -> None:
    assert set(ROLES["roles"]) == RULE_ROLES | {"requirement", "rule"}
    for nct, trial in ROLES["trials"].items():
        positions = [line["position"] for line in trial["lines"]]
        assert positions == sorted(set(positions)), nct
        for line in trial["lines"]:
            where = f"{nct} position {line['position']}"
            assert line["position"] in lines[nct], where
            kind, section = lines[nct][line["position"]]
            assert line["reason"].strip(), where
            if line["role"] == "requirement":
                assert kind == "lead_in", where
            else:
                assert line["role"] in RULE_ROLES and kind == "rule", where
            if line["role"] == "against_list":
                assert section == "exclusion", where


def test_the_counts_the_part_b_doc_gives(lines: dict[str, Lines]) -> None:
    shown = _shown()
    assert sum(len(_judged(nct, lines[nct])) for nct in shown) == 889  # 869 in the first draw
    coded = [
        line["role"]
        for nct in shown
        for line in ROLES["trials"][nct]["lines"]
        if line["role"] in {"against_list", "unclear"}
    ]
    assert len(coded) == 15  # 10 in the first draw
    assert sum(len(_judged(nct, lines[nct])) for nct in _development()) == 239


def test_the_silence_key_names_judged_lines_and_real_sentences(lines: dict[str, Lines]) -> None:
    stories = _development()
    assert set(KEY["trials"]) == set(stories)
    for nct, trial in KEY["trials"].items():
        assert trial["story"] == stories[nct]
        count = len(_json(f"stories/{trial['story']}/story-v1.json")["sentences"])
        positions = [entry["position"] for entry in trial["speaks"]]
        assert positions == sorted(set(positions)), nct
        assert set(positions) <= _judged(nct, lines[nct]), nct
        for entry in trial["speaks"]:
            assert entry["sentences"], nct
            assert all(0 <= sentence < count for sentence in entry["sentences"]), nct


def test_the_heading_that_says_the_words_wins_over_a_longer_one_that_holds_them() -> None:
    """Until 2026-12-26 "PROCUREMENT" was found inside the longer heading below it (NCT01853631)."""
    units = [
        {"position": 1, "kind": splitter.SECTION_HEADING, "text": "Group A Inclusion Criteria:"},
        {"position": 2, "kind": splitter.HEADING, "text": "BLOOD"},
        {"position": 3, "kind": splitter.HEADING, "text": "Consented for blood tests:"},
    ]
    found = roles.heading_positions_of(
        units, 3, ["Group A", "BLOOD", "Consented for blood tests"], ""
    )
    assert found == (1, 2, 3)


def test_no_line_stands_under_one_heading_twice() -> None:
    _, trials = roles.load_trials(ROOT / "demo")
    lines = [line for trial in trials.values() for line in trial.lines]
    assert len(lines) > 1000
    for line in lines:
        assert len(set(line.heading_positions)) == len(line.headings)
