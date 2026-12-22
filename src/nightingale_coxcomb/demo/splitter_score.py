"""The splitter's halves, its score and its lock (Part A IMPLEMENTATION doc §12).

The known answer is halved by seed before anything is scored. The **dev** half is scored as often as the
splitter is developed. The **test** half is scored once, after ``lock-v1.json`` names the committed
``splitter.py`` and the committed yardstick: the code that scores it, the known answer and the draw.
``score_studies`` is given the NCT IDs to score and reads no other study's block or paragraphs.

A score file holds counts, NCT IDs, sides and sections, never a paragraph's text, and no time or machine, so
it can be rebuilt byte for byte. Standard library only.
"""

from __future__ import annotations

import hashlib
import json
import math
import subprocess
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from nightingale_coxcomb.demo import (
    DemoError,
    ctgov,
    draw_value,
    known_answer,
    splitter,
    to_json_bytes,
)
from nightingale_coxcomb.demo.settings import Settings
from nightingale_coxcomb.demo.splitter import LEAD_IN, SPLITTER_VERSION, Split, Unit
from nightingale_coxcomb.run import store

SCHEMA_VERSION = 1
Z_95 = 1.959963984540054
DEV = "dev"
TEST = "test"
FAILURE_KINDS = (
    splitter.UNPLACED_RULE,
    splitter.GLUED_HEADING,
    splitter.EMPTY_SECTION,
    splitter.OPEN_LIST,
)
SPLITTER_FILE = Path(splitter.__file__)
# The code that decides the score, beside the splitter itself.
YARDSTICK_FILES = (Path(known_answer.__file__), Path(__file__))


class ScoreError(DemoError):
    """A score, a draw or a lock is refused."""


def wilson(count: int, total: int) -> tuple[float, float]:
    """The 95% Wilson interval for ``count`` of ``total``."""
    if total <= 0 or not 0 <= count <= total:
        raise ScoreError(f"no interval for {count} of {total}")
    share = count / total
    bottom = 1 + Z_95**2 / total
    centre = share + Z_95**2 / (2 * total)
    spread = Z_95 * math.sqrt(share * (1 - share) / total + Z_95**2 / (4 * total**2))
    return max(0.0, (centre - spread) / bottom), min(1.0, (centre + spread) / bottom)


def sha256_of(path: Path) -> str:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError as error:
        raise ScoreError(f"cannot read {path} ({type(error).__name__})") from error


def _folder(demo_dir: Path) -> Path:
    return demo_dir / "splitter"


def draw_path(demo_dir: Path) -> Path:
    return _folder(demo_dir) / "draw.json"


def lock_path(demo_dir: Path) -> Path:
    return _folder(demo_dir) / f"lock-{SPLITTER_VERSION}.json"


def score_path(demo_dir: Path, half: str) -> Path:
    name = "score-dev.json" if half == DEV else f"score-test-{SPLITTER_VERSION}.json"
    return _folder(demo_dir) / name


def _read_json(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_bytes().decode("utf-8"))
    except FileNotFoundError as error:
        raise ScoreError(f"{path} is missing") from error
    except (OSError, UnicodeDecodeError, ValueError) as error:
        raise ScoreError(f"{path} does not read ({type(error).__name__})") from error
    if not isinstance(data, dict) or data.get("schema_version") != SCHEMA_VERSION:
        raise ScoreError(f"{path} is not a version {SCHEMA_VERSION} record")
    return data


# --- the halves --------------------------------------------------------------


def halves(seed: int, nct_ids: Sequence[str]) -> tuple[list[str], list[str]]:
    """(dev, test): the lower ``n // 2`` draw values are dev. Each list in NCT order."""
    drawn = sorted(nct_ids, key=lambda nct_id: draw_value(seed, nct_id))
    middle = len(drawn) // 2
    return sorted(drawn[:middle]), sorted(drawn[middle:])


def _draw_record(seed: int, answer: known_answer.KnownAnswer) -> dict[str, Any]:
    dev, test = halves(seed, list(answer.paragraphs))
    return {
        "schema_version": SCHEMA_VERSION,
        "seed": seed,
        "known_answer_sha256": answer.sha256,
        "dev": dev,
        "test": test,
    }


def write_draw(demo_dir: Path, settings: Settings) -> tuple[int, int]:
    answer = known_answer.load(demo_dir)
    record = _draw_record(settings.splitter_seed, answer)
    store.write_once(draw_path(demo_dir), to_json_bytes(record))
    return len(record["dev"]), len(record["test"])


def load_draw(
    demo_dir: Path, settings: Settings, answer: known_answer.KnownAnswer
) -> dict[str, list[str]]:
    """The committed halves, refused unless they are the seed's draw of this known answer."""
    record = _read_json(draw_path(demo_dir))
    if record != _draw_record(settings.splitter_seed, answer):
        raise ScoreError(
            f"{draw_path(demo_dir)} is not the seed's draw of the known answer as it is now"
        )
    return {DEV: record["dev"], TEST: record["test"]}


# --- the score ---------------------------------------------------------------


def _ratio(count: int, total: int) -> dict[str, Any]:
    return {"count": count, "of": total, "share": round(count / total, 6)}


def _ranges(found: Split, block: known_answer.Normalized) -> set[tuple[int, int]]:
    """The normalized range of every unit alone, and of every lead-in with all under it."""
    ranges: set[tuple[int, int]] = set()
    for unit in found.units:
        ends = [unit.end]
        if unit.kind == LEAD_IN:
            under = [other.end for other in found.units if unit.position in other.lead_ins]
            ends.append(max([unit.end, *under]))
        for end in ends:
            if span := block.span(unit.start, end):
                ranges.add(span)
    return ranges


def _overlapping(found: Split, start: int, end: int) -> list[Unit]:
    """Every unit the range touches, headings too (§12.2): NIH keeps a line such as "Organ function:" as a
    paragraph, and the heading we read there has a section to compare. Units cover the block, so there is
    always at least one."""
    return [unit for unit in found.units if unit.start < end and unit.end > start]


def score_studies(
    answer: known_answer.KnownAnswer,
    blocks: Mapping[str, str],
    nct_ids: Sequence[str],
) -> dict[str, Any]:
    """The counts over ``nct_ids`` and no other study."""
    paragraphs = agreeing = unplaced = bounded = trials = 0
    failures = dict.fromkeys(FAILURE_KINDS, 0)
    disagreements: list[dict[str, Any]] = []
    for nct_id in sorted(nct_ids):
        if nct_id not in answer.paragraphs or nct_id not in blocks:
            raise ScoreError(f"{nct_id} is not in both the known answer and the snapshot")
        block = blocks[nct_id]
        found = splitter.split(block)
        for failure in found.failures:
            failures[failure.kind] += 1
        today = known_answer.normalize(block)
        ranges = _ranges(found, today)
        cursor = 0
        every = True
        for index, (side, text) in enumerate(answer.paragraphs[nct_id]):
            span = known_answer.locate(today, text, cursor)
            if span is None:
                raise ScoreError(f"{nct_id}: paragraph {index} is not in the snapshot's block")
            cursor = span[1]
            paragraphs += 1
            bounded += span in ranges
            units = _overlapping(found, today.offsets[span[0]], today.offsets[span[1] - 1] + 1)
            if all(unit.section == side for unit in units):
                agreeing += 1
                continue
            every = False
            # Placed nowhere is refused by rule 4; the other list reverses the rule's meaning.
            reversed_ = any(unit.section not in (side, None) for unit in units)
            unplaced += not reversed_
            disagreements.append(
                {
                    "nct_id": nct_id,
                    "paragraph": index,
                    "nih_side": side,
                    "unit_sections": [unit.section for unit in units],
                    "kind": "wrong_section" if reversed_ else "unplaced",
                }
            )
        trials += every
    if not paragraphs:
        raise ScoreError("there is nothing to score")
    low, high = wilson(agreeing, paragraphs)
    return {
        "studies": len(nct_ids),
        "paragraphs": paragraphs,
        "agreement": {
            **_ratio(agreeing, paragraphs),
            "wilson_low": round(low, 6),
            "wilson_high": round(high, 6),
        },
        "disagreements_by_kind": {
            "wrong_section": len(disagreements) - unplaced,
            "unplaced": unplaced,
        },
        "trials_all_agree": _ratio(trials, len(nct_ids)),
        "boundary": _ratio(bounded, paragraphs),
        "failures": failures,
        "disagreements": disagreements,
    }


def score_bytes(
    demo_dir: Path, settings: Settings, half: str, splitter_file: Path = SPLITTER_FILE
) -> bytes:
    """One half's score file as the committed known answer, draw and snapshot give it now."""
    answer = known_answer.load(demo_dir)
    ids = load_draw(demo_dir, settings, answer)[half]
    snapshot = ctgov.load_snapshot(demo_dir / "snapshot" / answer.snapshot_date)
    everything = known_answer.blocks(snapshot)
    wanted = {nct_id: everything[nct_id] for nct_id in ids if nct_id in everything}
    return to_json_bytes(
        {
            "schema_version": SCHEMA_VERSION,
            "half": half,
            "splitter_version": SPLITTER_VERSION,
            "splitter_sha256": sha256_of(splitter_file),
            "known_answer_sha256": answer.sha256,
            "snapshot_date": answer.snapshot_date,
            **score_studies(answer, wanted, ids),
        }
    )


def write_dev(demo_dir: Path, settings: Settings, splitter_file: Path = SPLITTER_FILE) -> bytes:
    content = score_bytes(demo_dir, settings, DEV, splitter_file)
    score_path(demo_dir, DEV).write_bytes(content)
    return content


def write_test(demo_dir: Path, settings: Settings, splitter_file: Path = SPLITTER_FILE) -> bytes:
    """The one scoring: only under a matching lock, and only if it has never been written."""
    state = lock_state(demo_dir, splitter_file)
    if state != "matches":
        raise ScoreError(
            f"the test half is scored only under a lock that names this splitter.py (lock: {state})"
        )
    target = score_path(demo_dir, TEST)
    if target.exists():  # before anything is read, so the half is not opened again
        raise ScoreError(f"{target} exists: the test half is scored once")
    if _read_json(lock_path(demo_dir)).get("yardstick") != yardstick(demo_dir):
        raise ScoreError("the scoring code, known answer or draw is not the one the lock names")
    content = score_bytes(demo_dir, settings, TEST, splitter_file)
    store.write_once(target, content)
    return content


# --- the lock ----------------------------------------------------------------


def lock_state(demo_dir: Path, splitter_file: Path = SPLITTER_FILE) -> str:
    """``none``, ``matches`` or ``differs``. A lock that does not read is refused."""
    path = lock_path(demo_dir)
    if not path.exists():
        return "none"
    record = _read_json(path)
    matches = record.get("splitter_version") == SPLITTER_VERSION and record.get(
        "splitter_sha256"
    ) == sha256_of(splitter_file)
    return "matches" if matches else "differs"


def yardstick(demo_dir: Path) -> dict[str, str]:
    """What the test score depends on besides ``splitter.py``, by file name."""
    files = (*YARDSTICK_FILES, known_answer.path(demo_dir), draw_path(demo_dir))
    return {file.name: sha256_of(file) for file in files}


def _git(root: Path, *args: str) -> bytes:
    try:
        done = subprocess.run(
            ["git", *args], cwd=root, capture_output=True, timeout=120, check=False
        )
    except (OSError, subprocess.SubprocessError) as error:
        raise ScoreError(f"cannot run git: {type(error).__name__}") from error
    if done.returncode != 0:
        raise ScoreError(f"git {args[0]} failed: is the file committed?")
    return done.stdout


def _require_committed(root: Path, file: Path) -> None:
    try:
        name = file.resolve().relative_to(root.resolve()).as_posix()
    except ValueError as error:
        raise ScoreError(f"{file} is not inside the repository at {root}") from error
    sha256 = sha256_of(file)  # refuses a missing file
    if hashlib.sha256(_git(root, "show", f"HEAD:{name}")).hexdigest() != sha256:
        raise ScoreError(f"{name} differs from HEAD: commit it before locking")


def write_lock(demo_dir: Path, root: Path, splitter_file: Path = SPLITTER_FILE) -> Path:
    """Write the lock once, only for a splitter and a yardstick committed exactly as they are."""
    target = lock_path(demo_dir)
    if target.exists():
        raise ScoreError(f"{target} exists: a lock is never overwritten")
    data = (known_answer.path(demo_dir), draw_path(demo_dir))
    for file in (splitter_file, *YARDSTICK_FILES, *data):
        _require_committed(root, file)
    target.parent.mkdir(parents=True, exist_ok=True)
    store.write_once(
        target,
        to_json_bytes(
            {
                "schema_version": SCHEMA_VERSION,
                "splitter_version": SPLITTER_VERSION,
                "splitter_sha256": sha256_of(splitter_file),
                "yardstick": yardstick(demo_dir),
                "written_from_commit": _git(root, "rev-parse", "HEAD").decode("ascii").strip(),
            }
        ),
    )
    return target
