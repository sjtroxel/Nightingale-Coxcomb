"""The scoring lock: ``benchmark/lock-scoring.json`` freezes the scoring assembly before any official reply.

Phase 3 IMPLEMENTATION doc §10.4, D2 (a), his decision 2026-12-15; the deviations log, entry 2. ``eval-v1``
holds every piece of the analysis (``instrument/``) and nothing that reads a run folder into it, so that code,
``src/nightingale_coxcomb/assemble.py``, is written in Phase 3. **This file is written once, before the first
official Batch**, and every official command and the scoring refuse unless it matches. So the assembly is
fixed before any official reply exists, as the instrument was at the tag.

**What it holds:** the SHA-256 of each file in ``FILES`` (today ``assemble.py`` alone: every other file the
assembly reads, the label file through the manifest, the alignment map, the exclusion list and the test set,
is already in ``lock.json``); the SHA-256 of ``lock.json`` it was written beside, so it cannot be carried to
another lock; and the commit it was written from. **It is never overwritten**: a fix after it is written is a
second file, ``lock-scoring-2.json``, with an entry in the deviations log (§10.5), and the gate reads the
highest-numbered one that exists.

Run code, not frozen, like ``lock.py``: a bug here is fixed and logged.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from nightingale_coxcomb.run import lock, store

FIRST = Path("benchmark/lock-scoring.json")
FILES = ("src/nightingale_coxcomb/assemble.py",)
_LATER = re.compile(r"lock-scoring-(\d+)\.json")


class LockScoringError(Exception):
    """The scoring lock cannot be written, read or matched. Nothing was written or sent."""


Sha256 = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]


class ScoringLock(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    lock_scoring_version: Literal[1]
    protocol: Literal["eval-v1"]
    lock_sha256: Sha256  # the SHA-256 of lock.json's bytes when this was written
    written_from_commit: Annotated[str, Field(pattern=r"^[0-9a-f]{40}$")]
    files: dict[str, Sha256]


def path_of(n: int) -> Path:
    """The n-th scoring lock's path: ``lock-scoring.json`` for 1, ``lock-scoring-<n>.json`` after."""
    return FIRST if n == 1 else FIRST.with_name(f"lock-scoring-{n}.json")


def number_of(path: Path) -> int:
    """1 for ``lock-scoring.json``, n for ``lock-scoring-<n>.json``."""
    if path.name == FIRST.name:
        return 1
    match = _LATER.fullmatch(path.name)
    if match is None:
        raise LockScoringError(f"{path.name} is not a scoring lock's name")
    return int(match.group(1))


def current(root: Path) -> Path | None:
    """The highest-numbered scoring lock that exists, or None if none does."""
    folder = root / FIRST.parent
    if not (root / FIRST).is_file():
        later = sorted(folder.glob("lock-scoring-*.json")) if folder.is_dir() else []
        if later:
            raise LockScoringError(
                f"{later[0].name} exists without {FIRST.name}: the scoring locks are numbered from 1"
            )
        return None
    numbers = [1]
    for found in folder.glob("lock-scoring-*.json"):
        match = _LATER.fullmatch(found.name)
        if match is None or int(match.group(1)) < 2:
            raise LockScoringError(f"{found.name} is not a scoring lock's name")
        numbers.append(int(match.group(1)))
    numbers.sort()
    if numbers != list(range(1, len(numbers) + 1)):
        raise LockScoringError(
            f"the scoring locks are not numbered 1, 2, ... without a gap: {numbers}"
        )
    return path_of(numbers[-1])


def render(scoring: ScoringLock) -> bytes:
    return (json.dumps(scoring.model_dump(mode="json"), indent=2, sort_keys=True) + "\n").encode()


def load(path: Path) -> ScoringLock:
    try:
        return ScoringLock.model_validate_json(path.read_bytes(), strict=True)
    except OSError as error:
        raise LockScoringError(f"cannot read {path}: {error}") from error
    except ValidationError as error:
        raise LockScoringError(f"{path} is not a scoring lock: {error}") from error


def _lock_sha256(root: Path) -> str:
    try:
        return hashlib.sha256((root / lock.LOCK).read_bytes()).hexdigest()
    except OSError as error:
        raise LockScoringError(f"cannot read {lock.LOCK}: {error}") from error


def compute(root: Path) -> ScoringLock:
    files: dict[str, str] = {}
    for name in FILES:
        digest = lock.file_sha256(root, name)
        if digest is None:
            raise LockScoringError(f"the scoring file {name} is missing")
        files[name] = digest
    try:
        return ScoringLock(
            lock_scoring_version=1,
            protocol="eval-v1",
            lock_sha256=_lock_sha256(root),
            written_from_commit=lock.head_commit(root),
            files=files,
        )
    except (ValidationError, lock.LockError) as error:
        raise LockScoringError(f"the scoring lock cannot be built: {error}") from error


def write(root: Path) -> tuple[Path, ScoringLock]:
    """Write the next scoring lock once: ``lock-scoring.json``, or ``lock-scoring-<n+1>.json`` after it.

    Refused unless ``lock.json`` exists and is committed in ``HEAD``, and unless every file in ``FILES`` is
    tracked and unmodified against ``HEAD`` (so the commit it records holds exactly the bytes it hashes).
    """
    if not (root / lock.LOCK).is_file() or not lock.committed_in_head(root, lock.LOCK.as_posix()):
        raise LockScoringError(f"{lock.LOCK} must exist and be committed in HEAD first")
    entries = lock.status_entries(root, "--untracked-files=all", "--", *FILES)
    if entries:
        raise LockScoringError(
            "the scoring lock is not written: these files are not committed as they are (git: "
            + "; ".join(entries)
            + ")"
        )
    existing = current(root)
    target = path_of(1 if existing is None else number_of(existing) + 1)
    scoring = compute(root)
    store.write_once(root / target, render(scoring))
    return target, scoring


def differences(root: Path, scoring: ScoringLock) -> list[str]:
    """Every way the tree differs from a scoring lock: a file changed or missing, or another lock.json."""
    found: list[str] = []
    for name in sorted(set(FILES) | set(scoring.files)):
        if name not in FILES:
            found.append(f"the scoring lock names a file that is not a scoring file: {name}")
        elif name not in scoring.files:
            found.append(f"the scoring file {name} is not in the scoring lock")
        else:
            digest = lock.file_sha256(root, name)
            if digest is None:
                found.append(f"the scoring file {name} is missing")
            elif digest != scoring.files[name]:
                found.append(f"the scoring assembly differs from its lock: {name}")
    try:
        if _lock_sha256(root) != scoring.lock_sha256:
            found.append(f"the scoring lock was written beside another {lock.LOCK}")
    except LockScoringError as error:
        found.append(str(error))
    return found


def check(root: Path) -> list[str]:
    """What stands between this tree and official use of the scoring assembly: no scoring lock, one that is
    not committed in ``HEAD``, or a difference. Empty when it matches."""
    try:
        path = current(root)
    except LockScoringError as error:
        return [str(error)]
    if path is None:
        return [
            f"no scoring lock: {FIRST} is written once, before the first official Batch "
            "(`lock-scoring --write`)"
        ]
    if not lock.committed_in_head(root, path.as_posix()):
        return [f"{path.as_posix()} is not committed in HEAD"]
    try:
        scoring = load(root / path)
    except LockScoringError as error:
        return [str(error)]
    return differences(root, scoring)
