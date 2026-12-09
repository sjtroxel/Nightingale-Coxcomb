"""Shared builders for the label reader, exclusion, prediction and scorer tests.

Nothing here reads a patient note. The parquet fixtures carry a *sentinel* string in the ``note`` and
``criterion_text`` columns, so a test can prove the reader never lets those columns reach a record or an
error. The made-up label set (three patients) needs no input file, so the scorer's logic is tested where the
real label file is absent too.
"""

from __future__ import annotations

import functools
from pathlib import Path
from typing import Any, Literal

import pyarrow as pa
import pyarrow.parquet as pq

from nightingale_coxcomb.instrument import labels
from nightingale_coxcomb.instrument.labels import Judgment, Labels
from nightingale_coxcomb.instrument.predictions import Prediction
from nightingale_coxcomb.instrument.request_builder import Kind
from tests import inputs

# A subtype of both the parser's outcomes and the scorer's verdicts, so each failure kind is both.
Failure = Literal["unparseable", "missing", "invalid label", "cut off", "refused", "no reply"]
FAILURES: tuple[Failure, ...] = (
    "unparseable",
    "missing",
    "invalid label",
    "cut off",
    "refused",
    "no reply",
)

SENTINEL = "SENTINEL-NOT-A-REAL-NOTE-7731"

EXCLUSIONS_V1 = inputs.ROOT / "benchmark" / "exclusions" / "exclusions-v1.toml"
EXCLUSIONS_V2 = inputs.ROOT / "benchmark" / "exclusions" / "exclusions-v2.toml"

# --- the real file -------------------------------------------------------------


@functools.cache
def real_labels() -> Labels:
    """The pinned label file, read through the reader (fails, never skips, if it is missing; see inputs)."""
    inputs.require(labels.LABELS_ID)
    return labels.load_labels(inputs.MANIFEST, inputs.RAW)


# --- the made-up label set -------------------------------------------------------

INCLUSION_LABELS = ("included", "not included", "not enough information", "not applicable")
EXCLUSION_LABELS = ("excluded", "not excluded", "not enough information", "not applicable")

# (patient, [(kind, consensus), ...]). Counted by hand: 9 inclusion rules and 9 exclusion rules, N = 18.
# "not enough information" on inclusion: 1 + 2 + 1 = 4; "not excluded" on exclusion: 2 + 1 + 2 = 5; so the
# constant-per-type script is right on exactly 9.
MADE_UP_SPEC: tuple[tuple[str, tuple[tuple[Kind, str], ...]], ...] = (
    (
        "p1",
        (
            ("inclusion", "included"),
            ("inclusion", "not enough information"),
            ("inclusion", "not included"),
            ("exclusion", "not excluded"),
            ("exclusion", "not excluded"),
            ("exclusion", "excluded"),
        ),
    ),
    (
        "p2",
        (
            ("inclusion", "not enough information"),
            ("inclusion", "not enough information"),
            ("exclusion", "not excluded"),
            ("exclusion", "not enough information"),
            ("exclusion", "not applicable"),
            ("exclusion", "excluded"),
        ),
    ),
    (
        "p3",
        (
            ("inclusion", "included"),
            ("inclusion", "not applicable"),
            ("inclusion", "not enough information"),
            ("inclusion", "included"),
            ("exclusion", "not excluded"),
            ("exclusion", "not excluded"),
        ),
    ),
)
MADE_UP_N = 18
MADE_UP_FLOOR = 9
# GPT-4's made-up answers differ from the consensus on exactly these four judgments.
MADE_UP_GPT4_WRONG = frozenset({1, 5, 10, 16})
MADE_UP_GPT4_CORRECT = MADE_UP_N - len(MADE_UP_GPT4_WRONG)


def made_up_judgments() -> tuple[Judgment, ...]:
    """Three patients, 18 judgments, annotation IDs 0 to 17."""
    judgments: list[Judgment] = []
    for patient, rules in MADE_UP_SPEC:
        for number, (kind, consensus) in enumerate(rules):
            annotation_id = len(judgments)
            judgments.append(
                Judgment(annotation_id, patient, f"NCT{number:08d}", kind, consensus, (number,))
            )
    return tuple(judgments)


def other_label(judgment: Judgment) -> str:
    """A label of the judgment's own kind that is not its consensus."""
    options = INCLUSION_LABELS if judgment.kind == "inclusion" else EXCLUSION_LABELS
    return next(label for label in options if label != judgment.consensus)


def ok_predictions(
    judgments: tuple[Judgment, ...], wrong: frozenset[int] = frozenset()
) -> list[Prediction]:
    """``ok`` predictions that copy the consensus, except on the IDs in ``wrong``, which get another label."""
    return [
        Prediction(
            j.annotation_id, "ok", other_label(j) if j.annotation_id in wrong else j.consensus, None
        )
        for j in judgments
    ]


def made_up_gpt4(judgments: tuple[Judgment, ...]) -> list[Prediction]:
    return ok_predictions(judgments, MADE_UP_GPT4_WRONG)


def floor_predictions(judgments: tuple[Judgment, ...]) -> list[Prediction]:
    """The constant-per-type script: "not enough information" on every inclusion rule, "not excluded" on every
    exclusion rule (``planning/07`` §1)."""
    return [
        Prediction(
            j.annotation_id,
            "ok",
            "not enough information" if j.kind == "inclusion" else "not excluded",
            None,
        )
        for j in judgments
    ]


# --- parquet fixtures ------------------------------------------------------------


def good_row(annotation_id: int, kind: Kind = "inclusion") -> dict[str, Any]:
    """One well-formed row of the file, every text column holding the sentinel where a real one holds text."""
    consensus = "included" if kind == "inclusion" else "excluded"
    return {
        "annotation_id": annotation_id,
        "patient_id": f"patient-{annotation_id % 2}",
        "trial_id": f"NCT{annotation_id:08d}",
        "criterion_type": kind,
        "expert_eligibility": consensus,
        "expert_sentences": "[0, 1]",
        "gpt4_eligibility": consensus,
        "gpt4_sentences": "[1]",
        "note": f"{SENTINEL} note",
        "criterion_text": f"{SENTINEL} criterion",
        "trial_title": f"{SENTINEL} title",
        "gpt4_explanation": f"{SENTINEL} explanation",
        "explanation_correctness": f"{SENTINEL} correctness",
        "training": True,
    }


def good_rows(count: int = 4) -> list[dict[str, Any]]:
    return [good_row(i, "inclusion" if i % 2 == 0 else "exclusion") for i in range(count)]


def parquet_bytes(
    path: Path,
    rows: list[dict[str, Any]],
    without: tuple[str, ...] = (),
    annotation_ids_as: str = "int",
) -> bytes:
    """Write ``rows`` as a parquet file at ``path`` and return its bytes. ``without`` leaves columns out."""
    names = [name for name in rows[0] if name not in without]
    data: dict[str, Any] = {name: [row[name] for row in rows] for name in names}
    table = pa.table(data)
    if annotation_ids_as == "str":
        data["annotation_id"] = [str(value) for value in data["annotation_id"]]
        table = pa.table(data)
    pq.write_table(table, path)
    return path.read_bytes()
