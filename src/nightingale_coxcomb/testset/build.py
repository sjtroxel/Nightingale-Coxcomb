"""The test-set builder and its check: the calls, written once, rebuilt byte for byte in CI.

**What it builds** (Phase 2 IMPLEMENTATION doc §6). For every (patient, trial) pair the label file judges, and
for each kind, inclusion and exclusion, one call: the system prompt and the user message exactly as
``instrument.request_builder`` makes them, the patient's note numbered as the label file numbers it
(``sentences.from_label_file``), the trial's record from, in order, the patient's own SIGIR list, another
patient's list in the same file, or the extract of NIH's ``trial_info.json`` (the three trials the SIGIR file
lacks). Two files come out, in ``benchmark/testset/``:

- ``testset-v1.jsonl``: the calls sorted by request ID, one per line, each line the canonical serialization
  (``request_body.canonical_bytes``) of ``RECORD_KEYS`` and a newline;
- ``testset-v1.toml``: the hash of every input the build read, the counts, and the JSONL's own name, size,
  line count and SHA-256.

**Write-once.** ``write`` refuses if either file exists, before it writes anything; a change is ``-v2`` and a
bump of ``BUILDER_VERSION``. ``check`` rebuilds both files in memory and compares them byte for byte with the
committed ones, naming the file and the first differing line number, never the line.

**What it never does.** It sends nothing to any model, reads no label column (its inputs come through
``notes.py`` and ``criteria.py``, which cannot), and prints and records IDs, counts, sizes and hashes only:
never a note, a criterion, a trial's text or a line of the JSONL. No count is written in this file: the counts
are recorded in the TOML and pinned by the real-file tests. Not standard-library only: it imports
``instrument/``, which imports nltk; that is expected (``tests/test_architecture.py``).
"""

from __future__ import annotations

import hashlib
import json
import tomllib
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from nightingale_coxcomb import fetch
from nightingale_coxcomb.instrument import request_builder as rb
from nightingale_coxcomb.instrument.request_body import canonical_bytes
from nightingale_coxcomb.instrument.sentences import NumberedNote, from_label_file
from nightingale_coxcomb.testset import criteria as criteria_reader
from nightingale_coxcomb.testset import extract as extract_reader
from nightingale_coxcomb.testset import notes as notes_reader
from nightingale_coxcomb.testset.criteria import Criteria
from nightingale_coxcomb.testset.extract import Extract
from nightingale_coxcomb.testset.sources import SigirTrials, load_sigir_trials

VERSION = 1
# Bumped only when the builder's output would change for the same inputs; never the package's version, which
# changes at every release and would break the check at each one.
BUILDER_VERSION = 1

TESTSET_DIR = Path("benchmark/testset")
JSONL_NAME = "testset-v1.jsonl"
TOML_NAME = "testset-v1.toml"

# The three places a trial's record comes from (§6.2); the strings are written into every line.
SOURCE_OWN_LIST = "sigir-retrieved-trials"
SOURCE_OTHER_LIST = "sigir-retrieved-trials (another patient's list)"
SOURCE_EXTRACT = "trial-info"
TRIAL_SOURCES = (SOURCE_OWN_LIST, SOURCE_OTHER_LIST, SOURCE_EXTRACT)

# The keys of one line of the JSONL, exactly (§6.2).
RECORD_KEYS = (
    "request_id",
    "patient_id",
    "nct_id",
    "kind",
    "system",
    "user",
    "criterion_count",
    "prompt_version",
    "prompt_sha256",
    "numbering",
    "trial_source",
)


class BuilderError(Exception):
    """The inputs do not make a test set, or a refusal to overwrite. Names IDs and counts, never text."""


class Mismatch(BuilderError):
    """A committed file is not what the builder produces now. Names the file and a line number only."""


class NotRunnable(BuilderError):
    """The command could not run: a file already exists (``write``) or is missing (``check``)."""


# --- the inputs --------------------------------------------------------------


@dataclass(frozen=True)
class Inputs:
    """Everything the build reads, each read once through its loader, with the hashes the TOML records."""

    notes: Mapping[str, str]  # patient ID -> the label file's numbered note
    criteria: Criteria
    sigir: SigirTrials
    extract: Extract
    prompt: rb.Prompt
    label_file_sha256: str
    extract_sha256: str  # of the extract file's bytes


def load_inputs(
    manifest: Path = fetch.MANIFEST,
    raw: Path = fetch.RAW,
    extract_path: Path = extract_reader.EXTRACT_PATH,
    prompts: Path = rb.PROMPTS,
) -> Inputs:
    """Each input through its own loader. Never ``trial_info.json``: the extract stands for it.

    The extract's recorded source hash is compared with the manifest's for ``trial_info.json`` (a read of the
    manifest, not of the 1.17 GB file), so the extract cannot come from a different file than the one pinned.
    """
    notes = notes_reader.load_notes(manifest, raw)
    criteria = criteria_reader.load_criteria(manifest, raw)
    if notes.sha256 != criteria.sha256:
        raise BuilderError("the notes and the criteria were not read from the same label file")
    sigir = load_sigir_trials(manifest, raw)
    try:
        extract_bytes = extract_path.read_bytes()
        extract = extract_reader.read_extract(extract_path)
    except OSError as error:
        raise NotRunnable(f"{extract_path} cannot be read ({type(error).__name__})") from error
    except extract_reader.ExtractError as error:
        raise BuilderError(str(error)) from error
    pinned = {entry.id: entry.sha256 for entry in fetch.load_manifest(manifest)}
    if extract.source_sha256 != pinned.get(extract_reader.TRIAL_INFO_ID):
        raise BuilderError(
            "the extract's source hash is not the manifest's hash of trial_info.json"
        )
    return Inputs(
        notes=notes.by_patient,
        criteria=criteria,
        sigir=sigir,
        extract=extract,
        prompt=rb.load_prompt(prompts=prompts),
        label_file_sha256=criteria.sha256,
        extract_sha256=hashlib.sha256(extract_bytes).hexdigest(),
    )


# --- the calls ---------------------------------------------------------------


@dataclass(frozen=True)
class BuiltCall:
    call: rb.MatchingCall
    trial_source: str
    nctid_added: bool  # the trial's record is a copy of the extract's, given its NCTID from the key


def resolve_trial(
    patient_id: str,
    nct_id: str,
    sigir: SigirTrials,
    extracted: Mapping[str, dict[str, Any]],
) -> tuple[Mapping[str, Any], str, bool]:
    """The pair's trial record, where it came from, and whether ``NCTID`` was added to a copy of it.

    In order: the patient's own SIGIR list; another patient's list in the same file (its record is identical:
    ``sources`` refuses a file where it is not); the extract, copied, with ``NCTID`` added from the key. The
    extract's own record is never changed.
    """
    if (patient_id, nct_id) in sigir.pairs:
        return sigir.records[nct_id], SOURCE_OWN_LIST, False
    if nct_id in sigir.records:
        return sigir.records[nct_id], SOURCE_OTHER_LIST, False
    if nct_id in extracted:
        record = extracted[nct_id]
        if "NCTID" in record:
            raise BuilderError(f"{nct_id}: the extract's record already has an `NCTID` key")
        return {**record, "NCTID": nct_id}, SOURCE_EXTRACT, True
    raise BuilderError(f"pair {patient_id} / {nct_id}: its trial is in none of the three sources")


def build_calls(inputs: Inputs) -> tuple[BuiltCall, ...]:
    """One call per labeled (pair, kind), through ``build_test``, sorted by request ID; checked."""
    test_ids = frozenset(inputs.notes)
    extracted = {trial.nct_id: trial.record for trial in inputs.extract.trials}
    numbered: dict[str, NumberedNote] = {}
    built: list[BuiltCall] = []
    for patient_id, nct_id in inputs.criteria.pairs():
        if patient_id not in inputs.notes:
            raise BuilderError(f"patient {patient_id}: a labeled pair has no note")
        if patient_id not in numbered:
            numbered[patient_id] = from_label_file(
                patient_id, inputs.notes[patient_id], inputs.prompt.consent
            )
        trial, source, added = resolve_trial(patient_id, nct_id, inputs.sigir, extracted)
        for kind in rb.KINDS:
            call = rb.build_test(
                patient_id=patient_id,
                nct_id=nct_id,
                trial=trial,
                kind=kind,
                note=numbered[patient_id],
                prompt=inputs.prompt,
                test_ids=test_ids,
            )
            built.append(BuiltCall(call, source, added))
    built.sort(key=lambda item: item.call.request_id)
    check_calls(built, inputs.criteria)
    return tuple(built)


def check_calls(built: Sequence[BuiltCall], criteria: Criteria) -> None:
    """Before anything is written: IDs unique; every labeled (patient, trial, kind) has exactly one call;
    every call has at least one labeled row. Each failure names request IDs only."""
    ids = Counter(item.call.request_id for item in built)
    repeated = sorted(rid for rid, n in ids.items() if n != 1)
    if repeated:
        raise BuilderError(f"request IDs that are not unique: {repeated}")
    labeled = {(row.patient_id, row.trial_id, row.kind) for row in criteria.rows}
    made = Counter((item.call.patient_id, item.call.nct_id, item.call.kind) for item in built)
    without_call = sorted(rb.request_id(*key) for key in labeled - made.keys())
    if without_call:
        raise BuilderError(f"labeled judgments with no call: {without_call}")
    without_row = sorted(rb.request_id(*key) for key in made.keys() - labeled)
    if without_row:
        raise BuilderError(f"calls with no labeled row: {without_row}")


# --- the two files -----------------------------------------------------------


def record(item: BuiltCall) -> dict[str, Any]:
    """One call as the JSONL holds it: exactly ``RECORD_KEYS``."""
    call = item.call
    return {
        "request_id": call.request_id,
        "patient_id": call.patient_id,
        "nct_id": call.nct_id,
        "kind": call.kind,
        "system": call.system,
        "user": call.user,
        "criterion_count": call.criterion_count,
        "prompt_version": call.prompt_version,
        "prompt_sha256": call.prompt_sha256,
        "numbering": call.numbering,
        "trial_source": item.trial_source,
    }


def jsonl_bytes(built: Iterable[BuiltCall]) -> bytes:
    """The calls, in the order given, each line the canonical bytes of its record and a newline."""
    return b"".join(canonical_bytes(record(item)) + b"\n" for item in built)


def _quote(text: str) -> str:
    """A TOML basic string (a JSON string is one)."""
    return json.dumps(text)


def _array(values: Sequence[str]) -> str:
    if not values:
        return "[]"
    return "[\n" + "".join(f"  {_quote(value)},\n" for value in values) + "]"


def toml_text(built: Sequence[BuiltCall], inputs: Inputs, jsonl: bytes) -> str:
    """``testset-v1.toml``, written by hand in a fixed order (there is no TOML writer in the dependencies)."""
    counts = [item.call.criterion_count for item in built]
    largest = max(counts, default=0)
    by_source = Counter(item.trial_source for item in built)
    lines = [
        "# The test set's record: what the build read and what it made (Phase 2 IMPLEMENTATION doc §6.2).",
        "# Written once by `make testset`; `make testset-check` rebuilds it and compares byte for byte.",
        "# Write-once: a change is testset-v2 and a bump of builder_version, never an edit of this file.",
        "",
        f"version = {VERSION}",
        f"builder_version = {BUILDER_VERSION}",
        "",
        "[inputs]",
        f"label_file_sha256 = {_quote(inputs.label_file_sha256)}",
        f"sigir_trials_sha256 = {_quote(inputs.sigir.sha256)}",
        f"trial_extract_sha256 = {_quote(inputs.extract_sha256)}",
        f"prompt_version = {_quote(inputs.prompt.version)}",
        f"prompt_sha256 = {_quote(inputs.prompt.sha256)}",
        "",
        "[calls]",
        f"count = {len(built)}",
        f"criteria_shown = {sum(counts)}",
        f"largest_criterion_count = {largest}",
        "largest_criterion_request_ids = "
        + _array(sorted(i.call.request_id for i in built if i.call.criterion_count == largest)),
        "zero_criteria = "
        + _array(sorted(i.call.request_id for i in built if i.call.criterion_count == 0)),
        "nctid_added = " + _array(sorted({i.call.nct_id for i in built if i.nctid_added})),
        "",
        "[calls.by_trial_source]",
        *(f"{_quote(source)} = {by_source.get(source, 0)}" for source in TRIAL_SOURCES),
        "",
        "[file]",
        f"name = {_quote(JSONL_NAME)}",
        f"bytes = {len(jsonl)}",
        f"lines = {len(built)}",
        f"sha256 = {_quote(hashlib.sha256(jsonl).hexdigest())}",
    ]
    return "\n".join(lines) + "\n"


@dataclass(frozen=True)
class Built:
    calls: tuple[BuiltCall, ...]
    jsonl: bytes
    toml: bytes


def build_files(inputs: Inputs) -> Built:
    """Both files, in memory."""
    calls = build_calls(inputs)
    jsonl = jsonl_bytes(calls)
    return Built(calls, jsonl, toml_text(calls, inputs, jsonl).encode("utf-8"))


# --- write once, and check ---------------------------------------------------


def write(inputs: Inputs, directory: Path = TESTSET_DIR) -> Built:
    """Write both files once. Refuses, before writing anything, if either exists."""
    targets = (directory / JSONL_NAME, directory / TOML_NAME)
    existing = [path.name for path in targets if path.exists()]
    if existing:
        raise NotRunnable(
            f"{existing} exist in {directory}: the test set is write-once (a change is -v2)"
        )
    built = build_files(inputs)
    directory.mkdir(parents=True, exist_ok=True)
    for path, body in zip(targets, (built.jsonl, built.toml), strict=True):
        try:
            # "x" fails if the file exists, so a second writer cannot overwrite and nothing is replaced.
            with path.open("xb") as handle:
                handle.write(body)
        except FileExistsError as error:
            raise NotRunnable(
                f"{path.name} exists: the test set is write-once (a change is -v2)"
            ) from error
    return built


def _first_difference(committed: bytes, rebuilt: bytes) -> int:
    """The 1-based number of the first line on which the two differ (a missing line counts as different)."""
    old, new = committed.split(b"\n"), rebuilt.split(b"\n")
    for number in range(max(len(old), len(new))):
        if number >= len(old) or number >= len(new) or old[number] != new[number]:
            return number + 1
    raise AssertionError("the bytes differ but no line does")


def check(inputs: Inputs, directory: Path = TESTSET_DIR) -> Built:
    """Rebuild both files in memory and compare them byte for byte with the committed ones.

    A missing file is ``NotRunnable``; a difference is ``Mismatch``, naming the file and the first differing
    line number, never the line. The TOML must also read back with ``tomllib``.
    """
    built = build_files(inputs)
    for name, rebuilt in ((JSONL_NAME, built.jsonl), (TOML_NAME, built.toml)):
        try:
            committed = (directory / name).read_bytes()
        except OSError as error:
            raise NotRunnable(
                f"{directory / name} cannot be read ({type(error).__name__})"
            ) from error
        if committed != rebuilt:
            raise Mismatch(
                f"{directory / name}: differs from what the builder makes now, first at line "
                f"{_first_difference(committed, rebuilt)}"
            )
    try:
        document = tomllib.loads(built.toml.decode("utf-8"))
    except tomllib.TOMLDecodeError as error:
        raise BuilderError("the TOML the builder writes does not read back with tomllib") from error
    if document["file"]["sha256"] != hashlib.sha256(built.jsonl).hexdigest():
        raise BuilderError("the TOML's JSONL hash is not the JSONL's")
    return built


def summary(built: Built) -> list[str]:
    """The counts, IDs, size and hash a command prints: no text."""
    document = tomllib.loads(built.toml.decode("utf-8"))
    calls = document["calls"]
    return [
        f"{calls['count']} calls; {calls['criteria_shown']:,} criteria shown; the most in one call: "
        f"{calls['largest_criterion_count']} ({', '.join(calls['largest_criterion_request_ids'])})",
        "by trial source: "
        + "; ".join(f"{source} {count}" for source, count in calls["by_trial_source"].items()),
        f"calls with no numbered criteria: {', '.join(calls['zero_criteria']) or 'none'}",
        f"NCTID added to: {', '.join(calls['nctid_added']) or 'none'}",
        f"{JSONL_NAME}: {len(built.jsonl):,} bytes, {document['file']['lines']} lines, "
        f"sha256 {document['file']['sha256']}",
        f"{TOML_NAME}: {len(built.toml):,} bytes, sha256 {hashlib.sha256(built.toml).hexdigest()}",
    ]
