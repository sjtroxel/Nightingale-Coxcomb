"""The records a run writes: the request, the raw reply with its provenance, and each failed attempt.

**Raw first, always** (``planning/02`` §2.3): a reply is saved exactly as it came back, before anything parses
it, and never changed. Three kinds of file, each write-once (``run/store.py``):

- ``<request_id>.request.json``: the body exactly as sent, and its hash (decision D3);
- ``<request_id>.reply.json``: the reply exactly as returned, with its provenance. Its outcome is ``"reply"``,
  or ``"no reply"`` when the request never got one after §6.2's retries;
- ``<request_id>.attempt-<n>.json``: one failed attempt. **Each is its own file**, so attempts are counted
  across restarts by counting files, and nothing is ever appended to.

**A reply is never parsed unless it is an answer** (``check_reply``, called by ``view_of`` and by the backends
right after they save a reply). Two things make a saved reply "not an answer", both ``NotAnAnswer``: the model
that answered is not the one that was asked (``ModelMismatch``; ``planning/07`` §5, "Fallbacks"), or a local
reply filled its context window (``WindowFilled``; ``WindowUnknown`` when its token counts cannot be read;
Phase 3 finding 6). Such a reply can be saved but never read as an answer, and a run that holds one cannot be
resumed (the backends re-check every saved reply before they send anything).

**``run.json`` pins a run to one setup** (``RunRecord``): the backend, its settings section, the prompt and
the inputs. A resumed run must have the identical setup (``store.pin_run``), so one run never mixes two.

**The skeleton's settings** (``benchmark/settings/skeleton.toml``) are read here into a frozen model.

**D3 (2026-12-09, his): the four sampling options.** ``OllamaSettings`` carries ``top_k``, ``top_p``,
``presence_penalty`` and ``think`` as required fields: a settings file written from now on gives every one,
and none has a default. **Phase 1's committed records predate them**, and must still load unchanged:
``run.json`` files pin the old five-field settings, read by ``PhaseOneOllamaSettings`` (a separate model that
exists only so an old pin can be read; no settings file is ever read into it, and a new run never writes
one), and a reply's ``OllamaProvenance`` has the four (and the two ``/api/ps`` sizes) as ``None`` when the
record does not carry them. A Phase 1 run folder cannot be resumed under the new settings: its pin differs
(``run_differences`` names the four as absent), which is the pin doing its job.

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

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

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
from nightingale_coxcomb.run.prices import ModelPrices, PriceFile

SETTINGS = Path("benchmark/settings/skeleton.toml")

Backend = Literal["anthropic-standard", "anthropic-batch", "ollama"]
Outcome = Literal["reply", "no reply"]

# Every pinned input a request is built from: the TREC queries, the retrieved trials and Punkt's model.
REQUEST_INPUT_IDS = (TREC_QUERIES_ID, TREC_TRIALS_ID, PUNKT_ID)

_UTC = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z")
_HEX64 = re.compile(r"[0-9a-f]{64}")
_HEX40 = re.compile(r"[0-9a-f]{40}")


class NotAnAnswer(Exception):
    """A reply is saved and is not an answer: an instrument fault, never scored as the arm's.

    **Not a ``RunStopped``** (``run/backends.py``): ``RunStopped`` means "run it again to resume", and a run
    that holds one of these cannot be resumed (the backends re-check every saved reply before they send
    anything). The fix is a new run ID, with settings that fix the fault.
    """


class ModelMismatch(NotAnAnswer):
    """The model that answered is not the model that was asked: an error, never an answer."""


class WindowFilled(NotAnAnswer):
    """A local reply used the whole context window: the window, not its own cap, ended it.

    An instrument fault (Phase 3 finding 6). The fix is the settings (``num_ctx``), not the arm.
    """


class WindowUnknown(NotAnAnswer):
    """A local reply lacks a usable ``prompt_eval_count`` or ``eval_count``, so the window cannot be checked.

    A sibling of ``WindowFilled``: the check fails closed, loudly, rather than passing what it cannot measure.
    """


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


class _OllamaBase(_Frozen):
    """The five fields Phase 1 pinned, and the checks on them."""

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


class OllamaSettings(_OllamaBase):
    """The local arms' settings: every option the request sends (D3, 2026-12-09), none defaulted."""

    top_k: int
    top_p: float
    presence_penalty: float
    think: bool

    @model_validator(mode="after")
    def _sampling_is_sane(self) -> Self:
        if self.top_k < 0:
            raise ValueError("top_k must not be negative")
        if not 0 <= self.top_p <= 1:
            raise ValueError("top_p must be between 0 and 1")
        return self


class PhaseOneOllamaSettings(_OllamaBase):
    """What Phase 1's ``run.json`` files pin: the five fields, before D3. Read-only history.

    Used only inside ``RunRecord`` so a committed Phase 1 pin loads unchanged. It is never read from a
    settings file and never written by a new run; a pin of this shape differs from every new pin in the four
    D3 fields, so such a folder cannot be resumed (``run_differences``).
    """


class SkeletonSettings(_Frozen):
    """The skeleton's one TREC 2021 pair, drawn by ``pick-pair`` (IMPLEMENTATION doc §9; step 8 runs it)."""

    patient_id: str
    nct_id: str
    seed: int  # the seed the draw was made with, for the record
    # Phase 4 Part 1: send only this half of the pair (the toy check's exclusion call); absent means both.
    kind: Kind | None = None

    @model_validator(mode="after")
    def _named(self) -> Self:
        if not self.patient_id or not self.nct_id:
            raise ValueError("the skeleton's pair names a patient and a trial")
        return self


# A TREC 2021 request ID: the patient, the trial and the kind, as the request builder names them.
TREC_REQUEST_ID = re.compile(r"trec-2021\d+__NCT\d{8}__(inc|exc)")
BAKEOFF_CALLS = 21  # 4 patients x 5 calls, and the fixed call (IMPLEMENTATION doc §9)


class BakeoffSettings(_Frozen):
    """The bake-off's 21 calls, drawn once by ``pick-bakeoff`` (IMPLEMENTATION doc §9, patched 2026-12-09)."""

    seed: int  # the seed the draw was made with, for the record
    fixed_call: str  # the TREC call with the most criteria at or below the test set's largest
    test_set_largest: int  # the test set's largest criterion count, read from its record when drawn
    calls: tuple[
        str, ...
    ]  # the request IDs, in order: the 20 seeded calls, then the fixed call last

    @model_validator(mode="after")
    def _the_twenty_one(self) -> Self:
        if len(self.calls) != BAKEOFF_CALLS or len(set(self.calls)) != BAKEOFF_CALLS:
            raise ValueError(
                f"the bake-off is {BAKEOFF_CALLS} distinct calls, not {len(self.calls)}"
            )
        if self.calls[-1] != self.fixed_call:
            raise ValueError("the fixed call is the last of the bake-off's calls")
        bad = [call for call in self.calls if not TREC_REQUEST_ID.fullmatch(call)]
        if bad:
            raise ValueError(f"not TREC 2021 request IDs: {bad}")
        if self.test_set_largest < 1:
            raise ValueError("test_set_largest must be positive")
        return self


PILOT_CALLS = 5  # the 4 seeded calls and the fixed one (Phase 2.5 IMPLEMENTATION doc §5.1)
PILOT_MAX_TOKENS = (
    7500  # the pilot's cap (planning/03 §2.1); the official `max_tokens` is set from the pilot
)


class PilotSettings(_Frozen):
    """The pilot's 5 calls, drawn once by ``pick-pilot`` (Phase 2.5 IMPLEMENTATION doc §5.1, D1)."""

    seed: int  # the seed the draw was made with, for the record
    fixed_call: str  # the TREC call with the most criteria at or below the test set's largest
    test_set_largest: int  # the test set's largest criterion count, read from its record when drawn
    max_tokens: int  # the pilot's reply cap, the same on every arm and level
    calls: tuple[
        str, ...
    ]  # the request IDs, in order: the 4 seeded calls, then the fixed call last

    @model_validator(mode="after")
    def _the_five(self) -> Self:
        if len(self.calls) != PILOT_CALLS or len(set(self.calls)) != PILOT_CALLS:
            raise ValueError(f"the pilot is {PILOT_CALLS} distinct calls, not {len(self.calls)}")
        if self.calls[-1] != self.fixed_call:
            raise ValueError("the fixed call is the last of the pilot's calls")
        bad = [call for call in self.calls if not TREC_REQUEST_ID.fullmatch(call)]
        if bad:
            raise ValueError(f"not TREC 2021 request IDs: {bad}")
        if self.test_set_largest < 1:
            raise ValueError("test_set_largest must be positive")
        if self.max_tokens != PILOT_MAX_TOKENS:
            raise ValueError(f"the pilot's max_tokens is {PILOT_MAX_TOKENS}, not {self.max_tokens}")
        return self


class Settings(_Frozen):
    anthropic: AnthropicSettings
    ollama: OllamaSettings
    # Absent until step 8's `pick-pair` writes it. The paid and local commands refuse a run without it.
    skeleton: SkeletonSettings | None = None
    # Absent until `pick-bakeoff` writes bakeoff.toml. `local --calls bakeoff` refuses a file without it.
    bakeoff: BakeoffSettings | None = None
    # Absent until `pick-pilot` writes pilot.toml. `pilot-submit`, `pilot-collect` and `pilot-summary` refuse
    # a file without it.
    pilot: PilotSettings | None = None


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
    # D3 (2026-12-09): the other options the request sent, and the model's memory as `GET /api/ps` showed it
    # right after the answered call. **None only because a record can lack them**: every Phase 1 record does,
    # and must still load. A new answered call always carries the options; the two sizes are None for a "no
    # reply" record, a failed `/api/ps` read, or a model `/api/ps` does not list.
    top_k: int | None = None
    top_p: float | None = None
    presence_penalty: float | None = None
    think: bool | None = None
    size_bytes: int | None = None
    size_vram_bytes: int | None = None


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
    # Phase 4 Part 2: the SHA-256 of the highest arm-5 stage lock the run's arm needs (the teacher's stage 2,
    # arm 5's stage 3), written by an official teacher or fine run and by no other. None is left out of the
    # file, so every older record's bytes and every Phase 3 record are as they were.
    addendum_lock_sha256: str | None = Field(default=None, exclude_if=lambda value: value is None)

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
        if self.addendum_lock_sha256 is not None and not _HEX64.fullmatch(
            self.addendum_lock_sha256
        ):
            raise ValueError("addendum_lock_sha256 must be 64 lowercase hex characters")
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
    # The Batch's ID for an attempt a Batch result made; None for the standard API and Ollama. Required, no
    # default (as `AnthropicProvenance.batch_id` is): `batch_collect` reads it to tell an attempt an
    # interrupted collect already wrote from a new one, so a re-collect writes each expiry once.
    batch_id: str | None

    @model_validator(mode="after")
    def _numbered_from_one(self) -> Self:
        if self.n < 1:
            raise ValueError("attempts are numbered from 1")
        return self

    @property
    def filename(self) -> str:
        return f"{self.request_id}.attempt-{self.n}.json"


class BatchPrices(_Frozen):
    """The prices a Batch was submitted at (Phase 3, the second review's F1): the model's entry of the price
    file as it stood at submit, with the file's date and page. The ledger's charge, the record checks and the
    scoring read these, never the price file of a later day (``planning/07`` §8: "the Batch price on the run
    date (read live and recorded)")."""

    model: str
    date_read: str
    source_url: str
    prices: ModelPrices

    def as_price_file(self) -> PriceFile:
        """A one-model price file of these prices, for the code that charges from a ``PriceFile``."""
        return PriceFile.model_validate(
            {
                "source_url": self.source_url,
                "date_read": self.date_read,
                "models": {self.model: self.prices.model_dump(mode="json")},
            }
        )


class BatchRecord(_Frozen):
    """``batch-<n>.json``: one submitted Batch, written once when it is created."""

    n: int
    batch_id: str
    request_ids: tuple[str, ...]
    created_utc: str
    # Phase 3 (IMPLEMENTATION doc §6.6, finding 5): an official Batch records the commit and the lock's
    # hash **at submit**, so its collect can refuse a moved HEAD and every reply can carry the commit that
    # built its request. **Optional, so every earlier committed file (the skeleton's, the pilot's) still
    # loads**; a development Batch leaves both None.
    git_commit: str | None = None
    lock_sha256: str | None = None
    # Phase 3 (the second review's F1): the prices it was submitted at; None for every earlier Batch.
    prices: BatchPrices | None = None

    @model_validator(mode="after")
    def _hashes_look_like_hashes(self) -> Self:
        if self.git_commit is not None and not _HEX40.fullmatch(self.git_commit):
            raise ValueError("git_commit must be 40 lowercase hex characters")
        if self.lock_sha256 is not None and not _HEX64.fullmatch(self.lock_sha256):
            raise ValueError("lock_sha256 must be 64 lowercase hex characters")
        return self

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
    # Phase 2.5 (finding 8): the Batch object's own `created_at` and `ended_at`, ISO-8601 UTC to the second,
    # read at collect so the pilot can report a Batch's turnaround. **Optional, so Phase 1's committed files
    # (which hold neither) still load unchanged**; a new collect fills both, and `ended` is None only if the
    # Batch object did not carry one.
    batch_created_utc: str | None = None
    batch_ended_utc: str | None = None

    @model_validator(mode="after")
    def _times_look_like_times(self) -> Self:
        for name in ("batch_created_utc", "batch_ended_utc"):
            value = getattr(self, name)
            if value is not None and not _UTC.fullmatch(value):
                raise ValueError(f"{name} must look like 2026-12-07T16:04:05Z: {value!r}")
        return self

    @property
    def filename(self) -> str:
        return f"batch-{self.n}.collected.json"


class RunRecord(_Frozen):
    """``run.json``: the one setup a run folder belongs to, written once, the first time a backend starts.

    Every later start, in every command, must produce a record equal to this one in every field but
    ``created_utc`` (``store.pin_run``), or ``RunSetupChanged`` names what differs: a changed setup is a new
    run ID. Without it a resumed run could finish with half its replies at one ``num_ctx``, seed, model or
    effort and half at another, and nothing would say so. ``git_commit`` and ``git_clean`` are **not**
    pinned (they stay per reply, in provenance; Phase 2.5's lock governs official runs), and neither is the
    list of calls: a resume test runs N pairs, and a later start may run a subset.
    """

    backend: Backend
    # The backend's own section, every field. A Phase 1 pin is the old five-field Ollama shape (D3).
    settings: AnthropicSettings | OllamaSettings | PhaseOneOllamaSettings
    prompt_version: str
    prompt_sha256: str
    inputs: dict[str, str]  # manifest file ID -> SHA-256
    created_utc: str
    # Phase 4 Part 1 (IMPLEMENTATION doc §7.2): the workers of ``run_ollama_parallel``; None is the sequential
    # runner, and is then left out of the file, so a sequential run writes the same ``run.json`` as before and
    # every older pin loads as None.
    parallel: int | None = Field(default=None, ge=1, exclude_if=lambda value: value is None)

    @model_validator(mode="after")
    def _settings_match_the_backend(self) -> Self:
        want: type[_Frozen] = _OllamaBase if self.backend == "ollama" else AnthropicSettings
        if not isinstance(self.settings, want):
            name = "OllamaSettings" if self.backend == "ollama" else want.__name__
            raise ValueError(
                f"backend {self.backend!r} needs {name}, has {type(self.settings).__name__}"
            )
        if not _HEX64.fullmatch(self.prompt_sha256):
            raise ValueError("prompt_sha256 must be 64 lowercase hex characters")
        return self

    @property
    def filename(self) -> str:
        return RUN_FILE


RUN_FILE = "run.json"


class InvocationRecord(_Frozen):
    """``invocation-<n>.json``: one ``run_ollama_parallel`` command's wall clock, written once when it ends
    (Phase 4 Part 1 IMPLEMENTATION doc §7.2). Under parallel load a reply's own ``seconds`` is not its compute
    time, so the cost per valid answer is read from these."""

    n: int
    parallel: int
    started_utc: str
    ended_utc: str
    seconds: float  # monotonic, from the first submission to the pool's drain and the identity read
    sent: int
    skipped: int
    no_reply: int
    ended_by: str | None  # the exception's type name if the command stopped on one

    @property
    def filename(self) -> str:
        return f"invocation-{self.n}.json"


Record = (
    RequestRecord
    | ReplyRecord
    | AttemptRecord
    | BatchRecord
    | CollectedRecord
    | RunRecord
    | InvocationRecord
)


def run_differences(old: RunRecord, new: RunRecord) -> list[str]:
    """Each pinned field that differs, e.g. ``"settings.num_ctx: was 16384, now 8192"`` (not created_utc)."""
    before, after = old.model_dump(mode="json"), new.model_dump(mode="json")
    found: list[str] = []
    # A field one record leaves out (``parallel``, None) is still compared.
    for field in [*before, *(key for key in after if key not in before)]:
        if field == "created_utc":
            continue
        if isinstance(before.get(field), dict):
            for key in sorted(set(before[field]) | set(after[field])):
                was, now = before[field].get(key, "<absent>"), after[field].get(key, "<absent>")
                if was != now:
                    found.append(f"{field}.{key}: was {was!r}, now {now!r}")
        elif before.get(field) != after.get(field):
            was, now = before.get(field, "<absent>"), after.get(field, "<absent>")
            found.append(f"{field}: was {was!r}, now {now!r}")
    return found


def _count(reply: dict[str, Any], key: str) -> int | None:
    """A token count from an Ollama reply, or ``None`` if it is absent, not an integer, or negative."""
    value = reply.get(key)
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        return None
    return value


def window_state(reply: dict[str, Any], num_ctx: int) -> Literal["ok", "filled", "unknown"]:
    """The window check's verdict on one Ollama reply, the rule ``check_reply`` applies, without a record.

    ``"unknown"``: ``prompt_eval_count`` or ``eval_count`` is absent, not an integer, a ``bool`` or negative
    (``WindowUnknown``). ``"filled"``: their sum reaches ``num_ctx`` (``WindowFilled``). Otherwise ``"ok"``.
    ``measure-ollama``'s proof call (Phase 2 step 6) reports it; ``tests/test_truncation.py`` keeps it equal
    to ``check_reply``'s own verdict.
    """
    prompt, generated = _count(reply, "prompt_eval_count"), _count(reply, "eval_count")
    if prompt is None or generated is None:
        return "unknown"
    return "filled" if prompt + generated >= num_ctx else "ok"


def check_reply(record: ReplyRecord) -> None:
    """Raise ``NotAnAnswer`` if a saved reply is not an answer. A "no reply" record passes.

    Called by ``view_of`` and by the backends right after they save a reply (raw first, always), and again for
    every saved reply when a run starts again, so a resumed run cannot go past one.

    - ``ModelMismatch``: the model that answered is not the one that was asked.
    - Ollama replies only: ``WindowUnknown`` if ``prompt_eval_count`` or ``eval_count`` is absent, not an
      integer, a ``bool`` or negative; ``WindowFilled`` if ``prompt_eval_count + eval_count >= num_ctx``.
      ``num_ctx`` is the record's **own** (``provenance.ollama.num_ctx``), not the settings' today, so a reply
      is judged by the window it had. ``prompt_eval_count`` already includes the cached part of the prompt
      (measured on 0.40.17, evidence file (b) and fact 3), so there is no cache arithmetic. A reply that
      filled the window cannot be told from one the model chose to end, so it is an instrument fault (Phase 3
      finding 6), never the arm's answer.

    A reply that hit its own ``num_predict`` with room left in the window passes here and is "cut off" for
    the parser.
    """
    if record.outcome == "no reply":
        return
    provenance, request_id = record.provenance, record.request_id
    if provenance.answering_model != provenance.requested_model:
        raise ModelMismatch(
            f"{request_id}: asked {provenance.requested_model!r}, {provenance.answering_model!r} "
            "answered. The reply is saved and is not an answer (planning/07 §5, Fallbacks). This run "
            "cannot be resumed past it: start a new run ID"
        )
    if provenance.backend != "ollama":
        return
    assert (
        record.reply is not None and provenance.ollama is not None
    )  # the validators guarantee both
    reply, num_ctx = record.reply, provenance.ollama.num_ctx
    prompt, generated = _count(reply, "prompt_eval_count"), _count(reply, "eval_count")
    if prompt is None or generated is None:
        raise WindowUnknown(
            f"{request_id}: the reply's prompt_eval_count is {reply.get('prompt_eval_count')!r} and its "
            f"eval_count is {reply.get('eval_count')!r}: the window check needs both as whole numbers. "
            "The reply is saved and is not an answer. This is the instrument's fault, not the arm's. "
            "This run cannot be resumed past it: start a new run ID"
        )
    if prompt + generated >= num_ctx:
        raise WindowFilled(
            f"{request_id}: prompt_eval_count {prompt} + eval_count {generated} = {prompt + generated} "
            f"reached num_ctx {num_ctx}: the reply stopped because the window was full, not at its own "
            "cap. The reply is saved and is not an answer. The fix is the settings (num_ctx, or a "
            "shorter prompt), not the arm. This run cannot be resumed past it: start a new run ID "
            "with new settings"
        )


def view_of(record: ReplyRecord) -> ReplyView:
    """What the parser reads from a saved reply. Raises ``NotAnAnswer`` (``check_reply``) if not an answer."""
    check_reply(record)
    if record.outcome == "no reply":
        return NO_REPLY
    provenance = record.provenance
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
