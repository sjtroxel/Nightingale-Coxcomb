"""The exclusion list is strict, and applying it refuses anything that does not fit the judgments.

Mutation checks recorded in the Phase 1.5 IMPLEMENTATION doc §14a: ``apply`` ignoring a patient mismatch fails
``test_a_wrong_patient_is_refused``; the list not applied at all fails ``test_apply_splits_*`` here and the
884 test in ``test_known_answers.py``.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from nightingale_coxcomb.instrument.exclusions import (
    ENTRY_KEYS,
    ExclusionError,
    apply,
    load_exclusions,
    parse_exclusions,
)
from nightingale_coxcomb.instrument.labels import Judgment
from tests.label_fixtures import EXCLUSIONS_V1

ENTRY = {
    "annotation_id": "883",
    "patient_id": '"sigir-201519"',
    "trial_id": '"NCT02213809"',
    "reason": '"empty"',
    "source": '"test"',
}


def entry_text(**changes: str | None) -> str:
    """One [[exclude]] table; a value of None leaves that key out."""
    values = {**ENTRY, **changes}
    lines = [f"{key} = {value}" for key, value in values.items() if value is not None]
    return "[[exclude]]\n" + "\n".join(lines) + "\n"


def toml_text(*entries: str, header: str = "version = 1\n") -> bytes:
    return (header + "\n".join(entries)).encode("utf-8")


def judgments() -> list[Judgment]:
    return [
        Judgment(7, "p-a", "NCT00000007", "inclusion", "included", ()),
        Judgment(883, "sigir-201519", "NCT02213809", "exclusion", "not excluded", ()),
        Judgment(886, "sigir-201519", "NCT00806091", "exclusion", "not excluded", ()),
        Judgment(9, "p-b", "NCT00000009", "inclusion", "not included", ()),
    ]


# --- the real list -----------------------------------------------------------


def test_version_1_is_the_two_rules_of_planning_07() -> None:
    exclusions = load_exclusions(EXCLUSIONS_V1)
    assert exclusions.version == 1
    assert [(e.annotation_id, e.patient_id, e.trial_id) for e in exclusions.entries] == [
        (883, "sigir-201519", "NCT02213809"),
        (886, "sigir-201519", "NCT00806091"),
    ]
    assert all(e.reason and e.source for e in exclusions.entries)


def test_the_sha256_is_that_of_the_files_bytes() -> None:
    exclusions = load_exclusions(EXCLUSIONS_V1)
    assert exclusions.sha256 == hashlib.sha256(EXCLUSIONS_V1.read_bytes()).hexdigest()


def test_the_list_is_hashed_over_the_bytes_that_were_parsed() -> None:
    body = toml_text(entry_text())
    assert parse_exclusions(body).sha256 == hashlib.sha256(body).hexdigest()
    assert parse_exclusions(body + b"# a comment\n").sha256 != parse_exclusions(body).sha256


def test_a_missing_file_is_refused(tmp_path: Path) -> None:
    with pytest.raises(ExclusionError, match="cannot read"):
        load_exclusions(tmp_path / "nope.toml")


# --- apply -------------------------------------------------------------------


def test_apply_splits_the_judgments_and_keeps_the_reasons() -> None:
    exclusions = parse_exclusions(
        toml_text(
            entry_text(reason='"first reason"', source='"first source"'),
            entry_text(
                annotation_id="886",
                trial_id='"NCT00806091"',
                reason='"second reason"',
                source='"second source"',
            ),
        )
    )
    applied = apply(judgments(), exclusions)
    assert [j.annotation_id for j in applied.kept] == [7, 9]
    assert [(x.judgment.annotation_id, x.reason, x.source) for x in applied.excluded] == [
        (883, "first reason", "first source"),
        (886, "second reason", "second source"),
    ]
    assert applied.version == 1
    assert applied.sha256 == exclusions.sha256


def test_apply_keeps_the_judgments_order() -> None:
    exclusions = parse_exclusions(toml_text(entry_text()))
    kept = apply(reversed(judgments()), exclusions).kept
    assert [j.annotation_id for j in kept] == [9, 886, 7]


def test_an_unknown_id_is_refused() -> None:
    exclusions = parse_exclusions(toml_text(entry_text(annotation_id="5000")))
    with pytest.raises(ExclusionError, match="annotation_id 5000: no such judgment"):
        apply(judgments(), exclusions)


def test_a_wrong_patient_is_refused() -> None:
    exclusions = parse_exclusions(toml_text(entry_text(patient_id='"sigir-201520"')))
    with pytest.raises(ExclusionError, match="annotation_id 883: `patient_id` does not match"):
        apply(judgments(), exclusions)


def test_a_wrong_trial_is_refused() -> None:
    exclusions = parse_exclusions(toml_text(entry_text(trial_id='"NCT00000000"')))
    with pytest.raises(ExclusionError, match="annotation_id 883: `trial_id` does not match"):
        apply(judgments(), exclusions)


def test_a_duplicate_entry_is_refused() -> None:
    exclusions = parse_exclusions(toml_text(entry_text(), entry_text()))
    with pytest.raises(ExclusionError, match="annotation_id 883: listed more than once"):
        apply(judgments(), exclusions)


def test_judgments_that_repeat_an_id_are_refused() -> None:
    exclusions = parse_exclusions(toml_text(entry_text()))
    with pytest.raises(ExclusionError, match="appears twice"):
        apply([*judgments(), judgments()[0]], exclusions)


# --- the file's own rules ------------------------------------------------------


@pytest.mark.parametrize("key", ENTRY_KEYS)
def test_a_missing_field_is_refused(key: str) -> None:
    with pytest.raises(ExclusionError, match=f"missing `{key}`"):
        parse_exclusions(toml_text(entry_text(**{key: None})))


def test_an_unknown_key_in_an_entry_is_refused() -> None:
    body = toml_text(entry_text() + 'note = "extra"\n')
    with pytest.raises(ExclusionError, match="unknown key"):
        parse_exclusions(body)


def test_an_unknown_top_level_key_is_refused() -> None:
    body = toml_text(entry_text(), header='version = 1\nname = "x"\n')
    with pytest.raises(ExclusionError, match="unknown top-level key"):
        parse_exclusions(body)


@pytest.mark.parametrize("header", ["", "version = 0\n", "version = true\n", 'version = "1"\n'])
def test_a_missing_or_bad_version_is_refused(header: str) -> None:
    with pytest.raises(ExclusionError, match="version"):
        parse_exclusions(toml_text(entry_text(), header=header))


def test_a_list_with_no_entries_is_refused() -> None:
    with pytest.raises(ExclusionError, match="no \\[\\[exclude\\]\\] entries"):
        parse_exclusions(b"version = 1\n")


@pytest.mark.parametrize(
    "changes",
    [
        {"annotation_id": '"883"'},
        {"annotation_id": "true"},
        {"patient_id": '""'},
        {"trial_id": "5"},
        {"reason": '""'},
        {"source": "1"},
    ],
)
def test_a_badly_typed_field_is_refused(changes: dict[str, str]) -> None:
    with pytest.raises(ExclusionError):
        parse_exclusions(toml_text(entry_text(**changes)))


def test_text_that_is_not_toml_is_refused() -> None:
    with pytest.raises(ExclusionError, match="not valid"):
        parse_exclusions(b"version = = 1")
    with pytest.raises(ExclusionError, match="not valid"):
        parse_exclusions(b"\xff\xfe")
