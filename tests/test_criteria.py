"""The criteria reader asks for five named columns, never an answer, and refuses anything malformed by name.

Mirrors ``tests/test_labels.py`` (Phase 2 IMPLEMENTATION doc §5.3). Every offline case runs on a small parquet
file in ``tmp_path`` whose answer columns and ``note`` column hold a sentinel string, so each test can prove
that text never reaches a record, a ``repr`` or an error message. The real label file is read at the end
(it runs in CI: the label file is one of the inputs CI fetches).
"""

from __future__ import annotations

import dataclasses
import hashlib
from pathlib import Path
from typing import Any

import pyarrow.parquet as pq
import pytest

from nightingale_coxcomb.testset import criteria
from nightingale_coxcomb.testset.criteria import (
    COLUMNS,
    Criteria,
    CriteriaFileError,
    Criterion,
    parse_criteria,
)
from tests import inputs
from tests.label_fixtures import SENTINEL, parquet_bytes
from tests.testset_fixtures import (
    ANSWER_COLUMNS,
    CRITERION_TEXT,
    PATIENT_TEXT,
    fixture_row,
    fixture_rows,
)

FIVE = ("annotation_id", "patient_id", "trial_id", "criterion_type", "criterion_text")
NEVER_READ = (*ANSWER_COLUMNS, "note", "trial_title", "training")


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


def read(tmp_path: Path, rows: list[dict[str, Any]], **options: Any) -> Criteria:
    return parse_criteria(parquet_bytes(tmp_path / "labels.parquet", rows, **options))


def refusal(tmp_path: Path, rows: list[dict[str, Any]], **options: Any) -> str:
    with pytest.raises(CriteriaFileError) as caught:
        read(tmp_path, rows, **options)
    message = str(caught.value)
    for text in (SENTINEL, PATIENT_TEXT, CRITERION_TEXT):
        assert text not in message
    return message


# --- the columns -------------------------------------------------------------


def test_columns_are_exactly_the_five_in_a_fixed_order() -> None:
    assert COLUMNS == FIVE
    assert not set(COLUMNS) & set(NEVER_READ)


def test_read_table_is_asked_for_exactly_the_five_columns(tmp_path: Path) -> None:
    body = parquet_bytes(tmp_path / "labels.parquet", fixture_rows())
    recorder = Recorder()
    parse_criteria(body, read_table=recorder)
    assert recorder.calls == [{"columns": list(COLUMNS)}]
    assert recorder.column_names == [list(COLUMNS)]


def test_the_fixture_really_has_the_columns_that_must_not_be_read(tmp_path: Path) -> None:
    """Without this, a fixture that lacked them would make the sentinel tests pass on nothing."""
    body = parquet_bytes(tmp_path / "labels.parquet", fixture_rows())
    table = pq.read_table(tmp_path / "labels.parquet")
    assert set(NEVER_READ) <= set(table.column_names)
    assert SENTINEL.encode() in body
    assert PATIENT_TEXT.encode() in body


def test_the_sentinel_and_the_note_come_back_nowhere(tmp_path: Path) -> None:
    result = read(tmp_path, fixture_rows())
    assert SENTINEL not in repr(result)
    assert SENTINEL not in repr(dataclasses.asdict(result))
    assert PATIENT_TEXT not in repr(result)
    assert PATIENT_TEXT not in repr(dataclasses.asdict(result))


def test_the_records_hold_no_field_outside_the_five_columns() -> None:
    assert {field.name for field in dataclasses.fields(Criterion)} == {
        "annotation_id",
        "patient_id",
        "trial_id",
        "kind",
        "text",
    }
    assert {field.name for field in dataclasses.fields(Criteria)} == {"rows", "sha256"}


def test_a_table_with_any_other_column_is_refused(tmp_path: Path) -> None:
    """A reader that forgot ``columns=`` gets all fourteen back; the schema check stops it."""
    body = parquet_bytes(tmp_path / "labels.parquet", fixture_rows())

    def reads_everything(source: Any, **_: Any) -> Any:
        return pq.read_table(source)

    with pytest.raises(CriteriaFileError, match="not exactly the five"):
        parse_criteria(body, read_table=reads_everything)


def test_a_missing_column_is_refused(tmp_path: Path) -> None:
    assert "could not be read" in refusal(tmp_path, fixture_rows(), without=("criterion_text",))


def test_bytes_that_are_not_parquet_are_refused() -> None:
    with pytest.raises(CriteriaFileError, match="could not be read"):
        parse_criteria(b"not a parquet file")


def test_a_file_with_no_rows_is_refused(tmp_path: Path) -> None:
    parquet_bytes(tmp_path / "labels.parquet", fixture_rows()[:1])
    pq.write_table(
        pq.read_table(tmp_path / "labels.parquet").slice(0, 0), tmp_path / "empty.parquet"
    )
    with pytest.raises(CriteriaFileError, match="no rows"):
        parse_criteria((tmp_path / "empty.parquet").read_bytes())


# --- the records -------------------------------------------------------------


def test_every_row_comes_back_in_file_order_with_its_text(tmp_path: Path) -> None:
    result = read(tmp_path, fixture_rows())
    assert [row.annotation_id for row in result.rows] == [10, 11, 12, 13]
    assert [(row.patient_id, row.trial_id, row.kind) for row in result.rows] == [
        ("patient-0", "NCT00000001", "inclusion"),
        ("patient-0", "NCT00000001", "exclusion"),
        ("patient-1", "NCT00000002", "inclusion"),
        ("patient-2", "NCT00000003", "exclusion"),
    ]
    assert [row.text for row in result.rows] == [
        f"{CRITERION_TEXT} for rule {n}" for n in (10, 11, 12, 13)
    ]


def test_the_hash_is_the_hash_of_the_bytes_that_were_parsed(tmp_path: Path) -> None:
    body = parquet_bytes(tmp_path / "labels.parquet", fixture_rows())
    assert parse_criteria(body).sha256 == hashlib.sha256(body).hexdigest()


def test_the_pairs_are_distinct_and_sorted(tmp_path: Path) -> None:
    rows = [
        fixture_row(1, "patient-1", "NCT00000002"),
        fixture_row(2, "patient-0", "NCT00000003", "exclusion"),
        fixture_row(3, "patient-0", "NCT00000003", "inclusion"),
        fixture_row(4, "patient-0", "NCT00000001"),
        fixture_row(5, "patient-1", "NCT00000002", "exclusion"),
    ]
    assert read(tmp_path, rows).pairs() == (
        ("patient-0", "NCT00000001"),
        ("patient-0", "NCT00000003"),
        ("patient-1", "NCT00000002"),
    )


def test_a_null_text_comes_back_as_none_and_is_never_defaulted(tmp_path: Path) -> None:
    """*Added 2026-12-09:* the real file's row 883 has a null text (no row has an empty string)."""
    rows = [fixture_row(1), fixture_row(2, criterion_text=None), fixture_row(3, criterion_text="")]
    result = read(tmp_path, rows)
    assert [row.text for row in result.rows] == [f"{CRITERION_TEXT} for rule 1", None, ""]


def test_a_text_is_returned_exactly_as_stored(tmp_path: Path) -> None:
    odd = "  Spaces,\ttabs and\nnewlines é — kept  "
    result = read(tmp_path, [fixture_row(1, criterion_text=odd)])
    assert result.rows[0].text == odd


# --- the refusals ------------------------------------------------------------


def test_a_text_that_is_not_a_string_is_refused_by_row_and_field(tmp_path: Path) -> None:
    rows = fixture_rows()
    for row in rows:  # a whole column of integers: a parquet column cannot mix types
        row["criterion_text"] = 7
    message = refusal(tmp_path, rows)
    assert "annotation_id 10, field `criterion_text`: is not a string" in message


@pytest.mark.parametrize(
    "bad", ["Inclusion", " inclusion", "inclusion ", "include", "", "exclusions"]
)
def test_a_kind_that_is_not_exactly_inclusion_or_exclusion_is_refused(
    tmp_path: Path, bad: str
) -> None:
    rows = fixture_rows()
    rows[1]["criterion_type"] = bad
    message = refusal(tmp_path, rows)
    assert "annotation_id 11" in message
    assert "criterion_type" in message


@pytest.mark.parametrize("field", ["patient_id", "trial_id"])
@pytest.mark.parametrize(
    ("bad", "problem"), [(None, "is null"), ("", "is empty"), (5, "is not a string")]
)
def test_an_id_that_is_null_empty_or_not_a_string_is_refused(
    tmp_path: Path, field: str, bad: Any, problem: str
) -> None:
    rows = fixture_rows()
    if isinstance(bad, int):
        for row in rows:  # a whole column of integers: a parquet column cannot mix types
            row[field] = bad
        first = "annotation_id 10"
    else:
        rows[3][field] = bad
        first = "annotation_id 13"
    message = refusal(tmp_path, rows)
    assert f"{first}, field `{field}`: {problem}" in message


def test_an_annotation_id_that_is_null_is_refused_by_position(tmp_path: Path) -> None:
    rows = fixture_rows()
    rows[2]["annotation_id"] = None
    assert "row 2, field `annotation_id`: is null" in refusal(tmp_path, rows)


def test_an_annotation_id_that_is_not_an_integer_is_refused(tmp_path: Path) -> None:
    assert "is not an integer" in refusal(tmp_path, fixture_rows(), annotation_ids_as="str")


def test_a_repeated_annotation_id_is_refused(tmp_path: Path) -> None:
    rows = fixture_rows()
    rows[3]["annotation_id"] = 10
    assert "annotation_id 10, field `annotation_id`: is not unique" in refusal(tmp_path, rows)


def test_no_refusal_quotes_a_text_even_when_the_bad_row_holds_one(tmp_path: Path) -> None:
    rows = fixture_rows()
    rows[0]["criterion_type"] = f"{CRITERION_TEXT} {SENTINEL} {PATIENT_TEXT}"
    refusal(tmp_path, rows)  # `refusal` asserts none of the three is in the message


# --- the real file (runs in CI: the label file is one of the inputs it fetches) ------------------


def test_the_real_label_file_has_1015_criterion_rows_and_105_pairs() -> None:
    inputs.require(criteria.LABELS_ID)
    result = criteria.load_criteria(inputs.MANIFEST, inputs.RAW)
    assert len(result.rows) == 1015
    assert len(result.pairs()) == 105
    assert len({row.patient_id for row in result.rows}) == 53
    assert {row.kind for row in result.rows} == {"inclusion", "exclusion"}
    assert result.pairs() == tuple(sorted(result.pairs()))


def test_in_the_real_file_exactly_one_rule_has_no_text_and_it_is_883() -> None:
    """Measured 2026-12-09 (the prompt and the IMPLEMENTATION doc said ``empty``; the file says null). This
    prints only IDs and counts: never a criterion's text."""
    inputs.require(criteria.LABELS_ID)
    result = criteria.load_criteria(inputs.MANIFEST, inputs.RAW)
    assert [row.annotation_id for row in result.rows if row.text is None] == [883]
    assert [row.annotation_id for row in result.rows if row.text == ""] == []
