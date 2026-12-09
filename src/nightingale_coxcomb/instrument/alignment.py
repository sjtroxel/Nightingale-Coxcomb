"""The alignment map and its applier: which numbered criterion of which call stands for each judgment.

**What it is for** (Phase 2 IMPLEMENTATION doc §7.6). The model answers by number, one answer for each
numbered criterion of a call; NIH's label file names each judgment by its words.
``benchmark/alignment/alignment-v1.jsonl`` says, for each judgment that is scored, which call and which
criterion number its answer is. This module reads that file, checks it against the label file's judgments,
the exclusion list and the test set's calls, and turns each call's parsed answers into one ``Prediction`` per
judgment, through ``predictions.from_answer``.

**The map is read strictly.** Every line is a JSON object with exactly eight keys of the right types, the
lines are sorted by annotation ID with no ID twice, and no two lines name one (request ID, criterion number):
a criterion's one answer is never scored as two judgments (rule E's guarantee). The bytes are read once,
hashed and parsed together, as the exclusion list's are. Every message names line numbers and annotation IDs,
never a note.

**``check_map`` is the guard.** Every judgment is in exactly one of the map and the exclusion list: none in
both, none in neither, no map ID that is not a judgment. Each line's patient, trial and kind equal its
judgment's; its request ID is a call of the test set with the same patient, trial and kind; its number is
below that call's criterion count. The judgments carry labels, so no message here ever formats a judgment.

**A call-level failure** (cut off, refused, unparseable) is already given by the parser to every criterion of
the call, so ``predictions`` needs no case for it: each judgment of the call gets the failure.

Standard library and ``instrument/`` only. It never imports ``testset/`` (``tests/test_architecture.py``):
the test set is built from files this module only reads.

**Phase 2.5's lock freezes this file**, as part of ``instrument/``.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from nightingale_coxcomb.instrument.exclusions import ExclusionList
from nightingale_coxcomb.instrument.labels import Judgment
from nightingale_coxcomb.instrument.parser import ParsedCall
from nightingale_coxcomb.instrument.predictions import Prediction, from_answer
from nightingale_coxcomb.instrument.request_builder import KINDS, Kind

ALIGNMENT_V1 = Path("benchmark/alignment/alignment-v1.jsonl")

Rule = Literal["A", "B", "C", "D", "review"]
RULES: tuple[Rule, ...] = ("A", "B", "C", "D", "review")
MAP_KEYS = (
    "annotation_id",
    "patient_id",
    "trial_id",
    "kind",
    "request_id",
    "criterion_number",
    "rule",
    "note",
)

# How many annotation IDs a message names before it says how many more there are.
SHOWN = 5


class MapError(Exception):
    """The map is malformed, does not fit the judgments, or cannot be applied. Names IDs, never text."""


@dataclass(frozen=True)
class MapLine:
    """One kept judgment: the call and the numbered criterion whose answer stands for it."""

    annotation_id: int
    patient_id: str
    trial_id: str
    kind: Kind
    request_id: str
    criterion_number: int
    rule: Rule
    note: str | None


@dataclass(frozen=True)
class AlignmentMap:
    """A parsed map, with the SHA-256 of the bytes it was parsed from."""

    lines: tuple[MapLine, ...]
    sha256: str


@dataclass(frozen=True)
class CallShape:
    """What ``check_map`` needs of one call of the test set, so the applier reads no test-set file itself."""

    request_id: str
    patient_id: str
    trial_id: str
    kind: Kind
    criterion_count: int


# --- reading the map ---------------------------------------------------------


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _text(record: dict[str, Any], key: str, where: str) -> str:
    value = record[key]
    if not isinstance(value, str) or not value:
        raise MapError(f"{where}: `{key}` must be a non-empty string")
    return value


def _line(record: Any, number: int) -> MapLine:
    where = f"line {number}"
    if not isinstance(record, dict):
        raise MapError(f"{where}: not a JSON object")
    if set(record) != set(MAP_KEYS):
        missing = sorted(set(MAP_KEYS) - set(record))
        extra = sorted(set(record) - set(MAP_KEYS))
        raise MapError(
            f"{where}: the keys are not exactly the eight (missing {missing}, extra {extra})"
        )
    annotation_id = record["annotation_id"]
    if not _is_int(annotation_id):
        raise MapError(f"{where}: `annotation_id` must be an integer")
    where = f"line {number}, annotation {annotation_id}"
    criterion_number = record["criterion_number"]
    if not _is_int(criterion_number) or criterion_number < 0:
        raise MapError(f"{where}: `criterion_number` must be a non-negative integer")
    kind = record["kind"]
    if kind not in KINDS:
        raise MapError(f"{where}: `kind` must be one of {list(KINDS)}")
    rule = record["rule"]
    if rule not in RULES:
        raise MapError(f"{where}: `rule` must be one of {list(RULES)}")
    note = record["note"]
    if note is None:
        if rule != "A":
            raise MapError(f"{where}: `note` is null, which only rule A may have")
    elif not isinstance(note, str) or not note:
        raise MapError(f"{where}: `note` must be a non-empty string or null")
    return MapLine(
        annotation_id,
        _text(record, "patient_id", where),
        _text(record, "trial_id", where),
        kind,
        _text(record, "request_id", where),
        criterion_number,
        rule,
        note,
    )


def parse_map(body: bytes) -> AlignmentMap:
    """Parse and check the map. Raises MapError naming the first problem found, by line and annotation ID."""
    try:
        text = body.decode("utf-8")
    except UnicodeDecodeError as error:
        raise MapError("the map is not valid UTF-8") from error
    rows = text.split("\n")
    if rows[-1] != "":
        raise MapError("the map does not end with a newline")
    rows.pop()
    if not rows:
        raise MapError("the map has no lines")

    lines: list[MapLine] = []
    placed: dict[tuple[str, int], int] = {}
    for number, row in enumerate(rows, start=1):
        try:
            record = json.loads(row)
        except json.JSONDecodeError as error:
            raise MapError(f"line {number}: not valid JSON") from error
        line = _line(record, number)
        if lines and line.annotation_id == lines[-1].annotation_id:
            raise MapError(f"line {number}: annotation {line.annotation_id} appears twice")
        if lines and line.annotation_id < lines[-1].annotation_id:
            raise MapError(
                f"line {number}: annotation {line.annotation_id} is out of order (sorted by annotation ID)"
            )
        key = (line.request_id, line.criterion_number)
        if key in placed:
            raise MapError(
                f"line {number}: annotations {placed[key]} and {line.annotation_id} are both on "
                f"{line.request_id} criterion {line.criterion_number}"
            )
        placed[key] = line.annotation_id
        lines.append(line)
    return AlignmentMap(tuple(lines), hashlib.sha256(body).hexdigest())


def load_map(path: Path = ALIGNMENT_V1) -> AlignmentMap:
    """The map at ``path``: its bytes read once, hashed and parsed together."""
    try:
        body = path.read_bytes()
    except OSError as error:
        raise MapError(f"cannot read {path}: {type(error).__name__}") from error
    return parse_map(body)


# --- checking it against the judgments, the exclusion list and the calls -----


def _ids(ids: Sequence[int]) -> str:
    shown = ", ".join(str(i) for i in ids[:SHOWN])
    more = f" and {len(ids) - SHOWN} more" if len(ids) > SHOWN else ""
    return f"{shown}{more}"


def check_map(
    alignment_map: AlignmentMap,
    judgments: Iterable[Judgment],
    exclusions: ExclusionList,
    calls: Iterable[CallShape],
) -> None:
    """Refuse unless every judgment is in exactly one of the map and the exclusion list, and each map line
    fits its judgment and its call. Never formats a judgment (it carries a label)."""
    by_id: dict[int, Judgment] = {}
    for judgment in judgments:
        if judgment.annotation_id in by_id:
            raise MapError(f"annotation {judgment.annotation_id} appears twice in the judgments")
        by_id[judgment.annotation_id] = judgment

    call_by_id: dict[str, CallShape] = {}
    for call in calls:
        if call.request_id in call_by_id:
            raise MapError(f"call {call.request_id} appears twice in the test set")
        call_by_id[call.request_id] = call

    excluded: set[int] = set()
    for entry in exclusions.entries:
        if entry.annotation_id in excluded:
            raise MapError(
                f"annotation {entry.annotation_id} is listed twice in the exclusion list"
            )
        excluded.add(entry.annotation_id)
    unknown_excluded = sorted(excluded - set(by_id))
    if unknown_excluded:
        raise MapError(
            f"the exclusion list names annotations that are not judgments: {_ids(unknown_excluded)}"
        )

    mapped = {line.annotation_id for line in alignment_map.lines}
    unknown_mapped = sorted(mapped - set(by_id))
    if unknown_mapped:
        raise MapError(f"the map names annotations that are not judgments: {_ids(unknown_mapped)}")
    both = sorted(mapped & excluded)
    if both:
        raise MapError(
            f"{len(both)} judgments are in both the map and the exclusion list: {_ids(both)}"
        )
    neither = sorted(set(by_id) - mapped - excluded)
    if neither:
        raise MapError(
            f"{len(neither)} judgments are in neither the map nor the exclusion list: {_ids(neither)}"
        )

    for line in alignment_map.lines:
        judgment = by_id[line.annotation_id]
        where = f"annotation {line.annotation_id}"
        if judgment.patient_id != line.patient_id:
            raise MapError(f"{where}: the map's patient is not the judgment's")
        if judgment.trial_id != line.trial_id:
            raise MapError(f"{where}: the map's trial is not the judgment's")
        if judgment.kind != line.kind:
            raise MapError(f"{where}: the map's kind is not the judgment's")
        shape = call_by_id.get(line.request_id)
        if shape is None:
            raise MapError(f"{where}: call {line.request_id} is not in the test set")
        if (shape.patient_id, shape.trial_id, shape.kind) != (
            line.patient_id,
            line.trial_id,
            line.kind,
        ):
            raise MapError(f"{where}: call {line.request_id} is for another patient, trial or kind")
        if line.criterion_number >= shape.criterion_count:
            raise MapError(
                f"{where}: criterion {line.criterion_number} is outside call {line.request_id}'s "
                f"{shape.criterion_count} numbered criteria"
            )


# --- applying it -------------------------------------------------------------


def _numbered(call: ParsedCall, request_id: str) -> None:
    """Refuse a call whose answers do not number exactly 0 to count-1, in order."""
    found = [answer.number for answer in call.answers]
    if found != [str(index) for index in range(len(found))]:
        raise MapError(
            f"call {request_id}: its answers are not numbered exactly 0 to {len(found) - 1}"
        )


def predictions(
    alignment_map: AlignmentMap, parsed: Mapping[str, ParsedCall]
) -> tuple[Prediction, ...]:
    """One ``Prediction`` per map line, in map order, from the parsed answer for its call and criterion."""
    checked: set[str] = set()
    result: list[Prediction] = []
    for line in alignment_map.lines:
        call = parsed.get(line.request_id)
        if call is None:
            raise MapError(
                f"annotation {line.annotation_id}: call {line.request_id} is not in the parsed calls"
            )
        if line.request_id not in checked:
            _numbered(call, line.request_id)
            checked.add(line.request_id)
        if line.criterion_number >= len(call.answers):
            raise MapError(
                f"annotation {line.annotation_id}: criterion {line.criterion_number} is outside call "
                f"{line.request_id}'s {len(call.answers)} answers"
            )
        result.append(from_answer(line.annotation_id, call.answers[line.criterion_number]))
    return tuple(result)
