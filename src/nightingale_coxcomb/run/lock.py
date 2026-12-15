"""The lock: what ``eval-v1`` freezes, how it is hashed, and the file (Phase 2.5 IMPLEMENTATION doc §9).

``benchmark/lock.json`` holds the SHA-256 of every frozen file and set, the model identities, and, for the
record only, ``uv.lock``'s hash and the commit it was written from. **It is the authority for every hash**
(``planning/07`` §14.1). This module lists the frozen files, hashes them, writes the file once and reads it
back; ``gate.py`` compares. Run code, not frozen: a bug here is fixed and logged like any run-code fix.

**Hashing** is Horizon Compact's scheme: a set's SHA-256 is over each file's repo-relative POSIX path, a zero
byte, its bytes, a zero byte, in sorted path order, so a rename or an added file changes it. A single file's
hash is its plain SHA-256. **A set is listed from the disk by its pattern, never filtered through git**, so an
untracked module inside ``instrument/`` (which Python would import) shows as a difference. ``__pycache__``
and ``.pyc`` are never listed. A missing or unreadable file is never a match.

*Changed 2026-12-13 (Opus's review of step 4):* the instrument set lists **every file** under ``instrument/``,
not only ``.py`` files, because Python imports a compiled extension module (``parser.*.so``) before
``parser.py``. Nothing but ``.py`` files is there today, so the hashes are unchanged.

The test set's two paths are built from ``count_tokens.TEST_SET_PATH``: no other ``run/`` module names the
test set's folder (``tests/test_architecture.py``). Here the files are only hashed, never parsed.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from nightingale_coxcomb.run import count_tokens, eval_settings, store

LOCK = Path("benchmark/lock.json")
LOCK_VERSION = 1
PROTOCOL = "eval-v1"

SPEC = "docs/planning/07-EVAL-SPEC.md"
PROMPT_DIR = "benchmark/prompts/matching-v1"
ALIGNMENT = "benchmark/alignment/alignment-v1.jsonl"
EXCLUSIONS = "benchmark/exclusions/exclusions-v2.toml"
SETTINGS = eval_settings.EVAL_SETTINGS.as_posix()
INPUTS = "benchmark/inputs/manifest.toml"
INSTRUMENT_DIR = "src/nightingale_coxcomb/instrument"
INSTRUMENT_EXTRA = ("src/nightingale_coxcomb/fetch.py", "src/nightingale_coxcomb/score.py")
UV_LOCK = "uv.lock"

TEST_SET = count_tokens.TEST_SET_PATH.as_posix()
TEST_SET_RECORD = count_tokens.TEST_SET_PATH.with_suffix(".toml").as_posix()

# Each single frozen file, and what a refusal calls it (§9.1's kinds).
SINGLE_FILES: dict[str, str] = {
    SPEC: "spec",
    TEST_SET: "test set",
    TEST_SET_RECORD: "test set",
    ALIGNMENT: "alignment",
    EXCLUSIONS: "exclusions",
    SETTINGS: "settings",
    INPUTS: "inputs",
}
SET_NAMES: tuple[Literal["prompt", "instrument"], ...] = ("prompt", "instrument")


class LockError(Exception):
    """The lock cannot be computed, written or read. Nothing was written."""


# --- listing and hashing -------------------------------------------------------------------------


def _walk(root: Path, directory: str, suffix: str) -> list[str]:
    """Every file under ``root/directory`` with ``suffix``, as repo-relative POSIX paths, sorted. From the
    disk, links followed, bytecode left out."""
    found: list[str] = []
    for folder, names, files in os.walk(root / directory, followlinks=True):
        names[:] = [name for name in names if name != "__pycache__"]
        for name in files:
            if name.endswith(suffix) and not name.endswith(".pyc"):
                found.append((Path(folder) / name).relative_to(root).as_posix())
    return sorted(found)


def set_members(root: Path, name: str) -> list[str]:
    """The files of one frozen set, as they are on disk now."""
    if name == "prompt":
        return _walk(root, PROMPT_DIR, "")
    if name == "instrument":
        extra = [path for path in INSTRUMENT_EXTRA if (root / path).is_file()]
        return sorted([*_walk(root, INSTRUMENT_DIR, ""), *extra])
    raise ValueError(f"not a frozen set: {name!r}")


def _read(path: Path) -> bytes | None:
    try:
        return path.read_bytes()
    except OSError:
        return None


def file_sha256(root: Path, name: str) -> str | None:
    """The file's plain SHA-256, or None if it is missing or unreadable (never a match)."""
    body = _read(root / name)
    return None if body is None else hashlib.sha256(body).hexdigest()


@dataclass(frozen=True)
class SetHash:
    sha256: str
    files: dict[str, str]


def hash_set(root: Path, names: list[str]) -> SetHash:
    """The set's hash and each member's. A member that cannot be read raises ``LockError``."""
    total = hashlib.sha256()
    files: dict[str, str] = {}
    for name in sorted(names):
        body = _read(root / name)
        if body is None:
            raise LockError(f"cannot read the frozen file {name}")
        total.update(name.encode("utf-8") + b"\0" + body + b"\0")
        files[name] = hashlib.sha256(body).hexdigest()
    return SetHash(total.hexdigest(), files)


# --- the file ------------------------------------------------------------------------------------


class _Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


Sha256 = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]


class FrozenSet(_Frozen):
    sha256: Sha256
    files: dict[str, Sha256]


class Sets(_Frozen):
    prompt: FrozenSet
    instrument: FrozenSet


class ClaudeIdentity(_Frozen):
    haiku: str
    sonnet: str
    opus: str
    effort: str
    max_tokens: int


class LocalIdentity(_Frozen):
    base_model: str
    base_digest: Sha256
    ollama_version: str


class RecordOnly(_Frozen):
    uv_lock_sha256: Sha256


class LockFile(_Frozen):
    lock_version: Literal[1]
    protocol: Literal["eval-v1"]
    written_from_commit: Annotated[str, Field(pattern=r"^[0-9a-f]{40}$")]
    files: dict[str, Sha256]
    sets: Sets
    claude: ClaudeIdentity
    local: LocalIdentity
    record_only: RecordOnly


def render(lock: LockFile) -> bytes:
    """§9.2's form: sorted keys, a two-space indent, a final newline."""
    return (json.dumps(lock.model_dump(mode="json"), indent=2, sort_keys=True) + "\n").encode()


def load(path: Path) -> tuple[LockFile, str]:
    """The lock and the SHA-256 of its bytes. ``LockError`` if unreadable or not a version 1 lock."""
    body = _read(path)
    if body is None:
        raise LockError(f"cannot read the lock {path}")
    try:
        document = json.loads(body)
    except ValueError as error:
        raise LockError(f"the lock {path} is not JSON: {error}") from error
    version = document.get("lock_version") if isinstance(document, dict) else None
    if type(version) is not int or version != LOCK_VERSION:
        raise LockError(
            f"the lock {path} has lock_version {version!r}, which this code does not know"
        )
    try:
        lock = LockFile.model_validate_json(body, strict=True)
    except ValidationError as error:
        raise LockError(f"the lock {path} is not in the lock's form: {error}") from error
    return lock, hashlib.sha256(body).hexdigest()


# --- git -----------------------------------------------------------------------------------------


def git(root: Path, *args: str) -> str:
    """git's output in ``root``, or ``LockError``."""
    try:
        done = subprocess.run(
            ["git", *args], cwd=root, capture_output=True, text=True, timeout=120, check=False
        )
    except (OSError, subprocess.SubprocessError) as error:
        raise LockError(f"cannot run git: {error}") from error
    if done.returncode != 0:
        raise LockError(f"git {args[0]} failed: {done.stderr.strip()[:300]}")
    return done.stdout


def bytes_at(root: Path, commit: str, name: str) -> bytes | None:
    """``name``'s bytes at ``commit``, or None if that commit does not hold it (or git cannot run)."""
    try:
        done = subprocess.run(
            ["git", "show", f"{commit}:{name}"],
            cwd=root,
            capture_output=True,
            timeout=120,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout if done.returncode == 0 else None


def head_bytes(root: Path, name: str) -> bytes | None:
    """``name``'s bytes as ``HEAD`` holds them, or None if ``HEAD`` does not hold it."""
    return bytes_at(root, "HEAD", name)


def head_commit(root: Path) -> str:
    return git(root, "rev-parse", "HEAD").strip()


def committed_in_head(root: Path, name: str) -> bool:
    """Whether ``HEAD`` holds ``name``. An untracked lock passes a clean-tree check without being in HEAD."""
    try:
        git(root, "cat-file", "-e", f"HEAD:{name}")
    except LockError:
        return False
    return True


def status_entries(root: Path, *args: str) -> list[str]:
    """``git status --porcelain -z`` entries (``XY path``), renames not paired."""
    out = git(root, "status", "--porcelain", "-z", "--no-renames", *args)
    return [entry for entry in out.split("\0") if entry]


def not_committed(root: Path) -> list[str]:
    """Every frozen path, and ``uv.lock`` (recorded with the commit), that is untracked, ignored or differs
    from ``HEAD``, as git reports it."""
    paths = [*SINGLE_FILES, PROMPT_DIR, INSTRUMENT_DIR, *INSTRUMENT_EXTRA, UV_LOCK]
    entries = status_entries(root, "--untracked-files=all", "--ignored=matching", "--", *paths)
    return [
        entry
        for entry in entries
        if "__pycache__" not in entry[3:] and not entry[3:].endswith(".pyc")
    ]


# --- computing and writing -------------------------------------------------------------------------


def compute(root: Path) -> LockFile:
    """Everything the lock holds, from the files on disk and ``HEAD``. A missing frozen file is refused."""
    files: dict[str, str] = {}
    for name in SINGLE_FILES:
        digest = file_sha256(root, name)
        if digest is None:
            raise LockError(f"the frozen file {name} is missing")
        files[name] = digest
    missing = [name for name in INSTRUMENT_EXTRA if not (root / name).is_file()]
    if missing:
        raise LockError(f"the frozen file {missing[0]} is missing")
    sets: dict[str, FrozenSet] = {}
    for name in SET_NAMES:
        members = set_members(root, name)
        if not members:
            raise LockError(f"the frozen set {name} is empty")
        hashed = hash_set(root, members)
        sets[name] = FrozenSet(sha256=hashed.sha256, files=hashed.files)
    uv_lock = file_sha256(root, UV_LOCK)
    if uv_lock is None:
        raise LockError(f"{UV_LOCK} is missing")
    settings = eval_settings.load_eval_settings(root / SETTINGS)
    claude, local = settings.claude, settings.local
    try:
        return LockFile(
            lock_version=1,
            protocol="eval-v1",
            written_from_commit=head_commit(root),
            files=files,
            sets=Sets(prompt=sets["prompt"], instrument=sets["instrument"]),
            claude=ClaudeIdentity(
                haiku=claude.models["haiku"],
                sonnet=claude.models["sonnet"],
                opus=claude.models["opus"],
                effort=claude.effort,
                max_tokens=claude.max_tokens,
            ),
            local=LocalIdentity(
                base_model=local.base_model,
                base_digest=local.base_digest,
                ollama_version=local.ollama_version,
            ),
            record_only=RecordOnly(uv_lock_sha256=uv_lock),
        )
    except ValidationError as error:
        raise LockError(f"the lock cannot be built: {error}") from error


def write(root: Path, lock_path: Path = LOCK) -> LockFile:
    """Write the lock once. Refused if it exists, if any frozen file is not committed as it is, or if a file
    that the settings' ``[inputs]`` names is missing."""
    path = root / lock_path
    if path.exists():  # first: nothing else is read
        raise LockError(f"{lock_path} already exists: a lock is never overwritten")
    problems = [f"not committed as it is (git: {entry})" for entry in not_committed(root)]
    settings = eval_settings.load_eval_settings(root / SETTINGS)
    for name in settings.inputs.model_dump().values():
        if not (root / name).is_file():
            problems.append(f"a file the settings' [inputs] names is missing: {name}")
    if problems:
        raise LockError("the lock is not written:\n  " + "\n  ".join(problems))
    lock = compute(root)
    store.write_once(path, render(lock))
    return lock


# --- comparing -----------------------------------------------------------------------------------


def differences(root: Path, lock: LockFile) -> list[str]:
    """Every frozen file or set member that differs from the lock, was added or was removed, all of them."""
    found: list[str] = []
    for name in sorted(set(SINGLE_FILES) | set(lock.files)):
        if name not in SINGLE_FILES:
            found.append(f"the lock names a file that is not frozen: {name}")
        elif name not in lock.files:
            found.append(f"{SINGLE_FILES[name]} is not in the lock: {name}")
        else:
            digest = file_sha256(root, name)
            if digest is None:
                found.append(f"{SINGLE_FILES[name]}: removed since eval-v1: {name}")
            elif digest != lock.files[name]:
                found.append(f"{SINGLE_FILES[name]} differs from eval-v1: {name}")
    for set_name in SET_NAMES:
        locked: FrozenSet = getattr(lock.sets, set_name)
        members = set_members(root, set_name)
        before = len(found)
        for name in sorted(set(members) | set(locked.files)):
            if name not in locked.files:
                found.append(f"{set_name}: added since eval-v1: {name}")
            elif name not in members:
                found.append(f"{set_name}: removed since eval-v1: {name}")
            elif file_sha256(root, name) != locked.files[name]:
                found.append(f"{set_name} differs from eval-v1: {name}")
        if len(found) == before:
            try:
                if hash_set(root, members).sha256 != locked.sha256:
                    found.append(f"{set_name}: the set's hash differs from eval-v1")
            except LockError as error:
                found.append(str(error))
    return found
