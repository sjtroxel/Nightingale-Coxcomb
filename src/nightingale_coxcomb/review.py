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

``python -m nightingale_coxcomb.review outline`` prints each ``instrument/`` module's first docstring
paragraph, for the review's inputs (§8.3). It reads no data file and sends nothing.

Standard library only. Read live on 2026-12-13 (OpenRouter's docs): ``usage`` is always returned;
``usage.cost`` is the charge in dollars; reasoning tokens are in
``usage.completion_tokens_details.reasoning_tokens`` and count against ``max_tokens``;
``reasoning.exclude`` leaves the reasoning text out of the reply, and the tokens are still billed.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
import sys
import urllib.error
import urllib.request
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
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
TEST_REASONING_TOKENS = 1024
TEST_ANSWER_TOKENS = 256
TIMEOUT_SECONDS = 900.0
CENT = Decimal("0.01")
# The ledger lines a charge can name: CAPS' keys, with the pooled "3+4" named by its two lines.
LINES = tuple(sorted({key for key in ledger.CAPS if "+" not in key} | set(ledger.POOLS)))
INSTRUMENT = Path(__file__).resolve().parent / "instrument"

EXIT_OK = 0
EXIT_FAILED = 1
EXIT_INTERRUPTED = 130


class ReviewRefused(Exception):
    """A check refused. Nothing was sent by the refused step."""


class ReviewFailed(Exception):
    """Something was sent and the result cannot be used. A person reads the message."""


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


@dataclass(frozen=True)
class Price:
    """Dollars a token, and a fee a request."""

    prompt: Decimal
    completion: Decimal
    request: Decimal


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
    return Price(_required_price(pricing, "prompt", model), completion, fee)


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
    names = [
        f"{stem}.{end}" for stem in ("test-call", "review") for end in ("raw.json", "meta.json")
    ]
    return [out_dir / name for name in [*names, "review.md"]]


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
) -> None:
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


# --- one call -------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Answer:
    text: str
    finish_reason: str | None
    reasoning_tokens: int | None


def _body(
    request: Request, messages: list[dict[str, str]], reasoning: int, answer: int
) -> dict[str, Any]:
    return {
        "model": request.model,
        "messages": messages,
        "max_tokens": reasoning + answer,
        "reasoning": {"max_tokens": reasoning, "exclude": True},
    }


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
    """Send one call, save its reply raw, charge it, and only then read the answer."""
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
    if isinstance(usage, dict):
        _charge(tools, request, label, usage, price)
    elif ok:
        raise ReviewFailed(
            f"A PERSON MUST LOOK: the {label} call answered HTTP {response.status} with no usage, so nothing "
            f"was charged. Check OpenRouter's activity page. The reply is in {raw}"
        )
    if not ok:
        charged = "it was charged" if isinstance(usage, dict) else "nothing was charged (no usage)"
        raise ReviewFailed(
            f"the {label} call failed: HTTP {response.status}; {charged}. The reply is in {raw}"
        )
    try:
        choice = parsed["choices"][0]
        content = choice["message"]["content"]
        finish = choice.get("finish_reason")
    except (KeyError, IndexError, TypeError, AttributeError) as error:
        raise ReviewFailed(
            f"the {label} call's reply has no answer: {error!r}. It is in {raw}"
        ) from error
    details = usage.get("completion_tokens_details") if isinstance(usage, dict) else None
    reasoning = _count(details.get("reasoning_tokens")) if isinstance(details, dict) else None
    text = content if isinstance(content, str) else ""
    if not text.strip():
        raise ReviewFailed(
            f"the {label} call's answer is EMPTY (finish_reason {finish!r}, {reasoning} reasoning tokens). "
            f"The reply is in {raw}"
        )
    if finish != "stop":
        raise ReviewFailed(
            f"the {label} call did not finish: finish_reason {finish!r} (a cut-off answer is not a review). "
            f"The reply is in {raw}"
        )
    return Answer(text, finish, reasoning)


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


def review(tools: Tools, request: Request) -> int:
    if KEY_VARIABLE in tools.environ:
        raise ReviewRefused(
            f"{KEY_VARIABLE} is set in the environment: the key is typed when asked, never exported. Unset it"
        )
    taken = [path for path in _outputs(request.out_dir) if path.exists()]
    if taken:
        raise ReviewRefused(
            f"{taken[0]} already exists: a review is never re-run into the same folder"
        )

    price = read_price(tools, request.model)

    brief, brief_sha = _read_text(request.brief)
    read = [(path, *_read_text(path)) for path in request.inputs]
    material = "\n".join(f"===== FILE: {path.as_posix()} =====\n{text}" for path, text, _ in read)
    test_messages = [{"role": "user", "content": TEST_QUESTION}]
    # The brief is the system message; the inputs, each under its path, are the user message.
    review_messages = [{"role": "system", "content": brief}, {"role": "user", "content": material}]

    test_worst = worst_case(
        price, test_messages, request.test_reasoning_tokens + request.test_answer_tokens
    )
    review_worst = worst_case(
        price, review_messages, request.reasoning_tokens + request.answer_tokens
    )
    total = test_worst + review_worst
    room, limit_room = _line_room(tools, request.line)
    tools.say(
        f"{request.model}: ${price.prompt * 1_000_000} in and ${price.completion * 1_000_000} out, "
        "per million tokens (read now)"
    )
    tools.say(
        f"  estimated input: {sum(estimate_tokens(m['content']) for m in review_messages):,} tokens"
    )
    tools.say(f"  worst case: test call {_dollars(test_worst)}, review {_dollars(review_worst)}")
    tools.say(
        f"  together {_dollars(total)}; cap ${request.cap}; line {request.line} has ${room} left"
    )
    for name, limit in (
        (f"--cap ${request.cap}", request.cap),
        (f"line {request.line}'s room ${room}", room),
        (f"the room under the $30 limit, ${limit_room}", limit_room),
    ):
        if total > limit:
            raise ReviewRefused(
                f"the worst case {_dollars(total)} is over {name}. Trim the inputs; never raise the caps"
            )

    tools.say(f"  {brief_sha}  {request.brief.as_posix()} (brief)")
    for path, _, sha in read:
        tools.say(f"  {sha}  {path.as_posix()}")
    if tools.ask("Type yes to spend: ") != "yes":
        raise ReviewRefused("not exactly 'yes'")
    key = tools.getpass("OpenRouter API key (typed hidden, used for this command only): ").strip()
    if not key:
        raise ReviewRefused("no key was typed")

    request.out_dir.mkdir(parents=True, exist_ok=True)
    test = _call(
        tools,
        request,
        key,
        price,
        label="test",
        stem="test-call",
        body=_body(
            request, test_messages, request.test_reasoning_tokens, request.test_answer_tokens
        ),
    )
    if test.reasoning_tokens is None:
        raise ReviewFailed(
            "the test call does not report reasoning_tokens as a whole number: the review was NOT sent"
        )
    if test.reasoning_tokens > request.test_reasoning_tokens:
        raise ReviewFailed(
            f"the test call reasoned for {test.reasoning_tokens} tokens, over its cap of "
            f"{request.test_reasoning_tokens}: the model does not honor the cap. The review was NOT sent"
        )
    tools.say(f"test call: answered, {test.reasoning_tokens} reasoning tokens. Sending the review")

    answer = _call(
        tools,
        request,
        key,
        price,
        label="review",
        stem="review",
        body=_body(request, review_messages, request.reasoning_tokens, request.answer_tokens),
    )
    text = answer.text if answer.text.endswith("\n") else answer.text + "\n"
    out = request.out_dir / "review.md"
    _save(out, text.encode("utf-8"))
    tools.say(f"review: {answer.reasoning_tokens} reasoning tokens; the answer is in {out}")
    return EXIT_OK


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
    )


def main(argv: Sequence[str] | None = None, tools: Tools | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    tools = tools or Tools()
    if arguments == ["outline"]:
        for line in outline():
            tools.say(line)
        return EXIT_OK
    try:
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
