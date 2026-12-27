"""The outside review: one paid call to another vendor's model through OpenRouter (Phase 2.5 IMPLEMENTATION
doc §8).

``python -m nightingale_coxcomb.review --brief PATH --input PATH ... --model ID --reasoning-tokens N
--answer-tokens N --cap DOLLARS --line L --out-dir DIR``, **run by him in his own terminal**: the key is
typed, held in memory for the one command, and never printed or written. Phase 7 uses it unchanged with its
own brief, inputs and cap, so nothing here is one phase's.

**The order, each step before the next** (§8.2): refuse a key in the environment, or an ``--out-dir`` that
already holds a reply; the model's live price from the public list; the files read and the **worst case** of
the test call and the review together printed and checked against ``--cap``, the ledger line's room and the
$30 limit; the typed ``yes``; the key; **the test call**, the same settings scaled down, without whose good
answer the review is not sent; the review.

**Every reply is saved raw, write-once, before anything reads it** (it was billed). Each billed call is
charged to the ledger from the cost OpenRouter reports, rounded up to the cent. **An empty or cut-off
answer is a failure** (non-zero exit), charged, and never written out as ``review.md``.

*Added 2026-12-23 (Phase 5 Part B, step 7):* ``python -m nightingale_coxcomb.review chunks``, with the same
arguments, sends **each input as a review of its own**, one after another, for one ``yes``, one typed key and
one test call. ``--cap`` is a wall for the whole command: a chunk is sent only if its worst case fits what the
cap has left, and no ``yes`` raises it. Each chunk has its own folder under ``--out-dir``. The first failure
stops the command; run again, it skips the chunks that finished and tries a failed one in a new folder. **One
refusal is waited out instead:** HTTP 402 with no usage and the reason ``in_flight_budget_exhausted``, which
is OpenRouter holding credit for calls just made (it stopped the 2026-12-23 tie-break twice).

``python -m nightingale_coxcomb.review outline`` prints each ``instrument/`` module's first docstring
paragraph, for the review's inputs (§8.3). It reads no data file and sends nothing.

Standard library only. Read live on 2026-12-13 (OpenRouter's docs): ``usage`` is always returned;
``usage.cost`` is the charge in dollars; reasoning tokens are in
``usage.completion_tokens_details.reasoning_tokens`` and count against ``max_tokens``;
``reasoning.exclude`` leaves the reasoning text out of the reply, and the tokens are still billed.

*Changed 2026-12-13 ~10:40 AM, after the first Phase 2.5 review came back empty ($0.22: Gemini 4 Carbon
spent all 6,500 tokens reasoning although ``reasoning.max_tokens`` was 3,000).* Read live then: **Gemini
4 has no reasoning budget** (OpenRouter's Gemini 4 migration guide: "``reasoning.max_tokens`` does not
set a thinking budget ... Use ``reasoning.effort``"), and the public model list says which models take
one (``reasoning.supports_max_tokens``). So:
- ``--reasoning-tokens`` is the room kept for reasoning inside ``max_tokens``. It is **sent as a cap
  only to a model the live list says takes one**; for any other model the command is refused unless
  ``--reasoning-effort`` is given, and then the effort is sent and nothing caps the reasoning. The test
  call's check on its reasoning cap is made only where a cap was sent.
- **A length stop is resumed, not lost.** Gemini 4 returns a continuation token (``reasoning_details``
  entry ``gemini-continuation``) when it stops at ``max_tokens``; the same request, with the stopped
  turn appended and ``max_tokens`` raised to the output so far plus the step's room, continues it. Each
  step is saved raw and charged like the first (``review-2.raw.json``, ...), the visible text of every
  step is joined, and **before each step its worst case is checked against what ``--cap`` has left**.
  *Corrected 2026-12-13 ~11:45 AM from the real steps:* the worst case counts the input re-sent with all
  output so far (a continuation bills it again) and the step's room as new output (``max_tokens`` is
  cumulative: step 2 stopped at exactly its room).
- ``python -m nightingale_coxcomb.review resume --out-dir DIR --cap DOLLARS --line L`` continues a
  stopped review in ``DIR`` from its saved request and reply, with no test call (the request is the one
  already sent).
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import UTC, date, datetime
from decimal import ROUND_CEILING, Decimal, InvalidOperation
from getpass import getpass as _hidden_input
from pathlib import Path
from typing import Any

from nightingale_coxcomb import ledger

MODELS_URL = "https://openrouter.ai/api/v1/models"
CHAT_URL = "https://openrouter.ai/api/v1/chat/completions"
KEY_VARIABLE = "OPENROUTER_API_KEY"
PROVIDER = "openrouter"
CHARGE_SOURCE = "review.py, billed usage"
TEST_QUESTION = (
    "This is a test of the request settings before a longer request. "
    "Reply with one short sentence giving the sum of 17 and 25."
)
TEST_MESSAGES: list[dict[str, Any]] = [{"role": "user", "content": TEST_QUESTION}]
TEST_REASONING_TOKENS = 1024
TEST_ANSWER_TOKENS = 256
TIMEOUT_SECONDS = 900.0
CONTINUATION_ID = "gemini-continuation"
MAX_STEPS = 4  # the review call and at most three continuations, each still under --cap
HELD_REASON = "in_flight_budget_exhausted"
HELD_WAIT_SECONDS = 150.0  # its Retry-After said 120 on 2026-12-23
MAX_HELD_WAITS = 4  # for one chunk
CENT = Decimal("0.01")
# The ledger lines a charge can name: CAPS' keys, with the pooled "3+4" named by its two lines.
LINES = tuple(sorted({k for k in ledger.CAPS if "+" not in k} | set(ledger.POOLS), key=int))
INSTRUMENT = Path(__file__).resolve().parent / "instrument"

EXIT_OK = 0
EXIT_FAILED = 1
EXIT_INTERRUPTED = 130


class ReviewRefused(Exception):
    """A check refused. Nothing was sent by the refused step."""


class ReviewFailed(Exception):
    """Something was sent and the result cannot be used. A person reads the message."""


class HeldBack(ReviewFailed):
    """OpenRouter refused before the model saw anything, for credit still held by calls just made. Free."""


class TransportError(Exception):
    """No HTTP response at all: connection refused, a timeout, a reset."""


@dataclass(frozen=True)
class Response:
    status: int
    body: bytes


# (method, url, headers, body or None, timeout in seconds) -> the response. Tests pass a fake.
Transport = Callable[[str, str, Mapping[str, str], bytes | None, float], Response]


def urllib_transport(
    method: str, url: str, headers: Mapping[str, str], body: bytes | None, timeout: float
) -> Response:
    """The real HTTP call. An HTTP error status is a response, not an exception."""
    request = urllib.request.Request(url, data=body, method=method, headers=dict(headers))
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return Response(response.status, response.read())
    except urllib.error.HTTPError as error:
        return Response(error.code, error.read())
    except (urllib.error.URLError, OSError) as error:  # TimeoutError is an OSError
        raise TransportError(str(error)) from error


def _utc_now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


@dataclass
class Tools:
    """Everything outside the process, which a test replaces."""

    transport: Transport = urllib_transport
    getpass: Callable[[str], str] = _hidden_input
    ask: Callable[[str], str] = input
    say: Callable[[str], None] = print
    environ: Mapping[str, str] = field(default_factory=lambda: os.environ)
    today: Callable[[], date] = date.today
    utc: Callable[[], str] = _utc_now
    sleep: Callable[[float], None] = time.sleep
    ledger_path: Path = ledger.LEDGER


@dataclass(frozen=True)
class Request:
    """What the command line asked for."""

    brief: Path
    inputs: tuple[Path, ...]
    model: str
    reasoning_tokens: int
    answer_tokens: int
    cap: Decimal
    line: str
    out_dir: Path
    test_reasoning_tokens: int = TEST_REASONING_TOKENS
    test_answer_tokens: int = TEST_ANSWER_TOKENS
    reasoning_effort: str | None = (
        None  # sent instead of a cap, for a model that takes no reasoning budget
    )
    max_steps: int = MAX_STEPS


@dataclass(frozen=True)
class Price:
    """Dollars a token, and a fee a request; and what the live list says the model's reasoning accepts."""

    prompt: Decimal
    completion: Decimal
    request: Decimal
    reasoning_budget: bool = False  # ``reasoning.supports_max_tokens`` is true
    efforts: tuple[str, ...] | None = None  # ``reasoning.supported_efforts``, when listed


# --- the price -------------------------------------------------------------------------------------


def _money(value: Any) -> Decimal | None:
    """A non-negative, finite ``Decimal`` from a string or a number; None for anything else."""
    if isinstance(value, bool) or not isinstance(value, str | int | Decimal):
        return None
    try:
        amount = Decimal(value)
    except InvalidOperation:
        return None
    return amount if amount.is_finite() and amount >= 0 else None


def _required_price(pricing: Mapping[str, Any], key: str, model: str) -> Decimal:
    amount = _money(pricing.get(key))
    if amount is None:
        raise ReviewRefused(
            f"{model}'s price for {key!r} is missing or not a number: {pricing.get(key)!r}"
        )
    return amount


def read_price(tools: Tools, model: str) -> Price:
    """The model's live price from the public list (no key). Output is priced at the dearer of ``completion``
    and ``internal_reasoning``, when the second is listed."""
    try:
        response = tools.transport("GET", MODELS_URL, {}, None, 60.0)
    except TransportError as error:
        raise ReviewRefused(f"the model list cannot be read: {error}") from error
    if response.status != 200:
        raise ReviewRefused(f"the model list answered HTTP {response.status}")
    try:
        entries = json.loads(response.body, parse_float=Decimal)["data"]
        entry = next((m for m in entries if m.get("id") == model), None)
    except (ValueError, KeyError, TypeError, AttributeError) as error:
        raise ReviewRefused(f"the model list cannot be parsed: {error!r}") from error
    if entry is None:
        raise ReviewRefused(f"the model list has no model {model!r}")
    pricing = entry.get("pricing")
    if not isinstance(pricing, dict):
        raise ReviewRefused(f"{model} has no price in the model list")
    completion = _required_price(pricing, "completion", model)
    if "internal_reasoning" in pricing:
        completion = max(completion, _required_price(pricing, "internal_reasoning", model))
    fee = _required_price(pricing, "request", model) if "request" in pricing else Decimal(0)
    reasoning = entry.get("reasoning")
    reasoning = reasoning if isinstance(reasoning, dict) else {}
    efforts = reasoning.get("supported_efforts")
    return Price(
        _required_price(pricing, "prompt", model),
        completion,
        fee,
        reasoning_budget=reasoning.get("supports_max_tokens") is True,
        efforts=tuple(e for e in efforts if isinstance(e, str))
        if isinstance(efforts, list)
        else None,
    )


def check_reasoning_mode(request: Request, price: Price) -> None:
    """Refuse a reasoning setting the live list says the model does not take (the 2026-12-13 failure)."""
    effort = request.reasoning_effort
    if effort is None and not price.reasoning_budget:
        raise ReviewRefused(
            f"{request.model} takes no reasoning budget (the live model list does not mark "
            "reasoning.supports_max_tokens), so --reasoning-tokens would cap nothing and the reasoning could use "
            "the whole of max_tokens. Pass --reasoning-effort"
            + (f" (one of {', '.join(price.efforts)})" if price.efforts else "")
        )
    if effort is not None and price.efforts is not None and effort not in price.efforts:
        raise ReviewRefused(
            f"{request.model} takes reasoning effort {', '.join(price.efforts)}, not {effort!r}"
        )


def estimate_tokens(text: str) -> int:
    """2.5 characters a token, rounded up: pessimistic, since there is no free count for these models."""
    return (len(text) * 2 + 4) // 5


def worst_case(price: Price, messages: Sequence[Mapping[str, str]], output_tokens: int) -> Decimal:
    tokens_in = sum(estimate_tokens(message["content"]) for message in messages)
    return tokens_in * price.prompt + output_tokens * price.completion + price.request


def _dollars(amount: Decimal) -> str:
    return f"${amount:.4f}"


# --- the files ------------------------------------------------------------------------------------


def _read_text(path: Path) -> tuple[str, str]:
    """(text, SHA-256 of its bytes), from one read, so what is hashed is what is sent."""
    try:
        body = path.read_bytes()
        text = body.decode("utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise ReviewRefused(f"cannot read {path}: {error}") from error
    if not text.strip():
        raise ReviewRefused(f"{path} is empty")
    return text, hashlib.sha256(body).hexdigest()


def _save(path: Path, data: bytes) -> None:
    """Create ``path`` durably, then make it read-only. Never overwrites."""
    with path.open("xb") as handle:
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())
    path.chmod(0o444)


def _outputs(out_dir: Path) -> list[Path]:
    """Every file a review writes that is already in ``out_dir``."""
    if not out_dir.is_dir():
        return []
    patterns = ("test-call.*", "review.*", "review-*")
    return sorted({path for pattern in patterns for path in out_dir.glob(pattern)})


def _step_stem(number: int) -> str:
    return "review" if number == 1 else f"review-{number}"


# --- the charge -----------------------------------------------------------------------------------


def _round_up(amount: Decimal) -> Decimal:
    return amount.quantize(CENT, rounding=ROUND_CEILING)


def _count(value: Any) -> int | None:
    return value if type(value) is int and value >= 0 else None


def _charge_amount(usage: Mapping[str, Any], price: Price) -> tuple[Decimal, str] | None:
    """(the amount rounded up to the cent, how it was found), or None if the usage cannot be priced."""
    cost = _money(usage.get("cost"))
    if cost is not None:
        return _round_up(cost), "usage.cost"
    prompt, completion = _count(usage.get("prompt_tokens")), _count(usage.get("completion_tokens"))
    if prompt is None or completion is None:
        return None
    amount = prompt * price.prompt + completion * price.completion + price.request
    return _round_up(amount), "no cost reported: tokens at the live price"


def _charge(
    tools: Tools, request: Request, label: str, usage: Mapping[str, Any], price: Price
) -> Decimal:
    priced = _charge_amount(usage, price)
    if priced is None:
        raise ReviewFailed(
            f"A PERSON MUST LOOK: THE CHARGE IS NOT IN THE LEDGER. The {label} call's usage has no cost "
            "and no token counts. Read what it cost on OpenRouter's activity page and add the row by hand"
        )
    amount, how = priced
    note = (
        f"{label} call, {request.model}; {usage.get('prompt_tokens')} in, "
        f"{usage.get('completion_tokens')} out tokens; {how}; {request.out_dir.as_posix()}"
    )
    day = tools.today()
    try:
        ledger.append_charge(
            tools.ledger_path,
            day=day,
            provider=PROVIDER,
            line=request.line,
            amount=amount,
            source=CHARGE_SOURCE,
            note=note,
        )
    except (ledger.LedgerError, OSError) as error:
        row = ledger.format_row(
            (
                day.isoformat(),
                "charge",
                PROVIDER,
                request.line,
                f"{amount:.2f}",
                CHARGE_SOURCE,
                note,
            )
        ).rstrip("\n")
        raise ReviewFailed(
            f"A PERSON MUST LOOK: THE CHARGE IS NOT IN THE LEDGER. The {label} call was billed ${amount}, "
            f"and it could not be added to {tools.ledger_path}: {error}. Add this row by hand, at the end:\n{row}"
        ) from error
    tools.say(f"ledger: charged ${amount} to line {request.line} for the {label} call")
    return amount


# --- one call -------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Answer:
    text: str
    finish_reason: str | None
    reasoning_tokens: int | None
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    continuation: dict[str, Any] | None = (
        None  # the ``gemini-continuation`` detail of a length stop
    )
    charged: Decimal = Decimal(0)
    raw: Path | None = None


def _body(
    request: Request, messages: list[dict[str, Any]], reasoning: int, answer: int
) -> dict[str, Any]:
    """``max_tokens`` is the reasoning room plus the answer's. The reasoning is capped only where the model
    takes a cap; otherwise the effort is sent (``check_reasoning_mode`` has refused anything else)."""
    setting: dict[str, Any] = (
        {"effort": request.reasoning_effort}
        if request.reasoning_effort is not None
        else {"max_tokens": reasoning}
    )
    return {
        "model": request.model,
        "messages": messages,
        "max_tokens": reasoning + answer,
        "reasoning": {**setting, "exclude": True},
    }


def _read_answer(parsed: Any, raw: Path, label: str) -> Answer:
    """What a saved, billed reply says. ``ReviewFailed`` if it has no answer structure at all."""
    try:
        choice = parsed["choices"][0]
        message = choice["message"]
        content = message["content"]
        finish = choice.get("finish_reason")
    except (KeyError, IndexError, TypeError, AttributeError) as error:
        raise ReviewFailed(
            f"the {label} call's reply has no answer: {error!r}. It is in {raw}"
        ) from error
    usage = parsed.get("usage") if isinstance(parsed, dict) else None
    usage = usage if isinstance(usage, dict) else {}
    details = usage.get("completion_tokens_details")
    reasoning = _count(details.get("reasoning_tokens")) if isinstance(details, dict) else None
    found = message.get("reasoning_details") if isinstance(message, dict) else None
    continuation = None
    if isinstance(found, list):
        marked = [d for d in found if isinstance(d, dict) and d.get("id") == CONTINUATION_ID]
        continuation = marked[-1] if marked else None
    return Answer(
        text=content if isinstance(content, str) else "",
        finish_reason=finish,
        reasoning_tokens=reasoning,
        prompt_tokens=_count(usage.get("prompt_tokens")),
        completion_tokens=_count(usage.get("completion_tokens")),
        continuation=continuation,
        raw=raw,
    )


def _require_complete(answer: Answer, label: str, text: str | None = None) -> None:
    """An empty or unfinished answer is a failure: it is never written out as a review."""
    shown = answer.text if text is None else text
    if not shown.strip():
        raise ReviewFailed(
            f"the {label} call's answer is EMPTY (finish_reason {answer.finish_reason!r}, "
            f"{answer.reasoning_tokens} reasoning tokens). The reply is in {answer.raw}"
        )
    if answer.finish_reason != "stop":
        raise ReviewFailed(
            f"the {label} call did not finish: finish_reason {answer.finish_reason!r} (a cut-off answer is "
            f"not a review). The reply is in {answer.raw}"
        )


def _held_reason(parsed: Any) -> Any:
    try:
        return parsed["error"]["metadata"]["reason"]
    except (KeyError, TypeError):
        return None


def _call(
    tools: Tools,
    request: Request,
    key: str,
    price: Price,
    *,
    label: str,
    stem: str,
    body: dict[str, Any],
) -> Answer:
    """Send one call, save its reply raw, charge it, and only then read the answer (not yet judged)."""
    headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
    data = json.dumps(body, ensure_ascii=False).encode("utf-8")
    sent_utc = tools.utc()
    try:
        response = tools.transport("POST", CHAT_URL, headers, data, TIMEOUT_SECONDS)
    except TransportError as error:
        raise ReviewFailed(
            f"the {label} call got no response ({error}). It may still have been billed: check OpenRouter's "
            "activity page, and add a ledger row by hand if it was"
        ) from error
    raw = request.out_dir / f"{stem}.raw.json"
    meta = {"utc": sent_utc, "model": request.model, "status": response.status, "request": body}
    try:
        _save(raw, response.body)
        _save(
            request.out_dir / f"{stem}.meta.json",
            (json.dumps(meta, indent=2, ensure_ascii=False) + "\n").encode("utf-8"),
        )
    except OSError as error:
        raise ReviewFailed(
            f"the {label} call was sent and its reply could not be saved: {error}. Check OpenRouter's "
            "activity page and add the charge to the ledger by hand. The reply's bytes:\n"
            f"{response.body.decode('utf-8', errors='replace')}"
        ) from error

    try:
        parsed = json.loads(response.body, parse_float=Decimal)
    except ValueError:
        parsed = None
    usage = parsed.get("usage") if isinstance(parsed, dict) else None
    ok = 200 <= response.status < 300
    charged = Decimal(0)
    if isinstance(usage, dict):
        charged = _charge(tools, request, label, usage, price)
    elif ok:
        raise ReviewFailed(
            f"A PERSON MUST LOOK: the {label} call answered HTTP {response.status} with no usage, so nothing "
            f"was charged. Check OpenRouter's activity page. The reply is in {raw}"
        )
    if response.status == 402 and usage is None and _held_reason(parsed) == HELD_REASON:
        raise HeldBack(
            f"the {label} call was refused: OpenRouter is holding credit for calls just made (nothing was "
            f"charged). The reply is in {raw}"
        )
    if not ok:
        charged_text = (
            "it was charged" if isinstance(usage, dict) else "nothing was charged (no usage)"
        )
        raise ReviewFailed(
            f"the {label} call failed: HTTP {response.status}; {charged_text}. The reply is in {raw}"
        )
    return replace(_read_answer(parsed, raw, label), charged=charged)


# --- the review ------------------------------------------------------------------------------------


def _line_room(tools: Tools, line: str) -> tuple[Decimal, Decimal]:
    """(the line's room, the room under the $30 limit). Refused if the ledger could not take a charge."""
    try:
        rows = ledger.read_rows(tools.ledger_path)
    except ledger.LedgerError as error:
        raise ReviewRefused(str(error)) from error
    if rows and rows[-1].date > tools.today():
        raise ReviewRefused(
            f"the ledger's last row is dated {rows[-1].date}, after today: a charge could not be added"
        )
    summary = ledger.summarize(rows)
    pool = ledger.POOLS.get(line, line)
    return ledger.CAPS[pool] - summary.by_line[pool], ledger.HARD_LIMIT - summary.total


def _refuse_key_in_environment(tools: Tools) -> None:
    if KEY_VARIABLE in tools.environ:
        raise ReviewRefused(
            f"{KEY_VARIABLE} is set in the environment: the key is typed when asked, never exported. Unset it"
        )


def _check_limits(tools: Tools, request: Request, total: Decimal) -> Decimal:
    """Refuse a worst case over ``--cap``, the line's room or the $30 limit. The line's room."""
    room, limit_room = _line_room(tools, request.line)
    for name, limit in (
        (f"--cap ${request.cap}", request.cap),
        (f"line {request.line}'s room ${room}", room),
        (f"the room under the $30 limit, ${limit_room}", limit_room),
    ):
        if total > limit:
            raise ReviewRefused(
                f"the worst case {_dollars(total)} is over {name}. Trim the inputs; never raise the caps"
            )
    return room


def _ask_to_spend(tools: Tools) -> str:
    if tools.ask("Type yes to spend: ") != "yes":
        raise ReviewRefused("not exactly 'yes'")
    key = tools.getpass("OpenRouter API key (typed hidden, used for this command only): ").strip()
    if not key:
        raise ReviewRefused("no key was typed")
    return key


@dataclass(frozen=True)
class _Next:
    """The next continuation step: its request body and its worst case."""

    body: dict[str, Any]
    worst: Decimal
    output_so_far: int


def _next_step(
    body: dict[str, Any], done: list[Answer], price: Price, room: int, input_tokens: int
) -> _Next | None:
    """None when the last step did not stop at its length limit with a continuation token."""
    last = done[-1]
    if last.finish_reason != "length" or last.continuation is None:
        return None
    counts = [answer.completion_tokens for answer in done]
    if any(count is None for count in counts):
        raise ReviewFailed(
            "a step reports no completion_tokens, so the next step's max_tokens cannot be set. Nothing more "
            "was sent"
        )
    output = sum(count for count in counts if count is not None)
    stopped = {"role": "assistant", "content": "", "reasoning_details": [last.continuation]}
    step = {**body, "max_tokens": output + room, "messages": [*body["messages"], stopped]}
    # Read from the 2026-12-13 steps: a continuation re-sends the last step's input AND its output as input
    # (step 2's prompt_tokens were 17,788 + 6,502), and max_tokens is cumulative (step 2 stopped at exactly
    # 6,500 new tokens under max_tokens 13,000). So the input is at least the last step's in plus out, and the
    # new output is at most the step's room; a step that writes more than its room stops the review.
    prompt = max(input_tokens, (last.prompt_tokens or 0) + (last.completion_tokens or 0))
    worst = prompt * price.prompt + room * price.completion + price.request
    return _Next(step, worst, output)


def _ask_past_the_cap(
    tools: Tools,
    request: Request,
    done: list[Answer],
    following: _Next,
    number: int,
    spent: Decimal,
    cap: Decimal,
    room: int,
    resume_line: str,
) -> Decimal:
    """Ask him whether to spend the next step's worst case past the cap. The new cap, or ``ReviewFailed``."""
    kept = f"Nothing more was sent; every step is kept. To go on later: {resume_line}"
    line_room, limit_room = _line_room(tools, request.line)
    for name, limit in (
        (f"line {request.line}'s room ${line_room}", line_room),
        (f"the room under the $30 limit, ${limit_room}", limit_room),
    ):
        if following.worst > limit:
            raise ReviewFailed(
                f"step {number}'s worst case {_dollars(following.worst)} is over {name}. {kept}"
            )
    written = sum(len(answer.text) for answer in done)
    tools.say(
        f"step {number} would pass the cap: {_dollars(spent)} spent in this run of ${cap} allowed; "
        f"step {number}'s worst case is {_dollars(following.worst)} (the input re-sent with all "
        f"{following.output_so_far:,} output tokens so far, plus {room:,} new tokens). "
        f"Answer written so far: {written:,} characters."
    )
    if (
        tools.ask(f"Type yes to spend up to {_dollars(following.worst)} more on step {number}: ")
        != "yes"
    ):
        raise ReviewFailed(f"you declined step {number}. {kept}")
    return spent + following.worst


def _steps(
    tools: Tools,
    request: Request,
    key: str,
    price: Price,
    *,
    body: dict[str, Any],
    done: list[Answer],
    spent: Decimal,
    room: int,
    input_tokens: int,
) -> list[Answer]:
    """The review's first step (when ``done`` is empty), then a continuation for each length stop, every
    continuation checked first against what ``--cap`` has left.

    *Changed 2026-12-13 ~11:45 AM (his ask): a step that would pass the cap is not a dead end.* Its new worst
    case is printed with what has been spent and written so far, and **he is asked again**; his ``yes`` raises
    the cap by exactly that step's worst case. The line's room and the $30 limit are still checked first, and
    are never raised by a ``yes``."""
    resume_line = (
        f"python -m nightingale_coxcomb.review resume --out-dir {request.out_dir.as_posix()} "
        f"--cap DOLLARS --line {request.line}"
    )
    cap = request.cap
    while True:
        number = len(done) + 1
        step_body = body
        if done:
            following = _next_step(body, done, price, room, input_tokens)
            if following is None:
                return done
            if number > request.max_steps:
                raise ReviewFailed(
                    f"the review stopped at its length limit {len(done)} times, the most --max-steps "
                    f"allows. Nothing more was sent; every step is kept. To go on: {resume_line}"
                )
            if spent + following.worst > cap:
                cap = _ask_past_the_cap(
                    tools, request, done, following, number, spent, cap, room, resume_line
                )
            tools.say(
                f"step {number}: continuing the stopped reply ({following.output_so_far:,} tokens so far, "
                f"max_tokens {following.body['max_tokens']:,}, worst case {_dollars(following.worst)})"
            )
            step_body = following.body
        answer = _call(
            tools,
            request,
            key,
            price,
            label="review" if number == 1 else f"review step {number}",
            stem=_step_stem(number),
            body=step_body,
        )
        spent += answer.charged
        if done and answer.completion_tokens is not None and answer.completion_tokens > room:
            raise ReviewFailed(
                f"step {number} wrote {answer.completion_tokens:,} tokens, more than its room of {room:,}: "
                "max_tokens does not work on a continuation as the guide says. Stopped; the reply is in "
                f"{answer.raw}"
            )
        done.append(answer)


def _finish(tools: Tools, request: Request, done: list[Answer]) -> int:
    """Join every step's visible text; write ``review.md`` only for an answer that finished."""
    text = "".join(answer.text for answer in done)
    _require_complete(done[-1], "review", text)
    text = text if text.endswith("\n") else text + "\n"
    out = request.out_dir / "review.md"
    _save(out, text.encode("utf-8"))
    reasoning = sum(answer.reasoning_tokens or 0 for answer in done)
    tools.say(
        f"review: {len(done)} step(s), {reasoning:,} reasoning tokens in all; the answer is in {out}"
    )
    return EXIT_OK


def _read_request(request: Request) -> tuple[list[dict[str, Any]], list[tuple[str, str]]]:
    """The review's messages, and each file's (SHA-256, path) as printed."""
    brief, brief_sha = _read_text(request.brief)
    read = [(path, *_read_text(path)) for path in request.inputs]
    material = "\n".join(f"===== FILE: {path.as_posix()} =====\n{text}" for path, text, _ in read)
    # The brief is the system message; the inputs, each under its path, are the user message.
    messages: list[dict[str, Any]] = [
        {"role": "system", "content": brief},
        {"role": "user", "content": material},
    ]
    files = [(brief_sha, f"{request.brief.as_posix()} (brief)")]
    return messages, files + [(sha, path.as_posix()) for path, _, sha in read]


def _say_price(tools: Tools, request: Request, price: Price) -> None:
    tools.say(
        f"{request.model}: ${price.prompt * 1_000_000} in and ${price.completion * 1_000_000} out, "
        "per million tokens (read now)"
    )
    tools.say(
        "  reasoning: "
        + (
            f"effort {request.reasoning_effort!r}, NOT capped (the model takes no budget); "
            f"{request.reasoning_tokens:,} of max_tokens kept for it"
            if request.reasoning_effort is not None
            else f"capped at {request.reasoning_tokens:,} tokens"
        )
    )


def _test_call(tools: Tools, request: Request, key: str, price: Price) -> Answer:
    """The small call with the same settings. ``ReviewFailed`` unless its answer is good."""
    test = _call(
        tools,
        request,
        key,
        price,
        label="test",
        stem="test-call",
        body=_body(
            request, TEST_MESSAGES, request.test_reasoning_tokens, request.test_answer_tokens
        ),
    )
    _require_complete(test, "test")
    if test.reasoning_tokens is None:
        raise ReviewFailed(
            "the test call does not report reasoning_tokens as a whole number: the review was NOT sent"
        )
    if request.reasoning_effort is None and test.reasoning_tokens > request.test_reasoning_tokens:
        raise ReviewFailed(
            f"the test call reasoned for {test.reasoning_tokens} tokens, over its cap of "
            f"{request.test_reasoning_tokens}: the model does not honor the cap. The review was NOT sent"
        )
    tools.say(f"test call: answered, {test.reasoning_tokens} reasoning tokens. Sending the review")
    return test


def review(tools: Tools, request: Request) -> int:
    _refuse_key_in_environment(tools)
    taken = _outputs(request.out_dir)
    if taken:
        raise ReviewRefused(
            f"{taken[0]} already exists: a review is never re-run into the same folder "
            "(a stopped one is continued with `resume`)"
        )

    price = read_price(tools, request.model)
    check_reasoning_mode(request, price)

    review_messages, files = _read_request(request)
    test_worst = worst_case(
        price, TEST_MESSAGES, request.test_reasoning_tokens + request.test_answer_tokens
    )
    review_worst = worst_case(
        price, review_messages, request.reasoning_tokens + request.answer_tokens
    )
    total = test_worst + review_worst
    input_tokens = sum(estimate_tokens(m["content"]) for m in review_messages)
    _say_price(tools, request, price)
    tools.say(f"  estimated input: {input_tokens:,} tokens")
    tools.say(f"  worst case: test call {_dollars(test_worst)}, review {_dollars(review_worst)}")
    room = _check_limits(tools, request, total)
    tools.say(
        f"  together {_dollars(total)}; cap ${request.cap}; line {request.line} has ${room} left"
    )
    tools.say(
        f"  a length stop is continued (at most {request.max_steps} steps), each step only if its worst "
        "case fits what the cap has left"
    )

    for sha, name in files:
        tools.say(f"  {sha}  {name}")
    key = _ask_to_spend(tools)

    request.out_dir.mkdir(parents=True, exist_ok=True)
    test = _test_call(tools, request, key, price)
    done = _steps(
        tools,
        request,
        key,
        price,
        body=_body(request, review_messages, request.reasoning_tokens, request.answer_tokens),
        done=[],
        spent=test.charged,
        room=request.reasoning_tokens + request.answer_tokens,
        input_tokens=input_tokens,
    )
    return _finish(tools, request, done)


@dataclass(frozen=True)
class _Chunk:
    """One input still to be sent: its request, its messages, and what it could cost at worst."""

    request: Request
    messages: list[dict[str, Any]]
    worst: Decimal


def _chunk_folder(out_dir: Path, source: Path) -> Path | None:
    """The folder the chunk's next attempt is saved in, or None if an attempt has finished."""
    number = 1
    while True:
        folder = out_dir / (source.stem if number == 1 else f"{source.stem}-try{number}")
        if (folder / "review.md").exists():
            return None
        if not _outputs(folder):
            return folder
        number += 1


def _call_waiting(
    tools: Tools, request: Request, chunk: _Chunk, key: str, price: Price, again: str
) -> tuple[Request, Answer]:
    """One chunk's call, waiting out OpenRouter's hold; each attempt is saved in a folder of its own."""
    body = _body(request, chunk.messages, request.reasoning_tokens, request.answer_tokens)
    one, waits = chunk.request, 0
    while True:
        try:
            return one, _call(tools, one, key, price, label="review", stem=_step_stem(1), body=body)
        except HeldBack as error:
            if waits == MAX_HELD_WAITS:
                raise ReviewFailed(f"{error}. It was waited for {waits} times. {again}") from error
        waits += 1
        tools.say(
            f"OpenRouter is holding credit for the calls just made. Nothing was charged. Waiting "
            f"{HELD_WAIT_SECONDS:.0f} seconds, then trying again ({waits} of {MAX_HELD_WAITS})"
        )
        tools.sleep(HELD_WAIT_SECONDS)
        folder = _chunk_folder(request.out_dir, one.inputs[0])
        if folder is None:
            raise ReviewFailed(f"{one.inputs[0]} finished while it was being waited for. {again}")
        folder.mkdir(parents=True, exist_ok=True)
        one = replace(one, out_dir=folder)


def chunks(tools: Tools, request: Request) -> int:
    """Each of ``request.inputs`` as a review of its own, in order, never past ``request.cap`` in all."""
    _refuse_key_in_environment(tools)
    stems = [path.stem for path in request.inputs]
    if len(set(stems)) != len(stems):
        raise ReviewRefused(
            "two inputs have the same file name: each chunk's folder is named by it"
        )
    price = read_price(tools, request.model)
    check_reasoning_mode(request, price)

    output = request.reasoning_tokens + request.answer_tokens
    waiting: list[_Chunk] = []
    printed: list[tuple[str, str]] = []
    for source in request.inputs:
        folder = _chunk_folder(request.out_dir, source)
        if folder is None:
            continue
        one = replace(request, inputs=(source,), out_dir=folder)
        messages, files = _read_request(one)
        waiting.append(_Chunk(one, messages, worst_case(price, messages, output)))
        printed += files if not printed else files[1:]
    if not waiting:
        raise ReviewRefused(f"every chunk is finished in {request.out_dir}")

    test_worst = worst_case(
        price, TEST_MESSAGES, request.test_reasoning_tokens + request.test_answer_tokens
    )
    dearest = max(chunk.worst for chunk in waiting)
    _say_price(tools, request, price)
    tools.say(
        f"  {len(waiting)} chunk(s) to send, {len(request.inputs) - len(waiting)} already finished"
    )
    tools.say(
        f"  worst case: test call {_dollars(test_worst)}, the dearest chunk {_dollars(dearest)}, "
        f"every chunk at its worst {_dollars(sum((c.worst for c in waiting), test_worst))}"
    )
    _check_limits(tools, request, test_worst + dearest)
    room = _check_limits(tools, request, request.cap)  # the whole cap must fit the line and the $30
    tools.say(
        f"  this command cannot spend more than ${request.cap}: a chunk is sent only if its worst case fits "
        f"what is left of it; line {request.line} has ${room} left"
    )
    for sha, name in printed:
        tools.say(f"  {sha}  {name}")
    key = _ask_to_spend(tools)

    again = (
        "Every reply is kept. The same command again sends only the chunks that have not finished"
    )
    spent = Decimal(0)
    for number, chunk in enumerate(waiting, 1):
        left = request.cap - spent
        if chunk.worst > left:
            raise ReviewFailed(
                f"stopped before chunk {number} of {len(waiting)}: its worst case {_dollars(chunk.worst)} is "
                f"over the {_dollars(left)} left of --cap. {again}"
            )
        chunk.request.out_dir.mkdir(parents=True, exist_ok=True)
        if number == 1:
            spent += _test_call(tools, chunk.request, key, price).charged
        tools.say(f"chunk {number} of {len(waiting)}: {chunk.request.inputs[0].name}")
        one, answer = _call_waiting(tools, request, chunk, key, price, again)
        spent += answer.charged
        try:
            _finish(tools, one, [answer])
        except ReviewFailed as error:
            raise ReviewFailed(f"{error}. {again}") from error
    tools.say(f"all {len(waiting)} chunk(s) finished; ${spent} charged by this command")
    return EXIT_OK


def _load_steps(out_dir: Path) -> tuple[dict[str, Any], list[Answer]]:
    """The first step's request as sent, and every saved step's reply, in order. Refused if unusable."""
    answers: list[Answer] = []
    first: dict[str, Any] | None = None
    number = 1
    while (out_dir / f"{_step_stem(number)}.raw.json").exists():
        stem = _step_stem(number)
        try:
            meta = json.loads((out_dir / f"{stem}.meta.json").read_text(encoding="utf-8"))
            raw = out_dir / f"{stem}.raw.json"
            parsed = json.loads(raw.read_bytes(), parse_float=Decimal)
        except (OSError, ValueError) as error:
            raise ReviewRefused(f"step {number}'s saved files cannot be read: {error}") from error
        if meta.get("status") != 200:
            raise ReviewRefused(
                f"step {number} answered HTTP {meta.get('status')}: nothing to resume"
            )
        if first is None:
            first = meta
        try:
            answers.append(_read_answer(parsed, raw, f"step {number}"))
        except ReviewFailed as error:
            raise ReviewRefused(str(error)) from error
        number += 1
    if first is None:
        raise ReviewRefused(f"{out_dir} holds no review.raw.json: nothing to resume")
    body = first.get("request")
    if not isinstance(body, dict) or not isinstance(body.get("max_tokens"), int):
        raise ReviewRefused("the first step's saved request has no max_tokens: nothing to resume")
    return body, answers


def resume(tools: Tools, out_dir: Path, cap: Decimal, line: str, max_steps: int = MAX_STEPS) -> int:
    """Continue a review that stopped at its length limit, from its saved request and replies (no test
    call: the request is the one already sent). Each step is checked against ``cap`` first."""
    _refuse_key_in_environment(tools)
    if (out_dir / "review.md").exists():
        raise ReviewRefused(f"{out_dir / 'review.md'} already exists: the review finished")
    body, done = _load_steps(out_dir)
    room = int(body["max_tokens"])
    request = Request(
        brief=Path(),
        inputs=(),
        model=str(body.get("model")),
        reasoning_tokens=room,
        answer_tokens=0,
        cap=cap,
        line=line,
        out_dir=out_dir,
        max_steps=max_steps,
    )
    price = read_price(tools, request.model)
    input_tokens = sum(
        estimate_tokens(m.get("content") or "") for m in body["messages"] if isinstance(m, dict)
    )
    following = _next_step(body, done, price, room, input_tokens)
    if following is None:
        raise ReviewRefused(
            "the last saved step did not stop at its length limit with a continuation token: nothing to "
            "resume"
        )
    if len(done) + 1 > max_steps:
        raise ReviewRefused(f"{len(done)} steps are saved, and --max-steps is {max_steps}")
    tools.say(
        f"{request.model}: ${price.prompt * 1_000_000} in and ${price.completion * 1_000_000} out, "
        "per million tokens (read now)"
    )
    tools.say(
        f"  {len(done)} step(s) saved in {out_dir.as_posix()}, {following.output_so_far:,} output tokens "
        f"so far, of them reasoning: {sum(a.reasoning_tokens or 0 for a in done):,}"
    )
    tools.say(
        f"  next step: max_tokens {following.body['max_tokens']:,} ({room:,} more); worst case "
        f"{_dollars(following.worst)} (the input re-sent with all output so far, plus {room:,} new tokens)"
    )
    line_room = _check_limits(tools, request, following.worst)
    tools.say(f"  cap ${cap}; line {line} has ${line_room} left")
    key = _ask_to_spend(tools)
    done = _steps(
        tools,
        request,
        key,
        price,
        body=body,
        done=done,
        spent=Decimal(0),
        room=room,
        input_tokens=input_tokens,
    )
    return _finish(tools, request, done)


# --- the outline ----------------------------------------------------------------------------------


def outline(folder: Path = INSTRUMENT) -> list[str]:
    """Each module in ``folder``, in sorted order: its path and its docstring's first paragraph."""
    lines: list[str] = []
    for path in sorted(folder.rglob("*.py")):
        document = ast.get_docstring(ast.parse(path.read_text(encoding="utf-8")))
        first = " ".join(document.split("\n\n")[0].split()) if document else "(no docstring)"
        lines += [
            f"src/nightingale_coxcomb/{folder.name}/{path.relative_to(folder).as_posix()}",
            first,
            "",
        ]
    return lines


# --- the command line -------------------------------------------------------------------------------


def _positive(text: str) -> int:
    value = int(text)
    if value <= 0:
        raise argparse.ArgumentTypeError("must be positive")
    return value


def _cap(text: str) -> Decimal:
    amount = _money(text)
    if amount is None:
        raise argparse.ArgumentTypeError(f"not a dollar amount: {text!r}")
    return amount


def _parse(argv: Sequence[str]) -> Request:
    parser = argparse.ArgumentParser(
        prog="python -m nightingale_coxcomb.review",
        description="One outside review through OpenRouter (PAID; his own terminal). "
        "`outline` alone prints the instrument's outline, free.",
    )
    parser.add_argument("--brief", type=Path, required=True)
    parser.add_argument(
        "--input", type=Path, action="append", required=True, help="repeat for each file"
    )
    parser.add_argument("--model", required=True)
    parser.add_argument("--reasoning-tokens", type=_positive, required=True)
    parser.add_argument("--answer-tokens", type=_positive, required=True)
    parser.add_argument("--cap", type=_cap, required=True, help="dollars, for both calls together")
    parser.add_argument("--line", choices=LINES, required=True, help="the ledger line charged")
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--test-reasoning-tokens", type=_positive, default=TEST_REASONING_TOKENS)
    parser.add_argument("--test-answer-tokens", type=_positive, default=TEST_ANSWER_TOKENS)
    parser.add_argument(
        "--reasoning-effort",
        default=None,
        help="for a model that takes no reasoning budget (the live list says which): sent instead of a cap",
    )
    parser.add_argument("--max-steps", type=_positive, default=MAX_STEPS)
    args = parser.parse_args(argv)
    return Request(
        brief=args.brief,
        inputs=tuple(args.input),
        model=args.model,
        reasoning_tokens=args.reasoning_tokens,
        answer_tokens=args.answer_tokens,
        cap=args.cap,
        line=args.line,
        out_dir=args.out_dir,
        test_reasoning_tokens=args.test_reasoning_tokens,
        test_answer_tokens=args.test_answer_tokens,
        reasoning_effort=args.reasoning_effort,
        max_steps=args.max_steps,
    )


def _resume(tools: Tools, argv: Sequence[str]) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m nightingale_coxcomb.review resume",
        description="Continue a review that stopped at its length limit (PAID; his own terminal).",
    )
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--cap", type=_cap, required=True, help="dollars, for this command's steps")
    parser.add_argument("--line", choices=LINES, required=True, help="the ledger line charged")
    parser.add_argument("--max-steps", type=_positive, default=MAX_STEPS)
    args = parser.parse_args(argv)
    return resume(tools, args.out_dir, args.cap, args.line, args.max_steps)


def main(argv: Sequence[str] | None = None, tools: Tools | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    tools = tools or Tools()
    if arguments == ["outline"]:
        for line in outline():
            tools.say(line)
        return EXIT_OK
    try:
        if arguments[:1] == ["resume"]:
            return _resume(tools, arguments[1:])
        if arguments[:1] == ["chunks"]:
            return chunks(tools, _parse(arguments[1:]))
        return review(tools, _parse(arguments))
    except ReviewRefused as error:
        print(f"REFUSED: {error}\nNothing was sent.", file=sys.stderr)
    except ReviewFailed as error:
        print(f"REVIEW FAILED: {error}", file=sys.stderr)
    except KeyboardInterrupt:
        print(
            "INTERRUPTED. A call in flight may have been billed: check OpenRouter's activity page "
            "against the ledger",
            file=sys.stderr,
        )
        return EXIT_INTERRUPTED
    return EXIT_FAILED


if __name__ == "__main__":
    sys.exit(main())
