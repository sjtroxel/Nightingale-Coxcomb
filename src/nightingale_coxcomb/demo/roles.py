"""Which lines of a trial are judged (Phase 5 Part B IMPLEMENTATION doc §4).

``demo/roles.json`` gives a role to every line that differs from the default. A shown trial's lines come
from its committed split file; a development trial's come from the locked splitter over the snapshot. Either
way the splitter's lock must match, so the positions the roles name are the positions that were read.

A role decides what a family is told, so every check here fails closed: a position that does not exist, a role
on the wrong kind of line, a line with two roles or a line with no list is refused by name.

Standard library only.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from nightingale_coxcomb.demo import (
    DemoError,
    ctgov,
    known_answer,
    splitter,
    splitter_score,
    to_json_bytes,
)

SCHEMA_VERSION = 1
STORIES = ("all", "medullo", "nb", "osteo")
SHOWN_PER_STORY = 8
DEVELOPMENT_PER_STORY = 2
SHOWN = "shown"
DEVELOPMENT = "development"
LISTS = ("inclusion", "exclusion")

# What a line's role can be. ``rule`` is the default of a rule and is never listed; ``introduction`` is what a
# lead-in with no role is called in the records, because its page must still say why it has no explanation.
RULE = "rule"
REQUIREMENT = "requirement"
NOTE = "note"
NONE = "none"
AGAINST_LIST = "against_list"
UNCLEAR = "unclear"
INTRODUCTION = "introduction"
LISTED_ON_A_RULE = (NOTE, NONE, AGAINST_LIST, UNCLEAR)

JUDGED = (RULE, REQUIREMENT)
CODED = (AGAINST_LIST, UNCLEAR)
UNLABELED = (NOTE, NONE)

_KINDS = (splitter.SECTION_HEADING, splitter.HEADING, splitter.LEAD_IN, splitter.RULE)


class RolesError(DemoError):
    """``roles.json``, a split or the sample is refused. Messages name a trial and a position, never text."""


@dataclass(frozen=True)
class Line:
    position: int
    kind: str
    section: str | None
    headings: tuple[str, ...]  # the headings above, as the splitter quotes them
    heading_positions: tuple[int, ...]
    lead_ins: tuple[int, ...]  # outermost first
    text: str
    role: str | None  # None for a heading

    @property
    def judged(self) -> bool:
        return self.role in JUDGED

    @property
    def coded(self) -> bool:
        return self.role in CODED


@dataclass(frozen=True)
class Trial:
    nct_id: str
    story_id: str
    use: str  # SHOWN or DEVELOPMENT
    lines: tuple[Line, ...]  # every unit, in the trial's order
    split_sha256: str

    def line(self, position: int) -> Line:
        for line in self.lines:
            if line.position == position:
                return line
        raise RolesError(f"{self.nct_id}: no line at position {position}")

    def in_list(self, section: str) -> tuple[Line, ...]:
        return tuple(line for line in self.lines if line.section == section)

    def judged(self, section: str) -> tuple[Line, ...]:
        return tuple(line for line in self.in_list(section) if line.judged)


def _spaces(text: str) -> str:
    return " ".join(text.split())


def read_json(path: Path, where: str) -> Any:
    try:
        return json.loads(path.read_bytes().decode("utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as error:
        raise RolesError(f"{where}: cannot be read as JSON ({type(error).__name__})") from error


def _object(value: Any, where: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise RolesError(f"{where}: not a JSON object")
    return value


def trial_uses(draw_dir: Path) -> dict[str, tuple[str, str]]:
    """NCT ID -> (story, use): each story's sampled trials, and its two development trials.

    ``draw_dir`` holds a draw's ``sample/``: the demo's own folder, or ``first-draw/``. The first draw's files
    do not name the development trials: they were the next two passed ones by draw value."""
    found: dict[str, tuple[str, str]] = {}
    for story in STORIES:
        where = f"sample/{story}.json"
        record = _object(read_json(draw_dir / "sample" / f"{story}.json", where), where)
        try:
            sampled = list(record["sampled"])
            if "development" in record:
                extra = list(record["development"])
            else:
                rest = sorted(
                    (s for s in record["studies"] if not s["sampled"]),
                    key=lambda s: s["draw_value"],
                )
                extra = [s["nct_id"] for s in rest[:DEVELOPMENT_PER_STORY]]
        except (KeyError, TypeError) as error:
            raise RolesError(f"{where}: a field is missing or malformed") from error
        if len(sampled) != SHOWN_PER_STORY or len(extra) != DEVELOPMENT_PER_STORY:
            raise RolesError(
                f"{where}: not {SHOWN_PER_STORY} sampled and {DEVELOPMENT_PER_STORY} more"
            )
        for use, ids in ((SHOWN, sampled), (DEVELOPMENT, extra)):
            for nct_id in ids:
                if nct_id in found:
                    raise RolesError(f"{where}: {nct_id} is in two stories or both uses")
                found[nct_id] = (story, use)
    return found


def shown_trials(demo_dir: Path) -> tuple[str, ...]:
    return tuple(sorted(n for n, (_, use) in trial_uses(demo_dir).items() if use == SHOWN))


def development_trials(demo_dir: Path) -> tuple[str, ...]:
    return tuple(sorted(n for n, (_, use) in trial_uses(demo_dir).items() if use == DEVELOPMENT))


@dataclass(frozen=True)
class Roles:
    snapshot_date: str
    splitter_version: str
    sha256: str
    trials: Mapping[str, Mapping[int, str]]  # NCT ID -> position -> role (never the default)
    uses: Mapping[str, str]


def load_roles(draw_dir: Path) -> Roles:
    """``roles.json`` itself, checked for shape. Its positions are checked against the lines in ``trial``."""
    path = draw_dir / "roles.json"
    body = _object(read_json(path, "roles.json"), "roles.json")
    if body.get("schema_version") != SCHEMA_VERSION:
        raise RolesError(f"roles.json: `schema_version` is not {SCHEMA_VERSION}")
    for key in ("snapshot_date", "splitter_version"):
        if not isinstance(body.get(key), str) or not body[key]:
            raise RolesError(f"roles.json: `{key}` is missing or not text")
    if body["splitter_version"] != splitter.SPLITTER_VERSION:
        raise RolesError("roles.json: was read under another splitter version")
    trials = _object(body.get("trials"), "roles.json: `trials`")
    found: dict[str, dict[int, str]] = {}
    uses: dict[str, str] = {}
    for nct_id, entry in trials.items():
        where = f"roles.json: {nct_id}"
        entry = _object(entry, where)
        use = entry.get("use")
        if use not in (SHOWN, DEVELOPMENT):
            raise RolesError(f"{where}: `use` is not {SHOWN!r} or {DEVELOPMENT!r}")
        listed = entry.get("lines")
        if not isinstance(listed, list):
            raise RolesError(f"{where}: `lines` is not a list")
        roles: dict[int, str] = {}
        for item in listed:
            item = _object(item, where)
            position, role = item.get("position"), item.get("role")
            reason = item.get("reason")
            if isinstance(position, bool) or not isinstance(position, int):
                raise RolesError(f"{where}: a `position` is not a whole number")
            at = f"{where} position {position}"
            if role not in (REQUIREMENT, *LISTED_ON_A_RULE):
                raise RolesError(f"{at}: `role` is not a role a line can be given")
            if not isinstance(reason, str) or not reason.strip():
                raise RolesError(f"{at}: `reason` is missing")
            if position in roles:
                raise RolesError(f"{at}: has two roles")
            roles[position] = role
        found[nct_id] = roles
        uses[nct_id] = use
    expected = trial_uses(draw_dir)
    if {n: use for n, (_, use) in expected.items()} != uses:
        raise RolesError("roles.json: its trials and uses are not the sample's")
    return Roles(
        body["snapshot_date"], body["splitter_version"], _sha256(path.read_bytes()), found, uses
    )


def _sha256(body: bytes) -> str:
    return hashlib.sha256(body).hexdigest()


def heading_positions_of(
    units: list[dict[str, Any]], index: int, headings: list[str], where: str
) -> tuple[int, ...]:
    """Each heading above a unit is the latest earlier heading line that says it: one whose words are the
    same, else one that holds them (the splitter cuts "Stratum A Inclusion Criteria:" to "Stratum A").

    *Changed 2026-12-26:* the same words come first. "PROCUREMENT" was found inside the longer heading below
    it ("... consented for procurement of blood ..."), so nine records of NCT01853631 named that one twice."""

    def norm(text: str) -> str:
        return _spaces(text.replace("*", "")).casefold().rstrip(" :")

    above = [
        (unit["position"], norm(unit["text"]))
        for unit in units[:index]
        if unit["kind"] in (splitter.HEADING, splitter.SECTION_HEADING)
    ]
    found = []
    for heading in headings:
        words = norm(heading)
        matches = [position for position, text in above if text == words] or [
            position for position, text in above if words in text
        ]
        if not matches:
            raise RolesError(f"{where}: a heading above it is not a line of the trial")
        found.append(matches[-1])
    return tuple(found)


def _lines(nct_id: str, units: list[dict[str, Any]], roles: Mapping[int, str]) -> tuple[Line, ...]:
    built: list[Line] = []
    seen: set[int] = set()
    for index, unit in enumerate(units):
        where = f"{nct_id} position {unit.get('position')}"
        try:
            position, kind, section = unit["position"], unit["kind"], unit["section"]
            headings, lead_ins, text = unit["headings"], unit["lead_ins"], unit["text"]
        except KeyError as error:
            raise RolesError(f"{where}: `{error.args[0]}` is missing") from None
        if (
            isinstance(position, bool)
            or not isinstance(position, int)
            or kind not in _KINDS
            or not isinstance(text, str)
            or not text.strip()
            or not all(isinstance(h, str) for h in headings)
            or not all(isinstance(a, int) for a in lead_ins)
        ):
            raise RolesError(f"{where}: a field is malformed")
        if position in seen:
            raise RolesError(f"{where}: two lines at one position")
        seen.add(position)
        role = roles.get(position)
        if kind in (splitter.RULE, splitter.LEAD_IN):
            if section not in LISTS:
                raise RolesError(f"{where}: is on neither list")
            if role is None:
                role = RULE if kind == splitter.RULE else INTRODUCTION
            elif (role == REQUIREMENT) != (kind == splitter.LEAD_IN):
                raise RolesError(f"{where}: the role {role} does not fit a {kind}")
            if role == AGAINST_LIST and section != "exclusion":
                raise RolesError(f"{where}: {AGAINST_LIST} is only for the exclusion list")
        elif role is not None:
            raise RolesError(f"{where}: a heading cannot have a role")
        built.append(
            Line(
                position=position,
                kind=kind,
                section=section,
                headings=tuple(headings),
                heading_positions=heading_positions_of(units, index, headings, where),
                lead_ins=tuple(lead_ins),
                text=text,
                role=role,
            )
        )
    missing = sorted(set(roles) - seen)
    if missing:
        raise RolesError(f"{nct_id}: roles.json names position {missing[0]}, which is not a line")
    return tuple(built)


def load_trials(
    demo_dir: Path,
    splitter_file: Path = splitter_score.SPLITTER_FILE,
    draw_dir: Path | None = None,
) -> tuple[Roles, dict[str, Trial]]:
    """Every trial's lines with their roles. The splitter's lock must match, or nothing is returned.

    ``draw_dir`` is an earlier draw's folder. A split file it lacks is the demo's own: the same trial, in both
    draws, has one."""
    draw_dir = draw_dir or demo_dir
    if splitter_score.lock_state(demo_dir, splitter_file) != "matches":
        raise RolesError("there is no splitter lock that matches splitter.py")
    roles = load_roles(draw_dir)
    uses = trial_uses(draw_dir)
    locked_sha = splitter_score.sha256_of(splitter_file)
    blocks: dict[str, str] | None = None
    built: dict[str, Trial] = {}
    for nct_id in sorted(uses):
        story_id, use = uses[nct_id]
        if use == SHOWN:
            path = draw_dir / "split" / f"{nct_id}.json"
            if not path.exists():
                path = demo_dir / "split" / f"{nct_id}.json"
            body = _object(read_json(path, f"split/{nct_id}.json"), f"split/{nct_id}.json")
            if body.get("nct_id") != nct_id or body.get("splitter_sha256") != locked_sha:
                raise RolesError(
                    f"split/{nct_id}.json: is not this trial under the locked splitter"
                )
            if body.get("snapshot_date") != roles.snapshot_date:
                raise RolesError(f"split/{nct_id}.json: is from another snapshot than roles.json")
            units = body.get("units")
            if not isinstance(units, list):
                raise RolesError(f"split/{nct_id}.json: `units` is not a list")
            split_bytes = path.read_bytes()
        else:
            if blocks is None:
                blocks = _blocks(demo_dir, roles.snapshot_date)
            if nct_id not in blocks:
                raise RolesError(f"{nct_id}: is not in the snapshot")
            found = splitter.split(blocks[nct_id])
            units = [
                {
                    "position": u.position,
                    "kind": u.kind,
                    "section": u.section,
                    "headings": list(u.headings),
                    "lead_ins": list(u.lead_ins),
                    "text": u.text,
                }
                for u in found.units
            ]
            split_bytes = to_json_bytes(units)
        built[nct_id] = Trial(
            nct_id=nct_id,
            story_id=story_id,
            use=use,
            lines=_lines(nct_id, units, roles.trials[nct_id]),
            split_sha256=_sha256(split_bytes),
        )
    return roles, built


def _blocks(demo_dir: Path, date: str) -> dict[str, str]:
    return known_answer.blocks(ctgov.load_snapshot(demo_dir / "snapshot" / date))


def evened(text: str) -> str:
    """Runs of whitespace as one space, ends stripped: how a line's text is compared and written out."""
    return _spaces(text)
