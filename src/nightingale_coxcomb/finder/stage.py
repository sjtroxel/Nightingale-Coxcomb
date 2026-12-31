"""``demo/finder/stage.json``: which rules say whether a trial is for a cancer just found or one that came
back (§13.10, D7).

Code finds every line of a rule that holds one of ``WORDS``. An AI model (Claude Opus 5.6) then read each one
and kept or dropped it, because the same word is often about something else: "at high risk for relapse", an
infection that is "progressing", platelets a patient is "refractory" to. A trial's page links to the kept
ones, by number. **No person has read them.**

The reading is written by hand, so ``check`` holds it to the lines themselves: every line with a word is kept
or dropped and no other is, and ``read_sha256`` is of the very text that was read. After a new snapshot it
fails until the new lines are read.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from nightingale_coxcomb.demo.hard_rules import plain
from nightingale_coxcomb.finder import FinderError

NAME = "stage.json"
SCHEMA_VERSION = 1

WORDS = (
    *("newly diagnosed", "new diagnosis", "recently diagnosed", "previously untreated"),
    *("treatment naive", "relapsed", "relapse", "relapses", "relapsing", "refractory", "recurrent"),
    *("recurrence", "recurrences", "recurred", "recur", "progressive", "progressed", "progression"),
    "progressing",
)
REASONS = {
    "brain": "about spread to the brain that was treated and must be stable",
    "chance": "about the chance that the cancer comes back or gets worse, not that it has",
    "detail": "adds a detail for a group of patients that a kept rule already names",
    "later": "about a later part of the trial, after joining",
    "measure": "about how the disease is measured",
    "medicine": "about one medicine or kind of medicine, had before or taken now",
    "name": "the word is part of a name",
    "other": "about something other than the cancer the trial is for",
    "sample": "about when a sample or a test is from",
    "speed": "about how fast the disease is growing now",
    "wait": "about how long after a treatment",
}

Lines = Mapping[str, Mapping[int, str]]


class StageError(FinderError):
    """The reading is not of the lines the trials have today."""


@dataclass(frozen=True)
class Reading:
    kept: Mapping[str, tuple[int, ...]]
    dropped: Mapping[str, Mapping[int, str]]


def lines_with_a_word(trials: Mapping[str, bytes]) -> dict[str, dict[int, str]]:
    """By trial and position. A trial shown whole has no lines, so nothing in it is linked."""
    found: dict[str, dict[int, str]] = {}
    for body in trials.values():
        trial = json.loads(body)
        own = {
            line["position"]: line["text"]
            for line in trial["lines"] or []
            if any(f" {word} " in plain(line["text"]) for word in WORDS)
        }
        if own:
            found[trial["nct_id"]] = own
    return dict(sorted(found.items()))


def read_sha256(found: Lines) -> str:
    """Of every line that was read, with its trial and its place."""
    rows = [
        [nct_id, position, text] for nct_id in found for position, text in found[nct_id].items()
    ]
    return hashlib.sha256(json.dumps(rows, ensure_ascii=False).encode()).hexdigest()


def body_of(reading: Reading, found: Lines) -> bytes:
    """One trial a line, so that a change shows in a diff."""
    rows = [
        json.dumps(
            {
                "nct_id": nct_id,
                "kept": list(reading.kept.get(nct_id, ())),
                "dropped": {str(p): why for p, why in reading.dropped.get(nct_id, {}).items()},
            }
        )
        for nct_id in found
    ]
    head = {"schema_version": SCHEMA_VERSION, "words": WORDS, "reasons": REASONS}
    top = json.dumps({**head, "read_sha256": read_sha256(found)}, indent=2)
    return (
        top.removesuffix("\n}") + ',\n  "trials": [\n    ' + ",\n    ".join(rows) + "\n  ]\n}\n"
    ).encode()


def check(path: Path, trials: Mapping[str, bytes]) -> Reading:
    try:
        record: dict[str, Any] = json.loads(path.read_bytes())
        rows = {row["nct_id"]: row for row in record["trials"]}
        reading = Reading(
            {nct_id: tuple(row["kept"]) for nct_id, row in rows.items()},
            {n: {int(p): why for p, why in row["dropped"].items()} for n, row in rows.items()},
        )
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        raise StageError(f"{path}: cannot be read: {error!r}") from error
    found = lines_with_a_word(trials)
    for nct_id in sorted(found.keys() | rows.keys()):
        kept, dropped = reading.kept.get(nct_id, ()), reading.dropped.get(nct_id, {})
        read = sorted([*kept, *dropped])
        if read != sorted(found.get(nct_id, {})):
            differ = sorted(set(read) ^ set(found.get(nct_id, {}))) or read
            raise StageError(
                f"{path}: {nct_id}: line {differ[0]} is not kept or dropped exactly once"
            )
        if unknown := set(dropped.values()) - set(REASONS):
            raise StageError(f"{path}: {nct_id}: {sorted(unknown)[0]!r} is not a reason")
    if path.read_bytes() != body_of(reading, found):
        raise StageError(
            f"{path}: is not as the lines that were read would make it: read them again"
        )
    return reading
