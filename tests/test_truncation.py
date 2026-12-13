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

from nightingale_coxcomb.instrument import request_builder
from nightingale_coxcomb.instrument.request_body import ollama_body
from nightingale_coxcomb.run import backends, cli, truncation
from nightingale_coxcomb.run.backends import HttpFailure, HttpReply
from nightingale_coxcomb.run.records import (
    NotAnAnswer,
    OllamaSettings,
    WindowFilled,
    WindowUnknown,
    check_reply,
    window_state,
)
from tests import inputs
from tests.fake_backends import FakeOllama
from tests.runs import SETTINGS, TREC_ID, a_call, counted_ollama_record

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


# *Added 2026-12-13:* the 0.40.22 proof's first run read no window, because /api/ps lists the untagged name as
# ":latest" and this matched exactly.
def test_an_untagged_model_finds_its_latest_entry_in_api_ps() -> None:
    untagged = OLLAMA.model_copy(update={"model": "nc-model"})
    http = Proportional()
    original = http.__call__

    def listed_as_latest(method: str, url: str, body: Any, timeout: float) -> Any:
        if url.endswith("/api/ps"):
            models = [
                {"name": "nc-model:latest", "model": "nc-model:latest", "context_length": 16384}
            ]
            return HttpReply(200, json.dumps({"models": models}).encode())
        return original(method, url, body, timeout)

    assert truncation.effective_context(listed_as_latest, untagged) == 16384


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


# --- the proof call (Phase 2 step 6, IMPLEMENTATION doc §10.3) ---------------------------------------------


def test_the_proof_call_records_what_ollama_did_and_the_window_check_passes() -> None:
    fake, said = Proportional(), []  # type: ignore[var-annotated]
    call = a_call("NCT00000009", "exclusion")
    result = truncation.prove(fake, OLLAMA, call, say=said.append)
    assert result["request_id"] == call.request_id and result["criterion_count"] == 2
    assert result["refused"] is False and result["window_check"] == "ok"
    assert result["prompt_eval_count"] == (len(call.system) + len(call.user)) // 4
    assert (result["eval_count"], result["done_reason"]) == (OLLAMA.num_predict, "stop")
    assert (result["num_ctx"], result["num_predict"]) == (OLLAMA.num_ctx, OLLAMA.num_predict)
    assert result["probe"]["status"] == 200 and result["chars"] == len(call.system) + len(call.user)
    (body,) = fake.chat_bodies
    assert body["options"]["num_ctx"] == OLLAMA.num_ctx and body["truncate"] is False
    assert any("(f) the proof call" in line for line in said)


def test_the_proof_call_records_a_refusal_and_does_not_raise() -> None:
    result = truncation.prove(Proportional(400), OLLAMA, a_call(), say=lambda _line: None)
    assert result["refused"] is True and result["window_check"] == "no reply"
    assert result["prompt_eval_count"] is None and result["eval_count"] is None
    assert "longer than the context" in result["probe"]["error"]


def test_the_proof_call_records_an_unanswered_connection() -> None:
    def down(method: str, url: str, body: dict[str, Any] | None, timeout: float) -> HttpReply:
        raise HttpFailure("refused")

    result = truncation.prove(down, OLLAMA, a_call(), say=lambda _line: None)
    assert result["refused"] is False and result["window_check"] == "no reply"
    assert result["probe"]["status"] is None


def test_the_proof_call_reports_a_reply_that_filled_the_window() -> None:
    small = OLLAMA.model_copy(update={"num_ctx": 2048, "num_predict": 4096})
    result = truncation.prove(Proportional(), small, a_call(), say=lambda _line: None)
    assert result["window_check"] == "filled"  # prompt + 4,096 reached the 2,048 window


def test_the_proof_call_reports_counts_it_cannot_read() -> None:
    def odd(method: str, url: str, body: dict[str, Any] | None, timeout: float) -> HttpReply:
        if url.endswith("/api/chat"):
            return HttpReply(200, json.dumps({"model": "m", "message": {"content": "x"}}).encode())
        return HttpReply(404, b"{}")

    result = truncation.prove(odd, OLLAMA, a_call(), say=lambda _line: None)
    assert result["refused"] is False and result["window_check"] == "unknown"


@pytest.mark.parametrize(
    ("prompt", "generated", "num_ctx", "state"),
    [
        (100, 50, 16384, "ok"),
        (100, 16284, 16384, "filled"),  # exactly the window: the same >= rule
        (100, 16283, 16384, "ok"),
        (None, 50, 16384, "unknown"),
        (100, None, 16384, "unknown"),
        (True, 5, 16384, "unknown"),
        (-1, 5, 16384, "unknown"),
        ("100", 5, 16384, "unknown"),
    ],
)
def test_the_window_state_is_the_verdict_check_reply_gives(
    prompt: Any, generated: Any, num_ctx: int, state: str
) -> None:
    call = a_call()
    record = counted_ollama_record(call, prompt, generated, num_ctx=num_ctx)
    assert record.reply is not None
    assert window_state(record.reply, num_ctx) == state
    expected = {"ok": None, "filled": WindowFilled, "unknown": WindowUnknown}[state]
    if expected is None:
        check_reply(record)
    else:
        with pytest.raises(expected):
            check_reply(record)
    assert issubclass(WindowFilled, NotAnAnswer)


def test_the_measurement_sends_the_proof_call_last_and_only_when_asked() -> None:
    plain = Proportional()
    assert "proof_call" not in truncation.measure_ollama(
        plain, OLLAMA, calls(), say=lambda _l: None
    )
    proof = a_call("NCT00000077")
    fake = Proportional()
    results = truncation.measure_ollama(
        fake, OLLAMA, calls(), say=lambda _line: None, proof_call=proof
    )
    assert results["proof_call"]["request_id"] == proof.request_id
    assert fake.chat_bodies[-1]["messages"][1]["content"] == proof.user
    assert fake.chat_bodies[-1]["options"]["num_predict"] == OLLAMA.num_predict
    assert results["e_largest"]["num_predict"] == 1, "(e) still ran before it"
    assert len(fake.chat_bodies) == len(plain.chat_bodies) + 1


# --- the command's new options -------------------------------------------------------------------------


def settings_file(tmp_path: Path, **ollama: Any) -> Path:
    text = (ROOT / "benchmark/settings/skeleton.toml").read_text(encoding="utf-8")
    for key, value in ollama.items():
        lines = [
            f"{key} = {json.dumps(value)}" if line.startswith(f"{key} =") else line
            for line in text.splitlines()
        ]
        text = "\n".join(lines) + "\n"
    path = tmp_path / "chosen.toml"
    path.write_text(text, encoding="utf-8")
    return path


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def measuring(monkeypatch: pytest.MonkeyPatch) -> Proportional:
    fake = Proportional()
    fake.model = "nc-qwen3.5-4b-base:latest"
    monkeypatch.setattr(cli, "all_trec_calls", calls)
    monkeypatch.setattr(backends, "urllib_http", fake)
    monkeypatch.setattr(request_builder, "load_trec_patient_ids", lambda: frozenset({TREC_ID}))
    return fake


def test_the_options_choose_the_settings_the_model_and_the_reply_cap_and_name_the_proof_call(
    tmp_path: Path, measuring: Proportional
) -> None:
    out = tmp_path / "proof.json"
    chosen = settings_file(tmp_path, num_ctx=16384)
    proof = calls()[1].request_id
    argv = [
        "measure-ollama",
        "--settings",
        str(chosen),
        "--model",
        "nc-qwen3.5-4b-base:latest",
        "--num-predict",
        "8192",
        "--proof-call",
        proof,
        "--out",
        str(out),
    ]
    assert cli.main(argv) == cli.EXIT_OK
    results = json.loads(out.read_text())
    assert results["identity"]["model_digest"] == "d" * 64
    assert results["settings"] == {"num_ctx": 16384, "num_predict": 8192}
    assert results["proof_call"]["request_id"] == proof
    assert (results["proof_call"]["num_ctx"], results["proof_call"]["num_predict"]) == (16384, 8192)
    assert {body["model"] for body in measuring.chat_bodies} == {"nc-qwen3.5-4b-base:latest"}
    assert measuring.chat_bodies[-1]["options"]["num_predict"] == 8192


def test_the_defaults_are_what_they_were_phase_ones_file_and_no_proof_call(
    tmp_path: Path, measuring: Proportional, monkeypatch: pytest.MonkeyPatch
) -> None:
    measuring.model = "qwen3.5:4b"
    monkeypatch.chdir(ROOT)
    assert Path("scratch/ollama-measure.json") == cli.MEASUREMENT_OUT
    out = tmp_path / "m.json"
    assert cli.main(["measure-ollama", "--out", str(out)]) == cli.EXIT_OK
    results = json.loads(out.read_text())
    assert "proof_call" not in results
    assert results["settings"] == {"num_ctx": 16384, "num_predict": 4096}


def test_a_proof_call_that_is_not_a_trec_2021_call_is_refused_before_ollama_is_asked_anything(
    tmp_path: Path, measuring: Proportional, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "m.json"
    code = cli.main(
        ["measure-ollama", "--proof-call", "sigir-201520__NCT00880347__exc", "--out", str(out)]
    )
    assert code == cli.EXIT_FAILED and measuring.requests == [] and not out.exists()
    err = capsys.readouterr().err
    assert "REFUSED" in err and "is not a TREC 2021 call" in err and "Nothing was sent" in err


def test_a_proof_call_whose_patient_is_not_a_trec_patient_is_stopped_by_check_calls(
    tmp_path: Path, measuring: Proportional, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Defence in depth: even a call that somehow got into the list is checked against the TREC list."""
    stray = a_call("NCT00000055", patient="sigir-201520")
    monkeypatch.setattr(cli, "all_trec_calls", lambda: [*calls(), stray])
    code = cli.main(
        ["measure-ollama", "--proof-call", stray.request_id, "--out", str(tmp_path / "m.json")]
    )
    assert code == cli.EXIT_FAILED and measuring.requests == []


def test_a_bad_override_or_settings_file_is_refused_before_ollama_is_asked_anything(
    tmp_path: Path, measuring: Proportional, capsys: pytest.CaptureFixture[str]
) -> None:
    out = str(tmp_path / "m.json")
    assert cli.main(["measure-ollama", "--num-predict", "0", "--out", out]) == cli.EXIT_FAILED
    assert cli.main(
        ["measure-ollama", "--settings", str(tmp_path / "none.toml"), "--out", out]
    ) == (cli.EXIT_FAILED)
    err = capsys.readouterr().err
    assert "the overrides are refused" in err and "cannot read the settings" in err
    assert measuring.requests == []
