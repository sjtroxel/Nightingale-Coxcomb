"""The label reader: NIH's physician-labeled judgments, eight named columns, and never a patient note.

**What it is for.** The label file (``hf-criterion-labels``, one parquet file) holds, per judgment, the
physicians' consensus, GPT-4's answer and both sides' evidence sentences. It also holds the patients'
notes and the criterion texts: the SIGIR test patients' records. The scoring path needs none of those, so
this reader asks pyarrow for exactly the eight columns in ``COLUMNS``
(``read_table(..., columns=list(COLUMNS))``), and parquet, which stores each column apart, decodes only
those. ``note``, ``criterion_text``, ``trial_title``, ``gpt4_explanation``, ``explanation_correctness``
and ``training`` are never read, so they cannot reach a record, a log line or an error message (Phase 1.5
IMPLEMENTATION doc §4.1; ``planning/05`` §2).

**What it returns.** Plain frozen Python records, never a pyarrow object: one ``Judgment`` per row (the
answer key) and, separately, one ``Prediction`` per row holding GPT-4's answer (outcome ``ok``), so GPT-4 is
never part of the answer key's type. Both come back in one ``Labels`` value, in the file's row order.

**Every check fails closed.** The first malformed row stops the whole read with a ``LabelFileError`` that
names the row's ``annotation_id`` and the field, never a value from a text column. Nothing is normalized
(an answer key compared after tidying is not the answer key), skipped or defaulted.

**The typed edge.** pyarrow ships no type information (``pyproject.toml``'s mypy override), and this is the
one module that imports it. Values leave as ``int``, ``str`` and ``tuple[int, ...]``, each checked on the way
out, so no ``Any`` escapes.

**Phase 2.5's lock freezes this file**, as part of ``instrument/``. The reader's behaviour also depends on the
pinned pyarrow version (``uv.lock``), which the lock records beside this folder's hashes.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pyarrow
import pyarrow.parquet as pq

from nightingale_coxcomb import fetch
from nightingale_coxcomb.instrument.parser import LABELS
from nightingale_coxcomb.instrument.predictions import Prediction, is_sentence_ids
from nightingale_coxcomb.instrument.request_builder import KINDS, Kind

LABELS_ID = "hf-criterion-labels"

# The only columns ever read, in a fixed order. One constant: a test pins it, and the reader refuses a table
# whose names are anything else.
COLUMNS: tuple[str, ...] = (
    "annotation_id",
    "patient_id",
    "trial_id",
    "criterion_type",
    "expert_eligibility",
    "expert_sentences",
    "gpt4_eligibility",
    "gpt4_sentences",
)

# pq.read_table, or a stand-in: a test passes a recording wrapper to see exactly what is asked for.
ReadTable = Callable[..., Any]


class LabelFileError(Exception):
    """The label file is not what the reader expects. Names a row's ID and field, never a text value."""


@dataclass(frozen=True)
class Judgment:
    """One labeled judgment: one rule against one patient, with the physicians' consensus."""

    annotation_id: int
    patient_id: str
    trial_id: str
    kind: Kind
    consensus: str
    consensus_sentences: tuple[int, ...]


@dataclass(frozen=True)
class Labels:
    """Everything the scoring path reads from the label file, and the hash of the bytes it came from.

    ``judgments`` is the answer key; ``gpt4`` is NIH's saved GPT-4 answers as predictions, one per judgment,
    in the same order. ``sha256`` is the hash of the bytes that were parsed.
    """

    judgments: tuple[Judgment, ...]
    gpt4: tuple[Prediction, ...]
    sha256: str


# --- the typed edge ----------------------------------------------------------


def _read_columns(body: bytes, read_table: ReadTable) -> dict[str, list[object]]:
    """The eight columns as plain Python lists, keyed by name. The only place a pyarrow object exists."""
    try:
        table = read_table(pyarrow.BufferReader(body), columns=list(COLUMNS))
        names = [str(name) for name in table.column_names]
        if sorted(names) != sorted(COLUMNS):
            raise LabelFileError(
                f"the table's columns are not exactly the eight expected: found {sorted(names)}"
            )
        data = table.to_pydict()
        columns = {name: list(data[name]) for name in COLUMNS}
    except (pyarrow.ArrowException, KeyError, ValueError, OSError) as error:
        # Column names and file structure only; pyarrow's messages never carry a cell's value.
        raise LabelFileError(
            f"the label file could not be read for its eight columns ({type(error).__name__})"
        ) from error
    lengths = {len(values) for values in columns.values()}
    if len(lengths) != 1:
        raise LabelFileError("the label file's columns differ in length")
    if lengths == {0}:
        raise LabelFileError("the label file holds no rows")
    return columns


# --- the checks --------------------------------------------------------------


def _fail(where: str, field: str, problem: str) -> LabelFileError:
    return LabelFileError(f"{where}, field `{field}`: {problem}")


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


def _sentence_ids(value: object, where: str, field: str) -> tuple[int, ...]:
    """A JSON list of non-negative integers, as the file stores it (a ``bool`` is not an integer)."""
    text = _text(value, where, field)
    try:
        decoded = json.loads(text)
    except (ValueError, RecursionError) as error:
        raise _fail(where, field, "is not valid JSON") from error
    if not isinstance(decoded, list):
        raise _fail(where, field, "is not a JSON list")
    if not is_sentence_ids(decoded):
        raise _fail(where, field, "is not a list of non-negative integers")
    return tuple(decoded)


def _label(value: object, kind: Kind, where: str, field: str) -> str:
    """The label as stored, compared exactly against the kind's four: no case folding, no trimming."""
    label = _text(value, where, field)
    if label not in LABELS[kind]:
        raise _fail(where, field, f"is not one of the four labels of an {kind} rule")
    return label


def _read_rows(
    columns: Mapping[str, list[object]],
) -> tuple[tuple[Judgment, ...], tuple[Prediction, ...]]:
    judgments: list[Judgment] = []
    predictions: list[Prediction] = []
    seen: set[int] = set()
    for row in range(len(columns[COLUMNS[0]])):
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
        consensus = _label(columns["expert_eligibility"][row], kind, where, "expert_eligibility")
        consensus_ids = _sentence_ids(columns["expert_sentences"][row], where, "expert_sentences")
        gpt4_label = _label(columns["gpt4_eligibility"][row], kind, where, "gpt4_eligibility")
        gpt4_ids = _sentence_ids(columns["gpt4_sentences"][row], where, "gpt4_sentences")

        judgments.append(Judgment(raw_id, patient, trial, kind, consensus, consensus_ids))
        predictions.append(Prediction(raw_id, "ok", gpt4_label, gpt4_ids))
    return tuple(judgments), tuple(predictions)


# --- the reader --------------------------------------------------------------


def parse_labels(body: bytes, read_table: ReadTable = pq.read_table) -> Labels:
    """The judgments and GPT-4's answers in these parquet bytes; LabelFileError on the first problem."""
    columns = _read_columns(body, read_table)
    judgments, predictions = _read_rows(columns)
    return Labels(judgments, predictions, hashlib.sha256(body).hexdigest())


def load_labels(
    manifest: Path = fetch.MANIFEST,
    raw: Path = fetch.RAW,
    read_table: ReadTable = pq.read_table,
) -> Labels:
    """The pinned label file, read once, checked against the manifest, then parsed from those same bytes."""
    body, _ = fetch.read_verified(LABELS_ID, manifest, raw)
    return parse_labels(body, read_table)
