"""NIH's matching prompt, built for one patient and one trial, inclusion and exclusion as separate calls.

**The prompt is a versioned set of files**, ``benchmark/prompts/matching-v1/`` (``planning/07`` §5): the two
system prompts, the user template with its ``{patient}`` and ``{trial}`` slots, and the consent sentence
``run_matching.py`` appends. They were written 2026-12-07 by running NIH's own functions from the pinned
``TrialGPT.py``, never retyped. Each file ends with one newline, which is not part of the prompt (the
pre-commit fixers' own convention, so they can never change a byte). The files are never edited in place: a
change is ``matching-v2``. The prompt's hash covers all four, in a fixed order.

**The logic is NIH's**: ``parse_criteria`` and ``print_trial`` below reproduce ``TrialGPT.py``'s, and
``tests/test_request_builder.py`` checks, for every TREC 2021 pair, inclusion and exclusion, that the system
and user strings equal NIH's own functions' byte for byte.

**The guard** (``planning/05`` §3.1): ``build`` refuses any patient ID that is not in TREC 2021's
``queries.jsonl`` before it looks at any text, so no test patient can be built into a request. The runner
checks each request's patient ID again before it sends.

**The one door that opens onto the test patients** (Phase 2 step 2, 2026-12-09): ``build_test`` builds a test
patient's call for the test-set builder and nothing else. It refuses a TREC patient, a patient outside the
set it is given and any note not numbered by the label file, and then calls the same private ``_build`` that
``build`` does, so a test call and a TREC call are made by one code path with one prompt. The runner still
refuses every SIGIR patient (``run.backends.check_calls``), and the official gate stays shut.
"""

from __future__ import annotations

import hashlib
import json
import re
import string
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from nightingale_coxcomb import fetch
from nightingale_coxcomb.instrument.sentences import NUMBERING_LABEL_FILE, NumberedNote

PROMPT_VERSION = "matching-v1"
PROMPTS = Path("benchmark/prompts")
# The fixed order the prompt's hash is taken in.
PROMPT_FILES = ("system-inclusion.txt", "system-exclusion.txt", "user.txt", "consent.txt")

TREC_QUERIES_ID = "trec2021-queries"
TREC_TRIALS_ID = "trec2021-retrieved-trials"

Kind = Literal["inclusion", "exclusion"]
KINDS: tuple[Kind, ...] = ("inclusion", "exclusion")
KIND_SHORT: dict[Kind, str] = {"inclusion": "inc", "exclusion": "exc"}

# A Message Batches custom_id: 1-64 letters, digits, underscores and hyphens.
CUSTOM_ID = re.compile(r"[A-Za-z0-9_-]{1,64}")


class Refused(Exception):
    """A request the builder will not build: its patient is not a TREC 2021 patient."""


class PromptError(Exception):
    """The prompt files are malformed."""


# --- the prompt files --------------------------------------------------------


@dataclass(frozen=True)
class Prompt:
    version: str
    system: Mapping[Kind, str]
    user_template: str
    consent: str
    sha256: str


def prompt_sha256(files: Sequence[tuple[str, bytes]]) -> str:
    """One hash over the prompt's files: each file's name, its length and its bytes, in the order given.

    The name and length are included so that no two different sets of files can hash alike by moving bytes
    from one file to the next.
    """
    digest = hashlib.sha256()
    for name, body in files:
        digest.update(f"{name}\0{len(body)}\0".encode())
        digest.update(body)
    return digest.hexdigest()


def _strip_closing_newline(name: str, body: bytes) -> str:
    text = body.decode("utf-8")
    if not text.endswith("\n") or text.endswith("\n\n"):
        raise PromptError(f"{name} must end with exactly one newline")
    return text[:-1]


def load_prompt(version: str = PROMPT_VERSION, prompts: Path = PROMPTS) -> Prompt:
    directory = prompts / version
    files = [(name, (directory / name).read_bytes()) for name in PROMPT_FILES]
    texts = {name: _strip_closing_newline(name, body) for name, body in files}
    user = texts["user.txt"]
    slots = [field for _, field, _, _ in string.Formatter().parse(user) if field is not None]
    if slots != ["patient", "trial"]:
        raise PromptError(
            f"user.txt must have the slots {{patient}} then {{trial}} and no others: {slots}"
        )
    return Prompt(
        version=version,
        system={
            "inclusion": texts["system-inclusion.txt"],
            "exclusion": texts["system-exclusion.txt"],
        },
        user_template=user,
        consent=texts["consent.txt"],
        sha256=prompt_sha256(files),
    )


# --- TREC 2021 ---------------------------------------------------------------


def load_trec_patient_ids(manifest: Path = fetch.MANIFEST, raw: Path = fetch.RAW) -> frozenset[str]:
    """The 75 TREC 2021 patient IDs: the only patients a development request may name."""
    body, _ = fetch.read_verified(TREC_QUERIES_ID, manifest, raw)
    ids = frozenset(json.loads(line)["_id"] for line in body.decode("utf-8").splitlines() if line)
    if not ids or not all(isinstance(i, str) and i.startswith("trec-2021") for i in ids):
        raise Refused("TREC 2021's queries.jsonl does not hold only TREC 2021 patient IDs")
    return ids


@dataclass(frozen=True)
class TrecPair:
    patient_id: str
    note: str
    nct_id: str
    trial: Mapping[str, Any]


def load_trec_pairs(manifest: Path = fetch.MANIFEST, raw: Path = fetch.RAW) -> list[TrecPair]:
    """Every TREC 2021 patient-trial pair in ``retrieved_trials.json``, sorted by patient then trial."""
    body, _ = fetch.read_verified(TREC_TRIALS_ID, manifest, raw)
    pairs = [
        TrecPair(instance["patient_id"], instance["patient"], trial["NCTID"], trial)
        for instance in json.loads(body)
        for label in ("2", "1", "0")
        for trial in instance.get(label, [])
    ]
    pairs.sort(key=lambda pair: (pair.patient_id, pair.nct_id))
    return pairs


# --- NIH's prompt logic (TrialGPT.py at the pinned commit) -------------------


def parse_criteria(criteria: str) -> tuple[str, int]:
    """NIH's ``parse_criteria``: the numbered criteria, and how many it numbered."""
    output = ""
    index = 0
    for block in criteria.split("\n\n"):
        criterion = block.strip()
        lowered = criterion.lower()
        if "inclusion criteria" in lowered or "exclusion criteria" in lowered:
            continue
        if len(criterion) < 5:
            continue
        output += f"{index}. {criterion}\n"
        index += 1
    return output, index


def print_trial(trial: Mapping[str, Any], kind: Kind) -> tuple[str, int]:
    """NIH's ``print_trial``: the trial as the prompt shows it, and the criterion count."""
    text = f"Title: {trial['brief_title']}\n"
    text += f"Target diseases: {', '.join(trial['diseases_list'])}\n"
    text += f"Interventions: {', '.join(trial['drugs_list'])}\n"
    text += f"Summary: {trial['brief_summary']}\n"
    criteria, count = parse_criteria(trial[f"{kind}_criteria"])
    heading = "Inclusion criteria" if kind == "inclusion" else "Exclusion criteria"
    text += f"{heading}:\n {criteria}\n"
    return text, count


# --- the request -------------------------------------------------------------


def request_id(patient_id: str, nct_id: str, kind: Kind) -> str:
    """``<patient>__<NCT ID>__<inc|exc>``: a valid Batch custom_id, and the reply file's name."""
    rid = f"{patient_id}__{nct_id}__{KIND_SHORT[kind]}"
    if not CUSTOM_ID.fullmatch(rid):
        raise ValueError(f"{rid!r} is not a valid request ID (1-64 of A-Z a-z 0-9 _ -)")
    return rid


@dataclass(frozen=True)
class MatchingCall:
    """One call: the system prompt and the user message, with what is needed to trace and parse its reply."""

    request_id: str
    patient_id: str
    nct_id: str
    kind: Kind
    system: str
    user: str
    criterion_count: int
    prompt_version: str
    prompt_sha256: str
    numbering: str

    @property
    def criterion_numbers(self) -> tuple[str, ...]:
        """The keys a correct reply's JSON object has: "0" to one less than the count."""
        return tuple(str(number) for number in range(self.criterion_count))


def build(
    *,
    patient_id: str,
    nct_id: str,
    trial: Mapping[str, Any],
    kind: Kind,
    note: NumberedNote,
    prompt: Prompt,
    trec_ids: frozenset[str],
) -> MatchingCall:
    """One call for one pair. Refuses any patient outside TREC 2021 before any text is read."""
    if patient_id not in trec_ids:
        raise Refused(
            f"patient {patient_id!r} is not a TREC 2021 patient: development runs accept TREC 2021 "
            "patients only (planning/05 §3.1)"
        )
    return _build(
        patient_id=patient_id, nct_id=nct_id, trial=trial, kind=kind, note=note, prompt=prompt
    )


def build_test(
    *,
    patient_id: str,
    nct_id: str,
    trial: Mapping[str, Any],
    kind: Kind,
    note: NumberedNote,
    prompt: Prompt,
    test_ids: frozenset[str],
) -> MatchingCall:
    """One call for one test patient: the test-set builder's path, and nothing else's.

    Why it exists: the test set (210 calls over the 53 SIGIR patients) is built once and written to a file
    (``testset/build.py``), and ``build`` refuses every SIGIR patient by design. This is the build tool's
    door, and it is narrow. Before any text is read it refuses a ``test_ids`` that is empty or holds any ID
    not starting ``sigir-`` (so a TREC ID can never be let in through the set), a patient not in
    ``test_ids``, and a note whose numbering is not the label file's. Then it calls the same ``_build`` as
    ``build``.

    It sends nothing. The dev runner still refuses every SIGIR patient (``run.backends.check_calls``,
    unchanged), no runner command reads the test set's files, and the official gate stays shut.
    """
    if not test_ids or not all(i.startswith("sigir-") for i in test_ids):
        raise Refused(
            "test_ids must be a non-empty set of sigir- patient IDs: a TREC patient can never be let in "
            "through it"
        )
    if patient_id not in test_ids:
        raise Refused(
            f"patient {patient_id!r} is not in the test set's patients: build_test builds only those"
        )
    if note.numbering != NUMBERING_LABEL_FILE:
        raise Refused(
            f"the note is numbered {note.numbering!r}, not {NUMBERING_LABEL_FILE!r}: a test note's "
            "numbering is the label file's"
        )
    return _build(
        patient_id=patient_id, nct_id=nct_id, trial=trial, kind=kind, note=note, prompt=prompt
    )


def _build(
    *,
    patient_id: str,
    nct_id: str,
    trial: Mapping[str, Any],
    kind: Kind,
    note: NumberedNote,
    prompt: Prompt,
) -> MatchingCall:
    """The one code path behind both public builders, after each has made its own guard."""
    if note.patient_id != patient_id:
        raise ValueError(f"the note is {note.patient_id!r}'s, not {patient_id!r}'s")
    if trial["NCTID"] != nct_id:
        raise ValueError(f"the trial is {trial['NCTID']!r}, not {nct_id!r}")
    if kind not in KINDS:
        raise ValueError(f"kind must be one of {KINDS}, not {kind!r}")
    trial_text, count = print_trial(trial, kind)
    return MatchingCall(
        request_id=request_id(patient_id, nct_id, kind),
        patient_id=patient_id,
        nct_id=nct_id,
        kind=kind,
        system=prompt.system[kind],
        user=prompt.user_template.format(patient=note.text, trial=trial_text),
        criterion_count=count,
        prompt_version=prompt.version,
        prompt_sha256=prompt.sha256,
        numbering=note.numbering,
    )
