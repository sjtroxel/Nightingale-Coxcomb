"""A resumed run re-checks what it saved, and is pinned to one setup (Phase 1 step 6b, 2026-12-07).

Two holes Opus found in the review of steps 3-6, each reproduced against the fakes first:

- **(b)** a window-filled or mismatched reply that stopped a run was *skipped* by the resumed run (which skips
  every saved reply) and then read as "cut off". Now every command that sends re-checks every saved reply
  before it sends anything, and stops with the same exception.
- **(c)** changed settings mixed silently inside one run (Ollama's ``num_ctx`` and ``seed`` were changed
  between a first call and a resume, and nothing complained). Now ``run.json`` pins the backend, its settings,
  the prompt and the inputs, and a start with any other raises ``RunSetupChanged``.

Everything is against fakes: nothing is sent, nothing is paid for, nothing is written outside ``tmp_path``.
"""

from __future__ import annotations

import dataclasses
import stat
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from nightingale_coxcomb.instrument.request_builder import MatchingCall
from nightingale_coxcomb.run import backends, store
from nightingale_coxcomb.run.backends import (
    batch_collect,
    batch_submit,
    run_anthropic_standard,
    run_ollama,
)
from nightingale_coxcomb.run.records import (
    AnthropicSettings,
    GitState,
    ModelMismatch,
    OllamaSettings,
    RunRecord,
    Settings,
    WindowFilled,
    WindowUnknown,
    load,
)
from tests.fake_backends import (
    FakeAnthropic,
    FakeOllama,
    as_client,
    context,
    ollama_ok,
    succeeded,
)
from tests.runs import SETTINGS, a_call, anthropic_message

CALLS = [a_call("NCT00000001"), a_call("NCT00000002", "exclusion")]
IDS = [c.request_id for c in CALLS]
OTHER_MODEL = {**anthropic_message("x"), "model": "claude-sonnet-5-5"}


def names(directory: Path) -> list[str]:
    return sorted(p.name for p in directory.iterdir())


def with_ollama(ctx: backends.Context, **changes: Any) -> backends.Context:
    ollama = OllamaSettings.model_validate({**ctx.settings.ollama.model_dump(), **changes})
    return dataclasses.replace(
        ctx, settings=Settings(anthropic=ctx.settings.anthropic, ollama=ollama)
    )


def with_anthropic(ctx: backends.Context, **changes: Any) -> backends.Context:
    anthropic = AnthropicSettings.model_validate({**ctx.settings.anthropic.model_dump(), **changes})
    return dataclasses.replace(
        ctx, settings=Settings(anthropic=anthropic, ollama=ctx.settings.ollama)
    )


def small_window(ctx: backends.Context) -> backends.Context:
    return with_ollama(ctx, num_ctx=2048, num_predict=600)


# --- (b) Sonnet's scenario, now refused: a stopped run is not resumed past ---------------


def test_a_run_stopped_on_a_filled_window_is_refused_on_resume_before_any_request(
    tmp_path: Path,
) -> None:
    """Sonnet's scenario: stop on (a3)'s reply, resume with the same settings. Before 6b the resume skipped
    the saved reply and the parser then read it as 'cut off'; now it raises before the fake sees anything."""
    ctx = small_window(context(tmp_path))
    first = FakeOllama(
        [ollama_ok("{}", prompt_eval_count=1783, eval_count=265, done_reason="length")]
    )
    with pytest.raises(WindowFilled):
        run_ollama(first, CALLS, ctx)
    resumed = FakeOllama()
    with pytest.raises(WindowFilled) as refused:
        run_ollama(resumed, CALLS, ctx)
    assert resumed.requests == [], "no identity read and no /api/chat"
    for expected in (IDS[0], "1783", "265", "2048", "cannot be resumed"):
        assert expected in str(refused.value), expected


def test_a_run_stopped_on_a_missing_count_is_refused_on_resume(tmp_path: Path) -> None:
    ctx = context(tmp_path)
    with pytest.raises(WindowUnknown):
        run_ollama(FakeOllama([ollama_ok("{}", eval_count=None)]), CALLS, ctx)
    resumed = FakeOllama()
    with pytest.raises(WindowUnknown, match="cannot be resumed"):
        run_ollama(resumed, CALLS, ctx)
    assert resumed.requests == []


def test_a_saved_model_mismatch_is_refused_on_resume_by_ollama(tmp_path: Path) -> None:
    ctx = context(tmp_path)
    with pytest.raises(ModelMismatch):
        run_ollama(FakeOllama([ollama_ok(model="qwen3:14b")]), CALLS, ctx)
    resumed = FakeOllama()
    with pytest.raises(ModelMismatch, match=rf"{IDS[0]}.*cannot be resumed"):
        run_ollama(resumed, CALLS, ctx)
    assert resumed.requests == []


def test_a_saved_model_mismatch_is_refused_on_resume_by_the_standard_api(tmp_path: Path) -> None:
    ctx = context(tmp_path)
    with pytest.raises(ModelMismatch):
        run_anthropic_standard(as_client(FakeAnthropic([OTHER_MODEL])), CALLS, ctx)
    resumed = FakeAnthropic()
    with pytest.raises(ModelMismatch, match=rf"{IDS[0]}.*cannot be resumed"):
        run_anthropic_standard(as_client(resumed), CALLS, ctx)
    assert resumed.sent == [] and resumed.batches.created == []


def test_a_saved_model_mismatch_is_refused_on_the_next_batch_submit(tmp_path: Path) -> None:
    """The collect saved the reply, wrote `collected.json` and raised; with nothing open and nothing pending
    the submit used to say 'nothing to submit'. Now it refuses, and creates nothing."""
    ctx, fake = context(tmp_path), FakeAnthropic()
    batch_submit(as_client(fake), CALLS, ctx)
    fake.batches.status = "ended"
    fake.batches.result_items = [succeeded(IDS[0], OTHER_MODEL), succeeded(IDS[1])]
    with pytest.raises(ModelMismatch):
        batch_collect(as_client(fake), CALLS, ctx)
    with pytest.raises(ModelMismatch, match=rf"{IDS[0]}.*cannot be resumed"):
        batch_submit(as_client(fake), CALLS, ctx)
    assert len(fake.batches.created) == 1


def test_a_run_whose_saved_replies_are_all_answers_resumes_as_before(tmp_path: Path) -> None:
    ctx = small_window(context(tmp_path))
    run_ollama(FakeOllama([ollama_ok("{}", prompt_eval_count=1000, eval_count=5)]), CALLS[:1], ctx)
    second = FakeOllama([ollama_ok("{}", prompt_eval_count=1000, eval_count=5)])
    assert run_ollama(second, CALLS, ctx).sent == 1
    assert len(second.chat_bodies) == 1


def test_a_saved_no_reply_record_does_not_stop_a_resume(tmp_path: Path) -> None:
    ctx = context(tmp_path)
    for _ in range(4):
        failed = FakeOllama([backends.HttpFailure("down")])
        with pytest.raises(backends.RunStopped):
            run_ollama(failed, CALLS, ctx)
    assert store.read_reply(tmp_path, IDS[0]).outcome == "no reply"
    assert run_ollama(FakeOllama(), CALLS, ctx).sent == 1


# --- (c) Opus's scenario, now refused: one run, one setup ----------------------------------

OLLAMA_CHANGES: list[tuple[str, Any]] = [
    ("num_ctx", 8192),
    ("num_predict", 2048),
    ("seed", 1),
    ("model", "other-model:1b"),
    ("host", "http://other-host.test:11434"),
]


@pytest.mark.parametrize(("field", "value"), OLLAMA_CHANGES, ids=[f for f, _ in OLLAMA_CHANGES])
def test_an_ollama_resume_with_a_changed_setting_is_refused_naming_it(
    tmp_path: Path, field: str, value: Any
) -> None:
    """Opus's scenario: one call at num_ctx 16,384 / seed 20261207, change the settings, resume. Before 6b the
    run finished with the second reply at the new values and nothing complained."""
    ctx = context(tmp_path)
    run_ollama(FakeOllama(), CALLS[:1], ctx)
    before = names(tmp_path)
    resumed = FakeOllama()
    with pytest.raises(store.RunSetupChanged) as refused:
        run_ollama(resumed, CALLS, with_ollama(ctx, **{field: value}))
    assert f"settings.{field}: was" in str(refused.value) and "new run ID" in str(refused.value)
    assert resumed.requests == [], "nothing sent, no identity read"
    assert names(tmp_path) == before, "no file written"


ANTHROPIC_CHANGES: list[tuple[str, Any]] = [
    ("model", "claude-sonnet-5-5"),
    ("effort", "high"),
    ("max_tokens", 4000),
]


@pytest.mark.parametrize(
    ("field", "value"), ANTHROPIC_CHANGES, ids=[f for f, _ in ANTHROPIC_CHANGES]
)
def test_an_anthropic_resume_with_a_changed_setting_is_refused_naming_it(
    tmp_path: Path, field: str, value: Any
) -> None:
    ctx = context(tmp_path)
    run_anthropic_standard(as_client(FakeAnthropic()), CALLS[:1], ctx)
    before = names(tmp_path)
    resumed = FakeAnthropic()
    with pytest.raises(store.RunSetupChanged, match=f"settings.{field}: was"):
        run_anthropic_standard(as_client(resumed), CALLS, with_anthropic(ctx, **{field: value}))
    assert resumed.sent == [] and names(tmp_path) == before


@pytest.mark.parametrize(
    ("field", "value"), ANTHROPIC_CHANGES, ids=[f for f, _ in ANTHROPIC_CHANGES]
)
def test_batch_submit_and_collect_are_pinned_too(tmp_path: Path, field: str, value: Any) -> None:
    ctx, fake = context(tmp_path), FakeAnthropic()
    batch_submit(as_client(fake), CALLS, ctx)
    before = names(tmp_path)
    changed = with_anthropic(ctx, **{field: value})
    with pytest.raises(store.RunSetupChanged, match=f"settings.{field}: was"):
        batch_collect(as_client(fake), CALLS, changed)
    with pytest.raises(store.RunSetupChanged, match=f"settings.{field}: was"):
        batch_submit(as_client(fake), CALLS, changed)
    assert fake.batches.retrieved == 0 and len(fake.batches.created) == 1
    assert names(tmp_path) == before


def with_prompt(calls: list[MatchingCall], sha256: str) -> list[MatchingCall]:
    return [dataclasses.replace(call, prompt_sha256=sha256) for call in calls]


def test_a_resume_with_another_prompt_hash_is_refused(tmp_path: Path) -> None:
    ctx = context(tmp_path)
    run_ollama(FakeOllama(), CALLS[:1], ctx)
    resumed = FakeOllama()
    with pytest.raises(store.RunSetupChanged, match="prompt_sha256: was"):
        run_ollama(resumed, with_prompt(CALLS, "1" * 64), ctx)
    assert resumed.requests == []


def test_a_resume_with_another_prompt_version_is_refused(tmp_path: Path) -> None:
    ctx = context(tmp_path)
    run_anthropic_standard(as_client(FakeAnthropic()), CALLS[:1], ctx)
    renamed = [dataclasses.replace(call, prompt_version="matching-v2") for call in CALLS]
    with pytest.raises(store.RunSetupChanged, match="prompt_version: was 'matching-v1'"):
        run_anthropic_standard(as_client(FakeAnthropic()), renamed, ctx)


def test_a_resume_with_another_input_hash_is_refused(tmp_path: Path) -> None:
    ctx = context(tmp_path)
    run_ollama(FakeOllama(), CALLS[:1], ctx)
    moved = dataclasses.replace(ctx, inputs={"trec2021-queries": "c" * 64})
    resumed = FakeOllama()
    with pytest.raises(store.RunSetupChanged, match=r"inputs\.trec2021-queries: was"):
        run_ollama(resumed, CALLS, moved)
    assert resumed.requests == []


def test_a_resume_with_the_same_setup_goes_on_and_run_json_is_untouched(tmp_path: Path) -> None:
    ctx = context(tmp_path)
    run_ollama(FakeOllama(), CALLS[:1], ctx)
    path = tmp_path / "run.json"
    pinned, mtime = path.read_bytes(), path.stat().st_mtime_ns
    later = dataclasses.replace(ctx, utc=lambda: "2027-01-02T03:04:05Z")  # another created_utc
    assert run_ollama(FakeOllama(), CALLS, later).sent == 1
    assert (path.read_bytes(), path.stat().st_mtime_ns) == (pinned, mtime), "written exactly once"


def test_the_commit_and_the_list_of_calls_are_not_pinned(tmp_path: Path) -> None:
    ctx = context(tmp_path)
    run_ollama(FakeOllama(), CALLS[:1], ctx)
    newer = dataclasses.replace(ctx, git=GitState("c" * 40, clean=False))
    assert run_ollama(FakeOllama(), CALLS, newer).sent == 1, (
        "a later start runs more, on another commit"
    )
    only_second = run_ollama(FakeOllama(), CALLS[1:], newer)
    assert (only_second.sent, only_second.skipped) == (0, 1), "or a subset"


def test_run_json_holds_the_setup_and_is_read_only(tmp_path: Path) -> None:
    run_ollama(FakeOllama(), CALLS[:1], context(tmp_path))
    path = tmp_path / "run.json"
    assert stat.S_IMODE(path.stat().st_mode) == 0o444
    record = load(RunRecord, path.read_bytes())
    assert record.backend == "ollama" and record.settings == SETTINGS.ollama
    assert (record.prompt_version, record.prompt_sha256) == ("matching-v1", "0" * 64)
    assert record.inputs == {"trec2021-queries": "b" * 64}
    assert record.created_utc == "2026-12-07T16:04:05Z"


@pytest.mark.parametrize(
    ("first", "second"),
    [("standard", "batch"), ("batch", "standard"), ("standard", "ollama"), ("ollama", "batch")],
)
def test_one_folder_never_holds_two_backends(tmp_path: Path, first: str, second: str) -> None:
    """A standard run and a Batch run never share a folder; nor does Ollama share one with either."""
    ctx = context(tmp_path)
    starts: dict[str, Callable[[], object]] = {
        "standard": lambda: run_anthropic_standard(as_client(FakeAnthropic()), CALLS, ctx),
        "batch": lambda: batch_submit(as_client(FakeAnthropic()), CALLS, ctx),
        "ollama": lambda: run_ollama(FakeOllama(), CALLS, ctx),
    }
    starts[first]()
    before = names(tmp_path)
    with pytest.raises(store.RunSetupChanged, match="backend: was"):
        starts[second]()
    assert names(tmp_path) == before


@pytest.mark.parametrize("backend", ["standard", "batch", "ollama"])
def test_calls_with_two_prompt_hashes_in_one_command_are_refused_before_anything_is_written(
    tmp_path: Path, backend: str
) -> None:
    mixed = [CALLS[0], *with_prompt(CALLS[1:], "1" * 64)]
    ctx = context(tmp_path)
    fake_anthropic, fake_ollama = FakeAnthropic(), FakeOllama()
    with pytest.raises(ValueError, match="one prompt"):
        if backend == "standard":
            run_anthropic_standard(as_client(fake_anthropic), mixed, ctx)
        elif backend == "batch":
            batch_submit(as_client(fake_anthropic), mixed, ctx)
        else:
            run_ollama(fake_ollama, mixed, ctx)
    assert names(tmp_path) == []
    assert fake_anthropic.sent == [] and fake_anthropic.batches.created == []
    assert fake_ollama.requests == []
