"""The Anthropic standard backend against fakes (Phase 1 IMPLEMENTATION doc §6; ``planning/07`` §6.1, §6.2).

No test calls a method of a real ``anthropic.Anthropic`` client, and nothing waits or touches the network.
Constructing one client with an obviously fake key, to read its ``max_retries``, is the only use of the real
class.
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from pathlib import Path

import anthropic
import pytest
from anthropic._constants import ANTHROPIC_API_VERSION

from nightingale_coxcomb.instrument.request_body import anthropic_body
from nightingale_coxcomb.instrument.request_builder import MatchingCall, Refused
from nightingale_coxcomb.run import backends, store
from nightingale_coxcomb.run.backends import RequestRejected, run_anthropic_standard
from nightingale_coxcomb.run.records import (
    AttemptRecord,
    ModelMismatch,
    ReplyRecord,
    RequestRecord,
    load,
    view_of,
)
from tests.fake_backends import (
    Clock,
    FakeAnthropic,
    as_client,
    connection_error,
    context,
    status_error,
    timeout_error,
)
from tests.runs import a_call, anthropic_message

FAKE_KEY = "not-a-real-key-only-for-max-retries"


def two_calls() -> list[MatchingCall]:
    return [a_call("NCT00000001"), a_call("NCT00000002", "exclusion")]


def attempt_files(directory: Path) -> list[str]:
    return sorted(p.name for p in directory.glob("*.attempt-*.json"))


def reply_of(directory: Path, call: MatchingCall) -> ReplyRecord:
    return store.read_reply(directory, call.request_id)


# --- the client and the pinned versions ---------------------------------------


def test_the_client_is_made_with_the_sdks_own_retries_off() -> None:
    client = backends.make_client(FAKE_KEY)  # nothing is called on it
    assert client.max_retries == 0


def test_the_sdk_and_api_versions_are_pinned_so_an_upgrade_fails_loudly() -> None:
    """Settles Phase 1 IMPLEMENTATION doc §15's first item: the API version is `_constants`' own constant."""
    assert anthropic.__version__ == "2.17.0"
    assert ANTHROPIC_API_VERSION == "2026-10-21"


# --- the happy path -----------------------------------------------------------


def test_a_reply_is_saved_with_its_request_and_full_provenance(tmp_path: Path) -> None:
    call = a_call()
    seen: list[bool] = []
    fake = FakeAnthropic(
        [anthropic_message('{"0": ["r", [0], "included"]}')],
        on_create=lambda _body: seen.append(
            (tmp_path / f"{call.request_id}.request.json").is_file()
        ),
    )
    summary = run_anthropic_standard(as_client(fake), [call], context(tmp_path))
    assert (summary.sent, summary.skipped, summary.no_reply) == (1, 0, 0)
    assert seen == [True], "the request record must be saved before the request is sent"
    assert fake.sent == [
        anthropic_body(call, model="claude-haiku-5-5", effort="medium", max_tokens=8000)
    ]
    record = reply_of(tmp_path, call)
    assert record.outcome == "reply"
    assert record.reply is not None and record.reply["stop_reason"] == "end_turn"
    assert record.reply["usage"] == {
        **record.reply["usage"],
        "input_tokens": 10,
        "output_tokens": 5,
    }
    p = record.provenance
    assert (p.backend, p.requested_model, p.answering_model) == (
        "anthropic-standard",
        "claude-haiku-5-5",
        "claude-haiku-5-5",
    )
    assert p.attempts == 1 and p.seconds == 1.0 and p.lock_sha256 is None
    assert p.anthropic is not None
    assert (p.anthropic.sdk_version, p.anthropic.api_version) == ("2.17.0", "2026-10-21")
    assert (p.anthropic.effort, p.anthropic.max_tokens) == ("medium", 8000)
    assert p.anthropic.request_id_header == "req_1" and p.anthropic.batch_id is None
    assert (
        p.request_sha256
        == load(
            RequestRecord, (tmp_path / f"{call.request_id}.request.json").read_bytes()
        ).body_sha256
    )
    assert (
        p.git_commit == "a" * 40
        and p.git_clean is True
        and p.inputs == {"trec2021-queries": "b" * 64}
    )
    assert view_of(record).text == '{"0": ["r", [0], "included"]}'


def test_resume_sends_nothing_for_a_request_that_has_a_reply(tmp_path: Path) -> None:
    calls = two_calls()
    first = FakeAnthropic()
    run_anthropic_standard(as_client(first), calls[:1], context(tmp_path))
    second = FakeAnthropic()
    summary = run_anthropic_standard(as_client(second), calls, context(tmp_path))
    assert (summary.sent, summary.skipped) == (1, 1)
    assert [b["messages"][0]["content"] for b in second.sent] == [calls[1].user]


# --- transport failures -------------------------------------------------------


@pytest.mark.parametrize(
    "failure",
    [
        connection_error(),
        timeout_error(),
        status_error(408, "timeout_error"),
        status_error(409, "conflict_error"),
        status_error(429, "rate_limit_error"),
        status_error(500, "api_error"),
        status_error(529, "overloaded_error"),
    ],
    ids=["connection", "timeout", "408", "409", "429", "500", "529"],
)
def test_a_transport_failure_is_an_attempt_file_then_a_retry_after_the_wait(
    tmp_path: Path, failure: Exception
) -> None:
    call, clock = a_call(), Clock()
    fake = FakeAnthropic([failure, anthropic_message()])
    summary = run_anthropic_standard(as_client(fake), [call], context(tmp_path, clock))
    assert summary.no_reply == 0
    assert clock.slept == [5]
    assert attempt_files(tmp_path) == [f"{call.request_id}.attempt-1.json"]
    assert len(fake.sent) == 2 and fake.sent[0] == fake.sent[1], (
        "the retry is the identical request"
    )
    assert reply_of(tmp_path, call).provenance.attempts == 2
    record = load(AttemptRecord, (tmp_path / f"{call.request_id}.attempt-1.json").read_bytes())
    assert record.error_type == type(failure).__name__


def test_408_and_409_are_transport_failures_as_the_installed_sdks_own_rule_says() -> None:
    """The SDK's `_should_retry` retries 408 and 409 (`_base_client.py` lines 1021, 1026); our client has
    `max_retries=0`, so ours copies it. The fake builds the SDK's own error classes for them."""
    assert isinstance(status_error(408), anthropic.RequestTimeoutError)
    assert isinstance(status_error(409), anthropic.ConflictError)
    assert backends.is_transport_failure(status_error(408))
    assert backends.is_transport_failure(status_error(409))
    for code in (400, 401, 403, 404, 413):
        assert not backends.is_transport_failure(status_error(code)), code


def test_the_waits_are_5_then_20_then_60_and_the_fourth_attempt_can_answer(tmp_path: Path) -> None:
    call, clock = a_call(), Clock()
    fake = FakeAnthropic(
        [connection_error(), status_error(500), status_error(429), anthropic_message()]
    )
    run_anthropic_standard(as_client(fake), [call], context(tmp_path, clock))
    assert clock.slept == [5, 20, 60]
    assert len(attempt_files(tmp_path)) == 3
    assert reply_of(tmp_path, call).provenance.attempts == 4
    assert reply_of(tmp_path, call).outcome == "reply"


def test_the_fourth_failure_is_a_no_reply_record_and_the_run_goes_on(tmp_path: Path) -> None:
    first, second = two_calls()
    clock = Clock()
    fake = FakeAnthropic([connection_error()] * 4 + [anthropic_message()])
    summary = run_anthropic_standard(as_client(fake), [first, second], context(tmp_path, clock))
    assert (summary.sent, summary.no_reply) == (2, 1)
    assert clock.slept == [5, 20, 60], "no wait after the last attempt"
    assert len(attempt_files(tmp_path)) == 4
    record = reply_of(tmp_path, first)
    assert (record.outcome, record.reply) == ("no reply", None)
    assert record.provenance.attempts == 4 and record.provenance.answering_model is None
    assert view_of(record).stop == "no reply"
    assert reply_of(tmp_path, second).outcome == "reply"
    assert len(fake.sent) == 5, "4 attempts for the first request, then 1 for the second"


def test_attempts_are_counted_across_a_restart(tmp_path: Path) -> None:
    """A request that already used 2 attempts in an earlier process has 2 left, not 4."""
    call = a_call("NCT00000009")
    for n in (1, 2):
        store.save_attempt(
            tmp_path,
            AttemptRecord(
                request_id=call.request_id,
                n=n,
                utc="2026-12-07T16:04:05Z",
                error_type="APIConnectionError",
                message="x",
                status_code=None,
                batch_id=None,
            ),
        )
    fake = FakeAnthropic([connection_error(), connection_error(), anthropic_message()])
    run_anthropic_standard(as_client(fake), [call], context(tmp_path))
    assert len(fake.sent) == 2, "the third and fourth attempts only, and both failed"
    assert reply_of(tmp_path, call).outcome == "no reply"
    assert len(attempt_files(tmp_path)) == 4


def test_a_restart_that_finds_the_attempts_used_up_writes_no_reply_without_calling(
    tmp_path: Path,
) -> None:
    call = a_call()
    for n in (1, 2, 3, 4):
        store.save_attempt(
            tmp_path,
            AttemptRecord(
                request_id=call.request_id,
                n=n,
                utc="2026-12-07T16:04:05Z",
                error_type="APIConnectionError",
                message="x",
                status_code=None,
                batch_id=None,
            ),
        )
    fake = FakeAnthropic()
    summary = run_anthropic_standard(as_client(fake), [call], context(tmp_path))
    assert fake.sent == [] and summary.no_reply == 1
    assert reply_of(tmp_path, call).outcome == "no reply"


# --- rejections ---------------------------------------------------------------


@pytest.mark.parametrize("code", [400, 401, 403, 404, 413])
def test_any_other_http_error_is_a_rejection_not_a_failure_of_the_arm(
    tmp_path: Path, code: int
) -> None:
    first, second = two_calls()
    clock = Clock()
    fake = FakeAnthropic([status_error(code, "invalid_request_error")])
    with pytest.raises(RequestRejected, match=str(code)):
        run_anthropic_standard(as_client(fake), [first, second], context(tmp_path, clock))
    assert len(fake.sent) == 1, "the run stopped: the second request was never sent"
    assert clock.slept == [], "never retried"
    assert store.saved_replies(tmp_path) == set(), "no reply record: it is never the arm's failure"
    assert attempt_files(tmp_path) == [f"{first.request_id}.attempt-1.json"]
    record = load(AttemptRecord, (tmp_path / f"{first.request_id}.attempt-1.json").read_bytes())
    assert record.status_code == code


# --- a reply that came back ---------------------------------------------------


@pytest.mark.parametrize("stop", ["refusal", "max_tokens", "end_turn", "pause_turn"])
def test_a_reply_is_never_retried_whatever_its_stop_reason(tmp_path: Path, stop: str) -> None:
    call, clock = a_call(), Clock()
    fake = FakeAnthropic([anthropic_message("text", stop)])
    run_anthropic_standard(as_client(fake), [call], context(tmp_path, clock))
    assert len(fake.sent) == 1 and clock.slept == []
    record = reply_of(tmp_path, call)
    assert record.outcome == "reply" and record.reply is not None
    assert record.reply["stop_reason"] == stop


def test_a_model_mismatch_is_saved_first_then_raised_and_never_parsed(tmp_path: Path) -> None:
    first, second = two_calls()
    other = {**anthropic_message(), "model": "claude-sonnet-5-5"}
    fake = FakeAnthropic([other])
    with pytest.raises(ModelMismatch, match="claude-sonnet-5-5"):
        run_anthropic_standard(as_client(fake), [first, second], context(tmp_path))
    assert len(fake.sent) == 1, "the run stopped"
    record = reply_of(tmp_path, first)
    assert record.provenance.answering_model == "claude-sonnet-5-5"
    assert record.reply is not None and record.reply["model"] == "claude-sonnet-5-5"
    with pytest.raises(ModelMismatch):
        view_of(record)


# --- the guards ---------------------------------------------------------------


def test_a_patient_outside_trec_2021_is_refused_before_anything_is_sent_or_written(
    tmp_path: Path,
) -> None:
    good, bad = a_call(), a_call("NCT00000002", patient="sigir-20141")
    fake = FakeAnthropic()
    with pytest.raises(Refused, match="sigir-20141"):
        run_anthropic_standard(as_client(fake), [good, bad], context(tmp_path))
    assert fake.sent == [] and list(tmp_path.iterdir()) == []


class Shifty(Sequence[MatchingCall]):
    """A call list that shows the upfront check a good call, and the loop a bad one: the second guard."""

    def __init__(self, good: MatchingCall, bad: MatchingCall) -> None:
        self.good, self.bad, self.passes = good, bad, 0

    def __iter__(self) -> Iterator[MatchingCall]:
        self.passes += 1
        yield self.good if self.passes == 1 else self.bad

    def __len__(self) -> int:
        return 1

    def __getitem__(self, index: int) -> MatchingCall:  # type: ignore[override]
        raise NotImplementedError


def test_each_calls_patient_is_checked_again_just_before_sending(tmp_path: Path) -> None:
    fake = FakeAnthropic()
    shifty = Shifty(a_call(), a_call("NCT00000002", patient="sigir-20141"))
    with pytest.raises(Refused, match="sigir-20141"):
        run_anthropic_standard(as_client(fake), shifty, context(tmp_path))
    assert fake.sent == []


def test_a_repeated_request_id_is_refused(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="twice"):
        run_anthropic_standard(as_client(FakeAnthropic()), [a_call(), a_call()], context(tmp_path))


def test_a_resumed_run_that_would_send_a_different_request_is_refused(tmp_path: Path) -> None:
    call = a_call()
    store.save_request(
        tmp_path, backends._request_record(call, "anthropic-standard", {"model": "other"})
    )
    fake = FakeAnthropic()
    with pytest.raises(store.RequestChanged):
        run_anthropic_standard(as_client(fake), [call], context(tmp_path))
    assert fake.sent == []
