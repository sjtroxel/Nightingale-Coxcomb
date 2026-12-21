"""The selection: every fetched study, passed or set aside with every reason (Part A IMPLEMENTATION doc §9).

``demo/selection/<id>.json`` is derived from the latest complete snapshot and the settings, so it is rebuilt
and compared by ``demo check``, and may be rewritten by ``demo select``: it is not a write-once record. The
same snapshot and settings give the same bytes.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from nightingale_coxcomb.demo import DEMO_DIR, DemoError, ctgov, hard_rules, to_json_bytes
from nightingale_coxcomb.demo.settings import Settings

SCHEMA_VERSION = 1


class SelectionError(DemoError):
    """The snapshot and the settings do not fit each other."""


@dataclass(frozen=True)
class Counts:
    fetched: int
    passed: int


def _story_file(
    settings: Settings, snapshot: ctgov.Snapshot, story_id: str, locked: bool
) -> tuple[bytes, Counts]:
    story = settings.story(story_id)
    rules = hard_rules.RULES_WITH_SPLITTER if locked else hard_rules.RULES
    judged = sorted(
        (hard_rules.judge(study, story, settings, rules) for study in snapshot.studies[story_id]),
        key=lambda item: item.nct_id,
    )
    passed = sum(item.passed for item in judged)
    by_rule = {
        str(number): sum(any(rule == number for rule, _ in item.reasons) for item in judged)
        for number, _ in rules
    }
    record: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "story_id": story_id,
        "snapshot_date": snapshot.date,
        "rules_applied": [number for number, _ in rules],
        "counts": {
            "fetched": len(judged),
            "passed": passed,
            "set_aside": len(judged) - passed,
            "set_aside_by_rule": by_rule,
        },
        "studies": [
            {
                "nct_id": item.nct_id,
                "brief_title": item.brief_title,
                "passed": item.passed,
                "reasons": [{"rule": rule, "words": words} for rule, words in item.reasons],
                "us_sites": list(item.us_sites),
            }
            for item in judged
        ],
    }
    return to_json_bytes(record), Counts(len(judged), passed)


def build(
    settings: Settings, snapshot: ctgov.Snapshot, *, locked: bool = False
) -> dict[str, tuple[bytes, Counts]]:
    """Each story's file, by id, from the snapshot as verified. ``locked``: apply rule 4 too."""
    ids = [story.id for story in settings.stories]
    if sorted(snapshot.studies) != ids:
        raise SelectionError(
            f"the snapshot of {snapshot.date} holds the stories {sorted(snapshot.studies)}, "
            f"the settings {ids}"
        )
    for story in settings.stories:
        if snapshot.first_urls[story.id] != ctgov.search_url(story.query_cond):
            raise SelectionError(
                f"story {story.id}: the snapshot's request is not the one the settings' "
                f"`query_cond` makes"
            )
    return {story_id: _story_file(settings, snapshot, story_id, locked) for story_id in ids}


def write(
    settings: Settings, demo_dir: Path = DEMO_DIR, *, locked: bool = False
) -> dict[str, Counts]:
    """Build from the latest complete snapshot and write ``selection/<id>.json``."""
    folder = ctgov.latest_snapshot(demo_dir / "snapshot")
    if folder is None:
        raise SelectionError(f"there is no complete snapshot under {demo_dir / 'snapshot'}")
    built = build(settings, ctgov.load_snapshot(folder), locked=locked)
    target = demo_dir / "selection"
    target.mkdir(parents=True, exist_ok=True)
    for story_id, (body, _) in built.items():
        (target / f"{story_id}.json").write_bytes(body)
    return {story_id: counts for story_id, (_, counts) in built.items()}
