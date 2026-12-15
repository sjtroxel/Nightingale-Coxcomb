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

**Exit codes:** 0 matching (or nothing yet); 1 refused or different; 2 a usage error.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import statistics
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from typing import Any, cast

from nightingale_coxcomb import fetch
from nightingale_coxcomb.instrument import parser
from nightingale_coxcomb.instrument.alignment import (
    ALIGNMENT_V1,
    CallShape,
    MapError,
    check_map,
    load_map,
)
from nightingale_coxcomb.instrument.alignment import predictions as align
from nightingale_coxcomb.instrument.analysis import AnalysisError, analyse, floor_predictions
from nightingale_coxcomb.instrument.comparisons import (
    GPT4,
    OPEN_BASE,
    ComparisonError,
    accuracy_counts,
    compare,
)
from nightingale_coxcomb.instrument.costs import (
    BatchTime,
    ClaudeCost,
    CostError,
    LocalTime,
    Price,
    Usage,
    batch_time,
    claude_cost,
    local_time,
)
from nightingale_coxcomb.instrument.exclusions import (
    EXCLUSIONS_V2,
    ExclusionError,
    apply,
    load_exclusions,
)
from nightingale_coxcomb.instrument.intervals import ALPHA_95, IntervalError, interval, make_redraws
from nightingale_coxcomb.instrument.labels import LABELS_ID, LabelFileError, load_labels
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


def _reply_record(folder: Path, request_id: str, lock_sha256: str, model: str) -> dict[str, Any]:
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


def read_run(folder: Path, calls: Sequence[TestCall], lock_sha256: str, model: str) -> RunRead:
    """Rules 1-5 over one run folder: every call's record, parsed; usages, times and counts collected."""
    if not folder.is_dir():
        raise AssembleError(f"no run folder {folder}")
    read = RunRead(folder.name)
    for call in calls:
        record = _reply_record(folder, call.request_id, lock_sha256, model)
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
        if provenance.get("backend") == "ollama":
            load_ns = _count(reply.get("load_duration", 0), f"{where} load_duration")
            seconds = provenance.get("seconds")
            if not isinstance(seconds, int | float) or isinstance(seconds, bool):
                raise AssembleError(f"{where}: no call seconds")
            own = float(seconds) - load_ns / 1e9
            if own < 0:
                raise AssembleError(f"{where}: its load took longer than the call")
            read.call_seconds.append(own)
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


def build(paths: Paths | None = None) -> Built:
    """Score every official run and return both files' bytes. Reads files; writes nothing."""
    paths = paths or Paths()
    lock_bytes = paths.lock.read_bytes()
    lock_sha256 = hashlib.sha256(lock_bytes).hexdigest()
    try:
        local = json.loads(lock_bytes)["local"]
        models = {result_id: result_id for result_id in ARM_RUNS}
        models[OPEN_BASE] = str(local["base_model"])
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
    n = len(applied.kept)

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


# --- the modes ------------------------------------------------------------------------------


def run_write(paths: Paths) -> int:
    for path in (paths.results, paths.extras):
        if path.exists():
            raise AssembleError(f"{path} already exists: the official results are written once")
    built = build(paths)
    for path, body in ((paths.results, built.results), (paths.extras, built.extras)):
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as handle:
            handle.write(body)
        print(f"assemble: wrote {path} ({len(body):,} bytes)")
    return EXIT_OK


def run_check(paths: Paths) -> int:
    """Before the reveal there is nothing to check; after it, both files must equal a fresh build."""
    if not paths.results.exists() and not paths.extras.exists():
        print("assemble check: no official results yet; nothing to check")
        return EXIT_OK
    built = build(paths)
    failed = False
    for path, body in ((paths.results, built.results), (paths.extras, built.extras)):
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
