"""The memorization probe's requests: the first half of each sampled note, continued raw by the base model.

Phase 3 IMPLEMENTATION doc §8, D5 (a), his decision 2026-12-15; ``planning/07`` §11. **Which patients, where
the cut falls and what matches are frozen** (``instrument/memorization.py``); **which notes, which text** is
``assemble.notes_from_prompts`` (frozen by the scoring lock): each note as the test set shows it to every arm,
less NIH's consent sentence. This module only sends.

**The request** is Ollama's ``/api/generate`` with ``raw: true``: no chat template, so the model continues the
text instead of answering a request about it. The prompt is the first half's sentences joined by single
spaces; the options are the base arm's (seed, ``top_k``, ``top_p``, ``presence_penalty``, ``num_ctx``),
temperature 0, and ``num_predict`` 50 (``07`` §11: 50 tokens). ``think`` is not sent: with no template there
is no thinking block to turn on or off.

**Records**, write-once, in the run folder, one set per patient: ``<patient>.probe-request.json`` (the body
and its hash; a resumed run must send the identical body), ``<patient>.probe-reply.json`` (the raw reply, or
"no reply" after 4 failed attempts, with provenance), ``<patient>.probe-attempt-<n>.json`` (each failure).
``probe-run.json`` pins the run to one setup: ``settings`` is the base arm's and ``probe`` is what the probe
sends in its place (``raw``, ``num_predict``, ``temperature``). **The identity** (Ollama's version, the
model's digest and quantization) is read before the first call and after every call; a change stops the run.

**Nothing here prints a note or a continuation:** counts and patient IDs only. Run code, not frozen.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, NoReturn

from nightingale_coxcomb import __version__ as PACKAGE_VERSION
from nightingale_coxcomb.instrument.memorization import UnprobeableNote, split_note
from nightingale_coxcomb.run import store
from nightingale_coxcomb.run.backends import (
    MAX_ATTEMPTS,
    MESSAGE_LIMIT,
    OLLAMA_TIMEOUT_SECONDS,
    Http,
    HttpFailure,
    OllamaChanged,
    OllamaIdentity,
    RequestRejected,
    RunStopped,
    read_identity,
)
from nightingale_coxcomb.run.records import GitState, OllamaSettings

PROBE_TOKENS = 50  # planning/07 §11
PROBE_RAW = True
PROBE_TEMPERATURE = 0
RUN_FILE = "probe-run.json"


def probe_options() -> dict[str, int | bool]:
    """What the probe sends in place of the base arm's settings: the run record's ``probe`` key."""
    return {"num_predict": PROBE_TOKENS, "raw": PROBE_RAW, "temperature": PROBE_TEMPERATURE}


class ProbeError(Exception):
    """The probe cannot run as asked. Nothing was sent."""


@dataclass(frozen=True)
class ProbeContext:
    directory: Path
    settings: OllamaSettings
    git: GitState
    lock_sha256: str | None
    utc: Callable[[], str]
    clock: Callable[[], float]
    say: Callable[[str], None]


def body_for(prompt: str, settings: OllamaSettings) -> dict[str, Any]:
    """The request body: a raw completion of ``prompt``, 50 tokens, temperature 0, the base arm's options."""
    return {
        "model": settings.model,
        "prompt": prompt,
        "raw": PROBE_RAW,
        "stream": False,
        "options": {
            "num_ctx": settings.num_ctx,
            "num_predict": PROBE_TOKENS,
            "temperature": PROBE_TEMPERATURE,
            "seed": settings.seed,
            "top_k": settings.top_k,
            "top_p": settings.top_p,
            "presence_penalty": settings.presence_penalty,
        },
    }


def _dump(value: Any) -> bytes:
    return (json.dumps(value, sort_keys=True, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def _sha256(body: dict[str, Any]) -> str:
    return hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def first_halves(
    notes: dict[str, tuple[str, ...]], patients: Sequence[str]
) -> tuple[dict[str, str], list[str]]:
    """(patient -> the prompt, the patients whose note cannot be probed), by the frozen ``split_note``."""
    prompts: dict[str, str] = {}
    unprobeable: list[str] = []
    for patient in patients:
        try:
            given, _ = split_note(notes[patient])
        except UnprobeableNote:
            unprobeable.append(patient)
            continue
        prompts[patient] = " ".join(given)
    return prompts, unprobeable


def _pin(ctx: ProbeContext) -> None:
    record = _dump(
        {
            "backend": "ollama-generate",
            "settings": ctx.settings.model_dump(mode="json"),
            "probe": probe_options(),
        }
    )
    path = ctx.directory / RUN_FILE
    if not path.exists():
        store.write_once(path, record)
    elif path.read_bytes() != record:
        raise store.RunSetupChanged(f"{path} pins another setup: a changed setup is a new run ID")


def _identity_part(identity: OllamaIdentity) -> dict[str, str]:
    return {
        "version": identity.version,
        "model_digest": identity.model_digest,
        "quantization": identity.quantization,
    }


def _provenance(
    ctx: ProbeContext,
    identity: OllamaIdentity,
    *,
    answering: str | None,
    started: str,
    seconds: float | None,
    attempts: int,
) -> dict[str, Any]:
    return {
        "backend": "ollama-generate",
        "requested_model": ctx.settings.model,
        "answering_model": answering,
        "ollama": {**_identity_part(identity), "host": ctx.settings.host},
        "git_commit": ctx.git.commit,
        "git_clean": ctx.git.clean,
        "lock_sha256": ctx.lock_sha256,
        "started_utc": started,
        "seconds": seconds,
        "attempts": attempts,
        "package_version": PACKAGE_VERSION,
    }


def _attempts(directory: Path, patient: str) -> int:
    return len(list(directory.glob(f"{patient}.probe-attempt-*.json")))


def _probe_one(
    http: Http, ctx: ProbeContext, patient: str, prompt: str, identity: OllamaIdentity
) -> str:
    body = body_for(prompt, ctx.settings)
    request = _dump({"patient_id": patient, "body": body, "body_sha256": _sha256(body)})
    request_path = ctx.directory / f"{patient}.probe-request.json"
    if request_path.exists():
        if request_path.read_bytes() != request:
            raise store.RequestChanged(
                f"{request_path} differs from the request that would be sent"
            )
    else:
        store.write_once(request_path, request)
    reply_path = ctx.directory / f"{patient}.probe-reply.json"
    failed = _attempts(ctx.directory, patient)
    started, t0 = ctx.utc(), ctx.clock()

    def no_reply(attempts: int) -> None:
        store.write_once(
            reply_path,
            _dump(
                {
                    "patient_id": patient,
                    "outcome": "no reply",
                    "reply": None,
                    "provenance": _provenance(
                        ctx,
                        identity,
                        answering=None,
                        started=started,
                        seconds=None,
                        attempts=attempts,
                    ),
                }
            ),
        )

    if failed >= MAX_ATTEMPTS:
        no_reply(failed)
        return "no reply"

    def fail(message: str, status: int | None) -> NoReturn:
        n = failed + 1
        store.write_once(
            ctx.directory / f"{patient}.probe-attempt-{n}.json",
            _dump(
                {
                    "patient_id": patient,
                    "n": n,
                    "utc": ctx.utc(),
                    "status_code": status,
                    "message": message[:MESSAGE_LIMIT],
                }
            ),
        )
        if n >= MAX_ATTEMPTS:
            no_reply(n)
        raise RunStopped(f"{patient}: {message[:300]}. Restart Ollama and run again")

    try:
        reply = http("POST", f"{ctx.settings.host}/api/generate", body, OLLAMA_TIMEOUT_SECONDS)
    except HttpFailure as error:
        fail(f"HttpFailure: {error}", None)
    if reply.status >= 500:
        fail(f"HTTP {reply.status}", reply.status)
    if reply.status >= 400:
        raise RequestRejected(
            f"{patient}: Ollama refused the probe request (HTTP {reply.status}): {reply.body[:300]!r}. "
            "This is our request; no reply record was written"
        )
    try:
        parsed = json.loads(reply.body)
    except ValueError:
        fail("the reply is not JSON", reply.status)
    if not isinstance(parsed, dict) or not isinstance(parsed.get("response"), str):
        fail("not a generate reply", reply.status)
    answering = parsed.get("model")
    store.write_once(
        reply_path,
        _dump(
            {
                "patient_id": patient,
                "outcome": "reply",
                "reply": parsed,
                "provenance": _provenance(
                    ctx,
                    identity,
                    answering=answering if isinstance(answering, str) else None,
                    started=started,
                    seconds=ctx.clock() - t0,
                    attempts=failed + 1,
                ),
            }
        ),
    )
    if answering != ctx.settings.model:
        raise OllamaChanged(
            f"{patient}: asked {ctx.settings.model!r}, {answering!r} answered. The reply is kept; the run stops"
        )
    return "reply"


@dataclass(frozen=True)
class ProbeSummary:
    sent: int
    skipped: int
    no_reply: int
    unprobeable: tuple[str, ...]


def run_probe(
    http: Http, ctx: ProbeContext, notes: dict[str, tuple[str, ...]], patients: Sequence[str]
) -> ProbeSummary:
    """Send each patient's first half once, in ``patients``' order; resume skips those with a reply."""
    prompts, unprobeable = first_halves(notes, patients)
    ctx.directory.mkdir(parents=True, exist_ok=True)
    _pin(ctx)
    identity = read_identity(http, ctx.settings.host, ctx.settings.model)
    sent = skipped = no_reply = 0
    for patient in patients:
        if patient not in prompts:
            continue
        if (ctx.directory / f"{patient}.probe-reply.json").exists():
            skipped += 1
            continue
        outcome = _probe_one(http, ctx, patient, prompts[patient], identity)
        sent += 1
        no_reply += outcome == "no reply"
        now = read_identity(http, ctx.settings.host, ctx.settings.model)
        if now != identity:
            raise OllamaChanged(f"Ollama changed during the probe: was {identity}, now {now}")
    return ProbeSummary(sent, skipped, no_reply, tuple(unprobeable))
