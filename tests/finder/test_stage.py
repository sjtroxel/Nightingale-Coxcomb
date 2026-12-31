"""The reading of which rules speak of a cancer just found or one that came back (§13.10)."""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from nightingale_coxcomb.finder import FINDER_DIR, stage

REAL = Path(__file__).resolve().parents[2] / FINDER_DIR


def trial(nct_id: str, *texts: str) -> bytes:
    lines = [{"position": n, "text": text} for n, text in enumerate(texts, 1)]
    return json.dumps({"nct_id": nct_id, "lines": lines}).encode()


TRIALS = {
    "a.json": trial(
        "NCT00000001", "Relapsed/refractory disease", "Age 2 or more", "At risk of relapse"
    ),
    "b.json": trial("NCT00000002", "A preprogressive state"),
    "c.json": json.dumps({"nct_id": "NCT00000003", "lines": None}).encode(),
}
READING = stage.Reading({"NCT00000001": (1,)}, {"NCT00000001": {3: "chance"}})


@pytest.fixture
def path(tmp_path: Path) -> Path:
    path = tmp_path / stage.NAME
    path.write_bytes(stage.body_of(READING, stage.lines_with_a_word(TRIALS)))
    return path


def test_only_whole_words_count_and_a_trial_shown_whole_has_no_lines() -> None:
    found = stage.lines_with_a_word(TRIALS)
    assert {nct_id: list(lines) for nct_id, lines in found.items()} == {"NCT00000001": [1, 3]}


def test_a_whole_reading_is_taken(path: Path) -> None:
    assert stage.check(path, TRIALS) == READING


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda row: row["dropped"].clear(), "line 3 is not kept or dropped"),
        (lambda row: row["kept"].append(3), "not kept or dropped exactly once"),
        (lambda row: row["kept"].append(2), "line 2 is not kept or dropped"),
        (lambda row: row["dropped"].update({"3": "dull"}), "'dull' is not a reason"),
    ],
)
def test_a_line_unread_read_twice_or_dropped_for_nothing_is_refused(
    path: Path, change: Callable[[dict[str, Any]], None], message: str
) -> None:
    record = json.loads(path.read_bytes())
    change(record["trials"][0])
    path.write_text(json.dumps(record))
    with pytest.raises(stage.StageError, match=message):
        stage.check(path, TRIALS)


def test_a_line_whose_words_changed_must_be_read_again(path: Path) -> None:
    changed = {**TRIALS, "a.json": TRIALS["a.json"].replace(b"disease", b"cancer")}
    with pytest.raises(stage.StageError, match="read them again"):
        stage.check(path, changed)


def test_a_file_that_is_missing_or_not_a_reading_is_refused(tmp_path: Path) -> None:
    with pytest.raises(stage.StageError, match="cannot be read"):
        stage.check(tmp_path / stage.NAME, TRIALS)


def test_the_committed_reading_is_of_the_committed_trials() -> None:
    trials = {path.name: path.read_bytes() for path in sorted((REAL / "trials").glob("*.json"))}
    reading = stage.check(REAL / stage.NAME, trials)
    assert sum(map(len, reading.kept.values())) == 858
    assert sum(map(len, reading.dropped.values())) == 317
