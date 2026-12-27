# /// script
# requires-python = ">=3.13"
# dependencies = ["fonttools==4.60.1", "brotli==1.1.0"]
# ///
"""Make the site's font files (Phase 6 Part A IMPLEMENTATION doc, section 14.1).

    uv run web/fonts/make.py            the pages' three fonts
    uv run web/fonts/make.py previews   the link-preview images' two, in web/fonts/previews/

Downloads three font files from one commit of github.com/google/fonts, refuses any whose hash is not the
one below, keeps the characters the site needs, and writes web/src/site/fonts/. It stops if a font lacks a
character it is needed for: the serif sets the trials' words and the stories, the sans sets the
explanations. Atkinson's zero loses its slash on the way (open_zero). Run by hand, never in CI;
tests/test_site_fonts.py checks the results.
"""

import hashlib
import json
import sys
import urllib.request
from array import array
from io import BytesIO
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
from fontTools.varLib import instancer

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "web" / "src" / "site" / "fonts"
SOURCE = (
    "https://raw.githubusercontent.com/google/fonts/ba5b6e57f9ba58c967fbe54dafb5eaa12fcc77c9/ofl/"
)
FONTS = {
    "eb-garamond.woff2": (
        "ebgaramond/EBGaramond%5Bwght%5D.ttf",
        "ef9512f92f6d579e5dc75af59a5a4b1b8b47d2eda89e00b954d44520e5369027",
    ),
    "eb-garamond-italic.woff2": (
        "ebgaramond/EBGaramond-Italic%5Bwght%5D.ttf",
        "bba2c4499c93c9612b90b9825d32b07da52fce2fe57562a1eb6b833553f93c4e",
    ),
    "atkinson-hyperlegible-next.woff2": (
        "atkinsonhyperlegiblenext/AtkinsonHyperlegibleNext%5Bwght%5D.ttf",
        "5a455d1cfa099b601ab70751bb9673e8fe1854dc4500c80e1a220d0d75e31745",
    ),
}
# The program that draws the link-preview images reads neither a woff2 nor a font of many weights, so each
# weight it uses is a plain TTF. They are read at build time and never sent to a reader.
PREVIEWS = ROOT / "web" / "fonts" / "previews"
PREVIEW_FONTS = {
    "eb-garamond-500.ttf": ("eb-garamond.woff2", 500),
    "atkinson-hyperlegible-next-400.ttf": ("atkinson-hyperlegible-next.woff2", 400),
    "atkinson-hyperlegible-next-600.ttf": ("atkinson-hyperlegible-next.woff2", 600),
}
LICENSES = {
    "eb-garamond-OFL.txt": "ebgaramond/OFL.txt",
    "atkinson-hyperlegible-next-OFL.txt": "atkinsonhyperlegiblenext/OFL.txt",
}
# Atkinson has no micro sign. Six explanations use one ("50 per µL"); the reader's own sans font draws it.
KNOWN_MISSING = {"atkinson-hyperlegible-next.woff2": {"µ"}}
BASE = {*range(0x20, 0x7F), *range(0xA0, 0x100), *range(0x2010, 0x2027), 0x2032, 0x2033}


def shown_text() -> dict[str, str]:
    """Every word a family page can show from the records and stories, by the font that sets it."""
    serif: list[str] = []
    sans: list[str] = []
    for path in sorted((ROOT / "demo" / "records").glob("*.json")):
        record = json.loads(path.read_text())
        serif.append(record["title"])
        for line in record["lines"]:
            serif.append(line["text"])
            sans += [part for part in (line["explanation"] or {}).values() if part]
    for path in sorted((ROOT / "demo" / "stories").glob("*/story-v1.txt")):
        serif.append(path.read_text())
        sans.append(path.read_text())
    return {"eb": "".join(serif), "atkinson": "".join(sans)}


def open_zero(font: TTFont) -> None:
    """Take the slash out of Atkinson's zero (his, 2026-12-26: he likes the font and not the slash).

    The slash parts the zero's inside into two halves. They are replaced by one oval that touches the same
    four points (bottom, right, top, left) at every weight, with the curve of the zero's own outside.
    """
    glyph, name = font["glyf"]["zero"], "zero"
    ends = list(glyph.endPtsOfContours)
    if glyph.numberOfContours != 3 or ends[0] != 15:
        raise SystemExit("Atkinson's zero is not the slashed one this script knows")
    points = [tuple(point) for point in glyph.coordinates]
    outside, inside = points[:16], range(16, len(points))
    middle = (
        outside[0][0],
        outside[4][1],
    )  # below its center, and left of it: both extremes sit on the axes
    # How far along each axis the outside's points sit, as shares of its half width and half height, from the
    # bottom around to the left (the inside runs the other way from the outside).
    wide, tall = middle[0] - outside[4][0], middle[1] - outside[0][1]
    shares = [
        ((x - middle[0]) / wide, (y - middle[1]) / tall) for x, y in [outside[0], *outside[:0:-1]]
    ]
    bottom = min(inside, key=lambda i: (points[i][1], abs(points[i][0] - middle[0])))
    top = max(inside, key=lambda i: (points[i][1], -abs(points[i][0] - middle[0])))
    left = min(inside, key=lambda i: (points[i][0], abs(points[i][1] - middle[1])))
    right = max(inside, key=lambda i: (points[i][0], -abs(points[i][1] - middle[1])))

    def oval(at: list[tuple[float, float]]) -> list[tuple[int, int]]:
        """The 16 points, from the four extremes; the same sums give a weight's deltas."""
        x, y = at[bottom][0], at[left][1]
        return [
            (
                round(x + share_x * ((at[right][0] - x) if share_x > 0 else (x - at[left][0]))),
                round(y + share_y * ((at[top][1] - y) if share_y > 0 else (y - at[bottom][1]))),
            )
            for share_x, share_y in shares
        ]

    on_curve = [1 if index % 4 == 0 else 0 for index in range(16)]
    if [flag & 1 for flag in glyph.flags[:16]] != on_curve:
        raise SystemExit("the zero's outside is not drawn as this script expects")
    for variation in font["gvar"].variations[name]:
        deltas = variation.coordinates
        if any(delta is None for delta in deltas):
            raise SystemExit("the zero's weights leave points out; this script needs them all")
        variation.coordinates = [*deltas[:16], *oval(deltas), *deltas[len(points) :]]
    glyph.coordinates = GlyphCoordinates([*outside, *oval(points)])
    glyph.flags = array("B", on_curve * 2)
    glyph.endPtsOfContours = [15, 31]
    glyph.numberOfContours = 2
    glyph.removeHinting()
    glyph.recalcBounds(font["glyf"])


def pinned(name: str) -> TTFont:
    """One of FONTS, downloaded and held to its hash, with Atkinson's zero already open."""
    path, sha256 = FONTS[name]
    data = download(path)
    if hashlib.sha256(data).hexdigest() != sha256:
        raise SystemExit(f"{path} is not the file this script was written for")
    font = TTFont(BytesIO(data))
    if name.startswith("atkinson"):
        open_zero(font)
    return font


def previews() -> None:
    """The fonts of the link-preview images, one weight a file, each under its family's plain name."""
    titles = "".join(
        json.loads(path.read_text())["title"] for path in (ROOT / "demo" / "records").glob("*.json")
    )
    PREVIEWS.mkdir(parents=True, exist_ok=True)
    for name, (source, weight) in PREVIEW_FONTS.items():
        font = instancer.instantiateVariableFont(pinned(source), {"wght": weight})
        needed = BASE | {ord(c) for c in titles}
        if name.startswith("eb") and (
            missing := {ord(c) for c in titles} - set(font.getBestCmap())
        ):
            raise SystemExit(f"{name} lacks {sorted(map(chr, missing))}")
        family = "EB Garamond" if name.startswith("eb") else "Atkinson Hyperlegible Next"
        for record in list(font["name"].names):
            if record.nameID in (16, 17, 21, 22, 25):
                font["name"].removeNames(nameID=record.nameID)
        font["name"].setName(family, 1, 3, 1, 0x409)
        font["OS/2"].usWeightClass = weight
        options = subset.Options()
        options.layout_features = ["kern", "liga", "lnum", "pnum", "ccmp", "locl", "mark"]
        options.name_IDs = ["*"]
        cut = subset.Subsetter(options)
        cut.populate(unicodes=needed & set(font.getBestCmap()))
        cut.subset(font)
        font.save(PREVIEWS / name)
        print(f"previews/{name}: {(PREVIEWS / name).stat().st_size:,} bytes")


def download(path: str) -> bytes:
    with urllib.request.urlopen(SOURCE + path, timeout=60) as reply:
        data: bytes = reply.read()
    return data


def main() -> None:
    text = shown_text()
    OUT.mkdir(parents=True, exist_ok=True)
    for name in FONTS:
        needed = {ord(c) for c in text[name.split("-")[0]] if c not in "\n\r\t"}
        font = pinned(name)
        has = set(font.getBestCmap())
        missing = {chr(c) for c in needed - has} - KNOWN_MISSING.get(name, set())
        if missing:
            raise SystemExit(f"{name} lacks {sorted((c, f'U+{ord(c):04X}') for c in missing)}")
        options = subset.Options()
        options.flavor = "woff2"
        options.layout_features = [
            "kern",
            "liga",
            "lnum",
            "pnum",
            "tnum",
            "ccmp",
            "locl",
            "mark",
        ]
        cut = subset.Subsetter(options)
        cut.populate(unicodes=(BASE | needed) & has)
        cut.subset(font)
        subset.save_font(font, str(OUT / name), options)
        print(f"{name}: {(OUT / name).stat().st_size:,} bytes")
    for name, path in LICENSES.items():
        # The commit hooks trim trailing spaces, so the copy is written trimmed: the words are untouched.
        lines = download(path).decode().splitlines()
        (OUT / name).write_text("\n".join(line.rstrip() for line in lines).rstrip() + "\n")


if __name__ == "__main__":
    previews() if sys.argv[1:] == ["previews"] else main()
