"""The records, the settings, the on-disk form and ``view_of`` (Phase 1 IMPLEMENTATION doc §5).

Offline. The settings test reads the committed ``skeleton.toml``, and the provenance-inputs test reads the
committed manifest: neither needs the pinned downloads, so these run in CI too.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from nightingale_coxcomb import fetch
from nightingale_coxcomb.instrument.parser import NO_REPLY, ReplyView
from nightingale_coxcomb.run import backends
from nightingale_coxcomb.run.records import (
    FLOOR_CTX,
    REQUEST_INPUT_IDS,
    SETTINGS,
    AnthropicSettings,
    AttemptRecord,
    BakeoffSettings,
    GitState,
    ModelMismatch,
    NotAnAnswer,
    OllamaProvenance,
    OllamaSettings,
    PhaseOneOllamaSettings,
    Provenance,
    ReplyRecord,
    RequestRecord,
    RunRecord,
    WindowFilled,
    WindowUnknown,
    check_reply,
    dump,
    git_state,
    load,
    load_settings,
    manifest_inputs,
    run_differences,
    view_of,
)
from tests import runs
from tests.runs import (
    a_call,
    counted_ollama_record,
    git,
    provenance,
    reply_record,
    request_record,
)

ROOT = Path(__file__).resolve().parents[1]


# --- provenance ---------------------------------------------------------------


@pytest.mark.parametrize("backend", ["anthropic-standard", "anthropic-batch", "ollama"])
def test_provenance_accepts_exactly_the_sub_model_of_its_backend(backend: str) -> None:
    assert provenance(backend).backend == backend


def provenance_from(
    fields: dict[str, Any], backend: str, anthropic: Any, ollama: Any
) -> Provenance:
    return Provenance(**{**fields, "backend": backend, "anthropic": anthropic, "ollama": ollama})


def test_provenance_refuses_neither_both_and_the_wrong_sub_model() -> None:
    good_anthropic = provenance("anthropic-standard").anthropic
    good_ollama = provenance("ollama").ollama
    fields = provenance("anthropic-standard").model_dump()
    for backend, anthropic, ollama in [
        ("anthropic-standard", None, None),  # neither
        ("anthropic-standard", good_anthropic, good_ollama),  # both
        ("anthropic-standard", None, good_ollama),  # the wrong one
        ("anthropic-batch", None, good_ollama),
        ("ollama", good_anthropic, None),
        ("ollama", None, None),
    ]:
        with pytest.raises(ValidationError, match="exactly"):
            provenance_from(fields, backend, anthropic, ollama)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("git_commit", "abc"),
        ("request_sha256", "ABC"),
        ("prompt_sha256", "0" * 63),
        ("started_utc", "2026-12-07 16:04:05"),
        ("attempts", 0),
    ],
)
def test_provenance_refuses_malformed_fields(field: str, value: Any) -> None:
    with pytest.raises(ValidationError):
        provenance(**{field: value})


def test_every_record_is_frozen_and_refuses_extra_fields() -> None:
    record = reply_record(a_call())
    with pytest.raises(ValidationError):
        record.outcome = "no reply"
    with pytest.raises(ValidationError):
        ReplyRecord(**record.model_dump(), surprise=1)  # type: ignore[call-arg]
    with pytest.raises(ValidationError):
        provenance().anthropic.api_version = "x"  # type: ignore[union-attr]


def test_the_local_provenance_has_its_own_load_duration_field() -> None:
    assert "load_duration_ns" in OllamaProvenance.model_fields


# --- the request record -------------------------------------------------------


def test_a_request_record_checks_its_hash_against_its_body() -> None:
    record = request_record(a_call())
    assert record.filename == "trec-20211__NCT00000001__inc.request.json"
    with pytest.raises(ValidationError, match="body_sha256"):
        RequestRecord(**{**record.model_dump(), "body_sha256": "0" * 64})
    changed = {**record.model_dump(), "body": {**record.body, "max_tokens": 1}}
    with pytest.raises(ValidationError, match="body_sha256"):
        RequestRecord(**changed)


# --- the reply record ---------------------------------------------------------


def test_a_reply_is_present_exactly_when_the_outcome_is_reply() -> None:
    good = reply_record(a_call())
    with pytest.raises(ValidationError, match="exactly when"):
        ReplyRecord(**{**good.model_dump(), "reply": None})
    no_reply = provenance(answering_model=None, attempts=4)
    with pytest.raises(ValidationError, match="exactly when"):
        ReplyRecord(request_id="x", outcome="no reply", reply={"a": 1}, provenance=no_reply)
    record = ReplyRecord(request_id="x", outcome="no reply", reply=None, provenance=no_reply)
    assert record.reply is None


def test_a_no_reply_record_has_no_answering_model() -> None:
    with pytest.raises(ValidationError, match="no answering model"):
        ReplyRecord(request_id="x", outcome="no reply", reply=None, provenance=provenance())


def test_the_attempt_file_name_carries_its_number() -> None:
    attempt = AttemptRecord(
        request_id="r__1",
        n=2,
        utc="2026-12-07T16:04:05Z",
        error_type="E",
        message="m",
        status_code=None,
        batch_id=None,
    )
    assert attempt.filename == "r__1.attempt-2.json"
    with pytest.raises(ValidationError):
        AttemptRecord(**{**attempt.model_dump(), "n": 0})


def test_an_attempt_must_say_whether_it_is_a_batch_attempt() -> None:
    """`batch_id` is required, with no default (as `AnthropicProvenance.batch_id` is): None is an answer."""
    fields: dict[str, Any] = {
        "request_id": "r__1",
        "n": 1,
        "utc": "2026-12-07T16:04:05Z",
        "error_type": "E",
        "message": "m",
        "status_code": None,
    }
    with pytest.raises(ValidationError, match="batch_id"):
        AttemptRecord.model_validate(fields)
    assert AttemptRecord.model_validate({**fields, "batch_id": None}).batch_id is None
    assert (
        AttemptRecord.model_validate({**fields, "batch_id": "msgbatch_9"}).batch_id == "msgbatch_9"
    )


# --- the run record -------------------------------------------------------------


def test_the_run_record_is_run_json_and_holds_exactly_the_pinned_fields() -> None:
    record = a_run_record("ollama")
    assert record.filename == "run.json"
    assert set(record.model_dump()) == {
        "backend",
        "settings",
        "prompt_version",
        "prompt_sha256",
        "inputs",
        "created_utc",
    }
    assert "git_commit" not in dump(record).decode() and "git_clean" not in dump(record).decode()
    assert record.settings == runs.SETTINGS.ollama, "every field of the backend's own section"


def test_a_run_record_takes_the_settings_section_of_its_own_backend() -> None:
    with pytest.raises(ValidationError, match="needs OllamaSettings"):
        a_run_record("ollama", settings=runs.SETTINGS.anthropic)
    for backend in ("anthropic-standard", "anthropic-batch"):
        with pytest.raises(ValidationError, match="needs AnthropicSettings"):
            a_run_record(backend, settings=runs.SETTINGS.ollama)
    assert isinstance(a_run_record("anthropic-batch").settings, AnthropicSettings)


def test_a_run_record_round_trips_to_the_right_settings_class() -> None:
    for backend, cls in (("ollama", OllamaSettings), ("anthropic-standard", AnthropicSettings)):
        back = load(RunRecord, dump(a_run_record(backend)))
        assert type(back.settings) is cls and back == a_run_record(backend)


def test_run_differences_names_each_field_old_and_new_and_ignores_created_utc() -> None:
    base = a_run_record("ollama")
    assert run_differences(base, a_run_record("ollama", created_utc="2027-01-01T00:00:00Z")) == []
    other = a_run_record(
        "ollama",
        settings=runs.SETTINGS.ollama.model_copy(update={"num_ctx": 8192, "seed": 1}),
        prompt_sha256="1" * 64,
        inputs={"trec2021-queries": "c" * 64, "extra": "d" * 64},
    )
    assert run_differences(base, other) == [
        "settings.num_ctx: was 16384, now 8192",
        "settings.seed: was 20261207, now 1",
        f"prompt_sha256: was {'0' * 64!r}, now {'1' * 64!r}",
        f"inputs.extra: was '<absent>', now {'d' * 64!r}",
        f"inputs.trec2021-queries: was {'b' * 64!r}, now {'c' * 64!r}",
    ]


# --- on disk ------------------------------------------------------------------


def a_run_record(backend: str, **changes: Any) -> RunRecord:
    settings = runs.SETTINGS.ollama if backend == "ollama" else runs.SETTINGS.anthropic
    fields: dict[str, Any] = {
        "backend": backend,
        "settings": settings,
        "prompt_version": "matching-v1",
        "prompt_sha256": "0" * 64,
        "inputs": {"trec2021-queries": "b" * 64},
        "created_utc": "2026-12-07T16:04:05Z",
    }
    return RunRecord(**{**fields, **changes})


def records_of_each_type() -> list[Any]:
    call = a_call()
    return [
        request_record(call),
        request_record(call, "ollama"),
        reply_record(call),
        reply_record(call, "anthropic-batch"),
        reply_record(call, "ollama"),
        ReplyRecord(
            request_id=call.request_id,
            outcome="no reply",
            reply=None,
            provenance=provenance(answering_model=None, attempts=4),
        ),
        AttemptRecord(
            request_id=call.request_id,
            n=1,
            utc="2026-12-07T16:04:05Z",
            error_type="APIConnectionError",
            message="Connection error.",
            status_code=None,
            batch_id=None,
        ),
        AttemptRecord(
            request_id=call.request_id,
            n=2,
            utc="2026-12-07T16:04:05Z",
            error_type="RateLimitError",
            message="slow down",
            status_code=429,
            batch_id=None,
        ),
        AttemptRecord(
            request_id=call.request_id,
            n=3,
            utc="2026-12-07T16:04:05Z",
            error_type="expired",
            message="expired",
            status_code=None,
            batch_id="msgbatch_1",
        ),
        a_run_record("anthropic-standard"),
        a_run_record("anthropic-batch"),
        a_run_record("ollama"),
    ]


@pytest.mark.parametrize("record", records_of_each_type())
def test_each_record_round_trips_and_its_bytes_are_stable(record: Any) -> None:
    data = dump(record)
    again = load(type(record), data)
    assert again == record
    assert dump(again) == data


def test_the_bytes_are_sorted_indented_utf8_with_one_closing_newline() -> None:
    data = dump(request_record(a_call()))
    text = data.decode("utf-8")
    assert text.endswith("}\n") and not text.endswith("\n\n")
    assert "SYSTEM é" in text  # the character itself, not an escape
    assert '\n  "body": {' in text  # two-space indent, keys sorted ("body" before "body_sha256")
    keys = list(json.loads(text))
    assert keys == sorted(keys)


def test_a_reply_with_a_lone_surrogate_is_still_saved_and_read_back() -> None:
    """A paid-for reply must never be lost to an encoding error."""
    record = ReplyRecord(
        request_id="r__1",
        outcome="reply",
        reply=runs.anthropic_message("a\ud800b"),
        provenance=provenance(),
    )
    data = dump(record)
    assert b"\\ud800" in data
    assert load(ReplyRecord, data) == record


def test_load_still_refuses_a_record_that_is_truly_invalid() -> None:
    data = dump(reply_record(a_call())).replace(b'"outcome": "reply"', b'"outcome": "maybe"')
    with pytest.raises(ValidationError):
        load(ReplyRecord, data)


# --- view_of ------------------------------------------------------------------


def test_view_of_a_no_reply_is_no_reply() -> None:
    record = ReplyRecord(
        request_id="r__1",
        outcome="no reply",
        reply=None,
        provenance=provenance(answering_model=None),
    )
    assert view_of(record) is NO_REPLY


def test_view_of_reads_each_backends_reply() -> None:
    call = a_call()
    assert view_of(reply_record(call)) == ReplyView("{}", "end")
    assert view_of(reply_record(call, "anthropic-batch")) == ReplyView("{}", "end")
    assert view_of(reply_record(call, "ollama")) == ReplyView("{}", "end")


def test_view_of_refuses_a_reply_from_another_model() -> None:
    record = reply_record(a_call(), answering_model="claude-sonnet-5-5")
    with pytest.raises(ModelMismatch, match="claude-sonnet-5-5"):
        view_of(record)
    # ... but the mismatched record can be saved and read: it is only never an answer.
    assert load(ReplyRecord, dump(record)) == record


def test_view_of_refuses_a_reply_that_names_no_model() -> None:
    with pytest.raises(ModelMismatch):
        view_of(reply_record(a_call(), answering_model=None))


# --- the read-time check: ``check_reply`` and ``view_of`` (step 6b) -------------------
#
# A saved reply is judged by the window it had (`provenance.ollama.num_ctx`), when it is read, not only
# when it is saved: a resumed run skips every saved reply, so a save-time check is never made again.


def test_the_exceptions_are_not_an_answer_and_are_not_a_run_stopped() -> None:
    """`RunStopped` means 'run it again to resume'; a run that stopped on one of these cannot be resumed."""
    for error in (ModelMismatch, WindowFilled, WindowUnknown):
        assert issubclass(error, NotAnAnswer)
        assert not issubclass(error, backends.RunStopped)
    assert not issubclass(NotAnAnswer, backends.RunStopped)


def test_view_of_refuses_a_reply_that_filled_the_window_from_its_own_num_ctx() -> None:
    """(a3): 1,783 + 265 at 2,048, though today's settings say 16,384: the record's own window decides."""
    record = counted_ollama_record(a_call(), 1783, 265, num_ctx=2048, done_reason="length")
    assert runs.SETTINGS.ollama.num_ctx == 16384
    with pytest.raises(WindowFilled) as stopped:
        view_of(record)
    for expected in (record.request_id, "1783", "265", "2048", "the settings", "cannot be resumed"):
        assert expected in str(stopped.value), expected
    assert load(ReplyRecord, dump(record)) == record, "saved and readable, only never an answer"


@pytest.mark.parametrize(
    ("prompt", "generated", "stops"),
    [(1000, 1048, True), (1000, 1047, False), (1000, 1049, True), (2048, 0, True), (1, 1, False)],
    ids=["exactly", "one-below", "one-above", "prompt-only", "tiny"],
)
def test_the_window_is_the_sum_reaching_the_records_num_ctx(
    prompt: int, generated: int, stops: bool
) -> None:
    record = counted_ollama_record(a_call(), prompt, generated, num_ctx=2048)
    if stops:
        with pytest.raises(WindowFilled):
            view_of(record)
    else:
        assert view_of(record) == ReplyView("{}", "end")


def test_the_same_counts_pass_in_a_bigger_window() -> None:
    assert view_of(counted_ollama_record(a_call(), 1783, 265, num_ctx=16384)).stop == "end"


@pytest.mark.parametrize(
    ("prompt", "generated"),
    [
        (None, 5),
        (10, None),
        ("10", 5),
        (10, 5.0),
        (-1, 5),
        (10, -5),
        (True, 5),
        (10, False),
    ],
    ids=[
        "prompt-null",
        "eval-null",
        "prompt-string",
        "eval-float",
        "prompt-negative",
        "eval-negative",
        "prompt-bool",
        "eval-bool",
    ],
)
def test_a_count_that_cannot_be_read_is_window_unknown(prompt: Any, generated: Any) -> None:
    with pytest.raises(WindowUnknown, match="needs both as whole numbers") as stopped:
        view_of(counted_ollama_record(a_call(), prompt, generated))
    assert a_call().request_id in str(stopped.value) and "cannot be resumed" in str(stopped.value)


@pytest.mark.parametrize("missing", ["prompt_eval_count", "eval_count"])
def test_an_absent_count_is_window_unknown(missing: str) -> None:
    record = counted_ollama_record(a_call(), 10, 5)
    assert record.reply is not None
    absent = record.model_copy(
        update={"reply": {k: v for k, v in record.reply.items() if k != missing}}
    )
    with pytest.raises(WindowUnknown):
        view_of(absent)


def test_a_no_reply_ollama_record_passes_and_is_no_reply() -> None:
    base = provenance("ollama", answering_model=None, attempts=4)
    record = ReplyRecord(request_id="r__1", outcome="no reply", reply=None, provenance=base)
    check_reply(record)
    assert view_of(record) is NO_REPLY


def test_an_anthropic_record_has_no_window_to_check() -> None:
    for backend in ("anthropic-standard", "anthropic-batch"):
        record = reply_record(a_call(), backend)
        record = record.model_copy(
            update={"reply": {**(record.reply or {}), "prompt_eval_count": None, "eval_count": -1}}
        )
        check_reply(record)  # no error: the window is an Ollama notion
        assert view_of(record).stop == "end"


def test_the_model_is_checked_before_the_window() -> None:
    record = counted_ollama_record(a_call(), 2048, 0, num_ctx=2048)
    wrong = record.model_copy(
        update={"provenance": record.provenance.model_copy(update={"answering_model": "other"})}
    )
    with pytest.raises(ModelMismatch):
        view_of(wrong)


def test_a_reply_that_hit_its_own_num_predict_with_room_left_is_still_cut_off() -> None:
    """The check must not swallow the parser's kind: `length` far from the window is 'cut off'."""
    record = counted_ollama_record(a_call(), 1537, 64, num_ctx=16384, done_reason="length")
    assert view_of(record).stop == "cut off"


# --- the skeleton's settings --------------------------------------------------


def test_the_committed_skeleton_settings_are_read() -> None:
    settings = load_settings(ROOT / SETTINGS)
    assert settings.anthropic.model == "claude-haiku-5-5"
    assert settings.anthropic.effort == "medium"
    assert settings.anthropic.max_tokens == 8000
    assert settings.ollama.host == "http://localhost:11434"
    assert settings.ollama.model == "qwen3.5:4b"
    assert (settings.ollama.num_ctx, settings.ollama.num_predict) == (16384, 4096)
    assert settings.ollama.seed == 20261207
    # The fakes' copy (tests/runs.py) carries no pair; step 8's `pick-pair` added one to the real file.
    assert settings.model_copy(update={"skeleton": None}) == runs.SETTINGS
    assert settings.skeleton is not None
    assert (settings.skeleton.patient_id, settings.skeleton.nct_id) == ("trec-20212", "NCT02917525")


def test_the_settings_file_names_its_date_and_decision() -> None:
    text = (ROOT / SETTINGS).read_text(encoding="utf-8")
    assert "2026-12-07" in text and "D2" in text


def test_the_settings_are_frozen_and_strict(tmp_path: Path) -> None:
    settings = load_settings(ROOT / SETTINGS)
    with pytest.raises(ValidationError):
        settings.ollama.seed = 1
    base = (ROOT / SETTINGS).read_text(encoding="utf-8")
    for bad in (
        base.replace('effort = "medium"', 'effort = "low"'),  # never `low` (planning/07 §5)
        base.replace("seed = 20261207", "seed = 20261207\ntemperature = 0.3"),  # an unknown key
        base.replace("num_predict = 4096", "num_predict = 16384"),  # no room for the prompt
        base.replace("[ollama]", "[ollama]\nzzz = 1"),
        base.replace('host = "http://localhost:11434"', 'host = "localhost:11434"'),
        base.replace("max_tokens = 8000", "max_tokens = 0"),
    ):
        path = tmp_path / "bad.toml"
        path.write_text(bad, encoding="utf-8")
        with pytest.raises(ValidationError):
            load_settings(path)


def test_a_num_ctx_below_the_floor_is_refused_and_the_floor_is_accepted() -> None:
    """Ollama 0.40.17 raises a smaller window to 2,048 silently (evidence fact 4): record the real one."""
    base = load_settings(ROOT / SETTINGS).ollama.model_dump()
    assert FLOOR_CTX == 2048
    assert (
        OllamaSettings.model_validate({**base, "num_ctx": 2048, "num_predict": 1024}).num_ctx
        == 2048
    )
    with pytest.raises(ValidationError, match="at least 2048"):
        OllamaSettings.model_validate({**base, "num_ctx": 2047, "num_predict": 1024})
    with pytest.raises(ValidationError, match="at least 2048"):
        OllamaSettings.model_validate({**base, "num_ctx": 1024, "num_predict": 512})


def test_num_predict_must_still_leave_room_inside_num_ctx() -> None:
    base = load_settings(ROOT / SETTINGS).ollama.model_dump()
    with pytest.raises(ValidationError, match="room for the prompt"):
        OllamaSettings.model_validate({**base, "num_ctx": 2048, "num_predict": 2048})
    assert OllamaSettings.model_validate({**base, "num_ctx": 2048, "num_predict": 2047})


# --- provenance helpers -------------------------------------------------------


def test_the_inputs_are_read_from_the_manifest_never_retyped() -> None:
    found = manifest_inputs(manifest=ROOT / fetch.MANIFEST)
    entries = {e.id: e.sha256 for e in fetch.load_manifest(ROOT / fetch.MANIFEST)}
    assert (
        set(found)
        == set(REQUEST_INPUT_IDS)
        == {
            "trec2021-queries",
            "trec2021-retrieved-trials",
            "nltk-punkt-tab",
        }
    )
    assert found == {file_id: entries[file_id] for file_id in found}


def test_an_input_missing_from_the_manifest_is_an_error() -> None:
    with pytest.raises(fetch.ManifestError, match="no-such-input"):
        manifest_inputs(("no-such-input",), ROOT / fetch.MANIFEST)


def test_git_state_reports_the_commit_and_whether_the_tree_is_clean(tmp_path: Path) -> None:
    git(tmp_path, "init", "-q", "-b", "main")
    (tmp_path / "a.txt").write_text("a\n")
    git(tmp_path, "add", "a.txt")
    git(tmp_path, "commit", "-q", "-m", "one")
    head = git(tmp_path, "rev-parse", "HEAD").strip()
    assert git_state(tmp_path) == GitState(head, True)
    (tmp_path / "untracked.txt").write_text("x\n")
    assert git_state(tmp_path).clean is False
    assert git_state(tmp_path).commit == head


# --- D3 (2026-12-09): the four options in the settings and provenance ------------------------------------

D3_FIELDS = ("top_k", "top_p", "presence_penalty", "think")
BAKEOFF_SETTINGS = Path("benchmark/settings/bakeoff.toml")


def test_the_skeleton_settings_carry_d3s_values_and_name_the_decision() -> None:
    ollama = load_settings(ROOT / SETTINGS).ollama
    assert (ollama.top_k, ollama.top_p, ollama.presence_penalty, ollama.think) == (
        20,
        0.95,
        0,
        False,
    )
    text = (ROOT / SETTINGS).read_text(encoding="utf-8")
    assert "2026-12-09" in text and "D3" in text


@pytest.mark.parametrize("missing", D3_FIELDS)
def test_a_settings_file_missing_any_of_the_four_is_refused(tmp_path: Path, missing: str) -> None:
    """No default when a settings file is read: a file that forgot one would let a Modelfile decide."""
    lines = (ROOT / SETTINGS).read_text(encoding="utf-8").splitlines(keepends=True)
    kept = [line for line in lines if not line.startswith(f"{missing} =")]
    assert len(kept) == len(lines) - 1, "the file names it exactly once"
    path = tmp_path / "missing.toml"
    path.write_text("".join(kept), encoding="utf-8")
    with pytest.raises(ValidationError, match=missing):
        load_settings(path)


def test_the_four_are_required_fields_of_the_ollama_settings_with_no_default() -> None:
    for name in D3_FIELDS:
        assert OllamaSettings.model_fields[name].is_required(), name
    base = runs.SETTINGS.ollama.model_dump()
    assert OllamaSettings.model_validate(base)
    for name in D3_FIELDS:
        with pytest.raises(ValidationError, match=name):
            OllamaSettings.model_validate({k: v for k, v in base.items() if k != name})
    for bad in ({"top_k": -1}, {"top_p": 1.5}, {"top_p": -0.1}):
        with pytest.raises(ValidationError):
            OllamaSettings.model_validate({**base, **bad})


def test_the_bakeoff_settings_load_and_hold_the_21_calls_d3_and_the_bakeoffs_own_values() -> None:
    settings = load_settings(ROOT / BAKEOFF_SETTINGS)
    o = settings.ollama
    assert (o.model, o.num_ctx, o.num_predict, o.seed) == ("qwen3.5:4b", 16384, 4096, 20261209)
    assert (o.top_k, o.top_p, o.presence_penalty, o.think) == (20, 0.95, 0, False)
    chosen = settings.bakeoff
    assert chosen is not None and settings.skeleton is None
    assert len(chosen.calls) == len(set(chosen.calls)) == 21
    assert chosen.calls[-1] == chosen.fixed_call == "trec-202111__NCT00625846__exc"
    assert (chosen.seed, chosen.test_set_largest) == (20261209, 29)
    assert settings.anthropic == load_settings(ROOT / SETTINGS).anthropic, (
        "copied from the skeleton"
    )


@pytest.mark.parametrize(
    "change",
    [
        {"calls": ()},  # not 21
        {"calls": tuple(f"trec-20211__NCT{n:08d}__inc" for n in range(1, 22))},  # fixed not last
        {"fixed_call": "trec-20211__NCT00000021__inc"},  # last is another call
        {"test_set_largest": 0},
    ],
)
def test_the_bakeoff_settings_refuse_a_malformed_draw(change: dict[str, Any]) -> None:
    good: dict[str, Any] = {
        "seed": 1,
        "fixed_call": "trec-20211__NCT00000021__exc",
        "test_set_largest": 29,
        "calls": (
            *(f"trec-20211__NCT{n:08d}__inc" for n in range(1, 21)),
            "trec-20211__NCT00000021__exc",
        ),
    }
    assert BakeoffSettings.model_validate(good)
    with pytest.raises(ValidationError):
        BakeoffSettings.model_validate({**good, **change})


def test_the_bakeoff_settings_refuse_duplicates_and_ids_that_are_not_trec_2021() -> None:
    ids = [f"trec-20211__NCT{n:08d}__inc" for n in range(1, 21)] + ["trec-20211__NCT00000021__exc"]
    base: dict[str, Any] = {
        "seed": 1,
        "fixed_call": ids[-1],
        "test_set_largest": 29,
        "calls": tuple(ids),
    }
    with pytest.raises(ValidationError, match="21 distinct"):
        BakeoffSettings.model_validate({**base, "calls": (*ids[:19], ids[0], ids[-1])})
    for bad in ("sigir-201519__NCT00000001__inc", "trec-2019__NCT00000001__inc", "x"):
        with pytest.raises(ValidationError, match="TREC 2021"):
            BakeoffSettings.model_validate({**base, "calls": (bad, *ids[1:])})


def test_the_settings_without_a_bakeoff_section_have_none() -> None:
    assert load_settings(ROOT / SETTINGS).bakeoff is None


def test_the_new_provenance_fields_are_none_when_a_record_does_not_carry_them() -> None:
    """Phase 1's records predate D3: the four options and the two /api/ps sizes load as None."""
    bare = {
        "version": "0.40.17",
        "model_digest": "96f38c742e0a",
        "quantization": "Q4_K_M",
        "host": "http://localhost:11434",
        "num_ctx": 16384,
        "num_predict": 4096,
        "temperature": 0,
        "seed": 20261207,
        "load_duration_ns": 1000,
    }
    old = OllamaProvenance.model_validate(bare)
    assert (old.top_k, old.top_p, old.presence_penalty, old.think) == (None, None, None, None)
    assert (old.size_bytes, old.size_vram_bytes) == (None, None)


# --- Phase 1's committed records still load and validate -------------------------------------------------

# A probe's folder holds probe-run.json and its own records, not a run's (Phase 3 §8).
COMMITTED_RUNS = sorted(
    folder
    for folder in (ROOT / "benchmark/runs/dev").glob("*/")
    if not (folder / "probe-run.json").is_file()
)
# The run folders committed before D3 (2026-12-09), in the old shape. Every later folder carries D3's four.
PHASE_ONE_NAMES = frozenset(
    {"resume-test", "resume-test-2", "skeleton-batch", "skeleton-local", "skeleton-standard"}
)
RECORD_KINDS: tuple[tuple[str, type[RequestRecord] | type[ReplyRecord]], ...] = (
    (".request.json", RequestRecord),
    (".reply.json", ReplyRecord),
)


def test_the_committed_run_folders_are_found() -> None:
    names = {path.name for path in COMMITTED_RUNS}
    assert names >= PHASE_ONE_NAMES


@pytest.mark.parametrize("folder", COMMITTED_RUNS, ids=lambda path: path.name)
def test_every_committed_run_folders_records_still_load_and_validate(folder: Path) -> None:
    """A real-file test over every committed run folder (D3 changed the settings and the provenance, and
    Phase 1's records, write-once, cannot change with them). A folder written since D3 (the bake-off's,
    2026-12-09) must carry the four options in its pin and in every Ollama reply."""
    old = folder.name in PHASE_ONE_NAMES
    run = load(RunRecord, (folder / "run.json").read_bytes())
    assert run.backend in ("ollama", "anthropic-standard", "anthropic-batch")
    replies = sorted(folder.glob("*.reply.json"))
    assert replies, f"{folder.name} holds no reply records"
    for suffix, model in RECORD_KINDS:
        for path in sorted(folder.glob(f"*{suffix}")):
            record = load(model, path.read_bytes())
            assert record.filename == path.name
    for path in sorted(folder.glob("*.attempt-*.json")):
        assert load(AttemptRecord, path.read_bytes()).filename == path.name
    for path in replies:
        record = load(ReplyRecord, path.read_bytes())
        check_reply(record)  # every one of Phase 1's replies was an answer, and still is
        view_of(record)
        if record.provenance.ollama is not None:
            part = record.provenance.ollama
            options = (part.top_k, part.top_p, part.presence_penalty, part.think)
            if old:
                assert options == (None,) * 4
                assert (part.size_bytes, part.size_vram_bytes) == (None, None)
            else:
                assert None not in options
    if run.backend == "ollama" and old:
        assert isinstance(run.settings, PhaseOneOllamaSettings)
        assert not isinstance(run.settings, OllamaSettings)
        assert set(run.settings.model_dump()) == {"host", "model", "num_ctx", "num_predict", "seed"}
    elif run.backend == "ollama":
        assert isinstance(run.settings, OllamaSettings)


def test_a_phase_one_pin_cannot_be_resumed_under_the_new_settings(tmp_path: Path) -> None:
    """That is the pin doing its job (D3): the old five-field pin differs from every new one in the four."""
    from nightingale_coxcomb.run import store

    old = load(RunRecord, (ROOT / "benchmark/runs/dev/skeleton-local/run.json").read_bytes())
    assert isinstance(old.settings, PhaseOneOllamaSettings)
    folder = tmp_path / "skeleton-local"
    folder.mkdir()
    (folder / "run.json").write_bytes(
        (ROOT / "benchmark/runs/dev/skeleton-local/run.json").read_bytes()
    )
    new = a_run_record("ollama", settings=load_settings(ROOT / SETTINGS).ollama)
    with pytest.raises(store.RunSetupChanged, match=r"settings\.top_k: was '<absent>', now 20"):
        store.pin_run(folder, new)
    differences = run_differences(old, new)
    assert [d.split(":")[0] for d in differences if d.startswith("settings.")] == [
        "settings.presence_penalty",
        "settings.think",
        "settings.top_k",
        "settings.top_p",
    ]


def test_a_new_ollama_pin_is_the_nine_field_settings_and_reads_back_as_it() -> None:
    record = a_run_record("ollama")
    assert isinstance(record.settings, OllamaSettings)
    back = load(RunRecord, dump(record))
    assert type(back.settings) is OllamaSettings and back == record
    assert set(back.settings.model_dump()) == {
        "host",
        "model",
        "num_ctx",
        "num_predict",
        "seed",
        *D3_FIELDS,
    }
