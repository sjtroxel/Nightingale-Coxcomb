"""The exclusion list: judgments left out of every score, each with its reason and source.

``benchmark/exclusions/exclusions-v<n>.toml`` names the judgments that are not rules a model can judge
(``planning/07`` §4). The file is versioned as the prompts are: never edited in place, a change is the next
version, and its SHA-256, taken over the bytes that were parsed, goes into every results file with its
``version``.

**Applying it checks it against the labels.** Each entry carries the judgment's ``annotation_id``, its
``patient_id`` and its ``trial_id``. ``apply`` refuses an ID that is not among the judgments, a patient or
trial that does not match that row, and the same ID listed twice, so a typo cannot exclude the wrong judgment
and a stale list cannot pass quietly.

**The file is strict.** ``version`` and every field of every entry are required, no key may be unknown, and
at least one entry must be present (a list that excludes nothing is a mistake, not a list).

**Phase 2.5's lock freezes this file**, as part of ``instrument/``, and the tag freezes the list itself.
"""

from __future__ import annotations

import hashlib
import tomllib
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from nightingale_coxcomb.instrument.labels import Judgment

EXCLUSIONS_V1 = Path("benchmark/exclusions/exclusions-v1.toml")
# The second list (Phase 2 step 3c): v1's two rows, then the alignment review's. The scorer's default.
EXCLUSIONS_V2 = Path("benchmark/exclusions/exclusions-v2.toml")

TOP_KEYS = frozenset({"version", "exclude"})
ENTRY_KEYS = ("annotation_id", "patient_id", "trial_id", "reason", "source")


class ExclusionError(Exception):
    """The exclusion list is malformed, or does not fit the judgments it is applied to."""


@dataclass(frozen=True)
class Exclusion:
    annotation_id: int
    patient_id: str
    trial_id: str
    reason: str
    source: str


@dataclass(frozen=True)
class ExclusionList:
    """A parsed list, with the version it declares and the SHA-256 of the bytes it was parsed from."""

    version: int
    entries: tuple[Exclusion, ...]
    sha256: str


@dataclass(frozen=True)
class ExcludedJudgment:
    """A judgment that was left out, with the list's reason and source for it."""

    judgment: Judgment
    reason: str
    source: str


@dataclass(frozen=True)
class Applied:
    """The result of applying a list: what is scored, what is not and why, and which list did it."""

    kept: tuple[Judgment, ...]
    excluded: tuple[ExcludedJudgment, ...]
    version: int
    sha256: str


def _string(table: dict[str, Any], key: str, where: str) -> str:
    value = table[key]
    if not isinstance(value, str) or not value:
        raise ExclusionError(f"{where}: `{key}` must be a non-empty string")
    return value


def parse_exclusions(body: bytes) -> ExclusionList:
    """Parse and check the list. Raises ExclusionError naming the first problem found."""
    try:
        data = tomllib.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, tomllib.TOMLDecodeError) as error:
        raise ExclusionError(f"not valid UTF-8 TOML: {type(error).__name__}") from error
    unknown = set(data) - TOP_KEYS
    if unknown:
        raise ExclusionError(f"unknown top-level key(s) {sorted(unknown)}")
    if "version" not in data:
        raise ExclusionError("missing `version`")
    version = data["version"]
    if isinstance(version, bool) or not isinstance(version, int) or version < 1:
        raise ExclusionError("`version` must be a positive integer")
    tables = data.get("exclude")
    if not isinstance(tables, list) or not tables:
        raise ExclusionError("no [[exclude]] entries")

    entries: list[Exclusion] = []
    for number, table in enumerate(tables, start=1):
        where = f"[[exclude]] #{number}"
        if not isinstance(table, dict):
            raise ExclusionError(f"{where}: not a table")
        unknown = set(table) - set(ENTRY_KEYS)
        if unknown:
            raise ExclusionError(f"{where}: unknown key(s) {sorted(unknown)}")
        for key in ENTRY_KEYS:
            if key not in table:
                raise ExclusionError(f"{where}: missing `{key}`")
        annotation_id = table["annotation_id"]
        if isinstance(annotation_id, bool) or not isinstance(annotation_id, int):
            raise ExclusionError(f"{where}: `annotation_id` must be an integer")
        entries.append(
            Exclusion(
                annotation_id,
                _string(table, "patient_id", where),
                _string(table, "trial_id", where),
                _string(table, "reason", where),
                _string(table, "source", where),
            )
        )
    return ExclusionList(version, tuple(entries), hashlib.sha256(body).hexdigest())


def load_exclusions(path: Path = EXCLUSIONS_V1) -> ExclusionList:
    """The list at ``path``: its bytes read once, hashed and parsed together."""
    try:
        body = path.read_bytes()
    except OSError as error:
        raise ExclusionError(f"cannot read {path}: {error}") from error
    return parse_exclusions(body)


def apply(judgments: Iterable[Judgment], exclusions: ExclusionList) -> Applied:
    """Split the judgments into kept and excluded, refusing any entry that does not fit them.

    ``kept`` is in the judgments' order; ``excluded`` is in the list's order.
    """
    by_id: dict[int, Judgment] = {}
    for judgment in judgments:
        if judgment.annotation_id in by_id:
            raise ExclusionError(
                f"annotation_id {judgment.annotation_id} appears twice in the judgments"
            )
        by_id[judgment.annotation_id] = judgment

    excluded: list[ExcludedJudgment] = []
    seen: set[int] = set()
    for entry in exclusions.entries:
        where = f"exclusion of annotation_id {entry.annotation_id}"
        if entry.annotation_id in seen:
            raise ExclusionError(f"{where}: listed more than once")
        seen.add(entry.annotation_id)
        target = by_id.get(entry.annotation_id)
        if target is None:
            raise ExclusionError(f"{where}: no such judgment")
        if target.patient_id != entry.patient_id:
            raise ExclusionError(f"{where}: `patient_id` does not match that judgment's")
        if target.trial_id != entry.trial_id:
            raise ExclusionError(f"{where}: `trial_id` does not match that judgment's")
        excluded.append(ExcludedJudgment(target, entry.reason, entry.source))

    kept = tuple(j for j in by_id.values() if j.annotation_id not in seen)
    return Applied(kept, tuple(excluded), exclusions.version, exclusions.sha256)
