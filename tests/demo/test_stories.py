"""The text rule, the numbering and the freeze, with a fake splitter: CI has no Punkt."""

from __future__ import annotations

import hashlib
import json
import stat
from pathlib import Path

import pytest

from nightingale_coxcomb.demo import stories
from nightingale_coxcomb.instrument.sentences import NUMBERING_NLTK
from nightingale_coxcomb.run import store
from tests.demo.builders import STORY_TEXT, FakeSplitter, make_demo, write_story


@pytest.mark.parametrize(
    ("raw", "says"),
    [
        (b"One. Two.", "does not end with a newline"),
        (b"One. Two.\n\n", "more than one line"),
        (b"One.\nTwo.\n", "more than one line"),
        ("One.\u2028Two.\n".encode(), "more than one line"),
        (b"One. Two.\r\n", "carriage return"),
        (b"One.\tTwo.\n", "tab"),
        (b"One.  Two.\n", "double space"),
        (b"\n", "empty"),
        (b" One.\n", "begins or ends with a space"),
        (b"One. \n", "begins or ends with a space"),
        ("\ufeffOne.\n".encode(), "byte order mark"),
        (b"\xff\n", "not UTF-8"),
    ],
)
def test_the_text_rule(tmp_path: Path, raw: bytes, says: str) -> None:
    path = write_story(tmp_path, "nb", raw=raw)
    with pytest.raises(stories.StoryError, match=says):
        stories.read_story(path, "nb")


def test_the_text_is_the_file_without_its_newline(tmp_path: Path) -> None:
    story = stories.read_story(write_story(tmp_path, "nb"), "nb")
    assert story.text == STORY_TEXT
    assert story.sha256 == hashlib.sha256((STORY_TEXT + "\n").encode()).hexdigest()
    with pytest.raises(stories.StoryError, match="cannot be read"):
        stories.read_story(tmp_path / "none.txt", "nb")


class Dropping(FakeSplitter):
    def split(self, text: str) -> list[str]:
        return [sentence[:-1] for sentence in super().split(text)]


class Nothing(FakeSplitter):
    def split(self, text: str) -> list[str]:
        return []


@pytest.mark.parametrize("splitter", [Dropping(), Nothing()])
def test_a_splitter_that_drops_or_alters_is_refused(tmp_path: Path, splitter: FakeSplitter) -> None:
    demo_dir = make_demo(tmp_path)
    with pytest.raises(stories.StoryError, match="do not join back"):
        stories.freeze(demo_dir, "nb", splitter)
    assert not stories.record_path(demo_dir, "nb").exists()


def test_the_freeze_writes_the_record_once(tmp_path: Path) -> None:
    demo_dir = make_demo(tmp_path)
    path, count = stories.freeze(demo_dir, "nb", FakeSplitter())
    assert (path, count) == (demo_dir / "stories" / "nb" / "story-v1.json", 3)
    assert stat.S_IMODE(path.stat().st_mode) == 0o444
    body = path.read_bytes()
    assert json.loads(body) == {
        "schema_version": 1,
        "id": "nb",
        "version": "v1",
        "text": STORY_TEXT,
        "sha256": hashlib.sha256((STORY_TEXT + "\n").encode()).hexdigest(),
        "sentences": ["Pip is five and we live in the Midwest.", "Pip likes drawing.",
                      "We have a small dog."],
        "numbering": NUMBERING_NLTK,
        "punkt_sha256": "f" * 64,
    }  # fmt: skip
    assert "consent" not in body.decode()
    with pytest.raises(stories.StoryError, match="frozen once"):
        stories.freeze(demo_dir, "nb", FakeSplitter())
    assert path.read_bytes() == body
    with pytest.raises(store.AlreadyWritten):
        store.write_once(path, b"x")


def test_a_never_word_is_refused_without_showing_the_story(tmp_path: Path) -> None:
    demo_dir = make_demo(tmp_path)
    write_story(demo_dir, "nb", "Pip likes drawing. We hope for a cure.")
    with pytest.raises(stories.StoryError) as refusal:
        stories.freeze(demo_dir, "nb", FakeSplitter())
    message = str(refusal.value)
    assert 'never word "hope"' in message and 'never word "cure"' in message
    assert "Pip" not in message
    assert not stories.record_path(demo_dir, "nb").exists()


def _frozen(tmp_path: Path) -> tuple[Path, Path]:
    demo_dir = make_demo(tmp_path)
    path, _ = stories.freeze(demo_dir, "nb", FakeSplitter())
    path.chmod(0o644)
    return demo_dir, path


@pytest.mark.parametrize(
    ("key", "value", "says"),
    [
        ("sha256", "0" * 64, "`sha256` is not the hash"),
        ("text", "Other.", "`text` is not"),
        ("sentences", ["Pip."], "do not join back"),
        ("sentences", "Pip.", "do not join back"),
        ("sentences", [1], "do not join back"),
        ("schema_version", 2, "`schema_version`"),
        ("schema_version", True, "`schema_version`"),
        ("id", "all", "`id`"),
        ("version", "v2", "`version`"),
        ("numbering", "label-file", "`numbering`"),
        ("punkt_sha256", "abc", "`punkt_sha256`"),
    ],
)
def test_each_wrong_field_of_a_record_is_refused(
    tmp_path: Path, key: str, value: object, says: str
) -> None:
    demo_dir, path = _frozen(tmp_path)
    stories.check_record(demo_dir, "nb", "v1")
    record = json.loads(path.read_bytes())
    record[key] = value
    path.write_text(json.dumps(record))
    with pytest.raises(stories.StoryError, match=says):
        stories.check_record(demo_dir, "nb", "v1")


def test_a_missing_extra_or_unreadable_record_field_and_a_missing_txt_are_refused(
    tmp_path: Path,
) -> None:
    demo_dir, path = _frozen(tmp_path)
    record = json.loads(path.read_bytes())
    wrong: tuple[object, ...] = (
        {k: v for k, v in record.items() if k != "sha256"},
        {**record, "consent": "x"},
        [],
    )
    for broken in wrong:
        path.write_text(json.dumps(broken))
        with pytest.raises(stories.StoryError, match="exactly the fields"):
            stories.check_record(demo_dir, "nb", "v1")
    path.write_text("{")
    with pytest.raises(stories.StoryError, match="cannot be read"):
        stories.check_record(demo_dir, "nb", "v1")
    path.write_text(json.dumps(record))
    stories.txt_path(demo_dir, "nb").unlink()
    with pytest.raises(stories.StoryError, match="cannot be read"):
        stories.check_record(demo_dir, "nb", "v1")


def test_renumbering_sees_a_different_cut_or_model(tmp_path: Path) -> None:
    demo_dir, _ = _frozen(tmp_path)
    stories.renumber(demo_dir, "nb", "v1", FakeSplitter())

    class Whole(FakeSplitter):
        def split(self, text: str) -> list[str]:
            return [text]

    with pytest.raises(stories.StoryError, match="cuts the story differently"):
        stories.renumber(demo_dir, "nb", "v1", Whole())

    class OtherModel(FakeSplitter):
        sha256 = "e" * 64

    with pytest.raises(stories.StoryError, match="different Punkt model"):
        stories.renumber(demo_dir, "nb", "v1", OtherModel())
