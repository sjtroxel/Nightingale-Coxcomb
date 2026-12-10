"""``count-tokens`` (Phase 2 step 6, §11), against a fake client and a made-up test set in a temporary folder.

Nothing here sends a request, types into a real terminal, reads a real key or touches the real evidence file.
The one real-file test reads the committed test set to prove the narrow reader agrees with its own record. The
fake key is obviously not one, and a test checks it never reaches a file or the screen. No test prints or
saves a prompt's text.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
import tomllib
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from nightingale_coxcomb.instrument.request_body import anthropic_body
from nightingale_coxcomb.instrument.request_builder import MatchingCall
from nightingale_coxcomb.run import backends, cli, spend
from nightingale_coxcomb.run import count_tokens as counting
from tests.fake_backends import FakeAnthropic, status_error
from tests.runs import a_call
from tests.test_cli import KEY, Rig, make_rig, run_main

ROOT = Path(__file__).resolve().parents[1]
MODELS = list(cli.CLAUDE_MODEL_IDS)
OFFSET = {"claude-haiku-5-5": 0, "claude-sonnet-5-5": 1000, "claude-opus-5-5": 2000}
SECRET = "THE-PROMPT-TEXT-MUST-NOT-BE-PRINTED"
FIXED = counting.FIXED_TREC_CALL
MOST = "trec-202199__NCT09999999__inc"


class CountingAnthropic(FakeAnthropic):
    """A count that depends on the model and the text, and a 429 that can be scheduled."""

    def __init__(self) -> None:
        super().__init__()
        self.fail_at: int | None = None

    def _count_tokens(self, **kwargs: Any) -> SimpleNamespace:
        if self.fail_at is not None and len(self.counted) == self.fail_at:
            self.fail_at = None  # once
            raise status_error(429, "rate_limit_error")
        self.counted.append(kwargs)
        return SimpleNamespace(
            input_tokens=len(kwargs["messages"][0]["content"]) + OFFSET[kwargs["model"]]
        )


def a_line(number: int) -> dict[str, Any]:
    return {
        "request_id": f"sigir-{number:03d}__NCT{number:08d}__inc",
        "patient_id": f"sigir-{number:03d}",
        "nct_id": f"NCT{number:08d}",
        "kind": "inclusion",
        "system": f"{SECRET} system",
        "user": f"{SECRET} " + "x" * number,
        "criterion_count": 2,
        "prompt_version": "matching-v1",
        "prompt_sha256": "0" * 64,
        "numbering": "label-file",
        "trial_source": "sigir-retrieved-trials",
    }


def write_test_set(path: Path, count: int = counting.EXPECTED_TEST_CALLS) -> None:
    path.write_text("".join(json.dumps(a_line(n)) + "\n" for n in range(1, count + 1)))


def trec_calls() -> list[MatchingCall]:
    def call(request_id: str, criteria: int) -> MatchingCall:
        patient, nct, short = request_id.split("__")
        kind = "inclusion" if short == "inc" else "exclusion"
        return dataclasses.replace(
            a_call(nct, kind, patient), request_id=request_id, criterion_count=criteria
        )

    return [
        call("trec-202111__NCT00000001__inc", 4),
        call(FIXED, 29),
        call(MOST, 141),
        call("trec-202100__NCT00000002__inc", 141),  # ties MOST on criteria; MOST sorts after it
        call("trec-202101__NCT00000003__exc", 3),
    ]


@dataclasses.dataclass
class World:
    rig: Rig
    client: CountingAnthropic
    sleeps: list[float]
    test_set: Path
    out: Path


def make_world(tmp_path: Path, *, count: int = counting.EXPECTED_TEST_CALLS) -> World:
    client = CountingAnthropic()
    rig = make_rig(tmp_path / "rig", client=client)
    test_set = tmp_path / "testset.jsonl"
    write_test_set(test_set, count)
    sleeps: list[float] = []
    rig.runner.test_set_path = test_set
    rig.runner.token_counts_out = tmp_path / "evidence" / "token-counts.json"
    rig.runner.all_calls = trec_calls
    rig.runner.sleep = sleeps.append
    return World(rig, client, sleeps, test_set, rig.runner.token_counts_out)


def saved(world: World) -> dict[str, Any]:
    return json.loads(world.out.read_text(encoding="utf-8"))  # type: ignore[no-any-return]


# --- the reader ---------------------------------------------------------------------------------------


def test_the_reader_makes_a_matching_call_from_each_line(tmp_path: Path) -> None:
    path = tmp_path / "t.jsonl"
    write_test_set(path)
    calls, digest = counting.read_test_calls(path)
    assert len(calls) == 210 and digest == hashlib.sha256(path.read_bytes()).hexdigest()
    assert calls[0] == MatchingCall(
        request_id="sigir-001__NCT00000001__inc",
        patient_id="sigir-001",
        nct_id="NCT00000001",
        kind="inclusion",
        system=f"{SECRET} system",
        user=f"{SECRET} x",
        criterion_count=2,
        prompt_version="matching-v1",
        prompt_sha256="0" * 64,
        numbering="label-file",
    )


@pytest.mark.parametrize(
    ("mutate", "message"),
    [
        (lambda lines: lines[:-1], "not the 210"),
        (lambda lines: [*lines, lines[0]], "twice"),
        (lambda lines: ["not json", *lines[1:]], "line 1 of the test set is not a call"),
        (lambda lines: [json.dumps({"request_id": "a"}), *lines[1:]], "line 1"),
    ],
    ids=["too few", "a duplicate", "not json", "missing fields"],
)
def test_the_reader_refuses_a_file_that_is_not_the_test_set(
    tmp_path: Path, mutate: Any, message: str
) -> None:
    path = tmp_path / "t.jsonl"
    write_test_set(path)
    lines = path.read_text().splitlines()
    path.write_text("\n".join(mutate(lines)) + "\n")
    with pytest.raises(counting.CountTokensError, match=message):
        counting.read_test_calls(path)


def test_the_reader_refuses_a_bad_kind_a_non_string_and_a_missing_file(tmp_path: Path) -> None:
    path = tmp_path / "t.jsonl"
    for change, message in (
        ({"kind": "both"}, "kind"),
        ({"system": 5}, "not a string"),
        ({"criterion_count": "2"}, "criterion_count"),
    ):
        path.write_text(json.dumps({**a_line(1), **change}) + "\n")
        with pytest.raises(counting.CountTokensError, match=message):
            counting.read_test_calls(path)
    with pytest.raises(counting.CountTokensError, match="cannot read the test set"):
        counting.read_test_calls(tmp_path / "missing.jsonl")


def test_the_real_test_set_reads_as_the_210_calls_its_own_record_names() -> None:
    record = tomllib.loads((ROOT / "benchmark/testset/testset-v1.toml").read_text())
    calls, digest = counting.read_test_calls(ROOT / counting.TEST_SET_PATH)
    assert len(calls) == record["calls"]["count"] == counting.EXPECTED_TEST_CALLS
    assert digest == record["file"]["sha256"]
    assert {call.request_id for call in calls} >= set(
        record["calls"]["largest_criterion_request_ids"]
    )
    assert max(call.criterion_count for call in calls) == record["calls"]["largest_criterion_count"]


# --- the two TREC calls -----------------------------------------------------------------------------------


def test_the_trec_calls_are_the_one_with_the_most_criteria_then_the_fixed_one() -> None:
    most, fixed = counting.choose_trec_calls(trec_calls())
    assert most.request_id == "trec-202100__NCT00000002__inc", "a tie goes to the lowest request ID"
    assert fixed.request_id == FIXED and fixed.criterion_count == 29


def test_the_trec_choice_refuses_a_missing_fixed_call_or_an_empty_list() -> None:
    without = [call for call in trec_calls() if call.request_id != FIXED]
    with pytest.raises(counting.CountTokensError, match="is not among"):
        counting.choose_trec_calls(without)
    with pytest.raises(counting.CountTokensError, match="no TREC"):
        counting.choose_trec_calls([])
    only_fixed = [dataclasses.replace(trec_calls()[1], criterion_count=999)]
    with pytest.raises(counting.CountTokensError, match="the same call"):
        counting.choose_trec_calls(only_fixed)


# --- the command ------------------------------------------------------------------------------------------


def test_every_call_is_counted_for_each_model_with_the_body_the_paid_commands_build(
    tmp_path: Path,
) -> None:
    world = make_world(tmp_path)
    assert world.rig.runner.count_tokens() == cli.EXIT_OK
    assert len(world.client.counted) == 636 == 3 * (210 + 2)
    settings = world.rig.runner._settings().anthropic
    calls, _ = counting.read_test_calls(world.test_set)
    every = [*calls, *counting.choose_trec_calls(trec_calls())]
    expected = [
        {
            key: body[key]
            for key in (
                "model",
                "system",
                "messages",
                "output_config",
            )  # max_tokens is not countable
        }
        for model in MODELS
        for call in every
        for body in [
            anthropic_body(
                call, model=model, effort=settings.effort, max_tokens=settings.max_tokens
            )
        ]
    ]
    assert world.client.counted == expected
    assert [body["model"] for body in world.client.counted[::212]] == MODELS
    assert world.client.sent == [] and world.client.batches.created == []


def test_the_saved_file_holds_each_count_and_each_models_sum_largest_and_median(
    tmp_path: Path,
) -> None:
    world = make_world(tmp_path)
    world.rig.runner.count_tokens()
    document = saved(world)
    assert document["complete"] is True and document["started"] == "2026-12-08"
    assert document["anthropic"] == {"effort": "medium", "max_tokens": 8000}
    assert document["test_set"] == {
        "sha256": hashlib.sha256(world.test_set.read_bytes()).hexdigest(),
        "calls": 210,
    }
    assert document["trec_calls"] == {
        "most_criteria": "trec-202100__NCT00000002__inc",
        "fixed": FIXED,
    }
    assert sorted(document["models"]) == sorted(MODELS)
    for model in MODELS:
        counts = document["models"][model]["counts"]
        assert len(counts) == 212
        lengths = [len(f"{SECRET} ") + n for n in range(1, 211)]
        assert counts["sigir-001__NCT00000001__inc"] == lengths[0] + OFFSET[model]
        summary = document["models"][model]["summary"]
        assert summary["test_calls"] == 210
        assert summary["sum"] == sum(length + OFFSET[model] for length in lengths)
        assert summary["largest"] == {
            "request_id": "sigir-210__NCT00000210__inc",
            "count": lengths[-1] + OFFSET[model],
        }
        assert summary["median"] == (lengths[104] + lengths[105]) / 2 + OFFSET[model]


def test_the_command_prints_totals_and_never_a_prompt_or_the_key(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    world = make_world(tmp_path)
    world.rig.runner.count_tokens()
    printed = "\n".join(world.rig.said) + capsys.readouterr().out
    for model in MODELS:
        assert f"  {model}: 212 counts; the 210 test calls: sum " in printed
    assert "sigir-210__NCT00000210__inc" in printed and "636 of 636 counts are saved" in printed
    for text in (printed, world.out.read_text()):
        assert SECRET not in text and KEY not in text


def test_the_key_is_typed_hidden_once_and_the_pause_is_between_counts_only(tmp_path: Path) -> None:
    world = make_world(tmp_path)
    world.rig.runner.count_tokens()
    assert world.rig.count("getpass") == 1 and world.rig.keys_given == [KEY]
    assert world.sleeps == [counting.PAUSE_SECONDS] * 635 and counting.PAUSE_SECONDS == 0.2
    assert world.rig.count("ask:Type yes to spend: ") == 0, "a free count asks for no yes"


def test_a_429_stops_with_the_counts_so_far_saved_and_a_rerun_counts_only_the_rest(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    world = make_world(tmp_path)
    world.client.fail_at = 300
    assert run_main(world.rig, "count-tokens") == cli.EXIT_ERROR
    err = capsys.readouterr().err
    assert "STOPPED, and it can be resumed" in err and "300 of 636 counts are saved" in err
    assert "Traceback" not in err and KEY not in err
    partial = saved(world)
    assert partial["complete"] is False
    assert sum(len(entry["counts"]) for entry in partial["models"].values()) == 300
    assert (
        "summary" in partial["models"]["claude-haiku-5-5"]
    )  # a model with every count has its totals
    assert "summary" not in partial["models"]["claude-opus-5-5"]
    assert any("300 of 636 counts are saved" in line for line in world.rig.said)

    before = len(world.client.counted)
    assert world.rig.runner.count_tokens() == cli.EXIT_OK
    assert len(world.client.counted) - before == 636 - 300, "the saved counts are skipped"
    document = saved(world)
    assert document["complete"] is True
    assert document["started"] == partial["started"]
    assert all(len(entry["counts"]) == 212 for entry in document["models"].values())


def test_a_failure_of_any_kind_stops_it_the_same_way(tmp_path: Path) -> None:
    world = make_world(tmp_path)
    original = world.client._count_tokens

    def down(**kwargs: Any) -> SimpleNamespace:
        if len(world.client.counted) == 5:
            raise status_error(500, "api_error")
        return original(**kwargs)

    world.client.messages.count_tokens = down
    with pytest.raises(backends.RunStopped, match="5 of 636 counts are saved"):
        world.rig.runner.count_tokens()
    assert sum(len(m["counts"]) for m in saved(world)["models"].values()) == 5


def test_a_finished_file_is_not_counted_again_and_the_key_is_not_asked_for(tmp_path: Path) -> None:
    world = make_world(tmp_path)
    world.rig.runner.count_tokens()
    counted, typed = len(world.client.counted), world.rig.count("getpass")
    world.rig.said.clear()
    assert world.rig.runner.count_tokens() == cli.EXIT_OK
    assert len(world.client.counted) == counted and world.rig.count("getpass") == typed
    assert any("nothing to count: all 636 counts are saved" in line for line in world.rig.said)


def test_a_key_in_the_environment_is_refused_before_anything_is_read(tmp_path: Path) -> None:
    for name in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"):
        world = make_world(tmp_path / name.lower())
        world.rig.runner.environ = {name: ""}
        world.test_set.unlink()  # were it read first, this would be a CountTokensError
        with pytest.raises(spend.SpendRefused, match=name):
            world.rig.runner.count_tokens()
        assert world.rig.events == [] and world.client.counted == [] and not world.out.exists()


def test_no_key_typed_counts_nothing_and_writes_nothing(tmp_path: Path) -> None:
    world = make_world(tmp_path)
    world.rig.runner.getpass = lambda _prompt: "  "
    with pytest.raises(spend.SpendRefused, match="no key was typed"):
        world.rig.runner.count_tokens()
    assert world.client.counted == [] and not world.out.exists()


def test_the_test_set_is_read_and_checked_before_the_key_is_asked_for(tmp_path: Path) -> None:
    world = make_world(tmp_path, count=209)
    with pytest.raises(counting.CountTokensError, match="not the 210"):
        world.rig.runner.count_tokens()
    assert world.rig.count("getpass") == 0 and world.client.counted == []


def test_a_command_refused_in_the_exit_codes_says_nothing_was_sent(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    world = make_world(tmp_path, count=209)
    assert run_main(world.rig, "count-tokens") == cli.EXIT_FAILED
    err = capsys.readouterr().err
    assert "REFUSED" in err and "Nothing was sent" in err and "Traceback" not in err


@pytest.mark.parametrize(
    ("change", "what"),
    [
        ("effort", "anthropic"),
        ("test set", "test_set"),
        ("trec", "trec_calls"),
    ],
)
def test_saved_counts_made_with_another_setup_are_never_mixed_in(
    tmp_path: Path, change: str, what: str
) -> None:
    world = make_world(tmp_path)
    world.client.fail_at = 10
    with pytest.raises(backends.RunStopped):
        world.rig.runner.count_tokens()
    before = world.out.read_bytes()
    if change == "effort":
        settings = world.rig.runner.settings_path
        settings.write_text(settings.read_text().replace('effort = "medium"', 'effort = "high"'))
    elif change == "test set":
        lines = world.test_set.read_text().splitlines()
        lines[0] = json.dumps({**a_line(1), "user": "changed"})
        world.test_set.write_text("\n".join(lines) + "\n")
    else:
        world.rig.runner.all_calls = lambda: [
            *trec_calls(),
            dataclasses.replace(
                trec_calls()[0], request_id="trec-202100__NCT00000000__inc", criterion_count=500
            ),
        ]
    counted = len(world.client.counted)
    with pytest.raises(counting.CountTokensError, match=f"different {what}"):
        world.rig.runner.count_tokens()
    assert len(world.client.counted) == counted and world.out.read_bytes() == before


def test_a_saved_file_with_a_count_for_an_unknown_call_is_refused(tmp_path: Path) -> None:
    world = make_world(tmp_path)
    world.client.fail_at = 10
    with pytest.raises(backends.RunStopped):
        world.rig.runner.count_tokens()
    document = saved(world)
    document["models"]["claude-haiku-5-5"]["counts"]["sigir-999__NCT00000999__inc"] = 5
    world.out.write_text(json.dumps(document))
    with pytest.raises(counting.CountTokensError, match="not one this run makes"):
        world.rig.runner.count_tokens()


def test_an_unreadable_saved_file_is_refused(tmp_path: Path) -> None:
    world = make_world(tmp_path)
    world.out.parent.mkdir(parents=True)
    world.out.write_text("not json")
    with pytest.raises(counting.CountTokensError, match="cannot read the saved counts"):
        world.rig.runner.count_tokens()
    assert world.client.counted == []


def test_the_file_is_never_left_half_written(tmp_path: Path) -> None:
    world = make_world(tmp_path)
    world.client.fail_at = 7
    with pytest.raises(backends.RunStopped):
        world.rig.runner.count_tokens()
    assert sorted(path.name for path in world.out.parent.iterdir()) == ["token-counts.json"]
    json.loads(world.out.read_text())  # whole, and valid


def test_the_summary_median_is_a_whole_number_when_it_is_one() -> None:
    calls = tuple(
        dataclasses.replace(a_call(f"NCT0000000{n}"), request_id=f"s{n}") for n in (1, 2, 3)
    )
    setup = counting.Setup(("m",), "medium", 8000, "0" * 64, calls[:3], ())
    assert counting._summary(setup, {"s1": 5, "s2": 9, "s3": 7})["median"] == 7  # type: ignore[index]
    even = counting.Setup(("m",), "medium", 8000, "0" * 64, calls[:2], ())
    assert counting._summary(even, {"s1": 5, "s2": 8})["median"] == 6.5  # type: ignore[index]
    assert counting._summary(setup, {"s1": 5}) is None


def test_the_command_is_wired_with_no_arguments_and_unknown_ones_are_refused() -> None:
    parser_error = pytest.raises(SystemExit)
    with parser_error as stop:
        cli.main(["count-tokens", "--run", "r1"])
    assert stop.value.code == 2
