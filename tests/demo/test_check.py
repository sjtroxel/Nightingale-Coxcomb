"""``demo check`` passes on a good tree and fails on each way it can be wrong; the command line."""

from __future__ import annotations

import datetime
import re
import shutil
from pathlib import Path

import pytest

from nightingale_coxcomb import fetch
from nightingale_coxcomb.demo import check, cli, selection, stories
from tests.demo.builders import (
    ROOT,
    START,
    FakeClock,
    FakeSplitter,
    api_for,
    make_demo,
    real_settings,
    take_snapshot,
    write_story,
)

SETTINGS = real_settings()


def failures(demo_dir: Path) -> list[str]:
    return [line.text for line in check.run(demo_dir) if not line.ok]


def built(tmp_path: Path) -> Path:
    """A demo with a snapshot, its selection and one frozen story."""
    demo_dir = make_demo(tmp_path)
    take_snapshot(demo_dir / "snapshot", SETTINGS)
    selection.write(SETTINGS, demo_dir)
    stories.freeze(demo_dir, "nb", FakeSplitter())
    return demo_dir


def test_stories_alone_pass_and_say_what_is_not_there_yet(tmp_path: Path) -> None:
    lines = check.run(make_demo(tmp_path))
    assert all(line.ok for line in lines)
    said = [line.text for line in lines]
    assert "snapshot: none yet, nothing to verify" in said
    assert "story nb v1: word check clean, not frozen yet" in said


def test_a_whole_demo_passes(tmp_path: Path) -> None:
    lines = check.run(built(tmp_path))
    assert all(line.ok for line in lines), lines
    said = "\n".join(line.text for line in lines)
    assert "snapshot 2026-12-22: verified, 4 studies" in said
    assert "selection/nb.json: equals the rebuild" in said
    assert "story nb v1: word check clean, frozen record equals its text" in said


def test_the_repository_passes() -> None:
    assert failures(ROOT / "demo") == []


def _writable(path: Path) -> Path:
    path.chmod(0o644)
    return path


@pytest.mark.parametrize(
    ("break_it", "says"),
    [
        (lambda d: (d / "selection" / "nb.json").write_bytes(b"{}\n"), "nb.json: differs"),
        (lambda d: (d / "selection" / "nb.json").unlink(), "nb.json: missing"),
        (lambda d: (d / "selection" / "zz.json").write_bytes(b"{}"), "zz.json is not a story"),
        (lambda d: _writable(d / "snapshot" / "2026-12-22" / "nb-1.json").write_bytes(b"{}"),
         "does not match"),
        (lambda d: (d / "snapshot" / "2026-12-23").mkdir(), "2026-12-23: .*incomplete"),
        (lambda d: (d / "snapshot" / "stray").write_bytes(b""), "stray is not a dated folder"),
        (lambda d: shutil.rmtree(d / "snapshot"), "there is no verified snapshot"),
        (lambda d: (d / "snapshot" / "2026-12-22" / "SHA256SUMS").unlink(), "incomplete"),
        (lambda d: write_story(d, "nb", "Pip likes drawing."), "nb v1: .*`sha256`"),
        (lambda d: write_story(d, "all", "We hope."), 'all v1: .*never word "hope"'),
        (lambda d: write_story(d, "all", raw=b"Two\nlines.\n"), "all v1: .*more than one line"),
        (lambda d: (d / "stories" / "all" / "story-v2.txt").write_bytes(b"A cure.\n"),
         'all v2: .*never word "cure"'),
        (lambda d: (d / "stories" / "all" / "story-v1.txt").unlink(), "all: story-v1.txt is missing"),
        (lambda d: shutil.rmtree(d / "stories" / "osteo"), "osteo: story-v1.txt is missing"),
        (lambda d: (d / "stories" / "nb" / "story-v1.txt").unlink(), "story-v1.txt is missing"),
        (lambda d: (d / "stories" / "zz").mkdir(), "stories/zz: not a story"),
        (lambda d: (d / "settings.toml").write_text("x = 1\n"), "settings: "),
        (lambda d: (d / "settings.toml").unlink(), "settings: cannot read"),
    ],
)  # fmt: skip
def test_each_failure(tmp_path: Path, break_it: object, says: str) -> None:
    demo_dir = built(tmp_path)
    break_it(demo_dir)  # type: ignore[operator]
    found = "\n".join(failures(demo_dir))
    assert re.search(says, found), found


def test_an_older_snapshot_is_verified_too(tmp_path: Path) -> None:
    demo_dir = built(tmp_path)
    older = datetime.datetime(2026, 12, 1, tzinfo=datetime.UTC)
    folder = take_snapshot(demo_dir / "snapshot", SETTINGS, when=older)
    assert failures(demo_dir) == []
    _writable(folder / "nb-1.json").write_bytes(b"{}")
    assert [
        text for text in failures(demo_dir) if "2026-12-01" in text and "does not match" in text
    ]


def test_the_story_check(tmp_path: Path) -> None:
    demo_dir = make_demo(tmp_path)

    def never() -> stories.Splitter:
        raise AssertionError("Punkt is not loaded when nothing is frozen")

    assert [line.text for line in check.run_stories(demo_dir, never)] == ["no story is frozen yet"]
    stories.freeze(demo_dir, "nb", FakeSplitter())
    stories.freeze(demo_dir, "all", FakeSplitter())
    assert [line.ok for line in check.run_stories(demo_dir, FakeSplitter)] == [True, True]

    class Whole(FakeSplitter):
        def split(self, text: str) -> list[str]:
            return [text]

    assert [line.ok for line in check.run_stories(demo_dir, Whole)] == [False, False]


# --- the command -------------------------------------------------------------


def test_the_commands_end_to_end(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    demo_dir = make_demo(tmp_path)
    clock = FakeClock()

    def run(*argv: str) -> tuple[int, str, str]:
        code = cli.main(
            list(argv),
            demo_dir=demo_dir,
            opener=api_for(SETTINGS, clock),
            sleep=clock.sleep,
            clock=clock.clock,
            now=lambda: START,
            splitter_loader=FakeSplitter,
        )
        out = capsys.readouterr()
        return code, out.out, out.err

    code, out, _ = run("story-number", "nb")
    assert code == 0 and out.startswith("0. Pip is five and we live in the Midwest.\n1. Pip likes")
    assert not stories.record_path(demo_dir, "nb").exists()
    code, out, _ = run("story-freeze", "nb")
    assert code == 0 and "(3 sentences)" in out
    code, _, err = run("story-freeze", "nb")
    assert code == 1 and err.startswith("demo story-freeze REFUSED: ")
    code, out, _ = run("snapshot")
    assert code == 0 and "all 1, medullo 1, nb 1, osteo 1" in out and "2026-12-21T10:00:05" in out
    code, _, err = run("snapshot")
    assert code == 1 and "never fetched again" in err and "Traceback" not in err
    code, out, _ = run("select")
    assert code == 0 and "nb 1 of 1" in out
    code, out, err = run("check")
    assert code == 0 and err == "" and "demo-check: ok: selection/nb.json" in out
    code, out, _ = run("story-check")
    assert code == 0 and "story-check: ok: story nb v1" in out
    (demo_dir / "selection" / "nb.json").write_bytes(b"{}\n")
    code, _, err = run("check")
    assert code == 1 and "demo-check FAILED: selection/nb.json" in err


@pytest.mark.parametrize("story_id", ["zz", "../nb", ""])
def test_an_id_that_is_not_a_story_is_refused(
    tmp_path: Path, story_id: str, capsys: pytest.CaptureFixture[str]
) -> None:
    demo_dir = make_demo(tmp_path)
    assert cli.main(["story-freeze", story_id], demo_dir=demo_dir) == 1
    assert "no story" in capsys.readouterr().err


def test_a_missing_punkt_is_a_refusal_not_a_traceback(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    def missing() -> stories.Splitter:
        raise fetch.CheckFailed("punkt is missing: run `make fetch`")

    code = cli.main(["story-number", "nb"], demo_dir=make_demo(tmp_path), splitter_loader=missing)
    assert code == 1 and "make fetch" in capsys.readouterr().err


def test_a_usage_error_exits_2() -> None:
    with pytest.raises(SystemExit) as stop:
        cli.main(["nonsense"])
    assert stop.value.code == 2
