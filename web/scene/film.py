# /// script
# requires-python = "==3.13.*"
# dependencies = ["numpy==2.5.5", "pillow==13.0.0"]
# ///
"""Cut the lit window's pictures into a silent film: wide for the site, tall for a feed.

    uv run web/scene/film.py                        both shapes, into cache/film/
    uv run web/scene/film.py --shape tall --still 11 23      single moments, in seconds, to look at

It reads the full-size renders, so run render.py first. The two quoted lines come from the project's record.
Every other word here is a placeholder until his replace them. This is the first cut (scenes 1 to 3); the
closing card with what was found comes with Part C's second layer. Needs ffmpeg.
"""

from __future__ import annotations

import argparse
import functools
import itertools
import subprocess
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from page import the_line
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).parent
RENDERS, FILM = HERE / "cache" / "renders", HERE / "cache" / "film"
FONTS = HERE / "cache" / "assets" / "fonts"
RATE, LENGTH = 24, 30.0
SIZES = {"wide": (1920, 1080), "tall": (1080, 1350)}
MOMENTS = (0, 20, 40, 52, 62, 70, 78, 86, 93, 100)

# Each shot: start, end, picture, the enlargement it moves between, and the point it moves toward (0 to 1).
SHOTS = (
    (0.0, 5.4, "house", (0, 0), (1.00, 1.09), (0.66, 0.62)),
    (4.4, 9.0, "table", (0, 0), (1.00, 1.045), (0.42, 0.80)),
    (8.0, 13.6, "page", (0, 0), (1.00, 1.06), (0.35, 0.60)),
    (12.6, 20.8, "table", (0, 100), (1.00, 1.07), (0.42, 0.75)),
    (19.8, 25.6, "page", (100, 100), (1.06, 1.00), (0.35, 0.60)),
    (24.6, 30.0, "table", (100, 100), (1.07, 1.00), (0.42, 0.75)),
)
RULE, PLAIN = the_line()
# Each line of words: start, end, label, text, size on the wide film.
WORDS = (
    (1.0, 4.4, "", "It's late.", 70),
    (5.5, 8.2, "", "Someone is still up, reading.", 64),
    (9.2, 13.0, "The trial's words", RULE, 60),
    (21.0, 25.0, "In plain words", PLAIN, 54),
    (26.0, 30.5, "", "Nightingale Coxcomb", 86),
)


def ease(u: float) -> float:
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


@functools.lru_cache(maxsize=6)
def light(name: str) -> np.ndarray:
    """A render as amounts of light, so that blending two of them looks like light changing."""
    return (np.asarray(Image.open(RENDERS / f"{name}.png").convert("RGB"), np.float32) / 255) ** 2.2


def moment(shape: str, shot: str, at: float) -> np.ndarray:
    for a, b in itertools.pairwise(MOMENTS):
        if shot == "table" and a < at < b:
            share = (at - a) / (b - a)
            first, second = light(f"{shape}-{shot}-{a:03d}"), light(f"{shape}-{shot}-{b:03d}")
            return first * (1 - share) + second * share
    return light(f"{shape}-{shot}-{round(at):03d}")


def move(
    picture: np.ndarray, size: tuple[int, int], zoom: float, toward: tuple[float, float]
) -> np.ndarray:
    """Crop to the film's shape and enlarge slowly, by parts of a pixel so nothing jitters."""
    high, wide = picture.shape[:2]
    scale = wide / size[0] / zoom
    left, top = toward[0] * (wide - size[0] * scale), toward[1] * (high - size[1] * scale)
    image = Image.fromarray((np.clip(picture, 0, 1) ** (1 / 2.2) * 255 + 0.5).astype(np.uint8))
    way = (scale, 0, left, 0, scale, top)
    moved = image.transform(size, Image.Transform.AFFINE, way, Image.Resampling.BICUBIC)
    return (np.asarray(moved, np.float32) / 255) ** 2.2


def write(frame: np.ndarray, size: tuple[int, int], at: float) -> np.ndarray:
    wide, high = size
    margin = round(wide * 0.064)
    for start, end, label, words, points in WORDS:
        shown = ease((at - start) / 0.9) * (1 - ease((at - end) / 0.7))
        if shown <= 0:
            continue
        points = points if wide > high else round(points * 0.84)
        font = ImageFont.truetype(FONTS / "EBGaramond.ttf", points)
        slant = ImageFont.truetype(FONTS / "EBGaramond-Italic.ttf", round(points * 0.62))
        layer = Image.new("L", size, 0)
        draw = ImageDraw.Draw(layer)
        room = min(wide - 2 * margin, points * 25)
        lines = [""]
        for word in words.split():
            longer = f"{lines[-1]} {word}".strip()
            if draw.textlength(longer, font=font) > room:
                lines.append(word)
            else:
                lines[-1] = longer
        step = round(points * 1.22)
        top = high - round(high * 0.09) - step * len(lines)
        # "lnum" asks for upright figures: the font's own "1" looks like a capital I, in a medical number.
        if label:
            draw.text((margin, top - round(points * 0.95)), label, font=slant, fill=225)
        for row, line in enumerate(lines):
            draw.text((margin, top + row * step), line, font=font, fill=255, features=["lnum"])
        fade_from = top - high * 0.21
        dark = np.clip((np.arange(high, dtype=np.float32) - fade_from) / (high - fade_from), 0, 1)
        frame = frame * (1 - shown * 0.80 * dark[:, None, None] ** 0.8)
        ink = np.asarray(layer, np.float32)[:, :, None] / 255 * shown
        frame = frame * (1 - ink) + np.array([250, 244, 232], np.float32) * ink
    return frame


def draw_frame(shape: str, at: float) -> np.ndarray:
    size = SIZES[shape]
    result = None
    for start, end, shot, (dark, bright), (near, far), toward in SHOTS:
        if not start <= at < end + 1e-6:
            continue
        done = (at - start) / (end - start)
        picture = moment(shape, shot, dark + (bright - dark) * ease((done - 0.10) / 0.80))
        moved = move(picture, size, near + (far - near) * done, toward)
        result = moved if result is None else result + (moved - result) * ease(at - start)
    if result is None:
        raise ValueError(f"no shot covers {at} seconds")
    frame = write(result ** (1 / 2.2) * 255 * ease(at / 1.4), size, at)
    grain = np.random.default_rng(int(at * 1000)).normal(0, 1.5, (size[1], size[0], 1))
    return np.clip(frame + grain, 0, 255).astype(np.uint8)


def job(work: tuple[str, float]) -> bytes:
    return draw_frame(*work).tobytes()


def cut(shape: str) -> None:
    wide, high = SIZES[shape]
    path = FILM / f"lit-window-{shape}.mp4"
    command = f"ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s {wide}x{high} -r {RATE} -i - -c:v libx264"
    command += " -crf 20 -preset medium -pix_fmt yuv420p -movflags +faststart"
    encoder = subprocess.Popen([*command.split(), str(path)], stdin=subprocess.PIPE)
    assert encoder.stdin is not None
    work = [(shape, number / RATE) for number in range(int(LENGTH * RATE))]
    with Pool(6) as pool:
        for frame in pool.imap(job, work, chunksize=6):
            encoder.stdin.write(frame)
    encoder.stdin.close()
    if encoder.wait():
        raise SystemExit("ffmpeg failed")
    print(f"scene: {path.name}, {path.stat().st_size / 1e6:.1f} MB")


def main() -> None:
    options = argparse.ArgumentParser()
    options.add_argument("--shape", choices=list(SIZES), help="one shape only")
    options.add_argument(
        "--still", type=float, nargs="+", help="save these moments instead of the film"
    )
    chosen = options.parse_args()
    FILM.mkdir(parents=True, exist_ok=True)
    for shape in [chosen.shape] if chosen.shape else list(SIZES):
        if chosen.still:
            for at in chosen.still:
                Image.fromarray(draw_frame(shape, at)).save(FILM / f"{shape}-{at:05.1f}.png")
        else:
            cut(shape)


if __name__ == "__main__":
    main()
