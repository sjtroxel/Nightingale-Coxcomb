"""The official replies, scored once by frozen code; ``python -m nightingale_coxcomb.assemble check``.

Phase 3 IMPLEMENTATION doc §10 (D2 and D4, his decisions 2026-12-15; the deviations log, entries 2 and 3).
``eval-v1`` froze every piece of the analysis (``instrument/``) and nothing that reads a run folder into it.
**This module is that reader, and nothing else**: it reads the official run folders, hands every reply to the
frozen parser, the frozen alignment applier, the frozen scorer, analysis, comparisons, cost and time and probe
code, and writes the results with the frozen writer. **It is frozen by ``benchmark/lock-scoring.json`` before
the first official Batch**, so every rule it applies below was fixed before any official reply existed.

**The rules it applies** (each one a choice the frozen code left to its caller):

1. **Which record counts for a request:** its one reply file (the store allows one), whatever its outcome.
   A request with no reply file is refused: the run is not complete, and the scorer never guesses.
   Attempt files are never scored; the run log counts them.
2. **What a record becomes:** a "no reply" record is the parser's "no reply" for every criterion of its call;
   **a reply whose answering model is not the requested model is "no reply" too** (``planning/07`` §5: "an
   error, not an answer"; Phase 3 finding 8); every other reply is read by the frozen ``anthropic_view`` or
   ``ollama_view`` and ``parse``, with the kind and criterion count from the test set's own line.
3. **Every record must carry ``eval-v1``'s lock hash** (the SHA-256 of ``benchmark/lock.json``'s bytes),
   **and the request the run's own model** (Claude's model ID; the base arm's ``lock.json`` model).
4. **Cost:** a Claude arm's cost is every reply's billed usage (input plus both cache fields at the input
   price, output with its thinking), over N, at **the Batch and standard prices its Batches recorded at
   submit** (``batch-<n>.json``'s ``prices``; ``planning/07`` §8: the price on the run date). Every Batch of
   one arm must have recorded the same prices, or the build is refused. A "no reply" record billed nothing
   and is left out; a reply from another model was billed and is counted.
5. **Time:** a Claude arm's time is each collected Batch's turnaround (``batch_ended_utc`` less
   ``batch_created_utc``), resubmissions included. The base arm's: each answered call's seconds **less its
   own ``load_duration``**, the load reported apart as **the run's largest single ``load_duration``** (the
   cold load), on the device named in ``DEVICE``.
6. **The probe:** ``memorization.probe_patients`` over the test set's 53 patients; each note's sentences as
   the test set shows them to every arm, **less NIH's consent sentence**, which every note ends with and
   which is not the patient's (``notes_from_prompts``); the frozen ``split_note`` and
   ``match_continuation``. **A sampled note is reported as not probed, by patient ID, and named in the extras
   file with the reason,** when its every attempt failed, when its reply came from another model, or when
   it was answered under another Ollama version or model digest than ``lock.json``'s.
7. **The extras** (``eval-v1-extras.json``, D4): the five Haiku runs' accuracy over N with their 95%
   intervals, their range, and the share of the N judgments on which all five agree (all correct or all
   wrong); each arm's tokens (thinking and visible per call for the Claude arms, ``eval_count`` for the base
   arm; mean, median, largest, over its own model's replies; **a reply's thinking count is required**, as
   the pilot required it); each run's counts (Batches and their turnarounds, attempts, "no reply" records,
   replies from another model) and the prices its Batches recorded.

**It imports ``instrument/``, ``fetch`` and ``score`` only, never ``run/``** (``tests/test_architecture.py``),
and reads every file itself. Standard library only for its own imports. Nothing it prints is a note, a
criterion or a label: counts, IDs and paths only.

**Writing is the runner's ``reveal`` command, never this module's own command line**: ``reveal`` first runs
the gate's ``check_scoring`` (``lock.json`` and the scoring lock both match, the tree clean), which this
module cannot import, then calls ``run_write``. The command line here offers ``check`` only (``make
results-check``, inside ``make check``): before the reveal it passes and says so; after, both files must
equal a fresh build byte for byte, which is Phase 6's re-scoring check.

**Phase 4 Part 2** (IMPLEMENTATION doc §5.3, §5.6; ``lock-scoring-2.json`` freezes this version) adds two
more scorings **beside** ``build()``, never changing it: ``ARM_RUNS`` and ``build()`` stay exactly as Phase 3
froze them, so ``eval-v1.json`` and ``eval-v1-extras.json`` rebuild byte for byte whether or not the teacher's
and arm 5's run folders exist. Each scoring writes a pair of files, the results by the frozen
``results_bytes`` and the extras by ``serialize``: ``build_teacher`` (the base arm and the teacher; the
teacher-beats-base rule) and ``build_arm5`` (everything ``build()`` scores, the teacher and arm 5; P2). The
rules, numbered on from 7:

8. **A Part 2 run is read as the base arm's is, and more is required of it:** every record carries
   ``lock.json``'s hash **and the arm's highest stage lock's** (the teacher's stage 2, arm 5's stage 3); it
   requested the arm's model (the teacher's from stage 1, arm 5's ``FINE_MODEL``); every answered reply
   carries the Ollama version and model digest the stages name (stage 1 and 2 for the teacher, ``lock.json``
   and stage 3 for arm 5). A mismatch refuses the build, naming IDs and counts. The addenda are read here
   with ``tomllib`` and the stage lock found as ``lock_arm5.current`` finds it; this module imports neither
   ``arm5/`` nor ``run/``.
9. **The teacher's time is not a ``LocalTime``** (``None`` in its result): the frozen ``LocalTime`` is
   per-call compute time on one device, and a call's seconds under parallel load is not that. The extras
   report each answered call's recorded seconds (mean, median, largest) labelled with the parallel count, and
   every ``invocation-<n>.json``'s wall clock and call count.
10. **Arm 5's one-time costs** (``planning/07`` §8; reported apart, never per judgment) are one item per
    ``docs/spend-ledger.csv`` row of kind ``charge`` and provider ``gpu`` dated on or before the date of arm
    5's last reply, labelled ``"<date>: <the note's text before its first ' ('>"``; amounts are ``Decimal``.
    A later row never changes the rebuilt file.
11. **The teacher's score is written before arm 5 is run** (``reveal-teacher``), and arm 5's after
    (``reveal-fine``), each once, each beside Phase 3's files and never over them.

**Exit codes:** 0 matching (or nothing yet); 1 refused or different; 2 a usage error.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import statistics
import sys
import tomllib
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from typing import Any, cast

from nightingale_coxcomb import fetch
from nightingale_coxcomb.instrument import parser
from nightingale_coxcomb.instrument.alignment import (
    ALIGNMENT_V1,
    AlignmentMap,
    CallShape,
    MapError,
    check_map,
    load_map,
)
from nightingale_coxcomb.instrument.alignment import predictions as align
from nightingale_coxcomb.instrument.analysis import (
    AnalysisError,
    ArmFigures,
    analyse,
    floor_predictions,
)
from nightingale_coxcomb.instrument.comparisons import (
    GPT4,
    OPEN_BASE,
    OPEN_FINE_TUNED,
    TEACHER,
    ComparisonError,
    accuracy_counts,
    compare,
)
from nightingale_coxcomb.instrument.costs import (
    BatchTime,
    ClaudeCost,
    CostError,
    LocalTime,
    OneTimeCost,
    OneTimeCosts,
    Price,
    Usage,
    batch_time,
    claude_cost,
    local_time,
)
from nightingale_coxcomb.instrument.exclusions import (
    EXCLUSIONS_V2,
    Applied,
    ExclusionError,
    apply,
    load_exclusions,
)
from nightingale_coxcomb.instrument.intervals import (
    ALPHA_95,
    IntervalError,
    Redraws,
    interval,
    make_redraws,
)
from nightingale_coxcomb.instrument.labels import LABELS_ID, LabelFileError, Labels, load_labels
from nightingale_coxcomb.instrument.memorization import (
    MatchResult,
    MemorizationError,
    ProbeSummary,
    UnprobeableNote,
    match_continuation,
    probe_patients,
    split_note,
    summarize_probe,
)
from nightingale_coxcomb.instrument.request_builder import KINDS, Kind
from nightingale_coxcomb.instrument.results import (
    ArmResult,
    Identities,
    ResultsError,
    figure,
    results_bytes,
    serialize,
)
from nightingale_coxcomb.instrument.scorer import Scored, ScoringError, score
from nightingale_coxcomb.score import instrument_hashes, revision_of

EXIT_OK = 0
EXIT_FAILED = 1

SCHEMA_EXTRAS = "nightingale-coxcomb/eval-v1-extras/1"
TEST_SET = Path("benchmark/testset/testset-v1.jsonl")
PROMPT_DIR = Path("benchmark/prompts/matching-v1")
LOCK = Path("benchmark/lock.json")
OFFICIAL_RUNS = Path("benchmark/runs/official")
RESULTS = Path("benchmark/results/eval-v1.json")
EXTRAS = Path("benchmark/results/eval-v1-extras.json")
# Phase 4 Part 2: the teacher's score (the rule) and arm 5's (P2), each a results file and an extras file.
TEACHER_RESULTS = Path("benchmark/results/eval-v1-teacher.json")
TEACHER_EXTRAS = Path("benchmark/results/eval-v1-teacher-extras.json")
ARM5_RESULTS = Path("benchmark/results/eval-v1-arm5.json")
ARM5_EXTRAS = Path("benchmark/results/eval-v1-arm5-extras.json")
ADDENDUM_DIR = Path("benchmark/arm5")
STAGE_LOCK_DIR = Path("benchmark")
LEDGER = Path("docs/spend-ledger.csv")
SCHEMA_TEACHER_EXTRAS = "nightingale-coxcomb/eval-v1-teacher-extras/1"
SCHEMA_ARM5_EXTRAS = "nightingale-coxcomb/eval-v1-arm5-extras/1"
INSTRUMENT_DIR = Path(__file__).resolve().parent / "instrument"

# The device the base arm ran on (benchmark/export/record.md, read 2026-12-15).
DEVICE = "NVIDIA GeForce RTX 4050 Laptop GPU (6,141 MiB), Ollama 0.40.22, Windows, driven from WSL2"

# Result ID -> the official run whose replies it is (Phase 3 IMPLEMENTATION doc §4).
ARM_RUNS: Mapping[str, str] = {
    "claude-haiku-5-5": "eval-v1-haiku",
    "claude-sonnet-5-5": "eval-v1-sonnet",
    "claude-opus-5-5": "eval-v1-opus",
    OPEN_BASE: "eval-v1-base",
}
TEACHER_RUN = "eval-v1-teacher"
FINE_RUN = "eval-v1-fine"
FINE_MODEL = (
    "nc-qwen3.5-4b-fine"  # tests/test_assemble_part2.py keeps this equal to ``run/gate.FINE_MODEL``
)
HAIKU_RUNS = ("eval-v1-haiku", *(f"eval-v1-haiku-run{n}" for n in range(2, 6)))
PROBE_RUN = "eval-v1-probe"
TEST_CALLS = 210


class AssembleError(Exception):
    """An input does not fit what the assembly needs. Names IDs, paths and counts, never text."""


_EXPECTED = (
    OSError,
    fetch.CheckFailed,
    fetch.ManifestError,
    LabelFileError,
    ExclusionError,
    MapError,
    ScoringError,
    AnalysisError,
    ComparisonError,
    IntervalError,
    CostError,
    MemorizationError,
    ResultsError,
    parser.UnknownStop,
    AssembleError,
)


@dataclass(frozen=True)
class Paths:
    """Every file the assembly reads or writes, relative to the repo root by default."""

    manifest: Path = fetch.MANIFEST
    raw: Path = fetch.RAW
    exclusions: Path = EXCLUSIONS_V2
    alignment: Path = ALIGNMENT_V1
    test_set: Path = TEST_SET
    prompt_dir: Path = PROMPT_DIR
    lock: Path = LOCK
    runs: Path = OFFICIAL_RUNS
    instrument_dir: Path = INSTRUMENT_DIR
    results: Path = RESULTS
    extras: Path = EXTRAS
    # Phase 4 Part 2
    teacher_results: Path = TEACHER_RESULTS
    teacher_extras: Path = TEACHER_EXTRAS
    arm5_results: Path = ARM5_RESULTS
    arm5_extras: Path = ARM5_EXTRAS
    addendum_dir: Path = ADDENDUM_DIR
    stage_lock_dir: Path = STAGE_LOCK_DIR
    ledger: Path = LEDGER


# --- the test set ----------------------------------------------------------------------


@dataclass(frozen=True)
class TestCall:
    request_id: str
    patient_id: str
    nct_id: str
    kind: Kind
    criterion_count: int
    user: str


def read_test_set(path: Path) -> tuple[TestCall, ...]:
    """The test set's calls in the file's order. Refuses anything but 210 distinct, well-formed calls."""
    calls: list[TestCall] = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        try:
            record = json.loads(line)
            kind = record["kind"]
            count = record["criterion_count"]
            fields = [record[key] for key in ("request_id", "patient_id", "nct_id", "user")]
        except (ValueError, KeyError, TypeError) as error:
            raise AssembleError(
                f"line {number} of the test set is not a call ({error!r})"
            ) from error
        if kind not in KINDS or isinstance(count, bool) or not isinstance(count, int) or count < 0:
            raise AssembleError(f"line {number} of the test set: a bad kind or criterion count")
        if not all(isinstance(value, str) and value for value in fields):
            raise AssembleError(f"line {number} of the test set: a text field is not a string")
        request_id, patient_id, nct_id, user = fields
        calls.append(TestCall(request_id, patient_id, nct_id, cast(Kind, kind), count, user))
    ids = [call.request_id for call in calls]
    if len(ids) != TEST_CALLS or len(set(ids)) != TEST_CALLS:
        raise AssembleError(f"the test set holds {len(set(ids))} distinct calls, not {TEST_CALLS}")
    return tuple(calls)


def _numbered_sentences(text: str, patient: str) -> list[str]:
    """The sentences of a numbered note, ``0. ...\n1. ...``, cut **at each next number**, not at each line
    break: a sentence may hold a line break of its own (a TREC note does). Sentence k runs from just after
    ``"k. "`` to the next ``"\n{k+1}. "``, or to the end."""
    if not text.startswith("0. "):
        raise AssembleError(f"{patient}: the note does not begin with sentence 0")
    sentences: list[str] = []
    start, index = len("0. "), 0
    while True:
        marker = f"\n{index + 1}. "
        cut = text.find(marker, start)
        sentence = text[start:] if cut < 0 else text[start:cut]
        if not sentence:
            raise AssembleError(f"{patient}: note sentence {index} is empty")
        sentences.append(sentence)
        if cut < 0:
            return sentences
        start, index = cut + len(marker), index + 1


def notes_from_prompts(
    users: Mapping[str, Sequence[str]], template: str, consent: str
) -> dict[str, tuple[str, ...]]:
    """Each patient's note as the prompts show it: its numbered sentences, numbers removed, **less the
    consent sentence** NIH's pipeline appends (it is the last numbered line of every note, and it is not the
    patient's). ``users`` maps a patient to the user messages of its calls; all of them must hold the same
    note. Used by the probe (``run/probe.py``) and by the scoring of its replies, so the two cannot differ.
    """
    head, separator, rest = template.partition("{patient}")
    after, separator_2, _ = rest.partition("{trial}")
    if not separator or not separator_2 or not after:
        raise AssembleError("the user template has no {patient} and {trial} slots in that order")
    consent = consent.strip()
    notes: dict[str, tuple[str, ...]] = {}
    for patient, messages in users.items():
        found: set[tuple[str, ...]] = set()
        for message in messages:
            if not message.startswith(head):
                raise AssembleError(f"{patient}: a prompt does not begin as the template does")
            end = message.find(after, len(head))
            if end < 0:
                raise AssembleError(f"{patient}: a prompt has no end to its note")
            sentences = _numbered_sentences(message[len(head) : end], patient)
            if len(sentences) < 2 or sentences[-1] != consent:
                raise AssembleError(f"{patient}: the note does not end with the consent sentence")
            found.add(tuple(sentences[:-1]))
        if len(found) != 1:
            raise AssembleError(f"{patient}: its calls show {len(found)} different notes, not 1")
        notes[patient] = found.pop()
    return notes


# --- the records ------------------------------------------------------------------------


def _read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_bytes())
    except ValueError as error:
        raise AssembleError(f"{path} is not JSON: {error}") from error
    if not isinstance(value, dict):
        raise AssembleError(f"{path} is not a JSON object")
    return value


def _reply_record(
    folder: Path,
    request_id: str,
    lock_sha256: str,
    model: str,
    stage_lock_sha256: str | None = None,
) -> dict[str, Any]:
    path = folder / f"{request_id}.reply.json"
    if not path.is_file():
        raise AssembleError(
            f"{folder.name}: {request_id} has no reply record: the run is not complete"
        )
    record = _read_json(path)
    provenance = record.get("provenance")
    if not isinstance(provenance, dict):
        raise AssembleError(f"{path}: no provenance")
    if provenance.get("lock_sha256") != lock_sha256:
        raise AssembleError(f"{path}: its lock hash is not eval-v1's")
    if record.get("request_id") != request_id:
        raise AssembleError(f"{path}: it names another request")
    if (
        stage_lock_sha256 is not None
        and provenance.get("addendum_lock_sha256") != stage_lock_sha256
    ):
        raise AssembleError(f"{path}: its arm-5 stage lock hash is not the current stage lock's")
    if provenance.get("requested_model") != model:
        raise AssembleError(f"{path}: it asked another model than its run's")
    return record


def is_other_model(record: Mapping[str, Any]) -> bool:
    provenance = record["provenance"]
    return bool(
        record.get("outcome") == "reply"
        and provenance.get("answering_model") != provenance.get("requested_model")
    )


def view_of(record: Mapping[str, Any]) -> parser.ReplyView:
    """Rule 2: what the frozen parser reads from one official reply record."""
    if record.get("outcome") == "no reply" or is_other_model(record):
        return parser.NO_REPLY
    reply = record.get("reply")
    if record.get("outcome") != "reply" or not isinstance(reply, dict):
        raise AssembleError(f"{record.get('request_id')}: neither a reply nor a 'no reply' record")
    if record["provenance"].get("backend") == "ollama":
        return parser.ollama_view(reply)
    return parser.anthropic_view(reply)


@dataclass
class RunRead:
    """One run folder read: each call's parsed answer, and what the costs, times and extras need."""

    run_id: str
    parsed: dict[str, parser.ParsedCall] = field(default_factory=dict)
    usages: list[Usage] = field(default_factory=list)
    call_seconds: list[float] = field(default_factory=list)
    raw_seconds: list[float] = field(
        default_factory=list
    )  # each Ollama reply's recorded seconds, whole
    loads: list[float] = field(default_factory=list)
    thinking: list[int] = field(default_factory=list)
    visible: list[int] = field(default_factory=list)
    eval_counts: list[int] = field(default_factory=list)
    prompt_counts: list[int] = field(default_factory=list)
    no_reply: int = 0
    other_model: int = 0
    attempts: int = 0
    batches: list[tuple[str, float]] = field(default_factory=list)
    prices: list[Any] = field(default_factory=list)  # each submitted Batch's recorded prices


def _count(value: object, where: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise AssembleError(f"{where}: {value!r} is not a whole number of tokens")
    return value


def _seconds_between(start: str, end: str, where: str) -> float:
    try:
        started = datetime.fromisoformat(start.replace("Z", "+00:00"))
        ended = datetime.fromisoformat(end.replace("Z", "+00:00"))
    except ValueError as error:
        raise AssembleError(f"{where}: a Batch time cannot be read") from error
    seconds = (ended - started).total_seconds()
    if seconds < 0:
        raise AssembleError(f"{where}: the Batch ended before it was created")
    return seconds


@dataclass(frozen=True)
class StageExpect:
    """Rule 8: what a Part 2 run's records must carry beyond ``lock.json``'s hash: the SHA-256 of the arm's
    highest stage lock, and the Ollama version and model digest every answered reply names."""

    stage_lock_sha256: str
    ollama_version: str
    model_digest: str


def read_run(
    folder: Path,
    calls: Sequence[TestCall],
    lock_sha256: str,
    model: str,
    expect: StageExpect | None = None,
) -> RunRead:
    """Rules 1-5 (and 8, given ``expect``) over one run folder: every call's record, parsed; usages, times
    and counts collected."""
    if not folder.is_dir():
        raise AssembleError(f"no run folder {folder}")
    read = RunRead(folder.name)
    wrong_identity: list[str] = []
    for call in calls:
        record = _reply_record(
            folder,
            call.request_id,
            lock_sha256,
            model,
            None if expect is None else expect.stage_lock_sha256,
        )
        read.parsed[call.request_id] = parser.parse(
            view_of(record), kind=call.kind, criterion_count=call.criterion_count
        )
        if record.get("outcome") == "no reply":
            read.no_reply += 1
            continue
        other = is_other_model(record)
        read.other_model += other
        reply, provenance = record["reply"], record["provenance"]
        where = f"{folder.name}/{call.request_id}"
        if expect is not None:
            part = provenance.get("ollama") or {}
            if (
                part.get("version") != expect.ollama_version
                or part.get("model_digest") != expect.model_digest
            ):
                wrong_identity.append(call.request_id)
        if provenance.get("backend") == "ollama":
            load_ns = _count(reply.get("load_duration", 0), f"{where} load_duration")
            seconds = provenance.get("seconds")
            if not isinstance(seconds, int | float) or isinstance(seconds, bool):
                raise AssembleError(f"{where}: no call seconds")
            own = float(seconds) - load_ns / 1e9
            if own < 0:
                raise AssembleError(f"{where}: its load took longer than the call")
            read.call_seconds.append(own)
            read.raw_seconds.append(float(seconds))
            read.loads.append(load_ns / 1e9)
            if not other:
                read.eval_counts.append(_count(reply.get("eval_count"), f"{where} eval_count"))
                read.prompt_counts.append(
                    _count(reply.get("prompt_eval_count"), f"{where} prompt_eval_count")
                )
            continue
        usage = reply.get("usage")
        if not isinstance(usage, dict):
            raise AssembleError(f"{where}: no usage")
        output = _count(usage.get("output_tokens"), f"{where} output_tokens")
        read.usages.append(
            Usage(
                input_tokens=_count(usage.get("input_tokens"), f"{where} input_tokens"),
                output_tokens=output,
                cache_read_tokens=_count(usage.get("cache_read_input_tokens") or 0, where),
                cache_write_tokens=_count(usage.get("cache_creation_input_tokens") or 0, where),
            )
        )
        details = usage.get("output_tokens_details")
        if not isinstance(details, dict) or "thinking_tokens" not in details:
            raise AssembleError(
                f"{where}: its usage has no thinking count (the pilot required one too)"
            )
        thinking = _count(details["thinking_tokens"], f"{where} thinking_tokens")
        if thinking > output:
            raise AssembleError(f"{where}: more thinking tokens than output tokens")
        if not other:
            read.thinking.append(thinking)
            read.visible.append(output - thinking)
    if wrong_identity:
        raise AssembleError(
            f"{folder.name}: {len(wrong_identity)} replies were answered under another Ollama version or "
            f"model digest than the stages name (first: {wrong_identity[0]})"
        )
    read.attempts = len(list(folder.glob("*.attempt-*.json")))
    for path in sorted(folder.glob("batch-*.json")):
        if not path.name.endswith(".collected.json"):
            read.prices.append(_read_json(path).get("prices"))
    for path in sorted(folder.glob("batch-*.collected.json")):
        collected = _read_json(path)
        start, end = collected.get("batch_created_utc"), collected.get("batch_ended_utc")
        if not isinstance(start, str) or not isinstance(end, str):
            raise AssembleError(f"{path}: the Batch's times were not recorded")
        read.batches.append(
            (str(collected.get("batch_id")), _seconds_between(start, end, str(path)))
        )
    return read


# --- prices -----------------------------------------------------------------------------


def recorded_prices(read: RunRead, model: str) -> tuple[Price, Price, dict[str, Any]]:
    """Rule 4: (Batch price, standard price, the record) for one Claude run, from the prices its Batches
    recorded at submit. Refused unless every Batch recorded them, for this model, all the same."""
    if not read.prices or any(entry is None for entry in read.prices):
        raise AssembleError(f"{read.run_id}: a Batch recorded no prices at submit")
    if any(entry != read.prices[0] for entry in read.prices):
        raise AssembleError(f"{read.run_id}: its Batches recorded different prices")
    entry = read.prices[0]
    try:
        if entry["model"] != model:
            raise AssembleError(f"{read.run_id}: its Batches recorded another model's prices")
        rates = entry["prices"]
        batch = Price(Decimal(rates["batch"]["input"]), Decimal(rates["batch"]["output"]))
        standard = Price(Decimal(rates["standard"]["input"]), Decimal(rates["standard"]["output"]))
    except (KeyError, TypeError, ValueError, ArithmeticError) as error:
        raise AssembleError(
            f"{read.run_id}: its recorded prices cannot be read ({error!r})"
        ) from error
    return batch, standard, entry


# --- the probe ----------------------------------------------------------------------------


def read_probe(
    folder: Path, notes: Mapping[str, Sequence[str]], lock_sha256: str, local: Mapping[str, str]
) -> tuple[ProbeSummary, dict[str, str]]:
    """Rule 6: the summary over the sampled patients, and the sampled patients not counted, with why.

    ``local`` is ``lock.json``'s ``local`` block: the model, its digest and Ollama's version."""
    sampled = probe_patients(sorted(notes))
    results: dict[str, MatchResult | None] = {}
    unanswered: dict[str, str] = {}
    for patient in sampled:
        try:
            given, held_back = split_note(notes[patient])
        except UnprobeableNote:
            results[patient] = None
            continue
        request = _read_json(folder / f"{patient}.probe-request.json")
        if request.get("body", {}).get("prompt") != " ".join(given):
            raise AssembleError(f"{patient}: the probe sent another first half than the frozen cut")
        record = _read_json(folder / f"{patient}.probe-reply.json")
        provenance = record.get("provenance", {})
        if provenance.get("lock_sha256") != lock_sha256:
            raise AssembleError(f"{patient}: the probe reply's lock hash is not eval-v1's")
        if provenance.get("requested_model") != local["base_model"]:
            raise AssembleError(f"{patient}: the probe asked another model than lock.json's")
        ollama = provenance.get("ollama") or {}
        why = None
        if record.get("outcome") == "no reply":
            why = "no reply after every attempt"
        elif provenance.get("answering_model") != provenance.get("requested_model"):
            why = "answered by another model"
        elif (
            ollama.get("version") != local["ollama_version"]
            or ollama.get("model_digest") != local["base_digest"]
        ):
            why = "answered under another Ollama version or model digest"
        if why is not None:
            results[patient] = None
            unanswered[patient] = why
            continue
        text = record.get("reply", {}).get("response")
        if not isinstance(text, str):
            raise AssembleError(f"{patient}: the probe reply has no response text")
        results[patient] = match_continuation(text, held_back)
    return summarize_probe(sampled, results), unanswered


# --- the build ------------------------------------------------------------------------------


@dataclass(frozen=True)
class Built:
    results: bytes
    extras: bytes


def _tokens(values: Sequence[int]) -> dict[str, object]:
    if not values:
        return {"replies": 0, "mean": None, "median": None, "largest": None}
    return {
        "replies": len(values),
        "mean": statistics.fmean(values),
        "median": float(statistics.median(values)),
        "largest": max(values),
    }


def _label_url(manifest: Path) -> str:
    for entry in fetch.load_manifest(manifest):
        if entry.id == LABELS_ID:
            return entry.url
    raise AssembleError(f"no input with id {LABELS_ID!r} in {manifest}")


@dataclass(frozen=True)
class _Setup:
    """What every scoring starts from: the lock's hash and ``local`` block, the test set, the label file with
    the exclusions applied, the one set of re-draws and N."""

    lock_sha256: str
    local: Mapping[str, Any]
    calls: tuple[TestCall, ...]
    data: Labels
    applied: Applied
    alignment_map: AlignmentMap
    redraws: Redraws
    n: int


def _setup(paths: Paths) -> _Setup:
    lock_bytes = paths.lock.read_bytes()
    try:
        local = json.loads(lock_bytes)["local"]
        local["base_model"]
    except (ValueError, KeyError, TypeError) as error:
        raise AssembleError(f"{paths.lock}: no readable local block ({error!r})") from error
    calls = read_test_set(paths.test_set)
    data = load_labels(paths.manifest, paths.raw)
    exclusions = load_exclusions(paths.exclusions)
    alignment_map = load_map(paths.alignment)
    check_map(
        alignment_map,
        data.judgments,
        exclusions,
        [CallShape(c.request_id, c.patient_id, c.nct_id, c.kind, c.criterion_count) for c in calls],
    )
    applied = apply(data.judgments, exclusions)
    redraws = make_redraws({judgment.patient_id for judgment in applied.kept})
    return _Setup(
        hashlib.sha256(lock_bytes).hexdigest(),
        local,
        calls,
        data,
        applied,
        alignment_map,
        redraws,
        len(applied.kept),
    )


def build(paths: Paths | None = None) -> Built:
    """Score every official run and return both files' bytes. Reads files; writes nothing."""
    paths = paths or Paths()
    setup = _setup(paths)
    lock_sha256, local, calls, data = setup.lock_sha256, setup.local, setup.calls, setup.data
    applied, alignment_map, redraws, n = setup.applied, setup.alignment_map, setup.redraws, setup.n
    models = {result_id: result_id for result_id in ARM_RUNS}
    models[OPEN_BASE] = str(local["base_model"])

    def scored_run(run_id: str, model: str) -> tuple[RunRead, tuple[Scored, ...]]:
        read = read_run(paths.runs / run_id, calls, lock_sha256, model)
        return read, score(applied.kept, align(alignment_map, read.parsed))

    reads: dict[str, RunRead] = {}
    scored: dict[str, tuple[Scored, ...]] = {}
    for result_id, run_id in ARM_RUNS.items():
        reads[result_id], scored[result_id] = scored_run(run_id, models[result_id])
    kept_ids = {judgment.annotation_id for judgment in applied.kept}
    scored[GPT4] = score(applied.kept, [p for p in data.gpt4 if p.annotation_id in kept_ids])

    results: dict[str, ArmResult] = {}
    for result_id, rows in scored.items():
        figures = analyse(rows, redraws)
        if result_id == GPT4:
            results[result_id] = ArmResult(figures)
        elif result_id == OPEN_BASE:
            read = reads[result_id]
            load = max(read.loads) if read.loads else 0.0
            time: LocalTime | BatchTime = local_time(read.call_seconds, load, DEVICE, n)
            results[result_id] = ArmResult(figures, time=time)
        else:
            read = reads[result_id]
            batch, standard, _ = recorded_prices(read, result_id)
            cost: ClaudeCost = claude_cost(read.usages, batch, standard, n)
            time = batch_time([seconds for _, seconds in read.batches])
            results[result_id] = ArmResult(figures, cost=cost, time=time)
    floor = interval(
        accuracy_counts(score(applied.kept, floor_predictions(applied.kept)), redraws),
        redraws,
        ALPHA_95,
    )
    comparisons = compare(scored, redraws)

    users: dict[str, list[str]] = {}
    for call in calls:
        users.setdefault(call.patient_id, []).append(call.user)
    template = (paths.prompt_dir / "user.txt").read_text(encoding="utf-8")
    consent = (paths.prompt_dir / "consent.txt").read_text(encoding="utf-8")
    notes = notes_from_prompts(users, template, consent)
    probe, unanswered = read_probe(paths.runs / PROBE_RUN, notes, lock_sha256, local)

    identities = Identities(
        labels_id=LABELS_ID,
        labels_revision=revision_of(_label_url(paths.manifest)),
        labels_sha256=data.sha256,
        instrument=instrument_hashes(paths.instrument_dir),
    )
    results_body = results_bytes(
        identities, applied, redraws, results, floor, comparisons, memorization=probe
    )

    # The extras (rule 7, D4).
    haiku: list[tuple[str, tuple[Scored, ...]]] = [("eval-v1-haiku", scored["claude-haiku-5-5"])]
    for run_id in HAIKU_RUNS[1:]:
        reads[run_id], rows = scored_run(run_id, "claude-haiku-5-5")
        haiku.append((run_id, rows))
    accuracies = [analyse(rows, redraws).accuracy for _, rows in haiku]
    estimates = [value.estimate for value in accuracies]
    if any(value is None for value in estimates):
        raise AssembleError("a Haiku run has no accuracy estimate")
    agree = sum(
        1
        for verdicts in zip(
            *([row.verdict == "correct" for row in rows] for _, rows in haiku), strict=True
        )
        if len(set(verdicts)) == 1
    )
    extras = {
        "schema": SCHEMA_EXTRAS,
        "n": n,
        "haiku_runs": {
            "runs": [
                {"run_id": run_id, "accuracy": figure(value)}
                for (run_id, _), value in zip(haiku, accuracies, strict=True)
            ],
            "range": max(cast(list[float], estimates)) - min(cast(list[float], estimates)),
            "all_agree": {"count": agree, "of": n, "value": agree / n},
        },
        "tokens": {
            result_id: (
                {
                    "eval_count": _tokens(reads[result_id].eval_counts),
                    "largest_prompt_eval_count": max(reads[result_id].prompt_counts, default=None),
                }
                if result_id == OPEN_BASE
                else {
                    "thinking": _tokens(reads[result_id].thinking),
                    "visible": _tokens(reads[result_id].visible),
                }
            )
            for result_id in ARM_RUNS
        },
        "runs": {
            read.run_id: {
                "batches": [{"batch_id": bid, "seconds": seconds} for bid, seconds in read.batches],
                "failed_attempts": read.attempts,
                "no_reply": read.no_reply,
                "reply_from_another_model": read.other_model,
                "prices": read.prices[0] if read.prices else None,
            }
            for read in reads.values()
        },
        "probe_not_counted": unanswered,
    }
    return Built(results=results_body, extras=serialize(extras))


# --- Phase 4 Part 2: the teacher's score and arm 5's --------------------------------------------------------


@dataclass(frozen=True)
class Stages:
    """The addendum values a Part 2 scoring needs, each read from its TOML with ``tomllib`` (this module
    imports neither ``arm5/`` nor ``run/``), and the SHA-256 of the highest stage lock of each stage."""

    teacher_model: str
    teacher_ollama_version: str
    teacher_digest: str
    teacher_parallel: int
    card: dict[str, Any]  # stage 2's [card]
    stage2_lock_sha256: str
    fine_digest: str | None = None
    stage3: dict[str, Any] | None = None  # stage 3's whole table
    stage3_lock_sha256: str | None = None


def _toml(path: Path) -> dict[str, Any]:
    try:
        return tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise AssembleError(f"cannot read the addendum {path}: {error}") from error


def _pick(table: Any, *keys: str) -> Any:
    """``table[k1][k2]...``, or an ``AssembleError`` naming the path: a missing value is never defaulted."""
    found = table
    try:
        for key in keys:
            found = found[key]
    except (KeyError, TypeError) as error:
        raise AssembleError(f"the addendum has no {'.'.join(keys)}") from error
    return found


def stage_lock_path(directory: Path, stage: int) -> Path:
    """The highest-numbered ``lock-arm5-<stage>[-<n>].json`` in ``directory`` (the numbers run 1, 2, ...
    without a gap), as ``run/lock_arm5.current`` finds it; a test keeps the two equal."""
    numbers: list[int] = []
    for path in directory.glob("lock-arm5-*.json") if directory.is_dir() else []:
        match = re.fullmatch(r"lock-arm5-(\d+)(?:-(\d+))?\.json", path.name)
        if match is None or (match[2] is not None and int(match[2]) < 2):
            raise AssembleError(f"{path.name} is not an arm-5 lock's name")
        if int(match[1]) == stage:
            numbers.append(1 if match[2] is None else int(match[2]))
    numbers.sort()
    if not numbers or numbers != list(range(1, len(numbers) + 1)):
        raise AssembleError(f"stage {stage} has no arm-5 lock, or its locks have a gap: {numbers}")
    last = numbers[-1]
    return directory / (
        f"lock-arm5-{stage}.json" if last == 1 else f"lock-arm5-{stage}-{last}.json"
    )


def _stage_lock_sha256(directory: Path, stage: int) -> str:
    path = stage_lock_path(directory, stage)
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError as error:
        raise AssembleError(f"cannot read {path}: {error}") from error


def read_stages(paths: Paths, *, fine: bool) -> Stages:
    """Stages 1 and 2 (and 3 for arm 5), with the highest locks' hashes. Nothing is defaulted."""
    one = _toml(paths.addendum_dir / "addendum-1.toml")
    two = _toml(paths.addendum_dir / "addendum-2.toml")
    parallel = _pick(two, "teacher", "parallel")
    card = _pick(two, "card")
    if isinstance(parallel, bool) or not isinstance(parallel, int) or parallel < 1:
        raise AssembleError("addendum-2.toml's teacher.parallel is not a positive whole number")
    teacher = Stages(
        teacher_model=str(_pick(one, "teacher", "model")),
        teacher_ollama_version=str(_pick(one, "teacher", "ollama_version")),
        teacher_digest=str(_pick(two, "teacher", "ollama_manifest_digest")),
        teacher_parallel=parallel,
        card=dict(card),
        stage2_lock_sha256=_stage_lock_sha256(paths.stage_lock_dir, 2),
    )
    if not fine:
        return teacher
    three = _toml(paths.addendum_dir / "addendum-3.toml")
    return replace(
        teacher,
        fine_digest=str(_pick(three, "ollama_manifest_digest")),
        stage3={key: value for key, value in three.items() if key != "stage"},
        stage3_lock_sha256=_stage_lock_sha256(paths.stage_lock_dir, 3),
    )


def _teacher_run(paths: Paths, setup: _Setup, stages: Stages) -> tuple[RunRead, tuple[Scored, ...]]:
    read = read_run(
        paths.runs / TEACHER_RUN,
        setup.calls,
        setup.lock_sha256,
        stages.teacher_model,
        StageExpect(
            stages.stage2_lock_sha256, stages.teacher_ollama_version, stages.teacher_digest
        ),
    )
    return read, score(setup.applied.kept, align(setup.alignment_map, read.parsed))


def _fine_run(paths: Paths, setup: _Setup, stages: Stages) -> tuple[RunRead, tuple[Scored, ...]]:
    if stages.fine_digest is None or stages.stage3_lock_sha256 is None:
        raise AssembleError("arm 5 needs stage 3")
    read = read_run(
        paths.runs / FINE_RUN,
        setup.calls,
        setup.lock_sha256,
        FINE_MODEL,
        StageExpect(
            stages.stage3_lock_sha256, str(setup.local["ollama_version"]), stages.fine_digest
        ),
    )
    return read, score(setup.applied.kept, align(setup.alignment_map, read.parsed))


def _base_run(paths: Paths, setup: _Setup) -> tuple[RunRead, tuple[Scored, ...]]:
    read = read_run(
        paths.runs / ARM_RUNS[OPEN_BASE],
        setup.calls,
        setup.lock_sha256,
        str(setup.local["base_model"]),
    )
    return read, score(setup.applied.kept, align(setup.alignment_map, read.parsed))


def _local_arm(read: RunRead, figures: ArmFigures, setup: _Setup, *, timed: bool) -> ArmResult:
    """A local arm's result. ``timed``: its ``LocalTime`` on ``DEVICE`` (a run sent one call at a time);
    the teacher's is ``None`` (rule 9)."""
    if not timed:
        return ArmResult(figures)
    load = max(read.loads) if read.loads else 0.0
    return ArmResult(figures, time=local_time(read.call_seconds, load, DEVICE, setup.n))


def _identities(paths: Paths, setup: _Setup) -> Identities:
    return Identities(
        labels_id=LABELS_ID,
        labels_revision=revision_of(_label_url(paths.manifest)),
        labels_sha256=setup.data.sha256,
        instrument=instrument_hashes(paths.instrument_dir),
    )


def _floor(setup: _Setup) -> Any:
    return interval(
        accuracy_counts(
            score(setup.applied.kept, floor_predictions(setup.applied.kept)), setup.redraws
        ),
        setup.redraws,
        ALPHA_95,
    )


def _counts(read: RunRead) -> dict[str, object]:
    return {
        "failed_attempts": read.attempts,
        "no_reply": read.no_reply,
        "reply_from_another_model": read.other_model,
    }


def _local_tokens(read: RunRead) -> dict[str, object]:
    return {
        "eval_count": _tokens(read.eval_counts),
        "largest_prompt_eval_count": max(read.prompt_counts, default=None),
    }


def _invocations(folder: Path) -> list[dict[str, object]]:
    """Every ``invocation-<n>.json``: its wall clock and call counts, in order (``run_ollama_parallel``)."""
    found: list[tuple[int, dict[str, object]]] = []
    for path in folder.glob("invocation-*.json"):
        match = re.fullmatch(r"invocation-(\d+)\.json", path.name)
        if match is None:
            continue
        record = _read_json(path)
        keys = ("n", "parallel", "seconds", "sent", "skipped", "no_reply", "ended_by")
        if any(key not in record for key in keys):
            raise AssembleError(f"{path}: not an invocation record")
        found.append((int(match[1]), {key: record[key] for key in keys}))
    found.sort(key=lambda item: item[0])
    return [item for _, item in found]


def _teacher_facts(read: RunRead, stages: Stages, folder: Path) -> dict[str, object]:
    """Rule 9, and the teacher's tokens, counts and rental card, for either extras file."""
    return {
        "model": stages.teacher_model,
        "ollama_version": stages.teacher_ollama_version,
        "ollama_manifest_digest": stages.teacher_digest,
        "tokens": _local_tokens(read),
        "run": _counts(read),
        "timing": {
            "label": f"under parallel load (P = {stages.teacher_parallel})",
            "parallel": stages.teacher_parallel,
            "answered_call_seconds": _tokens_float(read.raw_seconds),
            "invocations": _invocations(folder),
        },
        "card": {
            key: (Decimal(str(value)) if key == "price_usd_per_hour" else value)
            for key, value in sorted(stages.card.items())
        },
    }


def _tokens_float(values: Sequence[float]) -> dict[str, object]:
    if not values:
        return {"replies": 0, "mean": None, "median": None, "largest": None}
    return {
        "replies": len(values),
        "mean": statistics.fmean(values),
        "median": float(statistics.median(values)),
        "largest": max(values),
    }


def build_teacher(paths: Paths | None = None) -> Built:
    """The teacher-beats-base rule's scoring (``planning/07`` §10.7): the base arm and the teacher, scored on
    the same kept judgments and re-draws as ``build()``. ``compare`` computes the rule; no GPT-4, no
    memorization, no other arm. Reads files; writes nothing."""
    paths = paths or Paths()
    setup = _setup(paths)
    stages = read_stages(paths, fine=False)
    base_read, base_rows = _base_run(paths, setup)
    teacher_read, teacher_rows = _teacher_run(paths, setup, stages)
    scored = {OPEN_BASE: base_rows, TEACHER: teacher_rows}
    results = {
        OPEN_BASE: _local_arm(base_read, analyse(base_rows, setup.redraws), setup, timed=True),
        TEACHER: _local_arm(teacher_read, analyse(teacher_rows, setup.redraws), setup, timed=False),
    }
    comparisons = compare(scored, setup.redraws)
    body = results_bytes(
        _identities(paths, setup),
        setup.applied,
        setup.redraws,
        results,
        _floor(setup),
        comparisons,
        memorization=None,
    )
    extras = {
        "schema": SCHEMA_TEACHER_EXTRAS,
        "n": setup.n,
        "base": {"tokens": _local_tokens(base_read), "run": _counts(base_read)},
        "teacher": _teacher_facts(teacher_read, stages, paths.runs / TEACHER_RUN),
    }
    return Built(results=body, extras=serialize(extras))


def _one_time_costs(ledger: Path, until: str) -> OneTimeCosts:
    """Rule 10: one item per ``gpu`` ``charge`` row of the ledger dated on or before ``until`` (a date)."""
    try:
        with ledger.open(encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
    except OSError as error:
        raise AssembleError(f"cannot read the ledger {ledger}: {error}") from error
    items: list[OneTimeCost] = []
    for row in rows:
        if row.get("kind") != "charge" or row.get("provider") != "gpu":
            continue
        day = row.get("date") or ""
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", day):
            raise AssembleError(f"{ledger}: a gpu charge row has the date {day!r}")
        if day > until:
            continue
        try:
            amount = Decimal(row.get("amount_usd") or "")
        except ArithmeticError as error:
            raise AssembleError(
                f"{ledger}: a gpu charge row on {day} has no readable amount"
            ) from error
        note = row.get("note") or ""
        items.append(OneTimeCost(f"{day}: {note.split(' (', 1)[0]}", amount))
    if not items:
        raise AssembleError(
            f"{ledger} has no gpu charge row on or before {until}: arm 5's one-time costs"
        )
    return OneTimeCosts(tuple(items))


def _last_reply_day(folder: Path) -> str:
    """The date of the latest ``started_utc`` among a run's records (the run's last reply)."""
    days = []
    for path in sorted(folder.glob("*.reply.json")):
        started = _read_json(path).get("provenance", {}).get("started_utc")
        if not isinstance(started, str) or not re.match(r"\d{4}-\d{2}-\d{2}T", started):
            raise AssembleError(f"{path}: no readable started_utc")
        days.append(started[:10])
    if not days:
        raise AssembleError(f"{folder} has no reply record")
    return max(days)


def build_arm5(paths: Paths | None = None) -> Built:
    """Arm 5's scoring: everything ``build()`` scores, plus the teacher and ``open-fine-tuned``. ``compare``
    over all of them gives P1-P3, the secondaries (the teacher against arm 5 among them) and the rule. Arm 5's
    one-time costs (rule 10) are carried apart. Reads files; writes nothing."""
    paths = paths or Paths()
    setup = _setup(paths)
    stages = read_stages(paths, fine=True)
    models = {result_id: result_id for result_id in ARM_RUNS}
    models[OPEN_BASE] = str(setup.local["base_model"])
    reads: dict[str, RunRead] = {}
    scored: dict[str, tuple[Scored, ...]] = {}
    for result_id, run_id in ARM_RUNS.items():
        reads[result_id] = read_run(
            paths.runs / run_id, setup.calls, setup.lock_sha256, models[result_id]
        )
        scored[result_id] = score(
            setup.applied.kept, align(setup.alignment_map, reads[result_id].parsed)
        )
    kept_ids = {judgment.annotation_id for judgment in setup.applied.kept}
    scored[GPT4] = score(
        setup.applied.kept, [p for p in setup.data.gpt4 if p.annotation_id in kept_ids]
    )
    teacher_read, scored[TEACHER] = _teacher_run(paths, setup, stages)
    fine_read, scored[OPEN_FINE_TUNED] = _fine_run(paths, setup, stages)

    results: dict[str, ArmResult] = {}
    for result_id, rows in scored.items():
        figures = analyse(rows, setup.redraws)
        if result_id == GPT4:
            results[result_id] = ArmResult(figures)
        elif result_id == TEACHER:
            results[result_id] = _local_arm(teacher_read, figures, setup, timed=False)
        elif result_id in (OPEN_BASE, OPEN_FINE_TUNED):
            read = reads[OPEN_BASE] if result_id == OPEN_BASE else fine_read
            result = _local_arm(read, figures, setup, timed=True)
            if result_id == OPEN_FINE_TUNED:
                costs = _one_time_costs(paths.ledger, _last_reply_day(paths.runs / FINE_RUN))
                result = ArmResult(result.figures, time=result.time, one_time_costs=costs)
            results[result_id] = result
        else:
            batch, standard, _ = recorded_prices(reads[result_id], result_id)
            results[result_id] = ArmResult(
                figures,
                cost=claude_cost(reads[result_id].usages, batch, standard, setup.n),
                time=batch_time([seconds for _, seconds in reads[result_id].batches]),
            )
    comparisons = compare(scored, setup.redraws)

    users: dict[str, list[str]] = {}
    for call in setup.calls:
        users.setdefault(call.patient_id, []).append(call.user)
    notes = notes_from_prompts(
        users,
        (paths.prompt_dir / "user.txt").read_text(encoding="utf-8"),
        (paths.prompt_dir / "consent.txt").read_text(encoding="utf-8"),
    )
    probe, _ = read_probe(paths.runs / PROBE_RUN, notes, setup.lock_sha256, setup.local)
    body = results_bytes(
        _identities(paths, setup),
        setup.applied,
        setup.redraws,
        results,
        _floor(setup),
        comparisons,
        memorization=probe,
    )
    extras = {
        "schema": SCHEMA_ARM5_EXTRAS,
        "n": setup.n,
        "teacher": _teacher_facts(teacher_read, stages, paths.runs / TEACHER_RUN),
        "fine": {
            "model": FINE_MODEL,
            "ollama_version": str(setup.local["ollama_version"]),
            "tokens": _local_tokens(fine_read),
            "run": _counts(fine_read),
            "stage3": stages.stage3,
        },
    }
    return Built(results=body, extras=serialize(extras))


# --- the modes ------------------------------------------------------------------------------


def _write_pair(pair: tuple[tuple[Path, bytes], tuple[Path, bytes]]) -> int:
    for path, body in pair:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as handle:
            handle.write(body)
        print(f"assemble: wrote {path} ({len(body):,} bytes)")
    return EXIT_OK


def run_write(paths: Paths) -> int:
    for path in (paths.results, paths.extras):
        if path.exists():
            raise AssembleError(f"{path} already exists: the official results are written once")
    built = build(paths)
    return _write_pair(((paths.results, built.results), (paths.extras, built.extras)))


def run_write_teacher(paths: Paths) -> int:
    """``reveal-teacher``: the teacher's pair, once (neither file may exist)."""
    for path in (paths.teacher_results, paths.teacher_extras):
        if path.exists():
            raise AssembleError(f"{path} already exists: the teacher's score is written once")
    built = build_teacher(paths)
    return _write_pair(
        ((paths.teacher_results, built.results), (paths.teacher_extras, built.extras))
    )


def run_write_arm5(paths: Paths) -> int:
    """``reveal-fine``: arm 5's pair, once (neither file may exist)."""
    for path in (paths.arm5_results, paths.arm5_extras):
        if path.exists():
            raise AssembleError(f"{path} already exists: arm 5's score is written once")
    built = build_arm5(paths)
    return _write_pair(((paths.arm5_results, built.results), (paths.arm5_extras, built.extras)))


def _check_files(pair: tuple[tuple[Path, bytes], tuple[Path, bytes]]) -> bool:
    """Each file against its fresh bytes; prints a line each. True if any failed."""
    failed = False
    for path, body in pair:
        try:
            committed = path.read_bytes()
        except OSError as error:
            print(f"assemble check FAILED: {path} cannot be read ({error})", file=sys.stderr)
            failed = True
            continue
        if committed != body:
            print(f"assemble check FAILED: {path} differs from a fresh build", file=sys.stderr)
            failed = True
            continue
        print(f"assemble check: {path} matches ({len(body):,} bytes)")
    return failed


def run_check(paths: Paths) -> int:
    """Before the reveal there is nothing to check; after it, both files must equal a fresh build byte for
    byte. Each Part 2 pair is checked the same way **if it exists**; one file of a pair without the other
    fails. With no Part 2 file present the output is what it was."""
    failed = False
    if not paths.results.exists() and not paths.extras.exists():
        print("assemble check: no official results yet; nothing to check")
    else:
        built = build(paths)
        failed = _check_files(((paths.results, built.results), (paths.extras, built.extras)))
    for label, files, builder in (
        ("the teacher's", (paths.teacher_results, paths.teacher_extras), build_teacher),
        ("arm 5's", (paths.arm5_results, paths.arm5_extras), build_arm5),
    ):
        present = [path for path in files if path.exists()]
        if not present:
            continue
        if len(present) == 1:
            missing = next(path for path in files if path not in present)
            print(
                f"assemble check FAILED: {label} results are one file without the other: "
                f"{missing} is missing",
                file=sys.stderr,
            )
            failed = True
            continue
        fresh = builder(paths)
        failed = _check_files(((files[0], fresh.results), (files[1], fresh.extras))) or failed
    return EXIT_FAILED if failed else EXIT_OK


def main(argv: Sequence[str] | None = None, paths: Paths | None = None) -> int:
    parser_ = argparse.ArgumentParser(
        prog="python -m nightingale_coxcomb.assemble",
        description="Check the written official results against a fresh build (the runner's `reveal` writes "
        "them).",
    )
    parser_.add_argument("mode", choices=["check"])
    parser_.parse_args(argv)
    try:
        return run_check(paths or Paths())
    except _EXPECTED as error:
        print(f"assemble check FAILED: {error}", file=sys.stderr)
        return EXIT_FAILED


if __name__ == "__main__":
    sys.exit(main())
