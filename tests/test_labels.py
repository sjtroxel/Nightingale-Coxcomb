"""The label reader reads eight named columns, never a note, and refuses anything malformed by name.

Every case runs offline on a small parquet file written in ``tmp_path``. Its ``note`` and ``criterion_text``
columns hold a sentinel string, so each test can prove that text never reaches a record, a ``repr`` or an
error message. The real label file is read in ``test_known_answers.py``.

Mutation checks recorded in the Phase 1.5 IMPLEMENTATION doc §14a: reading without ``columns=`` fails
``test_read_table_is_asked_for_exactly_the_eight_columns`` and
``test_a_table_with_any_other_column_is_refused``; normalizing labels before checking them fails
``test_a_label_that_differs_only_in_case_or_spacing_is_refused``.
"""

from __future__ import annotations

import dataclasses
import hashlib
from pathlib import Path
from typing import Any

import pyarrow.parquet as pq
import pytest

from nightingale_coxcomb.instrument import labels
from nightingale_coxcomb.instrument.labels import (
    COLUMNS,
    Judgment,
    LabelFileError,
    Labels,
    parse_labels,
)
from nightingale_coxcomb.instrument.parser import LABELS
from tests.label_fixtures import SENTINEL, good_row, good_rows, parquet_bytes

EIGHT = (
    "annotation_id",
    "patient_id",
    "trial_id",
    "criterion_type",
    "expert_eligibility",
    "expert_sentences",
    "gpt4_eligibility",
    "gpt4_sentences",
)
NEVER_READ = (
    "note",
    "criterion_text",
    "trial_title",
    "gpt4_explanation",
    "explanation_correctness",
    "training",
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


def read(tmp_path: Path, rows: list[dict[str, Any]], **options: Any) -> Labels:
    return parse_labels(parquet_bytes(tmp_path / "labels.parquet", rows, **options))


def refusal(tmp_path: Path, rows: list[dict[str, Any]], **options: Any) -> str:
    with pytest.raises(LabelFileError) as caught:
        read(tmp_path, rows, **options)
    message = str(caught.value)
    assert SENTINEL not in message
    return message


# --- the columns -------------------------------------------------------------


def test_columns_are_exactly_the_eight_in_a_fixed_order() -> None:
    assert COLUMNS == EIGHT
    assert not set(COLUMNS) & set(NEVER_READ)


def test_read_table_is_asked_for_exactly_the_eight_columns(tmp_path: Path) -> None:
    body = parquet_bytes(tmp_path / "labels.parquet", good_rows())
    recorder = Recorder()
    parse_labels(body, read_table=recorder)
    assert recorder.calls == [{"columns": list(COLUMNS)}]
    assert recorder.column_names == [list(COLUMNS)]


def test_the_fixture_really_has_the_columns_that_must_not_be_read(tmp_path: Path) -> None:
    """Without this, a fixture that lacked ``note`` would make the sentinel tests pass on nothing."""
    body = parquet_bytes(tmp_path / "labels.parquet", good_rows())
    table = pq.read_table(tmp_path / "labels.parquet")
    assert set(NEVER_READ) <= set(table.column_names)
    assert SENTINEL.encode() in body


def test_the_sentinel_comes_back_nowhere(tmp_path: Path) -> None:
    result = read(tmp_path, good_rows())
    assert SENTINEL not in repr(result)
    assert SENTINEL not in repr(dataclasses.asdict(result))


def test_the_records_hold_no_field_outside_the_eight_columns() -> None:
    judgment_fields = {field.name for field in dataclasses.fields(Judgment)}
    assert judgment_fields == {
        "annotation_id",
        "patient_id",
        "trial_id",
        "kind",
        "consensus",
        "consensus_sentences",
    }
    assert {field.name for field in dataclasses.fields(Labels)} == {"judgments", "gpt4", "sha256"}


def test_a_table_with_any_other_column_is_refused(tmp_path: Path) -> None:
    """A reader that forgot ``columns=`` gets all fourteen back; the schema check stops it."""
    body = parquet_bytes(tmp_path / "labels.parquet", good_rows())

    def reads_everything(source: Any, **_: Any) -> Any:
        return pq.read_table(source)

    with pytest.raises(LabelFileError, match="not exactly the eight"):
        parse_labels(body, read_table=reads_everything)


def test_a_missing_column_is_refused(tmp_path: Path) -> None:
    assert "could not be read" in refusal(tmp_path, good_rows(), without=("gpt4_sentences",))


def test_bytes_that_are_not_parquet_are_refused() -> None:
    with pytest.raises(LabelFileError, match="could not be read"):
        parse_labels(b"not a parquet file")


def test_a_file_with_no_rows_is_refused(tmp_path: Path) -> None:
    parquet_bytes(tmp_path / "labels.parquet", good_rows()[:1])
    table = pq.read_table(tmp_path / "labels.parquet").slice(0, 0)
    pq.write_table(table, tmp_path / "empty.parquet")
    with pytest.raises(LabelFileError, match="no rows"):
        parse_labels((tmp_path / "empty.parquet").read_bytes())


# --- what comes back ---------------------------------------------------------


def test_a_good_file_comes_back_as_plain_records(tmp_path: Path) -> None:
    rows = good_rows(4)
    rows[0]["expert_sentences"] = "[3, 1, 2]"
    rows[1]["gpt4_eligibility"] = "not excluded"
    body = parquet_bytes(tmp_path / "labels.parquet", rows)
    result = parse_labels(body)
    assert result.sha256 == hashlib.sha256(body).hexdigest()
    assert [j.annotation_id for j in result.judgments] == [0, 1, 2, 3]
    first = result.judgments[0]
    assert first == Judgment(0, "patient-0", "NCT00000000", "inclusion", "included", (3, 1, 2))
    assert result.judgments[1].kind == "exclusion"
    assert result.judgments[1].consensus == "excluded"
    # GPT-4's answers come back apart, as ok predictions in the same order, with its own sentences.
    assert [p.annotation_id for p in result.gpt4] == [0, 1, 2, 3]
    assert all(p.outcome == "ok" for p in result.gpt4)
    assert result.gpt4[1].label == "not excluded"
    assert result.gpt4[0].sentences == (1,)
    assert type(first.annotation_id) is int
    assert all(type(n) is int for n in first.consensus_sentences)


def test_an_empty_sentence_list_is_a_real_answer(tmp_path: Path) -> None:
    rows = good_rows(2)
    rows[0]["expert_sentences"] = "[]"
    assert read(tmp_path, rows).judgments[0].consensus_sentences == ()


def test_every_label_in_every_kinds_four_is_accepted(tmp_path: Path) -> None:
    rows: list[dict[str, Any]] = []
    for kind in ("inclusion", "exclusion"):
        for label in sorted(LABELS[kind]):
            row = good_row(len(rows), kind)
            row["expert_eligibility"] = label
            row["gpt4_eligibility"] = label
            rows.append(row)
    result = read(tmp_path, rows)
    assert len(result.judgments) == 8


def test_load_labels_reads_the_verified_bytes(tmp_path: Path) -> None:
    """``load_labels`` goes through ``fetch.read_verified``: a file that does not match its manifest stops."""
    from nightingale_coxcomb import fetch

    raw = tmp_path / "raw"
    destination = raw / "hf-labels" / "data" / "train-00000-of-00001.parquet"
    destination.parent.mkdir(parents=True)
    body = parquet_bytes(destination, good_rows())
    manifest = tmp_path / "manifest.toml"
    manifest.write_text(
        (Path(fetch.MANIFEST).read_text(encoding="utf-8")).replace(
            "bytes = 176088", f"bytes = {len(body)}"
        ),
        encoding="utf-8",
    )
    with pytest.raises(fetch.CheckFailed):
        labels.load_labels(manifest, raw)  # the bytes are not the pinned file's


# --- the refusals --------------------------------------------------------------


def test_a_duplicate_id_is_refused_naming_it(tmp_path: Path) -> None:
    rows = good_rows(3)
    rows[2]["annotation_id"] = 1
    message = refusal(tmp_path, rows)
    assert "annotation_id 1" in message
    assert "`annotation_id`" in message


def test_an_id_that_is_not_an_integer_is_refused(tmp_path: Path) -> None:
    message = refusal(tmp_path, good_rows(2), annotation_ids_as="str")
    assert "`annotation_id`" in message
    assert "not an integer" in message


def test_a_null_id_is_refused_naming_its_row(tmp_path: Path) -> None:
    rows = good_rows(2)
    rows[1]["annotation_id"] = None
    message = refusal(tmp_path, rows)
    assert "row 1" in message
    assert "`annotation_id`" in message


@pytest.mark.parametrize("bad", ["Inclusion", "inclusion ", "included", "", "criterion"])
def test_a_bad_kind_is_refused(tmp_path: Path, bad: str) -> None:
    rows = good_rows(3)
    rows[1]["criterion_type"] = bad
    message = refusal(tmp_path, rows)
    assert "annotation_id 1" in message
    assert "`criterion_type`" in message


@pytest.mark.parametrize("column", ["expert_eligibility", "gpt4_eligibility"])
@pytest.mark.parametrize("bad", ["excluded", "not excluded", "yes", ""])
def test_a_label_outside_its_kinds_four_is_refused(tmp_path: Path, column: str, bad: str) -> None:
    """Row 0 is an inclusion rule, so an exclusion label is outside its four."""
    rows = good_rows(2)
    rows[0][column] = bad
    message = refusal(tmp_path, rows)
    assert "annotation_id 0" in message
    assert f"`{column}`" in message


@pytest.mark.parametrize("column", ["expert_eligibility", "gpt4_eligibility"])
@pytest.mark.parametrize("bad", ["Included", " included", "included ", "INCLUDED", "not  included"])
def test_a_label_that_differs_only_in_case_or_spacing_is_refused(
    tmp_path: Path, column: str, bad: str
) -> None:
    """An answer key is compared as it stands: the parser normalizes a model's reply, never the file's key."""
    rows = good_rows(2)
    rows[0][column] = bad
    message = refusal(tmp_path, rows)
    assert "annotation_id 0" in message
    assert f"`{column}`" in message


@pytest.mark.parametrize("column", ["expert_sentences", "gpt4_sentences"])
@pytest.mark.parametrize(
    ("bad", "problem"),
    [
        ("not json", "not valid JSON"),
        ("", "not valid JSON"),
        ("[1, 2", "not valid JSON"),
        ("[-1]", "non-negative"),
        ("[0, -3]", "non-negative"),
        ("[true]", "non-negative"),
        ("[false, 1]", "non-negative"),
        ("[1.0]", "non-negative"),
        ('["1"]', "non-negative"),
        ("[null]", "non-negative"),
        ("[[1]]", "non-negative"),
        ('{"a": 1}', "not a JSON list"),
        ("3", "not a JSON list"),
        ('"[1]"', "not a JSON list"),
        ("null", "not a JSON list"),
    ],
)
def test_a_bad_sentence_column_is_refused(
    tmp_path: Path, column: str, bad: str, problem: str
) -> None:
    rows = good_rows(2)
    rows[1][column] = bad
    message = refusal(tmp_path, rows)
    assert "annotation_id 1" in message
    assert f"`{column}`" in message
    assert problem in message


@pytest.mark.parametrize("column", EIGHT[1:])
def test_a_null_in_any_column_is_refused(tmp_path: Path, column: str) -> None:
    rows = good_rows(3)
    rows[2][column] = None
    message = refusal(tmp_path, rows)
    assert "annotation_id 2" in message
    assert f"`{column}`" in message
    assert "null" in message


@pytest.mark.parametrize("column", ["patient_id", "trial_id"])
def test_an_empty_patient_or_trial_is_refused(tmp_path: Path, column: str) -> None:
    rows = good_rows(2)
    rows[0][column] = ""
    message = refusal(tmp_path, rows)
    assert "annotation_id 0" in message
    assert f"`{column}`" in message


def test_one_bad_row_stops_the_whole_read(tmp_path: Path) -> None:
    rows = good_rows(5)
    rows[4]["gpt4_sentences"] = "oops"
    with pytest.raises(LabelFileError):
        read(tmp_path, rows)
