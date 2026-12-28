"""``demo/finder/cancers.json``: the cancers a reader can pick, and how a trial names each (§5.1, §13.2).

Every key is required and no other key is accepted, so a misspelled one cannot be read as a default.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from nightingale_coxcomb.demo.hard_rules import plain
from nightingale_coxcomb.finder import FINDER_DIR, FinderError

CANCERS = FINDER_DIR / "cancers.json"
SCHEMA_VERSION = 1

_ID = re.compile(r"[a-z]+(?:-[a-z]+)*")
_NCI = "https://www.cancer.gov/types/"


class CancersError(FinderError):
    """The list is missing or malformed."""


@dataclass(frozen=True)
class Group:
    id: str
    name: str
    wide: tuple[str, ...]  # phrases that name the group and no one cancer of it
    wide_search: str


@dataclass(frozen=True)
class Cancer:
    id: str
    group: str
    name: str
    search: str  # what ClinicalTrials.gov is asked for
    names: tuple[str, ...]  # phrases, as ``plain`` writes a text
    exact: tuple[str, ...]  # names that count only as a whole condition or keyword, as written
    nci: str | None  # NCI's page for families; None where it has none


@dataclass(frozen=True)
class Cancers:
    groups: tuple[Group, ...]
    cancers: tuple[Cancer, ...]

    def group_of(self, cancer: Cancer) -> Group:
        return next(group for group in self.groups if group.id == cancer.group)


def _keys(value: Any, wanted: set[str], where: str) -> dict[str, Any]:
    if not isinstance(value, dict) or set(value) != wanted:
        raise CancersError(f"{where}: needs exactly the keys {', '.join(sorted(wanted))}")
    return value


def _string(value: Any, where: str) -> str:
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        raise CancersError(f"{where}: must be a non-empty string with no space at its ends")
    return value


def _strings(value: Any, where: str, *, empty: bool = False) -> tuple[str, ...]:
    if not isinstance(value, list) or not (value or empty):
        raise CancersError(f"{where}: must be a list{'' if empty else ' with something in it'}")
    found = tuple(_string(item, where) for item in value)
    if len(set(found)) != len(found):
        raise CancersError(f"{where}: holds something twice")
    return found


def _phrases(value: Any, where: str) -> tuple[str, ...]:
    found = _strings(value, where)
    for phrase in found:
        if plain(phrase) != f" {phrase} ":
            raise CancersError(f"{where}: `{phrase}` is not written as the rule reads a text")
    return found


def _rows(value: Any, wanted: set[str], where: str) -> list[dict[str, Any]]:
    if not isinstance(value, list) or not value:
        raise CancersError(f"`{where}` must be a list with something in it")
    rows = [_keys(row, wanted, f"{where} #{number}") for number, row in enumerate(value, start=1)]
    ids = [_string(row["id"], f"{where}: `id`") for row in rows]
    for row_id in ids:
        if not _ID.fullmatch(row_id):
            raise CancersError(
                f"{where}: the id `{row_id}` must be lowercase words joined by hyphens"
            )
    if len(set(ids)) != len(ids):
        raise CancersError(f"{where}: an id is there twice")
    return rows


def parse_cancers(text: str) -> Cancers:
    try:
        data = json.loads(text)
    except ValueError as error:
        raise CancersError(f"the list is not JSON: {error}") from error
    top = _keys(data, {"schema_version", "source", "source_read", "groups", "cancers"}, "the list")
    if top["schema_version"] != SCHEMA_VERSION:
        raise CancersError(f"`schema_version` must be {SCHEMA_VERSION}")
    groups = tuple(
        Group(
            id=row["id"],
            name=_string(row["name"], f"group {row['id']}: `name`"),
            wide=_phrases(row["wide"], f"group {row['id']}: `wide`"),
            wide_search=_string(row["wide_search"], f"group {row['id']}: `wide_search`"),
        )
        for row in _rows(top["groups"], {"id", "name", "wide", "wide_search"}, "groups")
    )
    known = {group.id for group in groups}
    cancers = []
    for row in _rows(
        top["cancers"], {"id", "group", "name", "search", "names", "exact", "nci"}, "cancers"
    ):
        where = f"cancer {row['id']}"
        if row["group"] not in known:
            raise CancersError(f"{where}: no group `{row['group']}`")
        nci = row["nci"]
        if nci is not None and not (isinstance(nci, str) and nci.startswith(_NCI)):
            raise CancersError(f"{where}: `nci` must be a page under {_NCI}, or null")
        cancers.append(
            Cancer(
                id=row["id"],
                group=row["group"],
                name=_string(row["name"], f"{where}: `name`"),
                search=_string(row["search"], f"{where}: `search`"),
                names=_phrases(row["names"], f"{where}: `names`"),
                exact=_strings(row["exact"], f"{where}: `exact`", empty=True),
                nci=nci,
            )
        )
    if empty := known - {cancer.group for cancer in cancers}:
        raise CancersError(f"group {min(empty)}: has no cancer")
    return Cancers(groups, tuple(cancers))


def load_cancers(path: Path = CANCERS) -> Cancers:
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise CancersError(f"cannot read {path} ({type(error).__name__})") from error
    return parse_cancers(text)
