"""The stories: the text rule, the numbering by Punkt, and the freeze (Part A IMPLEMENTATION doc §7.3).

A story is ``stories/<id>/story-v<n>.txt``: one line of text. Its freeze writes ``story-v<n>.json`` beside it,
once, holding the text, its hash and its numbered sentences, as Punkt (the splitter that numbers the
benchmark's TREC notes) cut them. There is no consent sentence (D6).

This is the one module of ``demo/`` that is not standard library only: it reads Punkt through
``instrument/sentences.py``. The splitter is an argument, so tests run without Punkt.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

from nightingale_coxcomb import wording
from nightingale_coxcomb.demo import DemoError, to_json_bytes
from nightingale_coxcomb.instrument.sentences import NUMBERING_NLTK
from nightingale_coxcomb.run import store

SCHEMA_VERSION = 1
VERSION = "v1"  # the one version frozen for now
STORY_FILE = re.compile(r"story-(v[1-9][0-9]*)\.(txt|json)")
_HEX64 = re.compile(r"[0-9a-f]{64}")
_RECORD_KEYS = (
    "schema_version",
    "id",
    "version",
    "text",
    "sha256",
    "sentences",
    "numbering",
    "punkt_sha256",
)


class StoryError(DemoError):
    """A story's file or record is refused. Messages never carry its text."""


class Splitter(Protocol):
    @property
    def sha256(self) -> str: ...

    def split(self, text: str) -> list[str]: ...


@dataclass(frozen=True)
class Story:
    text: str
    sha256: str  # of the .txt file's bytes


def read_story(path: Path, story_id: str) -> Story:
    """The text rule: UTF-8, one line ending in exactly one newline, no tab, return or double space."""
    where = f"story {story_id} ({path.name})"
    try:
        body = path.read_bytes()
    except OSError as error:
        raise StoryError(f"{where}: cannot be read ({type(error).__name__})") from error
    try:
        written = body.decode("utf-8")
    except UnicodeDecodeError as error:
        raise StoryError(f"{where}: not UTF-8") from error
    if not written.endswith("\n"):
        raise StoryError(f"{where}: does not end with a newline")
    text = written[:-1]
    if "\r" in text:
        raise StoryError(f"{where}: holds a carriage return")
    # splitlines() also sees the other line separators Unicode has.
    if "\n" in text or len(text.splitlines()) > 1:
        raise StoryError(f"{where}: holds more than one line")
    if "\t" in text:
        raise StoryError(f"{where}: holds a tab")
    if "  " in text:
        raise StoryError(f"{where}: holds a double space")
    if not text.strip() or text != text.strip() or text.startswith("\ufeff"):
        raise StoryError(f"{where}: is empty or begins or ends with a space or a byte order mark")
    return Story(text, hashlib.sha256(body).hexdigest())


def word_check(story_id: str, name: str, text: str) -> None:
    """``planning/06`` §4.1's never words, with no allowances."""
    report = wording.check(
        [wording.Entry(text=text, voice="own", where=f"story {story_id}/{name}")]
    )
    if report.violations:
        raise StoryError("; ".join(violation.message() for violation in report.violations))


def number(story_id: str, text: str, splitter: Splitter) -> list[str]:
    """Punkt's sentences, refused unless they join back to the text exactly."""
    sentences = splitter.split(text)
    if not sentences or " ".join(sentences) != text:
        raise StoryError(
            f"story {story_id}: the numbered sentences do not join back to the text: "
            f"reword the story, never edit the numbering"
        )
    return sentences


def txt_path(demo_dir: Path, story_id: str, version: str = VERSION) -> Path:
    return demo_dir / "stories" / story_id / f"story-{version}.txt"


def record_path(demo_dir: Path, story_id: str, version: str = VERSION) -> Path:
    return demo_dir / "stories" / story_id / f"story-{version}.json"


def freeze(demo_dir: Path, story_id: str, splitter: Splitter) -> tuple[Path, int]:
    """Check the story and write ``story-v1.json`` once. Returns the path and the sentence count."""
    target = record_path(demo_dir, story_id)
    if target.exists():
        raise StoryError(
            f"{target} exists: a story is frozen once; a changed story is a new version"
        )
    source = txt_path(demo_dir, story_id)
    story = read_story(source, story_id)
    sentences = number(story_id, story.text, splitter)
    word_check(story_id, source.name, story.text)
    record = {
        "schema_version": SCHEMA_VERSION,
        "id": story_id,
        "version": VERSION,
        "text": story.text,
        "sha256": story.sha256,
        "sentences": sentences,
        "numbering": NUMBERING_NLTK,
        "punkt_sha256": splitter.sha256,
    }
    store.write_once(target, to_json_bytes(record))
    return target, len(sentences)


def check_record(demo_dir: Path, story_id: str, version: str) -> dict[str, Any]:
    """A frozen story's JSON against its ``.txt``: well formed, same hash, same text, sentences join back."""
    path = record_path(demo_dir, story_id, version)
    where = f"story {story_id} ({path.name})"
    try:
        record = json.loads(path.read_bytes().decode("utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise StoryError(f"{where}: cannot be read as JSON ({type(error).__name__})") from error
    if not isinstance(record, dict) or sorted(record) != sorted(_RECORD_KEYS):
        raise StoryError(f"{where}: does not hold exactly the fields {', '.join(_RECORD_KEYS)}")
    expected = {
        "schema_version": SCHEMA_VERSION,
        "id": story_id,
        "version": version,
        "numbering": NUMBERING_NLTK,
    }
    for key, value in expected.items():
        if type(record[key]) is not type(value) or record[key] != value:
            raise StoryError(f"{where}: `{key}` is not {value!r}")
    punkt = record["punkt_sha256"]
    if not isinstance(punkt, str) or not _HEX64.fullmatch(punkt):
        raise StoryError(f"{where}: `punkt_sha256` is not a SHA-256")
    story = read_story(txt_path(demo_dir, story_id, version), story_id)
    if record["sha256"] != story.sha256:
        raise StoryError(f"{where}: `sha256` is not the hash of the .txt file")
    if record["text"] != story.text:
        raise StoryError(f"{where}: `text` is not the .txt file's text")
    sentences = record["sentences"]
    if (
        not isinstance(sentences, list)
        or not sentences
        or not all(isinstance(sentence, str) for sentence in sentences)
        or " ".join(sentences) != story.text
    ):
        raise StoryError(f"{where}: `sentences` do not join back to the text")
    return record


def renumber(demo_dir: Path, story_id: str, version: str, splitter: Splitter) -> None:
    """``story-check``: Punkt, run again, must cut the frozen story as its JSON has it."""
    record = check_record(demo_dir, story_id, version)
    where = f"story {story_id} (story-{version}.json)"
    if record["punkt_sha256"] != splitter.sha256:
        raise StoryError(f"{where}: was numbered with a different Punkt model")
    if splitter.split(record["text"]) != record["sentences"]:
        raise StoryError(f"{where}: Punkt now cuts the story differently")


def versions(demo_dir: Path, story_id: str, suffix: str) -> list[str]:
    """The versions of a story that have a file of this suffix (``txt`` or ``json``), in order."""
    folder = demo_dir / "stories" / story_id
    if not folder.is_dir():
        return []
    found = [
        match.group(1)
        for path in folder.iterdir()
        if (match := STORY_FILE.fullmatch(path.name)) and match.group(2) == suffix
    ]
    return sorted(found, key=lambda version: int(version[1:]))
