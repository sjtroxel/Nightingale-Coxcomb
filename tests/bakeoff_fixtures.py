"""Builders for the bake-off tests: a made-up TREC world to draw from, and fake saved run folders to read.

Nothing here reads a pinned input, a test-set file or the network, so the tests that use it run in CI too.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from nightingale_coxcomb.instrument.request_body import body_sha256, ollama_body
from nightingale_coxcomb.instrument.request_builder import MatchingCall
from nightingale_coxcomb.run import store
from nightingale_coxcomb.run.records import (
    OllamaProvenance,
    OllamaSettings,
    ReplyRecord,
    RequestRecord,
    RunRecord,
)
from tests.runs import HEX, SETTINGS, a_call, ollama_response, provenance

# A reply that parses in full for an inclusion call of n criteria, and one that parses for none.
GOOD_LABEL = "included"
OTHER_LABEL = "not included"


def full_reply(count: int, label: str = GOOD_LABEL) -> str:
    return json.dumps({str(n): ["a reason", [0], label] for n in range(count)})


NOT_JSON = "no object here at all"


def world(
    patients: int = 8,
    trials_per_patient: int = 3,
    counts: dict[str, int] | None = None,
    default: int = 4,
) -> list[MatchingCall]:
    """A made-up TREC 2021 world: ``patients`` patients (``trec-202101`` ...), each with trials NCT0000PPTT,
    both kinds. Every call has ``default`` criteria unless ``counts`` says otherwise (by request ID)."""
    counts = counts or {}
    calls: list[MatchingCall] = []
    for p in range(1, patients + 1):
        patient = f"trec-2021{p:02d}"
        for t in range(1, trials_per_patient + 1):
            for kind in ("inclusion", "exclusion"):
                call = a_call(f"NCT{p:04d}{t:04d}", kind, patient)
                calls.append(replace(call, criterion_count=counts.get(call.request_id, default)))
    return calls


# --- fake run folders -------------------------------------------------------------------------------------


@dataclass
class Saved:
    """One saved call of a fake run: the call, the reply text and the figures the summary reads."""

    call: MatchingCall
    text: str
    seconds: float | None = 2.0
    load_seconds: float | None = 0.0
    eval_count: int = 10
    size_bytes: int | None = 4_000_000_000
    size_vram_bytes: int | None = 4_000_000_000
    started: str = "2026-12-09T18:00:00Z"
    done_reason: str = "stop"
    digest: str = "d" * 64
    no_reply: bool = False


def write_run(
    base: Path,
    run_id: str,
    saved: list[Saved],
    *,
    settings: OllamaSettings | None = None,
    body_changes: dict[str, Any] | None = None,
) -> Path:
    """Write ``base/run_id/``: ``run.json``, each call's request record and its reply record. ``settings`` is
    the pin (and the request bodies' values); ``body_changes`` alters a body without altering the pin."""
    settings = settings or SETTINGS.ollama
    directory = base / run_id
    directory.mkdir(parents=True)
    store.pin_run(
        directory,
        RunRecord(
            backend="ollama",
            settings=settings,
            prompt_version="matching-v1",
            prompt_sha256="0" * 64,
            inputs={"trec2021-queries": HEX},
            created_utc="2026-12-09T18:00:00Z",
        ),
    )
    for item in saved:
        call = item.call
        body = ollama_body(
            call,
            model=settings.model,
            num_ctx=settings.num_ctx,
            num_predict=settings.num_predict,
            seed=settings.seed,
            top_k=settings.top_k,
            top_p=settings.top_p,
            presence_penalty=settings.presence_penalty,
            think=settings.think,
        )
        for key, value in (body_changes or {}).items():
            body["options"][key] = value
        store.save_request(
            directory,
            RequestRecord(
                request_id=call.request_id,
                patient_id=call.patient_id,
                nct_id=call.nct_id,
                kind=call.kind,
                criterion_count=call.criterion_count,
                backend="ollama",
                body=body,
                body_sha256=body_sha256(body),
            ),
        )
        base_provenance = provenance("ollama", requested_model=settings.model)
        assert base_provenance.ollama is not None
        part = OllamaProvenance(
            **{
                **base_provenance.ollama.model_dump(),
                "model_digest": item.digest,
                "num_ctx": settings.num_ctx,
                "num_predict": settings.num_predict,
                "seed": settings.seed,
                "top_k": settings.top_k,
                "top_p": settings.top_p,
                "presence_penalty": settings.presence_penalty,
                "think": settings.think,
                "load_duration_ns": None
                if item.load_seconds is None
                else round(item.load_seconds * 1e9),
                "size_bytes": item.size_bytes,
                "size_vram_bytes": item.size_vram_bytes,
            }
        )
        if item.no_reply:
            record = ReplyRecord(
                request_id=call.request_id,
                outcome="no reply",
                reply=None,
                provenance=provenance(
                    "ollama",
                    requested_model=settings.model,
                    answering_model=None,
                    seconds=item.seconds,
                    started_utc=item.started,
                    attempts=4,
                    ollama=part.model_copy(
                        update={
                            "load_duration_ns": None,
                            "size_bytes": None,
                            "size_vram_bytes": None,
                        }
                    ),
                ),
            )
        else:
            reply = {
                **ollama_response(item.text, item.done_reason),
                "model": settings.model,
                "eval_count": item.eval_count,
                "prompt_eval_count": 100,
            }
            record = ReplyRecord(
                request_id=call.request_id,
                outcome="reply",
                reply=reply,
                provenance=provenance(
                    "ollama",
                    requested_model=settings.model,
                    answering_model=settings.model,
                    seconds=item.seconds,
                    started_utc=item.started,
                    ollama=part,
                ),
            )
        store.save_reply(directory, record)
    return directory


def started(n: int) -> str:
    """Distinct, ordered start times: the n-th call of a run (1-based)."""
    return f"2026-12-09T18:{n // 60:02d}:{n % 60:02d}Z"
