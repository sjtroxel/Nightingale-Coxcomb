"""The criteria reader: the label file's criterion texts, five named columns, and never an answer.

**What it is for.** The label file (``hf-criterion-labels``, one parquet file) holds, per judgment, the text
of the criterion the physicians judged, beside their answers and GPT-4's. The alignment (Phase 2
IMPLEMENTATION doc §7) and the extract need which pair each row belongs to and the criterion's text, never
an answer, so this reader asks pyarrow for exactly the five columns in ``COLUMNS``
(``read_table(..., columns=list(COLUMNS))``), and parquet, which stores each column apart, decodes only
those. No answer column is ever read, so none can reach a record, a log line or an error message
(§5.3; Phase 1.5 scope amendment item 2; ``planning/05`` §2).

**What it returns.** One frozen ``Criterion`` per row, in the file's row order, in one ``Criteria`` value with
the hash of the bytes it came from; ``Criteria.pairs()`` gives the distinct (patient, trial) pairs, sorted.
A criterion's text may be **null**: one row's is (annotation 883, which the exclusion list already names;
measured 2026-12-09, no row's text is an empty string). It comes back as ``None``, not as ``""``: nothing is
defaulted, and a consumer must say what it does with a rule that has no text. Every other field is checked
non-null.

**Every check fails closed**, as ``instrument/labels.py``'s do: the first malformed row stops the read with a
``CriteriaFileError`` naming the row's ``annotation_id`` (or its position, when that is what is wrong) and the
field, never a value. Nothing is normalized, trimmed or defaulted. This is one of the three modules that may
import pyarrow (``tests/test_architecture.py``); values leave as ``int`` and ``str``, each checked.
"""

from __future__ import annotations

import hashlib
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pyarrow
import pyarrow.parquet as pq

from nightingale_coxcomb import fetch
from nightingale_coxcomb.instrument.request_builder import KINDS, Kind

LABELS_ID = "hf-criterion-labels"

# The only columns ever read, in a fixed order. One constant: a test pins it, and the reader refuses a table
# whose names are anything else.
COLUMNS: tuple[str, ...] = (
    "annotation_id",
    "patient_id",
    "trial_id",
    "criterion_type",
    "criterion_text",
)

# pq.read_table, or a stand-in: a test passes a recording wrapper to see exactly what is asked for.
ReadTable = Callable[..., Any]


class CriteriaFileError(Exception):
    """The label file's criteria are not what the reader expects. Names a row and field, never a text."""


@dataclass(frozen=True)
class Criterion:
    """One row: the rule the physicians judged, as the label file words it."""

    annotation_id: int
    patient_id: str
    trial_id: str
    kind: Kind
    # None where the file's text is null (annotation 883 today); never defaulted to an empty string.
    text: str | None


@dataclass(frozen=True)
class Criteria:
    """Every row's criterion, in the file's order, and the hash of the bytes they were read from."""

    rows: tuple[Criterion, ...]
    sha256: str

    def pairs(self) -> tuple[tuple[str, str], ...]:
        """The distinct (patient ID, trial ID) pairs the rows name, sorted."""
        return tuple(sorted({(row.patient_id, row.trial_id) for row in self.rows}))


def _read_columns(body: bytes, read_table: ReadTable) -> dict[str, list[object]]:
    """The five columns as plain Python lists, keyed by name. The only place a pyarrow object exists."""
    try:
        table = read_table(pyarrow.BufferReader(body), columns=list(COLUMNS))
        names = [str(name) for name in table.column_names]
        if sorted(names) != sorted(COLUMNS):
            raise CriteriaFileError(
                f"the table's columns are not exactly the five expected: found {sorted(names)}"
            )
        data = table.to_pydict()
        columns = {name: list(data[name]) for name in COLUMNS}
    except (pyarrow.ArrowException, KeyError, ValueError, OSError) as error:
        # Column names and file structure only; pyarrow's messages never carry a cell's value.
        raise CriteriaFileError(
            f"the label file could not be read for its five columns ({type(error).__name__})"
        ) from error
    lengths = {len(values) for values in columns.values()}
    if len(lengths) != 1:
        raise CriteriaFileError("the label file's columns differ in length")
    if lengths == {0}:
        raise CriteriaFileError("the label file holds no rows")
    return columns


def _fail(where: str, field: str, problem: str) -> CriteriaFileError:
    return CriteriaFileError(f"{where}, field `{field}`: {problem}")


def _text(value: object, where: str, field: str) -> str:
    if value is None:
        raise _fail(where, field, "is null")
    if not isinstance(value, str):
        raise _fail(where, field, "is not a string")
    return value


def _nonempty(value: object, where: str, field: str) -> str:
    text = _text(value, where, field)
    if not text:
        raise _fail(where, field, "is empty")
    return text


def _read_rows(columns: Mapping[str, list[object]]) -> tuple[Criterion, ...]:
    rows: list[Criterion] = []
    seen: set[int] = set()
    for row in range(len(columns["annotation_id"])):
        raw_id = columns["annotation_id"][row]
        if raw_id is None:
            raise _fail(f"row {row}", "annotation_id", "is null")
        if type(raw_id) is not int:
            raise _fail(f"row {row}", "annotation_id", "is not an integer")
        if raw_id in seen:
            raise _fail(f"annotation_id {raw_id}", "annotation_id", "is not unique")
        seen.add(raw_id)
        where = f"annotation_id {raw_id}"

        patient = _nonempty(columns["patient_id"][row], where, "patient_id")
        trial = _nonempty(columns["trial_id"][row], where, "trial_id")
        kind_text = _text(columns["criterion_type"][row], where, "criterion_type")
        kind = next((candidate for candidate in KINDS if candidate == kind_text), None)
        if kind is None:
            raise _fail(where, "criterion_type", "is not `inclusion` or `exclusion`")
        raw_text = columns["criterion_text"][row]
        text = None if raw_text is None else _text(raw_text, where, "criterion_text")
        rows.append(Criterion(raw_id, patient, trial, kind, text))
    return tuple(rows)


def parse_criteria(body: bytes, read_table: ReadTable = pq.read_table) -> Criteria:
    """The criteria in these parquet bytes; CriteriaFileError on the first problem."""
    rows = _read_rows(_read_columns(body, read_table))
    return Criteria(rows, hashlib.sha256(body).hexdigest())


def load_criteria(
    manifest: Path = fetch.MANIFEST,
    raw: Path = fetch.RAW,
    read_table: ReadTable = pq.read_table,
) -> Criteria:
    """The pinned label file, read once, checked against the manifest, then parsed from those same bytes."""
    body, _ = fetch.read_verified(LABELS_ID, manifest, raw)
    return parse_criteria(body, read_table)
