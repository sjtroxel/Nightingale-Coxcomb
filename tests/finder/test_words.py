"""What the pages may show (§13.7): only lines that passed everything, and a reason for each of the others."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import pytest

from nightingale_coxcomb.demo.batchfiles import RunError
from nightingale_coxcomb.finder import FINDER_DIR, runs, words
from tests.finder.test_build import BUILD, ready  # noqa: F401
from tests.finder.test_finder_run import ONE, SHOWN, TWO, Rig, load, rig  # noqa: F401

REAL = Path(__file__).resolve().parents[2] / FINDER_DIR


@pytest.fixture
def built(ready: Rig, monkeypatch: pytest.MonkeyPatch) -> Rig:  # noqa: F811
    """A build of two trials, on a rehearsal of a third that had one mistake planted at position 3."""
    monkeypatch.setattr(runs, "load_inputs", load)
    ready.faults = [{"position": 5, "why": "it is wrong", "fault": "backwards", "serious": True}]
    ready.runner.build(BUILD)
    return ready


def lines(files: dict[str, bytes], nct_id: str) -> dict[int, dict[str, Any]]:
    record = json.loads(files[f"words/{nct_id}.json"])
    return {line["position"]: line for line in record["lines"]}


def hold(rig: Rig, *held: tuple[str, int], fault: str = "backwards", why: str = "it is") -> None:  # noqa: F811
    rows = [{"nct_id": n, "position": p, "fault": fault, "why": why} for n, p in held]
    path = rig.finder_dir / words.HELD_BACK
    path.write_text(json.dumps({"schema_version": 1, "lines": rows}))


def test_every_line_is_shown_or_says_why_and_the_rehearsals_trial_is_there(built: Rig) -> None:
    assert words.sources(built.finder_dir) == ["dev-1", BUILD]
    files = words.everything(built.finder_dir)
    assert set(files) == {words.FIGURES, *(f"words/{n}.json" for n in (ONE, TWO, SHOWN))}
    for nct_id in (ONE, TWO):
        own = lines(files, nct_id)
        assert [own[p]["not_shown_because"] for p in (2, 3, 5)] == [None, None, words.BY_READER]
        assert own[3]["means"] and own[3]["ask"]
        assert own[5]["means"] is None and own[5]["ask"] is None
    assert lines(files, SHOWN)[3]["not_shown_because"] == words.BY_PLANT
    counts = json.loads(files[words.FIGURES])
    assert counts["lines"]["in_all"] == 9 and counts["lines"]["shown"] == 6
    assert counts["held_back_by_a_reader"] == {"the reader": 2}


def test_a_line_that_the_sweep_held_back_is_not_shown(built: Rig) -> None:
    hold(built, (ONE, 3))
    files = words.everything(built.finder_dir)
    assert lines(files, ONE)[3]["not_shown_because"] == words.BY_SWEEP
    assert lines(files, ONE)[3]["means"] is None
    assert lines(files, TWO)[3]["not_shown_because"] is None


@pytest.mark.parametrize(
    ("held", "changes"),
    [
        ([("NCT90000099", 3)], {}),
        ([(ONE, 3), (ONE, 3)], {}),
        ([(ONE, 3)], {"fault": "odd"}),
        ([(ONE, 3)], {"why": " "}),
    ],
)
def test_a_list_of_held_back_lines_that_is_not_one_is_refused(
    built: Rig, held: list[tuple[str, int]], changes: dict[str, str]
) -> None:
    hold(built, *held, **changes)
    with pytest.raises(RunError):
        words.everything(built.finder_dir)


INSTEAD = "How does the trial team decide on this rule?"


def replace(rig: Rig, *asks: tuple[str, int, str], why: str = "it takes it for granted") -> None:  # noqa: F811
    rows = [{"nct_id": n, "position": p, "ask": ask, "why": why} for n, p, ask in asks]
    record = {"schema_version": 1, "instead": INSTEAD, "lines": rows}
    (rig.finder_dir / words.REPLACED).write_text(json.dumps(record))


def test_a_replaced_question_keeps_its_plain_words_and_is_counted(built: Rig) -> None:
    before = lines(words.everything(built.finder_dir), ONE)
    replace(built, (ONE, 3, before[3]["ask"]))
    files = words.everything(built.finder_dir)
    assert lines(files, ONE)[3] == {**before[3], "ask": INSTEAD}
    assert lines(files, ONE)[2] == before[2]
    assert json.loads(files[words.FIGURES])["questions_replaced"] == 1


def test_a_replaced_question_that_is_not_the_writers_or_not_shown_is_refused(built: Rig) -> None:
    ask = lines(words.everything(built.finder_dir), ONE)[3]["ask"]
    for asks in (
        [(ONE, 3, "Another question?")],
        [(ONE, 5, ask)],
        [("NCT90000099", 3, ask)],
        [(ONE, 3, ask), (ONE, 3, ask)],
    ):
        replace(built, *asks)
        with pytest.raises(RunError):
            words.everything(built.finder_dir)


def test_the_question_asked_instead_is_the_one_the_writers_prompt_gives() -> None:
    record = json.loads((REAL / words.REPLACED).read_bytes())
    prompt = (REAL / "prompts" / "plain-v4" / "system.txt").read_text()
    assert f'Ask "{record["instead"]}"' in prompt
    for item in record["lines"]:
        own = json.loads((REAL / words.FOLDER / f"{item['nct_id']}.json").read_bytes())
        line = next(line for line in own["lines"] if line["position"] == item["position"])
        assert line["ask"] == record["instead"] != item["ask"] and line["means"]


def test_words_that_fail_todays_checks_are_not_shown_whatever_was_read(
    built: Rig, monkeypatch: pytest.MonkeyPatch
) -> None:
    now = words.today

    def stricter(found: runs.Evaluation) -> dict[words.Key, Any]:
        checked = now(found)
        for key, line in checked.items():
            if key[1] == 3:
                object.__setattr__(line, "failures", ("a newer check",))
        return checked

    monkeypatch.setattr(words, "today", stricter)
    assert lines(words.everything(built.finder_dir), ONE)[3]["not_shown_because"] == words.BY_CODE


def test_a_changed_a_missing_and_a_left_over_file_are_each_found(built: Rig) -> None:
    files = words.everything(built.finder_dir)
    words.write(built.finder_dir, files)
    assert words.differing(built.finder_dir, files) == []
    folder = built.finder_dir / words.FOLDER
    (folder / f"{ONE}.json").write_text("{}")
    (folder / f"{TWO}.json").unlink()
    (folder / "NCT90000099.json").write_text("{}")
    wrong = [f"words/{n}.json" for n in (ONE, TWO, "NCT90000099")]
    assert words.differing(built.finder_dir, files) == sorted(wrong)
    words.write(built.finder_dir, files)
    assert words.differing(built.finder_dir, files) == []


def test_the_real_files_show_nothing_beside_a_reason_and_match_their_trials() -> None:
    files = sorted((REAL / words.FOLDER).glob("NCT*.json"))
    assert files
    for path in files:
        record = json.loads(path.read_bytes())
        trial = REAL / "trials" / path.name
        assert record["trial_sha256"] == hashlib.sha256(trial.read_bytes()).hexdigest()
        for line in record["lines"]:
            if line["not_shown_because"] is None:
                assert line["means"] and line["ask"].endswith("?") and line["kind"] == "rule"
            else:
                assert line["not_shown_because"] in words.NOT_SHOWN
                assert line["means"] is None and line["ask"] is None
