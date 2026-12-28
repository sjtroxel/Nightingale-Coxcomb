"""A Batch's files, read and checked, and what became of each request (Phase 5 Part B doc §10.1).

A run's folder holds, for each numbered Batch of a stage and each written once: ``<stage>-<n>.requests.json``
(the bodies, before the send), ``.batch.json`` (the Batch's ID), ``.replies.jsonl`` (as returned) and
``.collected.json`` (what became of each request).

*Moved here from ``runfiles.py`` on 2026-12-28,* unchanged, so that the trial finder's runner reads its
folders with the same code. This module only reads, and knows no story and no trial. A file that is missing,
extra or malformed is refused, never read as "nothing there".
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from nightingale_coxcomb.demo import DemoError
from nightingale_coxcomb.demo.requests import Call
from nightingale_coxcomb.instrument.request_body import body_sha256
from nightingale_coxcomb.run import store

SCHEMA_VERSION = 1
MAX_TRIES = 4  # the first send and three more, for a request that never got an answer
# An errored request with one of these has no answer and may be sent again; any other error is our request's
# fault or our account's, and stops the run for a person.
RETRYABLE = ("api_error", "overloaded_error", "rate_limit_error", "timeout_error")
OUTCOMES = ("succeeded", "expired", "errored", "canceled")


STAGE_FILE = re.compile(
    r"([a-z]+)-([1-9][0-9]*)\.(requests\.json|batch\.json|replies\.jsonl|collected\.json)"
)


class RunError(DemoError):
    """A run folder or a run command is refused."""


def folder_of(runs: Path, run_id: str) -> Path:
    if not store.RUN_ID.fullmatch(run_id):
        raise RunError(f"run ID {run_id!r} must match [a-z0-9][a-z0-9-]{{0,63}}")
    return runs / run_id


def load(path: Path) -> Any:
    try:
        return json.loads(path.read_bytes().decode("utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as error:
        raise RunError(f"{path}: cannot be read as JSON ({type(error).__name__})") from error


def exactly(value: Any, keys: Sequence[str], where: str) -> dict[str, Any]:
    if not isinstance(value, dict) or sorted(value) != sorted(keys):
        raise RunError(f"{where}: does not hold exactly the fields {', '.join(keys)}")
    return value


@dataclass(frozen=True)
class Batch:
    """One numbered Batch of a stage: what has been written of it so far."""

    n: int
    requests: Mapping[str, Mapping[str, Any]]  # ID -> {sha256, positions, body}
    batch: Mapping[str, Any] | None = None
    replies: Mapping[str, Mapping[str, Any]] | None = None
    collected: Mapping[str, Any] | None = None


def _requests_file(path: Path, stage: str) -> dict[str, Any]:
    record = exactly(load(path), ("schema_version", "stage", "requests"), str(path))
    listed = record["requests"]
    if record["stage"] != stage or not isinstance(listed, dict) or not listed:
        raise RunError(f"{path}: not this stage's requests")
    for request_id, entry in listed.items():
        where = f"{path}: {request_id}"
        entry = exactly(entry, ("sha256", "positions", "body"), where)
        if not isinstance(entry["body"], dict) or body_sha256(entry["body"]) != entry["sha256"]:
            raise RunError(f"{where}: the body does not match its SHA-256")
    return listed


def _replies_file(path: Path) -> dict[str, dict[str, Any]]:
    try:
        text = path.read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise RunError(f"{path}: cannot be read ({type(error).__name__})") from error
    found: dict[str, dict[str, Any]] = {}
    previous = ""
    for number, row in enumerate(text.split("\n")[:-1], start=1):
        where = f"{path}: line {number}"
        try:
            item = json.loads(row)
        except ValueError:
            raise RunError(f"{where}: is not JSON") from None
        if not isinstance(item, dict) or not isinstance(item.get("custom_id"), str):
            raise RunError(f"{where}: has no custom_id")
        request_id = item["custom_id"]
        if request_id <= previous or not isinstance(item.get("result"), dict):
            raise RunError(f"{where}: out of order, twice, or with no result")
        previous = request_id
        found[request_id] = item
    if not text.endswith("\n"):
        raise RunError(f"{path}: does not end with a newline")
    return found


def read_stage(folder: Path, stage: str) -> list[Batch]:
    """A stage's Batches in order, each file checked against the ones before it."""
    present: dict[int, set[str]] = {}
    for path in sorted(folder.iterdir()) if folder.is_dir() else []:
        match = STAGE_FILE.fullmatch(path.name)
        if match and match[1] == stage:
            present.setdefault(int(match[2]), set()).add(match[3])
    if sorted(present) != list(range(1, len(present) + 1)):
        raise RunError(f"{folder}: the {stage} Batches are not numbered 1, 2, 3 ...")
    found = []
    for n in sorted(present):
        kinds = present[n]
        base = folder / f"{stage}-{n}"
        where = f"{base}"
        if "requests.json" not in kinds:
            raise RunError(f"{where}: has files and no requests.json")
        sent = _requests_file(Path(f"{base}.requests.json"), stage)
        batch = replies = collected = None
        if "batch.json" in kinds:
            batch = exactly(
                load(Path(f"{base}.batch.json")),
                (
                    "schema_version",
                    "stage",
                    "batch_id",
                    "request_ids",
                    "submitted_utc",
                    "git_commit",
                    "prices",
                ),
                f"{where}.batch.json",
            )
            if batch["stage"] != stage or sorted(batch["request_ids"]) != sorted(sent):
                raise RunError(f"{where}.batch.json: its request IDs are not the requests'")
        elif n != len(present):
            raise RunError(f"{where}: was never sent and a later Batch exists")
        if "replies.jsonl" in kinds:
            if batch is None:
                raise RunError(f"{where}: has replies and no batch.json")
            replies = _replies_file(Path(f"{base}.replies.jsonl"))
            if sorted(replies) != sorted(batch["request_ids"]):
                raise RunError(f"{where}.replies.jsonl: its IDs are not the Batch's")
        if "collected.json" in kinds:
            if replies is None:
                raise RunError(f"{where}: was collected and has no replies")
            collected = exactly(
                load(Path(f"{base}.collected.json")),
                (
                    "schema_version",
                    "batch_id",
                    "collected_utc",
                    "batch_created_utc",
                    "batch_ended_utc",
                    "requests",
                ),
                f"{where}.collected.json",
            )
            if batch is None or collected["batch_id"] != batch["batch_id"]:
                raise RunError(f"{where}.collected.json: is another Batch's")
            if sorted(collected["requests"]) != sorted(batch["request_ids"]) or not all(
                isinstance(entry, dict) and entry.get("outcome") in OUTCOMES
                for entry in collected["requests"].values()
            ):
                raise RunError(f"{where}.collected.json: its requests are not the Batch's")
        found.append(Batch(n, sent, batch, replies, collected))
    return found


# --- what became of each request ------------------------------------------------------


@dataclass
class Stage:
    batches: list[Batch]
    failures: dict[str, int] = field(default_factory=dict)  # tries with no answer
    replies: dict[str, Mapping[str, Any]] = field(default_factory=dict)  # the answer, once
    rejected: dict[str, str] = field(default_factory=dict)  # our fault: stops the run
    canceled: list[str] = field(default_factory=list)

    def final(self, request_id: str) -> bool:
        """An answer, or ``MAX_TRIES`` tries without one. Either way it is never sent again."""
        return request_id in self.replies or self.failures.get(request_id, 0) >= MAX_TRIES

    @property
    def open(self) -> list[int]:
        """Sent and not yet collected."""
        return [b.n for b in self.batches if b.batch is not None and b.collected is None]


def stage_state(folder: Path, stage: str) -> Stage:
    state = Stage(read_stage(folder, stage))
    for batch in state.batches:
        if batch.collected is None:
            continue
        assert batch.replies is not None  # read_stage requires it
        for request_id, entry in batch.collected["requests"].items():
            outcome, error = entry["outcome"], entry.get("error_type")
            if outcome == "succeeded":
                if batch.replies[request_id]["result"].get("type") != "succeeded":
                    raise RunError(f"{request_id}: collected says succeeded and its reply does not")
                state.replies[request_id] = batch.replies[request_id]
            elif outcome == "expired" or (outcome == "errored" and error in RETRYABLE):
                state.failures[request_id] = state.failures.get(request_id, 0) + 1
            elif outcome == "errored":
                state.rejected[request_id] = str(error)
            else:
                state.canceled.append(request_id)
    return state


def verify_sent(state: Stage, calls: Sequence[Call]) -> None:
    """Every request that was sent is the request these inputs build now, byte for byte."""
    by_id = {call.request_id: call for call in calls}
    for batch in state.batches:
        if batch.batch is None:
            continue
        for request_id, entry in batch.requests.items():
            call = by_id.get(request_id)
            if call is None or body_sha256(call.body) != entry["sha256"]:
                raise RunError(
                    f"{request_id}: what was sent is not what these inputs and this code build now"
                )
