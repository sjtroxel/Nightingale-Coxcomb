"""Cut one ``eligibilityCriteria`` block into its units (Part A IMPLEMENTATION doc §11).

Every non-whitespace character of the block is in exactly one unit, in the block's order, so nothing a trial
says is lost. A unit is always a slice of the record. The splitter never guesses which list a rule is on: a
rule with no section heading above it has ``section = None`` and is logged as ``unplaced_rule``. So is a
rule under a line that opens a list and names the **other** list without being a heading we can read: what
follows it may be on either, and a rule on the wrong list means its opposite.

**This file is hashed by ``demo/splitter/lock-v1.json``.** After the lock, a change here is a new version.

Standard library only (``tests/test_architecture.py``). No model, no network, no file.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass, field

SPLITTER_VERSION = "v1"

SECTION_HEADING = "section_heading"
HEADING = "heading"
LEAD_IN = "lead_in"
RULE = "rule"

UNPLACED_RULE = "unplaced_rule"
GLUED_HEADING = "glued_heading"
EMPTY_SECTION = "empty_section"

INCLUSION = "inclusion"
EXCLUSION = "exclusion"

# A heading line without a colon is at most this long; one ending in a colon that introduces a list, this.
HEADING_MAX = 100
COLON_HEADING_MAX = 200
SECTION_MAX = 200
SECTION_PREFIX_MAX = 60

# The levels headings stack at: a section heading's prefix encloses every plain heading, and a plain heading
# ending in a colon ("Adequate renal function:") sits inside one without ("Stratum 2").
_PREFIX_LEVEL = -1
_PLAIN_LEVEL = 0
_COLON_LEVEL = 1

_BULLET = r"(?:\*(?!\*)|-(?!-)|\+|\\-|[•◦▪‣·]|o(?=\s))"
_NUMBER = (
    r"(?:\d{1,3}(?:\.\d{1,3})+\.?|\(?(?:\d{1,3}|[a-zA-Z]|[ivxIVX]{2,5}|[A-Z]-?\d{1,3})\\?[.)])"
)
_MARKS = re.compile(rf"(?:(?:{_BULLET}|{_NUMBER})(?=\s)\s*)+")
_BULLETS = re.compile(rf"(?:{_BULLET}(?=\s)\s*)+")
_ESCAPE = re.compile(r"\\([!-/:-@\[-`{-~])")
_COMMENT = re.compile(r"<!--.*?-->")
_CONNECTIVE = re.compile(r"(?:and|or|and/or)[,;:]?", re.IGNORECASE)

_PHRASE = r"(?:non[\s-]+)?(?:inclusion|exclusion)\s+criteria"
_NAMED = r"\b(?P<non>non[\s-]+)?(?P<kind>inclusion|exclusion)[\s-]+criteri(?:as?|ons?)\b"
_ENDS = re.compile(rf"(?P<prefix>.*?){_NAMED}", re.IGNORECASE)
_SUFFIXED = re.compile(
    rf"(?P<prefix>[^.:]{{0,60}}?){_NAMED}"
    r"(?P<suffix>\s*(?:(?:for|of|part|cohort|arm|group|stratum|phase|tier|step)\b"
    r"|[-\u2013\u2014(,\[/]).*|\s+(?:are|include))",
    re.IGNORECASE,
)
_REVERSED = re.compile(
    r"(?:(?:key|main)\s+)?\bcriteria\s+(?:for|of)\s+(?P<non>non[\s-]+)?(?P<kind>inclusion|exclusion)\b",
    re.IGNORECASE,
)
_NAMED_ANYWHERE = re.compile(_NAMED, re.IGNORECASE)
# "Inclusion and Exclusion Criteria", "Inclusion/Exclusion Criteria": which list is not said.
_BOTH = re.compile(
    r"(?:in|ex)clusion(?:\s+criteria)?\s*(?:/|&|\band/or\b|\band\b|\bor\b)\s*(?:the\s+)?"
    r"(?:in|ex)clusion\s+criteri",
    re.IGNORECASE,
)
# "Patients will be excluded if:", "Ineligibility criteria:": the exclusion list in other words. Read only on
# a line at the margin that is not an item.
_EXCLUDING = re.compile(
    r"\b(?:exclusions?|excluded?|ineligib\w+|not\s+(?:be\s+)?eligible)\b", re.IGNORECASE
)
_BARE = re.compile(r"(?:(?:key|main)\s+)?(?P<kind>inclusion|exclusion)s?", re.IGNORECASE)
# "Inclusion Criteria: Completed therapy ..." on one line.
_INLINE = re.compile(
    rf"(?P<head>(?:\*\*\s*)?(?:[A-Za-z0-9]+\s+){{0,3}}?{_PHRASE}(?:\s*\*\*)?\s*:(?:\s*\*\*)?)"
    r"\s*(?P<rest>\S.*)",
    re.IGNORECASE,
)
# "... after a sentence. Exclusion Criteria: ..." inside a line.
_GLUED = re.compile(
    r"(?<=[.;!?])\s+(?P<head>(?:\*\*)?(?:(?:Key|Main|KEY|MAIN)\s+)?(?:Inclusion|Exclusion|INCLUSION|"
    r"EXCLUSION)\s+(?:Criteria|criteria|CRITERIA)(?:\*\*)?(?:\s*:(?:\*\*)?|\s*$))"
)
# A heading word stuck on the end of a rule, with no safe place to cut: logged for the read.
_STUCK = re.compile(
    r"(?:[a-z)\].;]\s+General|[.;!?]\s+(?:[A-Z][A-Za-z]+\s+){0,2}"
    r"(?:General|Criteria|Inclusion|Exclusion|Requirements)|[a-z)\]]\s+(?:Inclusion|Exclusion)\s+"
    r"Criteria)\s*:?$"
)
# A prefix with one of these is a sentence about criteria, not a heading that starts a list.
_SENTENCE_WORDS = frozenset(
    {
        *("who", "whom", "must", "not", "no"),
        *("meet", "meets", "met", "meeting", "fail", "fails", "failing"),
        *("satisfy", "satisfies", "fulfil", "fulfill", "fulfils", "fulfills"),
    }
)
# With one of these before it, "exclusion criteria" is part of a rule ("Absence of any exclusion criteria").
# Read as a heading, it would move every rule after it to the other list.
_LINK_WORDS = frozenset(
    {
        *("of", "any", "as", "per", "by", "in", "to", "from", "on", "than", "under", "see"),
        *("with", "without", "has", "have", "having", "at", "least", "one", "each", "every"),
    }
)
_VERBS = frozenset({"must", "should", "are", "is", "was", "were"})


@dataclass(frozen=True)
class Unit:
    kind: str
    position: int  # 1, 2, 3 ... in block order
    section: str | None
    headings: tuple[str, ...]
    lead_ins: tuple[int, ...]  # the positions of the lead-in units above, outermost first
    start: int
    end: int
    text_as_served: str
    text: str


@dataclass(frozen=True)
class Failure:
    kind: str
    position: int  # the unit it is about


@dataclass(frozen=True)
class Split:
    units: tuple[Unit, ...]
    failures: tuple[Failure, ...]


@dataclass
class _Piece:
    """A unit before its kind and place are known."""

    start: int
    end: int
    indent: int
    marked: bool
    body: str  # without marks, escapes and bold marks: what the classification reads
    section: str | None = None
    is_section: bool = False
    is_heading: bool = False
    introduces: bool = False  # a colon line over one plain paragraph: its lead-in
    prefix: str | None = None  # the heading a section heading opens
    opens: frozenset[str] = (
        frozenset()
    )  # the lists a line that opens a list names, if it is no heading


@dataclass
class _Placed:
    piece: _Piece
    section: str | None
    headings: tuple[str, ...]
    parents: tuple[int, ...] = ()
    has_children: bool = False
    rules_after: int = field(default=0)


def unescape(text: str) -> str:
    return _ESCAPE.sub(r"\1", text)


def _plain(text: str) -> str:
    return unescape(text).replace("**", "").strip()


def _words(text: str) -> set[str]:
    return set(re.findall(r"[a-z]+", text.lower()))


def _sentence_like(prefix: str) -> bool:
    """Whether the words before "exclusion criteria" make it part of a sentence. A prefix set off by a dash
    ("Patients with one tumor - Inclusion Criteria") is a heading's, link words or not."""
    words = _words(prefix)
    if words & _SENTENCE_WORDS:
        return True
    return bool(words & _LINK_WORDS) and not re.search(r"[-\u2013\u2014:)\]]\s*$", prefix)


def _combined(prefix: str) -> bool:
    """Whether the words before "exclusion criteria" name the other list with it."""
    return bool(_BOTH.search(f"{prefix.rstrip()} inclusion criteria"))


def _kind(found: re.Match[str]) -> str:
    if found.group("non"):
        return EXCLUSION  # "Non-Inclusion Criteria" is the list of who is not taken
    return found.group("kind").lower()


def _names(body: str, margin: bool) -> frozenset[str]:
    """The lists a line names, words in parentheses aside."""
    text = re.sub(r"\([^()]*\)", " ", body)
    found = {_kind(match) for match in _NAMED_ANYWHERE.finditer(text)}
    found |= {_kind(match) for match in _REVERSED.finditer(text)}
    if _BOTH.search(text):
        found |= {INCLUSION, EXCLUSION}
    if margin and _EXCLUDING.search(text):
        found.add(EXCLUSION)
    return frozenset(found)


def _section_of(body: str, marked: bool, indent: int) -> tuple[str | None, str | None] | None:
    """``(section, heading it opens)`` when the line is a section heading, else None."""
    body = body.strip("*_ ")
    colon = re.search(r"\s*:\s*\.?$", body)
    text = body[: colon.start()].rstrip() if colon else body
    text = text.rstrip(".;").rstrip("*_ ")
    if not text or len(text) > SECTION_MAX:
        return None
    if indent == 0 and (bare := _BARE.fullmatch(text)) and (colon or not marked):
        return bare.group("kind").lower(), None
    if found := _REVERSED.fullmatch(text):
        return _kind(found), None
    if found := _ENDS.fullmatch(text):
        prefix = found.group("prefix").strip(" -\u2013\u2014:(")
        if len(prefix) > SECTION_PREFIX_MAX or _sentence_like(found.group("prefix")):
            return None
        if marked and prefix and body.endswith("."):
            return None  # an item that is a whole sentence
        if _combined(found.group("prefix")):
            return None, None
        return _kind(found), prefix or None
    if body.endswith(".") or (marked and not (colon and len(text) <= HEADING_MAX)):
        return None
    if found := _SUFFIXED.fullmatch(text):
        if _sentence_like(found.group("prefix")):
            return None
        if _combined(found.group("prefix")) or _NAMED_ANYWHERE.search(found.group("suffix")):
            return None, None
        if not colon and _words(found.group("suffix")) & _VERBS:
            return None  # "Inclusion criteria for Arm A must be met"
        if found.group("suffix").strip().lower() in ("are", "include"):
            return _kind(found), None
        return _kind(found), text  # quoted whole: the words after "Criteria" matter
    return None


def _lines(block: str) -> Iterator[tuple[int, str]]:
    """(offset, line) for every line with something on it."""
    offset = 0
    for line in block.split("\n"):
        if line.strip():
            yield offset, line
        offset += len(line) + 1


def _segments(body: str) -> list[tuple[int, int]]:
    """Where a line's content (marks removed) is cut: an inline or glued section heading is its own piece."""
    cuts: list[tuple[int, int]] = []
    at = 0
    inline = _INLINE.fullmatch(body)
    if inline and re.search(r"[A-Za-z0-9]", inline.group("rest")):
        head = inline.group("head")
        words = re.sub(rf"{_PHRASE}.*", "", head, flags=re.IGNORECASE)
        if not _sentence_like(words) and not _combined(words):
            cuts.append((0, inline.end("head")))
            at = inline.start("rest")
    for found in _GLUED.finditer(body, at):
        if body[at : found.start()].strip():
            cuts.append((at, found.start()))
        cuts.append((found.start("head"), found.end("head")))
        at = found.end("head")
    if body[at:].strip():
        cuts.append((at + len(body[at:]) - len(body[at:].lstrip()), len(body)))
    return cuts


def _pieces(block: str) -> list[_Piece]:
    pieces: list[_Piece] = []
    pending: int | None = None  # the start of a separator seen before any piece
    for offset, line in _lines(block):
        indent = len(line) - len(line.lstrip())
        start = offset + indent
        content = line.strip()
        end = start + len(content)
        bare = _COMMENT.sub("", content).strip()
        if bare in ("", "-", "\\-") or _CONNECTIVE.fullmatch(bare):
            # A list separator, or an "or" between two items: it goes with the piece before it.
            if pieces:
                pieces[-1].end = end
            elif pending is None:
                pending = start
            continue
        marks = _MARKS.match(content)
        skip = marks.end() if marks else 0
        body = content[skip:]
        cuts = _segments(body)
        for number, (low, high) in enumerate(cuts):
            piece_start = start if number == 0 else start + skip + low
            piece_end = start + skip + len(body[:high].rstrip())
            text = _plain(_COMMENT.sub("", body[low:high]))
            marked = bool(marks) and number == 0
            previous = pieces[-1] if pieces else None
            section = _section_of(text, marked, indent)
            if (
                number == 0
                and not marked
                and section is None
                and previous is not None
                and not previous.is_section
                and indent > previous.indent
            ):
                previous.end = piece_end  # a continuation line of the item above
                previous.body = f"{previous.body} {text}"
                continue
            if pending is not None:
                piece_start, pending = pending, None
            piece = _Piece(piece_start, piece_end, indent, marked, text)
            if section is not None:
                piece.is_section, piece.section, piece.prefix = True, section[0], section[1]
            pieces.append(piece)
    if not pieces and pending is not None:
        pieces.append(_Piece(pending, len(block.rstrip()), 0, False, ""))
    return pieces


def _mark_headings(pieces: list[_Piece]) -> None:
    """A short line, not an item and not a sentence, that a list follows is a heading. One ending in a colon
    with a plain paragraph after it is that paragraph's lead-in only: nothing says it covers more. A line
    that opens a list also records which lists it names (``_place`` reads that)."""
    for index in range(len(pieces) - 2, -1, -1):
        piece, after = pieces[index], pieces[index + 1]
        margin = not piece.marked and not piece.indent
        over_items = (
            margin
            and after.marked
            and not piece.body.endswith((".", ";", ","))
            and not _words(piece.body) & _SENTENCE_WORDS
        )
        if not piece.is_section and (
            piece.body.endswith(":") or after.indent > piece.indent or over_items
        ):
            piece.opens = _names(piece.body, margin)
        if piece.is_section or piece.marked or piece.indent or after.is_section:
            continue
        body = piece.body
        if not re.search(r"[A-Za-z]", body) or body.endswith((".", ";", ",", "?", "!")):
            continue
        colon = body.endswith(":")
        listed = after.marked or after.is_heading
        if listed and len(body) <= (COLON_HEADING_MAX if colon else HEADING_MAX):
            piece.is_heading = True
        elif colon and not listed and len(body) <= HEADING_MAX:
            piece.introduces = True


def _place(pieces: list[_Piece]) -> list[_Placed]:
    section: str | None = None
    headings: list[tuple[int, str]] = []
    items: list[int] = []  # indexes into ``placed``: the items that may still take nested ones
    placed: list[_Placed] = []
    introducer: int | None = None  # a colon line waiting for its paragraph
    for piece in pieces:
        here = len(placed)
        if piece.opens and piece.opens != {section}:
            # It names the other list, or both: nothing after it is placed until a heading we can read.
            piece.is_section, piece.section = True, None
        if piece.is_section:
            section = piece.section
            items = [at for at in items if placed[at].piece.indent < piece.indent]
            headings = [(_PREFIX_LEVEL, piece.prefix)] if piece.prefix else []
            placed.append(_Placed(piece, section, ()))
            introducer = None
            continue
        items = [at for at in items if placed[at].piece.indent < piece.indent]
        if piece.is_heading:
            level = _COLON_LEVEL if piece.body.endswith(":") else _PLAIN_LEVEL
            headings = [item for item in headings if item[0] < level]
            placed.append(_Placed(piece, section, tuple(text for _, text in headings)))
            headings.append((level, piece.body.rstrip(" :")))
            continue
        parents = [*items, introducer] if introducer is not None else list(items)
        for at in parents:
            placed[at].has_children = True
        quoted = tuple(text for _, text in headings)
        placed.append(_Placed(piece, section, quoted, parents=tuple(parents)))
        introducer = here if piece.introduces else None
        if introducer is None:
            items.append(here)
    return placed


def _shown(served: str) -> str:
    """The slice with markdown's escapes removed and the bullet marks stripped; nothing else changed.

    Numbers and letters ("4.", "b)") stay: the trial's own rules refer to them.
    """
    kept: list[str] = []
    for line in _COMMENT.sub("", served).split("\n"):
        content = line.strip()
        if content in ("-", "\\-"):
            continue
        indent = line[: len(line) - len(line.lstrip())] if kept else ""
        mark = _BULLETS.match(content)  # only at the line's start
        kept.append(indent + content[mark.end() if mark else 0 :] if content else "")
    return unescape("\n".join(kept).strip())


def split(block: str) -> Split:
    pieces = _pieces(block)
    _mark_headings(pieces)
    placed = _place(pieces)
    units: list[Unit] = []
    failures: list[Failure] = []
    open_section: int | None = None  # the position of a section heading with no rule yet
    for index, item in enumerate(placed):
        piece, position = item.piece, index + 1
        if piece.is_section:
            kind = SECTION_HEADING
            if open_section is not None:
                failures.append(Failure(EMPTY_SECTION, open_section))
            open_section = position
        elif piece.is_heading:
            kind = HEADING
        elif item.has_children:
            kind = LEAD_IN
        else:
            kind = RULE
            open_section = None
        served = block[piece.start : piece.end]
        unit = Unit(
            kind=kind,
            position=position,
            section=item.section,
            headings=item.headings,
            lead_ins=tuple(at + 1 for at in item.parents),
            start=piece.start,
            end=piece.end,
            text_as_served=served,
            text=_shown(served),
        )
        units.append(unit)
        if kind == RULE and item.section is None:
            failures.append(Failure(UNPLACED_RULE, position))
        if kind in (RULE, LEAD_IN) and _STUCK.search(piece.body):
            failures.append(Failure(GLUED_HEADING, position))
    if open_section is not None:
        failures.append(Failure(EMPTY_SECTION, open_section))
    return Split(tuple(units), tuple(sorted(failures, key=lambda item: (item.position, item.kind))))


def placeable(found: Split) -> bool:
    """Whether every rule is on the trial's inclusion list or its exclusion list."""
    return not any(failure.kind == UNPLACED_RULE for failure in found.failures)
