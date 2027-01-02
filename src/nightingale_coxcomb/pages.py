"""``python -m nightingale_coxcomb.pages check [folder]``: the words of every built page, as read.

Phase 6 Part A IMPLEMENTATION doc §10, checks 4 and 5, over ``web/dist/``. ``wording.py`` checks the site's
words one sentence at a time, before they meet; this reads the finished pages, where they stand beside the
model's explanations and in their real order.

**Whose words.** Text inside ``blockquote``, ``q`` or an element marked ``data-quoted`` (a trial's title and
headings, the names of hospitals) is somebody else's and is skipped. Everything else is the site speaking: its
own sentences, the explanations, the made-up stories, and what only a screen reader or a shared link carries
(``title``, the description, ``aria-label``).

**Check 4:** no word of ``planning/06`` §4.1's never column, and "trial" at its first mention on the page is
"clinical trial". The title and description are read apart from the body: a shared link shows them alone.

**Check 5:** no tally. A block of the page's own words never holds a whole label and a number, nor a count of
rules and a label's shorter name, and a number never stands alone right beside a label. "12 rules may stand in
the way" would rank a trial for a child, and the page must not (``planning/06`` §7). An explanation may say
"the story doesn't say if that was 4 weeks ago", which counts nothing.

**One page's exceptions** (*added 2027-01-01,* Phase 6 Part B IMPLEMENTATION doc §3 item 6). The two methods
pages need three things that no family page may have: "arm", which the first defines; "excluded", the plain
word for a judgment left out of the count; and, on the second, a label's name beside how often it was right.
``EXCEPTIONS`` names each page, what it may say and why. Every other page is refused all three, and an
exception that its page does not use fails too, so the list cannot outlive its reason.

A message names the page, the term and which block it is in by count, never the words: a build log holds none.
Standard library only, like ``wording.py``. Exit codes: 0 clean; 1 a fault, or nothing to
read; 2 a usage error."""

from __future__ import annotations

import argparse
import re
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from types import MappingProxyType

from nightingale_coxcomb import wording

DIST = Path("web/dist")
QUOTING = ("blockquote", "q")
UNREAD = ("script", "style", "svg")
VOID = ("area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "wbr")
# Elements that run on inside a sentence; any other one starts a new block of words.
INLINE = (
    "a",
    "b",
    "button",
    "code",
    "em",
    "i",
    "mark",
    "q",
    "small",
    "span",
    "strong",
    "sub",
    "sup",
)
DESCRIPTIONS = ("description", "og:title", "og:description", "og:image:alt")

# The four labels, whole (``planning/06`` §4.2), and the shorter ways a count could name them.
LABELS = (
    "doesn't seem to stand in the way",
    "may stand in the way",
    "the story doesn't say. ask the care team",
    "doesn't seem to apply to this story",
)
_NAMED = (
    r"(?:stand(?:s|ing)? in the way|seem(?:s)? to (?:stand|apply)|stor(?:y|ies) do(?:es)?n't say)"
)
_NUMBER_WORDS = "one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|dozen|dozens|twenty|thirty|forty|fifty"
_NUMBER = re.compile(rf"\d|\b(?:{_NUMBER_WORDS}|most|half)\b", re.IGNORECASE)
# "12 rules may stand in the way", "most of them don't seem to apply": a count, a few words, then a label.
_COUNTED = re.compile(
    rf"(?:\b\d+|\b(?:{_NUMBER_WORDS}|most|half))\s+(?:of\s+)?(?:the\s+)?(?:rules?|lines?|cards?|them|these)\b"
    rf"(?:\s+\S+){{0,4}}?\s+{_NAMED}"
)
_LONE_NUMBER = re.compile(r"\W*\d+\W*(?:of\W*\d+\W*)?")


TALLY = "a number beside a label's name"
# A page of ``dist/``, by its file, and what it alone may say, each with the reason.
EXCEPTIONS: dict[str, dict[str, str]] = {
    "methods/index.html": {
        "arm": "the page says what the project's files mean by it, and uses it nowhere else",
        "excluded": "the name of two of NIH's answers, where the script of the commonest ones is given",
    },
    "methods/site/index.html": {
        TALLY: "how often the physicians agreed with one of the four labels, in the test and not beside a trial",
    },
}


@dataclass
class Words:
    """One page's blocks of words, each with whether they are the site's own."""

    head: list[str] = field(default_factory=list)
    body: list[tuple[str, bool]] = field(default_factory=list)


class _Reader(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.words = Words()
        self._open: list[tuple[str, bool]] = []  # each open element, and whether it quotes
        self._text = ""
        self._title = False

    @property
    def _quoted(self) -> bool:
        return any(quotes for _, quotes in self._open)

    def _end_block(self) -> None:
        text = " ".join(self._text.split())
        if text:
            self.words.body.append((text, not self._quoted))
        self._text = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        named = {name: value or "" for name, value in attrs}
        quotes = tag in QUOTING or "data-quoted" in named
        if tag == "meta" and (named.get("name") or named.get("property")) in DESCRIPTIONS:
            self.words.head.append(named.get("content", ""))
        if quotes or tag not in INLINE:
            self._end_block()
        if label := named.get("aria-label"):
            self.words.body.append((label, not (quotes or self._quoted)))
        if tag == "title":
            self._title = True
        if tag not in VOID:
            self._open.append((tag, quotes))

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag: str) -> None:
        if tag in VOID or tag not in [name for name, _ in self._open]:
            return
        while self._open:
            name, quotes = self._open[-1]
            if quotes or name not in INLINE:
                self._end_block()
            self._open.pop()
            if name == tag:
                break
        if tag == "title":
            self._title = False

    def handle_data(self, data: str) -> None:
        if any(name in UNREAD for name, _ in self._open):
            return
        if self._title:
            self.words.head.append(data)
        else:
            self._text += data


def read_page(html: str) -> Words:
    """The words of one page, in reading order."""
    reader = _Reader()
    reader.feed(html)
    reader.close()
    reader._end_block()
    return reader.words


def _straight(text: str) -> str:
    return text.replace(chr(0x2019), "'").casefold()


def tallies(blocks: Sequence[tuple[str, bool]]) -> list[int]:
    """Check 5: the blocks, by count from 1, where a label's name meets a number."""
    own = [(index, _straight(text)) for index, (text, mine) in enumerate(blocks, start=1) if mine]
    found = []
    for place, (index, text) in enumerate(own):
        if _COUNTED.search(text):
            found.append(index)
        if not any(label in text for label in LABELS):
            continue
        rest = text
        for label in LABELS:
            rest = rest.replace(label, " ")
        beside = [own[i][1] for i in (place - 1, place + 1) if 0 <= i < len(own)]
        if _NUMBER.search(rest) or any(_LONE_NUMBER.fullmatch(other) for other in beside):
            found.append(index)
    return sorted(set(found))


def check_page(html: str, name: str) -> list[str]:
    """What is wrong with one page's words, as messages that never carry them."""
    return check_words(read_page(html), name)


def check_words(
    words: Words, name: str, allowed: Mapping[str, str] = MappingProxyType({})
) -> list[str]:
    """``allowed`` is what this one page may say, with the reasons."""
    allow = tuple(wording.Allow(term, reason) for term, reason in allowed.items() if term != TALLY)
    head = [
        wording.Entry(text, "own", f"{name}, title or description {i}")
        for i, text in enumerate(words.head, start=1)
    ]
    body = [
        wording.Entry(text, "own" if mine else "quoted", f"{name}, block {i}", allow)
        for i, (text, mine) in enumerate(words.body, start=1)
    ]
    reports = (wording.check(head), wording.check(body))
    faults = [violation.message() for report in reports for violation in report.violations]
    used = {one.term for report in reports for one in report.allowances if one.used}
    counted = tallies(words.body)
    if TALLY in allowed and counted:
        used.add(TALLY)
    else:
        faults += [f"{name}, block {i}: {TALLY}" for i in counted]
    faults += [
        f'{name} no longer needs its exception for "{term}"' for term in allowed.keys() - used
    ]
    return faults


def run_check(folder: Path) -> int:
    pages = sorted(folder.rglob("*.html"))
    if not pages:
        print(f"pages-check FAILED: no page under {folder}; build the site first", file=sys.stderr)
        return wording.EXIT_FAILED
    faults: list[str] = []
    own = quoted = 0
    for page in pages:
        words = read_page(page.read_text(encoding="utf-8"))
        file = page.relative_to(folder).as_posix()
        faults += check_words(words, file, EXCEPTIONS.get(file, {}))
        own += sum(mine for _, mine in words.body)
        quoted += sum(not mine for _, mine in words.body)
    print(f"pages-check: {len(pages)} pages, {own} blocks of the site's own words, {quoted} quoted")
    for fault in faults:
        print(f"pages-check FAILED: {fault}", file=sys.stderr)
    if faults:
        return wording.EXIT_FAILED
    print("pages-check: no never word, and no number beside a label's name")
    return wording.EXIT_OK


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m nightingale_coxcomb.pages",
        description="Check the words of every built page.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    command = commands.add_parser("check", help="check every page of a built site")
    command.add_argument("folder", nargs="?", type=Path, default=DIST)
    return run_check(parser.parse_args(argv).folder)


if __name__ == "__main__":
    sys.exit(main())
