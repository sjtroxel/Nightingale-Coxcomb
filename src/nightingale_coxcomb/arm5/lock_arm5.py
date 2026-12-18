"""The arm-5 stage locks, ``benchmark/lock-arm5-<stage>.json`` (Phase 4 Part 1 IMPLEMENTATION doc §6.1).

The form of the scoring lock (``run/lock_scoring.py``): the addendum's SHA-256, the SHA-256 of every file
the stage depends on, the SHA-256 of ``lock.json``'s bytes, the SHA-256 of the previous stage's lock file
(none for stage 1), and the commit it was written from. **A lock is never overwritten.** A fix is
``lock-arm5-<stage>-2.json`` (then ``-3``), with an entry in the deviations log: ``write`` numbers it so
only when the current lock no longer matches the tree, and refuses when it does.

``lock-arm5-check`` (in ``make check``) compares every existing stage with the tree, and passes, saying
so, when none exists.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from nightingale_coxcomb.arm5 import addendum, draws
from nightingale_coxcomb.run import lock, store

FOLDER = Path("benchmark")
_NAME = re.compile(r"lock-arm5-(\d+)(?:-(\d+))?\.json")
EVIDENCE = Path("docs/phases/evidence/phase-4")

# What each stage's values were made from or will be run by. Stage 3 (Part 2) hashes the training environment,
# the export's check and arm 5's own Modelfile.
DEPENDENCIES: dict[int, tuple[str, ...]] = {
    1: (
        *(path.as_posix() for path in draws.FILES),
        "benchmark/arm5/train.py",
        "benchmark/arm5/pod.sh",
        "benchmark/arm5/compare_gguf.py",
        "benchmark/export/export.sh",
        "benchmark/export/Modelfile",
        "benchmark/arm5/Modelfile.teacher",
    ),
    2: (
        (EVIDENCE / "timing.json").as_posix(),
        (EVIDENCE / "measurements.json").as_posix(),
    ),
    3: (
        "benchmark/arm5/pip-freeze-train.txt",
        "benchmark/arm5/restore_untouched.py",
        "benchmark/arm5/Modelfile.fine",
        "benchmark/arm5/check_export.py",
        (EVIDENCE / "training/losses.json").as_posix(),
        (EVIDENCE / "training/MERGE-RECORD.json").as_posix(),
        (EVIDENCE / "training/summary.json").as_posix(),
        # rental B's own freeze: stage 3 is written only if it equals the pin above; hashed so it stays so
        (EVIDENCE / "training/pip-freeze-train.txt").as_posix(),
        (EVIDENCE / "arm5-export.json").as_posix(),
        (EVIDENCE / "rentals.json").as_posix(),
    ),
}


class LockArm5Error(Exception):
    """A stage lock cannot be written, read or matched. Nothing was written."""


Sha256 = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]


class StageLock(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    lock_arm5_version: Literal[1]
    stage: Literal[1, 2, 3]
    addendum_sha256: Sha256
    files: dict[str, Sha256]
    lock_sha256: Sha256  # the SHA-256 of lock.json's bytes
    previous_sha256: Sha256 | None  # stage n-1's lock file bytes; None for stage 1
    written_from_commit: Annotated[str, Field(pattern=r"^[0-9a-f]{40}$")]


def path_of(stage: int, n: int = 1) -> Path:
    return FOLDER / (f"lock-arm5-{stage}.json" if n == 1 else f"lock-arm5-{stage}-{n}.json")


def numbers_of(root: Path, stage: int) -> list[int]:
    """This stage's lock numbers (1 is ``lock-arm5-<stage>.json``); a gap or a stray name is refused."""
    found: list[int] = []
    folder = root / FOLDER
    for path in folder.glob("lock-arm5-*.json") if folder.is_dir() else []:
        match = _NAME.fullmatch(path.name)
        if match is None or (match[2] is not None and int(match[2]) < 2):
            raise LockArm5Error(f"{path.name} is not an arm-5 lock's name")
        if int(match[1]) == stage:
            found.append(1 if match[2] is None else int(match[2]))
    found.sort()
    if found != list(range(1, len(found) + 1)):
        raise LockArm5Error(
            f"stage {stage}'s locks are not numbered 1, 2, ... without a gap: {found}"
        )
    return found


def current(root: Path, stage: int) -> Path | None:
    """The highest-numbered lock of this stage, or None if there is none."""
    numbers = numbers_of(root, stage)
    return path_of(stage, numbers[-1]) if numbers else None


def _sha256(root: Path, name: str) -> str:
    digest = lock.file_sha256(root, name)
    if digest is None:
        raise LockArm5Error(f"{name} is missing")
    return digest


def load(path: Path) -> StageLock:
    try:
        return StageLock.model_validate_json(path.read_bytes(), strict=True)
    except OSError as error:
        raise LockArm5Error(f"cannot read {path}: {error}") from error
    except ValidationError as error:
        raise LockArm5Error(f"{path} is not an arm-5 lock: {error}") from error


def compute(root: Path, stage: int) -> StageLock:
    if stage not in DEPENDENCIES:
        raise LockArm5Error(f"the addendum has stages 1, 2 and 3, not {stage}")
    previous: str | None = None
    if stage > 1:
        path = current(root, stage - 1)
        if path is None:
            raise LockArm5Error(f"stage {stage} needs stage {stage - 1}'s lock first")
        previous = _sha256(root, path.as_posix())
    try:
        return StageLock(
            lock_arm5_version=1,
            stage=stage,  # type: ignore[arg-type]
            addendum_sha256=_sha256(root, addendum.path_of(stage).as_posix()),
            files={name: _sha256(root, name) for name in DEPENDENCIES[stage]},
            lock_sha256=_sha256(root, lock.LOCK.as_posix()),
            previous_sha256=previous,
            written_from_commit=lock.head_commit(root),
        )
    except (ValidationError, lock.LockError) as error:
        raise LockArm5Error(f"the lock cannot be built: {error}") from error


def differences(root: Path, stage: int, recorded: StageLock) -> list[str]:
    """Every way the tree differs from a stage's lock. A missing file is never a match."""
    found: list[str] = []
    if recorded.stage != stage:
        found.append(f"the lock for stage {stage} says it is stage {recorded.stage}")
    name = addendum.path_of(stage).as_posix()
    if lock.file_sha256(root, name) != recorded.addendum_sha256:
        found.append(f"{name} differs from its lock or is missing")
    for dependency in sorted(set(DEPENDENCIES[stage]) | set(recorded.files)):
        if dependency not in DEPENDENCIES[stage]:
            found.append(f"the lock names a file the stage does not depend on: {dependency}")
        elif dependency not in recorded.files:
            found.append(f"{dependency} is not in the lock")
        elif lock.file_sha256(root, dependency) != recorded.files[dependency]:
            found.append(f"{dependency} differs from its lock or is missing")
    if lock.file_sha256(root, lock.LOCK.as_posix()) != recorded.lock_sha256:
        found.append(f"the lock was written beside another {lock.LOCK}")
    if stage == 1:
        if recorded.previous_sha256 is not None:
            found.append("stage 1 names a previous lock")
    else:
        previous = current(root, stage - 1)
        if previous is None or recorded.previous_sha256 != lock.file_sha256(
            root, previous.as_posix()
        ):
            found.append(f"stage {stage - 1}'s lock is missing or is not the one this names")
    return found


def write(root: Path, stage: int) -> tuple[Path, StageLock]:
    """Write this stage's next lock, once. Refused if the current one still matches (there is nothing to fix),
    if any file it hashes is untracked, missing or differs from ``HEAD``, if the addendum does not read, or if
    the previous stage's lock is missing or does not match."""
    if stage not in DEPENDENCIES:
        raise LockArm5Error(f"the addendum has stages 1, 2 and 3, not {stage}")
    numbers = numbers_of(root, stage)
    if numbers:
        existing = path_of(stage, numbers[-1])
        if not differences(root, stage, load(root / existing)):
            raise LockArm5Error(
                f"{existing} already exists and matches the tree: it is never overwritten"
            )
    if stage > 1:
        earlier = current(root, stage - 1)
        if earlier is None:
            raise LockArm5Error(f"stage {stage} needs stage {stage - 1}'s lock first")
        if problems := differences(root, stage - 1, load(root / earlier)):
            raise LockArm5Error(f"stage {stage - 1}'s lock does not match: {'; '.join(problems)}")
    addendum.load(stage, root)  # an unreadable or incomplete addendum is never locked
    names = [addendum.path_of(stage).as_posix(), *DEPENDENCIES[stage], lock.LOCK.as_posix()]
    absent = [name for name in names if not lock.committed_in_head(root, name)]
    if absent:
        raise LockArm5Error(f"not committed in HEAD: {', '.join(absent)}")
    if entries := lock.status_entries(root, "--untracked-files=all", "--", *names):
        raise LockArm5Error(
            "these files are not committed as they are (git: " + "; ".join(entries) + ")"
        )
    recorded = compute(root, stage)
    target = path_of(stage, (numbers[-1] if numbers else 0) + 1)
    data = (json.dumps(recorded.model_dump(mode="json"), indent=2, sort_keys=True) + "\n").encode()
    store.write_once(root / target, data)
    return target, recorded


def check(root: Path) -> tuple[list[str], list[str]]:
    """(every problem, the lock files checked). No lock at all is no problem: nothing is locked yet."""
    problems: list[str] = []
    checked: list[str] = []
    for stage in DEPENDENCIES:
        try:
            path = current(root, stage)
            if path is None:
                continue
            checked.append(path.as_posix())
            problems.extend(
                f"{path.name}: {found}" for found in differences(root, stage, load(root / path))
            )
        except LockArm5Error as error:
            problems.append(str(error))
    return problems, checked
