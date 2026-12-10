"""Fakes for the backend tests: an Anthropic client, a Batches client and an Ollama server, all in memory.

No test calls a method of a real ``anthropic.Anthropic`` client: they would send a request. The SDK's own
*types* (``Message``, ``MessageBatchIndividualResponse`` and the exceptions) are real, so the backend meets
exactly the objects it will meet in production.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

import anthropic
import httpx2
from anthropic.types import Message, ModelInfo
from anthropic.types.messages import MessageBatchIndividualResponse

from nightingale_coxcomb.run.backends import Context, HttpReply
from nightingale_coxcomb.run.records import GitState
from tests.runs import GIT_COMMIT, HEX, SETTINGS, TREC_ID, anthropic_message

_REQUEST = httpx2.Request("POST", "https://api.anthropic.test/v1/messages")


def connection_error() -> anthropic.APIConnectionError:
    return anthropic.APIConnectionError(request=_REQUEST)


def timeout_error() -> anthropic.APITimeoutError:
    return anthropic.APITimeoutError(request=_REQUEST)


def status_error(code: int, kind: str = "error") -> anthropic.APIStatusError:
    """The SDK's own exception class for this status, built as the SDK builds it."""
    body = {"type": "error", "error": {"type": kind, "message": f"fake {code}"}}
    response = httpx2.Response(code, request=_REQUEST, json=body, headers={"request-id": "req_err"})
    classes = {
        400: anthropic.BadRequestError,
        401: anthropic.AuthenticationError,
        403: anthropic.PermissionDeniedError,
        404: anthropic.NotFoundError,
        408: anthropic.RequestTimeoutError,
        409: anthropic.ConflictError,
        413: anthropic.ContentTooLargeError,
        429: anthropic.RateLimitError,
        500: anthropic.InternalServerError,
        529: anthropic.OverloadedError,
    }
    return classes.get(code, anthropic.APIStatusError)(f"fake {code}", response=response, body=body)


class FakeRaw:
    """What ``with_raw_response.create`` returns: ``.parse()`` and ``.headers``."""

    def __init__(self, message: dict[str, Any], request_id: str | None = "req_1") -> None:
        self._message = message
        self.headers = {} if request_id is None else {"request-id": request_id}

    def parse(self) -> Message:
        return Message.model_validate(self._message)


class FakeAnthropic:
    """``messages.with_raw_response.create`` plays a script; ``messages.batches`` is a FakeBatches.

    Step 7 adds the two free endpoints: ``messages.count_tokens`` (every call recorded in ``counted``; it
    answers ``input_tokens``, or raises ``count_error``) and ``models.retrieve`` (every ID asked for in
    ``retrieved``; an ID in ``missing_models`` raises a 404). ``sent`` holds only the paid ``create`` calls.
    """

    def __init__(
        self,
        script: list[Any] | None = None,
        on_create: Callable[[dict[str, Any]], None] | None = None,
        input_tokens: int = 1000,
    ) -> None:
        self.script: list[Any] = list(script or [])
        self.sent: list[dict[str, Any]] = []
        self.on_create = on_create
        self.batches = FakeBatches()
        self.input_tokens: Any = input_tokens
        self.counted: list[dict[str, Any]] = []
        self.count_error: BaseException | None = None
        self.retrieved: list[str] = []
        self.missing_models: set[str] = set()
        self.messages = SimpleNamespace(
            with_raw_response=SimpleNamespace(create=self._create),
            batches=self.batches,
            count_tokens=self._count_tokens,
        )
        self.models = SimpleNamespace(retrieve=self._retrieve)

    def _count_tokens(self, **kwargs: Any) -> SimpleNamespace:
        self.counted.append(kwargs)
        if self.count_error is not None:
            raise self.count_error
        return SimpleNamespace(input_tokens=self.input_tokens)

    def _retrieve(self, model_id: str) -> ModelInfo:
        self.retrieved.append(model_id)
        if model_id in self.missing_models:
            raise status_error(404, "not_found_error")
        return ModelInfo.model_validate(
            {
                "id": model_id,
                "type": "model",
                "display_name": f"Display {model_id}",
                "created_at": "2026-01-01T00:00:00Z",
                "lifecycle": "active",
                "max_input_tokens": 200000,
                "max_tokens": 64000,
            }
        )

    def _create(self, **body: Any) -> FakeRaw:
        if self.on_create:
            self.on_create(body)
        self.sent.append(body)
        step = self.script.pop(0) if self.script else anthropic_message()
        if isinstance(step, BaseException):
            raise step
        return FakeRaw(step if isinstance(step, dict) else anthropic_message())


class FakeBatches:
    def __init__(self) -> None:
        self.created: list[list[dict[str, Any]]] = []
        self.status = "in_progress"
        self.result_items: list[MessageBatchIndividualResponse] = []
        self.retrieved = 0
        self.next_id = 1
        # The Batch object's own times (Phase 2.5, finding 8): the SDK gives datetimes; `ended_at` is None
        # until the Batch has ended. A test sets either to a string, a naive datetime or None.
        self.created_at: Any = datetime(2026, 12, 10, 14, 0, 5, tzinfo=UTC)
        self.ended_at: Any = datetime(2026, 12, 10, 14, 7, 35, tzinfo=UTC)

    def create(self, *, requests: list[dict[str, Any]]) -> SimpleNamespace:
        self.created.append(requests)
        batch_id = f"msgbatch_{self.next_id}"
        self.next_id += 1
        return SimpleNamespace(id=batch_id)

    def retrieve(self, batch_id: str) -> SimpleNamespace:
        self.retrieved += 1
        counts = SimpleNamespace(processing=2, succeeded=0, errored=0, expired=0, canceled=0)
        return SimpleNamespace(
            id=batch_id,
            processing_status=self.status,
            request_counts=counts,
            created_at=self.created_at,
            ended_at=self.ended_at if self.status == "ended" else None,
        )

    def results(self, batch_id: str) -> list[MessageBatchIndividualResponse]:
        return list(self.result_items)


def succeeded(
    custom_id: str, message: dict[str, Any] | None = None
) -> MessageBatchIndividualResponse:
    return MessageBatchIndividualResponse.model_validate(
        {
            "custom_id": custom_id,
            "result": {"type": "succeeded", "message": message or anthropic_message()},
        }
    )


def errored(custom_id: str, kind: str = "api_error") -> MessageBatchIndividualResponse:
    return MessageBatchIndividualResponse.model_validate(
        {
            "custom_id": custom_id,
            "result": {
                "type": "errored",
                "error": {"type": "error", "error": {"type": kind, "message": f"fake {kind}"}},
            },
        }
    )


def expired(custom_id: str) -> MessageBatchIndividualResponse:
    return MessageBatchIndividualResponse.model_validate(
        {"custom_id": custom_id, "result": {"type": "expired"}}
    )


def canceled(custom_id: str) -> MessageBatchIndividualResponse:
    return MessageBatchIndividualResponse.model_validate(
        {"custom_id": custom_id, "result": {"type": "canceled"}}
    )


class Clock:
    """Sleeps are recorded, never waited; the monotonic clock ticks one second per reading."""

    def __init__(self) -> None:
        self.slept: list[float] = []
        self._now = 0.0

    def sleep(self, seconds: float) -> None:
        self.slept.append(seconds)

    def monotonic(self) -> float:
        self._now += 1.0
        return self._now


def context(
    directory: Path, clock: Clock | None = None, trec_ids: frozenset[str] | None = None
) -> Context:
    clock = clock or Clock()
    return Context(
        directory=directory,
        settings=SETTINGS,
        trec_ids=trec_ids if trec_ids is not None else frozenset({TREC_ID}),
        git=GitState(GIT_COMMIT, True),
        inputs={"trec2021-queries": HEX},
        sleep=clock.sleep,
        utc=lambda: "2026-12-07T16:04:05Z",
        clock=clock.monotonic,
        say=lambda _line: None,
    )


def as_client(fake: FakeAnthropic) -> anthropic.Anthropic:
    return cast(anthropic.Anthropic, fake)


# --- Ollama -------------------------------------------------------------------


class FakeOllama:
    """A fake Ollama server: ``/api/version``, ``/api/tags``, and ``/api/chat`` from a script."""

    def __init__(self, chat: list[Any] | None = None) -> None:
        self.version = "0.40.17"
        self.digest = "d" * 64
        self.quantization = "Q4_K_M"
        self.model = "qwen3.5:4b"
        self.chat: list[Any] = list(chat or [])
        self.requests: list[tuple[str, str]] = []
        self.chat_bodies: list[dict[str, Any]] = []
        self.after_chat: Callable[[FakeOllama], None] | None = None
        self.tags_listed = True
        # `GET /api/ps` (D3, 2026-12-09): what is loaded and how much of it is in the GPU's memory. A test
        # sets `ps` to a reply or an error (a failure, a bad body), or `ps_listed` to say the model is absent.
        self.ps_size = 4_000_000_000
        self.ps_size_vram = 4_000_000_000
        self.ps_listed = True
        self.ps: Any = None  # an HttpReply or an exception to raise, instead of the usual answer

    def __call__(
        self, method: str, url: str, body: dict[str, Any] | None, timeout: float
    ) -> HttpReply:
        path = "/" + url.split("/", 3)[3]
        self.requests.append((method, path))
        if path == "/api/version":
            return HttpReply(200, json.dumps({"version": self.version}).encode())
        if path == "/api/tags":
            models = (
                [
                    {
                        "name": self.model,
                        "model": self.model,
                        "digest": self.digest,
                        "details": {"quantization_level": self.quantization},
                    }
                ]
                if self.tags_listed
                else []
            )
            return HttpReply(200, json.dumps({"models": models}).encode())
        if path == "/api/ps":
            if isinstance(self.ps, BaseException):
                raise self.ps
            if isinstance(self.ps, HttpReply):
                return self.ps
            loaded = (
                [
                    {
                        "name": self.model,
                        "model": self.model,
                        "size": self.ps_size,
                        "size_vram": self.ps_size_vram,
                    }
                ]
                if self.ps_listed
                else []
            )
            return HttpReply(200, json.dumps({"models": loaded}).encode())
        assert path == "/api/chat" and method == "POST" and body is not None
        self.chat_bodies.append(body)
        step = self.chat.pop(0) if self.chat else {}
        if self.after_chat:
            self.after_chat(self)
        if isinstance(step, BaseException):
            raise step
        if isinstance(step, HttpReply):
            return step
        return HttpReply(200, json.dumps(step if step else ollama_ok()).encode())


def ollama_ok(text: str = "{}", **changes: Any) -> dict[str, Any]:
    from tests.runs import ollama_response

    return {**ollama_response(text), **changes}
