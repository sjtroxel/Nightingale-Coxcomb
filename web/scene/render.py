# /// script
# requires-python = "==3.13.*"
# dependencies = ["bpy==5.3.1", "numpy==2.5.5", "pillow==13.0.0"]
# ///
"""Render the lit window's pictures and write the web copies the showcase uses.

    python web/scene/fetch.py                 once: the borrowed files, checked against assets.toml
    uv run web/scene/render.py                every picture (about 20 minutes on an RTX 4050)
    uv run web/scene/render.py --only wide-table --draft      small and quick, for looking at a change

`uv run` reads the packages above, so Blender is never a dependency of the project, and CI never runs this.
Blender needs the system library libSM (`sudo apt install libsm6`). Full-size renders stay in cache/, which
git ignores; the AVIF copies in web/src/window/ are committed.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import room
from page import draw_page
from PIL import Image

HERE = Path(__file__).parent
CACHE = HERE / "cache"
WEB = HERE.parent / "src" / "window"

# The moments the scroll blends between, night to morning, in hundredths.
MOMENTS = {"house": (0,), "page": (0, 100), "table": (0, 20, 40, 52, 62, 70, 78, 86, 93, 100)}
SIZES = {"wide": (1920, 1080), "tall": (1080, 1920)}
WEB_WIDTHS = {"wide": (1920, 1200), "tall": (1080, 720)}


def main() -> None:
    options = argparse.ArgumentParser()
    options.add_argument("--only", default="", help="names that start with this, such as tall-page")
    options.add_argument(
        "--draft", action="store_true", help="half size, in cache/draft, no web copies"
    )
    chosen = options.parse_args()
    page = CACHE / "page.png"
    draw_page(page)
    folder = CACHE / ("draft" if chosen.draft else "renders")
    for shape, (wide, high) in SIZES.items():
        for shot, moments in MOMENTS.items():
            for moment in moments:
                name = f"{shape}-{shot}-{moment:03d}"
                if not name.startswith(chosen.only):
                    continue
                size = (wide // 2, high // 2) if chosen.draft else (wide, high)
                room.build(shape, shot, moment / 100, page)
                room.render(
                    folder / f"{name}.png", shot, moment / 100, size, 64 if chosen.draft else 160
                )
                if not chosen.draft:
                    web_copies(folder / f"{name}.png", WEB_WIDTHS[shape])
                print(f"scene: {name}", flush=True)


def web_copies(path: Path, widths: tuple[int, ...]) -> None:
    WEB.mkdir(parents=True, exist_ok=True)
    picture = Image.open(path).convert("RGB")
    for width in widths:
        small = picture.resize(
            (width, picture.height * width // picture.width), Image.Resampling.LANCZOS
        )
        small.save(WEB / f"{path.stem}-{width}.avif", quality=62)


if __name__ == "__main__":
    main()
