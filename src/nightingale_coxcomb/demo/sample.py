"""The seeded sample, its trials' split files, and ``demo/summary.json`` (Part A IMPLEMENTATION doc §10,
§11.3, §14). All three are derived from committed files, so ``demo check`` rebuilds and compares them.

Standard library only.
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from dataclasses import asdict
from pathlib import Path
from typing import Any

from nightingale_coxcomb.demo import (
    DemoError,
    ctgov,
    draw_value,
    known_answer,
    splitter,
    splitter_score,
    to_json_bytes,
)
from nightingale_coxcomb.demo.settings import Settings

SCHEMA_VERSION = 1
DRAW_SCHEMA_VERSION = 2  # ``sample/<id>.json``: 1 was the first draw's, kept in ``first-draw/``
FIRST_DRAW = "first-draw"
SAMPLE_SIZE = 8
RULES_NEEDED = [1, 2, 3, 4]
SCORE_KEYS = (
    *("agreement", "disagreements_by_kind", "trials_all_agree"),
    *("boundary", "paragraphs", "studies"),
)

# Words bound for the site: plain, checked by the word check in the tests. Drafted by Claude at his ask
# (2026-12-22); he re-reads them with the rest of the site copy in Phase 6.
SELECTION_WORDS = (
    "We searched ClinicalTrials.gov for recruiting studies of the cancer in the story, then checked every "
    "study the search returned against four rules. The age in the story is within the study's age limits. "
    "The study's own title, conditions or keywords name that cancer. At least one site in the United States is "
    "recruiting. And the study's own text shows which of its two lists, inclusion or exclusion, each of its "
    "rules is on. From the studies that pass all four, up to eight for each story are picked by a random "
    "draw that was fixed in advance. No person and no AI model chose them. On December 27, 2026 we corrected "
    "the check on the cancer, which had relied on ClinicalTrials.gov's index and let in studies of other "
    "conditions. The studies it had let in by mistake were replaced by the next ones in the same draw."
)


class SampleError(DemoError):
    """The sample cannot be drawn from what is there."""


def _record(body: bytes, where: str) -> dict[str, Any]:
    try:
        data = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as error:
        raise SampleError(f"{where}: not JSON") from error
    if not isinstance(data, dict):
        raise SampleError(f"{where}: not a JSON object")
    return data


def first_drawn(demo_dir: Path, settings: Settings) -> dict[str, list[str]]:
    """The first draw's trials by story, from ``first-draw/sample/``; none when there was no earlier draw."""
    folder = demo_dir / FIRST_DRAW / "sample"
    if not folder.is_dir():
        return {story.id: [] for story in settings.stories}
    return {
        story.id: list(_record(_read(folder / f"{story.id}.json"), f"first {story.id}")["sampled"])
        for story in settings.stories
    }


def story_sample(
    settings: Settings, story_id: str, selection: bytes, first: Sequence[str] = ()
) -> bytes:
    """``sample/<id>.json``: every passed study with its draw value, and the 8 that are shown.

    A trial of the first draw stays while it passes the rules as they are now; only one that fails them
    leaves. The places left are filled by the lowest draw values. A development trial is passed over, because
    a prompt was developed on it. With no first draw, this is the 8 lowest.
    """
    record = _record(selection, f"selection/{story_id}.json")
    if record.get("rules_applied") != RULES_NEEDED or record.get("story_id") != story_id:
        raise SampleError(
            f"selection/{story_id}.json has not had all four rules: lock the splitter, "
            "then run `demo select`"
        )
    passed = sorted(study["nct_id"] for study in record["studies"] if study["passed"])
    values = {nct_id: draw_value(settings.sample_seed, story_id, nct_id) for nct_id in passed}
    development = settings.story(story_id).development
    kept = sorted(set(first) & set(passed))
    if set(first) & set(development):
        raise SampleError(f"story {story_id}: a development trial was in the first draw")
    order = sorted(set(passed) - set(kept) - set(development), key=lambda nct_id: values[nct_id])
    added = sorted(order[: SAMPLE_SIZE - len(kept)])
    sampled = sorted([*kept, *added])
    chosen = set(sampled)
    return to_json_bytes(
        {
            "schema_version": DRAW_SCHEMA_VERSION,
            "story_id": story_id,
            "snapshot_date": record["snapshot_date"],
            "seed": settings.sample_seed,
            "counts": {"passed": len(passed), "sampled": len(sampled)},
            "studies": [
                {"nct_id": nct_id, "draw_value": values[nct_id], "sampled": nct_id in chosen}
                for nct_id in passed
            ],
            "sampled": sampled,
            "development": sorted(development),
            "first_draw": {
                "kept": kept,
                "left_out": sorted(set(first) - set(kept)),
                "added": added if first else [],
            },
        }
    )


def build(
    settings: Settings,
    selections: Mapping[str, bytes],
    first: Mapping[str, Sequence[str]] | None = None,
) -> dict[str, bytes]:
    return {
        story.id: story_sample(
            settings, story.id, selections[story.id], (first or {}).get(story.id, ())
        )
        for story in settings.stories
    }


def split_files(
    samples: Mapping[str, bytes], snapshot: ctgov.Snapshot, splitter_sha256: str
) -> dict[str, bytes]:
    """``split/<NCT ID>.json`` for every sampled trial of every story, by NCT ID."""
    wanted: set[str] = set()
    for story_id, body in samples.items():
        wanted.update(_record(body, f"sample/{story_id}.json")["sampled"])
    blocks = known_answer.blocks(snapshot)
    built = {}
    for nct_id in sorted(wanted):
        if nct_id not in blocks:
            raise SampleError(f"{nct_id} is sampled and not in the snapshot")
        found = splitter.split(blocks[nct_id])
        built[nct_id] = to_json_bytes(
            {
                "schema_version": SCHEMA_VERSION,
                "nct_id": nct_id,
                "snapshot_date": snapshot.date,
                "splitter_version": splitter.SPLITTER_VERSION,
                "splitter_sha256": splitter_sha256,
                "units": [asdict(unit) for unit in found.units],
                "failures": [asdict(failure) for failure in found.failures],
            }
        )
    return built


def _score(demo_dir: Path, half: str) -> dict[str, Any] | None:
    path = splitter_score.score_path(demo_dir, half)
    if not path.exists():
        return None
    record = _record(path.read_bytes(), path.name)
    return {key: record[key] for key in SCORE_KEYS}


def _earlier_scores(demo_dir: Path) -> dict[str, Any]:
    """Every earlier version's one test score: published beside the current one, never replaced."""
    folder = splitter_score.score_path(demo_dir, splitter_score.TEST).parent
    found = {}
    for path in sorted(folder.glob("score-test-v*.json")):
        version = path.stem.removeprefix("score-test-")
        if version != splitter.SPLITTER_VERSION:
            record = _record(path.read_bytes(), path.name)
            found[version] = {key: record[key] for key in SCORE_KEYS}
    return found


def summary(
    settings: Settings,
    snapshot: ctgov.Snapshot,
    selections: Mapping[str, bytes],
    samples: Mapping[str, bytes],
    demo_dir: Path,
    splitter_sha256: str,
) -> bytes:
    """``summary.json``: this part's published figures (§14)."""
    stories = {}
    for story in settings.stories:
        selected = _record(selections[story.id], f"selection/{story.id}.json")
        sampled = _record(samples[story.id], f"sample/{story.id}.json")
        stories[story.id] = {**selected["counts"], "sampled": sampled["counts"]["sampled"]}
    failures = dict.fromkeys(splitter_score.FAILURE_KINDS, 0)
    for block in known_answer.blocks(snapshot).values():
        for failure in splitter.split(block).failures:
            failures[failure.kind] += 1
    return to_json_bytes(
        {
            "schema_version": SCHEMA_VERSION,
            "seeds": {"sample": settings.sample_seed, "splitter": settings.splitter_seed},
            "selection_rule": SELECTION_WORDS,
            "snapshot": {
                "date": snapshot.date,
                "api_version": snapshot.api_version,
                "data_timestamp": snapshot.data_timestamp,
            },
            "stories": stories,
            "splitter": {
                "version": splitter.SPLITTER_VERSION,
                "sha256": splitter_sha256,
                "test_half": _score(demo_dir, splitter_score.TEST),
                "earlier_test_halves": _earlier_scores(demo_dir),
                "dev_half": _score(demo_dir, splitter_score.DEV),
                "failures_over_snapshot": failures,
            },
        }
    )


# --- writing -----------------------------------------------------------------


def _read(path: Path) -> bytes:
    try:
        return path.read_bytes()
    except OSError as error:
        raise SampleError(f"{path} is missing: run the step before this one") from error


def _locked_sha(demo_dir: Path, splitter_file: Path) -> str:
    if splitter_score.lock_state(demo_dir, splitter_file) != "matches":
        raise SampleError("there is no splitter lock that matches splitter.py")
    return splitter_score.sha256_of(splitter_file)


def _committed(demo_dir: Path, settings: Settings, folder: str) -> dict[str, bytes]:
    return {story.id: _read(demo_dir / folder / f"{story.id}.json") for story in settings.stories}


def _snapshot(demo_dir: Path) -> ctgov.Snapshot:
    folder = ctgov.latest_snapshot(demo_dir / "snapshot")
    if folder is None:
        raise SampleError(f"there is no complete snapshot under {demo_dir / 'snapshot'}")
    return ctgov.load_snapshot(folder)


def write_sample(demo_dir: Path, settings: Settings) -> dict[str, int]:
    built = build(
        settings, _committed(demo_dir, settings, "selection"), first_drawn(demo_dir, settings)
    )
    target = demo_dir / "sample"
    target.mkdir(parents=True, exist_ok=True)
    for story_id, body in built.items():
        (target / f"{story_id}.json").write_bytes(body)
    return {story_id: len(json.loads(body)["sampled"]) for story_id, body in built.items()}


def write_split(
    demo_dir: Path, settings: Settings, splitter_file: Path = splitter_score.SPLITTER_FILE
) -> int:
    sha256 = _locked_sha(demo_dir, splitter_file)
    built = split_files(_committed(demo_dir, settings, "sample"), _snapshot(demo_dir), sha256)
    target = demo_dir / "split"
    target.mkdir(parents=True, exist_ok=True)
    for stale in target.glob("NCT*.json"):  # derived: a trial no longer sampled has no split
        if stale.stem not in built:
            stale.unlink()
    for nct_id, body in built.items():
        (target / f"{nct_id}.json").write_bytes(body)
    return len(built)


def write_summary(
    demo_dir: Path, settings: Settings, splitter_file: Path = splitter_score.SPLITTER_FILE
) -> Path:
    content = summary(
        settings,
        _snapshot(demo_dir),
        _committed(demo_dir, settings, "selection"),
        _committed(demo_dir, settings, "sample"),
        demo_dir,
        _locked_sha(demo_dir, splitter_file),
    )
    target = demo_dir / "summary.json"
    target.write_bytes(content)
    return target
