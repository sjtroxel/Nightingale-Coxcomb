"""The lock and the bar: what a try may be, what it is held to, and one whole try on made-up answers.

No test sends a request. The answers are made from the keys, or broken on purpose.
"""

from __future__ import annotations

import json
import shutil
from collections.abc import Iterator, Mapping, Sequence
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest

from nightingale_coxcomb.demo import to_json_bytes
from nightingale_coxcomb.demo.batchfiles import RunError
from nightingale_coxcomb.demo.requests import Call
from nightingale_coxcomb.run import prices as pricing
from nightingale_coxcomb.situation import (
    SITUATION_DIR,
    SituationError,
    cases,
    cli,
    lock,
    measure,
    runs,
    score,
)
from tests.demo.run_fixtures import message
from tests.fake_backends import succeeded
from tests.situation.test_situation_run import MODEL, ROOT, Rig, rig

__all__ = ["rig"]
SEED = 7
RATES = pricing.Rates.model_validate({"input": "0.11", "output": "0.55"})


@pytest.fixture
def tree(tmp_path: Path) -> Path:
    """A repository with its own copy of what the lock names, locked, and no try yet."""
    for name in lock.FILES:
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / name, tmp_path / name)
    shutil.copy(ROOT / SITUATION_DIR / "cases/development.json", tmp_path / SITUATION_DIR / "cases")
    shutil.copytree(ROOT / SITUATION_DIR / "prompts", tmp_path / SITUATION_DIR / "prompts")
    (tmp_path / "demo/finder").mkdir()
    for name in ("demo/finder/trials", "demo/roles.json", "demo/records"):
        (tmp_path / name).symlink_to(ROOT / name)
    text = lock.render(
        date="2026-12-30", seed=SEED, model=MODEL, effort="medium", prompt="pair-v3", root=tmp_path
    )
    (tmp_path / SITUATION_DIR / lock.NAME).write_text(text, encoding="utf-8")
    return tmp_path


def the_next(tree: Path, **over: Any) -> lock.Lock:
    given: dict[str, Any] = {
        "run": "measure-1",
        "sets": ("a", "b"),
        "model": MODEL,
        "efforts": ("medium",),
        "copies": 2,
        "prompt": "pair-v3",
        "prompt_sha": lock.prompt_sha256(tree / SITUATION_DIR / "prompts/pair-v3"),
        "started": [],
        "root": tree,
        **over,
    }
    return lock.refuse_unless_the_next(**given)


def had(tree: Path, *met: bool) -> None:
    tries = [{"run": f"measure-{n}", "met": one} for n, one in enumerate(met, start=1)]
    (tree / SITUATION_DIR / lock.RESULT).write_bytes(to_json_bytes({"tries": tries}))


def test_the_committed_lock_names_what_is_here() -> None:
    assert lock.load(ROOT).model == MODEL


def test_the_hash_of_a_prompt_is_the_one_that_the_requests_carry() -> None:
    for path in (ROOT / SITUATION_DIR / "requests").glob("*.json"):
        asked = runs.load_asked(path)
        folder = ROOT / SITUATION_DIR / "prompts" / asked.prompt
        assert lock.prompt_sha256(folder) == asked.prompt_sha256


@pytest.mark.parametrize("name", [*lock.FILES, "demo/situation/prompts/pair-v3/user.txt"])
def test_a_change_to_anything_the_lock_names_is_refused(tree: Path, name: str) -> None:
    lock.load(tree)
    path = tree / name
    path.write_bytes(path.read_bytes() + b"\n")
    with pytest.raises(SituationError, match="has changed since it was locked"):
        lock.load(tree)


@pytest.mark.parametrize(
    ("over", "said"),
    [
        ({"efforts": ("low",)}, "not the model, effort and prompt"),
        ({"efforts": ("medium", "low")}, "not the model, effort and prompt"),
        ({"model": "claude-sonnet-5-6"}, "not the model, effort and prompt"),
        ({"prompt_sha": "a" * 64}, "not the model, effort and prompt"),
        ({"copies": 1}, "asks everything 2 times"),
        ({"sets": ("b",)}, "sets a and b, and only them"),
        ({"sets": ("a", "reserve")}, "sets a and b, and only them"),
        ({"sets": ("a", "b", "development")}, "sets a and b, and only them"),
        ({"started": ["measure-0"]}, "a set is seen once"),
    ],
)
def test_only_the_next_try_may_be_sent(tree: Path, over: dict[str, Any], said: str) -> None:
    assert the_next(tree).seed == SEED
    with pytest.raises(SituationError, match=said):
        the_next(tree, **over)


def test_the_reserve_is_for_a_try_that_missed_and_then_nothing_is_left(tree: Path) -> None:
    had(tree, False)
    second = {"run": "measure-2", "sets": ("a", "reserve"), "started": ["measure-1"]}
    the_next(tree, **second)
    with pytest.raises(SituationError, match="a and reserve"):
        the_next(tree, run="measure-2", started=["measure-1"])
    had(tree, True)
    with pytest.raises(SituationError, match="the bar was met"):
        the_next(tree, **second)
    had(tree, False, False)
    with pytest.raises(SituationError, match="a decision of his"):
        the_next(tree, **second)


# --- the bar -------------------------------------------------------------------------------


def a_score(**over: Any) -> score.Scored:
    given: dict[str, Any] = {
        "replies": 48,
        "named": score.Tally(95, 100),
        "bears": score.Tally(13, 20),
        "settled": score.Tally(110, 122),
        "prices": [Decimal("0.006")] * 48,
        **over,
    }
    return score.Scored("medium", **given)


def missed(
    found: score.Scored, pairs: Sequence[str] = (), nothing: Sequence[str] = ()
) -> list[str]:
    on_pairs = [*pairs, *["fair"] * (200 - len(pairs))]
    on_nothing = [*nothing, *["right"] * (200 - len(nothing))]
    return [row.row for row in measure.bar(found, on_pairs, on_nothing) if not row.met]


def test_every_row_is_met_at_its_very_edge_and_missed_just_past_it() -> None:
    assert missed(a_score()) == []  # 108 of 120 is 90 in 100, and 110 of 122 is 90.2
    assert missed(a_score(thrown=["x"])) == []
    assert missed(a_score(thrown=["x", "y"])) == ["2"]
    assert missed(a_score(bears=score.Tally(12, 20))) == ["3"]
    assert missed(a_score(named=score.Tally(94, 100), bears=score.Tally(20, 20))) == ["3, named"]
    assert missed(a_score(settled=score.Tally(109, 122))) == ["4"]
    assert missed(a_score(), pairs=["unrelated"] * 10) == []
    assert missed(a_score(), pairs=["unrelated"] * 11) == ["5"]
    assert missed(a_score(), pairs=["misleading"]) == ["5"]
    assert missed(a_score(), nothing=["missed"] * 6) == []
    assert missed(a_score(), nothing=["missed"] * 7) == ["6"]
    assert missed(a_score(beside_nothing=[("x", 1, [2])])) == []
    assert missed(a_score(beside_nothing=[("x", 1, [2])] * 2)) == ["7"]
    assert missed(a_score(prices=[Decimal("0.0061")])) == ["9"]


def test_a_sentence_that_misleads_counts_among_the_unrelated_too() -> None:
    (row,) = [
        one
        for one in measure.bar(a_score(), ["misleading", "unrelated", "fair"], ["right"])
        if one.row == "5"
    ]
    assert row.found == "2 of 3, 1 misleading"


def test_a_rule_with_a_sentence_is_in_one_draw_and_a_rule_without_in_the_other() -> None:
    shown = {"x": {2: frozenset({1, 3})}, "y": {}}
    assert measure.pairs(shown) == [measure.Shown("x", 2, 1), measure.Shown("x", 2, 3)]
    nothing = measure.nothings(shown, {"x": [2, 5], "y": [4]})
    assert nothing == [measure.Shown("x", 5), measure.Shown("y", 4)]


def test_the_draw_is_the_seeds_and_takes_no_more_than_its_number() -> None:
    everything = [measure.Shown("x", rule, n) for rule in range(100) for n in (1, 2, 3)]
    first = measure.draw(everything, 1)
    assert len(first) == len(set(first)) == 200
    assert first == measure.draw(everything[::-1], 1) != measure.draw(everything, 2)


# --- one whole try ---------------------------------------------------------------------------


@pytest.fixture
def tried(rig: Rig, tree: Path) -> Iterator[Rig]:
    """The runner on the locked tree, with set A and B's requests in a short form of their own."""
    home = tree / SITUATION_DIR
    rig.runner.root, rig.runner.situation_dir, rig.root = tree, home, home
    sentences = cases.cut(tree)
    made = {case.id: case for case in cases.load("b", tree)}
    beside: dict[str, tuple[str, list[str]]] = {
        name: (case.nct_id, sentences[name]) for name, case in made.items()
    }
    for row in cases.stories(tree)["a"]:
        story = json.loads((ROOT / f"demo/stories/{row['story']}/story-v1.json").read_bytes())
        beside[f"{row['story']}-{row['nct']}"] = (row["nct"], story["sentences"])
    requests = [
        {
            "id": f"{name}-medium{end}",
            "case": name,
            "nct": nct_id,
            "effort": "medium",
            "copy": copy,
            "rules": cases.rules_beside(nct_id, tree / cases.TRIALS),
            "sentences": own,
            "body": {
                "model": MODEL,
                "max_tokens": 8000,
                "inference_geo": "us",
                "system": "",
                "messages": [],
                "output_config": {"effort": "medium"},
            },
        }
        for name, (nct_id, own) in beside.items()
        for copy, end in ((1, ""), (2, "-2"))
    ]
    raw = {
        "schema_version": 1,
        "form": runs.FORM,
        "run": "measure-1",
        "sets": ["a", "b"],
        "prompt": "pair-v3",
        "model": MODEL,
        "efforts": ["medium"],
        "copies": 2,
        "prompt_sha256": lock.prompt_sha256(home / "prompts/pair-v3"),
        "requests": requests,
    }
    (home / "requests").mkdir()
    (home / "requests/measure-1.json").write_text(json.dumps(raw), encoding="utf-8")
    yield rig


def the_keys(tree: Path) -> dict[str, dict[int, set[int]]]:
    """Every planted pair and every settled citation, as an answer would have it."""
    found: dict[str, dict[int, set[int]]] = {}
    sentences = cases.cut(tree)
    for case in cases.load("b", tree):
        for pair in cases.pairs(case, sentences[case.id]):
            found.setdefault(case.id, {}).setdefault(pair.rule, set()).update(pair.sentences)
    for one in score.settled_in_records(tree):
        found.setdefault(one.case, {}).setdefault(one.rule, set()).update(one.sentences)
    return found


def answer(rig: Rig, calls: Sequence[Call], keys: Mapping[str, Mapping[int, set[int]]]) -> None:
    """The Batch comes back with the keys, and ``read.json`` is what the function's check makes of it."""
    rig.client.batches.status = "ended"
    rig.client.batches.result_items = [
        succeeded(call.request_id, message("{}", MODEL, tokens=(5000, 3000))) for call in calls
    ]
    rig.runner.collect("measure-1")
    replies = {
        call.request_id: {
            "beside": [
                [rule, sorted(own)]
                for rule, own in sorted(keys.get(call.request_id.split("-medium")[0], {}).items())
            ],
            "stop": "end_turn",
        }
        for call in calls
    }
    path = rig.runner.folder("measure-1") / "read.json"
    path.write_text(json.dumps({"schema_version": 1, "run": "measure-1", "replies": replies}))


def judge(tree: Path, **over: str) -> None:
    """Every line of the sheet called fair or right, but for these."""
    text = (tree / SITUATION_DIR / "reports/measure-1-read.md").read_text(encoding="utf-8")
    names = [line[4:8] for line in text.splitlines() if line.startswith("- **")]
    said = {name: over.get(name, "fair" if name[0] == "P" else "right") for name in names}
    raw = {
        "pairs": {name: one for name, one in said.items() if name[0] == "P"},
        "nothing": {name: one for name, one in said.items() if name[0] == "N"},
        "why": dict.fromkeys(over, "made up"),
    }
    path = tree / SITUATION_DIR / "verdicts/measure-1.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(raw), encoding="utf-8")


def test_a_whole_try_from_the_lock_to_its_result(
    tried: Rig, tree: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    runner = tried.runner
    with pytest.raises(RunError, match="never timed"):
        runner.time("measure-1")
    runner.send("measure-1")
    folder = runner.folder("measure-1")
    assert (folder / lock.NAME).read_bytes() == (tree / SITUATION_DIR / lock.NAME).read_bytes()
    answer(tried, runner.asked("measure-1").calls, the_keys(tree))

    assert cli.main(["bar", "--run", "measure-1"], runner) == 1  # nobody has read the sheet
    assert "not read yet" in capsys.readouterr().err
    assert cli.main(["sheet", "--run", "measure-1"], runner) == 0
    text = (tree / SITUATION_DIR / "reports/measure-1-read.md").read_text(encoding="utf-8")
    assert text.count("- **P") == 200 and text.count("- **N") == 200
    # Neither the set nor the case's name is on the sheet.
    asked = runner.asked("measure-1")
    assert not any(name in text for name in {*asked.cases.values(), "in Spanish", "set a"})

    judge(tree, P003="unrelated", N010="missed")
    assert cli.main(["bar", "--run", "measure-1"], runner) == 0
    said = capsys.readouterr().out
    assert "MISSED" not in said and said.count("met   ") == 8
    (one,) = lock.tries(tree)
    assert one["met"] and one["sets"] == ["a", "b"]
    found = {row["row"]: row["found"] for row in one["rows"]}
    assert found["4"] == "122 of 122 (100.0 in 100)" and found["5"] == "1 of 200, 0 misleading"
    assert one["reported"]["planted, by kind"]["b07 in Spanish"] == "9 of 9"

    # The result is rebuilt from what is saved, and a changed verdict shows.
    cli._check_results(runner)
    judge(tree, P003="misleading")
    assert cli.main(["check"], runner) == 1
    assert "is not what its replies and verdicts come to" in capsys.readouterr().err


def test_a_verdict_needs_every_line_and_a_reason(tried: Rig, tree: Path) -> None:
    tried.runner.send("measure-1")
    answer(tried, tried.runner.asked("measure-1").calls, the_keys(tree))
    assert cli.main(["sheet", "--run", "measure-1"], tried.runner) == 0
    path = tree / SITUATION_DIR / "verdicts/measure-1.json"
    asked = tried.runner.asked("measure-1")
    replies = runs.load_replies(tried.runner.folder("measure-1"), asked)
    for kind, name, verdict, said in (
        ("pairs", "P001", None, "for each line"),
        ("pairs", "P001", "fine", "for each line"),
        ("nothing", "N001", "missed", "N001 has no reason"),
    ):
        judge(tree)
        raw = json.loads(path.read_text())
        raw[kind][name] = verdict
        if verdict is None:
            del raw[kind][name]
        path.write_text(json.dumps(raw))
        with pytest.raises(SituationError, match=said):
            cli._bar(tried.runner, asked, replies)


def test_an_answer_thrown_away_is_not_read_as_nothing_found(tried: Rig, tree: Path) -> None:
    tried.runner.send("measure-1")
    asked = tried.runner.asked("measure-1")
    answer(tried, asked.calls, the_keys(tree))
    path = tried.runner.folder("measure-1") / "read.json"
    raw = json.loads(path.read_text())
    raw["replies"]["b03-medium"]["beside"] = None
    path.write_text(json.dumps(raw))
    replies = runs.load_replies(tried.runner.folder("measure-1"), asked)
    found = score.score(asked, replies, "medium", RATES, tree)
    rules = {asked.cases[call.request_id]: call.positions for call in asked.calls}
    assert found.thrown == ["b03 (end_turn)"] and "b03" not in found.beside
    assert "b03" not in {one.case for one in measure.nothings(found.beside, rules)}
