# /// script
# requires-python = ">=3.13"
# dependencies = ["fonttools==4.60.1", "brotli==1.1.0"]
# ///
"""Make the site's font files (Phase 6 Part A IMPLEMENTATION doc, section 14.1).

    uv run web/fonts/make.py

Downloads three font files from one commit of github.com/google/fonts, refuses any whose hash is not the
one below, keeps the characters the site needs, and writes web/src/site/fonts/. It stops if a font lacks a
character it is needed for: the serif sets the trials' words and the stories, the sans sets the
explanations. Run by hand, never in CI; tests/test_site_fonts.py checks the results.
"""

import hashlib
import json
import tempfile
import urllib.request
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont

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


def download(path: str) -> bytes:
    with urllib.request.urlopen(SOURCE + path, timeout=60) as reply:
        data: bytes = reply.read()
    return data


def main() -> None:
    text = shown_text()
    OUT.mkdir(parents=True, exist_ok=True)
    for name, (path, sha256) in FONTS.items():
        needed = {ord(c) for c in text[name.split("-")[0]] if c not in "\n\r\t"}
        data = download(path)
        if hashlib.sha256(data).hexdigest() != sha256:
            raise SystemExit(f"{path} is not the file this script was written for")
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "font.ttf"
            source.write_bytes(data)
            font = TTFont(source)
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
    main()
