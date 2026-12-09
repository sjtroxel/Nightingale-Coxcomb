"""The SIGIR file's trials: every trial record by NCT ID, and every (patient, trial) pair it lists.

``dataset/sigir/retrieved_trials.json`` (``sigir-retrieved-trials``, 8.6 MB) is the file NIH's
``run_matching.py`` reads for the SIGIR cohort. Per patient it lists trials under ``"0"``, ``"1"`` and
``"2"``, each a full trial record with an ``NCTID``. The test set builder needs two things from it: a
trial's record, and which trials each patient's list holds (a label row names a patient and a trial, and
the trial must be in that patient's list to count as NIH's own pair).

**One record per NCT ID, checked.** A trial retrieved for two patients appears in both lists. The loader
keeps one record per NCT ID and **refuses the file if two lists hold different records for one ID** (none
do today, measured 2026-12-09), so the builder may take a trial's record from any patient's list without
choosing.

**What it never does.** It reads the bytes ``fetch.read_verified`` returned, and keeps no patient text: the
``patient`` field of each list is not stored. Errors name IDs, never trial text. Standard library only
(``tests/test_architecture.py``).
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from nightingale_coxcomb import fetch

SIGIR_TRIALS_ID = "sigir-retrieved-trials"
# The keys of one patient's list: the trials, grouped by NIH's relevance label.
LIST_KEYS = ("0", "1", "2")


class SigirFileError(Exception):
    """The SIGIR trials file is not what the loader expects. Names IDs and fields, never trial text."""


@dataclass(frozen=True)
class SigirTrials:
    """The trials of the SIGIR file.

    ``records`` maps each NCT ID to its trial record, a plain ``dict`` that is read only by convention
    (nothing in this package changes one). ``pairs`` holds every (patient ID, NCT ID) the file lists.
    ``sha256`` is the hash of the bytes that were parsed.
    """

    records: Mapping[str, dict[str, Any]]
    pairs: frozenset[tuple[str, str]]
    sha256: str


def parse_sigir_trials(body: bytes, sha256: str) -> SigirTrials:
    """The trials in these bytes; SigirFileError on the first problem."""
    try:
        data = json.loads(body)
    except (ValueError, RecursionError) as error:
        raise SigirFileError(
            f"the SIGIR trials file is not valid JSON ({type(error).__name__})"
        ) from error
    if not isinstance(data, list) or not data:
        raise SigirFileError("the SIGIR trials file is not a non-empty list of patients")

    records: dict[str, dict[str, Any]] = {}
    canonical: dict[str, str] = {}
    first_seen: dict[str, str] = {}
    pairs: set[tuple[str, str]] = set()
    for position, instance in enumerate(data):
        if not isinstance(instance, dict):
            raise SigirFileError(f"entry {position} is not an object")
        patient = instance.get("patient_id")
        if not isinstance(patient, str) or not patient:
            raise SigirFileError(f"entry {position}: `patient_id` is not a non-empty string")
        for key in LIST_KEYS:
            trials = instance.get(key, [])
            if not isinstance(trials, list):
                raise SigirFileError(f"patient {patient}, list `{key}`: not a list")
            for trial in trials:
                if not isinstance(trial, dict):
                    raise SigirFileError(
                        f"patient {patient}, list `{key}`: a trial is not an object"
                    )
                nct_id = trial.get("NCTID")
                if not isinstance(nct_id, str) or not nct_id:
                    raise SigirFileError(f"patient {patient}, list `{key}`: a trial has no `NCTID`")
                text = json.dumps(trial, sort_keys=True)
                if nct_id in records:
                    if canonical[nct_id] != text:
                        raise SigirFileError(
                            f"{nct_id}: its record differs between patient {first_seen[nct_id]}'s list and "
                            f"patient {patient}'s"
                        )
                else:
                    records[nct_id] = trial
                    canonical[nct_id] = text
                    first_seen[nct_id] = patient
                pairs.add((patient, nct_id))
    if not records:
        raise SigirFileError("the SIGIR trials file lists no trial")
    return SigirTrials(records, frozenset(pairs), sha256)


def load_sigir_trials(manifest: Path = fetch.MANIFEST, raw: Path = fetch.RAW) -> SigirTrials:
    """The pinned SIGIR trials file, read once through ``read_verified``, then parsed from those bytes."""
    body, entry = fetch.read_verified(SIGIR_TRIALS_ID, manifest, raw)
    return parse_sigir_trials(body, entry.sha256)
