"""``demo/finder/expected.json``: what every rule says of every study we hold (§5.3).

The finder's snapshot, and Phase 5's with it: many of those are foreign or for adults, which the finder's
own searches leave out, so the rules are held equal on what they must turn away too. One line a study, so a
change can be read.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from nightingale_coxcomb.demo import DEMO_DIR, ctgov
from nightingale_coxcomb.finder import rules, snapshot
from nightingale_coxcomb.finder.cancers import Cancers, load_cancers

NAME = "expected.json"
SCHEMA_VERSION = 1


def story_studies(demo_dir: Path = DEMO_DIR) -> tuple[str, dict[str, dict[str, Any]]]:
    """Phase 5's snapshot: its date, and each study once."""
    folder = ctgov.latest_snapshot(demo_dir / "snapshot")
    if folder is None:
        raise snapshot.SnapshotError(f"{demo_dir}/snapshot has no complete snapshot")
    found = ctgov.load_snapshot(folder)
    studies = {
        ctgov.nct_id_of(study, story): study
        for story in found.studies
        for study in found.studies[story]
    }
    return found.date, {nct_id: studies[nct_id] for nct_id in sorted(studies)}


def _block(studies: dict[str, dict[str, Any]], listed: Cancers) -> str:
    rows = (
        f"    {json.dumps(nct_id)}: "
        f"{json.dumps(rules.said_of(rules.read(study), listed), ensure_ascii=False)}"
        for nct_id, study in studies.items()
    )
    return "{\n" + ",\n".join(rows) + "\n  }"


def expected_bytes(demo_dir: Path = DEMO_DIR) -> bytes:
    finder_dir = demo_dir / "finder"
    listed = load_cancers(finder_dir / "cancers.json")
    ours = snapshot.load(snapshot.latest(finder_dir / "snapshot"))
    story_date, story = story_studies(demo_dir)
    return (
        "{\n"
        f'  "schema_version": {SCHEMA_VERSION},\n'
        f'  "finder_snapshot": {json.dumps(ours.date)},\n'
        f'  "story_snapshot": {json.dumps(story_date)},\n'
        f'  "finder": {_block(ours.studies, listed)},\n'
        f'  "story": {_block(story, listed)}\n'
        "}\n"
    ).encode()
