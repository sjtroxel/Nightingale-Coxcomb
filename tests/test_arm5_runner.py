"""The parallel Ollama runner, the loopback rule and ``local``'s new flags (Phase 4 Part 1 §7).

No test sleeps or opens a socket: the fake's chat calls meet at a ``threading.Barrier`` and are released in
reverse order by events, so replies come back out of order without any delay.
"""

from __future__ import annotations

import dataclasses
import json
import threading
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from nightingale_coxcomb.instrument.request_builder import MatchingCall, Refused
from nightingale_coxcomb.run import backends, cli, store
from nightingale_coxcomb.run.backends import HttpFailure, HttpReply, RunStopped
from nightingale_coxcomb.run.records import (
    InvocationRecord,
    NotAnAnswer,
    RunRecord,
    load,
    load_settings,
)
from tests.fake_backends import Clock, FakeOllama, context, ollama_ok
from tests.runs import a_call
from tests.test_cli import make_rig

ROOT = Path(__file__).resolve().parents[1]
TWELVE = [a_call(f"NCT{n:08d}") for n in range(1, 13)]


class Reordering(FakeOllama):
    """Every group of ``size`` chat calls waits for the group, then returns in reverse order of arrival."""

    def __init__(self, size: int) -> None:
        super().__init__()
        self.size = size
        self.barrier = threading.Barrier(size, timeout=20)
        self.guard = threading.Lock()
        self.arrived = 0
        self.turns: dict[int, threading.Event] = {}
        self.finished_order: list[int] = []
        self.peak = 0
        self.in_flight = 0

    def __call__(
        self, method: str, url: str, body: dict[str, Any] | None, timeout: float
    ) -> HttpReply:
        if not url.endswith("/api/chat"):
            return super().__call__(method, url, body, timeout)
        with self.guard:
            number = self.arrived
            self.arrived += 1
            self.in_flight += 1
            self.peak = max(self.peak, self.in_flight)
            self.turns.setdefault(number, threading.Event())
        position = number % self.size
        self.barrier.wait()
        if position < self.size - 1:
            with self.guard:
                later = self.turns.setdefault(number + 1, threading.Event())
            assert later.wait(20), "the next call never returned"
        try:
            return super().__call__(method, url, body, timeout)
        finally:
            with self.guard:
                self.in_flight -= 1
                self.finished_order.append(number)
                self.turns[number].set()


def invocation(directory: Path, n: int = 1) -> InvocationRecord:
    return load(InvocationRecord, (directory / f"invocation-{n}.json").read_bytes())


def test_twelve_calls_on_four_workers_come_back_out_of_order_and_all_are_saved_once(
    tmp_path: Path,
) -> None:
    fake = Reordering(4)
    summary = backends.run_ollama_parallel(fake, TWELVE, context(tmp_path, Clock()), 4)
    assert (summary.sent, summary.skipped, summary.no_reply) == (12, 0, 0)
    assert fake.peak == 4, "four at once"
    assert fake.finished_order != sorted(fake.finished_order), "out of order"
    assert store.saved_replies(tmp_path) == {c.request_id for c in TWELVE}
    for call in TWELVE:
        assert store.read_reply(tmp_path, call.request_id).request_id == call.request_id
    pinned = load(RunRecord, (tmp_path / "run.json").read_bytes())
    assert pinned.parallel == 4
    found = invocation(tmp_path)
    assert (found.parallel, found.sent, found.skipped, found.ended_by) == (4, 12, 0, None)
    assert found.seconds > 0 and found.started_utc and found.ended_utc


def test_a_resume_skips_saved_replies_and_writes_the_next_invocation(tmp_path: Path) -> None:
    backends.run_ollama_parallel(FakeOllama(), TWELVE[:5], context(tmp_path), 2)
    fake = FakeOllama()
    summary = backends.run_ollama_parallel(fake, TWELVE, context(tmp_path), 2)
    assert (summary.sent, summary.skipped) == (7, 5) and len(fake.chat_bodies) == 7
    assert invocation(tmp_path, 2).skipped == 5


def test_a_resume_at_another_count_or_sequentially_is_refused(tmp_path: Path) -> None:
    backends.run_ollama_parallel(FakeOllama(), TWELVE[:2], context(tmp_path), 2)
    with pytest.raises(store.RunSetupChanged, match="parallel"):
        backends.run_ollama_parallel(FakeOllama(), TWELVE, context(tmp_path), 4)
    fake = FakeOllama()
    with pytest.raises(store.RunSetupChanged, match="parallel"):
        backends.run_ollama(fake, TWELVE, context(tmp_path))
    assert not fake.chat_bodies


def test_a_sequential_run_writes_the_old_run_json_and_an_old_pin_resumes(tmp_path: Path) -> None:
    backends.run_ollama(FakeOllama(), TWELVE[:2], context(tmp_path))
    text = (tmp_path / "run.json").read_text(encoding="utf-8")
    assert "parallel" not in text, "the file is as it was before the field existed"
    assert not list(tmp_path.glob("invocation-*"))
    backends.run_ollama(FakeOllama(), TWELVE[:4], context(tmp_path))
    with pytest.raises(store.RunSetupChanged, match="parallel"):
        backends.run_ollama_parallel(FakeOllama(), TWELVE, context(tmp_path), 1)


def test_every_committed_run_record_still_loads_and_compares(tmp_path: Path) -> None:
    """Every saved pin loads; a run has a parallel count exactly when the parallel runner wrote its wall
    clock (``invocation-<n>.json``). Corrected 2026-12-17 after the rental: the first version assumed no saved
    run had one, true only until Phase 4's timing runs existed."""
    pins = sorted((ROOT / "benchmark/runs").rglob("run.json"))
    assert pins
    for path in pins:
        parallel = load(RunRecord, path.read_bytes()).parallel
        assert (parallel is not None) == any(path.parent.glob("invocation-*.json")), path


def test_the_first_error_stops_new_submissions_and_is_raised_with_a_count(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Two workers, the first chat to arrive fails. The other call in flight is held until the runner has
    raised its stop flag, so what follows does not depend on which thread is faster."""
    stopped = threading.Event()

    class Watched(threading.Event):
        def set(self) -> None:
            super().set()
            stopped.set()

    monkeypatch.setattr(backends, "threading", SimpleNamespace(Event=Watched, Lock=threading.Lock))
    guard = threading.Lock()
    arrivals: list[int] = []

    class FailsFirst(FakeOllama):
        def __call__(
            self, method: str, url: str, body: dict[str, Any] | None, timeout: float
        ) -> HttpReply:
            if url.endswith("/api/chat"):
                with guard:
                    number = len(arrivals)
                    arrivals.append(number)
                if number == 0:
                    raise HttpFailure("reset")
                assert stopped.wait(20), "the stop flag was never raised"
            return super().__call__(method, url, body, timeout)

    said: list[str] = []
    ctx = dataclasses.replace(context(tmp_path, Clock()), say=said.append)
    with pytest.raises(RunStopped, match="reset"):
        backends.run_ollama_parallel(FailsFirst(), TWELVE, ctx, 2)
    assert len(arrivals) == 2, "the one that failed and the one already in flight; no more"
    assert len(store.saved_replies(tmp_path)) == 1, "the call in flight finished and was saved"
    assert any("1 of 12 calls finished" in line for line in said)
    found = invocation(tmp_path)
    assert (found.ended_by, found.sent) == ("RunStopped", 1)


def test_a_non_answer_stops_the_pool_after_it_is_saved(tmp_path: Path) -> None:
    fake = FakeOllama([ollama_ok("{}", prompt_eval_count=20000, eval_count=1)])
    with pytest.raises(NotAnAnswer):
        backends.run_ollama_parallel(fake, TWELVE, context(tmp_path), 1)
    assert len(fake.chat_bodies) == 1 and len(store.saved_replies(tmp_path)) == 1


def test_an_identity_change_during_the_pool_is_seen_after_it(tmp_path: Path) -> None:
    fake = FakeOllama()

    def change(server: FakeOllama) -> None:
        server.digest = "e" * 64

    fake.after_chat = change
    with pytest.raises(backends.OllamaChanged):
        backends.run_ollama_parallel(fake, TWELVE[:4], context(tmp_path), 2)
    assert invocation(tmp_path).ended_by == "OllamaChanged"
    assert len(store.saved_replies(tmp_path)) == 4


def test_the_memory_note_is_said_once(tmp_path: Path) -> None:
    fake = FakeOllama()
    fake.ps_listed = False
    said: list[str] = []
    ctx = dataclasses.replace(context(tmp_path), say=said.append)
    backends.run_ollama_parallel(fake, TWELVE, ctx, 4)
    assert sum("note:" in line for line in said) == 1


def test_a_test_patient_and_a_bad_count_are_refused_before_anything(tmp_path: Path) -> None:
    fake = FakeOllama()
    sigir = a_call(patient="sigir-20141")
    with pytest.raises(Refused):
        backends.run_ollama_parallel(fake, [sigir], context(tmp_path), 2)
    with pytest.raises(ValueError, match="at least 1"):
        backends.run_ollama_parallel(fake, TWELVE, context(tmp_path), 0)
    assert not fake.requests and not list(tmp_path.iterdir())


# --- the loopback rule ----------------------------------------------------------------------


@pytest.mark.parametrize(
    "host", ["http://localhost:11434", "http://127.0.0.1:11435", "http://[::1]:11434"]
)
def test_a_loopback_host_passes(host: str) -> None:
    backends.require_loopback(host)


@pytest.mark.parametrize(
    "host",
    [
        "http://tunnel.test:9",
        "https://abc-11434.proxy.runpod.net",
        "http://localhost.example.com:11434",
        "http://127.0.0.1@evil.test/",
        "http://10.0.0.5:11434",
        "http://0.0.0.0:11434",
    ],
)
def test_any_other_host_is_refused(host: str) -> None:
    with pytest.raises(Refused, match="not this machine"):
        backends.require_loopback(host)


def test_the_parallel_runner_refuses_a_remote_host_before_a_request(tmp_path: Path) -> None:
    ctx = context(tmp_path)
    remote = ctx.settings.ollama.model_copy(update={"host": "http://tunnel.test:9"})
    ctx = dataclasses.replace(ctx, settings=ctx.settings.model_copy(update={"ollama": remote}))
    fake = FakeOllama()
    with pytest.raises(Refused):
        backends.run_ollama_parallel(fake, TWELVE, ctx, 2)
    assert not fake.requests and not list(tmp_path.iterdir())


def test_every_committed_settings_file_passes_the_loopback_rule() -> None:
    paths = [
        *(ROOT / "benchmark/settings").glob("*.toml"),
        *(ROOT / "benchmark/arm5").glob("*.toml"),
    ]
    checked = 0
    for path in paths:
        text = path.read_text(encoding="utf-8")
        if "[ollama]" in text:
            backends.require_loopback(load_settings(path).ollama.host)
            checked += 1
        elif "[local]" in text:
            import tomllib

            backends.require_loopback(tomllib.loads(text)["local"]["host"])
            checked += 1
    assert checked >= 5


# --- local ----------------------------------------------------------------------------------


def a_remote_rig(tmp_path: Path) -> Any:
    rig = make_rig(tmp_path)
    path = rig.settings
    path.write_text(
        path.read_text(encoding="utf-8").replace("localhost", "tunnel.test"), encoding="utf-8"
    )
    return rig


def test_local_refuses_a_remote_host_before_any_call_is_built(tmp_path: Path) -> None:
    rig = a_remote_rig(tmp_path)
    built: list[Any] = []

    def never(pairs: Any) -> list[MatchingCall]:
        built.append(pairs)
        return []

    rig.runner.build_calls = never
    with pytest.raises(Refused, match="not this machine"):
        rig.runner.local("r1", None)
    assert not built and not rig.run_dir().exists()


def ordered(rig: Any, names: list[str]) -> list[str]:
    ids = [f"trec-20211__{name}__{kind}" for name in names for kind in ("inc", "exc")]
    path = rig.root / "benchmark/arm5/order-training-v1.txt"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(f"{i}\n" for i in ids), encoding="ascii")
    rig.runner.root = rig.root
    rig.runner.trec_ids = lambda: frozenset({"trec-20211"})
    return ids


NCTS = [f"NCT{n:08d}" for n in range(1, 6)]


def saved(rig: Any, run_id: str) -> list[str]:
    return sorted(store.saved_replies(rig.run_dir(run_id)))


def test_local_reads_a_committed_ordering_and_slices_it(tmp_path: Path) -> None:
    rig = make_rig(tmp_path)
    ids = ordered(rig, NCTS)
    rig.runner.local("a", None, calls="arm5-training", first=3)
    assert saved(rig, "a") == sorted(ids[:3])
    fake = FakeOllama()
    rig.runner.http = fake
    rig.runner.local("b", None, calls="arm5-training", start=4, first=3, parallel=2)
    assert saved(rig, "b") == sorted(ids[3:6])
    assert (rig.run_dir("b") / "invocation-1.json").is_file()
    sent = [b["messages"][1]["content"] for b in fake.chat_bodies]
    assert len(sent) == 3


def test_local_parallel_1_also_writes_the_invocation_file(tmp_path: Path) -> None:
    rig = make_rig(tmp_path)
    ordered(rig, NCTS[:1])
    rig.runner.local("p1", None, calls="arm5-training", parallel=1)
    record = load(RunRecord, (rig.run_dir("p1") / "run.json").read_bytes())
    assert record.parallel == 1 and invocation(rig.run_dir("p1")).parallel == 1


def test_local_with_no_new_flag_is_the_sequential_runner(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    rig = make_rig(tmp_path)
    monkeypatch.setattr(
        backends, "run_ollama_parallel", lambda *a, **k: pytest.fail("the parallel runner ran")
    )
    assert rig.runner.local("r1", None) == cli.EXIT_OK
    assert "parallel" not in (rig.run_dir() / "run.json").read_text(encoding="utf-8")
    assert not list(rig.run_dir().glob("invocation-*"))


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"start": 2}, "--from starts"),
        ({"parallel": 0}, "at least 1"),
        ({"calls": "arm5-testing"}, "--calls takes `bakeoff`"),
        ({"calls": "arm5-training", "start": 99}, "--from must be between"),
        ({"calls": "arm5-training", "first": 99}, "--first must be between"),
        ({"calls": "arm5-validation"}, "cannot read the ordering"),
    ],
)
def test_local_refuses_a_bad_flag(tmp_path: Path, kwargs: dict[str, Any], message: str) -> None:
    rig = make_rig(tmp_path)
    ordered(rig, NCTS)
    with pytest.raises(cli.SetupError, match=message):
        rig.runner.local("r1", None, **kwargs)
    assert not rig.run_dir().exists()


def test_the_arguments_reach_local(tmp_path: Path) -> None:
    rig = make_rig(tmp_path)
    ids = ordered(rig, NCTS)
    argv = ["local", "--run", "m", "--calls", "arm5-training", "--from", "2", "--first", "2"]
    assert cli.main([*argv, "--parallel", "2"], rig.runner) == cli.EXIT_OK
    assert saved(rig, "m") == sorted(ids[1:3])


def test_a_skeleton_kind_sends_only_that_half(tmp_path: Path) -> None:
    rig = make_rig(tmp_path)
    path = rig.settings
    path.write_text(path.read_text(encoding="utf-8") + 'kind = "exclusion"\n', encoding="utf-8")
    assert rig.runner.local("x", None) == cli.EXIT_OK
    assert saved(rig, "x") == ["trec-20211__NCT00000001__exc"]


def test_the_development_settings_sample_as_eval_v1_does() -> None:
    import tomllib

    local = tomllib.loads((ROOT / "benchmark/settings/eval-v1.toml").read_text(encoding="utf-8"))[
        "local"
    ]
    for name, host, model in (
        ("teacher-dev.toml", "http://127.0.0.1:11435", "nc-qwen3.5-27b-teacher"),
        ("toy-check.toml", "http://localhost:11434", "nc-qwen3.5-4b-toy"),
        ("fine-check.toml", "http://localhost:11434", "nc-qwen3.5-4b-fine"),
    ):
        ollama = load_settings(ROOT / "benchmark/arm5" / name).ollama
        assert (ollama.host, ollama.model) == (host, model)
        for key in (
            "num_ctx",
            "num_predict",
            "seed",
            "top_k",
            "top_p",
            "presence_penalty",
            "think",
        ):
            assert getattr(ollama, key) == local[key], (name, key)


@pytest.mark.parametrize("name", ["toy-check.toml", "fine-check.toml"])
def test_the_toy_check_names_the_skeletons_pair_and_its_exclusion_call(name: str) -> None:
    toy = load_settings(ROOT / "benchmark/arm5" / name).skeleton
    skeleton = load_settings(ROOT / "benchmark/settings/skeleton.toml").skeleton
    assert toy is not None and skeleton is not None
    assert (toy.patient_id, toy.nct_id, toy.kind) == (
        skeleton.patient_id,
        skeleton.nct_id,
        "exclusion",
    )
    assert f"{toy.patient_id}__{toy.nct_id}__exc" == "trec-20212__NCT02917525__exc"


def test_the_invocation_record_round_trips_through_json(tmp_path: Path) -> None:
    backends.run_ollama_parallel(FakeOllama(), TWELVE[:1], context(tmp_path), 1)
    data = json.loads((tmp_path / "invocation-1.json").read_text(encoding="utf-8"))
    assert set(data) == set(InvocationRecord.model_fields)


def test_the_helper_calls_are_distinct() -> None:
    assert len({c.request_id for c in TWELVE}) == 12 and isinstance(TWELVE[0], MatchingCall)
