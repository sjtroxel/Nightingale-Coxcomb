"""Step 6: what Ollama does with a prompt that is longer than its context window. Measured, not assumed.

**This file measures; it does not check.** The truncation check itself (Phase 1 IMPLEMENTATION doc §7) arrives
after he and Opus have chosen its rule from ``docs/phases/evidence/phase-1/ollama-truncation.md``, and is
added to this module then. Until that rule exists, nothing here fails a call.

Why it is measured first: §7 assumed that Ollama "cuts a prompt to fit", possibly silently, so that its
``prompt_eval_count`` reports the cut prompt and not the one sent. A local answer given to a prompt the model
never fully saw must not be scored as the arm's reading of that prompt (``planning/04`` §1.5). §7 also says a
rule that cries wolf on a repeated prefix "is wrong by construction", which is why the repeated-prefix
measurement (b) comes before any rule is written.

**What is measured** (every call is free: it runs against the local Ollama, with the settings' model):

- (a) a prompt about twice a requested ``num_ctx`` of 1,024, sent seven ways: as ``ollama_body`` builds
  it, and with ``truncate`` and ``shift`` set false, at the top level and inside ``options``. The first run
  showed Ollama raising any ``num_ctx`` below 2,048 to 2,048, so that prompt fitted the window in force, and
  two measurements were added:
  (a2) the same, for a prompt twice the 2,048 window, which really is over-long;
  (a3) a prompt that fits the window with a reply that does not, which is where context shifting would act;
- (b) the same normal prompt twice in a row, and a different call straight after;
- (c) the stand-in's tokenizer: deferred (Phase 2 pins the real model's);
- (d) the reply cap, ``num_predict`` 64;
- (e) the largest TREC call, against the settings' ``num_ctx``;
- (f) *added 2026-12-09, Phase 2 step 6 (§10.3):* the proof call, when one is named: one TREC 2021 call,
  sent at the settings' ``num_ctx`` and ``num_predict`` (the overrides included), recording whether Ollama
  refused it, the window check's verdict (``records.window_state``, the rule ``run_ollama`` applies),
  ``prompt_eval_count``, ``eval_count`` and ``done_reason``.

``measure_ollama`` takes an injected ``Http`` and calls, so a test exercises it with a fake and no server.
"""

from __future__ import annotations

import json
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any

from nightingale_coxcomb.instrument.request_body import ollama_body
from nightingale_coxcomb.instrument.request_builder import MatchingCall
from nightingale_coxcomb.run.backends import (
    Http,
    HttpFailure,
    OllamaIdentity,
    is_model,
    read_identity,
)
from nightingale_coxcomb.run.records import FLOOR_CTX, OllamaSettings, window_state

SMALL_CTX = 1024  # (a): the window the first over-long prompt is measured against, as the step 6 prompt asked
OVERLONG_FACTOR = 2  # (a), (a2): the prompt is about this many times the requested window
NEAR_FULL_TOKENS = 1800  # (a3): a prompt that fits FLOOR_CTX, with a reply that does not
NEAR_FULL_REPLY = 600  # (a3): the reply cap for it
SIZING_TOLERANCE = 0.05  # a sized prompt must calibrate within 5% of its target
SIZING_ROUNDS = 4
SHORT_REPLY = 16  # (a), (a2): a reply cap, so a measurement does not wait for a whole answer
CAP_64 = 64  # (d): the reply cap that should stop a reply with "length"
TIMEOUT = 900.0

# Variants of one body: (label, extra top-level fields, extra fields inside options).
Variant = tuple[str, dict[str, Any], dict[str, Any]]
SEVEN_WAYS: tuple[Variant, ...] = (
    ("as ollama_body builds it", {}, {}),
    ("truncate=false (top level)", {"truncate": False}, {}),
    ("shift=false (top level)", {"shift": False}, {}),
    ("truncate=false and shift=false (top level)", {"truncate": False, "shift": False}, {}),
    ("truncate=false (in options)", {}, {"truncate": False}),
    ("shift=false (in options)", {}, {"shift": False}),
    ("both false (in options)", {}, {"truncate": False, "shift": False}),
)


@dataclass(frozen=True)
class Probe:
    """One ``/api/chat`` call and the fields of its response that the rule depends on."""

    label: str
    num_ctx: int  # requested
    num_predict: int
    fields: dict[str, Any]  # the extra top-level or option fields sent beyond ``ollama_body``'s own
    status: int | None  # None: no HTTP response at all
    error: str | None  # the error body, or the connection error, or None
    prompt_eval_count: int | None
    prompt_eval_cached_count: int | None
    eval_count: int | None
    done_reason: str | None
    load_duration_ns: int | None
    response_keys: tuple[str, ...]  # every key of the response JSON, sorted
    cache_keys: tuple[str, ...]  # of those, every key that mentions "cache"
    seconds: float | None
    effective_ctx: int | None  # the loaded model's `context_length` in /api/ps right after the call

    def as_dict(self) -> dict[str, Any]:
        return dict(self.__dict__)


def effective_context(http: Http, settings: OllamaSettings) -> int | None:
    """The window the runner actually has: ``context_length`` of the model in ``/api/ps``, or None.

    Measured 2026-12-07 on 0.40.17: a ``num_ctx`` below 2,048 is raised to 2,048, so the number requested is
    not always the window in force. *Changed 2026-12-13:* a name with no tag means ``:latest``
    (``backends.is_model``); the exact match found nothing for ``eval-v1.toml``'s untagged name.
    """
    try:
        reply = http("GET", f"{settings.host}/api/ps", None, 30.0)
        for entry in json.loads(reply.body)["models"]:
            if is_model(entry, settings.model):
                value = entry.get("context_length")
                return value if isinstance(value, int) else None
    except (HttpFailure, ValueError, KeyError, TypeError):
        pass
    return None


def chat(
    http: Http,
    settings: OllamaSettings,
    call: MatchingCall,
    *,
    label: str,
    user: str | None = None,
    num_ctx: int | None = None,
    num_predict: int | None = None,
    fields: dict[str, Any] | None = None,
    option_fields: dict[str, Any] | None = None,
    clock: Callable[[], float] | None = None,
) -> Probe:
    """Send one measurement call and keep what the rule depends on. Never raises for an HTTP error status."""
    body = ollama_body(
        call,
        model=settings.model,
        num_ctx=num_ctx or settings.num_ctx,
        num_predict=num_predict or settings.num_predict,
        seed=settings.seed,
        top_k=settings.top_k,
        top_p=settings.top_p,
        presence_penalty=settings.presence_penalty,
        think=settings.think,
    )
    if user is not None:
        body["messages"][1]["content"] = user
    body.update(fields or {})
    body["options"].update(option_fields or {})
    sent = {**(fields or {}), **{"options." + k: v for k, v in (option_fields or {}).items()}}
    now = clock or time.monotonic
    t0 = now()
    try:
        reply = http("POST", f"{settings.host}/api/chat", body, TIMEOUT)
    except HttpFailure as error:
        return Probe(
            label=label,
            num_ctx=body["options"]["num_ctx"],
            num_predict=body["options"]["num_predict"],
            fields=sent,
            status=None,
            error=str(error),
            prompt_eval_count=None,
            prompt_eval_cached_count=None,
            eval_count=None,
            done_reason=None,
            load_duration_ns=None,
            response_keys=(),
            cache_keys=(),
            seconds=None,
            effective_ctx=None,
        )
    seconds = now() - t0
    text = reply.body.decode("utf-8", errors="replace")
    try:
        parsed = json.loads(text)
    except ValueError:
        parsed = None
    if not isinstance(parsed, dict):
        parsed = {}
    keys = tuple(sorted(parsed))

    def number(key: str) -> int | None:
        value = parsed.get(key)
        return value if isinstance(value, int) else None

    done = parsed.get("done_reason")
    return Probe(
        label=label,
        num_ctx=body["options"]["num_ctx"],
        num_predict=body["options"]["num_predict"],
        fields=sent,
        status=reply.status,
        error=None if reply.status == 200 else str(parsed.get("error", text))[:300],
        prompt_eval_count=number("prompt_eval_count"),
        prompt_eval_cached_count=number("prompt_eval_cached_count"),
        eval_count=number("eval_count"),
        done_reason=done if isinstance(done, str) else None,
        load_duration_ns=number("load_duration"),
        response_keys=keys,
        cache_keys=tuple(k for k in keys if "cache" in k.lower()),
        seconds=round(seconds, 2),
        effective_ctx=effective_context(http, settings),
    )


def size_overlong_user(
    http: Http,
    settings: OllamaSettings,
    call: MatchingCall,
    *,
    target_tokens: int,
) -> tuple[str, Probe]:
    """A user message built from the call's own text, sized so its prompt is about ``target_tokens`` long.

    Sized with a calibration call (``num_ctx`` large, one token of reply): the call's text is repeated, and
    cut, until the calibration call's ``prompt_eval_count`` is within ``SIZING_TOLERANCE`` of the target.
    Returns the user text and the calibration probe that confirmed it.
    """
    user = call.user
    probe = chat(http, settings, call, label="calibration", user=user, num_predict=1)
    for _ in range(SIZING_ROUNDS):
        count = probe.prompt_eval_count
        if count is None:
            raise RuntimeError(f"the calibration call gave no prompt_eval_count: {probe}")
        if abs(count - target_tokens) <= SIZING_TOLERANCE * target_tokens:
            return user, probe
        wanted = int(len(user) * target_tokens / count)
        repeats = wanted // len(call.user) + 1
        user = (call.user * repeats)[:wanted]
        probe = chat(http, settings, call, label="calibration", user=user, num_predict=1)
    raise RuntimeError(f"could not size a prompt to about {target_tokens} tokens: {probe}")


def _over_long(
    http: Http,
    settings: OllamaSettings,
    call: MatchingCall,
    say: Callable[[str], None],
    results: dict[str, Any],
    *,
    name: str,
    requested_ctx: int,
    target_tokens: int,
) -> None:
    """(a), (a2): a prompt of about ``target_tokens``, sent with ``num_ctx`` ``requested_ctx``, seven ways."""
    say(f"({name}) sizing a prompt of about {target_tokens} tokens from {call.request_id}")
    user, calibration = size_overlong_user(http, settings, call, target_tokens=target_tokens)
    results[f"{name}_calibration"] = calibration.as_dict() | {"user_chars": len(user)}
    results[f"{name}_variants"] = []
    for label, fields, option_fields in SEVEN_WAYS:
        say(f"({name}) num_ctx {requested_ctx}: {label}")
        probe = chat(
            http,
            settings,
            call,
            label=label,
            user=user,
            num_ctx=requested_ctx,
            num_predict=SHORT_REPLY,
            fields=fields,
            option_fields=option_fields,
        )
        results[f"{name}_variants"].append(probe.as_dict())


def measure_ollama(
    http: Http,
    settings: OllamaSettings,
    calls: Sequence[MatchingCall],
    *,
    say: Callable[[str], None] = print,
    proof_call: MatchingCall | None = None,
) -> dict[str, Any]:
    """All the measurements (a), (a2), (a3), (b), (d), (e) and, if ``proof_call`` is given, (f).

    (c), the tokenizer, is deferred (Phase 2 counts it, in ``testset/tokens.py``). ``calls`` is every TREC
    2021 call, both kinds; the first is the "normal" call, and the one with the most characters (system plus
    user) is the largest for (e). ``proof_call`` is sent last, once, with no overrides beyond ``settings``.
    """
    identity: OllamaIdentity = read_identity(http, settings.host, settings.model)
    normal = calls[0]
    largest = max(calls, key=lambda c: len(c.system) + len(c.user))
    results: dict[str, Any] = {
        "identity": identity.__dict__,
        "settings": {"num_ctx": settings.num_ctx, "num_predict": settings.num_predict},
        "normal_call": {
            "request_id": normal.request_id,
            "chars": len(normal.system) + len(normal.user),
        },
        "largest_call": {
            "request_id": largest.request_id,
            "chars": len(largest.system) + len(largest.user),
            "criterion_count": largest.criterion_count,
        },
        "calls_built": len(calls),
    }

    _over_long(
        http,
        settings,
        normal,
        say,
        results,
        name="a",
        requested_ctx=SMALL_CTX,
        target_tokens=OVERLONG_FACTOR * SMALL_CTX,
    )
    _over_long(
        http,
        settings,
        normal,
        say,
        results,
        name="a2",
        requested_ctx=FLOOR_CTX,
        target_tokens=OVERLONG_FACTOR * FLOOR_CTX,
    )

    say(
        f"(a3) a prompt of about {NEAR_FULL_TOKENS} tokens fits {FLOOR_CTX}; a {NEAR_FULL_REPLY}-token reply"
    )
    near_user, near_calibration = size_overlong_user(
        http, settings, normal, target_tokens=NEAR_FULL_TOKENS
    )
    results["a3_calibration"] = near_calibration.as_dict() | {"user_chars": len(near_user)}
    results["a3_variants"] = [
        chat(
            http,
            settings,
            normal,
            label=label,
            user=near_user,
            num_ctx=FLOOR_CTX,
            num_predict=NEAR_FULL_REPLY,
            fields=fields,
        ).as_dict()
        for label, fields, _ in SEVEN_WAYS[:4]
    ]

    say("(b) the same normal prompt twice in a row, at the settings' num_ctx")
    results["b_twice"] = [
        chat(http, settings, normal, label=f"normal, call {n}", num_predict=1).as_dict()
        for n in (1, 2)
    ]
    other = next(
        (c for c in calls if c.kind == normal.kind and c.request_id != normal.request_id), None
    )
    if other is not None:
        say(
            "(b, extra) a different call of the same kind straight after: shares the system prompt only"
        )
        results["b_other_call"] = chat(
            http, settings, other, label=f"other call {other.request_id}", num_predict=1
        ).as_dict()

    say(f"(d) the normal prompt with num_predict {CAP_64}")
    results["d_reply_cap"] = chat(
        http, settings, normal, label=f"num_predict {CAP_64}", num_predict=CAP_64
    ).as_dict()

    say(f"(e) the largest TREC call, {largest.request_id}, at num_ctx {settings.num_ctx}")
    results["e_largest"] = chat(http, settings, largest, label="largest", num_predict=1).as_dict()
    if proof_call is not None:
        results["proof_call"] = prove(http, settings, proof_call, say=say)
    return results


def prove(
    http: Http, settings: OllamaSettings, call: MatchingCall, *, say: Callable[[str], None] = print
) -> dict[str, Any]:
    """(f) The proof call: one call at the settings' ``num_ctx`` and ``num_predict``, with what it showed.

    ``refused``: Ollama answered with a status of 400 or more. ``window_check``: ``records.window_state``'s
    verdict on the reply (``ok``, ``filled`` or ``unknown``), or ``no reply`` if there was no reply to check.
    Nothing here raises for a refusal: the refusal is the measurement.
    """
    say(
        f"(f) the proof call {call.request_id} at num_ctx {settings.num_ctx}, "
        f"num_predict {settings.num_predict}"
    )
    probe = chat(http, settings, call, label="proof call")
    answered = probe.status == 200
    verdict = (
        window_state(
            {"prompt_eval_count": probe.prompt_eval_count, "eval_count": probe.eval_count},
            probe.num_ctx,
        )
        if answered
        else "no reply"
    )
    return {
        "request_id": call.request_id,
        "criterion_count": call.criterion_count,
        "chars": len(call.system) + len(call.user),
        "num_ctx": probe.num_ctx,
        "num_predict": probe.num_predict,
        "refused": probe.status is not None and probe.status >= 400,
        "window_check": verdict,
        "prompt_eval_count": probe.prompt_eval_count,
        "eval_count": probe.eval_count,
        "done_reason": probe.done_reason,
        "probe": probe.as_dict(),
    }
