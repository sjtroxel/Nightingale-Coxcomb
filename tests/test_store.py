"""The write-once store (Phase 1 IMPLEMENTATION doc §5): create once, read-only, resume by request ID."""

from __future__ import annotations

import stat
from pathlib import Path

import pytest

from nightingale_coxcomb.run import store
from nightingale_coxcomb.run.records import AttemptRecord, ReplyRecord, dump, load
from tests.runs import a_call, reply_record, request_record


def attempt(request_id: str, n: int) -> AttemptRecord:
    return AttemptRecord(
        request_id=request_id,
        n=n,
        utc="2026-12-07T16:04:05Z",
        error_type="APIConnectionError",
        message="Connection error.",
        status_code=None,
    )


def test_a_second_write_is_refused_and_the_bytes_are_unchanged(tmp_path: Path) -> None:
    path = tmp_path / "a.json"
    store.write_once(path, b"first\n")
    with pytest.raises(store.AlreadyWritten, match=r"a\.json"):
        store.write_once(path, b"second\n")
    assert path.read_bytes() == b"first\n"


def test_the_file_is_read_only(tmp_path: Path) -> None:
    path = tmp_path / "a.json"
    store.write_once(path, b"x")
    assert stat.S_IMODE(path.stat().st_mode) == 0o444
    with pytest.raises(PermissionError), path.open("ab"):
        pass


def test_a_failed_write_leaves_no_half_file(tmp_path: Path) -> None:
    path = tmp_path / "a.json"
    with pytest.raises(TypeError):
        store.write_once(path, "not bytes")  # type: ignore[arg-type]
    assert not path.exists()
    store.write_once(path, b"fine")  # the path is free again


def test_run_ids_are_checked_and_the_folder_is_made(tmp_path: Path) -> None:
    assert store.run_dir(tmp_path, "skeleton-1").is_dir()
    for bad in ("", "-a", "A", "a_b", "a/b", "..", "a" * 65, "a b"):
        with pytest.raises(ValueError, match="run ID"):
            store.run_dir(tmp_path, bad)
    assert store.run_dir(tmp_path, "a" * 64).is_dir()


def test_resume_skips_every_id_with_a_reply_file(tmp_path: Path) -> None:
    one, two, three = (
        a_call("NCT00000001"),
        a_call("NCT00000002"),
        a_call("NCT00000003", "exclusion"),
    )
    for call in (one, three):
        store.save_reply(tmp_path, reply_record(call))
    store.save_request(tmp_path, request_record(two))  # a request alone is not a reply
    store.save_attempt(tmp_path, attempt(two.request_id, 1))  # nor is a failed attempt
    assert store.saved_replies(tmp_path) == {one.request_id, three.request_id}
    pending = [c for c in (one, two, three) if c.request_id not in store.saved_replies(tmp_path)]
    assert pending == [two]


def test_a_saved_reply_reads_back_as_written(tmp_path: Path) -> None:
    record = reply_record(a_call())
    store.save_reply(tmp_path, record)
    assert store.read_reply(tmp_path, record.request_id) == record
    assert (tmp_path / record.filename).read_bytes() == dump(record)
    with pytest.raises(store.AlreadyWritten):
        store.save_reply(tmp_path, record)


def test_a_re_saved_request_with_identical_bytes_passes_and_writes_nothing(tmp_path: Path) -> None:
    record = request_record(a_call())
    assert store.save_request(tmp_path, record) is True
    path = tmp_path / record.filename
    before = path.stat().st_mtime_ns
    assert store.save_request(tmp_path, request_record(a_call())) is False
    assert path.stat().st_mtime_ns == before


def test_a_re_saved_request_with_different_bytes_is_refused(tmp_path: Path) -> None:
    call = a_call()
    store.save_request(tmp_path, request_record(call))
    path = tmp_path / f"{call.request_id}.request.json"
    before = path.read_bytes()
    other = request_record(call, "ollama")  # a different body for the same ID
    with pytest.raises(store.RequestChanged, match="identical request"):
        store.save_request(tmp_path, other)
    assert path.read_bytes() == before


def test_attempts_are_numbered_one_two_three_and_counted_across_restarts(tmp_path: Path) -> None:
    rid = a_call().request_id
    other = a_call("NCT00000002").request_id
    assert store.attempt_count(tmp_path, rid) == 0
    for n in (1, 2, 3):
        store.save_attempt(tmp_path, attempt(rid, n))
        assert store.attempt_count(tmp_path, rid) == n
        assert (tmp_path / f"{rid}.attempt-{n}.json").is_file()
    store.save_attempt(tmp_path, attempt(other, 1))
    assert store.attempt_count(tmp_path, rid) == 3  # another request's attempts are not counted
    with pytest.raises(store.AlreadyWritten):
        store.save_attempt(tmp_path, attempt(rid, 2))
    assert load(AttemptRecord, (tmp_path / f"{rid}.attempt-3.json").read_bytes()).n == 3


def test_a_request_id_that_is_not_a_valid_id_never_reaches_the_file_system(tmp_path: Path) -> None:
    for bad in ("../x", "a/b", "a.b", "*", ""):
        with pytest.raises(ValueError, match="not a valid request ID"):
            store.attempt_count(tmp_path, bad)
        with pytest.raises(ValueError, match="not a valid request ID"):
            store.read_reply(tmp_path, bad)


def test_the_type_round_trips_through_the_store(tmp_path: Path) -> None:
    record = reply_record(a_call(), "ollama")
    store.save_reply(tmp_path, record)
    assert isinstance(store.read_reply(tmp_path, record.request_id), ReplyRecord)
