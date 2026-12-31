"""The timed run against a fake: one request at a time, each answer saved as it comes and charged once."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from nightingale_coxcomb.run import backends, spend
from nightingale_coxcomb.situation import SituationError, timing
from tests.demo.run_fixtures import message
from tests.fake_backends import status_error, timeout_error
from tests.situation.test_situation_run import MODEL, Rig, a_request, rig

__all__ = ["rig"]
ANSWER = message('{"rules": []}', MODEL, tokens=(4000, 3000))


def test_each_is_asked_alone_timed_saved_and_charged_at_the_full_price(rig: Rig) -> None:
    ticks = iter([0.0, 12.5, 100.0, 109.0])
    rig.runner.clock = lambda: next(ticks)
    rig.client.script = [ANSWER, ANSWER]
    rig.runner.time("dev-1")
    wanted = json.loads((rig.root / "requests/dev-1.json").read_text())["requests"]
    assert rig.client.sent == [{**one["body"], "timeout": 60.0} for one in wanted]
    assert rig.client.batches.created == []
    # 2 x (4000 x 0.11 + 3000 x 0.55) / 1,000,000 = 0.00418, rounded up to the cent
    assert [(row[3], row[4]) for row in rig.charges()] == [("9", "0.01")]
    said = "\n".join(rig.said)
    assert "d01-low: 12.5 s, 3,000 tokens out" in said
    assert "2 answers: 12.5 s in the middle, 12.5 s the longest, 0 over 20 s; 279 tokens" in said
    rig.runner.time("dev-1")  # nothing is left: nothing is asked, no key, no charge
    assert rig.keys == 1 and len(rig.client.sent) == 2 and len(rig.charges()) == 1


def test_what_came_is_kept_and_charged_when_the_rest_is_stopped(rig: Rig) -> None:
    rig.client.script = [ANSWER, status_error(400, "invalid_request_error")]
    with pytest.raises(backends.RequestRejected):
        rig.runner.time("dev-1")
    assert len(rig.charges()) == 1
    rig.client.script = [ANSWER]
    rig.runner.time("dev-1")
    assert len(rig.client.sent) == 3 and len(rig.charges()) == 2


def test_an_answer_that_never_came_is_written_down_and_asked_again(rig: Rig) -> None:
    rig.client.script = [timeout_error(), ANSWER]
    rig.runner.time("dev-1")
    place = rig.folder / "timed"
    names = sorted(path.name for path in place.iterdir())
    assert names == ["d01-low.failed-1.json", "d02-low.json"]
    ticks = iter([0.0, 3.0])
    rig.runner.clock = lambda: next(ticks)
    rig.client.script = [ANSWER]
    rig.runner.time("dev-1")
    assert (place / "d01-low.json").is_file()
    assert "no answer after" in "\n".join(rig.said) and "APITimeoutError" in "\n".join(rig.said)


def test_a_request_that_timed_out_counts_against_the_wait_though_it_was_answered_later() -> None:
    done = {
        "x": {"seconds": 5.0, "message": {"usage": {"output_tokens": 1000}}},
    }
    assert "met" in timing.summary(done)[-1]
    assert "MISSED" in timing.summary(done, [("x", 60.0, "APITimeoutError")])[-1]


def test_nothing_is_asked_without_his_yes_or_outside_development(rig: Rig) -> None:
    rig.runner.time("dev-1", dry_run=True)
    assert rig.keys == 0
    rig.answers = ["no"]
    with pytest.raises(spend.Declined):
        rig.runner.time("dev-1")
    rig.write([a_request("d01-low")], sets=["b"])
    with pytest.raises(SituationError, match="there is no lock yet"):
        rig.runner.time("dev-1")
    assert rig.client.sent == [] and rig.files() == []


def test_the_bar_for_the_wait() -> None:
    assert timing.holds([5.0] * 19 + [39.0]) and timing.holds([19.0] * 16)
    assert not timing.holds([5.0] * 15 + [21.0])  # one in sixteen is more than one in twenty
    assert not timing.holds([5.0] * 39 + [41.0])
    assert not timing.holds([])


def test_row_8_as_it_was_measured_on_the_preview() -> None:
    """Phase 6.6 IMPLEMENTATION doc §12.6: 14 readings, then the 6 that were never made."""
    root = Path(__file__).resolve().parents[2]
    record = json.loads((root / "demo/situation/preview-times.json").read_text(encoding="utf-8"))
    first, second = record["first_run"], record["second_run"]
    refused = [one["n"] for one in first if one["reply"] == {"version": 1, "reason": "address"}]
    assert refused == [one["n"] for one in second] == [11, 12, 13, 14, 15, 16]
    assert not timing.holds([one["seconds"] if one["status"] == 200 else 99.0 for one in first])
    asked = {one["n"]: one for one in [*first, *second]}
    assert sorted(asked) == list(range(1, 21))
    assert {one["status"] for one in asked.values()} == {200}
    seconds = [one["seconds"] for one in asked.values()]
    assert timing.holds(seconds)
    assert sum(one > timing.SLOW for one in seconds) == 1 and max(seconds) < 29
