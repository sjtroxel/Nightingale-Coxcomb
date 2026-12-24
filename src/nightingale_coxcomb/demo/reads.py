"""``demo/review/<run>/reads.toml``: which models read which explanations, and what their reads took off the
site (Part B doc §11.1, as changed 2026-12-23).

Two models read every explanation. Where the second called something serious and the first did not, **a third,
from another company, settled it**: a card is withheld when two of the three say so, or when the first two
agreed, or when Claude withheld it on checking. **No person reads the explanations** (his decision,
2026-12-23), and the records say so.

A finding is an entry only when it takes the card off the site: with ``fault = "label"`` the label and the
explanation both go, with ``fault = "explanation"`` the explanation alone. ``[tie_break]`` is the third read;
it names the cards it was asked about.
"""

from __future__ import annotations

import datetime
import re
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, NoReturn

from nightingale_coxcomb.demo import DemoError, runfiles

SCHEMA_VERSION = 1
FILE = "reads.toml"

# Every explanation shown was read by both (§11.1 item 1).
MODELS: Mapping[str, str] = {"opus": "Claude Opus 5.6", "sol": "GPT-6.2 Sol"}
# Read only the cards the first two disagreed on.
THIRD: Mapping[str, str] = {"gemini": "Gemini 4 Hydrogen"}
NAMES: Mapping[str, str] = {**MODELS, **THIRD}

LABEL = "label"
EXPLANATION = "explanation"
FAULTS = (LABEL, EXPLANATION)

_DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
_TOP = ("schema_version", "model_read", "tie_break", "finding")
_READ = ("reader", "date", "evidence", "not_read")
_TIE_BREAK = ("reader", "date", "evidence", "read")
_FINDING = ("nct_id", "position", "fault", "found_by", "why")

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
class TieBreak:
    reader: str
    date: str
    evidence: str
    read: frozenset[Card]


@dataclass(frozen=True)
class Finding:
    card: Card
    fault: str
    found_by: tuple[str, ...]
    why: str


@dataclass(frozen=True)
class Reads:
    models: Mapping[str, ModelRead] = field(default_factory=dict)
    findings: Mapping[Card, Finding] = field(default_factory=dict)
    tie_break: TieBreak | None = None

    @property
    def finished(self) -> bool:
        """Both models that read everything have read, and the third has settled what they left open."""
        return self.tie_break is not None and set(self.models) == set(MODELS)

    def read_by(self, card: Card) -> tuple[str, ...]:
        """The names of the models that read this card, in the fixed list's order."""
        names = [
            name
            for key, name in MODELS.items()
            if key in self.models and card not in self.models[key].not_read
        ]
        if self.tie_break is not None and card in self.tie_break.read:
            names.append(THIRD[self.tie_break.reader])
        return tuple(names)

    def read_by_all(self, card: Card) -> bool:
        """Read by every model that has to read every card."""
        return set(MODELS.values()) <= set(self.read_by(card))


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


def _pairs(value: Any, known: frozenset[Card], where: str) -> frozenset[Card]:
    named = [
        _card(item[0], item[1], known, where)
        if isinstance(item, list) and len(item) == 2
        else _refuse(f"{where} holds [NCT ID, position] pairs")
        for item in _list(value, where)
    ]
    if len(set(named)) != len(named):
        _refuse(f"{where} names a card twice")
    return frozenset(named)


def _refuse(message: str) -> NoReturn:
    raise ReadsError(f"{FILE}: {message}")


def _dated(table: Mapping[str, Any], where: str) -> str:
    date = _text(table, "date", where)
    if not real_date(date):
        _refuse(f"{where}: {date!r} is not a date as YYYY-MM-DD")
    return date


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
        models[reader] = ModelRead(
            reader,
            _dated(table, where),
            _text(table, "evidence", where),
            _pairs(table["not_read"], known, f"{where}: `not_read`"),
        )
    tie_break = None
    readers = set(models)
    if top["tie_break"] != {}:  # an empty table: not made yet
        table = _keys(top["tie_break"], _TIE_BREAK, "tie_break")
        tie_break = TieBreak(
            _one_of(table["reader"], tuple(THIRD), "tie_break: `reader`"),
            _dated(table, "tie_break"),
            _text(table, "evidence", "tie_break"),
            _pairs(table["read"], known, "tie_break: `read`"),
        )
        readers.add(tie_break.reader)
    findings: dict[Card, Finding] = {}
    for number, table in enumerate(_list(top["finding"], "finding"), 1):
        where = f"finding {number}"
        table = _keys(table, _FINDING, where)
        card = _card(table["nct_id"], table["position"], known, where)
        if card in findings:
            raise ReadsError(f"{FILE}: {where}: {card[0]} position {card[1]} is listed twice")
        by = tuple(_list(table["found_by"], f"{where}: `found_by`"))
        if not by or len(set(by)) != len(by) or not set(by) <= readers:
            raise ReadsError(f"{FILE}: {where}: `found_by` must name models with a read above")
        if tie_break and tie_break.reader in by and card not in tie_break.read:
            raise ReadsError(f"{FILE}: {where}: the tie-break was not asked about this card")
        findings[card] = Finding(
            card,
            _one_of(table["fault"], FAULTS, f"{where}: `fault`"),
            by,
            _text(table, "why", where),
        )
    return Reads(models, findings, tie_break)


def folder(demo_dir: Path, run_id: str) -> Path:
    return demo_dir / "review" / run_id


def path_of(demo_dir: Path, run_id: str) -> Path:
    return folder(demo_dir, run_id) / FILE


def load(demo_dir: Path, found: runfiles.Evaluation) -> Reads:
    """No file means no model has read anything yet."""
    path = path_of(demo_dir, found.run["run_id"])
    if path.parent.is_dir():
        extra = sorted(p.name for p in path.parent.iterdir() if p.name != FILE)
        if extra:
            raise ReadsError(f"{path.parent / extra[0]}: not a file of the reads")
    if not path.exists():
        return Reads()
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise ReadsError(f"{path}: cannot be read ({type(error).__name__})") from error
    return parse(text, found)
