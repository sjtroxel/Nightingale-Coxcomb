"""The official runs: which runs exist, in what order, which calls each part sends, and when a run is done.

Phase 3 IMPLEMENTATION doc §4, §6.4-§6.6 and §9 (D1, D3, his decisions 2026-12-15). **Pure logic over folders
and ledger rows**: this module sends nothing, asks for nothing and reads no test-set file (the runner hands
it the request IDs in the test set file's order). The commands in ``cli.py`` call it before the key prompt.

**The run set is fixed here** (§4) and never changed by what a run shows. The Claude runs go strictly in
``CLAUDE_ORDER``, each part only after every earlier part is **complete** (every call a reply or a "no reply"
record, no Batch open) and **charged** (every collected Batch that billed a reply named in a ledger charge
row). Opus is sent as **two parts of 105** in the test set file's order (D1): its worst case at
``max_tokens`` 6,000 is about $13.28, more than the balance holds, and each half is about $6.64.

**The rehearsal** (D3) is the same commands on 5 TREC calls (the pilot's), into ``benchmark/runs/dev/``; its
Haiku run is sent as two parts (the first 3 calls, then 2) so the split, the order check between parts and
the charge are all exercised before any test patient is sent.

**Phase 4 Part 2** adds ``PART2`` (the teacher's and arm 5's official runs, both kind ``local``).

Run code, not frozen.
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Literal

from nightingale_coxcomb import ledger
from nightingale_coxcomb.instrument.parser import UnknownStop, parse
from nightingale_coxcomb.instrument.request_builder import MatchingCall
from nightingale_coxcomb.run import spend, store
from nightingale_coxcomb.run.records import (
    BatchRecord,
    CollectedRecord,
    NotAnAnswer,
    load,
    view_of,
)

OFFICIAL_RUNS = Path("benchmark/runs/official")
DEV_RUNS = store.DEV_RUNS

Arm = Literal["haiku", "sonnet", "opus", "base", "teacher", "fine"]
Kind = Literal["batch", "local", "probe"]


class OfficialError(Exception):
    """An official command is refused: out of order, a moved HEAD, an unknown run. Nothing was sent."""


@dataclass(frozen=True)
class RunSpec:
    """One run of the fixed set: its ID, its arm, how it is sent, and how many parts it is sent in."""

    run_id: str
    arm: Arm
    kind: Kind
    parts: int = 1
    rehearsal: bool = False

    @property
    def base(self) -> Path:
        return DEV_RUNS if self.rehearsal else OFFICIAL_RUNS


# The official run set (§4). The order of this tuple is not the send order; ``CLAUDE_ORDER`` is.
OFFICIAL: tuple[RunSpec, ...] = (
    RunSpec("eval-v1-base", "base", "local"),
    RunSpec("eval-v1-probe", "base", "probe"),
    RunSpec("eval-v1-haiku", "haiku", "batch"),
    RunSpec("eval-v1-sonnet", "sonnet", "batch"),
    RunSpec("eval-v1-opus", "opus", "batch", parts=2),
    *(RunSpec(f"eval-v1-haiku-run{n}", "haiku", "batch") for n in range(2, 6)),
)
# Phase 4 Part 2 (IMPLEMENTATION doc §4, §5.2): the teacher's 210 test calls (rental A, through the tunnel,
# sent with the parallel count stage 2 pins) and arm 5's (the laptop, one at a time). **Not in
# ``OFFICIAL``**: ``record-checks`` reads that tuple as "every run must be complete", and the teacher's
# reveal comes before arm 5 exists. Each Part 2 command names the runs it requires.
PART2: tuple[RunSpec, ...] = (
    RunSpec("eval-v1-teacher", "teacher", "local"),
    RunSpec("eval-v1-fine", "fine", "local"),
)
REHEARSAL: tuple[RunSpec, ...] = (
    RunSpec("rehearsal-base", "base", "local", rehearsal=True),
    # "rehearsal-probe" is superseded by "-2" (its pin lacks the probe's options); its folder stays.
    RunSpec("rehearsal-probe", "base", "probe", rehearsal=True),
    RunSpec("rehearsal-probe-2", "base", "probe", rehearsal=True),
    RunSpec("rehearsal-haiku", "haiku", "batch", parts=2, rehearsal=True),
)
SPECS: Mapping[str, RunSpec] = {spec.run_id: spec for spec in (*OFFICIAL, *PART2, *REHEARSAL)}

# The rehearsal runs that ``record-checks --rehearsal`` reads (§9's "the checks pass on good records").
REHEARSAL_CHECKED: tuple[RunSpec, ...] = tuple(
    SPECS[run_id] for run_id in ("rehearsal-base", "rehearsal-probe-2", "rehearsal-haiku")
)

# The Claude runs' send order, as (run ID, part): cheapest first, Opus's halves in turn, the extra runs last.
CLAUDE_ORDER: tuple[tuple[str, int], ...] = (
    ("eval-v1-haiku", 1),
    ("eval-v1-sonnet", 1),
    ("eval-v1-opus", 1),
    ("eval-v1-opus", 2),
    *((f"eval-v1-haiku-run{n}", 1) for n in range(2, 6)),
)
REHEARSAL_ORDER: tuple[tuple[str, int], ...] = (("rehearsal-haiku", 1), ("rehearsal-haiku", 2))

TEST_CALLS = 210
OPUS_HALF = 105
REHEARSAL_FIRST_PART = 3  # of the pilot's 5 calls


def spec_for(run_id: str, kind: Kind) -> RunSpec:
    """The run's spec, refused unless it is one of the fixed set and of the command's kind."""
    spec = SPECS.get(run_id)
    if spec is None:
        names = ", ".join(s.run_id for s in SPECS.values() if s.kind == kind)
        raise OfficialError(f"{run_id!r} is not one of the fixed runs of this kind: {names}")
    if spec.kind != kind:
        raise OfficialError(f"{run_id} is a {spec.kind} run, not a {kind} run")
    return spec


def check_part(spec: RunSpec, part: int | None) -> int:
    """The part to send: ``--part`` is required for a run sent in parts and refused for any other."""
    if spec.parts == 1:
        if part not in (None, 1):
            raise OfficialError(f"{spec.run_id} is sent in one part; --part is not taken")
        return 1
    if part is None or not 1 <= part <= spec.parts:
        raise OfficialError(
            f"{spec.run_id} is sent in {spec.parts} parts: give --part 1 or --part 2"
        )
    return part


def part_ids(spec: RunSpec, part: int, ids_in_order: Sequence[str]) -> tuple[str, ...]:
    """The request IDs one part sends, from all the run's IDs in their file's order.

    An official run must be handed exactly the 210 test calls; Opus's part 1 is the first 105, part 2 the
    rest. The rehearsal's Haiku run takes the pilot's 5 calls: part 1 the first 3, part 2 the last 2.
    """
    ids = tuple(ids_in_order)
    if len(set(ids)) != len(ids):
        raise OfficialError("a request ID appears twice in the run's calls")
    if not spec.rehearsal and len(ids) != TEST_CALLS:
        raise OfficialError(f"an official run sends the {TEST_CALLS} test calls, not {len(ids)}")
    if spec.parts == 1:
        return ids
    split = REHEARSAL_FIRST_PART if spec.rehearsal else OPUS_HALF
    return ids[:split] if part == 1 else ids[split:]


# --- complete and charged ---------------------------------------------------------------------


def _batches(directory: Path) -> tuple[list[BatchRecord], list[CollectedRecord]]:
    submitted = [
        load(BatchRecord, path.read_bytes())
        for path in sorted(directory.glob("batch-*.json"))
        if not path.name.endswith(".collected.json")
    ]
    collected = [
        load(CollectedRecord, path.read_bytes())
        for path in sorted(directory.glob("batch-*.collected.json"))
    ]
    return submitted, collected


def incomplete_reason(
    directory: Path, call_ids: Sequence[str], rows: Sequence[ledger.Row]
) -> str | None:
    """What one part lacks to be complete and charged, or None if it has it all.

    1. every Batch the folder submitted is collected;
    2. every one of ``call_ids`` has a reply record (an answer or a "no reply");
    3. every collected Batch that billed at least one reply is named in a ledger charge row (a Batch whose
       every request expired or errored billed nothing and has no row to find).
    """
    if not directory.is_dir():
        return "it has no run folder: nothing was submitted"
    submitted, collected = _batches(directory)
    if len(submitted) > len(collected):
        return f"{len(submitted) - len(collected)} submitted Batch(es) are not collected"
    have = store.saved_replies(directory)
    absent = [request_id for request_id in call_ids if request_id not in have]
    if absent:
        return (
            f"{len(absent)} of its {len(call_ids)} calls have no reply record (first: {absent[0]})"
        )
    uncharged = [
        record.batch_id
        for record in collected
        if record.succeeded and not spend.batch_already_charged(rows, record.batch_id)
    ]
    if uncharged:
        return f"its collected Batch {uncharged[0]} is not named in a ledger charge row"
    return None


def refuse_out_of_order(
    run_id: str,
    part: int,
    *,
    order: Sequence[tuple[str, int]],
    ids_of: Mapping[tuple[str, int], Sequence[str]],
    folder_of: Mapping[str, Path],
    rows: Sequence[ledger.Row],
) -> None:
    """``OfficialError`` unless every (run, part) before this one in ``order`` is complete and charged.

    Called **before the key is asked for**. ``ids_of`` gives each earlier part's request IDs; ``folder_of``
    each run's folder.
    """
    target = (run_id, part)
    if target not in order:
        raise OfficialError(f"{run_id} part {part} is not in the send order")
    for earlier in order[: order.index(target)]:
        reason = incomplete_reason(folder_of[earlier[0]], ids_of[earlier], rows)
        if reason is not None:
            in_parts = sum(1 for entry in order if entry[0] == earlier[0]) > 1
            name = f"{earlier[0]} part {earlier[1]}" if in_parts else earlier[0]
            raise OfficialError(
                f"{run_id} part {part} is not sent yet: the Claude runs go in a fixed order, cheapest "
                f"first, and {name} is not complete: {reason}. Nothing was sent"
            )


# --- the commit rule (§6.6) ------------------------------------------------------------------


def refuse_moved_head(directory: Path, head: str) -> None:
    """``OfficialError`` if the open Batch was submitted at another commit than ``HEAD`` (finding 5).

    A Batch's replies carry the commit read at collect; the rule makes it the commit that built the request.
    """
    submitted, collected = _batches(directory)
    done = {record.n for record in collected}
    for record in submitted:
        if record.n in done:
            continue
        if record.git_commit is None:
            raise OfficialError(
                f"{directory.name}: Batch {record.n} ({record.batch_id}) recorded no commit at submit; "
                "a person must look before it is collected"
            )
        if record.git_commit != head:
            raise OfficialError(
                f"{directory.name}: Batch {record.n} was submitted at commit {record.git_commit[:12]}, and "
                f"HEAD is now {head[:12]}. No commit is made while a Batch is open. STOP here and ask: do "
                "not reset or stash on your own (a stash would also take the ledger's new rows). The "
                "Batch's results wait 29 days; the runbook has the recovery. Nothing was written"
            )


# --- refusals before the key (the second review's F3, F9, F10) ---------------------------------------


def refuse_uncharged(directory: Path, rows: Sequence[ledger.Row]) -> None:
    """``OfficialError`` if a collected Batch of this run billed replies and has no ledger charge row (F3):
    the money checks would read a ledger that is short."""
    if not directory.is_dir():
        return
    _, collected = _batches(directory)
    for record in collected:
        if record.succeeded and not spend.batch_already_charged(rows, record.batch_id):
            raise OfficialError(
                f"{directory.name}: its collected Batch {record.batch_id} is not named in a ledger charge "
                "row, so the spend checks would read a ledger that is short. Run official-collect again "
                "(it charges a collected Batch the ledger does not name). Nothing was sent"
            )


def refuse_after_a_rejection(directory: Path) -> None:
    """``OfficialError`` if any request of this run was called invalid by the API (F10): our request, and a
    person must look before anything is sent again."""
    if not directory.is_dir():
        return
    for path in sorted(directory.glob("*.attempt-*.json")):
        record = json.loads(path.read_bytes())
        if record.get("error_type") == "invalid_request_error":
            raise OfficialError(
                f"{directory.name}: the API called {record.get('request_id')} invalid "
                "(invalid_request_error): our request, not the arm's. A person must look before anything "
                "is sent again. Nothing was sent"
            )


def refuse_without_todays_models_check(evidence: Path, today: date, models: Sequence[str]) -> None:
    """``OfficialError`` unless ``models-check-<today>.json`` exists in ``evidence`` and shows every model
    ``active`` (F9; ``planning/04`` §1.9: no model ID changes mid-arm)."""
    path = evidence / f"models-check-{today.isoformat()}.json"
    try:
        found = {
            info.get("id"): info.get("lifecycle")
            for info in json.loads(path.read_text(encoding="utf-8"))["models"]
        }
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        raise OfficialError(
            f"no readable models check for today ({path}): run `models-check --out {path}` first "
            "(free; your key). Nothing was sent"
        ) from None
    bad = [model for model in models if found.get(model) != "active"]
    if bad:
        raise OfficialError(
            f"today's models check does not show {bad} as active ({path}): no arm runs on a model that "
            "is not active (planning/04 §1.9). Nothing was sent"
        )


# --- the projection's input (§6.3) -------------------------------------------------------------


PILOT_ARMS = ("haiku", "sonnet", "opus")


def pilot_cost_per_call(summary_path: Path, arm: str, effort: str) -> Decimal:
    """The pilot's measured mean cost per call for ``arm`` at ``effort``, from ``pilot-summary.json``."""
    try:
        document = json.loads(summary_path.read_text(encoding="utf-8"))
        levels = document["arm_levels"]
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise OfficialError(
            f"cannot read the pilot's costs from {summary_path}: {error}"
        ) from error
    found = [level for level in levels if level.get("arm") == arm and level.get("effort") == effort]
    if len(found) != 1:
        raise OfficialError(f"{summary_path} has {len(found)} entries for {arm} at {effort}, not 1")
    try:
        return Decimal(str(found[0]["mean_cost_per_call"]))
    except (KeyError, ArithmeticError) as error:
        raise OfficialError(f"{arm} at {effort}: no readable mean_cost_per_call") from error


# --- the status (§6.1): counts only, never a label or a score ----------------------------------


@dataclass(frozen=True)
class Status:
    run_id: str
    calls: int
    replies: int
    no_reply: int
    absent: int
    attempts: int
    open_batches: int
    lock_hashes: dict[str, int]
    commits: dict[str, int]
    answering: dict[str, int]
    stops: dict[str, int]
    outcomes: dict[str, int]


def status(directory: Path, calls: Sequence[MatchingCall]) -> Status:
    """What a run folder holds, as counts: never a label, a judgment or an accuracy."""
    replies = no_reply = absent = 0
    lock_hashes: dict[str, int] = {}
    commits: dict[str, int] = {}
    answering: dict[str, int] = {}
    stops: dict[str, int] = {}
    outcomes: dict[str, int] = {}

    def bump(counts: dict[str, int], key: str) -> None:
        counts[key] = counts.get(key, 0) + 1

    have = store.saved_replies(directory) if directory.is_dir() else set()
    for call in calls:
        if call.request_id not in have:
            absent += 1
            continue
        record = store.read_reply(directory, call.request_id)
        provenance = record.provenance
        bump(lock_hashes, (provenance.lock_sha256 or "none")[:12])
        bump(commits, provenance.git_commit[:12])
        if record.outcome == "no reply":
            no_reply += 1
            bump(outcomes, "no reply")
            continue
        replies += 1
        bump(answering, provenance.answering_model or "none")
        reply = record.reply or {}
        bump(stops, str(reply.get("stop_reason", reply.get("done_reason"))))
        try:
            view = view_of(record)
            parsed = parse(view, kind=call.kind, criterion_count=call.criterion_count)
        except NotAnAnswer as error:
            bump(outcomes, f"not an answer ({type(error).__name__})")
            continue
        except (UnknownStop, KeyError, TypeError) as error:
            bump(outcomes, f"unreadable ({type(error).__name__})")
            continue
        bump(outcomes, parsed.outcome)
    attempts = len(list(directory.glob("*.attempt-*.json"))) if directory.is_dir() else 0
    open_batches = 0
    if directory.is_dir():
        submitted, collected = _batches(directory)
        open_batches = len(submitted) - len(collected)
    return Status(
        directory.name,
        len(calls),
        replies,
        no_reply,
        absent,
        attempts,
        open_batches,
        lock_hashes,
        commits,
        answering,
        stops,
        outcomes,
    )


def status_lines(found: Status) -> list[str]:
    def counts(values: dict[str, int]) -> str:
        return ", ".join(f"{key} {count}" for key, count in sorted(values.items())) or "none"

    return [
        f"{found.run_id}: {found.calls} calls; {found.replies} replies, {found.no_reply} no reply, "
        f"{found.absent} with no record; {found.attempts} failed attempts; {found.open_batches} open Batch(es)",
        f"  lock hash: {counts(found.lock_hashes)}",
        f"  commit: {counts(found.commits)}",
        f"  answering model: {counts(found.answering)}",
        f"  stop reason: {counts(found.stops)}",
        f"  parser outcome (per call; never a label or a score): {counts(found.outcomes)}",
    ]
