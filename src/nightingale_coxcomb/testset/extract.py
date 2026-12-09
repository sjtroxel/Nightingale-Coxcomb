"""The trials the SIGIR file lacks, extracted from ``trial_info.json`` once and kept in a small file.

**Why.** Three trials the label file judges are in no list of ``dataset/sigir/retrieved_trials.json``
(Phase 2 IMPLEMENTATION doc §2). NIH's 1.17 GB ``trial_info.json`` holds them. The test set builder needs
their records, and CI and a stranger must be able to rebuild the test set without the big file, so the three
records are written once to ``benchmark/testset/trials-from-trial-info-v1.json``, each with the offset,
length and SHA-256 of the slice of ``trial_info.json`` it was read from. ``check_extract`` proves, against
the real file, that every record is what that slice parses to.

**The file** (``version`` 1), serialized ``json.dumps(..., sort_keys=True, indent=2, ensure_ascii=False)``
and a newline: ``version``, ``source_id`` (the manifest id), ``source_sha256`` (the manifest's hash of
``trial_info.json``) and ``trials``, each ``nct_id``, ``offset``, ``length``, ``sha256`` and ``record``,
sorted by NCT ID. The record is the parsed object, **unchanged**: no ``NCTID`` key is added
(``trial_info.json``'s records carry none; step 2's builder adds it from the key and records that it did).
``sort_keys`` orders each record's keys in the file; the values and the data are the object's own.

**Write-once.** ``write_extract`` refuses to overwrite: a change is ``-v2``. The pre-commit fixers exclude
``benchmark/testset/``, so no hook rewrites it.

Standard library only; it reads no label column and prints no trial text.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from nightingale_coxcomb.testset.sources import SigirTrials
from nightingale_coxcomb.testset.trial_info import TrialIndex, TrialSlice, read_trial

TRIAL_INFO_ID = "nih-trial-info"
EXTRACT_VERSION = 1
EXTRACT_PATH = Path("benchmark/testset/trials-from-trial-info-v1.json")

_HEX64 = re.compile(r"[0-9a-f]{64}")
_NCT = re.compile(r"NCT[0-9]{8}")


class ExtractError(Exception):
    """The extract is malformed, would overwrite a file, or does not match ``trial_info.json``."""


# --- what is missing ---------------------------------------------------------


@dataclass(frozen=True)
class Missing:
    """Label pairs the SIGIR file does not list, and the trials among them it does not hold at all.

    ``pairs`` are the (patient ID, NCT ID) pairs with no record in *that patient's* list. ``absent_trials``
    are the trials of those pairs that are in no patient's list; a trial that is in the file under other
    patients is not missing (its record is the same in every list: ``sources`` refuses a file where it
    is not).
    """

    pairs: tuple[tuple[str, str], ...]
    absent_trials: tuple[str, ...]


def missing_pairs(label_pairs: Iterable[tuple[str, str]], sigir: SigirTrials) -> Missing:
    """The label file's (patient, trial) pairs the SIGIR file lacks, both sorted."""
    pairs = sorted({pair for pair in label_pairs if pair not in sigir.pairs})
    absent = sorted({trial for _, trial in pairs if trial not in sigir.records})
    return Missing(tuple(pairs), tuple(absent))


# --- the file ----------------------------------------------------------------


@dataclass(frozen=True)
class ExtractedTrial:
    nct_id: str
    offset: int
    length: int
    sha256: str
    record: dict[str, Any]


@dataclass(frozen=True)
class Extract:
    version: int
    source_id: str
    source_sha256: str
    trials: tuple[ExtractedTrial, ...]


def serialize(source_sha256: str, slices: Sequence[TrialSlice]) -> str:
    """The extract's exact text for these slices, sorted by NCT ID. Refuses an empty list or a repeated ID."""
    ordered = sorted(slices, key=lambda found: found.nct_id)
    if not ordered:
        raise ExtractError("an extract needs at least one trial")
    ids = [found.nct_id for found in ordered]
    if len(set(ids)) != len(ids):
        raise ExtractError("an NCT ID appears twice among the slices")
    document = {
        "version": EXTRACT_VERSION,
        "source_id": TRIAL_INFO_ID,
        "source_sha256": source_sha256,
        "trials": [
            {
                "nct_id": found.nct_id,
                "offset": found.offset,
                "length": found.length,
                "sha256": found.sha256,
                "record": found.record,
            }
            for found in ordered
        ],
    }
    return json.dumps(document, sort_keys=True, indent=2, ensure_ascii=False) + "\n"


def write_extract(path: Path, source_sha256: str, slices: Sequence[TrialSlice]) -> None:
    """Write the extract once. Raises ExtractError if ``path`` exists: a change is a new version."""
    text = serialize(source_sha256, slices)
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        # "x" fails if the file exists, so two writers cannot both succeed and nothing is overwritten.
        with path.open("xb") as handle:
            handle.write(text.encode("utf-8"))
    except FileExistsError as error:
        raise ExtractError(f"{path} exists: the extract is write-once (a change is -v2)") from error


def _integer(value: object, where: str, field: str) -> int:
    if type(value) is not int or value < 0:
        raise ExtractError(f"{where}, field `{field}`: not a non-negative integer")
    return value


def read_extract(path: Path) -> Extract:
    """Parse the extract and check its shape (not its slices: that needs ``trial_info.json``)."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ExtractError(f"{path} cannot be read as JSON ({type(error).__name__})") from error
    if not isinstance(data, dict) or set(data) != {
        "version",
        "source_id",
        "source_sha256",
        "trials",
    }:
        raise ExtractError(
            f"{path}: the top level is not version, source_id, source_sha256 and trials"
        )
    if data["version"] != EXTRACT_VERSION or type(data["version"]) is not int:
        raise ExtractError(f"{path}: version is not {EXTRACT_VERSION}")
    if data["source_id"] != TRIAL_INFO_ID:
        raise ExtractError(f"{path}: source_id is not {TRIAL_INFO_ID}")
    source_sha256 = data["source_sha256"]
    if not isinstance(source_sha256, str) or not _HEX64.fullmatch(source_sha256):
        raise ExtractError(f"{path}: source_sha256 is not 64 lowercase hex characters")
    listed = data["trials"]
    if not isinstance(listed, list) or not listed:
        raise ExtractError(f"{path}: `trials` is not a non-empty list")
    trials: list[ExtractedTrial] = []
    for position, item in enumerate(listed):
        where = f"{path}, trial {position}"
        if not isinstance(item, dict) or set(item) != {
            "nct_id",
            "offset",
            "length",
            "sha256",
            "record",
        }:
            raise ExtractError(f"{where}: not nct_id, offset, length, sha256 and record")
        nct_id = item["nct_id"]
        if not isinstance(nct_id, str) or not _NCT.fullmatch(nct_id):
            raise ExtractError(f"{where}, field `nct_id`: not NCT and 8 digits")
        where = f"{path}, {nct_id}"
        digest = item["sha256"]
        if not isinstance(digest, str) or not _HEX64.fullmatch(digest):
            raise ExtractError(f"{where}, field `sha256`: not 64 lowercase hex characters")
        if not isinstance(item["record"], dict):
            raise ExtractError(f"{where}, field `record`: not an object")
        trials.append(
            ExtractedTrial(
                nct_id,
                _integer(item["offset"], where, "offset"),
                _integer(item["length"], where, "length"),
                digest,
                item["record"],
            )
        )
    ids = [trial.nct_id for trial in trials]
    if ids != sorted(set(ids)):
        raise ExtractError(f"{path}: the trials are not sorted by NCT ID, each once")
    return Extract(EXTRACT_VERSION, TRIAL_INFO_ID, source_sha256, tuple(trials))


def check_extract(path: Path, body: bytes, trials: TrialIndex, source_sha256: str) -> Extract:
    """Prove the extract equals ``trial_info.json``: each slice's bytes, hash and record, and the source.

    ``source_sha256`` is the manifest's hash of the file, and ``body`` the verified bytes. Raises ExtractError
    naming the first trial and field that differ; returns the extract if all agree.
    """
    extract = read_extract(path)
    if extract.source_sha256 != source_sha256:
        raise ExtractError(f"{path}: source_sha256 is not the manifest's hash of {TRIAL_INFO_ID}")
    for listed in extract.trials:
        where = f"{listed.nct_id}"
        stop = listed.offset + listed.length
        if stop > len(body):
            raise ExtractError(f"{where}: its slice runs past the end of the file")
        if hashlib.sha256(body[listed.offset : stop]).hexdigest() != listed.sha256:
            raise ExtractError(
                f"{where}: the bytes at its offset and length do not hash to its sha256"
            )
        found = read_trial(body, trials, listed.nct_id)
        if (found.offset, found.length, found.sha256) != (
            listed.offset,
            listed.length,
            listed.sha256,
        ):
            raise ExtractError(
                f"{where}: its offset, length or sha256 differs from the file's own slice"
            )
        if found.record != listed.record:
            raise ExtractError(f"{where}: its record differs from what the slice parses to")
    return extract
