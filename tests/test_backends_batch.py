"""The Anthropic Batch backend against a fake Batches client (Phase 1 IMPLEMENTATION doc §6).

Results are matched by ``custom_id`` and never by position; an ``errored`` or ``expired`` result is a
transport failure, resubmitted and counted, and the fourth failure is "no reply"; an
``invalid_request_error`` is our request, and stops the run. No real client is called, and nothing touches
the network.
"""

from __future__ import annotations

import dataclasses
import json
import random
from collections.abc import Callable
from pathlib import Path

import pytest
from anthropic.types.messages import MessageBatchIndividualResponse

from nightingale_coxcomb.instrument.request_builder import MatchingCall, Refused
from nightingale_coxcomb.run import store
from nightingale_coxcomb.run.backends import (
    BatchError,
    OpenBatch,
    RequestRejected,
    batch_collect,
    batch_submit,
)
from nightingale_coxcomb.run.records import (
    BatchRecord,
    CollectedRecord,
    ModelMismatch,
    ReplyRecord,
    load,
    view_of,
)
from tests.fake_backends import (
    FakeAnthropic,
    as_client,
    canceled,
    context,
    errored,
    expired,
    succeeded,
)
from tests.runs import a_call, anthropic_message, reply_record

CALLS = [a_call(f"NCT0000000{i}") for i in (1, 2, 3)]
IDS = [c.request_id for c in CALLS]


def message_for(call_id: str) -> dict[str, object]:
    return anthropic_message(f"answer for {call_id}")


def collected_of(directory: Path, n: int = 1) -> CollectedRecord:
    return load(CollectedRecord, (directory / f"batch-{n}.collected.json").read_bytes())


def submitted(
    tmp_path: Path, fake: FakeAnthropic, calls: list[MatchingCall] = CALLS
) -> BatchRecord:
    record = batch_submit(as_client(fake), calls, context(tmp_path))
    assert record is not None
    return record


def ended(fake: FakeAnthropic, *items: MessageBatchIndividualResponse) -> None:
    fake.batches.status = "ended"
    fake.batches.result_items = list(items)


# --- submit -------------------------------------------------------------------


def test_submit_creates_one_batch_keyed_by_request_id_and_writes_batch_1(tmp_path: Path) -> None:
    fake = FakeAnthropic()
    record = submitted(tmp_path, fake)
    [requests] = fake.batches.created
    assert [r["custom_id"] for r in requests] == IDS
    for call, request in zip(CALLS, requests, strict=True):
        saved = json.loads((tmp_path / f"{call.request_id}.request.json").read_bytes())
        assert request["params"] == saved["body"], "what is sent is what was saved"
        assert saved["backend"] == "anthropic-batch"
        assert set(request["params"]) == {
            "model",
            "max_tokens",
            "system",
            "messages",
            "output_config",
        }
    assert (record.n, record.batch_id, record.request_ids) == (1, "msgbatch_1", tuple(IDS))
    on_disk = load(BatchRecord, (tmp_path / "batch-1.json").read_bytes())
    assert on_disk == record and on_disk.created_utc == "2026-12-07T16:04:05Z"
    with pytest.raises(store.AlreadyWritten):
        store.write_once(tmp_path / "batch-1.json", b"x")


def test_submitting_with_an_open_batch_is_refused_and_creates_nothing(tmp_path: Path) -> None:
    fake = FakeAnthropic()
    submitted(tmp_path, fake)
    with pytest.raises(OpenBatch, match="batch-collect"):
        batch_submit(as_client(fake), CALLS, context(tmp_path))
    assert len(fake.batches.created) == 1


def test_the_open_batch_message_names_the_command_the_caller_gives(tmp_path: Path) -> None:
    fake = FakeAnthropic()
    submitted(tmp_path, fake)
    with pytest.raises(OpenBatch, match=r"run batch-collect --run r7 first"):
        batch_submit(
            as_client(fake), CALLS, context(tmp_path), collect_command="batch-collect --run r7"
        )


def test_only_requests_without_a_reply_are_submitted(tmp_path: Path) -> None:
    fake = FakeAnthropic()
    store.save_reply(tmp_path, reply_record(CALLS[0], "anthropic-batch"))
    record = submitted(tmp_path, fake)
    assert record.request_ids == tuple(IDS[1:])


def test_nothing_to_submit_when_every_request_has_a_reply(tmp_path: Path) -> None:
    for call in CALLS:
        store.save_reply(tmp_path, reply_record(call, "anthropic-batch"))
    fake = FakeAnthropic()
    assert batch_submit(as_client(fake), CALLS, context(tmp_path)) is None
    assert fake.batches.created == []


def test_a_patient_outside_trec_2021_is_refused_before_a_batch_is_created(tmp_path: Path) -> None:
    fake = FakeAnthropic()
    with pytest.raises(Refused):
        batch_submit(
            as_client(fake),
            [*CALLS, a_call("NCT00000009", patient="sigir-20141")],
            context(tmp_path),
        )
    assert fake.batches.created == [] and list(tmp_path.iterdir()) == []


# --- collect ------------------------------------------------------------------


def test_collecting_before_the_end_prints_the_status_and_writes_nothing(tmp_path: Path) -> None:
    fake = FakeAnthropic()
    submitted(tmp_path, fake)
    before = sorted(p.name for p in tmp_path.iterdir())
    said: list[str] = []
    ctx = dataclasses.replace(context(tmp_path), say=said.append)
    assert batch_collect(as_client(fake), CALLS, ctx) is None
    assert sorted(p.name for p in tmp_path.iterdir()) == before
    [line] = said
    assert "in_progress" in line and "processing 2" in line and "Nothing written" in line


def test_collecting_with_no_open_batch_does_nothing(tmp_path: Path) -> None:
    assert batch_collect(as_client(FakeAnthropic()), CALLS, context(tmp_path)) is None


def test_results_in_shuffled_order_are_matched_by_custom_id_never_by_position(
    tmp_path: Path,
) -> None:
    fake = FakeAnthropic()
    record = submitted(tmp_path, fake)
    items = [succeeded(i, message_for(i)) for i in IDS]
    random.Random(7).shuffle(items)
    assert [i.custom_id for i in items] != IDS
    ended(fake, *items)
    collected = batch_collect(as_client(fake), CALLS, context(tmp_path))
    assert collected is not None and set(collected.succeeded) == set(IDS)
    for call in CALLS:
        reply = store.read_reply(tmp_path, call.request_id)
        assert view_of(reply).text == f"answer for {call.request_id}"
        p = reply.provenance
        assert p.backend == "anthropic-batch" and p.attempts == 1 and p.seconds is None
        assert p.anthropic is not None
        assert p.anthropic.batch_id == record.batch_id and p.anthropic.request_id_header is None
        assert p.started_utc == record.created_utc
    on_disk = collected_of(tmp_path)
    assert on_disk == collected and on_disk.n == 1 and on_disk.batch_id == "msgbatch_1"
    with pytest.raises(store.AlreadyWritten):
        store.write_once(tmp_path / "batch-1.collected.json", b"x")
    assert batch_collect(as_client(fake), CALLS, context(tmp_path)) is None, "nothing left open"


def test_an_unknown_custom_id_is_refused_and_nothing_is_written(tmp_path: Path) -> None:
    fake = FakeAnthropic()
    submitted(tmp_path, fake)
    ended(fake, *[succeeded(i) for i in IDS], succeeded("trec-20211__NCT99999999__inc"))
    before = sorted(p.name for p in tmp_path.iterdir())
    with pytest.raises(BatchError, match="NCT99999999"):
        batch_collect(as_client(fake), CALLS, context(tmp_path))
    assert sorted(p.name for p in tmp_path.iterdir()) == before


def test_a_request_the_batch_never_answered_is_refused_and_nothing_is_written(
    tmp_path: Path,
) -> None:
    fake = FakeAnthropic()
    submitted(tmp_path, fake)
    ended(fake, succeeded(IDS[0]), succeeded(IDS[1]))
    before = sorted(p.name for p in tmp_path.iterdir())
    with pytest.raises(BatchError, match=IDS[2]):
        batch_collect(as_client(fake), CALLS, context(tmp_path))
    assert sorted(p.name for p in tmp_path.iterdir()) == before


def test_a_custom_id_that_comes_back_twice_is_refused(tmp_path: Path) -> None:
    fake = FakeAnthropic()
    submitted(tmp_path, fake)
    ended(fake, *[succeeded(i) for i in IDS], succeeded(IDS[0]))
    with pytest.raises(BatchError, match="twice"):
        batch_collect(as_client(fake), CALLS, context(tmp_path))


# --- failures -----------------------------------------------------------------


@pytest.mark.parametrize("failing", [errored, expired], ids=["errored", "expired"])
def test_an_errored_or_expired_result_is_an_attempt_and_is_resubmitted(
    tmp_path: Path, failing: Callable[[str], MessageBatchIndividualResponse]
) -> None:
    fake = FakeAnthropic()
    submitted(tmp_path, fake)
    ended(fake, succeeded(IDS[0]), failing(IDS[1]), succeeded(IDS[2]))
    collected = batch_collect(as_client(fake), CALLS, context(tmp_path))
    assert collected is not None
    assert (collected.succeeded, collected.resubmit) == ((IDS[0], IDS[2]), (IDS[1],))
    assert store.attempt_count(tmp_path, IDS[1]) == 1
    assert IDS[1] not in store.saved_replies(tmp_path)
    # The next submit sends exactly the one that is left, as batch 2.
    fake.batches.status = "in_progress"
    again = batch_submit(as_client(fake), CALLS, context(tmp_path))
    assert again is not None and (again.n, again.request_ids) == (2, (IDS[1],))
    assert [r["custom_id"] for r in fake.batches.created[1]] == [IDS[1]]


def test_the_fourth_failure_is_a_no_reply_record(tmp_path: Path) -> None:
    fake, call = FakeAnthropic(), CALLS[0]
    for round_number in range(1, 5):
        record = batch_submit(as_client(fake), [call], context(tmp_path))
        assert record is not None and record.n == round_number
        ended(fake, errored(call.request_id, "overloaded_error"))
        collected = batch_collect(as_client(fake), [call], context(tmp_path))
        assert collected is not None
        if round_number < 4:
            assert collected.resubmit == (call.request_id,) and not collected.no_reply
    assert collected is not None and collected.no_reply == (call.request_id,)
    reply = store.read_reply(tmp_path, call.request_id)
    assert (reply.outcome, reply.reply) == ("no reply", None)
    assert reply.provenance.attempts == 4 and reply.provenance.answering_model is None
    assert store.attempt_count(tmp_path, call.request_id) == 4
    assert batch_submit(as_client(fake), [call], context(tmp_path)) is None, "a no-reply is final"


def test_an_invalid_request_error_stops_the_run_after_everything_else_is_saved(
    tmp_path: Path,
) -> None:
    fake = FakeAnthropic()
    submitted(tmp_path, fake)
    ended(fake, succeeded(IDS[0]), errored(IDS[1], "invalid_request_error"), succeeded(IDS[2]))
    with pytest.raises(RequestRejected, match="invalid_request_error"):
        batch_collect(as_client(fake), CALLS, context(tmp_path))
    assert store.saved_replies(tmp_path) == {IDS[0], IDS[2]}, "the paid-for replies are kept"
    assert store.attempt_count(tmp_path, IDS[1]) == 1
    assert collected_of(tmp_path).rejected == (IDS[1],)
    assert IDS[1] not in store.saved_replies(tmp_path), (
        "never a no-reply: it is not the arm's failure"
    )


def test_a_canceled_result_is_an_error_for_a_person_to_read(tmp_path: Path) -> None:
    fake = FakeAnthropic()
    submitted(tmp_path, fake)
    ended(fake, succeeded(IDS[0]), canceled(IDS[1]), succeeded(IDS[2]))
    with pytest.raises(BatchError, match="canceled"):
        batch_collect(as_client(fake), CALLS, context(tmp_path))
    assert collected_of(tmp_path).canceled == (IDS[1],)
    assert store.saved_replies(tmp_path) == {IDS[0], IDS[2]}


def test_a_model_mismatch_is_saved_then_raised_with_the_others_kept(tmp_path: Path) -> None:
    fake = FakeAnthropic()
    submitted(tmp_path, fake)
    other = {**anthropic_message("x"), "model": "claude-sonnet-5-5"}
    ended(fake, succeeded(IDS[0]), succeeded(IDS[1], other), succeeded(IDS[2]))
    with pytest.raises(ModelMismatch, match="claude-sonnet-5-5"):
        batch_collect(as_client(fake), CALLS, context(tmp_path))
    assert store.saved_replies(tmp_path) == set(IDS)
    reply: ReplyRecord = store.read_reply(tmp_path, IDS[1])
    with pytest.raises(ModelMismatch):
        view_of(reply)
    assert collected_of(tmp_path).n == 1


# --- an interrupted batch-collect can be run again (step 6b) ----------------------------
#
# Opus's scenario: a collect interrupted after its first reply was saved wedged on `AlreadyWritten` forever,
# and one interrupted after an expiry's attempt file would have written a second attempt for the one expiry.
# The interruption is a `KeyboardInterrupt` raised right after a store write lands, as Ctrl-C would.


def interrupt_after(monkeypatch: pytest.MonkeyPatch, name: str, nth: int = 1) -> None:
    original = getattr(store, name)
    seen = 0

    def writes_then_interrupts(*args: object, **kwargs: object) -> None:
        nonlocal seen
        original(*args, **kwargs)
        seen += 1
        if seen == nth:
            raise KeyboardInterrupt

    monkeypatch.setattr(store, name, writes_then_interrupts)


def each_request_once(collected: CollectedRecord, ids: list[str] = IDS) -> None:
    listed = [
        *collected.succeeded,
        *collected.resubmit,
        *collected.no_reply,
        *collected.rejected,
        *collected.canceled,
    ]
    assert sorted(listed) == sorted(ids), "every request is in exactly one category, once"


def test_a_collect_interrupted_after_its_first_reply_can_be_run_again(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake = FakeAnthropic()
    submitted(tmp_path, fake)
    ended(fake, *[succeeded(i, message_for(i)) for i in IDS])
    interrupt_after(monkeypatch, "save_reply")
    with pytest.raises(KeyboardInterrupt):
        batch_collect(as_client(fake), CALLS, context(tmp_path))
    assert store.saved_replies(tmp_path) == {IDS[0]}
    assert not (tmp_path / "batch-1.collected.json").exists()
    first_bytes = (tmp_path / f"{IDS[0]}.reply.json").read_bytes()
    monkeypatch.undo()
    collected = batch_collect(
        as_client(fake), CALLS, context(tmp_path)
    )  # was AlreadyWritten, forever
    assert collected is not None and collected.succeeded == tuple(IDS)
    each_request_once(collected)
    assert (tmp_path / f"{IDS[0]}.reply.json").read_bytes() == first_bytes, (
        "written once, untouched"
    )
    assert collected_of(tmp_path) == collected
    assert [view_of(store.read_reply(tmp_path, i)).text for i in IDS] == [
        f"answer for {i}" for i in IDS
    ]


@pytest.mark.parametrize("failing", [errored, expired], ids=["errored", "expired"])
def test_a_collect_interrupted_after_an_attempt_file_writes_no_second_attempt(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    failing: Callable[[str], MessageBatchIndividualResponse],
) -> None:
    fake = FakeAnthropic()
    record = submitted(tmp_path, fake)
    ended(fake, succeeded(IDS[0]), failing(IDS[1]), succeeded(IDS[2]))
    interrupt_after(monkeypatch, "save_attempt")
    with pytest.raises(KeyboardInterrupt):
        batch_collect(as_client(fake), CALLS, context(tmp_path))
    assert store.attempt_count(tmp_path, IDS[1]) == 1 and store.saved_replies(tmp_path) == {IDS[0]}
    monkeypatch.undo()
    collected = batch_collect(as_client(fake), CALLS, context(tmp_path))
    assert collected is not None
    assert (collected.succeeded, collected.resubmit) == ((IDS[0], IDS[2]), (IDS[1],))
    each_request_once(collected)
    [saved] = store.attempts(tmp_path, IDS[1])
    assert (saved.n, saved.batch_id) == (1, record.batch_id), (
        "one expiry, one attempt, from this Batch"
    )
    # ... and the next submit sends exactly that one request, as batch 2.
    again = batch_submit(as_client(fake), CALLS, context(tmp_path))
    assert again is not None and again.request_ids == (IDS[1],)


def test_the_batch_that_made_an_attempt_is_recorded_on_it(tmp_path: Path) -> None:
    fake = FakeAnthropic()
    submitted(tmp_path, fake)
    ended(fake, succeeded(IDS[0]), expired(IDS[1]), succeeded(IDS[2]))
    batch_collect(as_client(fake), CALLS, context(tmp_path))
    [saved] = store.attempts(tmp_path, IDS[1])
    assert saved.batch_id == "msgbatch_1" and saved.error_type == "expired"


def three_rounds_of_failure(tmp_path: Path, fake: FakeAnthropic, call: MatchingCall) -> None:
    for _ in range(3):
        batch_submit(as_client(fake), [call], context(tmp_path))
        ended(fake, errored(call.request_id, "overloaded_error"))
        batch_collect(as_client(fake), [call], context(tmp_path))
    assert store.attempt_count(tmp_path, call.request_id) == 3


def test_a_fourth_attempt_interrupted_before_its_no_reply_record_gets_it_on_the_rerun(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake, call = FakeAnthropic(), CALLS[0]
    three_rounds_of_failure(tmp_path, fake, call)
    batch_submit(as_client(fake), [call], context(tmp_path))
    ended(fake, errored(call.request_id, "overloaded_error"))
    interrupt_after(monkeypatch, "save_attempt")
    with pytest.raises(KeyboardInterrupt):
        batch_collect(as_client(fake), [call], context(tmp_path))
    assert store.attempt_count(tmp_path, call.request_id) == 4
    assert call.request_id not in store.saved_replies(tmp_path), "interrupted before the record"
    monkeypatch.undo()
    collected = batch_collect(as_client(fake), [call], context(tmp_path))
    assert collected is not None and collected.no_reply == (call.request_id,)
    assert store.attempt_count(tmp_path, call.request_id) == 4, "no fifth attempt"
    reply = store.read_reply(tmp_path, call.request_id)
    assert (reply.outcome, reply.provenance.attempts) == ("no reply", 4)
    each_request_once(collected, [call.request_id])


def test_a_collect_interrupted_after_the_no_reply_record_counts_it_once_on_the_rerun(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake, call = FakeAnthropic(), CALLS[0]
    three_rounds_of_failure(tmp_path, fake, call)
    batch_submit(as_client(fake), [call], context(tmp_path))
    ended(fake, errored(call.request_id, "overloaded_error"))
    interrupt_after(monkeypatch, "save_reply")
    with pytest.raises(KeyboardInterrupt):
        batch_collect(as_client(fake), [call], context(tmp_path))
    assert store.read_reply(tmp_path, call.request_id).outcome == "no reply"
    monkeypatch.undo()
    collected = batch_collect(as_client(fake), [call], context(tmp_path))
    assert collected is not None and collected.no_reply == (call.request_id,)
    assert store.attempt_count(tmp_path, call.request_id) == 4
    each_request_once(collected, [call.request_id])


def test_an_invalid_request_error_interrupted_after_its_attempt_still_lands_in_rejected(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake = FakeAnthropic()
    submitted(tmp_path, fake)
    ended(fake, succeeded(IDS[0]), errored(IDS[1], "invalid_request_error"), succeeded(IDS[2]))
    interrupt_after(monkeypatch, "save_attempt")
    with pytest.raises(KeyboardInterrupt):
        batch_collect(as_client(fake), CALLS, context(tmp_path))
    monkeypatch.undo()
    with pytest.raises(RequestRejected, match="invalid_request_error"):
        batch_collect(as_client(fake), CALLS, context(tmp_path))
    collected = collected_of(tmp_path)
    assert (collected.succeeded, collected.rejected) == ((IDS[0], IDS[2]), (IDS[1],))
    each_request_once(collected)
    assert store.attempt_count(tmp_path, IDS[1]) == 1
    assert IDS[1] not in store.saved_replies(tmp_path), "never a no-reply"


def test_a_mismatched_reply_saved_before_the_interruption_is_still_raised_on_the_rerun(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake = FakeAnthropic()
    submitted(tmp_path, fake)
    other = {**anthropic_message("x"), "model": "claude-sonnet-5-5"}
    ended(fake, succeeded(IDS[0], other), succeeded(IDS[1]), succeeded(IDS[2]))
    interrupt_after(monkeypatch, "save_reply")
    with pytest.raises(KeyboardInterrupt):
        batch_collect(as_client(fake), CALLS, context(tmp_path))
    monkeypatch.undo()
    with pytest.raises(ModelMismatch, match="claude-sonnet-5-5"):
        batch_collect(as_client(fake), CALLS, context(tmp_path))
    collected = collected_of(tmp_path)
    assert collected.succeeded == tuple(IDS)
    each_request_once(collected)
