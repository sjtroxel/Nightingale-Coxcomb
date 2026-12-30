"""The three backends: Anthropic standard, Anthropic Batch and Ollama. Only this module imports ``anthropic``.

**What every backend does** (Phase 1 IMPLEMENTATION doc §5-§6):

- takes its calls, the settings, a run folder and the TREC 2021 patient IDs (all in a ``Context``);
- **checks every call's patient ID against those IDs again, just before sending** (the runner's second guard;
  the request builder is the first, ``planning/05`` §3.1);
- saves the request record before it sends, and the reply record as it arrives, **before anything parses it**;
- skips every request ID that already has a reply file (resume).

Sleeps, clocks, the HTTP calls and the SDK client are injected, so a test never waits and never touches the
network. **No method of a real ``anthropic.Anthropic`` client is called by any test**; they use fakes.

**What is a failure, and what is an answer** (``planning/07`` §6.1, §6.2):

- *A transport failure* is not an answer: a connection error or timeout, a 408, 409 or 429, or any status of
  500 or above (the installed SDK's own retry rule, which our ``max_retries=0`` turns off). Each is saved as
  its own attempt file, and the same request is sent again, **at most 3 times (4 attempts in all)**; after
  the fourth, a ``"no reply"`` record is written.
- *A rejection* (any other HTTP error status, 400, 401, 403, 404 and 413 among them) is our request
  or our key, not the arm's failure. It is saved as an attempt, writes **no** reply record, and raises
  ``RequestRejected``, stopping the run.
- *A reply that came back* is the arm's answer whatever its stop reason, and is never retried.
- *A reply that is not an answer* (``records.check_reply``): from another model (``ModelMismatch``), or a
  local reply that filled the window (``prompt_eval_count + eval_count >= num_ctx``, ``WindowFilled``; either
  count unusable, ``WindowUnknown``; Phase 3 finding 6). It is saved first, then the exception is raised and
  the run stops. These are ``NotAnAnswer``, not ``RunStopped``: **the run cannot be resumed past one**.
  Every command that sends re-checks every saved reply before it sends anything, and stops with the same
  exception.

**A run is pinned to one setup** (``run.json``, ``_pin_run``): the first start writes it, every later start in
every command must equal it (backend, the backend's settings, the prompt, the inputs), or ``RunSetupChanged``.

**Official runs** (Phase 3 IMPLEMENTATION doc §6-§7): a ``Context`` with ``official_ids`` set is an official
run. Then ``check_calls`` refuses every call that is not one of those test calls (in place of the TREC-only
rule), every reply's provenance carries ``lock_sha256``, every Batch record carries the submit's commit and
lock hash, and **a reply from a model other than the one requested is kept, said, and passed over** instead
of stopping the run (finding 8): the scoring assembly counts it as "no reply". A window that filled, or could
not be read, still stops an official run: that is the instrument's fault, never an answer.
"""

from __future__ import annotations

import json
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable, Collection, Mapping, Sequence
from concurrent.futures import FIRST_COMPLETED, Future, ThreadPoolExecutor, wait
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal, NoReturn

import anthropic
from anthropic._constants import ANTHROPIC_API_VERSION

from nightingale_coxcomb import __version__ as PACKAGE_VERSION
from nightingale_coxcomb.instrument.request_body import anthropic_body, body_sha256, ollama_body
from nightingale_coxcomb.instrument.request_builder import MatchingCall, Refused
from nightingale_coxcomb.run import store
from nightingale_coxcomb.run.records import (
    AnthropicProvenance,
    AttemptRecord,
    Backend,
    BatchPrices,
    BatchRecord,
    CollectedRecord,
    GitState,
    InvocationRecord,
    ModelMismatch,
    NotAnAnswer,
    OllamaProvenance,
    Provenance,
    ReplyRecord,
    RequestRecord,
    RunRecord,
    Settings,
    check_reply,
    dump,
    load,
    utc_now,
)

MAX_ATTEMPTS = 4  # the first try and at most 3 retries (planning/07 §6.2)
BACKOFF_SECONDS = (5, 20, 60)  # the wait after the 1st, 2nd and 3rd failed attempt
OLLAMA_TIMEOUT_SECONDS = 900.0
PS_TIMEOUT_SECONDS = (
    30.0  # `GET /api/ps`: a small read of what is loaded, never allowed to hold up a run
)
MESSAGE_LIMIT = 2000  # an error's message is kept to this many characters


class RequestRejected(Exception):
    """The request or the key was refused (a 4xx that is not a 429): never scored as the arm's failure."""


class RunStopped(Exception):
    """The run stopped on a transport failure or an unreadable server; run it again to resume."""


class OllamaChanged(Exception):
    """Ollama's version, or the model's digest or quantization, changed during or between runs."""


class BatchError(Exception):
    """A Batch's results are not what was sent, or a result is one this run never causes."""


class OpenBatch(Exception):
    """A Batch was submitted and not yet collected: it must be collected before another is submitted."""


class CountFailed(Exception):
    """The free token count could not be made. The spend check fails closed: nothing was sent or spent."""


class ModelsCheckFailed(Exception):
    """``models.retrieve`` failed for a model ID. Nothing is recorded; nothing was spent."""


# --- the run's shared inputs --------------------------------------------------


@dataclass(frozen=True)
class Context:
    """Everything a backend takes besides its calls and its client. The clocks and sleep are injected."""

    directory: Path  # the run folder: benchmark/runs/dev/<run-id>/
    settings: Settings
    trec_ids: frozenset[
        str
    ]  # the TREC 2021 patient IDs: the only patients a development run may name
    git: GitState  # taken once, at the start of the run
    inputs: Mapping[str, str]  # manifest file ID -> SHA-256, from the manifest
    # Phase 3: the lock's SHA-256, written into every reply's provenance and every Batch record; None for a
    # development run.
    lock_sha256: str | None = None
    # Phase 4 Part 2: the SHA-256 of the arm-5 stage lock the run's arm needs (``gate.addendum_lock_sha256``),
    # written into every reply's provenance beside the lock's. None for every run but the official teacher's
    # and arm 5's.
    addendum_lock_sha256: str | None = None
    # Phase 3: the request IDs an official run may send (exactly its share of the frozen 210). None for a
    # development run, which takes TREC 2021 patients only. Set together with ``lock_sha256``.
    official_ids: frozenset[str] | None = None
    sleep: Callable[[float], None] = time.sleep
    utc: Callable[[], str] = utc_now
    clock: Callable[[], float] = time.monotonic
    say: Callable[[str], None] = print


@dataclass(frozen=True)
class Summary:
    sent: int  # requests that were sent (and got a reply, or a "no reply" record)
    skipped: int  # requests that already had a reply file
    no_reply: int  # of those sent, how many ended as "no reply"


def check_calls(calls: Sequence[MatchingCall], ctx: Context) -> None:
    """The runner's guard: every call is a TREC 2021 patient's, and no request ID appears twice.

    In an official run (``ctx.official_ids`` set) the rule is the official one instead: every call is a test
    patient's and one of the run's own request IDs. A TREC call can never enter an official folder, and a
    test call can never enter a development one.
    """
    seen: set[str] = set()
    for call in calls:
        if ctx.official_ids is not None:
            if not call.patient_id.startswith("sigir-") or call.request_id not in ctx.official_ids:
                raise Refused(
                    f"{call.request_id!r} is not one of this official run's test calls; nothing was sent"
                )
        elif call.patient_id not in ctx.trec_ids:
            raise Refused(
                f"patient {call.patient_id!r} is not a TREC 2021 patient: development runs accept TREC "
                "2021 patients only (planning/05 §3.1); nothing was sent"
            )
        if call.request_id in seen:
            raise ValueError(f"request ID {call.request_id!r} appears twice in the run")
        seen.add(call.request_id)


def check_official_calls(
    calls: Sequence[MatchingCall], expected_request_ids: Collection[str]
) -> None:
    """``check_calls``' official form (Phase 2.5 IMPLEMENTATION doc §10.2): every call is a test call, and
    the request IDs are exactly the frozen set's, none missing, none extra and none twice.
    """
    ids = [call.request_id for call in calls]
    expected = set(expected_request_ids)
    problems = {
        "not a test call": [
            call.request_id for call in calls if not call.patient_id.startswith("sigir-")
        ],
        "twice": sorted({request_id for request_id in ids if ids.count(request_id) > 1}),
        "missing": sorted(expected - set(ids)),
        "not in the frozen set": sorted(set(ids) - expected),
    }
    named = [
        f"{what}: {', '.join(found[:5])} ({len(found)})"
        for what, found in problems.items()
        if found
    ]
    if named:
        raise Refused("the official calls are not the frozen set's. " + "; ".join(named))


def _request_record(call: MatchingCall, backend: Backend, body: dict[str, Any]) -> RequestRecord:
    return RequestRecord(
        request_id=call.request_id,
        patient_id=call.patient_id,
        nct_id=call.nct_id,
        kind=call.kind,
        criterion_count=call.criterion_count,
        backend=backend,
        body=body,
        body_sha256=body_sha256(body),
    )


def _attempt_record(
    ctx: Context, request_id: str, n: int, error: BaseException, status: int | None
) -> AttemptRecord:
    """An attempt of the standard API or Ollama (no Batch, so ``batch_id`` is None)."""
    return AttemptRecord(
        request_id=request_id,
        n=n,
        utc=ctx.utc(),
        error_type=type(error).__name__,
        message=str(error)[:MESSAGE_LIMIT],
        status_code=status,
        batch_id=None,
    )


def _pin_run(ctx: Context, backend: Backend, calls: Sequence[MatchingCall]) -> None:
    """Pin the run folder to this setup (``run.json``), or check it against the one already pinned.

    Called by every command right after ``check_calls``, before the open-batch check, the resume re-check,
    the identity read and any send. ``RunSetupChanged`` if the folder was pinned to a different backend,
    settings section, prompt or inputs. Every call in the command must share one prompt version and hash
    (``ValueError`` otherwise). ``git_commit`` and ``git_clean`` are not pinned, and neither is the list of
    calls (``RunRecord``).
    """
    store.pin_run(ctx.directory, _run_record(ctx, backend, calls))


def _run_record(
    ctx: Context,
    backend: Backend,
    calls: Sequence[MatchingCall],
    parallel: int | None = None,
) -> RunRecord:
    prompts = sorted({(call.prompt_version, call.prompt_sha256) for call in calls})
    if len(prompts) != 1:
        raise ValueError(
            f"a run uses one prompt, and these calls carry {len(prompts)}: {prompts}; nothing was sent"
        )
    [(version, sha256)] = prompts
    return RunRecord(
        backend=backend,
        settings=ctx.settings.ollama if backend == "ollama" else ctx.settings.anthropic,
        prompt_version=version,
        prompt_sha256=sha256,
        inputs=dict(ctx.inputs),
        created_utc=ctx.utc(),
        parallel=parallel,
    )


def precheck_resume(ctx: Context, backend: Backend, calls: Sequence[MatchingCall]) -> None:
    """Before a paid command asks for the key: the run's pin and its saved replies, **read only**.

    If the run folder exists, its ``run.json`` (if any) is compared with this setup (``RunSetupChanged``)
    and every saved reply is re-checked (``NotAnAnswer``), exactly as the sending command will do again
    after the typed ``yes``. Nothing is written: a missing ``run.json`` is left for the sending command to
    pin. Added 2026-12-07 (Opus's review of step 7), so a run that cannot be resumed is refused before the
    key prompt, the counts and the ``yes``, not after.
    """
    if not ctx.directory.is_dir():
        return
    record = _run_record(ctx, backend, calls)
    if (ctx.directory / record.filename).exists():
        store.pin_run(ctx.directory, record)  # the file exists, so this only compares
    _recheck_saved(ctx)


def _recheck_saved(ctx: Context) -> None:
    """Re-check every saved reply before anything is sent: a run that holds a non-answer cannot be resumed.

    ``check_reply`` raises the same exception that stopped the run the first time (``ModelMismatch``,
    ``WindowFilled`` or ``WindowUnknown``), naming the request ID and saying the run cannot be resumed past
    it. Without this a resumed run skips every saved reply, and a window-filled one is read as "cut off".
    """
    for request_id in sorted(store.saved_replies(ctx.directory)):
        _check_answer(store.read_reply(ctx.directory, request_id), ctx, quiet=True)


def _check_answer(record: ReplyRecord, ctx: Context, *, quiet: bool = False) -> None:
    """``check_reply``, except that an official run passes over a reply from another model (finding 8).

    In an official run a ``ModelMismatch`` is kept and said (unless ``quiet``, on a re-check of saved replies)
    and the run goes on; the scoring assembly counts that call as "no reply" (``planning/07`` §5: "an error,
    not an answer"). Every other ``NotAnAnswer`` (a filled or unreadable window) stops every run.
    """
    try:
        check_reply(record)
    except ModelMismatch as error:
        if ctx.official_ids is None:
            raise
        if not quiet:
            ctx.say(
                f"NOTE, official run: {error}. Kept; it is scored as 'no reply'; the run goes on"
            )


def _provenance(
    ctx: Context,
    call: MatchingCall,
    request: RequestRecord,
    *,
    answering_model: str | None,
    started_utc: str,
    seconds: float | None,
    attempts: int,
    anthropic_part: AnthropicProvenance | None = None,
    ollama_part: OllamaProvenance | None = None,
) -> Provenance:
    return Provenance(
        backend=request.backend,
        requested_model=request.body["model"],
        answering_model=answering_model,
        prompt_version=call.prompt_version,
        prompt_sha256=call.prompt_sha256,
        request_sha256=request.body_sha256,
        inputs=dict(ctx.inputs),
        git_commit=ctx.git.commit,
        git_clean=ctx.git.clean,
        lock_sha256=ctx.lock_sha256,
        addendum_lock_sha256=ctx.addendum_lock_sha256,
        started_utc=started_utc,
        seconds=seconds,
        attempts=attempts,
        package_version=PACKAGE_VERSION,
        anthropic=anthropic_part,
        ollama=ollama_part,
    )


# --- Anthropic ---------------------------------------------------------------


# The runner's name for a client's type: only this module imports ``anthropic``.
Client = anthropic.Anthropic


def make_client(api_key: str) -> anthropic.Anthropic:
    """The SDK client, with its own retries OFF so that every attempt is visible and counted here."""
    return anthropic.Anthropic(api_key=api_key, max_retries=0)


# The parameters ``messages.count_tokens`` takes that a request body of ours can carry (read in the
# installed SDK 2.17.0, ``resources/messages/messages.py``): everything but ``max_tokens``, which that
# endpoint does not accept.
_COUNT_TOKENS_KEYS = ("model", "system", "messages", "output_config")
# Left out of a count: how long the reply may be, and where it is read (Phase 6.6). Neither changes the input.
_NOT_COUNTED = ("max_tokens", "inference_geo")


def count_input_tokens(client: anthropic.Anthropic, body: Mapping[str, Any]) -> int:
    """The input tokens of one request body, by Anthropic's free ``count_tokens`` endpoint (it needs the key).

    Only the parameters that endpoint accepts are sent: ``model``, ``system``, ``messages`` and
    ``output_config``. ``max_tokens`` and ``inference_geo`` are left out (the endpoint takes neither), and
    **a body with any other key is a ``ValueError``**, so a parameter that could change the count is never
    silently dropped. The count is an estimate (the docs say so); the worst case adds 5 % and 100 tokens. A
    failed call, or a count that is not a whole number of tokens, is ``CountFailed``: the caller refuses,
    and nothing is spent.
    """
    unknown = sorted(set(body) - set(_COUNT_TOKENS_KEYS) - set(_NOT_COUNTED))
    if unknown:
        raise ValueError(
            f"a request body carries {unknown}, which count_tokens may not have been told about"
        )
    try:
        counted = client.messages.count_tokens(**{key: body[key] for key in _COUNT_TOKENS_KEYS})
    except (anthropic.APIConnectionError, anthropic.APIStatusError) as error:
        raise CountFailed(
            f"the token count failed ({type(error).__name__}): {str(error)[:300]}. "
            "Nothing was sent or spent"
        ) from error
    tokens = counted.input_tokens
    if isinstance(tokens, bool) or not isinstance(tokens, int) or tokens < 0:
        raise CountFailed(
            f"the token count came back as {tokens!r}, not a whole number. Nothing was sent or spent"
        )
    return tokens


class NoAnswer(Exception):
    """One request, asked once, had no answer: too slow, not reached, or the API was busy."""


def ask_once(
    client: anthropic.Anthropic, body: Mapping[str, Any], *, timeout: float
) -> dict[str, Any]:
    """The reply to one request, asked once and as the site asks it (**paid**). For timing (Phase 6.6).

    ``NoAnswer`` when the fault was not the request's, and ``RequestRejected`` when it was.
    """
    try:
        raw = client.messages.with_raw_response.create(**body, timeout=timeout)
        reply: dict[str, Any] = raw.parse().model_dump(mode="json")
    except (anthropic.APIConnectionError, anthropic.APIStatusError) as error:
        if is_transport_failure(error):
            raise NoAnswer(type(error).__name__) from error
        raise RequestRejected(
            f"the API refused the request ({type(error).__name__}): {str(error)[:300]}"
        ) from error
    return reply


def retrieve_models(client: anthropic.Anthropic, model_ids: Sequence[str]) -> list[dict[str, Any]]:
    """``models.retrieve`` for each ID (free; it needs the key): the fields the Models API check records.

    Each result is JSON-ready, one dict per ID in the order given. A failed call for any ID is
    ``ModelsCheckFailed`` naming it, and nothing is returned: the check records all of them or none.
    """
    found: list[dict[str, Any]] = []
    for model_id in model_ids:
        try:
            info = client.models.retrieve(model_id)
        except (anthropic.APIConnectionError, anthropic.APIStatusError) as error:
            raise ModelsCheckFailed(
                f"models.retrieve({model_id!r}) failed ({type(error).__name__}): {str(error)[:300]}"
            ) from error
        found.append(info.model_dump(mode="json"))
    return found


def _anthropic_part(
    ctx: Context, *, header: str | None, batch_id: str | None
) -> AnthropicProvenance:
    s = ctx.settings.anthropic
    return AnthropicProvenance(
        api_version=ANTHROPIC_API_VERSION,
        sdk_version=anthropic.__version__,
        effort=s.effort,
        max_tokens=s.max_tokens,
        request_id_header=header,
        batch_id=batch_id,
    )


def _anthropic_request(call: MatchingCall, backend: Backend, ctx: Context) -> RequestRecord:
    s = ctx.settings.anthropic
    body = anthropic_body(call, model=s.model, effort=s.effort, max_tokens=s.max_tokens)
    return _request_record(call, backend, body)


# The statuses the installed SDK's own retry rule retries besides 429 and 5xx: a request timeout and a lock
# timeout (anthropic/_base_client.py `_should_retry`, the 408 branch at line 1021 and the 409 branch at line
# 1026, SDK 2.17.0). Our client is built with `max_retries=0`, so its retries are ours to make, and ours
# copies its rule.
_SDK_RETRIED_STATUSES = (408, 409)


def is_transport_failure(error: Exception) -> bool:
    """A connection error or timeout, a 408, 409 or 429, or a status of 500 or above: not an answer.

    This is the installed SDK's own rule (`_should_retry`: 408, 409, 429 and 5xx; its 408 and 409 branches
    are at `_base_client.py` lines 1021 and 1026), which our `max_retries=0` switches off. 408 (a request
    timeout) and 409 (a lock timeout) say the server could not take the request now, not that the request or
    the key is wrong. Every other status (400, 401, 403, 404, 413, ...) is our request or our key.
    """
    if isinstance(error, anthropic.APIConnectionError | anthropic.RateLimitError):
        return True
    return isinstance(error, anthropic.APIStatusError) and (
        error.status_code >= 500 or error.status_code in _SDK_RETRIED_STATUSES
    )


def _no_reply(
    ctx: Context,
    call: MatchingCall,
    request: RequestRecord,
    *,
    attempts: int,
    started_utc: str,
    seconds: float | None,
    anthropic_part: AnthropicProvenance | None = None,
    ollama_part: OllamaProvenance | None = None,
) -> None:
    record = ReplyRecord(
        request_id=call.request_id,
        outcome="no reply",
        reply=None,
        provenance=_provenance(
            ctx,
            call,
            request,
            answering_model=None,
            started_utc=started_utc,
            seconds=seconds,
            attempts=attempts,
            anthropic_part=anthropic_part,
            ollama_part=ollama_part,
        ),
    )
    store.save_reply(ctx.directory, record)


def _standard_call(
    client: anthropic.Anthropic, call: MatchingCall, ctx: Context
) -> Literal["reply", "no reply"]:
    """One request, with its retries. Raises ``RequestRejected`` or ``ModelMismatch`` to stop the run."""
    request = _anthropic_request(call, "anthropic-standard", ctx)
    store.save_request(ctx.directory, request)
    failed = store.attempt_count(ctx.directory, call.request_id)
    while True:
        if failed >= MAX_ATTEMPTS:  # a restart found the attempts used up
            _no_reply(
                ctx,
                call,
                request,
                attempts=failed,
                started_utc=ctx.utc(),
                seconds=None,
                anthropic_part=_anthropic_part(ctx, header=None, batch_id=None),
            )
            return "no reply"
        started, t0 = ctx.utc(), ctx.clock()
        try:
            raw = client.messages.with_raw_response.create(**request.body)
            message = raw.parse()
            header = raw.headers.get("request-id")
        except (anthropic.APIConnectionError, anthropic.APIStatusError) as error:
            seconds = ctx.clock() - t0
            failed += 1
            status = error.status_code if isinstance(error, anthropic.APIStatusError) else None
            store.save_attempt(
                ctx.directory, _attempt_record(ctx, call.request_id, failed, error, status)
            )
            if not is_transport_failure(error):
                raise RequestRejected(
                    f"{call.request_id}: the API refused the request ({type(error).__name__}, "
                    f"status {status}): {str(error)[:300]}. This is our request or our key, not the arm's "
                    "failure; no reply record was written"
                ) from error
            if failed >= MAX_ATTEMPTS:
                _no_reply(
                    ctx,
                    call,
                    request,
                    attempts=failed,
                    started_utc=started,
                    seconds=seconds,
                    anthropic_part=_anthropic_part(ctx, header=None, batch_id=None),
                )
                return "no reply"
            ctx.sleep(BACKOFF_SECONDS[failed - 1])
            continue
        record = ReplyRecord(
            request_id=call.request_id,
            outcome="reply",
            reply=message.model_dump(mode="json"),
            provenance=_provenance(
                ctx,
                call,
                request,
                answering_model=message.model,
                started_utc=started,
                seconds=ctx.clock() - t0,
                attempts=failed + 1,
                anthropic_part=_anthropic_part(ctx, header=header, batch_id=None),
            ),
        )
        store.save_reply(ctx.directory, record)  # raw first, always
        check_reply(record)
        return "reply"


def run_anthropic_standard(
    client: anthropic.Anthropic, calls: Sequence[MatchingCall], ctx: Context
) -> Summary:
    """Haiku (or whichever model the settings name) through the standard Messages API, one call at a time."""
    check_calls(calls, ctx)
    _pin_run(ctx, "anthropic-standard", calls)
    _recheck_saved(ctx)
    done = store.saved_replies(ctx.directory)
    sent = skipped = no_reply = 0
    for call in calls:
        if call.request_id in done:
            skipped += 1
            continue
        check_calls([call], ctx)  # the second guard, just before sending
        outcome = _standard_call(client, call, ctx)
        sent += 1
        no_reply += outcome == "no reply"
    return Summary(sent, skipped, no_reply)


# --- Anthropic Batch ---------------------------------------------------------

_BATCH_FILE = re.compile(r"batch-(\d+)\.json")
_COLLECTED_FILE = re.compile(r"batch-(\d+)\.collected\.json")


def _batch_numbers(directory: Path) -> tuple[list[int], set[int]]:
    """(every submitted batch's number, in order; the numbers that were collected)."""
    submitted: list[int] = []
    collected: set[int] = set()
    for path in directory.iterdir():
        if match := _BATCH_FILE.fullmatch(path.name):
            submitted.append(int(match[1]))
        elif match := _COLLECTED_FILE.fullmatch(path.name):
            collected.add(int(match[1]))
    return sorted(submitted), collected


def open_batches(directory: Path) -> list[int]:
    """The numbers of the Batches submitted and not yet collected, in order (a missing folder has none)."""
    if not directory.is_dir():
        return []
    submitted, collected = _batch_numbers(directory)
    return [n for n in submitted if n not in collected]


def open_batch_message(number: int, collect_command: str) -> str:
    return f"batch {number} was submitted and has not been collected: run {collect_command} first"


def batch_submit(
    client: anthropic.Anthropic,
    calls: Sequence[MatchingCall],
    ctx: Context,
    *,
    collect_command: str = "batch-collect",
    prices: BatchPrices | None = None,
) -> BatchRecord | None:
    """Submit one Batch of the calls that have no reply file. None if there is nothing to send.

    Refuses while any ``batch-<n>.json`` has no ``batch-<n>.collected.json`` (``OpenBatch``): a request that
    is still processing is never sent a second time. The request records are saved first. A failure to create
    the Batch is not retried here: nothing is written, and running the command again is the retry.
    """
    check_calls(calls, ctx)
    _pin_run(ctx, "anthropic-batch", calls)
    _recheck_saved(ctx)
    open_ones = open_batches(ctx.directory)
    if open_ones:
        raise OpenBatch(open_batch_message(open_ones[0], collect_command))
    done = store.saved_replies(ctx.directory)
    pending = [call for call in calls if call.request_id not in done]
    if not pending:
        ctx.say("nothing to submit: every request has a reply")
        return None
    requests: list[Any] = []
    for call in pending:
        check_calls([call], ctx)
        request = _anthropic_request(call, "anthropic-batch", ctx)
        store.save_request(ctx.directory, request)
        requests.append({"custom_id": call.request_id, "params": request.body})
    batch = client.messages.batches.create(requests=requests)
    submitted, _ = _batch_numbers(ctx.directory)
    record = BatchRecord(
        n=(submitted[-1] + 1) if submitted else 1,
        batch_id=batch.id,
        request_ids=tuple(call.request_id for call in pending),
        created_utc=ctx.utc(),
        git_commit=ctx.git.commit if ctx.lock_sha256 is not None else None,
        lock_sha256=ctx.lock_sha256,
        prices=prices,
    )
    try:
        store.write_once(ctx.directory / record.filename, dump(record))
    except BaseException as error:
        raise BatchError(
            f"the Batch was created ({batch.id}) but {record.filename} could not be written: {error}. "
            "Write the file by hand before collecting, or the Batch is lost to this run"
        ) from error
    ctx.say(f"submitted {record.filename}: {batch.id}, {len(pending)} requests")
    return record


def _is_answer(record: ReplyRecord, ctx: Context, *, quiet: bool = True) -> bool:
    try:
        _check_answer(record, ctx, quiet=quiet)
    except NotAnAnswer:
        return False
    return True


def _error_of(result: Any) -> tuple[str, str]:
    """(type, message) of an errored Batch result: ``result.error.error`` is the API's error object."""
    inner = result.error.error
    return str(inner.type), str(getattr(inner, "message", ""))[:MESSAGE_LIMIT]


def _batch_time(value: Any) -> str | None:
    """A Batch object's ``created_at`` or ``ended_at`` as ``2026-12-10T16:04:05Z`` (UTC, to the second).

    The SDK gives a ``datetime``; an ISO-8601 string is read too. Anything missing or unreadable is None: the
    time is a record of the Batch's turnaround, never an input to a check, so it fails to "not recorded".
    """
    if isinstance(value, str):
        try:
            value = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
    if not isinstance(value, datetime):
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    stamp: str = value.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    return stamp


def batch_collect(
    client: anthropic.Anthropic, calls: Sequence[MatchingCall], ctx: Context
) -> CollectedRecord | None:
    """Collect the open Batch once. If it has not ended, print its status and write nothing.

    When it has ended, every result is **matched by ``custom_id``, never by position**; a ``custom_id`` the
    Batch did not send, or one it sent that is absent, is a ``BatchError`` before anything is written.

    - ``succeeded``: a reply record, with the Batch's ID in provenance; the model is checked once it is saved.
    - ``expired``, or ``errored`` with any type but ``invalid_request_error``: an attempt record. At the
      fourth attempt for that ID, a "no reply" record; otherwise the next ``batch_submit`` sends it again.
    - ``errored`` with ``invalid_request_error``: an attempt record, then ``RequestRejected``.
    - ``canceled``: we never cancel, so it is a ``BatchError`` for a person to read.

    Every result is saved first, then ``batch-<n>.collected.json``, then any error is raised, so a mismatch
    or a rejection never costs the replies that were paid for.

    **A collect that was interrupted can be run again** (``AttemptRecord.batch_id``): per request, a reply
    file that already exists (the interrupted collect wrote it) is counted and not written again, and an
    attempt already saved with this Batch's ID is not written a second time, so one expiry is one attempt.
    The request is then classified as it would have been, so a fourth attempt saved before the interruption
    still gets its "no reply" record now. ``collected.json`` is written once, last, and lists every request
    in exactly one category, whichever collect wrote its files.
    """
    check_calls(calls, ctx)
    _pin_run(ctx, "anthropic-batch", calls)
    open_ones = open_batches(ctx.directory)
    if not open_ones:
        ctx.say("no open batch: nothing to collect")
        return None
    if len(open_ones) > 1:
        raise BatchError(f"more than one open batch: {open_ones}; a person must look")
    n = open_ones[0]
    batch_record = load(BatchRecord, (ctx.directory / f"batch-{n}.json").read_bytes())
    batch = client.messages.batches.retrieve(batch_record.batch_id)
    if batch.processing_status != "ended":
        counts = batch.request_counts
        ctx.say(
            f"batch {n} ({batch_record.batch_id}) is {batch.processing_status}: processing "
            f"{counts.processing}, succeeded {counts.succeeded}, errored {counts.errored}, "
            f"expired {counts.expired}, canceled {counts.canceled}. Nothing written."
        )
        return None

    results: dict[str, Any] = {}
    for item in client.messages.batches.results(batch_record.batch_id):
        if item.custom_id in results:
            raise BatchError(f"batch {n}: custom_id {item.custom_id!r} came back twice")
        results[item.custom_id] = item.result
    sent = set(batch_record.request_ids)
    unknown, absent = sorted(set(results) - sent), sorted(sent - set(results))
    if unknown or absent:
        raise BatchError(
            f"batch {n}: results do not match what was sent. Not sent but returned: {unknown}. "
            f"Sent but absent: {absent}. Nothing was written."
        )
    by_id = {call.request_id: call for call in calls}
    if missing := sorted(sent - set(by_id)):
        raise BatchError(f"batch {n}: these requests are not among this run's calls: {missing}")

    succeeded: list[str] = []
    resubmit: list[str] = []
    no_reply: list[str] = []
    rejected: list[str] = []
    canceled: list[str] = []
    problem: ReplyRecord | None = None  # the first saved reply that is not an answer
    rejection: str | None = None
    already_replied = store.saved_replies(ctx.directory)
    for request_id in sorted(sent):
        call, result = by_id[request_id], results[request_id]
        request = _anthropic_request(call, "anthropic-batch", ctx)
        store.save_request(ctx.directory, request)  # identical to what was sent, or RequestChanged
        # An interrupted collect of this Batch already wrote this reply: count it, write nothing.
        if request_id in already_replied:
            earlier = store.read_reply(ctx.directory, request_id)
            if earlier.outcome == "no reply":
                no_reply.append(request_id)
            else:
                succeeded.append(request_id)
                if problem is None and not _is_answer(earlier, ctx):
                    problem = earlier
            continue
        saved = store.attempts(ctx.directory, request_id)
        failed = len(saved)
        part = _anthropic_part(ctx, header=None, batch_id=batch_record.batch_id)
        if result.type == "succeeded":
            message = result.message
            record = ReplyRecord(
                request_id=request_id,
                outcome="reply",
                reply=message.model_dump(mode="json"),
                provenance=_provenance(
                    ctx,
                    call,
                    request,
                    answering_model=message.model,
                    started_utc=batch_record.created_utc,
                    seconds=None,
                    attempts=failed + 1,
                    anthropic_part=part,
                ),
            )
            store.save_reply(ctx.directory, record)
            succeeded.append(request_id)
            if not _is_answer(record, ctx, quiet=False) and problem is None:
                problem = record
        elif result.type in ("expired", "errored"):
            if result.type == "errored":
                kind, text = _error_of(result)
            else:
                kind, text = "expired", "the Batch request expired before it was processed"
            # If an interrupted collect already wrote this Batch's attempt, it counts once, as it stands.
            if not any(a.batch_id == batch_record.batch_id for a in saved):
                failed += 1
                store.save_attempt(
                    ctx.directory,
                    AttemptRecord(
                        request_id=request_id,
                        n=failed,
                        utc=ctx.utc(),
                        error_type=kind,
                        message=text,
                        status_code=None,
                        batch_id=batch_record.batch_id,
                    ),
                )
            if kind == "invalid_request_error":
                rejected.append(request_id)
                rejection = rejection or f"{request_id}: {text[:300]}"
            elif failed >= MAX_ATTEMPTS:
                _no_reply(
                    ctx,
                    call,
                    request,
                    attempts=failed,
                    started_utc=batch_record.created_utc,
                    seconds=None,
                    anthropic_part=part,
                )
                no_reply.append(request_id)
            else:
                resubmit.append(request_id)
        else:  # "canceled", or a type this SDK does not know: never ours to guess at
            canceled.append(request_id)

    collected = CollectedRecord(
        n=n,
        batch_id=batch_record.batch_id,
        collected_utc=ctx.utc(),
        batch_created_utc=_batch_time(getattr(batch, "created_at", None)),
        batch_ended_utc=_batch_time(getattr(batch, "ended_at", None)),
        succeeded=tuple(succeeded),
        resubmit=tuple(resubmit),
        no_reply=tuple(no_reply),
        rejected=tuple(rejected),
        canceled=tuple(canceled),
    )
    store.write_once(ctx.directory / collected.filename, dump(collected))
    ctx.say(
        f"collected batch {n}: {len(succeeded)} replies, {len(resubmit)} to resubmit, "
        f"{len(no_reply)} no reply, {len(rejected)} rejected, {len(canceled)} canceled"
    )
    if rejection:
        raise RequestRejected(
            f"batch {n}: the API called a request invalid (invalid_request_error): {rejection}. "
            "This is our request, not the arm's failure"
        )
    if canceled:
        raise BatchError(f"batch {n}: we never cancel, but these results were canceled: {canceled}")
    if problem is not None:
        check_reply(problem)  # raises: the first saved reply that is not an answer
    return collected


# --- Ollama ------------------------------------------------------------------


@dataclass(frozen=True)
class HttpReply:
    status: int
    body: bytes


class HttpFailure(Exception):
    """No HTTP response at all: connection refused, a timeout, a reset."""


# (method, url, JSON body or None, timeout in seconds) -> the reply. Tests pass a fake.
Http = Callable[[str, str, dict[str, Any] | None, float], HttpReply]


def urllib_http(method: str, url: str, body: dict[str, Any] | None, timeout: float) -> HttpReply:
    """The real HTTP call, standard library only. An HTTP error status is a reply, not an exception."""
    data = json.dumps(body, ensure_ascii=False).encode("utf-8") if body is not None else None
    headers = {"Content-Type": "application/json"} if data is not None else {}
    request = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return HttpReply(response.status, response.read())
    except urllib.error.HTTPError as error:
        return HttpReply(error.code, error.read())
    except (urllib.error.URLError, OSError) as error:  # TimeoutError is an OSError
        raise HttpFailure(str(error)) from error


@dataclass(frozen=True)
class OllamaIdentity:
    """What identifies the local model: the server's version, the model's digest and its quantization."""

    version: str
    model_digest: str
    quantization: str


def _json(reply: HttpReply, what: str) -> Any:
    if reply.status != 200:
        raise RunStopped(
            f"Ollama's {what} answered HTTP {reply.status}. Restart Ollama and run again"
        )
    try:
        return json.loads(reply.body)
    except ValueError as error:
        raise RunStopped(
            f"Ollama's {what} did not answer JSON. Restart Ollama and run again"
        ) from error


def is_model(entry: Mapping[str, Any], model: str) -> bool:
    """Whether a ``/api/tags`` or ``/api/ps`` entry is ``model``. A name with no tag means ``:latest``, and
    both endpoints list the tag (changed 2026-12-13: ``eval-v1.toml`` names the model without it)."""
    wanted = model if ":" in model else f"{model}:latest"
    return any(entry.get(key) in (model, wanted) for key in ("name", "model"))


def read_identity(http: Http, host: str, model: str) -> OllamaIdentity:
    """The version from ``/api/version``; the digest and quantization from ``/api/tags``' entry for ``model``.

    ``/api/tags`` carries both the digest and ``details.quantization_level`` (checked live on Ollama 0.40.17,
    2026-12-07), so one endpoint reads both. ``RunStopped`` if the server cannot be read or lacks the model.
    """
    try:
        version = _json(http("GET", f"{host}/api/version", None, 30.0), "/api/version")
        tags = _json(http("GET", f"{host}/api/tags", None, 30.0), "/api/tags")
    except HttpFailure as error:
        raise RunStopped(
            f"Ollama is not answering ({error}). Restart Ollama and run again"
        ) from error
    try:
        entry = next(m for m in tags["models"] if is_model(m, model))
        return OllamaIdentity(
            version=str(version["version"]),
            model_digest=str(entry["digest"]),
            quantization=str(entry["details"]["quantization_level"]),
        )
    except (StopIteration, KeyError, TypeError) as error:
        raise RunStopped(
            f"Ollama's /api/tags does not show {model!r} with a digest and a quantization: {error!r}"
        ) from error


def _saved_identities(directory: Path) -> set[OllamaIdentity]:
    found: set[OllamaIdentity] = set()
    for request_id in store.saved_replies(directory):
        part = store.read_reply(directory, request_id).provenance.ollama
        if part is not None:
            found.add(OllamaIdentity(part.version, part.model_digest, part.quantization))
    return found


@dataclass(frozen=True)
class MemoryReading:
    """The model's entry in ``GET /api/ps``: its size, and how much of it is in the GPU's memory.

    ``problem`` is set when the read failed or the model is not listed; both sizes are then ``None``. A failed
    read never stops a run (it is a measurement, not an answer), so the caller records the ``None`` and says
    so once.
    """

    size_bytes: int | None
    size_vram_bytes: int | None
    problem: str | None


def _whole_count(value: Any) -> int | None:
    return value if isinstance(value, int) and not isinstance(value, bool) and value >= 0 else None


def read_memory(http: Http, host: str, model: str) -> MemoryReading:
    """The model's ``size`` and ``size_vram`` from ``/api/ps`` (matched by ``name`` or ``model``, as
    ``read_identity`` does). Never raises: any failure is a reading with a ``problem`` and no sizes.

    Called right after an answered call, while Ollama still has the model loaded (D3's bake-off measures how
    much of the model fits on the card; IMPLEMENTATION doc §2.4, §9).
    """
    try:
        reply = http("GET", f"{host}/api/ps", None, PS_TIMEOUT_SECONDS)
    except HttpFailure as error:
        return MemoryReading(None, None, f"/api/ps did not answer ({error})")
    if reply.status != 200:
        return MemoryReading(None, None, f"/api/ps answered HTTP {reply.status}")
    try:
        models = json.loads(reply.body)["models"]
        entry = next((m for m in models if is_model(m, model)), None)
        if entry is None:
            return MemoryReading(None, None, f"/api/ps does not list {model!r}")
        size, vram = _whole_count(entry.get("size")), _whole_count(entry.get("size_vram"))
    except (ValueError, KeyError, TypeError, AttributeError) as error:
        return MemoryReading(None, None, f"/api/ps could not be read ({type(error).__name__})")
    if size is None or vram is None:
        return MemoryReading(
            None, None, f"/api/ps lists {model!r} without usable size and size_vram"
        )
    return MemoryReading(size, vram, None)


def _compare_identity(expected: OllamaIdentity, found: OllamaIdentity, when: str) -> None:
    if found != expected:
        raise OllamaChanged(
            f"Ollama changed {when}: was {expected}, now {found}. The run stops; a run is one "
            "version of one model"
        )


def _ollama_part(
    ctx: Context,
    identity: OllamaIdentity,
    body: dict[str, Any],
    load_duration: int | None,
    memory: MemoryReading | None = None,
) -> OllamaProvenance:
    """Every option from the body actually sent, so the record carries what the model was given (D3)."""
    options = body["options"]
    return OllamaProvenance(
        version=identity.version,
        model_digest=identity.model_digest,
        quantization=identity.quantization,
        host=ctx.settings.ollama.host,
        num_ctx=options["num_ctx"],
        num_predict=options["num_predict"],
        temperature=options["temperature"],
        seed=options["seed"],
        load_duration_ns=load_duration,
        top_k=options["top_k"],
        top_p=options["top_p"],
        presence_penalty=options["presence_penalty"],
        think=body["think"],
        size_bytes=memory.size_bytes if memory else None,
        size_vram_bytes=memory.size_vram_bytes if memory else None,
    )


def _ollama_call(
    http: Http,
    call: MatchingCall,
    identity: OllamaIdentity,
    ctx: Context,
    note_memory_problem: Callable[[str], None] = lambda _problem: None,
) -> Literal["reply", "no reply"]:
    s = ctx.settings.ollama
    body = ollama_body(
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
    request = _request_record(call, "ollama", body)
    store.save_request(ctx.directory, request)
    failed = store.attempt_count(ctx.directory, call.request_id)
    if failed >= MAX_ATTEMPTS:  # a restart found the attempts used up
        _no_reply(
            ctx,
            call,
            request,
            attempts=failed,
            started_utc=ctx.utc(),
            seconds=None,
            ollama_part=_ollama_part(ctx, identity, body, None),
        )
        return "no reply"

    started, t0 = ctx.utc(), ctx.clock()

    def fail(error: BaseException, status: int | None) -> NoReturn:
        n = failed + 1
        store.save_attempt(ctx.directory, _attempt_record(ctx, call.request_id, n, error, status))
        note = ""
        if n >= MAX_ATTEMPTS:
            _no_reply(
                ctx,
                call,
                request,
                attempts=n,
                started_utc=started,
                seconds=ctx.clock() - t0,
                ollama_part=_ollama_part(ctx, identity, body, None),
            )
            note = f" ({MAX_ATTEMPTS} failed attempts: recorded as 'no reply')"
        raise RunStopped(
            f"{call.request_id}: {type(error).__name__}: {str(error)[:300]}{note}. "
            "Restart Ollama and run again; no retry is made in-process"
        ) from error

    try:
        reply = http("POST", f"{s.host}/api/chat", body, OLLAMA_TIMEOUT_SECONDS)
    except HttpFailure as error:
        fail(error, None)
    if reply.status >= 500:
        fail(HttpFailure(f"HTTP {reply.status}: {reply.body[:300]!r}"), reply.status)
    if reply.status >= 400:
        # This IS the check for an over-long prompt (his rule, 2026-12-07; the evidence file's last
        # section): the body carries `truncate: false`, and Ollama 0.40.17 answers a prompt longer than its
        # window with a 400 and no reply (measured, (a2)). It stops the run here and is never scored as the
        # arm's answer.
        refusal = HttpFailure(f"HTTP {reply.status}: {reply.body[:300]!r}")
        store.save_attempt(
            ctx.directory, _attempt_record(ctx, call.request_id, failed + 1, refusal, reply.status)
        )
        raise RequestRejected(
            f"{call.request_id}: Ollama refused the request (HTTP {reply.status}): "
            f"{reply.body[:300]!r}. This is our request, not the arm's failure; no reply record was written"
        )
    try:
        parsed = json.loads(reply.body)
    except ValueError as error:
        fail(error, reply.status)
    if not isinstance(parsed, dict) or ("error" in parsed and "message" not in parsed):
        fail(HttpFailure(f"not a chat reply: {reply.body[:300]!r}"), reply.status)

    # `/api/ps` is read now, while the model is still loaded and before the reply record is written (records
    # are write-once, so the two sizes must be in it). It cannot lose or change the reply: a failed read is a
    # None, said once, and the run goes on.
    memory = read_memory(http, s.host, s.model)
    if memory.problem is not None:
        note_memory_problem(memory.problem)
    model = parsed.get("model")
    load_duration = parsed.get("load_duration")
    record = ReplyRecord(
        request_id=call.request_id,
        outcome="reply",
        reply=parsed,
        provenance=_provenance(
            ctx,
            call,
            request,
            answering_model=model if isinstance(model, str) else None,
            started_utc=started,
            seconds=ctx.clock() - t0,
            attempts=failed + 1,
            ollama_part=_ollama_part(
                ctx,
                identity,
                body,
                load_duration if isinstance(load_duration, int) else None,
                memory,
            ),
        ),
    )
    store.save_reply(ctx.directory, record)  # raw first, always
    _check_answer(record, ctx)  # the model, then the window, from the record's own num_ctx
    return "reply"


def run_ollama(http: Http, calls: Sequence[MatchingCall], ctx: Context) -> Summary:
    """The local model through Ollama's ``/api/chat``, one call at a time, no retry in-process (§6).

    **Identity** is read before the first call and after every call, and any change raises ``OllamaChanged``
    (the reply already received is saved first). It is compared with the run's saved reply records if there
    are any (a resumed run), otherwise with the first reading.

    **After each answered call** (D3, 2026-12-09) ``GET /api/ps`` is read and the model's ``size`` and
    ``size_vram`` go into the reply's provenance; a failed read never stops the run (the two fields are
    ``None`` and the command says so once).

    **The truncation check** (his rule, 2026-12-07; the evidence file's last section) has two parts. *A
    prompt longer than the window*: the body asks for ``truncate: false``, and Ollama 0.40.17 answers an
    over-long prompt with a 400, which is an attempt record and ``RequestRejected``, with no reply record, so
    it is never scored. *A reply that fills the window* (``prompt_eval_count + eval_count >= num_ctx``, or
    either count missing): ``records.check_reply`` runs right after the reply is saved and raises
    ``WindowFilled`` or ``WindowUnknown``, stopping the run.

    **A resumed run re-checks its saved replies** (step 6b, 2026-12-07): the same ``check_reply``, read from
    each record's own ``num_ctx``, runs on every saved reply before any identity read or send, so a
    window-filled reply (or a model mismatch) that stopped the run the first time stops it again, with the
    same exception. Such a run cannot be resumed: start a new run ID. And ``run.json`` pins the run to one
    setup (``_pin_run``), so a resume with a changed ``num_ctx``, ``num_predict``, ``seed``, model or host is
    refused (``RunSetupChanged``) rather than mixed into the same folder.
    """
    check_calls(calls, ctx)
    _pin_run(ctx, "ollama", calls)
    _recheck_saved(ctx)
    s = ctx.settings.ollama
    identity = read_identity(http, s.host, s.model)
    saved = _saved_identities(ctx.directory)
    if len(saved) > 1:
        raise OllamaChanged(
            f"this run's saved replies already disagree on Ollama's identity: {saved}"
        )
    if saved:
        _compare_identity(next(iter(saved)), identity, "since this run's saved replies")
    done = store.saved_replies(ctx.directory)
    sent = skipped = no_reply = 0
    problems: list[str] = []

    def note_memory_problem(problem: str) -> None:
        problems.append(problem)
        if len(problems) == 1:  # once per command, not once per call
            ctx.say(
                f"note: {problem}; the model's size in memory is recorded as None for any call "
                "whose /api/ps read fails (the run goes on)"
            )

    for call in calls:
        if call.request_id in done:
            skipped += 1
            continue
        check_calls([call], ctx)  # the second guard, just before sending
        outcome = _ollama_call(http, call, identity, ctx, note_memory_problem)
        sent += 1
        no_reply += outcome == "no reply"
        _compare_identity(identity, read_identity(http, s.host, s.model), "during the run")
    return Summary(sent, skipped, no_reply)


# --- Ollama, several calls at once (Phase 4 Part 1) ---------------------------

# The only hosts a local run may name: the teacher's pod is reached through `ssh -L`, never a public port
# (Phase 4 Part 1 IMPLEMENTATION doc §7.3), so a mistyped public URL cannot send a patient note in the clear.
LOOPBACK_HOSTS = ("localhost", "127.0.0.1", "::1")


def require_loopback(host: str) -> None:
    """Refuse an Ollama host whose hostname is not loopback, before any request is built."""
    try:
        name = urllib.parse.urlsplit(host).hostname
    except ValueError:
        name = None
    if name not in LOOPBACK_HOSTS:
        raise Refused(
            f"the Ollama host {host!r} is not this machine ({', '.join(LOOPBACK_HOSTS)}): a remote "
            "Ollama is reached through an SSH tunnel, never directly. Nothing was sent"
        )


def _next_invocation(directory: Path) -> int:
    numbers = [
        int(match[1])
        for path in directory.glob("invocation-*.json")
        if (match := re.fullmatch(r"invocation-(\d+)\.json", path.name))
    ]
    return max(numbers, default=0) + 1


def run_ollama_parallel(
    http: Http, calls: Sequence[MatchingCall], ctx: Context, workers: int
) -> Summary:
    """``run_ollama`` with ``workers`` calls at once (Phase 4 Part 1 IMPLEMENTATION doc §7.2).

    The same checks, pin (the worker count joins it), re-check of saved replies and identity read before
    the first call; each call is the same ``_ollama_call``. **The first stop or error stops new
    submissions**; calls in flight finish and are saved, and that first error is raised after the pool
    drains. The identity is read again after the pool and compared as ``run_ollama`` compares it. Every
    invocation that reaches the pool writes ``invocation-<n>.json`` with its wall clock, however it ends.
    """
    if workers < 1:
        raise ValueError(f"the parallel count must be at least 1, not {workers}")
    s = ctx.settings.ollama
    require_loopback(s.host)
    check_calls(calls, ctx)
    store.pin_run(ctx.directory, _run_record(ctx, "ollama", calls, parallel=workers))
    _recheck_saved(ctx)
    identity = read_identity(http, s.host, s.model)
    saved = _saved_identities(ctx.directory)
    if len(saved) > 1:
        raise OllamaChanged(
            f"this run's saved replies already disagree on Ollama's identity: {saved}"
        )
    if saved:
        _compare_identity(next(iter(saved)), identity, "since this run's saved replies")
    done = store.saved_replies(ctx.directory)
    pending = [call for call in calls if call.request_id not in done]
    skipped = len(calls) - len(pending)

    stop = threading.Event()
    say_once = threading.Lock()
    problems: list[str] = []

    def note_memory_problem(problem: str) -> None:
        with say_once:
            problems.append(problem)
            if len(problems) == 1:  # once per command, not once per call
                ctx.say(
                    f"note: {problem}; the model's size in memory is recorded as None for any call "
                    "whose /api/ps read fails (the run goes on)"
                )

    def one(call: MatchingCall) -> Literal["reply", "no reply"]:
        try:
            check_calls([call], ctx)  # the second guard, just before sending
            return _ollama_call(http, call, identity, ctx, note_memory_problem)
        except BaseException:
            stop.set()
            raise

    sent = no_reply = 0
    first_error: BaseException | None = None
    ended_by: str | None = None
    started, t0 = ctx.utc(), ctx.clock()
    try:
        queue = iter(pending)
        with ThreadPoolExecutor(max_workers=workers) as pool:
            running: list[Future[Literal["reply", "no reply"]]] = []

            def fill() -> None:
                while len(running) < workers and not stop.is_set():
                    call = next(queue, None)
                    if call is None:
                        return
                    running.append(pool.submit(one, call))

            try:
                fill()
                while running:
                    finished, _ = wait(running, return_when=FIRST_COMPLETED)
                    for future in [f for f in running if f in finished]:
                        running.remove(future)
                        error = future.exception()
                        if error is None:
                            sent += 1
                            no_reply += future.result() == "no reply"
                        elif first_error is None:
                            first_error = error
                    fill()
            except BaseException:
                stop.set()  # Ctrl-C: nothing new is sent; the pool waits for what is in flight
                raise
        if first_error is not None:
            ctx.say(
                f"stopped: {sent} of {len(pending)} calls finished and were saved; no new call was "
                "sent after the first error"
            )
            raise first_error
        _compare_identity(identity, read_identity(http, s.host, s.model), "during the run")
    except BaseException as error:
        ended_by = type(error).__name__
        raise
    finally:
        record = InvocationRecord(
            n=_next_invocation(ctx.directory),
            parallel=workers,
            started_utc=started,
            ended_utc=ctx.utc(),
            seconds=ctx.clock() - t0,
            sent=sent,
            skipped=skipped,
            no_reply=no_reply,
            ended_by=ended_by,
        )
        store.write_once(ctx.directory / record.filename, dump(record))
    return Summary(sent, skipped, no_reply)
