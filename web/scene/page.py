"""The printed page on the table: a real trial's own words, with a reader's pencil marks.

The words are lines 15 to 34 of NCT06172296's 44, from the project's record of it, as saved on 2026-12-21.
Only the layout is changed. They were picked because they are dense lab limits with nothing frightening in
them, and because the line with the question mark has a clear explanation in the same record. The pencil
marks are ours. Picking this trial is not a suggestion of it (the IMPLEMENTATION doc, section 3 item 8).
"""

from __future__ import annotations

import json
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).parent
FONTS = HERE / "cache" / "assets" / "fonts"
RECORD = HERE.parents[1] / "demo" / "records" / "NCT06172296.json"
FIRST, LAST = 14, 33  # places in the record's list, counted from 0
ASKED = 27  # the line with the question mark: "Total bilirubin ..."

WIDE, HIGH, MARGIN = 3400, 4400, 300
INK, PENCIL, PAPER = (16, 16, 20), (70, 74, 110), (246, 244, 239)


def the_line() -> tuple[str, str]:
    """The questioned line in the trial's words, and its explanation, both exactly as recorded."""
    line = json.loads(RECORD.read_text())["lines"][ASKED]
    if not line["shown"]:
        raise ValueError("the record does not show this line's explanation")
    return line["text"], line["explanation"]["means"]


def wrap(
    draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, room: int
) -> list[str]:
    lines = [""]
    for word in text.split():
        longer = f"{lines[-1]} {word}".strip()
        if draw.textlength(longer, font=font) > room:
            lines.append(word)
        else:
            lines[-1] = longer
    return lines


def draw_page(path: Path) -> None:
    record = json.loads(RECORD.read_text())
    shake = random.Random(4)
    image = Image.new("RGB", (WIDE, HIGH), PAPER)
    draw = ImageDraw.Draw(image)
    small = ImageFont.truetype(FONTS / "Arimo.ttf", 48)
    serif = ImageFont.truetype(FONTS / "Tinos-Regular.ttf", 70)
    top = f"{record['nct_id']}   ClinicalTrials.gov   Eligibility Criteria"
    draw.text((MARGIN, 240), top, font=small, fill=(90, 90, 95))
    draw.line((MARGIN, 320, WIDE - MARGIN, 320), fill=(150, 150, 150), width=4)

    y, placed = 392, {}
    for number in range(FIRST, LAST + 1):
        line = record["lines"][number]
        lead = line["kind"] == "lead_in"
        x = MARGIN + (0 if lead else 88)
        draw.text((x, y), "\u2013" if lead else "\u2022", font=serif, fill=INK)
        words = line["text"].replace("\n", " ").removeprefix("* ")
        for row, text in enumerate(wrap(draw, words, serif, WIDE - MARGIN - x - 68)):
            draw.text((x + 68, y), text, font=serif, fill=INK)
            placed[number, row] = (x + 68, y, draw.textlength(text, font=serif))
            y += 90
        y += 30
    if y > HIGH - 200:
        raise ValueError("the page is too long for the sheet")

    def underline(key: tuple[int, int], start: float, end: float) -> None:
        x, at, long = placed[key]
        points = [
            (
                x + long * (start + (end - start) * i / 40),
                at + 84 + 5 * math.sin(i / 6) + shake.uniform(-1.6, 1.6),
            )
            for i in range(41)
        ]
        draw.line(points, fill=PENCIL, width=8, joint="curve")

    underline((25, 0), 0.08, 0.60)
    underline((ASKED, 0), 0, 1)
    x, at, size = 184, placed[ASKED, 0][1] + 16, 116
    turn = [math.radians(170 - 9 * i) for i in range(27)]
    hook = [(x + size * 0.42 * math.cos(a), at - size * 0.42 * math.sin(a)) for a in turn]
    hook += [(x - size * 0.02, at + size * 0.55), (x - size * 0.03, at + size * 0.8)]
    draw.line(hook, fill=PENCIL, width=10, joint="curve")
    dot = (x - size * 0.09, at + size * 1.05, x + size * 0.06, at + size * 1.2)
    draw.ellipse(dot, fill=PENCIL)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)
