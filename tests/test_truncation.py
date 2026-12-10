"""Step 6's measuring code, offline (Phase 1 IMPLEMENTATION doc §7). The truncation check itself is not built.

A fake server answers ``/api/chat`` with a ``prompt_eval_count`` proportional to the prompt's length, so the
sizing loop and the measurement's shape are tested with no Ollama and no network. The measurement that matters
(what the real 0.40.17 does) is in ``docs/phases/evidence/phase-1/ollama-truncation.md``.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from nightingale_coxcomb.instrument.request_body import ollama_body
from nightingale_coxcomb.run import backends, cli, truncation
from nightingale_coxcomb.run.backends import HttpFailure, HttpReply
from nightingale_coxcomb.run.records import OllamaSettings
from tests import inputs
from tests.fake_backends import FakeOllama
from tests.runs import SETTINGS, a_call

OLLAMA: OllamaSettings = SETTINGS.ollama


class Proportional(FakeOllama):
    """Answers ``/api/chat`` with a prompt count of one token per four characters of the prompt."""

    def __init__(self, chat_status: int = 200) -> None:
        super().__init__()
        self.chat_status = chat_status
        self.loaded_ctx = 0

    def __call__(
        self, method: str, url: str, body: dict[str, Any] | None, timeout: float
    ) -> HttpReply:
        if url.endswith("/api/ps"):
            # As 0.40.17 does: a window below 2,048 is raised to 2,048.
            models = [{"name": OLLAMA.model, "context_length": max(2048, self.loaded_ctx)}]
            return HttpReply(200, json.dumps({"models": models}).encode())
        if not url.endswith("/api/chat"):
            return super().__call__(method, url, body, timeout)
        assert body is not None
        self.chat_bodies.append(body)
        self.loaded_ctx = body["options"]["num_ctx"]
        if self.chat_status != 200:
            return HttpReply(
                self.chat_status, b'{"error": "prompt is longer than the context length"}'
            )
        chars = sum(len(m["content"]) for m in body["messages"])
        reply = {
            "model": OLLAMA.model,
            "message": {"role": "assistant", "content": "x"},
            "done": True,
            "done_reason": "length" if body["options"]["num_predict"] < 100 else "stop",
            "prompt_eval_count": chars // 4,
            "prompt_eval_cached_count": 0,
            "eval_count": body["options"]["num_predict"],
            "load_duration": 5,
        }
        return HttpReply(200, json.dumps(reply).encode())


def calls() -> list:  # type: ignore[type-arg]
    return [
        a_call("NCT00000001"),
        a_call("NCT00000001", "exclusion"),
        a_call("NCT00000002"),
    ]


def test_chat_keeps_the_fields_the_rule_depends_on() -> None:
    probe = truncation.chat(Proportional(), OLLAMA, a_call(), label="x", num_predict=7)
    assert (probe.status, probe.error) == (200, None)
    assert probe.num_ctx == 16384 and probe.num_predict == 7
    assert probe.eval_count == 7 and probe.done_reason == "length"
    assert probe.prompt_eval_cached_count == 0 and probe.cache_keys == ("prompt_eval_cached_count",)
    assert "prompt_eval_count" in probe.response_keys and probe.load_duration_ns == 5
    assert probe.effective_ctx == 16384


def test_the_effective_window_is_read_from_the_server_not_assumed_from_the_request() -> None:
    probe = truncation.chat(Proportional(), OLLAMA, a_call(), label="x", num_ctx=1024)
    assert (probe.num_ctx, probe.effective_ctx) == (1024, 2048)


def test_chat_returns_an_error_status_and_its_body_instead_of_raising() -> None:
    probe = truncation.chat(Proportional(400), OLLAMA, a_call(), label="x")
    assert (
        probe.status == 400 and probe.error is not None and "longer than the context" in probe.error
    )
    assert probe.prompt_eval_count is None and probe.response_keys == ("error",)


def test_chat_returns_a_connection_failure_as_a_probe_with_no_status() -> None:
    def down(method: str, url: str, body: dict[str, Any] | None, timeout: float) -> HttpReply:
        raise HttpFailure("refused")

    probe = truncation.chat(down, OLLAMA, a_call(), label="x")
    assert probe.status is None and probe.error == "refused"


def test_extra_fields_go_where_they_are_told_and_nowhere_else() -> None:
    fake = Proportional()
    truncation.chat(fake, OLLAMA, a_call(), label="x", fields={"shift": False})
    truncation.chat(fake, OLLAMA, a_call(), label="x", option_fields={"truncate": False})
    plain = ollama_body(
        a_call(),
        model=OLLAMA.model,
        num_ctx=OLLAMA.num_ctx,
        num_predict=OLLAMA.num_predict,
        seed=OLLAMA.seed,
        top_k=OLLAMA.top_k,
        top_p=OLLAMA.top_p,
        presence_penalty=OLLAMA.presence_penalty,
        think=OLLAMA.think,
    )
    assert fake.chat_bodies[0] == {**plain, "shift": False}
    assert fake.chat_bodies[1] == {**plain, "options": {**plain["options"], "truncate": False}}


def test_the_sizing_loop_makes_a_prompt_of_about_the_target_from_the_calls_own_text() -> None:
    call = a_call()
    fake = Proportional()
    user, probe = truncation.size_overlong_user(fake, OLLAMA, call, target_tokens=2048)
    assert abs(probe.prompt_eval_count - 2048) <= 0.05 * 2048  # type: ignore[operator]
    assert user.startswith(call.user[:50]) and len(user) > len(call.user)
    assert probe.num_ctx == 16384 and probe.num_predict == 1, (
        "calibrated in a big window, one token out"
    )


def test_the_measurement_runs_every_variant_with_the_designed_bodies() -> None:
    fake = Proportional()
    said: list[str] = []
    results = truncation.measure_ollama(fake, OLLAMA, calls(), say=said.append)

    labels = [
        "as ollama_body builds it",
        "truncate=false (top level)",
        "shift=false (top level)",
        "truncate=false and shift=false (top level)",
        "truncate=false (in options)",
        "shift=false (in options)",
        "both false (in options)",
    ]
    for name, requested, target in (("a", 1024, 2048), ("a2", 2048, 4096)):
        variants = results[f"{name}_variants"]
        assert [v["label"] for v in variants] == labels
        assert all(v["num_ctx"] == requested and v["num_predict"] == 16 for v in variants)
        assert variants[1]["fields"] == {"truncate": False}
        assert variants[3]["fields"] == {"truncate": False, "shift": False}
        assert variants[5]["fields"] == {"options.shift": False}
        # The prompt really is about twice the requested window.
        assert abs(results[f"{name}_calibration"]["prompt_eval_count"] - target) <= 0.05 * target
    assert {v["effective_ctx"] for v in results["a_variants"]} == {2048}, "1,024 is raised to 2,048"

    near = results["a3_variants"]
    assert [v["label"] for v in near] == labels[:4]
    assert all(v["num_ctx"] == 2048 and v["num_predict"] == 600 for v in near)
    assert abs(results["a3_calibration"]["prompt_eval_count"] - 1800) <= 0.05 * 1800

    first, second = results["b_twice"]
    assert (first["num_ctx"], second["num_ctx"]) == (16384, 16384)
    assert first["prompt_eval_count"] == second["prompt_eval_count"]
    assert results["b_other_call"]["label"].startswith("other call")

    assert (
        results["d_reply_cap"]["num_predict"] == 64
        and results["d_reply_cap"]["done_reason"] == "length"
    )

    largest = max(calls(), key=lambda c: len(c.system) + len(c.user))
    assert results["largest_call"]["request_id"] == largest.request_id
    assert results["e_largest"]["num_ctx"] == 16384 and results["e_largest"]["num_predict"] == 1
    assert results["identity"] == {
        "version": "0.40.17",
        "model_digest": "d" * 64,
        "quantization": "Q4_K_M",
    }
    assert any(line.startswith("(e)") for line in said)


def test_the_command_writes_the_measurements_and_exits_zero(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake = Proportional()
    monkeypatch.setattr(cli, "all_trec_calls", calls)
    monkeypatch.setattr(backends, "urllib_http", fake)
    out = tmp_path / "out" / "m.json"
    assert cli.main(["measure-ollama", "--out", str(out)]) == cli.EXIT_OK
    assert set(json.loads(out.read_text())) >= {"a_variants", "b_twice", "d_reply_cap", "e_largest"}


def test_the_command_says_so_and_exits_two_when_ollama_is_not_answering(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def down(method: str, url: str, body: dict[str, Any] | None, timeout: float) -> HttpReply:
        raise HttpFailure("refused")

    monkeypatch.setattr(cli, "all_trec_calls", calls)
    monkeypatch.setattr(backends, "urllib_http", down)
    assert cli.main(["measure-ollama", "--out", str(tmp_path / "m.json")]) == cli.EXIT_ERROR
    assert "COULD NOT RUN" in capsys.readouterr().err
    assert not (tmp_path / "m.json").exists()


def test_an_unknown_command_is_refused() -> None:
    with pytest.raises(SystemExit) as stop:
        cli.main(["standard"])
    assert stop.value.code == 2


def test_every_trec_call_is_built_both_kinds_in_sorted_order() -> None:
    """Reads the pinned inputs: skipped in CI by name, never locally."""
    inputs.require("trec2021-queries", "trec2021-retrieved-trials", "nltk-punkt-tab")
    built = cli.all_trec_calls()
    assert len(built) == 2 * 15437
    assert [c.kind for c in built[:4]] == ["inclusion", "exclusion", "inclusion", "exclusion"]
    assert built[0].patient_id < built[-1].patient_id
    assert len({c.request_id for c in built}) == len(built)
