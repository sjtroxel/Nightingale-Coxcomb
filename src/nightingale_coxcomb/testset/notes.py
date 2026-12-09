"""The notes reader: the label file's patient notes, two named columns, and never an answer.

**What it is for.** The label file (``hf-criterion-labels``, one parquet file) holds, per judgment, the
patient's note (the SIGIR test patients' records) beside the physicians' and GPT-4's answers. The test set
builder needs the notes and nothing else of the answer side, so this reader asks pyarrow for exactly the two
columns in ``COLUMNS`` (``read_table(..., columns=list(COLUMNS))``), and parquet, which stores each column
apart, decodes only those. No answer column is ever read, so none can reach a record, a log line or an error
message (Phase 2 IMPLEMENTATION doc §5.3; Phase 1.5 scope amendment item 2; ``planning/05`` §2).

**What it returns.** One note per patient, as ``{patient_id: note}``, with the hash of the bytes it came from.
Every row of the file repeats its patient's note, so the reader **refuses a patient whose rows disagree**
(none do today, measured 2026-12-09), naming the patient and never the text.

**Every check fails closed**, as ``instrument/labels.py``'s do: the first malformed row stops the read with a
``NotesFileError`` naming a row's position or a patient's ID, and a field, never a value. A note is never
normalized, trimmed or defaulted. This is one of the three modules that may import pyarrow
(``tests/test_architecture.py``); the values leave as ``str``, each checked on the way out.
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

LABELS_ID = "hf-criterion-labels"

# The only columns ever read, in a fixed order. One constant: a test pins it, and the reader refuses a table
# whose names are anything else.
COLUMNS: tuple[str, ...] = ("patient_id", "note")

# pq.read_table, or a stand-in: a test passes a recording wrapper to see exactly what is asked for.
ReadTable = Callable[..., Any]


class NotesFileError(Exception):
    """The label file's notes are not what the reader expects. Names a row or patient, never text."""


@dataclass(frozen=True)
class Notes:
    """One note per patient, and the hash of the bytes they were read from. Read only by convention."""

    by_patient: Mapping[str, str]
    sha256: str


def _read_columns(body: bytes, read_table: ReadTable) -> dict[str, list[object]]:
    """The two columns as plain Python lists, keyed by name. The only place a pyarrow object exists."""
    try:
        table = read_table(pyarrow.BufferReader(body), columns=list(COLUMNS))
        names = [str(name) for name in table.column_names]
        if sorted(names) != sorted(COLUMNS):
            raise NotesFileError(
                f"the table's columns are not exactly the two expected: found {sorted(names)}"
            )
        data = table.to_pydict()
        columns = {name: list(data[name]) for name in COLUMNS}
    except (pyarrow.ArrowException, KeyError, ValueError, OSError) as error:
        # Column names and file structure only; pyarrow's messages never carry a cell's value.
        raise NotesFileError(
            f"the label file could not be read for its two columns ({type(error).__name__})"
        ) from error
    lengths = {len(values) for values in columns.values()}
    if len(lengths) != 1:
        raise NotesFileError("the label file's columns differ in length")
    if lengths == {0}:
        raise NotesFileError("the label file holds no rows")
    return columns


def _fail(where: str, field: str, problem: str) -> NotesFileError:
    return NotesFileError(f"{where}, field `{field}`: {problem}")


def _nonempty(value: object, where: str, field: str) -> str:
    if value is None:
        raise _fail(where, field, "is null")
    if not isinstance(value, str):
        raise _fail(where, field, "is not a string")
    if not value:
        raise _fail(where, field, "is empty")
    return value


def _read_notes(columns: Mapping[str, list[object]]) -> dict[str, str]:
    notes: dict[str, str] = {}
    for row in range(len(columns["patient_id"])):
        patient = _nonempty(columns["patient_id"][row], f"row {row}", "patient_id")
        note = _nonempty(columns["note"][row], f"patient {patient}", "note")
        if patient in notes and notes[patient] != note:
            raise _fail(f"patient {patient}", "note", "differs between this patient's rows")
        notes[patient] = note
    return notes


def parse_notes(body: bytes, read_table: ReadTable = pq.read_table) -> Notes:
    """The notes in these parquet bytes; NotesFileError on the first problem."""
    notes = _read_notes(_read_columns(body, read_table))
    return Notes(notes, hashlib.sha256(body).hexdigest())


def load_notes(
    manifest: Path = fetch.MANIFEST,
    raw: Path = fetch.RAW,
    read_table: ReadTable = pq.read_table,
) -> Notes:
    """The pinned label file, read once, checked against the manifest, then parsed from those same bytes."""
    body, _ = fetch.read_verified(LABELS_ID, manifest, raw)
    return parse_notes(body, read_table)
