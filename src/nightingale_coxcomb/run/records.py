"""The records a run writes: the request, the raw reply with its provenance, and each failed attempt.

**Raw first, always** (``planning/02`` §2.3): a reply is saved exactly as it came back, before anything parses
it, and never changed. Three kinds of file, each write-once (``run/store.py``):

- ``<request_id>.request.json``: the body exactly as sent, and its hash (decision D3);
- ``<request_id>.reply.json``: the reply exactly as returned, with its provenance. Its outcome is ``"reply"``,
  or ``"no reply"`` when the request never got one after §6.2's retries;
- ``<request_id>.attempt-<n>.json``: one failed attempt. **Each is its own file**, so attempts are counted
  across restarts by counting files, and nothing is ever appended to.

**A reply is never parsed unless the model that answered is the one that was asked** (``planning/07`` §5,
"Fallbacks"): ``view_of`` raises ``ModelMismatch``, so a mismatched reply can be saved but never read as an
answer.

**The skeleton's settings** (``benchmark/settings/skeleton.toml``) are read here into a frozen model.

**Provenance fields that are taken once per run, not per call**: ``git_state()`` is called by the runner at
the start of a run and passed down. Asked per reply it would say "dirty" from the second reply on, because
the run's own first record is an untracked file.
"""

from __future__ import annotations

import json
import re
import subprocess
import tomllib
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal, Self

from pydantic import BaseModel, ConfigDict, ValidationError, model_validator

from nightingale_coxcomb import fetch
from nightingale_coxcomb.instrument.parser import (
    NO_REPLY,
    ReplyView,
    anthropic_view,
    ollama_view,
)
from nightingale_coxcomb.instrument.request_body import body_sha256
from nightingale_coxcomb.instrument.request_builder import (
    TREC_QUERIES_ID,
    TREC_TRIALS_ID,
    Kind,
)
from nightingale_coxcomb.instrument.sentences import PUNKT_ID

SETTINGS = Path("benchmark/settings/skeleton.toml")

Backend = Literal["anthropic-standard", "anthropic-batch", "ollama"]
Outcome = Literal["reply", "no reply"]

# Every pinned input a request is built from: the TREC queries, the retrieved trials and Punkt's model.
REQUEST_INPUT_IDS = (TREC_QUERIES_ID, TREC_TRIALS_ID, PUNKT_ID)

_UTC = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z")
_HEX64 = re.compile(r"[0-9a-f]{64}")
_HEX40 = re.compile(r"[0-9a-f]{40}")


class ModelMismatch(Exception):
    """The model that answered is not the model that was asked: an error, never an answer."""


class _Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


def utc_now() -> str:
    """Now, in UTC, to the second: ``2026-12-07T16:04:05Z``."""
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


# --- the skeleton's settings -------------------------------------------------


class AnthropicSettings(_Frozen):
    model: str
    effort: Literal["medium", "high"]  # never `low` (planning/07 §5)
    max_tokens: int

    @model_validator(mode="after")
    def _positive(self) -> Self:
        if self.max_tokens <= 0:
            raise ValueError("max_tokens must be positive")
        return self


# The smallest `num_ctx` that is the window in force. Measured on Ollama 0.40.17 (2026-12-07,
# docs/phases/evidence/phase-1/ollama-truncation.md, (a) and fact 4): a requested 512, 1,024 or 2,048 all
# gave a 2,048 window, silently. A setting below this would record a number that is not the window the reply
# had, so the settings refuse it; the window check in run/backends.py reads this recorded number.
FLOOR_CTX = 2048


class OllamaSettings(_Frozen):
    host: str
    model: str
    num_ctx: int
    num_predict: int
    seed: int

    @model_validator(mode="after")
    def _sane(self) -> Self:
        if not self.host.startswith(("http://", "https://")):
            raise ValueError(f"host must be an http(s) URL: {self.host!r}")
        if self.num_ctx <= 0 or self.num_predict <= 0:
            raise ValueError("num_ctx and num_predict must be positive")
        if self.num_ctx < FLOOR_CTX:
            raise ValueError(
                f"num_ctx must be at least {FLOOR_CTX}: Ollama raises a smaller window to it silently, so "
                "the recorded number would not be the window in force "
                "(docs/phases/evidence/phase-1/ollama-truncation.md)"
            )
        if self.num_predict >= self.num_ctx:
            raise ValueError("num_predict must leave room for the prompt inside num_ctx")
        return self


class Settings(_Frozen):
    anthropic: AnthropicSettings
    ollama: OllamaSettings


def load_settings(path: Path = SETTINGS) -> Settings:
    """The skeleton's settings. A missing or unknown key is an error: nothing is defaulted."""
    return Settings.model_validate(tomllib.loads(path.read_text(encoding="utf-8")))


# --- provenance --------------------------------------------------------------


class AnthropicProvenance(_Frozen):
    api_version: str
    sdk_version: str
    effort: str
    max_tokens: int
    request_id_header: (
        str | None
    )  # the `request-id` response header; None for a Batch result or no reply
    batch_id: str | None  # the Batch's ID; None for the standard API


class OllamaProvenance(_Frozen):
    version: str
    model_digest: str
    quantization: str
    host: str
    num_ctx: int
    num_predict: int
    temperature: float
    seed: int
    load_duration_ns: int | None  # the reply's own `load_duration`; None for "no reply"


class Provenance(_Frozen):
    """Where a reply came from, so Phase 6's reconstruction and Phase 4's two refusals can rest on it."""

    backend: Backend
    requested_model: str
    answering_model: str | None  # what the reply says answered; None only for "no reply"
    prompt_version: str
    prompt_sha256: str
    request_sha256: str
    inputs: dict[str, str]  # manifest file ID -> SHA-256, read from the manifest
    git_commit: str
    git_clean: bool
    lock_sha256: str | None  # always None in Phase 1; Phase 2.5 writes the lock
    started_utc: str
    seconds: float | None  # the answered call's wall time; None for a Batch result (it has none)
    attempts: int  # all attempts, the answered one included
    package_version: str
    anthropic: AnthropicProvenance | None = None
    ollama: OllamaProvenance | None = None

    @model_validator(mode="after")
    def _one_sub_model_matching_the_backend(self) -> Self:
        want = "ollama" if self.backend == "ollama" else "anthropic"
        have = [name for name in ("anthropic", "ollama") if getattr(self, name) is not None]
        if have != [want]:
            raise ValueError(
                f"backend {self.backend!r} needs exactly `{want}` provenance, has {have}"
            )
        for name, value in (
            ("prompt_sha256", self.prompt_sha256),
            ("request_sha256", self.request_sha256),
        ):
            if not _HEX64.fullmatch(value):
                raise ValueError(f"{name} must be 64 lowercase hex characters")
        if not _HEX40.fullmatch(self.git_commit):
            raise ValueError("git_commit must be 40 lowercase hex characters")
        if not _UTC.fullmatch(self.started_utc):
            raise ValueError(
                f"started_utc must look like 2026-12-07T16:04:05Z: {self.started_utc!r}"
            )
        if self.attempts < 1:
            raise ValueError("attempts counts the answered one: at least 1")
        return self


# --- the three kinds of file -------------------------------------------------


class RequestRecord(_Frozen):
    request_id: str
    patient_id: str
    nct_id: str
    kind: Kind
    criterion_count: int
    backend: Backend
    body: dict[str, Any]
    body_sha256: str

    @model_validator(mode="after")
    def _the_hash_is_the_bodys(self) -> Self:
        if body_sha256(self.body) != self.body_sha256:
            raise ValueError(f"{self.request_id}: body_sha256 is not the SHA-256 of the body")
        return self

    @property
    def filename(self) -> str:
        return f"{self.request_id}.request.json"


class ReplyRecord(_Frozen):
    request_id: str
    outcome: Outcome
    reply: dict[str, Any] | None  # exactly as returned; None exactly when the outcome is "no reply"
    provenance: Provenance

    @model_validator(mode="after")
    def _reply_present_exactly_when_there_is_one(self) -> Self:
        if (self.outcome == "no reply") != (self.reply is None):
            raise ValueError("`reply` is None exactly when the outcome is 'no reply'")
        if self.outcome == "no reply" and self.provenance.answering_model is not None:
            raise ValueError("a 'no reply' record has no answering model")
        return self

    @property
    def filename(self) -> str:
        return f"{self.request_id}.reply.json"


class AttemptRecord(_Frozen):
    request_id: str
    n: int
    utc: str
    error_type: str
    message: str
    status_code: int | None

    @model_validator(mode="after")
    def _numbered_from_one(self) -> Self:
        if self.n < 1:
            raise ValueError("attempts are numbered from 1")
        return self

    @property
    def filename(self) -> str:
        return f"{self.request_id}.attempt-{self.n}.json"


class BatchRecord(_Frozen):
    """``batch-<n>.json``: one submitted Batch, written once when it is created."""

    n: int
    batch_id: str
    request_ids: tuple[str, ...]
    created_utc: str

    @property
    def filename(self) -> str:
        return f"batch-{self.n}.json"


class CollectedRecord(_Frozen):
    """``batch-<n>.collected.json``: what happened to each request of a Batch, written once, last."""

    n: int
    batch_id: str
    collected_utc: str
    succeeded: tuple[str, ...]  # a reply record was written
    resubmit: tuple[str, ...]  # expired or errored: the next `batch_submit` sends them again
    no_reply: tuple[str, ...]  # the fourth failure: a "no reply" record was written
    rejected: tuple[str, ...]  # `invalid_request_error`: our request; the run stops
    canceled: tuple[str, ...]  # we never cancel, so a person reads this

    @property
    def filename(self) -> str:
        return f"batch-{self.n}.collected.json"


Record = RequestRecord | ReplyRecord | AttemptRecord | BatchRecord | CollectedRecord


def view_of(record: ReplyRecord) -> ReplyView:
    """What the parser reads from a saved reply. Raises ``ModelMismatch`` for a reply from the wrong model."""
    if record.outcome == "no reply":
        return NO_REPLY
    provenance = record.provenance
    if provenance.answering_model != provenance.requested_model:
        raise ModelMismatch(
            f"{record.request_id}: asked {provenance.requested_model!r}, "
            f"{provenance.answering_model!r} answered: the reply is saved, and is not an answer"
        )
    assert record.reply is not None  # the validator guarantees it for a "reply"
    if provenance.backend == "ollama":
        return ollama_view(record.reply)
    return anthropic_view(record.reply)


# --- on disk -----------------------------------------------------------------


def dump(record: _Frozen) -> bytes:
    """The record's bytes: sorted keys, two-space indent, UTF-8, one closing newline.

    A reply holding a lone surrogate cannot be encoded as UTF-8; rather than lose a paid-for reply to an
    encoding error, such a record is written with ``\\u`` escapes instead, and ``load`` reads it.
    """
    data = record.model_dump(mode="json")
    try:
        return (json.dumps(data, sort_keys=True, indent=2, ensure_ascii=False) + "\n").encode(
            "utf-8"
        )
    except UnicodeEncodeError:
        return (json.dumps(data, sort_keys=True, indent=2, ensure_ascii=True) + "\n").encode(
            "ascii"
        )


def load[R: _Frozen](model: type[R], data: bytes) -> R:
    """A record from its bytes, validated."""
    try:
        return model.model_validate_json(data)
    except ValidationError:
        # pydantic's JSON reader refuses an escaped lone surrogate, which Python's json writes. Another
        # reading catches it; a record that is truly invalid fails there with the same error.
        return model.model_validate(json.loads(data))


# --- provenance helpers ------------------------------------------------------


def manifest_inputs(
    file_ids: tuple[str, ...] = REQUEST_INPUT_IDS, manifest: Path = fetch.MANIFEST
) -> dict[str, str]:
    """Manifest file ID -> SHA-256 for the pinned inputs a request is built from. Never retyped."""
    entries = {entry.id: entry for entry in fetch.load_manifest(manifest)}
    missing = [file_id for file_id in file_ids if file_id not in entries]
    if missing:
        raise fetch.ManifestError(f"not in {manifest}: {missing}")
    return {file_id: entries[file_id].sha256 for file_id in sorted(file_ids)}


@dataclass(frozen=True)
class GitState:
    commit: str
    clean: bool


def _git(*args: str, cwd: Path | None) -> str:
    done = subprocess.run(
        ["git", *args], cwd=cwd, capture_output=True, text=True, check=True, timeout=60
    )
    return done.stdout


def git_state(cwd: Path | None = None) -> GitState:
    """The commit (``git rev-parse HEAD``), and whether ``git status --porcelain`` is empty."""
    commit = _git("rev-parse", "HEAD", cwd=cwd).strip()
    return GitState(commit, clean=_git("status", "--porcelain", cwd=cwd) == "")
