"""The showcase's pictures and the files they are made from (Phase 6 Part C, step 1).

The scene is rendered on his laptop and never in CI: Blender is not a dependency of the project. What is
checked here needs neither: every borrowed file is pinned, every picture the page will ask for is committed,
and no one screen downloads more than the page's budget.
"""

from __future__ import annotations

import json
import re
import tomllib
from pathlib import Path, PurePosixPath
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SCENE = ROOT / "web" / "scene"
PICTURES = ROOT / "web" / "src" / "window"
BUDGET = 1_000_000  # Part C doc §6: at most 1 MB before anyone plays the film

MOMENTS = {"house": (0,), "page": (0, 100), "table": (0, 20, 40, 52, 62, 70, 78, 86, 93, 100)}
WIDTHS = {"wide": (1920, 1200), "tall": (1080, 720)}
PINNED_HOSTS = (
    "https://dl.polyhaven.org/",
    "https://raw.githubusercontent.com/google/fonts/ba5b6e57f9ba58c967fbe54dafb5eaa12fcc77c9/",
)


def borrowed() -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = tomllib.loads((SCENE / "assets.toml").read_text())["file"]
    return entries


def expected(shape: str, width: int) -> set[str]:
    return {
        f"{shape}-{shot}-{moment:03d}-{width}.avif"
        for shot, moments in MOMENTS.items()
        for moment in moments
    }


def test_every_borrowed_file_is_pinned() -> None:
    entries = borrowed()
    assert entries
    for entry in entries:
        assert entry["url"].startswith(PINNED_HOSTS), entry["url"]
        assert re.fullmatch(r"[0-9a-f]{64}", entry["sha256"]), entry["path"]
        assert entry["bytes"] > 0
        path = PurePosixPath(entry["path"])
        assert not path.is_absolute()
        assert ".." not in path.parts
    paths = [entry["path"] for entry in entries]
    assert len(paths) == len(set(paths))


def test_every_picture_is_there_and_nothing_else() -> None:
    wanted = {
        name for shape, widths in WIDTHS.items() for w in widths for name in expected(shape, w)
    }
    assert {path.name for path in PICTURES.iterdir()} == wanted


def test_no_screen_downloads_more_than_the_budget() -> None:
    for shape, widths in WIDTHS.items():
        for width in widths:
            weight = sum((PICTURES / name).stat().st_size for name in expected(shape, width))
            assert weight < BUDGET, f"{shape} at {width}: {weight} bytes"


def test_the_questioned_line_is_the_one_the_plan_names() -> None:
    """The page and the film read these two lines from the record; the plan quotes them (Part C doc §4)."""
    line = json.loads((ROOT / "demo" / "records" / "NCT06172296.json").read_text())["lines"][27]
    plan = (ROOT / "docs" / "phases" / "phase-6-site-part-c-IMPLEMENTATION.md").read_text()
    assert line["shown"]
    assert line["text"] in plan
    assert line["explanation"]["means"] in plan
    assert "ASKED = 27 " in (SCENE / "page.py").read_text()
