"""The site's own font files (Phase 6 Part A, step 1): small enough, licensed, and made from pinned sources.

The files are made by `web/fonts/make.py`, by hand and never in CI. What is checked here needs no network.
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FONTS = ROOT / "web" / "src" / "site" / "fonts"
MAKER = ROOT / "web" / "fonts" / "make.py"
BUDGET = 120 * 1024  # Part A doc §10 item 8: fonts at most 120 KB a page


def test_every_font_is_one_the_script_makes_and_is_a_woff2() -> None:
    made = set(re.findall(r'^    "([a-z-]+\.woff2)": \($', MAKER.read_text(), re.MULTILINE))
    assert made == {path.name for path in FONTS.glob("*.woff2")}
    assert len(made) == 3
    for name in made:
        assert (FONTS / name).read_bytes()[:4] == b"wOF2"


def test_all_the_fonts_together_fit_the_page_budget() -> None:
    assert sum(path.stat().st_size for path in FONTS.glob("*.woff2")) <= BUDGET


def test_each_font_family_travels_with_its_license() -> None:
    for family in ("eb-garamond", "atkinson-hyperlegible-next"):
        text = (FONTS / f"{family}-OFL.txt").read_text()
        assert text.startswith("Copyright")
        assert "SIL Open Font License, Version 1.1" in text


def test_the_preview_images_fonts_are_the_ones_the_script_makes() -> None:
    """Plain TTFs, read when the site is built and never sent to a reader (Part A doc §9)."""
    made = set(re.findall(r'^    "([a-z0-9-]+\.ttf)": \(', MAKER.read_text(), re.MULTILINE))
    files = {path.name: path.read_bytes() for path in (ROOT / "web/fonts/previews").iterdir()}
    assert made == set(files)
    assert len(made) == 3
    assert all(data[:4] == b"\x00\x01\x00\x00" for data in files.values())


def test_the_sources_are_pinned_to_one_commit_and_a_hash_each() -> None:
    text = MAKER.read_text()
    addresses = re.findall(r"https?://[^\"\s]+", text)
    assert len(addresses) == 1
    assert re.fullmatch(
        r"https://raw\.githubusercontent\.com/google/fonts/[0-9a-f]{40}/ofl/", addresses[0]
    )
    assert len(re.findall(r'"[0-9a-f]{64}"', text)) == 3


def test_atkinson_is_the_file_whose_zero_has_no_slash() -> None:
    """His, 2026-12-26. No font library runs here, so the file is held by its hash. Remaking the fonts changes
    it (a font carries the time it was made); look at a zero before changing this line."""
    found = hashlib.sha256((FONTS / "atkinson-hyperlegible-next.woff2").read_bytes()).hexdigest()
    assert found == "894e12d338b2d2299305a55e102f5c7cf8985ed2b7cf3ee3af3b05bc932d2556"
    assert MAKER.read_text().count("open_zero(font)") == 1
