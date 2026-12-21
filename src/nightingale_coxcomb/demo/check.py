"""``demo check`` and ``demo story-check``: what can be recomputed from the committed files (§4.3).

``demo check`` is inside ``make check`` and CI, which have neither Punkt nor NIH's file. It verifies the
snapshot, rebuilds the selection and compares it byte for byte, and checks each story against its frozen
record. ``story-check`` needs Punkt and is run locally.

Each check is one line, ``(ok, text)``; a failed one does not stop the others.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from nightingale_coxcomb.demo import DemoError, ctgov, selection, stories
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


def _selection(demo_dir: Path, settings: Settings, snapshot: ctgov.Snapshot | None) -> list[Line]:
    folder = demo_dir / "selection"
    present = sorted(path.name for path in folder.iterdir()) if folder.is_dir() else []
    if snapshot is None:
        if present:
            return [
                Line(False, f"selection: {present[0]} exists and there is no verified snapshot")
            ]
        return [Line(True, "selection: nothing to rebuild")]
    try:
        built = selection.build(settings, snapshot)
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


def run(demo_dir: Path, load: Callable[[Path], Settings] = load_settings) -> list[Line]:
    try:
        settings = load(demo_dir / "settings.toml")
    except DemoError as error:
        return [Line(False, f"settings: {error}")]
    lines = [Line(True, f"settings: {len(settings.stories)} stories")]
    found, snapshot = _snapshots(demo_dir)
    lines += found
    lines += _selection(demo_dir, settings, snapshot)
    for story in settings.stories:
        lines += _story(demo_dir, story.id)
    lines += _unknown_folders(demo_dir, settings)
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
