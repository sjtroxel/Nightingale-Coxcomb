"""The free token count and the Models API check, against fakes (IMPLEMENTATION doc §9, items 3; the gate).

No test calls a method of a real ``anthropic.Anthropic`` client. One test reads the installed SDK's own
signature (``inspect``, no call) to pin that the parameters we send are the ones ``count_tokens`` accepts.
"""

from __future__ import annotations

import inspect
from pathlib import Path
from typing import Any

import anthropic
import pytest
from anthropic.resources.messages import Messages

from nightingale_coxcomb.run import backends, gate
from tests.fake_backends import FakeAnthropic, as_client, connection_error, status_error
from tests.runs import a_call, anthropic_request_body

BODY = anthropic_request_body(a_call())


# --- count_tokens ------------------------------------------------------------------------


def test_the_installed_sdks_count_tokens_takes_exactly_what_we_send_and_not_max_tokens() -> None:
    """Pins the claim in ``backends._COUNT_TOKENS_KEYS`` against SDK 2.17.0, without calling anything."""
    accepted = set(inspect.signature(Messages.count_tokens).parameters)
    assert set(backends._COUNT_TOKENS_KEYS) <= accepted
    assert "max_tokens" not in accepted  # the endpoint does not take it
    assert anthropic.__version__ == "2.17.0"


def test_a_request_body_has_nothing_count_tokens_would_miss() -> None:
    """Our five-key body is the four it accepts and ``max_tokens``: nothing is dropped by the narrowing."""
    assert set(BODY) == {*backends._COUNT_TOKENS_KEYS, "max_tokens"}


def test_only_the_parameters_that_endpoint_accepts_are_sent() -> None:
    fake = FakeAnthropic(input_tokens=1234)
    assert backends.count_input_tokens(as_client(fake), BODY) == 1234
    (sent,) = fake.counted
    assert set(sent) == {"model", "system", "messages", "output_config"}
    assert "max_tokens" not in sent
    assert sent["model"] == BODY["model"] and sent["system"] == BODY["system"]
    assert sent["messages"] == BODY["messages"] and sent["output_config"] == BODY["output_config"]


def test_a_count_never_sends_a_paid_request() -> None:
    fake = FakeAnthropic()
    backends.count_input_tokens(as_client(fake), BODY)
    assert fake.sent == [] and fake.batches.created == []


def test_a_body_with_any_other_key_is_refused_rather_than_silently_narrowed() -> None:
    fake = FakeAnthropic()
    with pytest.raises(ValueError, match="thinking"):
        backends.count_input_tokens(as_client(fake), {**BODY, "thinking": {"type": "enabled"}})
    assert fake.counted == []


@pytest.mark.parametrize(
    "error",
    [connection_error(), status_error(401), status_error(429), status_error(500)],
    ids=["connection", "401", "429", "500"],
)
def test_a_failed_count_is_countfailed_and_says_nothing_was_spent(error: Exception) -> None:
    fake = FakeAnthropic()
    fake.count_error = error
    with pytest.raises(backends.CountFailed, match="Nothing was sent or spent"):
        backends.count_input_tokens(as_client(fake), BODY)


@pytest.mark.parametrize("bad", [None, "1000", 12.5, True, -1], ids=repr)
def test_a_count_that_is_not_a_whole_number_of_tokens_is_refused(bad: Any) -> None:
    fake = FakeAnthropic(input_tokens=bad)
    with pytest.raises(backends.CountFailed, match="not a whole number"):
        backends.count_input_tokens(as_client(fake), BODY)


def test_a_count_of_zero_is_a_count() -> None:
    assert backends.count_input_tokens(as_client(FakeAnthropic(input_tokens=0)), BODY) == 0


# --- the Models API check ---------------------------------------------------------------


def test_each_model_is_retrieved_in_order_and_returned_json_ready() -> None:
    fake = FakeAnthropic()
    found = backends.retrieve_models(as_client(fake), ["claude-haiku-5-5", "claude-opus-5-5"])
    assert fake.retrieved == ["claude-haiku-5-5", "claude-opus-5-5"]
    assert [info["id"] for info in found] == ["claude-haiku-5-5", "claude-opus-5-5"]
    assert found[0]["lifecycle"] == "active" and found[0]["max_input_tokens"] == 200000
    assert found[0]["created_at"] == "2026-01-01T00:00:00Z"  # a string, not a datetime


def test_a_model_that_cannot_be_retrieved_stops_the_check_and_returns_nothing() -> None:
    fake = FakeAnthropic()
    fake.missing_models = {"claude-sonnet-5-5"}
    with pytest.raises(backends.ModelsCheckFailed, match="claude-sonnet-5-5"):
        backends.retrieve_models(as_client(fake), ["claude-haiku-5-5", "claude-sonnet-5-5"])


# --- the official gate ------------------------------------------------------------------


def test_the_official_gate_refuses_with_the_reason(tmp_path: Path) -> None:
    with pytest.raises(gate.GateClosed) as caught:
        gate.check_official(tmp_path / "no-lock.json")
    assert str(caught.value) == "no lock: `eval-v1` is not tagged (Phase 2.5)"


def test_a_lock_file_that_exists_is_still_refused_because_phase_1_cannot_verify_it(
    tmp_path: Path,
) -> None:
    lock = tmp_path / "lock.json"
    lock.write_text("{}", encoding="utf-8")
    with pytest.raises(gate.GateClosed, match="cannot verify a lock"):
        gate.check_official(lock)


def test_the_real_lock_path_does_not_exist_in_phase_1() -> None:
    assert not gate.LOCK.exists()
    with pytest.raises(gate.GateClosed, match="no lock"):
        gate.check_official()
