"""The exact request body for each backend, and the hash over it.

**Why this is in ``instrument/``** (Opus's recommendation, 2026-12-07): Phase 2.5's lock hashes this
folder, so it covers exactly what is *sent*, not only what is built. A change to a body, or to the
serialization below, changes the request's fingerprint, and the fingerprint is part of every reply's
provenance (Phase 1 scope doc amendment item 10). Standard library plus the request builder, and nothing
from ``run/``.

**What is sent** (Phase 1 IMPLEMENTATION doc §4; ``planning/07`` §5):

- *Anthropic*: ``model``, ``max_tokens``, ``system``, one ``user`` message and ``output_config.effort``, and
  nothing else, ever. Never ``temperature``, ``top_p`` or ``top_k`` (on API version ``2026-10-21`` any of
  them is a 400), ``thinking``, ``fallbacks``, stop sequences, tools or an output format.
- *Ollama*: ``/api/chat`` with a system message and a user message, ``stream: false``, ``think``,
  ``truncate: false`` and ``options``. Temperature 0 is fixed here in code (``planning/07`` §5), not a
  setting.
  **D3 (2026-12-09, his):** every sampling option is sent in every request (``num_ctx``, ``num_predict``,
  ``temperature``, ``seed``, ``top_k``, ``top_p`` and ``presence_penalty``), and ``think`` comes from the
  caller, none of them with a default, so no Modelfile and no later Ollama default changes an arm unseen. A
  Modelfile's own parameter lines are a fallback that is never relied on.
  ``truncate: false`` asks Ollama to refuse a prompt longer than its window (HTTP 400) rather than cut it. It
  is read **at the top level only**: inside ``options`` it does nothing (measured on Ollama 0.40.17,
  2026-12-07, ``docs/phases/evidence/phase-1/ollama-truncation.md`` fact 5; the rule chosen is its last
  section). It was already the behaviour on 0.40.17; sending it makes the refusal asked for, not left to the
  default of a future version.

**The serialization** is one canonical way: sorted keys, no spaces, UTF-8, the characters themselves rather
than ``\\u`` escapes, and no ``NaN`` or infinity. A hash taken over it is the same in every process.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any, Literal

from nightingale_coxcomb.instrument.request_builder import MatchingCall

Effort = Literal["medium", "high"]
EFFORTS: tuple[Effort, ...] = ("medium", "high")

ANTHROPIC_KEYS = ("model", "max_tokens", "system", "messages", "output_config")
OLLAMA_KEYS = ("model", "messages", "stream", "think", "truncate", "options")
OLLAMA_OPTION_KEYS = (
    "num_ctx",
    "num_predict",
    "temperature",
    "seed",
    "top_k",
    "top_p",
    "presence_penalty",
)

# Sent to no Claude arm: a Claude arm must be answered by the model that was named, with the API's own
# sampling, and the same prompt for every arm (planning/07 §5). **The Ollama body sends three of these on
# purpose** (D3, 2026-12-09, his): ``temperature`` (0, in code), ``top_k`` and ``top_p``, inside ``options``
# only, so a local arm's sampling is stated in every request rather than left to a Modelfile.
FORBIDDEN_KEYS = (
    "temperature",
    "top_p",
    "top_k",
    "thinking",
    "fallbacks",
    "stop_sequences",
    "tools",
    "tool_choice",
    "output_format",
)


def canonical_bytes(body: dict[str, Any]) -> bytes:
    """The body in the one canonical serialization: sorted keys, no spaces, UTF-8, no NaN."""
    return json.dumps(
        body, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    ).encode("utf-8")


def body_sha256(body: dict[str, Any]) -> str:
    """The SHA-256, in hex, of the body's canonical bytes."""
    return hashlib.sha256(canonical_bytes(body)).hexdigest()


def anthropic_body(
    call: MatchingCall, *, model: str, effort: str, max_tokens: int
) -> dict[str, Any]:
    """The Messages API body for one call: exactly the five keys of ``ANTHROPIC_KEYS``."""
    if effort not in EFFORTS:
        raise ValueError(
            f"effort must be one of {EFFORTS}, not {effort!r}: planning/07 §5 never sends `low` unless "
            "he chooses it"
        )
    return {
        "model": model,
        "max_tokens": max_tokens,
        "system": call.system,
        "messages": [{"role": "user", "content": call.user}],
        "output_config": {"effort": effort},
    }


def ollama_body(
    call: MatchingCall,
    *,
    model: str,
    num_ctx: int,
    num_predict: int,
    seed: int,
    top_k: int,
    top_p: float,
    presence_penalty: float,
    think: bool,
) -> dict[str, Any]:
    """The ``/api/chat`` body for one call. Temperature is 0 here, in code (``planning/07`` §5).

    **No argument has a default (D3, 2026-12-09, his):** a caller that forgot one would let a Modelfile or a
    later Ollama default change the arm unseen, so it is a ``TypeError`` instead. ``think`` is a top-level
    key, the rest are in ``options``.

    ``truncate`` is ``False`` at the top level (not in ``options``, where it does nothing): an over-long
    prompt is refused with a 400, never cut. ``shift`` is not sent: it changed nothing observable on
    0.40.17 (``docs/phases/evidence/phase-1/ollama-truncation.md``, (a2)).
    """
    return {
        "model": model,
        "messages": [
            {"role": "system", "content": call.system},
            {"role": "user", "content": call.user},
        ],
        "stream": False,
        "think": think,
        "truncate": False,
        "options": {
            "num_ctx": num_ctx,
            "num_predict": num_predict,
            "temperature": 0,
            "seed": seed,
            "top_k": top_k,
            "top_p": top_p,
            "presence_penalty": presence_penalty,
        },
    }
