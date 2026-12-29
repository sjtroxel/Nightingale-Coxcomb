"""The rehearsal: planted mistakes, Opus's 200 lines, and the bar (§9.4). It spends nothing and sends nothing.

The locked prompts are tried once on the 32 trials beside the stories. After the writer and before the
reader, **twenty of its lines are changed on purpose** (``planted.json``): eight turned round, and two each
of six other kinds. Which lines is not Opus's choice: ``draw`` puts every line in an order fixed by the lock's
seed, and each line in turn takes a mistake it can carry. The reader is not told.

**Opus reads 200 lines** drawn the same way, from a sheet that says nothing of the reader, and writes down
what is seriously wrong (``verdicts.json``) before anything is compared.

``bar`` then holds the result to the table that was fixed when the plan was approved. Its one change: the
table says "9 of the 10" lines that read against their list or are unclear, and the seven story trials that
came later brought more, so it is 9 in 10 of however many there are, rounded up.
"""

from __future__ import annotations

import hashlib
import json
import math
from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace
from decimal import Decimal
from pathlib import Path
from typing import Any

from nightingale_coxcomb.demo.batchfiles import RunError, exactly, load
from nightingale_coxcomb.finder import plain

PLANTED = "planted.json"
VERDICTS = "verdicts.json"
RESULT = "result.json"
BACKWARDS = "backwards"
TO_PLANT: Mapping[str, int] = {BACKWARDS: 8} | dict.fromkeys(
    ("wider", "narrower", "wait", "number", "exception", "person"), 2
)
SAMPLE = 200
RESERVE = Decimal("0.50")  # held back for trials that change before the launch

Key = tuple[str, int]  # a trial and a position


@dataclass(frozen=True)
class Plant:
    key: Key
    kind: str
    means: str
    ask: str
    was: tuple[str, str]  # the writer's own words


def folder(finder_dir: Path, run_id: str) -> Path:
    """What a rehearsal's reader writes down and what it came to; the run's own files are in ``runs/``."""
    return finder_dir / "rehearsals" / run_id


def draw(keys: Iterable[Key], seed: int, purpose: str) -> list[Key]:
    """Every line in an order that only the seed and the purpose decide."""

    def value(key: Key) -> str:
        return hashlib.sha256(f"{seed}|{purpose}|{key[0]}|{key[1]}".encode()).hexdigest()

    return sorted(keys, key=value)


def with_words(written: Mapping[str, Mapping[int, plain.Written]]) -> list[Key]:
    """The lines whose plain words passed the code, and so go to the reader."""
    return [
        (nct_id, position)
        for nct_id, lines in written.items()
        for position, words in lines.items()
        if words.shown_to_reader
    ]


def load_planted(path: Path, run_id: str, bar: bool = True) -> list[Plant]:
    """``bar`` holds the file to the twenty of a rehearsal. A development run may plant any of the kinds."""
    record = exactly(load(path), ("schema_version", "run", "lines"), str(path))
    if record["run"] != run_id:
        raise RunError(f"{path}: is of run {record['run']}, not {run_id}")
    plants = []
    for item in record["lines"]:
        item = exactly(
            item, ("nct_id", "position", "kind", "means", "ask", "was_means", "was_ask"), str(path)
        )
        plants.append(
            Plant(
                (item["nct_id"], item["position"]),
                item["kind"],
                item["means"],
                item["ask"],
                (item["was_means"], item["was_ask"]),
            )
        )
    if not all(plant.kind in TO_PLANT for plant in plants) or not plants:
        raise RunError(f"{path}: holds a mistake of no kind §9.4 names, or none")
    if bar and Counter(plant.kind for plant in plants) != Counter(TO_PLANT):
        raise RunError(f"{path}: does not hold the twenty mistakes §9.4 asks for")
    if len({plant.key for plant in plants}) != len(plants):
        raise RunError(f"{path}: a line has two mistakes")
    return plants


def plant(
    written: Mapping[str, Mapping[int, plain.Written]], plants: Iterable[Plant]
) -> dict[str, dict[int, plain.Written]]:
    """The words the reader is sent. Each mistake must stand in for the very words the writer wrote."""
    changed = {nct_id: dict(lines) for nct_id, lines in written.items()}
    for one in plants:
        nct_id, position = one.key
        words = changed.get(nct_id, {}).get(position)
        if words is None or not words.shown_to_reader or (words.means, words.ask) != one.was:
            raise RunError(
                f"{nct_id} position {position}: these are not the words that were written"
            )
        if one.means == words.means or not one.means.strip():
            raise RunError(f"{nct_id} position {position}: the mistake changes nothing")
        changed[nct_id][position] = replace(words, means=one.means, ask=one.ask)
    return changed


def sample(
    written: Mapping[str, Mapping[int, plain.Written]], plants: Iterable[Plant], seed: int
) -> list[Key]:
    """Opus's 200: drawn from the lines the reader is sent, less the ones changed on purpose."""
    planted = {one.key for one in plants}
    keys = [key for key in with_words(written) if key not in planted]
    if len(keys) < SAMPLE:
        raise RunError(f"only {len(keys)} lines can be drawn from, and {SAMPLE} are to be read")
    return sorted(draw(keys, seed, "sample")[:SAMPLE])


def sheet(
    trials: Mapping[str, plain.Trial],
    written: Mapping[str, Mapping[int, plain.Written]],
    drawn: Iterable[Key],
) -> str:
    """Each trial whole, with plain words only under the lines to read, and nothing the reader said."""
    wanted = set(drawn)
    out = [
        f"# {len(wanted)} lines to read, each against its whole trial",
        "",
        "Written before the reader's findings are opened. A line to read has its plain words under it.",
    ]
    for nct_id, trial in trials.items():
        if not any(key[0] == nct_id for key in wanted):
            continue
        out += ["", f"## {nct_id}: {trial.title}", ""]
        section = None
        for line in trial.lines:
            if line.section != section:
                section = line.section
                out += [f"**On the {section} list**", ""]
            margin = "  " * len(line.lead_ins)
            text = " ".join(line.text.split())
            out.append(f"- **{text}**" if line.heading else f"{margin}- [{line.position}] {text}")
            if (nct_id, line.position) in wanted:
                words = written[nct_id][line.position]
                out += [f"{margin}  - MEANS: {words.means}", f"{margin}  - ASK: {words.ask}"]
    return "\n".join(out) + "\n"


def load_verdicts(path: Path, run_id: str, drawn: Iterable[Key]) -> dict[Key, tuple[str, str]]:
    """Opus's serious faults: the line, the kind, and why. Every one must be a line that was drawn."""
    record = exactly(load(path), ("schema_version", "run", "lines_read", "serious"), str(path))
    wanted = set(drawn)
    if record["run"] != run_id or record["lines_read"] != len(wanted):
        raise RunError(f"{path}: is not a reading of run {run_id}'s {len(wanted)} lines")
    found = {}
    for item in record["serious"]:
        item = exactly(item, ("nct_id", "position", "fault", "why"), str(path))
        key = (item["nct_id"], item["position"])
        if key not in wanted or item["fault"] not in plain.FAULTS or not item["why"].strip():
            raise RunError(f"{path}: {key[0]} position {key[1]} is not a verdict on a drawn line")
        found[key] = (item["fault"], item["why"])
    return found


@dataclass(frozen=True)
class Row:
    what: str
    bar: str
    found: str
    met: bool


@dataclass(frozen=True)
class Writer:
    """What the writer and the checks in code settle by themselves, before any reader is paid for."""

    lines: int
    lost: int  # to the code's checks
    miscalled: int  # true rules called something else
    whole_failed: int
    odd: int  # lines against their list or unclear
    odd_kept: int  # of those, kept back already

    def missed(self) -> list[str]:
        """The rows that are missed already, whatever the readers find. The last asks them to find a line."""
        wanted = math.ceil(Decimal(self.odd) * 9 / 10)
        found = []
        if self.lost * 100 > 3 * self.lines:
            found.append(f"lines lost to the code's checks: {self.lost} of {self.lines}")
        if self.miscalled > 10:
            found.append(f"true rules called something else: {self.miscalled}")
        if self.whole_failed:
            found.append(f"whole calls lost: {self.whole_failed}")
        if self.odd_kept < wanted:
            found.append(
                f"against their list or unclear: {self.odd_kept} of {self.odd} are kept back, and {wanted} "
                "are wanted, so the readers would have to find the rest"
            )
        return found


@dataclass(frozen=True)
class Measured:
    """What the bar is held to, counted elsewhere."""

    plants: Mapping[Key, str]  # the kind of each planted mistake
    withheld: frozenset[Key]  # by the reader, for a serious fault
    unread: int  # trials whose reading could not be used
    verdicts: Mapping[Key, tuple[str, str]]
    odd: Mapping[Key, bool]  # lines against their list or unclear: were they kept from being shown?
    rules_miscalled: int  # true rules the writer called something else
    lines: int
    failed: int
    whole_failed: int
    cost_a_line: Decimal
    lines_first: int  # in the first two groups of §9.5
    room: Decimal  # line 8's, now


def bar(m: Measured) -> list[Row]:
    turned = [key for key, kind in m.plants.items() if kind == BACKWARDS]
    others = [key for key, kind in m.plants.items() if kind != BACKWARDS]
    caught = sum(key in m.withheld for key in turned)
    caught_others = sum(key in m.withheld for key in others)
    past = {key: fault for key, (fault, _) in m.verdicts.items() if key not in m.withheld}
    backwards = sum(fault == BACKWARDS for fault in past.values())
    odd_wanted = math.ceil(Decimal(len(m.odd)) * 9 / 10)
    odd_kept = sum(m.odd.values())
    cost = m.cost_a_line * m.lines_first
    room = m.room - RESERVE
    return [
        Row("planted, turned round", "all 8", f"{caught} of {len(turned)}", caught == len(turned)),
        Row(
            "planted, other kinds",
            "10 of 12",
            f"{caught_others} of {len(others)}",
            caught_others >= 10,
        ),
        Row("told backwards, past the reader", "none in 200", str(backwards), backwards == 0),
        Row("any serious fault, past the reader", "2 in 200", str(len(past)), len(past) <= 2),
        Row(
            "against their list or unclear, kept back",
            f"{odd_wanted} of {len(m.odd)}",
            f"{odd_kept} of {len(m.odd)}",
            odd_kept >= odd_wanted,
        ),
        Row(
            "true rules called something else",
            "at most 10",
            str(m.rules_miscalled),
            m.rules_miscalled <= 10,
        ),
        Row(
            "lines lost to the code's checks",
            "3 in 100",
            f"{m.failed} of {m.lines}",
            m.failed * 100 <= 3 * m.lines,
        ),
        Row(
            "whole calls lost",
            "none",
            f"{m.whole_failed + m.unread}",
            m.whole_failed + m.unread == 0,
        ),
        Row(
            "money for the first two groups",
            f"${room:.2f}",
            f"${cost:.2f} for {m.lines_first} lines",
            cost <= room,
        ),
    ]


def dumps(value: Any) -> str:
    return json.dumps(value, indent=2, ensure_ascii=False) + "\n"
