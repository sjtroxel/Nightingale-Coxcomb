"""The bake-off's draw, and the reading of its saved runs (Phase 2 IMPLEMENTATION doc §9, §8.1 step 5).

**Two halves, neither of which sends anything.**

*The draw* (``draw_bakeoff``, ``render_toml``): 21 TREC 2021 calls, written once to
``benchmark/settings/bakeoff.toml`` by ``pick-bakeoff`` and never redrawn. 4 patients are drawn from the
sorted TREC 2021 patient IDs by ``random.Random(20261209)``, then 5 calls per patient by the same
generator; the 21st is **the TREC call with the most criteria at or below the test set's largest** (his
call, 2026-12-09 ~6:05 PM: TREC's own largest, 141 criteria, would be cut off for every model and tests
nothing the test set presents).
Zero-criterion calls are never drawn (a call with no criteria tests nothing). **Patched 2026-12-09 ~6:20 PM
(his, as recommended):** no seeded call has more criteria than the test set's largest either, for the same
reason (the first draw held a 36-criteria call; no model had seen it, and it was redrawn under this rule).
The draw is written out like ``cli.draw_pairs``, not ``random.sample``, so it is the same on every Python.

*The reading* (``read_run``, ``summary_table``, ``compare``): ``bakeoff-summary`` reads a run folder's saved
records, parses each saved reply through ``instrument/`` (``parse`` over ``ollama_view``, the very path
scoring will use), and prints counts, timings and sizes. It never prints a prompt, a reply's text, a note or a
criterion: IDs, counts, timings, sizes and hashes only.

This module follows ``run/``'s rules: it may import ``instrument/``, and nothing in ``instrument/``
imports it.
It reads no test-set file: its only inputs are the calls the caller hands it and a run folder's own records.
"""

from __future__ import annotations

import random
import statistics
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

from nightingale_coxcomb.instrument.parser import parse
from nightingale_coxcomb.instrument.request_builder import MatchingCall
from nightingale_coxcomb.run import store
from nightingale_coxcomb.run.records import (
    NotAnAnswer,
    OllamaProvenance,
    ReplyRecord,
    RequestRecord,
    RunRecord,
    Settings,
    load,
    view_of,
)

BAKEOFF_SEED = 20261209
BAKEOFF_PATIENTS = 4
BAKEOFF_PER_PATIENT = 5
# The bake-off's settings, other than the host (copied from the skeleton's): D3's options, thinking off, and
# the sizes the doc names (§9). `presence_penalty` 0 for every candidate; the extra run at 1.5 is an override.
BAKEOFF_OLLAMA = {
    "model": "qwen3.5:4b",
    "num_ctx": 16384,
    "num_predict": 4096,
    "seed": BAKEOFF_SEED,
    "top_k": 20,
    "top_p": 0.95,
    "presence_penalty": 0,
    "think": False,
}

# The statuses a criterion can have, in the order a row lists them. The parser's own seven, then the one
# this reading adds: a saved reply that is not an answer (a window-filled one), which the parser never sees.
STATUSES = (
    "ok",
    "missing",
    "invalid label",
    "unparseable",
    "cut off",
    "refused",
    "no reply",
    "not an answer",
)


class BakeoffError(Exception):
    """The draw or the reading cannot be made as asked. Nothing was sent; nothing was written."""


# --- the draw ----------------------------------------------------------------


@dataclass(frozen=True)
class Draw:
    seed: int
    test_set_largest: int
    fixed_call: str
    patients: tuple[str, ...]  # the 4 drawn, in draw order
    calls: tuple[
        str, ...
    ]  # the 21 request IDs, in the file's order: the 20 seeded, then the fixed call
    criteria: Mapping[str, int]  # request ID -> criterion count, for the 21


def fixed_call(calls: Sequence[MatchingCall], test_set_largest: int) -> MatchingCall:
    """The call with the most criteria at or below ``test_set_largest``; ties go to the lowest request ID."""
    eligible = [call for call in calls if call.criterion_count <= test_set_largest]
    if not eligible:
        raise BakeoffError(f"no call has {test_set_largest} criteria or fewer")
    return min(eligible, key=lambda call: (-call.criterion_count, call.request_id))


def _positions(rng: random.Random, size: int, count: int) -> list[int]:
    """``count`` distinct positions of ``range(size)``, drawn as ``cli.draw_pairs`` draws: ``randrange``,
    keeping a position the first time it comes up."""
    if count > size:
        raise BakeoffError(f"asked for {count} distinct draws from {size}")
    chosen: list[int] = []
    while len(chosen) < count:
        position = rng.randrange(size)
        if position not in chosen:
            chosen.append(position)
    return chosen


def draw_bakeoff(
    calls: Sequence[MatchingCall],
    *,
    test_set_largest: int,
    seed: int = BAKEOFF_SEED,
    patients: int = BAKEOFF_PATIENTS,
    per_patient: int = BAKEOFF_PER_PATIENT,
) -> Draw:
    """The bake-off's calls. ``calls`` is every TREC 2021 call (the caller built them with ``check_calls``'s
    guard in force; nothing here can name a test patient, because it only reorders what it was handed).

    1. The fixed call (above). 2. ``rng = random.Random(seed)``; ``patients`` distinct positions over the
    sorted patient IDs. 3. For each drawn patient, in draw order, ``per_patient`` distinct positions over that
    patient's sorted request IDs, **leaving out the fixed call, every call with no criteria, and every call
    with more criteria than ``test_set_largest``** (both kinds of every pair are in the pool). 4. The order:
    the drawn calls in draw order, then the fixed call last, so the first calls (which the thinking-on runs
    use) are seeded calls.
    """
    fixed = fixed_call(calls, test_set_largest)
    by_patient: dict[str, list[MatchingCall]] = {}
    for call in calls:
        by_patient.setdefault(call.patient_id, []).append(call)
    ordered_patients = sorted(by_patient)
    rng = random.Random(seed)
    drawn_patients = [ordered_patients[p] for p in _positions(rng, len(ordered_patients), patients)]
    chosen: list[MatchingCall] = []
    for patient in drawn_patients:
        pool = sorted(
            (
                call
                for call in by_patient[patient]
                if call.request_id != fixed.request_id
                and 0 < call.criterion_count <= test_set_largest
            ),
            key=lambda call: call.request_id,
        )
        if len(pool) < per_patient:
            raise BakeoffError(
                f"patient {patient} has {len(pool)} calls to draw from, fewer than {per_patient}"
            )
        chosen.extend(pool[position] for position in _positions(rng, len(pool), per_patient))
    final = [*chosen, fixed]
    return Draw(
        seed=seed,
        test_set_largest=test_set_largest,
        fixed_call=fixed.request_id,
        patients=tuple(drawn_patients),
        calls=tuple(call.request_id for call in final),
        criteria={call.request_id: call.criterion_count for call in final},
    )


def _criteria(count: int) -> str:
    return f"{count} criterion" if count == 1 else f"{count} criteria"


def _quoted(text: str) -> str:
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def render_toml(draw: Draw, settings: Settings, drawn_on: date) -> str:
    """The text of ``benchmark/settings/bakeoff.toml``. Deterministic: the same draw, settings and date give
    the same bytes, so a test can rebuild the committed file."""
    a, o = settings.anthropic, BAKEOFF_OLLAMA
    lines = [
        f"# Drawn by `pick-bakeoff` on {drawn_on.isoformat()}: the bake-off's 21 TREC 2021 calls (Phase 2 IMPLEMENTATION",
        "# doc §9, with its 2026-12-09 patch on the 21st call). Written once, never redrawn: `pick-bakeoff` refuses",
        "# when this file exists.",
        "#",
        f"# The rule: random.Random({draw.seed}) draws {BAKEOFF_PATIENTS} patients by position over the sorted TREC 2021",
        f"# patient IDs, then {BAKEOFF_PER_PATIENT} calls per patient over that patient's sorted request IDs (both kinds of every",
        "# pair), leaving out the fixed call, every call with no criteria, and every call with more criteria than the",
        f"# test set's largest ({draw.test_set_largest}). The 21st call, the fixed one, is the TREC call with the most criteria",
        f"# at or below {draw.test_set_largest}, ties to the lowest request ID.",
        "# The fixed call is last, so the first three calls (the thinking-on runs use them) are seeded calls.",
        f"# Patients drawn, in order: {', '.join(draw.patients)}.",
        "",
        "# The settings model requires this section; the bake-off never reads it (it sends nothing to Anthropic).",
        "[anthropic]",
        f"model = {_quoted(a.model)}",
        f"effort = {_quoted(a.effort)}",
        f"max_tokens = {a.max_tokens}",
        "",
        "[ollama]",
        f"host = {_quoted(settings.ollama.host)}",
        f"model = {_quoted(str(o['model']))}",
        f"num_ctx = {o['num_ctx']}",
        f"num_predict = {o['num_predict']}",
        f"seed = {o['seed']}",
        "# D3's four (2026-12-09, his).",
        f"top_k = {o['top_k']}",
        f"top_p = {o['top_p']}",
        f"presence_penalty = {o['presence_penalty']}",
        f"think = {'true' if o['think'] else 'false'}",
        "",
        "[bakeoff]",
        f"seed = {draw.seed}",
        f"fixed_call = {_quoted(draw.fixed_call)}",
        f"test_set_largest = {draw.test_set_largest}",
        "calls = [",
        *(
            f"  {_quoted(request_id)},  # {_criteria(draw.criteria[request_id])}"
            for request_id in draw.calls
        ),
        "]",
        "",
    ]
    return "\n".join(lines)


# --- reading a run -------------------------------------------------------------


@dataclass(frozen=True)
class CallReading:
    """One saved call: what it was, how long it took, and how its reply parsed."""

    request_id: str
    kind: str
    criterion_count: int
    answered: bool  # the outcome is "reply" and the reply is an answer (check_reply passed)
    seconds: float | None  # the call's wall time; None for a "no reply" record
    load_seconds: float | None  # the reply's own load_duration
    started_utc: str
    eval_count: int | None
    statuses: tuple[str, ...]  # one per criterion, in number order
    labels: tuple[str | None, ...]  # the normalized label where the status is "ok", else None
    size_bytes: int | None
    size_vram_bytes: int | None
    body_without_model: dict[str, Any]  # the request body as sent, but for its `model`
    digest: str | None

    @property
    def parsed_in_full(self) -> bool:
        return self.criterion_count > 0 and all(status == "ok" for status in self.statuses)


@dataclass(frozen=True)
class RunReading:
    run_id: str
    run: RunRecord
    calls: tuple[CallReading, ...]  # in the order they were started (then by request ID)

    @property
    def setting(self) -> Mapping[str, Any]:
        return self.run.settings.model_dump(mode="json")


def _ollama_part(record: ReplyRecord) -> OllamaProvenance | None:
    return record.provenance.ollama


def read_call(directory: Path, request_id: str) -> CallReading:
    """One call of a run, from its request and reply records, parsed exactly as scoring will."""
    request = load(RequestRecord, (directory / f"{request_id}.request.json").read_bytes())
    reply = store.read_reply(directory, request_id)
    part = _ollama_part(reply)
    count = request.criterion_count
    statuses: tuple[str, ...]
    try:
        parsed = parse(view_of(reply), kind=request.kind, criterion_count=count)
        statuses = tuple(answer.status for answer in parsed.answers)
        labels = tuple(answer.label for answer in parsed.answers)
        answered = reply.outcome == "reply"
    except (
        NotAnAnswer
    ):  # a saved window-filled reply: it is not an answer, and the parser never reads it
        statuses = ("not an answer",) * count
        labels = (None,) * count
        answered = False
    eval_count = None
    if reply.reply is not None:
        value = reply.reply.get("eval_count")
        eval_count = value if isinstance(value, int) and not isinstance(value, bool) else None
    load_ns = part.load_duration_ns if part else None
    body = {key: value for key, value in request.body.items() if key != "model"}
    return CallReading(
        request_id=request_id,
        kind=request.kind,
        criterion_count=count,
        answered=answered,
        seconds=reply.provenance.seconds,
        load_seconds=None if load_ns is None else load_ns / 1e9,
        started_utc=reply.provenance.started_utc,
        eval_count=eval_count,
        statuses=statuses,
        labels=labels,
        size_bytes=part.size_bytes if part else None,
        size_vram_bytes=part.size_vram_bytes if part else None,
        body_without_model=body,
        digest=part.model_digest if part else None,
    )


def read_run(directory: Path, run_id: str) -> RunReading:
    """A run folder's pin and every saved call. ``BakeoffError`` if there is no ``run.json`` or no reply."""
    pin = directory / "run.json"
    if not pin.is_file():
        raise BakeoffError(f"{directory} has no run.json: there is no run {run_id!r} to read")
    run = load(RunRecord, pin.read_bytes())
    if run.backend != "ollama":
        raise BakeoffError(f"run {run_id!r} is a {run.backend} run: the bake-off reads Ollama runs")
    ids = sorted(store.saved_replies(directory))
    if not ids:
        raise BakeoffError(f"run {run_id!r} has no saved reply")
    calls = [read_call(directory, request_id) for request_id in ids]
    calls.sort(key=lambda call: (call.started_utc, call.request_id))
    return RunReading(run_id, run, tuple(calls))


# --- the numbers of a row --------------------------------------------------------


@dataclass(frozen=True)
class RunFigures:
    run_id: str
    model: str
    digests: tuple[str, ...]  # each distinct digest, first 12 characters
    think: bool | None
    presence_penalty: float | None
    num_ctx: int
    num_predict: int
    calls: int
    parsed_in_full: int
    by_status: Mapping[str, int]
    median_seconds: float | None
    largest_seconds: float | None
    seconds_per_criterion: float | None
    median_tokens_per_criterion: float | None
    largest_tokens_per_criterion: float | None
    largest_tokens_call: str | None
    smallest_gpu_share: float | None
    gpu_read_calls: int  # calls that have a /api/ps reading
    fits_fully: bool  # every call has a reading and every reading is 1.0


def _timings(reading: RunReading) -> list[tuple[CallReading, float]]:
    """Each call's seconds, **with the first call's load taken out of the first call only**."""
    first = reading.calls[0] if reading.calls else None
    out: list[tuple[CallReading, float]] = []
    for call in reading.calls:
        if call.seconds is None:
            continue
        seconds = call.seconds
        if call is first and call.load_seconds is not None:
            seconds = max(0.0, seconds - call.load_seconds)
        out.append((call, seconds))
    return out


def figures(reading: RunReading) -> RunFigures:
    calls = reading.calls
    settings = reading.setting
    by_status: Counter[str] = Counter()
    for call in calls:
        by_status.update(call.statuses)
    timed = _timings(reading)
    seconds = [value for _, value in timed]
    criteria = sum(call.criterion_count for call, _ in timed)
    tokens = [
        (call.eval_count / call.criterion_count, call.request_id)
        for call in calls
        if call.eval_count is not None and call.criterion_count > 0
    ]
    shares = [
        call.size_vram_bytes / call.size_bytes
        for call in calls
        if call.size_bytes and call.size_vram_bytes is not None
    ]
    largest = min(tokens, key=lambda item: (-item[0], item[1]), default=None)  # ties: lowest ID
    return RunFigures(
        run_id=reading.run_id,
        model=str(settings["model"]),
        digests=tuple(sorted({call.digest[:12] for call in calls if call.digest})),
        think=settings.get("think"),
        presence_penalty=settings.get("presence_penalty"),
        num_ctx=int(settings["num_ctx"]),
        num_predict=int(settings["num_predict"]),
        calls=len(calls),
        parsed_in_full=sum(call.parsed_in_full for call in calls),
        by_status=dict(by_status),
        median_seconds=statistics.median(seconds) if seconds else None,
        largest_seconds=max(seconds) if seconds else None,
        seconds_per_criterion=sum(seconds) / criteria if criteria else None,
        median_tokens_per_criterion=statistics.median(t for t, _ in tokens) if tokens else None,
        largest_tokens_per_criterion=largest[0] if largest else None,
        largest_tokens_call=largest[1] if largest else None,
        smallest_gpu_share=min(shares) if shares else None,
        gpu_read_calls=len(shares),
        fits_fully=bool(shares) and len(shares) == len(calls) and all(s == 1.0 for s in shares),
    )


HEADER = (
    "| run | model (digest) | think | presence_penalty | num_ctx | num_predict | calls | parsed in full | "
    "criteria by status | seconds per call, median (largest) | seconds per criterion | "
    "reply tokens per criterion, median (largest, call) | GPU share |"
)
RULE = "|" + "---|" * 13


def _number(value: float | None, places: int = 1) -> str:
    return "n/a" if value is None else f"{value:.{places}f}"


def row(f: RunFigures) -> str:
    statuses = "; ".join(f"{s} {f.by_status[s]}" for s in STATUSES if f.by_status.get(s))
    tokens = (
        "n/a"
        if f.largest_tokens_per_criterion is None
        else f"{_number(f.median_tokens_per_criterion)} ({_number(f.largest_tokens_per_criterion)}, "
        f"{f.largest_tokens_call})"
    )
    if f.think:
        tokens += "; eval_count includes the thinking"
    if f.smallest_gpu_share is None:
        gpu = "not read"
    else:
        gpu = f"smallest {f.smallest_gpu_share * 100:.1f}%"
        if f.fits_fully:
            gpu += ", fits fully"
        elif f.gpu_read_calls < f.calls:
            gpu += f", read for {f.gpu_read_calls} of {f.calls} calls"
    think = "n/a" if f.think is None else ("on" if f.think else "off")
    penalty = "n/a" if f.presence_penalty is None else f"{f.presence_penalty:g}"
    return (
        f"| {f.run_id} | {f.model} ({', '.join(f.digests) or 'n/a'}) | {think} | {penalty} | {f.num_ctx} | "
        f"{f.num_predict} | {f.calls} | {f.parsed_in_full} of {f.calls} | {statuses or 'none'} | "
        f"{_number(f.median_seconds)} ({_number(f.largest_seconds)}) | "
        f"{_number(f.seconds_per_criterion, 2)} | {tokens} | {gpu} |"
    )


def summary_table(readings: Sequence[RunReading]) -> list[str]:
    """The Markdown table, one row per run. Counts, timings, sizes and IDs only."""
    return [HEADER, RULE, *(row(figures(reading)) for reading in readings)]


# --- the export's check (§8.1 step 5) ------------------------------------------------


@dataclass(frozen=True)
class Comparison:
    library_run: str
    exported_run: str
    common_calls: int  # the calls both runs answered
    library_full: int
    exported_full: int
    passes: bool  # the exported run's count is no more than one below the library run's
    both_ok_criteria: int  # criteria both runs parsed ok
    same_label: int  # of those, the ones with the same label


def compare(library: RunReading, exported: RunReading) -> Comparison:
    """§8.1 step 5: over the calls both runs answered, each run's calls parsed in full; **the exported run
    passes if its count is no more than one below the library run's**. The two runs' label agreement, over the
    criteria both parsed ``ok``, is counted for the methods page; it is not a score.

    Refuses (``BakeoffError``) unless both runs used the same calls and the same options other than the model:
    the same request IDs, equal pinned settings but for ``model``, the same prompt and inputs, and, call by
    call, request bodies equal in every key but ``model``.
    """
    a_ids = {call.request_id for call in library.calls}
    b_ids = {call.request_id for call in exported.calls}
    if a_ids != b_ids:
        raise BakeoffError(
            f"the two runs did not use the same calls: {len(a_ids - b_ids)} only in {library.run_id!r}, "
            f"{len(b_ids - a_ids)} only in {exported.run_id!r}"
        )
    differing = sorted(
        key
        for key in set(library.setting) | set(exported.setting)
        if key != "model"
        and library.setting.get(key, "<absent>") != exported.setting.get(key, "<absent>")
    )
    if differing:
        raise BakeoffError(
            f"the two runs' settings differ in more than the model: {', '.join(differing)}"
        )
    if (library.run.prompt_sha256, library.run.inputs) != (
        exported.run.prompt_sha256,
        exported.run.inputs,
    ):
        raise BakeoffError("the two runs used different prompts or inputs")
    a = {call.request_id: call for call in library.calls}
    b = {call.request_id: call for call in exported.calls}
    mismatched = sorted(rid for rid in a if a[rid].body_without_model != b[rid].body_without_model)
    if mismatched:
        raise BakeoffError(
            f"the two runs' requests differ in more than the model, for {len(mismatched)} calls "
            f"(first: {mismatched[0]})"
        )
    common = sorted(rid for rid in a if a[rid].answered and b[rid].answered)
    library_full = sum(a[rid].parsed_in_full for rid in common)
    exported_full = sum(b[rid].parsed_in_full for rid in common)
    both_ok = same = 0
    for rid in common:
        for x, y in zip(a[rid].labels, b[rid].labels, strict=True):
            if x is not None and y is not None:
                both_ok += 1
                same += x == y
    return Comparison(
        library_run=library.run_id,
        exported_run=exported.run_id,
        common_calls=len(common),
        library_full=library_full,
        exported_full=exported_full,
        passes=exported_full >= library_full - 1,
        both_ok_criteria=both_ok,
        same_label=same,
    )


def comparison_lines(c: Comparison) -> list[str]:
    verdict = "PASSES" if c.passes else "DOES NOT PASS"
    return [
        f"compare {c.library_run} (library) with {c.exported_run} (exported), over the {c.common_calls} "
        "calls both answered:",
        f"  calls parsed in full: library {c.library_full}, exported {c.exported_full}",
        f"  the rule (§8.1 step 5): the exported run's count is no more than one below the library run's: "
        f"{verdict}",
        f"  label agreement over the criteria both parsed ok: {c.same_label} of {c.both_ok_criteria} "
        "the same label (a count for the methods page, not a score)",
    ]
