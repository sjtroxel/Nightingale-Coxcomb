"""The splitter's known answer: NIH's criterion paragraphs for today's records that still hold them
(Part A IMPLEMENTATION doc §12.1, D1).

A study of the snapshot is kept only when it is in NIH's ``trial_info.json`` and **every** paragraph NIH's
rule takes from its two criteria texts is found in today's block, both sides normalized the same way. NIH's
side (inclusion or exclusion) is then a known answer for the markdown the splitter has to cut.

The normalization here is deliberately its own code, not ``splitter.py``'s: the splitter is what is scored.

Local only to build (it reads NIH's 1.17 GB file); the extract is committed, so scoring needs no such file.
Standard library only.
"""

from __future__ import annotations

import hashlib
import json
import re
from bisect import bisect_left
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from nightingale_coxcomb import fetch
from nightingale_coxcomb.demo import DemoError, ctgov, to_json_bytes
from nightingale_coxcomb.testset import trial_info

SCHEMA_VERSION = 1
TRIAL_FILE_ID = "nih-trial-info"
SIDES = ("inclusion", "exclusion")

_MARKS = re.compile(
    r"(?:(?:\*(?!\*)|-(?!-)|\+|\\-|\\\*|[•◦▪‣·]|o(?=\s)"
    r"|\d{1,3}(?:\.\d{1,3})+\.?|\(?(?:\d{1,3}|[a-zA-Z]|[ivxIVX]{2,5}|[A-Z]-?\d{1,3})\\?[.)])"
    r"(?=\s)\s*)+"
)
_SKIPPED_LINE = re.compile(r"(?:-|\\-|(?:<!--.*?-->\s*)+)")
_ESCAPABLE = frozenset("!\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~")

# Returns (the trial file's bytes, their SHA-256).
TrialReader = Callable[[], tuple[bytes, str]]


class KnownAnswerError(DemoError):
    """The known answer cannot be built or does not read."""


@dataclass(frozen=True)
class Normalized:
    text: str
    offsets: tuple[int, ...]  # for each character of ``text``, its offset in the source
    line_starts: frozenset[int]  # indexes into ``text`` where a source line begins

    def span(self, start: int, end: int) -> tuple[int, int] | None:
        """The range of ``text`` that the source slice ``[start, end)`` holds, spaces at its ends aside."""
        low = bisect_left(self.offsets, start)
        high = bisect_left(self.offsets, end)
        while low < high and self.text[low] == " ":
            low += 1
        while high > low and self.text[high - 1] == " ":
            high -= 1
        return (low, high) if low < high else None


def normalize(source: str) -> Normalized:
    """Whitespace runs to one space; leading bullet marks, bold marks and markdown escapes removed."""
    out: list[str] = []
    offsets: list[int] = []
    starts: set[int] = set()

    def put(char: str, offset: int) -> None:
        if char.isspace():
            if not out or out[-1] == " ":
                return
            char = " "
        out.append(char)
        offsets.append(offset)

    at = 0
    for line in source.split("\n"):
        content = line.strip()
        base = at + len(line) - len(line.lstrip())
        at += len(line) + 1
        if not content or _SKIPPED_LINE.fullmatch(content):
            continue
        marks = _MARKS.match(content)
        index = marks.end() if marks else 0
        if out:
            put(" ", base - 1)  # the whitespace before this line's content
        starts.add(len(out))
        while index < len(content):
            if content.startswith("**", index):
                index += 2
                continue
            if content.startswith("<!--", index) and "-->" in content[index:]:
                index = content.index("-->", index) + 3
                continue
            if content[index] == "\\" and content[index + 1 : index + 2] in _ESCAPABLE:
                index += 1
            put(content[index], base + index)
            index += 1
    while out and out[-1] == " ":
        out.pop()
        offsets.pop()
    return Normalized("".join(out), tuple(offsets), frozenset(starts))


def nih_paragraphs(criteria: str) -> list[str]:
    """NIH's own rule (``parse_criteria``): split on a blank line, strip, skip a paragraph that names
    inclusion or exclusion criteria, skip one under 5 characters."""
    kept = []
    for block in criteria.split("\n\n"):
        paragraph = block.strip()
        lowered = paragraph.lower()
        if "inclusion criteria" in lowered or "exclusion criteria" in lowered:
            continue
        if len(paragraph) < 5:
            continue
        kept.append(paragraph)
    return kept


def locate(block: Normalized, paragraph: str, after: int = 0) -> tuple[int, int] | None:
    """Where the paragraph sits: the first occurrence from ``after`` that begins a line, else the first
    that begins and ends at a word's edge, else the first; each then from the top."""
    wanted = normalize(paragraph).text
    if not wanted:
        return None
    text = block.text
    found = []
    at = text.find(wanted)
    while at >= 0:
        found.append(at)
        at = text.find(wanted, at + 1)

    def edged(start: int) -> bool:
        end = start + len(wanted)
        return (start == 0 or text[start - 1] == " ") and (
            end == len(text) or not (text[end - 1].isalnum() and text[end].isalnum())
        )

    for floor in (after, 0):
        here = [start for start in found if start >= floor]
        for wanted_of in (lambda start: start in block.line_starts and edged(start), edged, None):
            for start in here:
                if wanted_of is None or wanted_of(start):
                    return start, start + len(wanted)
    return None


def blocks(snapshot: ctgov.Snapshot) -> dict[str, str]:
    """Each study's criteria block, by NCT ID; a study in two stories is taken from the first."""
    found: dict[str, str] = {}
    for story_id in sorted(snapshot.studies):
        for study in snapshot.studies[story_id]:
            nct_id = ctgov.nct_id_of(study, "known answer")
            protocol = study.get("protocolSection", {})
            module = protocol.get("eligibilityModule", {})
            value = module.get("eligibilityCriteria", "")
            if not isinstance(value, str):
                raise KnownAnswerError(f"{nct_id}: `eligibilityCriteria` is not a string")
            found.setdefault(nct_id, value)
    return found


def _paragraphs(record: dict[str, Any], nct_id: str) -> list[dict[str, str]]:
    kept = []
    for side in SIDES:
        value = record.get(f"{side}_criteria")
        if not isinstance(value, str):
            raise KnownAnswerError(f"{nct_id}: NIH's `{side}_criteria` is not a string")
        kept += [{"side": side, "text": text} for text in nih_paragraphs(value)]
    return kept


def build(snapshot: ctgov.Snapshot, body: bytes, sha256: str) -> bytes:
    index = trial_info.index(body)
    studies = []
    in_file = 0
    for nct_id, block in sorted(blocks(snapshot).items()):
        if nct_id not in index.position:
            continue
        in_file += 1
        paragraphs = _paragraphs(trial_info.read_trial(body, index, nct_id).record, nct_id)
        today = normalize(block)
        if paragraphs and all(locate(today, item["text"]) is not None for item in paragraphs):
            studies.append({"nct_id": nct_id, "paragraphs": paragraphs})
    return to_json_bytes(
        {
            "schema_version": SCHEMA_VERSION,
            "trial_info_sha256": sha256,
            "snapshot_date": snapshot.date,
            "counts": {
                "in_nih_file": in_file,
                "kept": len(studies),
                "dropped": in_file - len(studies),
            },
            "studies": studies,
        }
    )


def path(demo_dir: Path) -> Path:
    return demo_dir / "splitter" / "known-answer.json"


@dataclass(frozen=True)
class KnownAnswer:
    snapshot_date: str
    sha256: str  # of the file's bytes
    paragraphs: dict[str, tuple[tuple[str, str], ...]]  # NCT ID -> (side, text), in NIH's order


def load(demo_dir: Path) -> KnownAnswer:
    try:
        raw = path(demo_dir).read_bytes()
        data = json.loads(raw.decode("utf-8"))
        if data["schema_version"] != SCHEMA_VERSION:
            raise KnownAnswerError(f"{path(demo_dir)}: unknown `schema_version`")
        found: dict[str, tuple[tuple[str, str], ...]] = {}
        for study in data["studies"]:
            items = tuple((item["side"], item["text"]) for item in study["paragraphs"])
            if not items or any(
                side not in SIDES or not isinstance(text, str) for side, text in items
            ):
                raise KnownAnswerError(f"{study['nct_id']}: its paragraphs are malformed")
            if study["nct_id"] in found:
                raise KnownAnswerError(f"{study['nct_id']} is in the known answer twice")
            found[study["nct_id"]] = items
        date = data["snapshot_date"]
        if not isinstance(date, str) or not ctgov.DATED.fullmatch(date):
            raise KnownAnswerError(f"{path(demo_dir)}: `snapshot_date` is not a date")
    except FileNotFoundError as error:
        raise KnownAnswerError(
            f"{path(demo_dir)} is missing: run `demo splitter-known-answer`"
        ) from error
    except (OSError, UnicodeDecodeError, ValueError, KeyError, TypeError) as error:
        raise KnownAnswerError(
            f"{path(demo_dir)} does not read ({type(error).__name__})"
        ) from error
    return KnownAnswer(date, hashlib.sha256(raw).hexdigest(), found)


def read_trial_file() -> tuple[bytes, str]:
    body, entry = fetch.read_verified(TRIAL_FILE_ID)
    return body, entry.sha256


def build_from_disk(demo_dir: Path, reader: TrialReader = read_trial_file) -> bytes:
    """The known answer as the latest complete snapshot and NIH's file give it now."""
    folder = ctgov.latest_snapshot(demo_dir / "snapshot")
    if folder is None:
        raise KnownAnswerError(f"there is no complete snapshot under {demo_dir / 'snapshot'}")
    body, sha256 = reader()
    return build(ctgov.load_snapshot(folder), body, sha256)


def write(demo_dir: Path, reader: TrialReader = read_trial_file) -> tuple[dict[str, int], int]:
    """Write the extract (rewritable: the same inputs give the same bytes). Returns its counts and size."""
    content = build_from_disk(demo_dir, reader)
    target = path(demo_dir)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(content)
    counts: dict[str, int] = json.loads(content)["counts"]
    return counts, len(content)
