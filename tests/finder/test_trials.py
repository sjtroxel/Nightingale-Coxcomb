"""``finder/trials.py``: every word of every trial's rules is in its file, on the list the trial put it on."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest

from nightingale_coxcomb.finder import cli, snapshot, trials

FOUND = snapshot.load(snapshot.latest())
FILES = {
    path.stem: json.loads(path.read_text(encoding="utf-8")) for path in trials.TRIALS.iterdir()
}


def _letters(text: str) -> str:
    """What must not be lost: letters and digits, in order. Marks and escapes are layout."""
    return re.sub(r"[\W_]+", "", text)


def test_every_trial_with_a_page_has_a_file_and_the_55_are_whole() -> None:
    whole = {nct_id for nct_id, file in FILES.items() if file["lines"] is None}
    assert (len(FILES), len(whole)) == (622, 55)
    # Its "2. Treatment eligibility" would be on the list of reasons to be turned away.
    assert "NCT07148050" in whole


def test_no_word_of_a_trial_is_lost() -> None:
    """The item's own number or letter ("a.", "3)") may go: the page numbers the lines."""
    mark = re.compile(r"(?m)^[\s>*•◦▪‣·+o-]*(?:\(?[A-Za-z0-9.\\-]{1,8}[.)]\s*)*")
    for nct_id, file in FILES.items():
        if file["lines"] is None:
            continue
        written = trials._signs(trials.criteria_of(FOUND.studies[nct_id], nct_id))
        shown = _letters(" ".join(line["text"] for line in file["lines"]))
        for row in re.sub(r"<!--.*?-->", "", written).splitlines():
            assert _letters(mark.sub("", row)) in shown, nct_id


def test_what_a_line_stands_under_comes_before_it_and_is_of_its_kind() -> None:
    for nct_id, file in FILES.items():
        kinds: dict[int, str] = {}
        for line in file["lines"] or []:
            at = f"{nct_id} {line['position']}"
            assert all(kinds[p] in ("heading", "section_heading") for p in line["headings"]), at
            assert all(kinds[p] == "lead_in" for p in line["lead_ins"]), at
            kinds[line["position"]] = line["kind"]
            if line["kind"] in ("rule", "lead_in"):
                assert line["list"] in ("inclusion", "exclusion"), at


def test_no_rule_stands_under_one_of_the_other_list() -> None:
    for nct_id, file in FILES.items():
        on = {line["position"]: line["list"] for line in file["lines"] or []}
        for line in file["lines"] or []:
            assert all(on[above] == line["list"] for above in line["lead_ins"]), nct_id
    first_exclusion = next(
        line
        for line in FILES["NCT06023641"]["lines"]
        if line["kind"] == "rule" and line["list"] == "exclusion"
    )
    assert first_exclusion["lead_ins"] == []


def test_a_heading_no_rule_names_is_still_in_the_file() -> None:
    texts = [line["text"] for line in FILES["NCT04588922"]["lines"]]
    assert "For Groups 4 and 5:" in texts


@pytest.mark.parametrize(
    ("text", "none"),
    [
        ("None.", True),
        ("-N/A", True),
        ("none specified", True),
        ("There are no specific exclusion criteria for this study", True),
        ("None, all patients meeting the inclusion criteria will be eligible", False),
        ("There is no age restriction.", False),
        ("Group A: N/A", False),
        ("No prior chemotherapy", False),
    ],
)
def test_a_rule_that_says_there_is_none(text: str, none: bool) -> None:
    assert trials.says_none(text) is none


def _lines(criteria: str) -> list[dict[str, Any]] | None:
    return trials.lines_of(criteria, "NCT00000001")


def test_a_trial_not_in_two_lists_has_no_lines() -> None:
    assert _lines("* Diagnosis of a tumor\n* Age 1 to 21") is None
    assert _lines("1. Part one\n\n   Inclusion Criteria:\n   * Age 1 to 21") is None
    found = _lines("Inclusion Criteria:\n\n* Age 1 to 21\n\nExclusion Criteria:\n\n* None")
    assert found is not None
    assert [line.get("says_none", False) for line in found] == [False, False, False, True]


def test_a_sign_written_twice_escaped_is_the_sign() -> None:
    found = _lines("Inclusion Criteria:\n\n* Bilirubin \\&lt; 2.5 x ULN")
    assert found is not None
    assert found[1]["text"] == "Bilirubin < 2.5 x ULN"


def test_a_line_with_no_word_is_not_a_rule() -> None:
    found = _lines("Inclusion Criteria:\n\n* Age 1 to 21\n* .")
    assert found is not None
    assert [line["text"] for line in found] == ["Inclusion Criteria:", "Age 1 to 21"]


def test_a_record_with_no_rules_is_refused() -> None:
    study = {"protocolSection": {"eligibilityModule": {"eligibilityCriteria": " \n"}}}
    with pytest.raises(trials.TrialsError, match="NCT00000001"):
        trials.criteria_of(study, "NCT00000001")


def test_write_and_differing(tmp_path: Path) -> None:
    built = {"NCT00000001.json": b"a", "NCT00000002.json": b"b"}
    assert trials.differing(built, tmp_path / "none") == sorted(built)
    (tmp_path / "NCT00000009.json").write_bytes(b"left the finder")
    trials.write(built, tmp_path)
    assert trials.differing(built, tmp_path) == []
    (tmp_path / "NCT00000002.json").write_bytes(b"changed")
    (tmp_path / "extra.txt").write_bytes(b"")
    assert trials.differing(built, tmp_path) == ["NCT00000002.json", "extra.txt"]


def test_check_fails_when_a_file_is_not_what_the_snapshot_gives(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(trials, "differing", lambda _: ["NCT00000001.json"])
    assert cli.main(["check"]) == 1
    assert "NCT00000001.json first" in capsys.readouterr().err
