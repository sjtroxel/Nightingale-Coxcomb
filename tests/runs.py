"""Builders shared by the run-path tests: a hand-made call, provenance, and the replies the backends return.

Nothing here reads a pinned input or touches the network, so the tests that use it run in CI too.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import Any

from nightingale_coxcomb.instrument.request_body import (
    anthropic_body,
    body_sha256,
    ollama_body,
)
from nightingale_coxcomb.instrument.request_builder import MatchingCall
from nightingale_coxcomb.run.records import (
    AnthropicProvenance,
    OllamaProvenance,
    Provenance,
    ReplyRecord,
    RequestRecord,
    Settings,
)

TREC_ID = "trec-20211"
GIT_COMMIT = "a" * 40
HEX = "b" * 64


def a_call(
    nct: str = "NCT00000001", kind: str = "inclusion", patient: str = TREC_ID
) -> MatchingCall:
    short = "inc" if kind == "inclusion" else "exc"
    return MatchingCall(
        request_id=f"{patient}__{nct}__{short}",
        patient_id=patient,
        nct_id=nct,
        kind=kind,  # type: ignore[arg-type]
        system="SYSTEM é",
        user="USER 0. a sentence.\n1. another.",
        criterion_count=2,
        prompt_version="matching-v1",
        prompt_sha256="0" * 64,
        numbering="nltk-punkt-tab",
    )


SETTINGS = Settings.model_validate(
    {
        "anthropic": {"model": "claude-haiku-5-5", "effort": "medium", "max_tokens": 8000},
        "ollama": {
            "host": "http://localhost:11434",
            "model": "qwen3.5:4b",
            "num_ctx": 16384,
            "num_predict": 4096,
            "seed": 20261207,
            "top_k": 20,
            "top_p": 0.95,
            "presence_penalty": 0,
            "think": False,
        },
    }
)


def anthropic_request_body(call: MatchingCall) -> dict[str, Any]:
    s = SETTINGS.anthropic
    return anthropic_body(call, model=s.model, effort=s.effort, max_tokens=s.max_tokens)


def ollama_request_body(call: MatchingCall) -> dict[str, Any]:
    s = SETTINGS.ollama
    return ollama_body(
        call,
        model=s.model,
        num_ctx=s.num_ctx,
        num_predict=s.num_predict,
        seed=s.seed,
        top_k=s.top_k,
        top_p=s.top_p,
        presence_penalty=s.presence_penalty,
        think=s.think,
    )


def request_record(call: MatchingCall, backend: str = "anthropic-standard") -> RequestRecord:
    body = ollama_request_body(call) if backend == "ollama" else anthropic_request_body(call)
    return RequestRecord(
        request_id=call.request_id,
        patient_id=call.patient_id,
        nct_id=call.nct_id,
        kind=call.kind,
        criterion_count=call.criterion_count,
        backend=backend,  # type: ignore[arg-type]
        body=body,
        body_sha256=body_sha256(body),
    )


def provenance(backend: str = "anthropic-standard", **changes: Any) -> Provenance:
    fields: dict[str, Any] = {
        "backend": backend,
        "requested_model": "qwen3.5:4b" if backend == "ollama" else "claude-haiku-5-5",
        "answering_model": "qwen3.5:4b" if backend == "ollama" else "claude-haiku-5-5",
        "prompt_version": "matching-v1",
        "prompt_sha256": HEX,
        "request_sha256": HEX,
        "inputs": {"trec2021-queries": HEX},
        "git_commit": GIT_COMMIT,
        "git_clean": True,
        "lock_sha256": None,
        "started_utc": "2026-12-07T16:04:05Z",
        "seconds": 1.5,
        "attempts": 1,
        "package_version": "0.0.0",
    }
    if backend == "ollama":
        fields["ollama"] = OllamaProvenance(
            version="0.40.17",
            model_digest="96f38c742e0a",
            quantization="Q4_K_M",
            host="http://localhost:11434",
            num_ctx=16384,
            num_predict=4096,
            temperature=0,
            seed=20261207,
            load_duration_ns=1000,
            top_k=20,
            top_p=0.95,
            presence_penalty=0,
            think=False,
            size_bytes=4_000_000_000,
            size_vram_bytes=4_000_000_000,
        )
    else:
        fields["anthropic"] = AnthropicProvenance(
            api_version="2026-10-21",
            sdk_version="2.17.0",
            effort="medium",
            max_tokens=8000,
            request_id_header="req_1",
            batch_id="msgbatch_1" if backend == "anthropic-batch" else None,
        )
    fields.update(changes)
    return Provenance(**fields)


def anthropic_message(text: str = "{}", stop_reason: str = "end_turn") -> dict[str, Any]:
    return {
        "id": "msg_1",
        "type": "message",
        "role": "assistant",
        "model": "claude-haiku-5-5",
        "content": [{"type": "text", "text": text}],
        "stop_reason": stop_reason,
        "stop_sequence": None,
        "stop_details": None,
        "usage": {"input_tokens": 10, "output_tokens": 5},
    }


def ollama_response(text: str = "{}", done_reason: str = "stop") -> dict[str, Any]:
    return {
        "model": "qwen3.5:4b",
        "created_at": "2026-12-07T16:04:05Z",
        "message": {"role": "assistant", "content": text},
        "done": True,
        "done_reason": done_reason,
        "total_duration": 5,
        "load_duration": 1000,
        "prompt_eval_count": 10,
        "eval_count": 5,
    }


def reply_record(
    call: MatchingCall, backend: str = "anthropic-standard", **provenance_changes: Any
) -> ReplyRecord:
    reply = ollama_response() if backend == "ollama" else anthropic_message()
    return ReplyRecord(
        request_id=call.request_id,
        outcome="reply",
        reply=reply,
        provenance=provenance(backend, **provenance_changes),
    )


def counted_ollama_record(
    call: MatchingCall,
    prompt: Any,
    generated: Any,
    *,
    num_ctx: int = 16384,
    done_reason: str = "stop",
) -> ReplyRecord:
    """An answered Ollama reply with these token counts, run at this ``num_ctx`` (in its own provenance)."""
    base = provenance("ollama")
    assert base.ollama is not None
    ollama = base.ollama.model_copy(update={"num_ctx": num_ctx})
    return ReplyRecord(
        request_id=call.request_id,
        outcome="reply",
        reply={
            **ollama_response(done_reason=done_reason),
            "prompt_eval_count": prompt,
            "eval_count": generated,
        },
        provenance=base.model_copy(update={"ollama": ollama}),
    )


def git(repo: Path, *args: str) -> str:
    """Run git in a temporary repository, as nobody, never with the real repository's identity or hooks."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update({"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull})
    done = subprocess.run(
        [
            "git",
            "-c",
            "user.name=test",
            "-c",
            "user.email=test@example.invalid",
            "-c",
            "commit.gpgsign=false",
            "-c",
            f"core.hooksPath={os.devnull}",
            *args,
        ],
        cwd=repo,
        env=env,
        capture_output=True,
        text=True,
        check=True,
        timeout=60,
    )
    return done.stdout
