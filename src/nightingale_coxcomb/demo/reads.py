"""``demo/review/<run>/reads.toml``: which model read which explanations, and what its read took off the site
(Part B doc §11.1).

Written by hand as each read ends. **A model's read is recorded here and nowhere else**, under a name from the
fixed list below; a person's read is only ever a filled-in sheet (``review.py``). So neither can be taken for
the other.

A finding is an entry only when it holds. ``withhold`` takes the card off the site: with ``fault = "label"``
the label and the explanation both go, with ``fault = "explanation"`` the explanation alone. ``person`` sends
the card to him: the two models disagree on something serious, or Claude is unsure.
"""

from __future__ import annotations

import datetime
import re
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from nightingale_coxcomb.demo import DemoError, draw_value, runfiles

SCHEMA_VERSION = 1
FILE = "reads.toml"

# Every explanation shown was read by both (§11.1 item 1).
MODELS: Mapping[str, str] = {"opus": "Claude Opus 5.6", "sol": "GPT-6.2 Sol"}

LABEL = "label"
EXPLANATION = "explanation"
FAULTS = (LABEL, EXPLANATION)
WITHHOLD = "withhold"
PERSON = "person"
OUTCOMES = (WITHHOLD, PERSON)

# His random cards: the seed was fixed in the doc before the build (§11.1 item 3).
SEED = 20261223
PER_STORY = 5

_DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
_TOP = ("schema_version", "model_read", "finding")
_READ = ("reader", "date", "evidence", "not_read")
_FINDING = ("nct_id", "position", "fault", "found_by", "outcome", "why")

Card = tuple[str, int]  # NCT ID, position


class ReadsError(DemoError):
    """``reads.toml`` is refused."""


@dataclass(frozen=True)
class ModelRead:
    reader: str
    date: str
    evidence: str
    not_read: frozenset[Card]


@dataclass(frozen=True)
class Finding:
    card: Card
    fault: str
    found_by: tuple[str, ...]
    outcome: str
    why: str


@dataclass(frozen=True)
class Reads:
    models: Mapping[str, ModelRead] = field(default_factory=dict)
    findings: Mapping[Card, Finding] = field(default_factory=dict)

    @property
    def both(self) -> bool:
        return set(self.models) == set(MODELS)

    def read_by(self, card: Card) -> tuple[str, ...]:
        """The names of the models that read this card, in the fixed list's order."""
        return tuple(
            name
            for key, name in MODELS.items()
            if key in self.models and card not in self.models[key].not_read
        )

    def with_outcome(self, outcome: str) -> tuple[Card, ...]:
        return tuple(sorted(c for c, f in self.findings.items() if f.outcome == outcome))


def real_date(text: str) -> bool:
    if not _DATE.fullmatch(text):
        return False
    try:
        datetime.date.fromisoformat(text)
    except ValueError:
        return False
    return True


def cards(found: runfiles.Evaluation) -> list[Card]:
    """Every explanation that passed its checks: what there is to read."""
    return [
        (nct_id, position)
        for nct_id in found.run["trials"]
        for position, explanation in sorted(found.explained[nct_id].items())
        if explanation.passed
    ]


def _keys(table: Any, wanted: tuple[str, ...], where: str) -> dict[str, Any]:
    if not isinstance(table, dict):
        raise ReadsError(f"{FILE}: {where} is not a table")
    missing, extra = sorted(set(wanted) - set(table)), sorted(set(table) - set(wanted))
    if missing or extra:
        raise ReadsError(f"{FILE}: {where}: missing {missing}, unknown {extra}")
    return table


def _text(table: Mapping[str, Any], key: str, where: str) -> str:
    value = table[key]
    if not isinstance(value, str) or not value.strip():
        raise ReadsError(f"{FILE}: {where}: `{key}` must be text")
    return value


def _one_of(value: Any, allowed: tuple[str, ...], where: str) -> str:
    if value not in allowed:
        raise ReadsError(f"{FILE}: {where} must be one of {list(allowed)}")
    return str(value)


def _list(value: Any, where: str) -> list[Any]:
    if not isinstance(value, list):
        raise ReadsError(f"{FILE}: {where} is not a list")
    return value


def _card(nct_id: Any, position: Any, known: frozenset[Card], where: str) -> Card:
    if isinstance(position, bool) or (nct_id, position) not in known:
        raise ReadsError(f"{FILE}: {where}: {nct_id} position {position} is no explanation to read")
    return (nct_id, position)


def parse(text: str, found: runfiles.Evaluation) -> Reads:
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        raise ReadsError(f"{FILE} is not valid TOML: {error}") from error
    top = _keys(data, _TOP, "the file")
    if top["schema_version"] != SCHEMA_VERSION:
        raise ReadsError(f"{FILE}: `schema_version` must be {SCHEMA_VERSION}")
    known = frozenset(cards(found))
    models: dict[str, ModelRead] = {}
    for number, table in enumerate(_list(top["model_read"], "model_read"), 1):
        where = f"model_read {number}"
        table = _keys(table, _READ, where)
        reader = _one_of(table["reader"], tuple(MODELS), f"{where}: `reader`")
        if reader in models:
            raise ReadsError(f"{FILE}: {where}: {reader} is listed twice")
        date = _text(table, "date", where)
        if not real_date(date):
            raise ReadsError(f"{FILE}: {where}: {date!r} is not a date as YYYY-MM-DD")
        skipped = set()
        for item in _list(table["not_read"], f"{where}: `not_read`"):
            if not isinstance(item, list) or len(item) != 2:
                raise ReadsError(f"{FILE}: {where}: `not_read` holds [NCT ID, position] pairs")
            skipped.add(_card(item[0], item[1], known, where))
        models[reader] = ModelRead(
            reader, date, _text(table, "evidence", where), frozenset(skipped)
        )
    findings: dict[Card, Finding] = {}
    for number, table in enumerate(_list(top["finding"], "finding"), 1):
        where = f"finding {number}"
        table = _keys(table, _FINDING, where)
        card = _card(table["nct_id"], table["position"], known, where)
        if card in findings:
            raise ReadsError(f"{FILE}: {where}: {card[0]} position {card[1]} is listed twice")
        by = tuple(_list(table["found_by"], f"{where}: `found_by`"))
        if not by or len(set(by)) != len(by) or not set(by) <= set(models):
            raise ReadsError(f"{FILE}: {where}: `found_by` must name models with a read above")
        findings[card] = Finding(
            card,
            _one_of(table["fault"], FAULTS, f"{where}: `fault`"),
            by,
            _one_of(table["outcome"], OUTCOMES, f"{where}: `outcome`"),
            _text(table, "why", where),
        )
    return Reads(models, findings)


def path_of(demo_dir: Path, run_id: str) -> Path:
    return demo_dir / "review" / run_id / FILE


def load(demo_dir: Path, found: runfiles.Evaluation) -> Reads:
    """No file means no model has read anything yet."""
    path = path_of(demo_dir, found.run["run_id"])
    if not path.exists():
        return Reads()
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise ReadsError(f"{path}: cannot be read ({type(error).__name__})") from error
    return parse(text, found)


def draw(found: runfiles.Evaluation, reads: Reads) -> tuple[Card, ...]:
    """His random cards: ``PER_STORY`` a story, from those the two model reads left standing.

    A card already withheld or sent to him is not drawn: the 20 ask what the two reads missed.
    """
    left: dict[str, list[Card]] = {}
    for card in cards(found):
        if card not in reads.findings:
            left.setdefault(found.inputs.trials[card[0]].story_id, []).append(card)
    return tuple(
        card
        for story_id in sorted(left)
        for card in sorted(sorted(left[story_id], key=lambda c: draw_value(SEED, *c))[:PER_STORY])
    )
