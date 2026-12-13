"""The Ollama backend against a fake server (Phase 1 IMPLEMENTATION doc §6; ``planning/07`` §5, §6.2).

Identity (version, model digest, quantization) is read before the first call and after every call; any change
stops the run, with the reply already received saved first. A transport failure is an attempt file and a stop:
no retry in-process. The one test that opens a socket talks to a throwaway server on 127.0.0.1 and exists only
to exercise ``urllib_http``; every other test uses ``FakeOllama``.
"""

from __future__ import annotations

import dataclasses
import http.server
import json
import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from nightingale_coxcomb.instrument.request_body import ollama_body
from nightingale_coxcomb.instrument.request_builder import MatchingCall, Refused
from nightingale_coxcomb.run import backends, store
from nightingale_coxcomb.run.backends import (
    HttpFailure,
    HttpReply,
    OllamaChanged,
    RequestRejected,
    RunStopped,
    run_ollama,
)
from nightingale_coxcomb.run.records import (
    AttemptRecord,
    ModelMismatch,
    NotAnAnswer,
    OllamaSettings,
    ReplyRecord,
    RequestRecord,
    Settings,
    WindowFilled,
    WindowUnknown,
    load,
    view_of,
)
from tests.fake_backends import Clock, FakeOllama, context, ollama_ok
from tests.runs import a_call, reply_record

CALL = a_call()
TWO = [a_call("NCT00000001"), a_call("NCT00000002", "exclusion")]


def attempt_files(directory: Path) -> list[str]:
    return sorted(p.name for p in directory.glob("*.attempt-*.json"))


def run(tmp_path: Path, fake: FakeOllama, calls: list[MatchingCall] = TWO) -> backends.Summary:
    return run_ollama(fake, calls, context(tmp_path, Clock()))


# --- the happy path and the identity reads -------------------------------------


def test_a_reply_is_saved_with_the_identity_and_the_settings_in_its_provenance(
    tmp_path: Path,
) -> None:
    fake = FakeOllama([ollama_ok('{"0": ["r", [0], "included"]}', load_duration=777)])
    seen: list[bool] = []
    inner = fake.__call__

    def watching(method: str, url: str, body: dict[str, Any] | None, timeout: float) -> HttpReply:
        if url.endswith("/api/chat"):
            seen.append((tmp_path / f"{CALL.request_id}.request.json").is_file())
            assert timeout == 900.0
        return inner(method, url, body, timeout)

    summary = run_ollama(watching, [CALL], context(tmp_path))
    assert (summary.sent, summary.no_reply) == (1, 0)
    assert seen == [True], "the request record is saved before the request is sent"
    assert fake.chat_bodies == [
        ollama_body(
            CALL,
            model="qwen3.5:4b",
            num_ctx=16384,
            num_predict=4096,
            seed=20261207,
            top_k=20,
            top_p=0.95,
            presence_penalty=0,
            think=False,
        )
    ]
    record = store.read_reply(tmp_path, CALL.request_id)
    p = record.provenance
    assert (p.backend, p.requested_model, p.answering_model) == (
        "ollama",
        "qwen3.5:4b",
        "qwen3.5:4b",
    )
    assert p.ollama is not None
    assert (p.ollama.version, p.ollama.model_digest, p.ollama.quantization) == (
        "0.40.17",
        "d" * 64,
        "Q4_K_M",
    )
    assert p.ollama.host == "http://localhost:11434"
    assert (p.ollama.num_ctx, p.ollama.num_predict) == (16384, 4096)
    assert (p.ollama.temperature, p.ollama.seed) == (0, 20261207)
    assert p.ollama.load_duration_ns == 777, "its own field, from the reply's load_duration"
    assert record.reply is not None and record.reply["load_duration"] == 777
    assert view_of(record).text == '{"0": ["r", [0], "included"]}'


def test_identity_is_read_before_the_first_call_and_after_every_call(tmp_path: Path) -> None:
    fake = FakeOllama()
    run(tmp_path, fake)
    chat = [i for i, (_, path) in enumerate(fake.requests) if path == "/api/chat"]
    assert [path for _, path in fake.requests[: chat[0]]] == ["/api/version", "/api/tags"]
    for position in chat:
        # D3 (2026-12-09): `/api/ps` is read right after the answered call, before its reply is saved (the two
        # sizes are in the write-once record); the identity reads follow it, as before.
        assert [path for _, path in fake.requests[position + 1 : position + 4]] == [
            "/api/ps",
            "/api/version",
            "/api/tags",
        ]


def test_the_host_comes_only_from_the_settings_and_is_recorded(tmp_path: Path) -> None:
    settings = Settings.model_validate(
        {
            "anthropic": context(tmp_path).settings.anthropic.model_dump(),
            "ollama": {
                **context(tmp_path).settings.ollama.model_dump(),
                "host": "http://tunnel.test:9",
            },
        }
    )
    urls: list[str] = []
    fake = FakeOllama()

    def spy(method: str, url: str, body: dict[str, Any] | None, timeout: float) -> HttpReply:
        urls.append(url)
        return fake(method, url, body, timeout)

    run_ollama(spy, [CALL], dataclasses.replace(context(tmp_path), settings=settings))
    assert urls and all(u.startswith("http://tunnel.test:9/api/") for u in urls)
    ollama = store.read_reply(tmp_path, CALL.request_id).provenance.ollama
    assert ollama is not None and ollama.host == "http://tunnel.test:9"


def test_resume_skips_saved_replies(tmp_path: Path) -> None:
    run(tmp_path, FakeOllama(), TWO[:1])
    second = FakeOllama()
    summary = run(tmp_path, second)
    assert (summary.sent, summary.skipped) == (1, 1)
    assert len(second.chat_bodies) == 1


# --- D3 (2026-12-09): the sampling options sent and recorded, and /api/ps after each call -------------


def with_settings(tmp_path: Path, **changes: Any) -> backends.Context:
    """A context whose Ollama settings carry these changes (validated again, as the overrides are)."""
    ctx = context(tmp_path)
    ollama = OllamaSettings.model_validate({**ctx.settings.ollama.model_dump(), **changes})
    return dataclasses.replace(ctx, settings=ctx.settings.model_copy(update={"ollama": ollama}))


def test_every_option_the_settings_name_is_in_the_body_and_in_the_provenance(
    tmp_path: Path,
) -> None:
    ctx = with_settings(
        tmp_path, top_k=40, top_p=0.9, presence_penalty=1.5, think=True, num_predict=8192
    )
    fake = FakeOllama()
    run_ollama(fake, [CALL], ctx)
    (body,) = fake.chat_bodies
    assert body["think"] is True
    assert body["options"] == {
        "num_ctx": 16384,
        "num_predict": 8192,
        "temperature": 0,
        "seed": 20261207,
        "top_k": 40,
        "top_p": 0.9,
        "presence_penalty": 1.5,
    }
    part = store.read_reply(tmp_path, CALL.request_id).provenance.ollama
    assert part is not None
    assert (part.top_k, part.top_p, part.presence_penalty, part.think) == (40, 0.9, 1.5, True)
    assert (part.num_predict, part.temperature) == (8192, 0)
    request = load(RequestRecord, (tmp_path / f"{CALL.request_id}.request.json").read_bytes())
    assert request.body == body, "the request record is the body as sent"


def test_the_default_settings_send_d3s_values_and_record_them(tmp_path: Path) -> None:
    fake = FakeOllama()
    run(tmp_path, fake, TWO[:1])
    (body,) = fake.chat_bodies
    assert body["think"] is False
    assert {k: body["options"][k] for k in ("top_k", "top_p", "presence_penalty")} == {
        "top_k": 20,
        "top_p": 0.95,
        "presence_penalty": 0,
    }
    part = store.read_reply(tmp_path, TWO[0].request_id).provenance.ollama
    assert part is not None and (part.top_k, part.top_p, part.presence_penalty) == (20, 0.95, 0)
    assert part.think is False


def test_api_ps_is_read_after_the_answered_call_and_its_sizes_are_recorded(tmp_path: Path) -> None:
    fake = FakeOllama()
    fake.ps_size, fake.ps_size_vram = 5_000_000_000, 4_000_000_000
    saved_when_read: list[bool] = []
    inner = fake.__call__

    def watching(method: str, url: str, body: dict[str, Any] | None, timeout: float) -> HttpReply:
        if url.endswith("/api/ps"):
            assert method == "GET" and body is None and timeout == backends.PS_TIMEOUT_SECONDS
            saved_when_read.append((tmp_path / f"{CALL.request_id}.reply.json").is_file())
        return inner(method, url, body, timeout)

    run_ollama(watching, [CALL], context(tmp_path))
    assert saved_when_read == [False], (
        "read while the model is loaded, before the write-once record"
    )
    paths = [path for _, path in fake.requests]
    assert paths.index("/api/chat") < paths.index("/api/ps") < len(paths)
    part = store.read_reply(tmp_path, CALL.request_id).provenance.ollama
    assert part is not None
    assert (part.size_bytes, part.size_vram_bytes) == (5_000_000_000, 4_000_000_000)


def test_api_ps_is_read_once_per_answered_call_and_matches_the_model_by_name_or_model(
    tmp_path: Path,
) -> None:
    fake = FakeOllama()
    run(tmp_path, fake)
    assert [path for _, path in fake.requests].count("/api/ps") == 2
    assert (
        backends.read_memory(fake, "http://localhost:11434", "qwen3.5:4b").size_bytes
        == 4_000_000_000
    )
    only_model_key = HttpReply(
        200,
        json.dumps({"models": [{"model": "x:1", "size": 7, "size_vram": 6}]}).encode(),
    )
    assert backends.read_memory(
        lambda *_: only_model_key, "http://h", "x:1"
    ) == backends.MemoryReading(7, 6, None)


@pytest.mark.parametrize(
    ("ps", "listed", "words"),
    [
        (HttpFailure("connection refused"), True, "did not answer"),
        (HttpReply(500, b"boom"), True, "HTTP 500"),
        (HttpReply(200, b"not json"), True, "could not be read"),
        (HttpReply(200, b'{"models": [{"name": "qwen3.5:4b"}]}'), True, "without usable size"),
        (
            HttpReply(200, b'{"models": [{"name": "qwen3.5:4b", "size": true, "size_vram": 1}]}'),
            True,
            "without usable",
        ),
        (
            HttpReply(200, b'{"models": [{"name": "qwen3.5:4b", "size": -1, "size_vram": 1}]}'),
            True,
            "without usable",
        ),
        (None, False, "does not list"),
    ],
    ids=["refused", "500", "not-json", "no-sizes", "bool-size", "negative", "model-not-listed"],
)
def test_a_failed_api_ps_read_is_none_and_never_stops_the_run_and_is_said_once(
    tmp_path: Path, ps: Any, listed: bool, words: str
) -> None:
    fake = FakeOllama()
    fake.ps, fake.ps_listed = ps, listed
    said: list[str] = []
    ctx = dataclasses.replace(context(tmp_path), say=said.append)
    summary = run_ollama(fake, TWO, ctx)
    assert (summary.sent, summary.no_reply) == (2, 0), "the run went on"
    for call in TWO:
        record = store.read_reply(tmp_path, call.request_id)
        assert record.outcome == "reply"
        part = record.provenance.ollama
        assert part is not None and (part.size_bytes, part.size_vram_bytes) == (None, None)
        assert part.top_k == 20, "the rest of the provenance is intact"
    assert len(said) == 1 and words in said[0] and said[0].startswith("note:"), said
    assert [path for _, path in fake.requests].count("/api/ps") == 2, "every call still tries"


def test_a_no_reply_record_has_no_sizes(tmp_path: Path) -> None:
    fake = FakeOllama([HttpFailure("down")])
    with pytest.raises(RunStopped):
        run_ollama(fake, [CALL], context(tmp_path))
    assert "/api/ps" not in [path for _, path in fake.requests], "nothing answered, nothing read"
    for _ in range(3):
        with pytest.raises(RunStopped):
            run_ollama(FakeOllama([HttpFailure("down")]), [CALL], context(tmp_path))
    part = store.read_reply(tmp_path, CALL.request_id).provenance.ollama
    assert part is not None and (part.size_bytes, part.size_vram_bytes) == (None, None)
    assert part.top_k == 20 and part.think is False, "the options sent are recorded even so"


# --- identity changes ---------------------------------------------------------


def change_version(fake: FakeOllama) -> None:
    fake.version = "0.41.0"


def change_digest(fake: FakeOllama) -> None:
    fake.digest = "e" * 64


def change_quantization(fake: FakeOllama) -> None:
    fake.quantization = "Q8_0"


@pytest.mark.parametrize(
    "change",
    [change_version, change_digest, change_quantization],
    ids=["version", "digest", "quantization"],
)
def test_a_change_mid_run_stops_the_run_with_the_reply_already_saved(
    tmp_path: Path, change: Callable[[FakeOllama], None]
) -> None:
    fake = FakeOllama()
    fake.after_chat = change
    with pytest.raises(OllamaChanged, match="during the run"):
        run(tmp_path, fake)
    assert len(fake.chat_bodies) == 1, "the second request was never sent"
    assert store.saved_replies(tmp_path) == {TWO[0].request_id}, "the reply received is saved first"


def test_a_resumed_run_compares_with_the_saved_records_before_any_call(tmp_path: Path) -> None:
    run(tmp_path, FakeOllama(), TWO[:1])
    changed = FakeOllama()
    changed.version = "0.41.0"
    with pytest.raises(OllamaChanged, match="since this run's saved replies"):
        run(tmp_path, changed)
    assert changed.chat_bodies == []


def test_a_resumed_run_with_the_same_identity_goes_on(tmp_path: Path) -> None:
    run(tmp_path, FakeOllama(), TWO[:1])
    assert run(tmp_path, FakeOllama()).sent == 1


def test_saved_replies_that_already_disagree_stop_the_run(tmp_path: Path) -> None:
    for call, version in zip(TWO, ("0.40.17", "0.40.16"), strict=True):
        record = reply_record(call, "ollama")
        assert record.provenance.ollama is not None
        ollama = record.provenance.ollama.model_copy(update={"version": version})
        store.save_reply(
            tmp_path,
            ReplyRecord(
                request_id=record.request_id,
                outcome="reply",
                reply=record.reply,
                provenance=record.provenance.model_copy(update={"ollama": ollama}),
            ),
        )
    third = FakeOllama()
    with pytest.raises(OllamaChanged, match="disagree"):
        run_ollama(third, [a_call("NCT00000003")], context(tmp_path))
    assert third.chat_bodies == []


# --- transport failures --------------------------------------------------------


@pytest.mark.parametrize(
    "failure",
    [
        HttpFailure("[Errno 111] Connection refused"),
        HttpReply(500, b"internal"),
        HttpReply(503, b""),
        HttpReply(200, b"<html>not json</html>"),
        HttpReply(200, json.dumps({"error": "model runner has unexpectedly stopped"}).encode()),
    ],
    ids=["refused", "500", "503", "not json", "error body"],
)
def test_a_transport_failure_is_an_attempt_file_and_a_stop_with_no_retry(
    tmp_path: Path, failure: HttpFailure | HttpReply
) -> None:
    fake = FakeOllama([failure])
    with pytest.raises(RunStopped, match="Restart Ollama and run again"):
        run(tmp_path, fake)
    assert len(fake.chat_bodies) == 1, "no retry in-process"
    assert attempt_files(tmp_path) == [f"{TWO[0].request_id}.attempt-1.json"]
    assert store.saved_replies(tmp_path) == set()


def test_the_next_start_retries_the_same_call_and_the_fourth_failure_writes_no_reply(
    tmp_path: Path,
) -> None:
    for n in range(1, 5):
        fake = FakeOllama([HttpFailure("down")])
        with pytest.raises(RunStopped):
            run(tmp_path, fake)
        assert store.attempt_count(tmp_path, TWO[0].request_id) == n
        assert fake.chat_bodies[0]["messages"][1]["content"] == TWO[0].user, (
            "the same call each time"
        )
        assert (TWO[0].request_id in store.saved_replies(tmp_path)) == (n == 4)
    record = store.read_reply(tmp_path, TWO[0].request_id)
    assert (record.outcome, record.reply) == ("no reply", None)
    assert record.provenance.attempts == 4 and record.provenance.answering_model is None
    assert (
        record.provenance.ollama is not None and record.provenance.ollama.load_duration_ns is None
    )
    assert view_of(record).stop == "no reply"
    # The restart after that carries on with the second call.
    after = FakeOllama()
    summary = run(tmp_path, after)
    assert (summary.sent, summary.skipped) == (1, 1)


def test_a_restart_that_finds_the_attempts_used_up_writes_no_reply_without_calling(
    tmp_path: Path,
) -> None:
    for n in (1, 2, 3, 4):
        store.save_attempt(
            tmp_path,
            AttemptRecord(
                request_id=CALL.request_id,
                n=n,
                utc="2026-12-07T16:04:05Z",
                error_type="HttpFailure",
                message="x",
                status_code=None,
                batch_id=None,
            ),
        )
    fake = FakeOllama()
    summary = run(tmp_path, fake, [CALL])
    assert fake.chat_bodies == [] and summary.no_reply == 1
    assert store.read_reply(tmp_path, CALL.request_id).outcome == "no reply"


def test_an_unreachable_server_stops_before_any_request_is_written(tmp_path: Path) -> None:
    def down(method: str, url: str, body: dict[str, Any] | None, timeout: float) -> HttpReply:
        raise HttpFailure("[Errno 111] Connection refused")

    with pytest.raises(RunStopped, match="Restart Ollama"):
        run_ollama(down, [CALL], context(tmp_path))
    # Step 6b: `run.json` is written before the identity read, so the folder holds it and nothing else.
    assert [p.name for p in tmp_path.iterdir()] == ["run.json"]


def test_a_model_the_server_does_not_list_stops_the_run(tmp_path: Path) -> None:
    fake = FakeOllama()
    fake.tags_listed = False
    with pytest.raises(RunStopped, match=r"qwen3\.5:4b"):
        run(tmp_path, fake)
    assert fake.chat_bodies == []


# --- a refusal, a mismatch, the guard -------------------------------------------


def test_an_http_400_is_a_rejection_with_an_attempt_and_no_reply_record(tmp_path: Path) -> None:
    fake = FakeOllama([HttpReply(400, b'{"error":"prompt is longer than the context length"}')])
    with pytest.raises(RequestRejected, match="400"):
        run(tmp_path, fake)
    assert len(fake.chat_bodies) == 1
    assert store.saved_replies(tmp_path) == set()
    record = load(AttemptRecord, (tmp_path / f"{TWO[0].request_id}.attempt-1.json").read_bytes())
    assert record.status_code == 400


# (a2)'s refusal text, copied from docs/phases/evidence/phase-1/ollama-truncation.md: the plain body's error.
A2_ERROR = (
    "the prompt is longer than the context length currently available to the model; shorten the prompt, "
    "adjust the context length in settings, or use a model with a longer context length"
)


def test_an_over_long_prompt_is_refused_with_an_attempt_and_no_reply_and_the_run_stops(
    tmp_path: Path,
) -> None:
    """His rule, 2026-12-07 (the check for a prompt longer than the window): the body asks for
    `truncate: false`, and Ollama 0.40.17's 400 (a2) is an attempt record and `RequestRejected`, never a
    scored reply."""
    fake = FakeOllama([HttpReply(400, json.dumps({"error": A2_ERROR}).encode())])
    with pytest.raises(RequestRejected, match="Ollama refused the request"):
        run(tmp_path, fake)
    assert len(fake.chat_bodies) == 1, "the run stopped: the second call was never sent"
    assert fake.chat_bodies[0]["truncate"] is False
    assert store.saved_replies(tmp_path) == set()
    assert not list(tmp_path.glob("*.reply.json")), "no reply file of any kind"
    record = load(AttemptRecord, (tmp_path / f"{TWO[0].request_id}.attempt-1.json").read_bytes())
    assert record.status_code == 400 and "longer than the context length" in record.message


def test_a_model_mismatch_is_saved_then_raised_and_never_parsed(tmp_path: Path) -> None:
    fake = FakeOllama([ollama_ok(model="qwen3:14b")])
    with pytest.raises(ModelMismatch, match="qwen3:14b"):
        run(tmp_path, fake)
    assert len(fake.chat_bodies) == 1
    record = store.read_reply(tmp_path, TWO[0].request_id)
    assert record.provenance.answering_model == "qwen3:14b"
    with pytest.raises(ModelMismatch):
        view_of(record)


def test_a_reply_that_stopped_for_length_is_saved_as_the_arms_answer_and_not_retried(
    tmp_path: Path,
) -> None:
    fake = FakeOllama([ollama_ok("cut", done_reason="length")])
    run(tmp_path, fake, [CALL])
    assert len(fake.chat_bodies) == 1
    assert view_of(store.read_reply(tmp_path, CALL.request_id)).stop == "cut off"


def test_a_patient_outside_trec_2021_is_refused_before_any_request(tmp_path: Path) -> None:
    fake = FakeOllama()
    with pytest.raises(Refused, match="sigir-20141"):
        run(tmp_path, fake, [CALL, a_call("NCT00000002", patient="sigir-20141")])
    assert fake.requests == [] and list(tmp_path.iterdir()) == []


# --- the real HTTP function, against a throwaway server on 127.0.0.1 -------------


class _Handler(http.server.BaseHTTPRequestHandler):
    def _send(self, status: int, body: bytes) -> None:
        self.send_response(status)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        self._send(200, b'{"version": "x"}') if self.path == "/ok" else self._send(404, b"nope")

    def do_POST(self) -> None:
        length = int(self.headers["Content-Length"])
        echoed = self.rfile.read(length)
        self._send(400, b'{"error": "bad"}') if self.path == "/bad" else self._send(200, echoed)

    def log_message(self, format: str, *args: object) -> None:
        pass


def test_urllib_http_returns_error_statuses_as_replies_and_refusals_as_failures() -> None:
    server = http.server.HTTPServer(("127.0.0.1", 0), _Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        assert backends.urllib_http("GET", f"{base}/ok", None, 5) == HttpReply(
            200, b'{"version": "x"}'
        )
        assert backends.urllib_http("GET", f"{base}/missing", None, 5) == HttpReply(404, b"nope")
        assert backends.urllib_http("POST", f"{base}/bad", {"a": 1}, 5).status == 400
        echoed = backends.urllib_http("POST", f"{base}/echo", {"é": 1}, 5)
        assert json.loads(echoed.body) == {"é": 1}
    finally:
        server.shutdown()
        server.server_close()
    with pytest.raises(HttpFailure):
        backends.urllib_http("GET", f"{base}/ok", None, 5)  # the server is gone: connection refused


# --- the window check: prompt_eval_count + eval_count >= num_ctx --------------------
#
# His rule, 2026-12-07 (the evidence file's last section). `prompt_eval_count` already includes the cached
# part (fact 3), so there is no cache arithmetic. The numbers below are the evidence file's own.


def window_settings(tmp_path: Path, num_ctx: int, num_predict: int = 600) -> backends.Context:
    base = context(tmp_path)
    settings = Settings.model_validate(
        {
            "anthropic": base.settings.anthropic.model_dump(),
            "ollama": {
                **base.settings.ollama.model_dump(),
                "num_ctx": num_ctx,
                "num_predict": num_predict,
            },
        }
    )
    return dataclasses.replace(base, settings=settings)


def counted(prompt: Any, generated: Any, **changes: Any) -> dict[str, Any]:
    return ollama_ok("{}", prompt_eval_count=prompt, eval_count=generated, **changes)


def test_an_a3_shaped_reply_is_saved_raw_and_then_stops_the_run(tmp_path: Path) -> None:
    """(a3): 1,783 + 265 at num_ctx 2,048, `done_reason: length`: the window ended it, not `num_predict`."""
    fake = FakeOllama([counted(1783, 265, done_reason="length")])
    with pytest.raises(WindowFilled) as stopped:
        run_ollama(fake, TWO, window_settings(tmp_path, 2048))
    message = str(stopped.value)
    for expected in (TWO[0].request_id, "1783", "265", "2048", "the settings"):
        assert expected in message, expected
    assert len(fake.chat_bodies) == 1, "the run stopped: the second call was never sent"
    # Raw first, always: the reply is saved, exactly as it came back, before the check ran.
    record = store.read_reply(tmp_path, TWO[0].request_id)
    assert record.reply is not None
    assert (record.reply["prompt_eval_count"], record.reply["eval_count"]) == (1783, 265)
    assert record.reply["done_reason"] == "length"
    assert isinstance(stopped.value, NotAnAnswer), (
        "a NotAnAnswer, not a RunStopped: RunStopped means 'run it again to resume', and a run that "
        "stopped on a window-filled reply cannot be resumed (step 6b)"
    )
    assert not isinstance(stopped.value, RunStopped)


def test_a_b_shaped_reply_with_a_cached_prefix_passes(tmp_path: Path) -> None:
    """(b): 1,537 prompt tokens, 1,533 cached, at 16,384: the cache does not shorten `prompt_eval_count`."""
    fake = FakeOllama([counted(1537, 1, prompt_eval_cached_count=1533)])
    summary = run_ollama(fake, [CALL], context(tmp_path))
    assert (summary.sent, summary.no_reply) == (1, 0)
    assert store.read_reply(tmp_path, CALL.request_id).outcome == "reply"


def test_a_normal_reply_passes(tmp_path: Path) -> None:
    """The live call of step 5: 1,537 + 1,761 at num_ctx 16,384."""
    assert run_ollama(FakeOllama([counted(1537, 1761)]), [CALL], context(tmp_path)).sent == 1


@pytest.mark.parametrize(
    ("prompt", "generated", "stops"),
    [
        (1000, 15384, True),  # the sum is exactly num_ctx
        (1000, 15383, False),  # one below
        (1000, 15385, True),  # one above
        (16384, 0, True),  # a prompt that is the whole window
    ],
    ids=["exactly", "one-below", "one-above", "prompt-only"],
)
def test_the_boundary_is_the_sum_reaching_num_ctx(
    tmp_path: Path, prompt: int, generated: int, stops: bool
) -> None:
    fake = FakeOllama([counted(prompt, generated)])
    if stops:
        with pytest.raises(WindowFilled):
            run_ollama(fake, [CALL], context(tmp_path))
    else:
        assert run_ollama(fake, [CALL], context(tmp_path)).sent == 1
    assert store.read_reply(tmp_path, CALL.request_id).outcome == "reply", "saved either way"


def test_the_window_is_the_settings_num_ctx_not_a_fixed_number(tmp_path: Path) -> None:
    reply = counted(1783, 265)  # 2,048
    assert run_ollama(FakeOllama([reply]), [CALL], context(tmp_path)).sent == 1  # fits 16,384
    other = tmp_path / "small"
    other.mkdir()
    with pytest.raises(WindowFilled):
        run_ollama(FakeOllama([reply]), [CALL], window_settings(other, 2048))


def drop(reply: dict[str, Any], key: str) -> dict[str, Any]:
    return {k: v for k, v in reply.items() if k != key}


@pytest.mark.parametrize(
    "reply",
    [
        drop(counted(10, 5), "prompt_eval_count"),
        drop(counted(10, 5), "eval_count"),
        counted(None, 5),
        counted(10, None),
        counted("10", 5),
        counted(10, 5.0),
        counted(-1, 5),
        counted(10, -5),
        counted(True, 5),
    ],
    ids=[
        "no-prompt-count",
        "no-eval-count",
        "prompt-null",
        "eval-null",
        "prompt-string",
        "eval-float",
        "prompt-negative",
        "eval-negative",
        "prompt-bool",
    ],
)
def test_a_reply_missing_either_count_stops_the_run_as_an_instrument_fault(
    tmp_path: Path, reply: dict[str, Any]
) -> None:
    fake = FakeOllama([reply])
    with pytest.raises(WindowUnknown, match="needs both as whole numbers") as stopped:
        run(tmp_path, fake)
    assert TWO[0].request_id in str(stopped.value)
    assert isinstance(stopped.value, NotAnAnswer) and not isinstance(stopped.value, RunStopped)
    assert not isinstance(stopped.value, WindowFilled)
    assert len(fake.chat_bodies) == 1
    assert store.read_reply(tmp_path, TWO[0].request_id).outcome == "reply", "saved first, raw"


@pytest.mark.parametrize(
    ("asked", "listed", "found"),
    [
        ("nc-model", "nc-model:latest", True),
        ("nc-model:latest", "nc-model:latest", True),
        ("nc-model", "nc-model", True),
        ("nc-model", "nc-model:q8", False),
        ("nc-model:q8", "nc-model:latest", False),
    ],
)
def test_a_model_name_with_no_tag_means_latest(asked: str, listed: str, found: bool) -> None:
    """``eval-v1.toml`` names the exported model without a tag; ``/api/tags`` and ``/api/ps`` list it with."""
    fake = FakeOllama()
    fake.model = listed
    if found:
        assert backends.read_identity(fake, "http://h", asked).model_digest == fake.digest
        assert backends.read_memory(fake, "http://h", asked).problem is None
    else:
        with pytest.raises(RunStopped):
            backends.read_identity(fake, "http://h", asked)
        assert backends.read_memory(fake, "http://h", asked).problem is not None
