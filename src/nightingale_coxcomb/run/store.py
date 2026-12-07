"""The write-once store: every record is a file that is created once and never changed.

**A file is opened with exclusive create (``"xb"``), written, flushed, ``fsync``-ed, and then made read-only**
(mode ``0o444``). A second write to the same path raises ``AlreadyWritten`` and leaves the file's bytes alone.
The store takes its base folder as an argument, so a test never touches ``benchmark/runs/``.

**Resume** (``planning/04`` §4.2): a request ID that has a reply file is skipped. A request file that already
exists must be byte-identical to the one that would be written, or ``RequestChanged`` is raised: a resumed run
sends the identical request, never a changed one. Attempts are counted by counting their files, so the count
survives a restart and nothing is ever appended to.

Dev runs live at ``benchmark/runs/dev/<run-id>/``; a run ID matches ``[a-z0-9][a-z0-9-]{0,63}``.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

from nightingale_coxcomb.instrument.request_builder import CUSTOM_ID
from nightingale_coxcomb.run.records import (
    AttemptRecord,
    ReplyRecord,
    RequestRecord,
    dump,
    load,
)

DEV_RUNS = Path("benchmark/runs/dev")
RUN_ID = re.compile(r"[a-z0-9][a-z0-9-]{0,63}")


class AlreadyWritten(Exception):
    """A record already exists at this path; records are never overwritten."""


class RequestChanged(Exception):
    """A resumed run would send a request that differs from the one already saved."""


def run_dir(base: Path, run_id: str) -> Path:
    """``<base>/<run-id>/``, created if it is missing. The run ID is checked first."""
    if not RUN_ID.fullmatch(run_id):
        raise ValueError(f"run ID {run_id!r} must match [a-z0-9][a-z0-9-]{{0,63}}")
    directory = base / run_id
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def write_once(path: Path, data: bytes) -> None:
    """Create ``path`` with ``data``, durably, then make it read-only. Never overwrites."""
    try:
        handle = path.open("xb")
    except FileExistsError:
        raise AlreadyWritten(f"{path} already exists: records are write-once") from None
    try:
        with handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
    except BaseException:
        # Only this call's own, half-written file is removed: exclusive create proved it was ours.
        path.unlink(missing_ok=True)
        raise
    path.chmod(0o444)


def _check_id(request_id: str) -> str:
    if not CUSTOM_ID.fullmatch(request_id):
        raise ValueError(f"{request_id!r} is not a valid request ID")
    return request_id


def save_request(directory: Path, record: RequestRecord) -> bool:
    """Save a request record. True if written; False if an identical one was already there (a resume)."""
    path = directory / record.filename
    data = dump(record)
    if path.exists():
        if path.read_bytes() != data:
            raise RequestChanged(
                f"{path} exists and differs from the request that would be sent: a resumed run must "
                "send the identical request"
            )
        return False
    write_once(path, data)
    return True


def save_reply(directory: Path, record: ReplyRecord) -> None:
    """Save a reply record, once. Called before anything parses the reply."""
    write_once(directory / record.filename, dump(record))


def save_attempt(directory: Path, record: AttemptRecord) -> None:
    """Save one failed attempt, once, as its own file."""
    write_once(directory / record.filename, dump(record))


def saved_replies(directory: Path) -> set[str]:
    """The request IDs that have a reply file. A resumed run skips every one of them."""
    return {path.name.removesuffix(".reply.json") for path in directory.glob("*.reply.json")}


def attempt_count(directory: Path, request_id: str) -> int:
    """How many failed attempts are saved for this request, across every restart."""
    return len(list(directory.glob(f"{_check_id(request_id)}.attempt-*.json")))


def read_reply(directory: Path, request_id: str) -> ReplyRecord:
    return load(ReplyRecord, (directory / f"{_check_id(request_id)}.reply.json").read_bytes())
