"""The timing summary and the parallel rule (Phase 4 Part 1 IMPLEMENTATION doc §8, §6.2)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from nightingale_coxcomb.arm5 import cli as arm5_cli
from nightingale_coxcomb.arm5 import timing
from nightingale_coxcomb.run import backends
from tests.fake_backends import Clock, FakeOllama, context, ollama_ok
from tests.runs import a_call

ROOT = Path(__file__).resolve().parents[1]
GOOD = '{"0": ["r", [0], "included"], "1": ["r", [1], "included"]}'
SECRET = "REPLY-TEXT-NEVER-PRINTED"
CALLS = [a_call(f"NCT{n:08d}") for n in range(1, 21)]


def count(_prompt: str) -> int:
    return 10  # what FakeOllama says for prompt_eval_count


def run(base: Path, run_id: str, parallel: int, texts: list[str], **changes: Any) -> Path:
    """A real run folder made by the parallel runner against a fake server."""
    directory = base / run_id
    directory.mkdir(parents=True)
    fake = FakeOllama([ollama_ok(text, **changes) for text in texts])
    calls = CALLS[: len(texts)]
    backends.run_ollama_parallel(fake, calls, context(directory, Clock()), parallel)
    return directory


def read(directory: Path) -> timing.RunTiming:
    return timing.read_run(directory, directory.name, count)


def test_a_run_is_read_with_its_wall_clock_tokens_and_validity(tmp_path: Path) -> None:
    texts = [GOOD] * 18 + [f"{SECRET} not json", GOOD]
    texts[0] = GOOD + " "
    found = read(run(tmp_path, "p1", 1, texts, eval_count=40, prompt_eval_count=10))
    assert (found.parallel, len(found.calls), found.valid, found.invocations) == (1, 20, 19, 1)
    assert found.wall_seconds > 0
    assert found.seconds_per_valid == found.wall_seconds / 19
    assert found.visible_tokens() == {"mean": 40, "median": 40, "largest": 40}
    assert found.count_differences() == []
    assert found.largest_size_vram() == 4_000_000_000


def test_a_cut_off_reply_is_not_valid(tmp_path: Path) -> None:
    found = read(run(tmp_path, "p", 1, [GOOD] * 20, done_reason="length"))
    assert found.valid == 0 and found.seconds_per_valid is None


def test_every_prompt_count_difference_is_listed(tmp_path: Path) -> None:
    directory = run(tmp_path, "p", 1, [GOOD] * 20, prompt_eval_count=11)
    found = read(directory)
    assert len(found.count_differences()) == 20
    assert found.count_differences()[0] == {
        "request_id": CALLS[0].request_id,
        "ollama": 11,
        "counter": 10,
    }


def test_a_sequential_run_or_an_empty_folder_is_refused(tmp_path: Path) -> None:
    directory = tmp_path / "seq"
    directory.mkdir()
    backends.run_ollama(FakeOllama(), CALLS[:2], context(directory))
    with pytest.raises(timing.TimingError, match="without --parallel"):
        read(directory)
    with pytest.raises(timing.TimingError, match=r"no run\.json"):
        read(tmp_path / "nothing")


def a_run(run_id: str, parallel: int, valid: int, seconds: float) -> timing.RunTiming:
    calls = tuple(
        timing.CallTiming(
            c.request_id, "ok" if n < valid else "unparseable", 1, 10, 10, "x", None, None
        )
        for n, c in enumerate(CALLS)
    )
    return timing.RunTiming(run_id, parallel, calls, 1, seconds)


def test_the_rule_takes_the_lowest_seconds_per_valid_answer_among_18_of_20() -> None:
    runs = [a_run("p1", 1, 20, 200.0), a_run("p4", 4, 18, 90.0), a_run("p8", 8, 17, 40.0)]
    assert timing.choose_parallel(runs) is runs[1], "8 is faster and only 17 of 20"
    tie = timing.choose_parallel([a_run("p4", 4, 20, 100.0), a_run("p2", 2, 20, 100.0)])
    assert tie is not None and tie.parallel == 2, "a tie goes to the smaller count"
    assert timing.choose_parallel([a_run("p1", 1, 17, 10.0)]) is None


def test_the_rule_refuses_runs_that_are_not_the_same_20_calls() -> None:
    short = a_run("p1", 1, 19, 1.0)
    short = timing.RunTiming("p1", 1, short.calls[:19], 1, 1.0)
    with pytest.raises(timing.TimingError, match="same 20 calls"):
        timing.choose_parallel([short])
    with pytest.raises(timing.TimingError, match="same parallel count"):
        timing.choose_parallel([a_run("a", 4, 20, 1.0), a_run("b", 4, 20, 2.0)])


def test_pooled_runs_add_their_seconds_and_valid_answers() -> None:
    chosen = a_run("p4", 4, 20, 100.0)
    other = a_call("NCT99999999")
    toy = timing.RunTiming(
        "toy", 4, (timing.CallTiming(other.request_id, "ok", 1, 1, 1, "y", None, None),), 1, 5.0
    )
    assert timing.pooled_seconds_per_valid(chosen, [toy]) == 105.0 / 21
    with pytest.raises(timing.TimingError, match="parallel 4"):
        timing.pooled_seconds_per_valid(chosen, [timing.RunTiming("x", 2, toy.calls, 1, 1.0)])
    with pytest.raises(timing.TimingError, match="another pooled run"):
        timing.pooled_seconds_per_valid(chosen, [a_run("again", 4, 1, 1.0)])


def test_differences_from_parallel_1_are_counted_byte_for_byte(tmp_path: Path) -> None:
    one = read(run(tmp_path, "p1", 1, [GOOD] * 20))
    four = read(run(tmp_path, "p4", 4, [GOOD + " "] * 3 + [GOOD] * 17))
    found = timing.differs_from(four, one)
    assert found == {"compared": 20, "differ": 3}


def test_the_command_writes_once_and_never_shows_a_reply(tmp_path: Path) -> None:
    base = tmp_path / "runs"
    run(base, "p1", 1, [GOOD] * 19 + [SECRET])
    run(base, "p4", 4, [GOOD] * 20)
    said: list[str] = []
    env = arm5_cli.Env(
        say=said.append, root=tmp_path, runs_base=base, counter=lambda: (count, "f" * 64)
    )
    argv = ["timing", "--runs", "p1", "p4"]
    assert arm5_cli.main(argv, env) == arm5_cli.EXIT_OK
    assert not (tmp_path / "docs").exists()
    assert arm5_cli.main([*argv, "--write"], env) == arm5_cli.EXIT_OK
    folder = tmp_path / timing.EVIDENCE
    data = json.loads((folder / "timing.json").read_text(encoding="utf-8"))
    assert data["rule"]["chosen_parallel"] in (1, 4)
    assert len(data["runs"]) == 2
    text = (folder / "timing.json").read_text() + (folder / "timing.md").read_text()
    assert SECRET not in text + "\n".join(said) and GOOD not in text
    assert arm5_cli.main([*argv, "--write"], env) == arm5_cli.EXIT_FAILED


def test_the_summary_flags_parallel_1_below_the_threshold() -> None:
    data = timing.document([a_run("p1", 1, 17, 10.0)])
    assert data["rule"]["parallel_1_below_threshold"] is True
    assert data["rule"]["chosen_parallel"] is None
    assert "planning/07" in timing.markdown(data)


def test_a_run_whose_clock_holds_a_model_load_is_flagged() -> None:
    data = timing.document([a_run("p1", 1, 20, 10.0)])
    data["runs"][0]["largest_load_seconds"] = 0.2  # a warm model
    assert "waited for the model to load" not in timing.markdown(data)
    data["runs"][0]["largest_load_seconds"] = 31.0
    assert "p1 (31.0 s)" in timing.markdown(data)
