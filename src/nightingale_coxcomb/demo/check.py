"""``demo check`` and ``demo story-check``: what can be recomputed from the committed files (§4.3).

``demo check`` is inside ``make check`` and CI, which have neither Punkt nor NIH's file. It verifies the
snapshot; rebuilds the selection (with rule 4 under a matching splitter lock), the sample, the split files,
the splitter's scores and the summary, and compares each byte for byte; and checks each story against its
frozen record. A derived file that has not been written yet is said so, and passes. ``story-check`` needs
Punkt and is run locally.

Each check is one line, ``(ok, text)``; a failed one does not stop the others.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from nightingale_coxcomb.demo import (
    DemoError,
    build,
    ctgov,
    figures,
    known_answer,
    reads,
    records,
    roles,
    runfiles,
    sample,
    selection,
    splitter,
    splitter_score,
    stories,
)
from nightingale_coxcomb.demo.inputs import load_inputs
from nightingale_coxcomb.demo.settings import Settings, load_settings


@dataclass(frozen=True)
class Line:
    ok: bool
    text: str


def _snapshots(demo_dir: Path) -> tuple[list[Line], ctgov.Snapshot | None]:
    """Every dated folder verified. The newest complete one is returned for the selection."""
    root = demo_dir / "snapshot"
    entries = sorted(root.iterdir(), key=lambda path: path.name) if root.is_dir() else []
    if not entries:
        return [Line(True, "snapshot: none yet, nothing to verify")], None
    lines = []
    latest = ctgov.latest_snapshot(root)
    newest: ctgov.Snapshot | None = None
    for path in entries:
        if not path.is_dir() or not ctgov.DATED.fullmatch(path.name):
            lines.append(Line(False, f"snapshot: {path.name} is not a dated folder"))
            continue
        try:
            snapshot = ctgov.load_snapshot(path)
        except (DemoError, OSError) as error:
            lines.append(Line(False, f"snapshot {path.name}: {error}"))
            continue
        total = sum(len(studies) for studies in snapshot.studies.values())
        lines.append(Line(True, f"snapshot {path.name}: verified, {total} studies"))
        if path == latest:
            newest = snapshot
    return lines, newest


def _selection(
    demo_dir: Path, settings: Settings, snapshot: ctgov.Snapshot | None, locked: bool
) -> list[Line]:
    folder = demo_dir / "selection"
    present = sorted(path.name for path in folder.iterdir()) if folder.is_dir() else []
    if snapshot is None:
        if present:
            return [
                Line(False, f"selection: {present[0]} exists and there is no verified snapshot")
            ]
        return [Line(True, "selection: nothing to rebuild")]
    try:
        built = selection.build(settings, snapshot, locked=locked)
    except DemoError as error:
        return [Line(False, f"selection: {error}")]
    wanted = {f"{story_id}.json": body for story_id, (body, _) in built.items()}
    lines = [
        Line(False, f"selection: {name} is not a story's file")
        for name in present
        if name not in wanted
    ]
    for name, body in wanted.items():
        if name not in present:
            lines.append(Line(False, f"selection/{name}: missing (run `demo select`)"))
        elif (folder / name).read_bytes() != body:
            lines.append(Line(False, f"selection/{name}: differs from the rebuild"))
        else:
            lines.append(Line(True, f"selection/{name}: equals the rebuild"))
    return lines


def _story(demo_dir: Path, story_id: str) -> list[Line]:
    """The text rule and word check on every ``.txt``; every ``.json`` against its ``.txt``."""
    lines = []
    written = stories.versions(demo_dir, story_id, "txt")
    frozen = stories.versions(demo_dir, story_id, "json")
    if stories.VERSION not in written:
        lines.append(Line(False, f"story {story_id}: story-{stories.VERSION}.txt is missing"))
    for version in sorted({*written, *frozen}):
        name = f"story {story_id} {version}"
        try:
            if version in written:
                path = stories.txt_path(demo_dir, story_id, version)
                story = stories.read_story(path, story_id)
                stories.word_check(story_id, path.name, story.text)
            if version in frozen:
                stories.check_record(demo_dir, story_id, version)
                lines.append(Line(True, f"{name}: word check clean, frozen record equals its text"))
            else:
                lines.append(Line(True, f"{name}: word check clean, not frozen yet"))
        except DemoError as error:
            lines.append(Line(False, f"{name}: {error}"))
    return lines


def _unknown_folders(demo_dir: Path, settings: Settings) -> list[Line]:
    folder = demo_dir / "stories"
    known = {story.id for story in settings.stories}
    return [
        Line(False, f"stories/{path.name}: not a story in the settings")
        for path in (sorted(folder.iterdir()) if folder.is_dir() else [])
        if path.is_dir() and path.name not in known
    ]


def _same(path: Path, name: str, wanted: bytes) -> Line:
    if not path.exists():
        return Line(False, f"{name}: missing")
    if path.read_bytes() != wanted:
        return Line(False, f"{name}: differs from the rebuild")
    return Line(True, f"{name}: equals the rebuild")


def _folder(demo_dir: Path, name: str, wanted: dict[str, bytes]) -> list[Line]:
    """A derived folder against its rebuild: nothing differs, is missing or is extra."""
    folder = demo_dir / name
    present = sorted(path.name for path in folder.iterdir())
    lines = [
        Line(False, f"{name}/{extra}: not in the rebuild")
        for extra in present
        if extra not in wanted
    ]
    return lines + [_same(folder / file, f"{name}/{file}", body) for file, body in wanted.items()]


def _lock(demo_dir: Path, splitter_file: Path) -> tuple[list[Line], bool]:
    try:
        state = splitter_score.lock_state(demo_dir, splitter_file)
    except DemoError as error:
        return [Line(False, f"splitter lock: {error}")], False
    if state == "none":
        return [Line(True, "splitter lock: none yet, rule 4 is not applied")], False
    if state == "differs":
        return [Line(False, "splitter lock: it does not name splitter.py as it is now")], False
    return [Line(True, "splitter lock: names splitter.py as it is")], True


def _earlier(folder: Path) -> list[Line]:
    """An earlier version's lock and its one test score stay, and name the same splitter and known answer.

    That splitter is in git at the lock's commit, not here, so its score is not rebuilt.
    """
    lines = []
    for path in sorted(folder.glob("score-test-v*.json")):
        version = path.stem.removeprefix("score-test-")
        if version == splitter.SPLITTER_VERSION:
            continue
        try:
            score = json.loads(path.read_bytes())
            lock = json.loads((folder / f"lock-{version}.json").read_bytes())
            same = (
                score["splitter_version"] == lock["splitter_version"] == version
                and score["splitter_sha256"] == lock["splitter_sha256"]
                and score["known_answer_sha256"] == lock["yardstick"]["known-answer.json"]
            )
        except (OSError, ValueError, KeyError, TypeError) as error:
            lines.append(Line(False, f"splitter/{path.name}: {type(error).__name__} with its lock"))
            continue
        said = "its own lock names its splitter" if same else "it is not its lock's score"
        lines.append(Line(same, f"splitter/{path.name}: {said}"))
    return lines


def _scores(demo_dir: Path, settings: Settings, splitter_file: Path) -> list[Line]:
    folder = demo_dir / "splitter"
    if not folder.is_dir():
        return [Line(True, "splitter: no known answer yet")]
    lines = []
    for path in sorted(folder.iterdir()):
        name = path.name
        if not re.fullmatch(
            r"known-answer\.json|draw\.json|score-dev\.json|(lock|score-test)-v[0-9]+\.json", name
        ):
            lines.append(Line(False, f"splitter/{name}: not a splitter file"))
    lines += _earlier(folder)
    try:
        if known_answer.path(demo_dir).exists():
            answer = known_answer.load(demo_dir)
            lines.append(Line(True, f"known answer: {len(answer.paragraphs)} studies read"))
        else:
            answer = None
            lines.append(Line(True, "splitter: no known answer yet"))
        if splitter_score.draw_path(demo_dir).exists():
            if answer is None:
                raise splitter_score.ScoreError("draw.json exists without a known answer")
            drawn = splitter_score.load_draw(demo_dir, settings, answer)
            lines.append(Line(True, f"draw: {len(drawn['dev'])} dev, {len(drawn['test'])} test"))
        else:
            lines.append(Line(True, "draw: not drawn yet"))
        for half in (splitter_score.DEV, splitter_score.TEST):
            path = splitter_score.score_path(demo_dir, half)
            if not path.exists():
                lines.append(Line(True, f"{path.name}: not scored yet"))
                continue
            if (
                half == splitter_score.TEST
                and splitter_score.lock_state(demo_dir, splitter_file) != "matches"
            ):
                lines.append(Line(False, f"{path.name}: exists without a matching lock"))
                continue
            wanted = splitter_score.score_bytes(demo_dir, settings, half, splitter_file)
            lines.append(_same(path, f"splitter/{path.name}", wanted))
    except DemoError as error:
        lines.append(Line(False, f"splitter: {error}"))
    return lines


def _derived(
    demo_dir: Path,
    settings: Settings,
    snapshot: ctgov.Snapshot | None,
    locked: bool,
    splitter_file: Path,
) -> list[Line]:
    """The sample, the split files and the summary, each only once it has been written."""
    sample_written = (demo_dir / "sample").is_dir()
    split_written = (demo_dir / "split").is_dir()
    summary_path = demo_dir / "summary.json"
    if not (sample_written or split_written or summary_path.exists()):
        return [Line(True, "sample, split files and summary: not written yet")]
    if snapshot is None or not locked or not sample_written:
        return [Line(False, "sample: a derived file exists without its snapshot, lock or sample")]
    try:
        selections = {
            story_id: body
            for story_id, (body, _) in selection.build(settings, snapshot, locked=True).items()
        }
        samples = sample.build(settings, selections)
        lines = _folder(demo_dir, "sample", {f"{key}.json": body for key, body in samples.items()})
        sha256 = splitter_score.sha256_of(splitter_file)
        if split_written:
            splits = sample.split_files(samples, snapshot, sha256)
            lines += _folder(
                demo_dir, "split", {f"{key}.json": body for key, body in splits.items()}
            )
        else:
            lines.append(Line(True, "split files: not written yet"))
        if summary_path.exists():
            wanted = sample.summary(settings, snapshot, selections, samples, demo_dir, sha256)
            lines.append(_same(summary_path, "summary.json", wanted))
        else:
            lines.append(Line(True, "summary.json: not written yet"))
    except DemoError as error:
        return [Line(False, f"sample: {error}")]
    return lines


def _roles(demo_dir: Path, splitter_file: Path) -> list[Line]:
    if not (demo_dir / "roles.json").exists():
        return [Line(True, "roles.json: not written yet")]
    try:
        _, trials = roles.load_trials(demo_dir, splitter_file)
    except (DemoError, OSError) as error:
        return [Line(False, f"roles.json: {error}")]
    return [Line(True, f"roles.json: well formed, {len(trials)} trials")]


def _runs(demo_dir: Path) -> list[Line]:
    folder = demo_dir / "runs"
    found = sorted(folder.iterdir()) if folder.is_dir() else []
    if not found:
        return [Line(True, "runs: not written yet")]
    lines = []
    for path in found:
        try:
            if not path.is_dir():
                raise runfiles.RunError("not a run's folder")
            runfiles.check_folder(path)
        except (DemoError, OSError) as error:
            lines.append(Line(False, f"runs/{path.name}: {error}"))
        else:
            lines.append(Line(True, f"runs/{path.name}: files parse, hashes and IDs agree"))
    return lines


def _records(demo_dir: Path, splitter_file: Path) -> list[Line]:
    if not build.path_of(demo_dir).exists():
        if records.folder(demo_dir).exists():
            return [Line(False, "records: exist and there is no build.toml")]
        return [Line(True, "records and reads: not written yet (no build.toml)")]
    try:
        pinned = build.load(demo_dir)
        if not (demo_dir / "runs" / pinned.run_id / "run.json").exists():
            if records.folder(demo_dir).exists():
                return [Line(False, "records: exist and build.toml's run does not")]
            return [Line(True, "records and reads: not written yet (the build has not run)")]
        found = runfiles.evaluate(demo_dir, pinned.run_id, load_inputs(demo_dir, splitter_file))
        build.check_run(pinned, found.run, found.explanation_pin)
        written = records.folder(demo_dir).exists()
        if not found.complete:
            if written or (demo_dir / "review" / pinned.run_id).exists():
                return [Line(False, "records or reads: exist and the build run is not complete")]
            return [Line(True, "records and reads: not written yet (the build is not complete)")]
        known = reads.load(demo_dir, found)
        names = [reads.MODELS[key] for key in known.models]
        if known.tie_break is not None:
            names.append(reads.THIRD[known.tie_break.reader])
        state = "finished" if known.finished else "not finished"
        read = Line(True, f"reads: {state}; by {', '.join(names) or 'no model yet'}; by no person")
        if not written:
            return [read, Line(True, "records: not written yet")]
        wanted = records.build_records(found, known)
        counted = figures.files(demo_dir, found, known, wanted)
    except (DemoError, OSError) as error:
        return [Line(False, f"records: {error}")]
    lines = [read, *_folder(demo_dir, "records", {f"{n}.json": b for n, b in wanted.items()})]
    return lines + [_same(path, path.name, body) for path, body in counted.items()]


def run(
    demo_dir: Path,
    load: Callable[[Path], Settings] = load_settings,
    splitter_file: Path = splitter_score.SPLITTER_FILE,
) -> list[Line]:
    try:
        settings = load(demo_dir / "settings.toml")
    except DemoError as error:
        return [Line(False, f"settings: {error}")]
    lines = [Line(True, f"settings: {len(settings.stories)} stories")]
    found, snapshot = _snapshots(demo_dir)
    lines += found
    locked_lines, locked = _lock(demo_dir, splitter_file)
    lines += locked_lines
    lines += _selection(demo_dir, settings, snapshot, locked)
    lines += _scores(demo_dir, settings, splitter_file)
    lines += _derived(demo_dir, settings, snapshot, locked, splitter_file)
    for story in settings.stories:
        lines += _story(demo_dir, story.id)
    lines += _unknown_folders(demo_dir, settings)
    lines += _roles(demo_dir, splitter_file)
    lines += _runs(demo_dir)
    lines += _records(demo_dir, splitter_file)
    return lines


def run_stories(demo_dir: Path, load_splitter: Callable[[], stories.Splitter]) -> list[Line]:
    """``story-check``: re-number each frozen story with Punkt."""
    settings = load_settings(demo_dir / "settings.toml")
    frozen = [
        (story.id, version)
        for story in settings.stories
        for version in stories.versions(demo_dir, story.id, "json")
    ]
    if not frozen:
        return [Line(True, "no story is frozen yet")]
    splitter = load_splitter()
    lines = []
    for story_id, version in frozen:
        try:
            stories.renumber(demo_dir, story_id, version, splitter)
        except DemoError as error:
            lines.append(Line(False, str(error)))
        else:
            lines.append(Line(True, f"story {story_id} {version}: Punkt cuts it as frozen"))
    return lines
