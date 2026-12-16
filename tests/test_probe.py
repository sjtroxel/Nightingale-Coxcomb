"""The memorization probe's sender (Phase 3 IMPLEMENTATION doc §8, D5), on a fake Ollama ``/api/generate``.

No note is real: the notes here are made up. What is proved: the request is a raw completion of the first
half the frozen ``split_note`` cuts, 50 tokens at temperature 0 with the base arm's options; every request
and reply is saved write-once with the lock's hash; a resumed run skips what has a reply; an unprobeable
note is never sent; a transport failure stops the run and the fourth makes a "no reply"; a changed Ollama
stops it.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from nightingale_coxcomb.instrument.memorization import split_note
from nightingale_coxcomb.run import backends, official, probe, store
from nightingale_coxcomb.run.backends import HttpFailure, HttpReply
from nightingale_coxcomb.run.records import GitState, OllamaSettings

MODEL = "nc-qwen3.5-4b-base"
SETTINGS = OllamaSettings(
    host="http://localhost:11434",
    model=MODEL,
    num_ctx=16384,
    num_predict=8192,
    seed=20261202,
    top_k=20,
    top_p=0.95,
    presence_penalty=0.0,
    think=False,
)
NOTES = {
    "p1": (
        "A made-up patient sentence one with several words in it.",
        "A made-up second sentence that is long enough to hold back ten or more words.",
        "A third made-up sentence with enough words to be held back as well for the probe.",
    ),
    "p2": ("Too short.",),  # fewer than two sentences: unprobeable by the frozen rule
}


class FakeGenerate:
    def __init__(self, steps: list[Any] | None = None) -> None:
        self.steps = list(steps or [])
        self.bodies: list[dict[str, Any]] = []
        self.version = "0.40.22"

    def __call__(
        self, method: str, url: str, body: dict[str, Any] | None, timeout: float
    ) -> HttpReply:
        path = "/" + url.split("/", 3)[3]
        if path == "/api/version":
            return HttpReply(200, json.dumps({"version": self.version}).encode())
        if path == "/api/tags":
            entry = {
                "name": f"{MODEL}:latest",
                "model": f"{MODEL}:latest",
                "digest": "d" * 64,
                "details": {"quantization_level": "Q4_K_M"},
            }
            return HttpReply(200, json.dumps({"models": [entry]}).encode())
        assert path == "/api/generate" and body is not None
        self.bodies.append(body)
        step = self.steps.pop(0) if self.steps else {"model": MODEL, "response": " continued text"}
        if isinstance(step, BaseException):
            raise step
        if isinstance(step, HttpReply):
            return step
        return HttpReply(200, json.dumps(step).encode())


def ctx(directory: Path) -> probe.ProbeContext:
    return probe.ProbeContext(
        directory=directory,
        settings=SETTINGS,
        git=GitState("a" * 40, True),
        lock_sha256="c" * 64,
        utc=lambda: "2026-12-16T10:00:00Z",
        clock=lambda: 1.0,
        say=lambda _line: None,
    )


def test_the_request_is_a_raw_50_token_completion_of_the_frozen_first_half(tmp_path: Path) -> None:
    http = FakeGenerate()
    summary = probe.run_probe(http, ctx(tmp_path), NOTES, ["p1", "p2"])
    assert summary.sent == 1 and summary.unprobeable == ("p2",)
    [body] = http.bodies
    given, _ = split_note(NOTES["p1"])
    assert body["prompt"] == " ".join(given) and body["raw"] is True and body["stream"] is False
    assert body["options"]["num_predict"] == 50 and body["options"]["temperature"] == 0
    assert body["options"]["seed"] == 20261202 and body["options"]["presence_penalty"] == 0.0
    assert "think" not in body
    reply = json.loads((tmp_path / "p1.probe-reply.json").read_text())
    assert reply["outcome"] == "reply" and reply["provenance"]["lock_sha256"] == "c" * 64
    assert reply["provenance"]["ollama"]["version"] == "0.40.22"
    assert not (tmp_path / "p2.probe-request.json").exists()


def test_a_resumed_probe_skips_what_has_a_reply_and_a_changed_setup_is_refused(
    tmp_path: Path,
) -> None:
    probe.run_probe(FakeGenerate(), ctx(tmp_path), NOTES, ["p1"])
    http = FakeGenerate()
    assert probe.run_probe(http, ctx(tmp_path), NOTES, ["p1"]).skipped == 1 and http.bodies == []
    changed = probe.ProbeContext(
        **{**ctx(tmp_path).__dict__, "settings": SETTINGS.model_copy(update={"seed": 1})}
    )
    with pytest.raises(store.RunSetupChanged):
        probe.run_probe(FakeGenerate(), changed, NOTES, ["p1"])


def test_a_transport_failure_stops_and_the_fourth_is_no_reply(tmp_path: Path) -> None:
    for attempt in range(1, 5):
        with pytest.raises(backends.RunStopped):
            probe.run_probe(FakeGenerate([HttpFailure("down")]), ctx(tmp_path), NOTES, ["p1"])
        assert (tmp_path / f"p1.probe-attempt-{attempt}.json").exists()
    reply = json.loads((tmp_path / "p1.probe-reply.json").read_text())
    assert reply["outcome"] == "no reply" and reply["provenance"]["attempts"] == 4


def test_a_changed_ollama_or_another_model_stops_the_probe(tmp_path: Path) -> None:
    http = FakeGenerate()

    def bump(method: str, url: str, body: dict[str, Any] | None, timeout: float) -> HttpReply:
        reply = http(method, url, body, timeout)
        if url.endswith("/api/generate"):
            http.version = "0.40.23"
        return reply

    with pytest.raises(backends.OllamaChanged, match="changed during the probe"):
        probe.run_probe(bump, ctx(tmp_path / "a"), NOTES, ["p1"])
    other = FakeGenerate([{"model": "qwen3.5:4b", "response": "x"}])
    with pytest.raises(backends.OllamaChanged, match="answered"):
        probe.run_probe(other, ctx(tmp_path / "b"), NOTES, ["p1"])
    assert (tmp_path / "b" / "p1.probe-reply.json").exists()  # kept, raw first


def test_the_run_record_states_the_options_the_probe_sends(tmp_path: Path) -> None:
    probe.run_probe(FakeGenerate(), ctx(tmp_path), NOTES, ["p1"])
    pin = json.loads((tmp_path / probe.RUN_FILE).read_text())
    assert pin["settings"] == SETTINGS.model_dump(mode="json")  # the base arm's, unchanged
    assert pin["probe"] == {"num_predict": 50, "raw": True, "temperature": 0}


def test_the_run_record_and_the_request_come_from_the_same_constants(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(probe, "PROBE_TOKENS", 7)
    http = FakeGenerate()
    probe.run_probe(http, ctx(tmp_path), NOTES, ["p1"])
    assert http.bodies[0]["options"]["num_predict"] == 7
    assert json.loads((tmp_path / probe.RUN_FILE).read_text())["probe"]["num_predict"] == 7


def test_a_folder_pinned_in_the_old_shape_is_refused_and_nothing_is_sent(tmp_path: Path) -> None:
    old = {"backend": "ollama-generate", "settings": SETTINGS.model_dump(mode="json")}
    (tmp_path / probe.RUN_FILE).write_text(json.dumps(old, sort_keys=True, indent=2) + "\n")
    http = FakeGenerate()
    with pytest.raises(store.RunSetupChanged):
        probe.run_probe(http, ctx(tmp_path), NOTES, ["p1"])
    assert http.bodies == []


def test_the_second_rehearsal_probe_is_checked_and_runs_after_the_rehearsal_base() -> None:
    spec = official.spec_for("rehearsal-probe-2", "probe")
    assert spec.rehearsal and spec.arm == "base"
    assert [s.run_id for s in official.REHEARSAL_CHECKED] == [
        "rehearsal-base",
        "rehearsal-probe-2",
        "rehearsal-haiku",
    ]
