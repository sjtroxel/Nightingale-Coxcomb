"""The timing run's summary (Phase 4 Part 1 IMPLEMENTATION doc §8) and the parallel rule (§6.2).

Per run folder: valid replies (parsed by the frozen parser and not cut off, ``planning/07`` §6.1), the wall
seconds of its ``invocation-*.json`` files, seconds per valid answer, the visible tokens per reply
(``eval_count``), every call's ``prompt_eval_count`` against the counter's count, how many replies differ from
the parallel-1 run's for the same call, and the largest ``size_vram`` read. **No reply's text is printed or
written**: counts, request IDs and numbers only.
"""

from __future__ import annotations

import json
import re
import statistics
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from nightingale_coxcomb.arm5 import addendum
from nightingale_coxcomb.instrument.parser import parse
from nightingale_coxcomb.run import store
from nightingale_coxcomb.run.records import (
    InvocationRecord,
    NotAnAnswer,
    ReplyRecord,
    RequestRecord,
    RunRecord,
    load,
    view_of,
)
from nightingale_coxcomb.testset.tokens import render

_INVOCATION = re.compile(r"invocation-(\d+)\.json")
EVIDENCE = Path("docs/phases/evidence/phase-4")
JSON_NAME = "timing.json"
MD_NAME = "timing.md"
# A reply whose load_duration is over this waited for the model to load (a warm model reports milliseconds).
LOAD_WARNING_SECONDS = 5.0

Count = Callable[[str], int]  # the tokens of one rendered prompt


class TimingError(Exception):
    """A run folder cannot be summarized as asked. Nothing was written."""


@dataclass(frozen=True)
class CallTiming:
    request_id: str
    status: str  # "ok", "unparseable", "cut off", "refused", "no reply" or "not an answer"
    eval_count: int | None
    prompt_eval_count: int | None
    counted: int
    content: str | None
    size_vram: int | None
    load_duration_ns: int | None


@dataclass(frozen=True)
class RunTiming:
    run_id: str
    parallel: int
    calls: tuple[CallTiming, ...]
    invocations: int
    wall_seconds: float

    @property
    def valid(self) -> int:
        return sum(1 for call in self.calls if call.status == "ok")

    @property
    def seconds_per_valid(self) -> float | None:
        return self.wall_seconds / self.valid if self.valid else None

    def visible_tokens(self) -> dict[str, float] | None:
        counts = [call.eval_count for call in self.calls if call.eval_count is not None]
        if not counts:
            return None
        return {
            "mean": statistics.fmean(counts),
            "median": statistics.median(counts),
            "largest": max(counts),
        }

    def count_differences(self) -> list[dict[str, Any]]:
        """Every call whose ``prompt_eval_count`` is not the counter's count (a missing one differs)."""
        return [
            {"request_id": c.request_id, "ollama": c.prompt_eval_count, "counter": c.counted}
            for c in self.calls
            if c.status != "no reply" and c.prompt_eval_count != c.counted
        ]

    def largest_size_vram(self) -> int | None:
        found = [call.size_vram for call in self.calls if call.size_vram is not None]
        return max(found) if found else None

    def largest_load_seconds(self) -> float | None:
        found = [c.load_duration_ns for c in self.calls if c.load_duration_ns is not None]
        return max(found) / 1e9 if found else None


def _integer(value: Any) -> int | None:
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def _call(record: ReplyRecord, request: RequestRecord, count: Count) -> CallTiming:
    try:
        view = view_of(record)
    except NotAnAnswer:
        status = "not an answer"
    else:
        status = parse(view, kind=request.kind, criterion_count=request.criterion_count).outcome
    reply = record.reply or {}
    message = reply.get("message")
    content = message.get("content") if isinstance(message, dict) else None
    ollama = record.provenance.ollama
    messages = request.body["messages"]
    return CallTiming(
        request_id=record.request_id,
        status=status,
        eval_count=_integer(reply.get("eval_count")),
        prompt_eval_count=_integer(reply.get("prompt_eval_count")),
        counted=count(render(messages[0]["content"], messages[1]["content"])),
        content=content if isinstance(content, str) else None,
        size_vram=ollama.size_vram_bytes if ollama else None,
        load_duration_ns=ollama.load_duration_ns if ollama else None,
    )


def read_run(directory: Path, run_id: str, count: Count) -> RunTiming:
    """One run folder. It must be a ``--parallel`` run: its wall clock is in its invocation files."""
    run_file = directory / "run.json"
    if not run_file.is_file():
        raise TimingError(f"{directory} has no run.json: is {run_id} a run?")
    pinned = load(RunRecord, run_file.read_bytes())
    if pinned.parallel is None:
        raise TimingError(f"{run_id} was run without --parallel: it has no wall clock to read")
    invocations = [
        load(InvocationRecord, path.read_bytes())
        for path in directory.iterdir()
        if _INVOCATION.fullmatch(path.name)
    ]
    if not invocations:
        raise TimingError(f"{run_id} has no invocation-<n>.json")
    if any(i.parallel != pinned.parallel for i in invocations):
        raise TimingError(f"{run_id}: its invocations and run.json disagree on the parallel count")
    calls = []
    for request_id in sorted(store.saved_replies(directory)):
        request_file = directory / f"{request_id}.request.json"
        if not request_file.is_file():
            raise TimingError(f"{run_id}: {request_id} has a reply and no request record")
        calls.append(
            _call(
                store.read_reply(directory, request_id),
                load(RequestRecord, request_file.read_bytes()),
                count,
            )
        )
    if not calls:
        raise TimingError(f"{run_id} holds no reply")
    return RunTiming(
        run_id=run_id,
        parallel=pinned.parallel,
        calls=tuple(calls),
        invocations=len(invocations),
        wall_seconds=sum(i.seconds for i in invocations),
    )


def differs_from(run: RunTiming, base: RunTiming) -> dict[str, int]:
    """Of the calls both runs answered, how many replies' content differs byte for byte."""
    other = {c.request_id: c.content for c in base.calls if c.content is not None}
    common = [c for c in run.calls if c.content is not None and c.request_id in other]
    return {
        "compared": len(common),
        "differ": sum(1 for c in common if c.content != other[c.request_id]),
    }


def choose_parallel(runs: Sequence[RunTiming]) -> RunTiming | None:
    """§6.2's rule over the timing runs: at least 18 of 20 valid, then the lowest seconds per valid answer,
    a tie to the smaller count. Each run must be exactly the same 20 calls. None if no count qualifies."""
    if not runs:
        raise TimingError("no timing run")
    ids = {c.request_id for c in runs[0].calls}
    for run in runs:
        found = {c.request_id for c in run.calls}
        if len(run.calls) != addendum.PARALLEL_CALLS or found != ids:
            raise TimingError(
                f"{run.run_id}: the parallel rule compares the same {addendum.PARALLEL_CALLS} calls in every "
                f"run, and this one has {len(run.calls)} replies"
            )
    counts = [run.parallel for run in runs]
    if len(set(counts)) != len(counts):
        raise TimingError(f"two timing runs have the same parallel count: {sorted(counts)}")
    eligible = [run for run in runs if run.valid >= addendum.PARALLEL_MIN_VALID]
    if not eligible:
        return None
    return min(eligible, key=lambda run: (run.wall_seconds / run.valid, run.parallel))


def pooled_seconds_per_valid(chosen: RunTiming, pool: Sequence[RunTiming]) -> float:
    """§12.3: the chosen count's timing run with the toy teacher calls at the same count added."""
    wrong = [run.run_id for run in pool if run.parallel != chosen.parallel]
    if wrong:
        raise TimingError(f"--pool runs must be at parallel {chosen.parallel}: {wrong}")
    everyone = [chosen, *pool]
    seen: set[str] = set()
    for run in everyone:
        ids = {c.request_id for c in run.calls}
        if seen & ids:
            raise TimingError(f"{run.run_id} answers calls another pooled run answers")
        seen |= ids
    valid = sum(run.valid for run in everyone)
    if not valid:
        raise TimingError("no valid reply to pool")
    return sum(run.wall_seconds for run in everyone) / valid


def document(runs: Sequence[RunTiming], pool: Sequence[RunTiming] = ()) -> dict[str, Any]:
    chosen = choose_parallel(runs)
    one = next((run for run in runs if run.parallel == 1), None)
    per_run = []
    for run in [*runs, *pool]:
        per_run.append(
            {
                "run_id": run.run_id,
                "parallel": run.parallel,
                "pooled": run in pool,
                "calls": len(run.calls),
                "valid": run.valid,
                "statuses": {
                    status: sum(1 for c in run.calls if c.status == status)
                    for status in sorted({c.status for c in run.calls})
                },
                "invocations": run.invocations,
                "wall_seconds": run.wall_seconds,
                "seconds_per_valid_answer": run.seconds_per_valid,
                "visible_tokens": run.visible_tokens(),
                "prompt_count_differences": run.count_differences(),
                "differs_from_parallel_1": (
                    None if one is None or run is one else differs_from(run, one)
                ),
                "largest_size_vram_bytes": run.largest_size_vram(),
                "largest_load_seconds": run.largest_load_seconds(),
            }
        )
    return {
        "runs": per_run,
        "rule": {
            "min_valid": addendum.PARALLEL_MIN_VALID,
            "calls": addendum.PARALLEL_CALLS,
            "chosen_parallel": None if chosen is None else chosen.parallel,
            "chosen_run": None if chosen is None else chosen.run_id,
            "seconds_per_valid_answer": (
                None if chosen is None else pooled_seconds_per_valid(chosen, pool)
            ),
            "parallel_1_below_threshold": (
                None if one is None else one.valid < addendum.PARALLEL_MIN_VALID
            ),
        },
    }


def markdown(data: dict[str, Any]) -> str:
    def number(value: float | None, places: int = 1) -> str:
        return "-" if value is None else f"{value:.{places}f}"

    lines = [
        "# Phase 4 Part 1: the timing run",
        "",
        "| Run | P | Valid | Wall s | s / valid | eval_count mean / median / max | prompt count differs | "
        "differs from P=1 | size_vram max |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for run in data["runs"]:
        tokens = run["visible_tokens"]
        differs = run["differs_from_parallel_1"]
        lines.append(
            f"| {run['run_id']}{' (pooled)' if run['pooled'] else ''} | {run['parallel']} | "
            f"{run['valid']} of {run['calls']} | {number(run['wall_seconds'])} | "
            f"{number(run['seconds_per_valid_answer'], 2)} | "
            f"{'-' if tokens is None else '{:.0f} / {:.0f} / {}'.format(tokens['mean'], tokens['median'], tokens['largest'])} | "
            f"{len(run['prompt_count_differences'])} | "
            f"{'-' if differs is None else '{} of {}'.format(differs['differ'], differs['compared'])} | "
            f"{'-' if run['largest_size_vram_bytes'] is None else run['largest_size_vram_bytes']} |"
        )
    loaded = [
        f"{run['run_id']} ({run['largest_load_seconds']:.1f} s)"
        for run in data["runs"]
        if (run["largest_load_seconds"] or 0) > LOAD_WARNING_SECONDS
    ]
    if loaded:
        lines += [
            "",
            f"**A reply waited for the model to load, so its run's wall clock holds the load:** "
            f"{', '.join(loaded)}. The rule assumes a warm teacher (`pod.sh warm`).",
        ]
    rule = data["rule"]
    if rule["chosen_parallel"] is None:
        lines += [
            "",
            f"**No parallel count had at least {rule['min_valid']} of {rule['calls']} valid.**",
        ]
    else:
        lines += [
            "",
            f"**The rule chooses parallel {rule['chosen_parallel']}** ({rule['chosen_run']}), at "
            f"{rule['seconds_per_valid_answer']:.2f} s per valid answer"
            f"{' with the pooled runs' if any(r['pooled'] for r in data['runs']) else ''}.",
        ]
    if rule["parallel_1_below_threshold"]:
        lines += [
            "",
            "**At parallel 1 the teacher is below the threshold: planning/07 §10.1 applies.**",
        ]
    return "\n".join(lines) + "\n"


def write(root: Path, data: dict[str, Any]) -> list[Path]:
    """``timing.json`` and ``timing.md``, once; refused before either is written if either exists."""
    targets = [EVIDENCE / JSON_NAME, EVIDENCE / MD_NAME]
    there = [path for path in targets if (root / path).exists()]
    if there:
        raise TimingError(f"{there[0]} already exists: the timing summary is written once")
    (root / EVIDENCE).mkdir(parents=True, exist_ok=True)
    store.write_once(
        root / targets[0], (json.dumps(data, indent=2, sort_keys=True) + "\n").encode("utf-8")
    )
    store.write_once(root / targets[1], markdown(data).encode("utf-8"))
    return targets
