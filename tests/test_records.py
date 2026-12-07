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
from nightingale_coxcomb.run.records import (
    FLOOR_CTX,
    REQUEST_INPUT_IDS,
    SETTINGS,
    AttemptRecord,
    GitState,
    ModelMismatch,
    OllamaProvenance,
    OllamaSettings,
    Provenance,
    ReplyRecord,
    RequestRecord,
    dump,
    git_state,
    load,
    load_settings,
    manifest_inputs,
    view_of,
)
from tests import runs
from tests.runs import a_call, git, provenance, reply_record, request_record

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
    )
    assert attempt.filename == "r__1.attempt-2.json"
    with pytest.raises(ValidationError):
        AttemptRecord(**{**attempt.model_dump(), "n": 0})


# --- on disk ------------------------------------------------------------------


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
        ),
        AttemptRecord(
            request_id=call.request_id,
            n=2,
            utc="2026-12-07T16:04:05Z",
            error_type="RateLimitError",
            message="slow down",
            status_code=429,
        ),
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
    assert settings == runs.SETTINGS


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
