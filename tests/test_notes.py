"""The notes reader asks for two named columns, never an answer, and refuses a patient whose rows disagree.

Mirrors ``tests/test_labels.py`` (Phase 2 IMPLEMENTATION doc §5.3). Every offline case runs on a small parquet
file whose answer columns and ``criterion_text`` column hold a sentinel string, so each test can prove that
text never reaches a record, a ``repr`` or an error message. The real label file is read at the end (it
runs in CI), and no test asserts or prints a note's text.
"""

from __future__ import annotations

import dataclasses
import hashlib
from pathlib import Path
from typing import Any

import pyarrow.parquet as pq
import pytest

from nightingale_coxcomb.testset import notes
from nightingale_coxcomb.testset.notes import COLUMNS, Notes, NotesFileError, parse_notes
from tests import inputs
from tests.label_fixtures import SENTINEL, parquet_bytes
from tests.testset_fixtures import ANSWER_COLUMNS, PATIENT_TEXT, fixture_row, fixture_rows

TWO = ("patient_id", "note")
NEVER_READ = (
    *ANSWER_COLUMNS,
    "annotation_id",
    "trial_id",
    "criterion_type",
    "criterion_text",
    "trial_title",
)


class Recorder:
    """A stand-in for ``pq.read_table`` that records each call and delegates to the real one."""

    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []
        self.column_names: list[list[str]] = []

    def __call__(self, source: Any, **kwargs: Any) -> Any:
        self.calls.append(kwargs)
        table = pq.read_table(source, **kwargs)
        self.column_names.append(list(table.column_names))
        return table


def sentinel_rows() -> list[dict[str, Any]]:
    """Rows whose criterion text, as well as every answer column, holds the sentinel."""
    return [{**row, "criterion_text": SENTINEL} for row in fixture_rows()]


def read(tmp_path: Path, rows: list[dict[str, Any]], **options: Any) -> Notes:
    return parse_notes(parquet_bytes(tmp_path / "labels.parquet", rows, **options))


def refusal(tmp_path: Path, rows: list[dict[str, Any]], **options: Any) -> str:
    with pytest.raises(NotesFileError) as caught:
        read(tmp_path, rows, **options)
    message = str(caught.value)
    assert SENTINEL not in message
    assert PATIENT_TEXT not in message
    return message


# --- the columns -------------------------------------------------------------


def test_columns_are_exactly_the_two_in_a_fixed_order() -> None:
    assert COLUMNS == TWO
    assert not set(COLUMNS) & set(NEVER_READ)


def test_read_table_is_asked_for_exactly_the_two_columns(tmp_path: Path) -> None:
    body = parquet_bytes(tmp_path / "labels.parquet", sentinel_rows())
    recorder = Recorder()
    parse_notes(body, read_table=recorder)
    assert recorder.calls == [{"columns": list(COLUMNS)}]
    assert recorder.column_names == [list(COLUMNS)]


def test_the_fixture_really_has_the_columns_that_must_not_be_read(tmp_path: Path) -> None:
    body = parquet_bytes(tmp_path / "labels.parquet", sentinel_rows())
    table = pq.read_table(tmp_path / "labels.parquet")
    assert set(NEVER_READ) <= set(table.column_names)
    assert SENTINEL.encode() in body


def test_the_sentinel_comes_back_nowhere(tmp_path: Path) -> None:
    result = read(tmp_path, sentinel_rows())
    assert SENTINEL not in repr(result)
    assert SENTINEL not in repr(dataclasses.asdict(result))


def test_the_record_holds_no_field_outside_the_two_columns() -> None:
    assert {field.name for field in dataclasses.fields(Notes)} == {"by_patient", "sha256"}


def test_a_table_with_any_other_column_is_refused(tmp_path: Path) -> None:
    body = parquet_bytes(tmp_path / "labels.parquet", sentinel_rows())

    def reads_everything(source: Any, **_: Any) -> Any:
        return pq.read_table(source)

    with pytest.raises(NotesFileError, match="not exactly the two"):
        parse_notes(body, read_table=reads_everything)


def test_a_missing_column_is_refused(tmp_path: Path) -> None:
    assert "could not be read" in refusal(tmp_path, sentinel_rows(), without=("note",))


def test_bytes_that_are_not_parquet_are_refused() -> None:
    with pytest.raises(NotesFileError, match="could not be read"):
        parse_notes(b"not a parquet file")


def test_a_file_with_no_rows_is_refused(tmp_path: Path) -> None:
    parquet_bytes(tmp_path / "labels.parquet", sentinel_rows())
    pq.write_table(
        pq.read_table(tmp_path / "labels.parquet").slice(0, 0), tmp_path / "empty.parquet"
    )
    with pytest.raises(NotesFileError, match="no rows"):
        parse_notes((tmp_path / "empty.parquet").read_bytes())


# --- the notes ---------------------------------------------------------------


def test_one_note_per_patient_even_when_the_rows_repeat_it(tmp_path: Path) -> None:
    result = read(tmp_path, sentinel_rows())
    assert dict(result.by_patient) == {
        "patient-0": f"1. {PATIENT_TEXT} zero.",
        "patient-1": f"1. {PATIENT_TEXT} one.",
        "patient-2": f"1. {PATIENT_TEXT} two.",
    }


def test_the_hash_is_the_hash_of_the_bytes_that_were_parsed(tmp_path: Path) -> None:
    body = parquet_bytes(tmp_path / "labels.parquet", sentinel_rows())
    assert parse_notes(body).sha256 == hashlib.sha256(body).hexdigest()


def test_a_note_is_returned_exactly_as_stored(tmp_path: Path) -> None:
    odd = "  1. Spaces,\ttabs and\nnewlines é — kept.  \n2. Second.  "
    assert read(tmp_path, [fixture_row(1, note=odd)]).by_patient == {"patient-0": odd}


def test_a_patient_whose_rows_disagree_is_refused_by_name_and_never_by_text(tmp_path: Path) -> None:
    rows = sentinel_rows()
    rows[1]["note"] = f"1. {PATIENT_TEXT} a different note."
    message = refusal(tmp_path, rows)
    assert "patient patient-0" in message
    assert "differs between this patient's rows" in message


def test_a_note_that_differs_only_in_whitespace_still_disagrees(tmp_path: Path) -> None:
    rows = sentinel_rows()
    rows[1]["note"] = rows[0]["note"] + " "
    assert "patient patient-0" in refusal(tmp_path, rows)


@pytest.mark.parametrize(
    ("bad", "problem"), [(None, "is null"), ("", "is empty"), (5, "is not a string")]
)
def test_a_note_that_is_null_empty_or_not_a_string_is_refused(
    tmp_path: Path, bad: Any, problem: str
) -> None:
    rows = sentinel_rows()
    if isinstance(bad, int):
        for row in rows:  # a whole column of integers: a parquet column cannot mix types
            row["note"] = bad
        where = "patient patient-0"
    else:
        rows[2]["note"] = bad
        where = "patient patient-1"
    assert f"{where}, field `note`: {problem}" in refusal(tmp_path, rows)


@pytest.mark.parametrize(
    ("bad", "problem"), [(None, "is null"), ("", "is empty"), (5, "is not a string")]
)
def test_a_patient_id_that_is_null_empty_or_not_a_string_is_refused_by_position(
    tmp_path: Path, bad: Any, problem: str
) -> None:
    rows = sentinel_rows()
    if isinstance(bad, int):
        for row in rows:  # a whole column of integers: a parquet column cannot mix types
            row["patient_id"] = bad
        where = "row 0"
    else:
        rows[2]["patient_id"] = bad
        where = "row 2"
    assert f"{where}, field `patient_id`: {problem}" in refusal(tmp_path, rows)


# --- the real file (runs in CI) --------------------------------------------------------------


def test_the_real_label_file_has_53_notes() -> None:
    """Counts only: no note's text is asserted, printed or kept in a failure message."""
    inputs.require(notes.LABELS_ID)
    result = notes.load_notes(inputs.MANIFEST, inputs.RAW)
    assert len(result.by_patient) == 53
    assert all(patient.startswith("sigir-") for patient in result.by_patient)
    assert all(isinstance(note, str) and note for note in result.by_patient.values())
