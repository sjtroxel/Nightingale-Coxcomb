"""Cut one ``eligibilityCriteria`` block into its units (Part A IMPLEMENTATION doc §11).

Every non-whitespace character of the block is in exactly one unit, in the block's order, so nothing a trial
says is lost. A unit is always a slice of the record. The splitter never guesses which list a rule is on: a
rule with no section heading above it has ``section = None`` and is logged as ``unplaced_rule``. So is a
rule under a line that opens a list and names the **other** list without being a heading we can read: what
follows it may be on either, and a rule on the wrong list means its opposite.

**This file is hashed by its version's lock, ``demo/splitter/lock-v3.json``.** After the lock, a change
here is a new version. v1 is in git at ``c81ca93``. It missed a heading run into a sentence, one with a
full-width colon, and one after a section number at the end of a rule (IMPLEMENTATION doc §12.3). v2 is at
``6fa91f5``. Its lists were right in every sampled trial, but a line that opens a group inside an item
("Cohort 1:") was read as the item's own words, so the next group's rules carried it too (§13).

Standard library only (``tests/test_architecture.py``). No model, no network, no file.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass

SPLITTER_VERSION = "v3"

SECTION_HEADING = "section_heading"
HEADING = "heading"
LEAD_IN = "lead_in"
RULE = "rule"

UNPLACED_RULE = "unplaced_rule"
GLUED_HEADING = "glued_heading"
EMPTY_SECTION = "empty_section"
OPEN_LIST = "open_list"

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
# The number a marked line ends its marks with: "3.", "3\\.", "b)", "E10.".
_LABEL = re.compile(
    r"\(?(?P<letter>[A-Z]-?(?=\d))?(?P<number>\d{1,3}|[a-zA-Z])\\?(?P<close>[.)])\s*$"
)
_NUMBERED = re.compile(rf"{_NUMBER}\s*$")
# A bullet inside a line starts another item ("T-cell ALL • Relapsed disease"). Not between numbers.
_INLINE_BULLET = re.compile(r"(?<=[A-Za-z.;:,)])\s+(?=[•◦▪‣]\s+[A-Za-z(<>≥≤\\])")
# "I-1. ... I-2. ...": numbers that carry a letter do not occur in a sentence in order by chance.
_INLINE_LABEL = re.compile(r"\s+(?=(?P<letter>[A-Z])-?(?P<number>\d{1,2})\\?[.)]\s+[A-Z(])")
# A line that starts with a quantity ("1 year-50 years") is a rule, and "2nd cohort" is not one.
_QUANTITY = re.compile(r"[<>≤≥=]|\d+(?!\d|st\b|nd\b|rd\b|th\b)")
# Full-width punctuation, read as the plain character. One for one, so every offset holds.
_WIDE = str.maketrans("\uff1a\uff1b\uff08\uff09\uff0c", ":;(),")
# "--Measurable disease": a group's name inside an item.
_DASHES = re.compile(r"-{2,3}(?=[A-Za-z])")
_FIRST_LABELS = frozenset({"1", "a", "i"})
_CONNECTIVE = re.compile(r"(?:and|or|and/or)[,;:]?", re.IGNORECASE)

_PHRASE = r"(?:non[\s-]+)?(?:inclusion|exclusion)\s+criteria"
_NAMED = r"\b(?P<non>non[\s-]+)?(?P<kind>inclusion|exclusion)[\s-]+criteri(?:as?|ons?)\b"
_ENDS = re.compile(rf"(?P<prefix>.*?){_NAMED}", re.IGNORECASE)
_SUFFIXED = re.compile(
    rf"(?P<prefix>[^.:]{{0,60}}?){_NAMED}"
    r"(?P<suffix>\s*(?:(?:for|of|to|part|cohort|arm|group|stratum|phase|tier|step)\b"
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
# "... not sterilised) 4.3 Exclusion Criteria" at a line's end: the section number says it is a heading.
_GLUED_NUMBER = re.compile(
    r"(?<=[.;!?)\]])\s+(?P<head>\d{1,2}(?:\.\d{1,2})*\.?\s+(?:Inclusion|Exclusion|INCLUSION|EXCLUSION)\s+"
    r"(?:Criteria|CRITERIA)\s*:?\s*$)"
)
# A line that opens with a list's name and runs on ("Exclusion Criteria for the study subjects meeting any
# of the following will not take part."). Whatever it is, the rules after it may be on that list.
_RUN_IN = re.compile(rf"(?P<prefix>(?:[\w/-]+\s+){{0,3}}?){_NAMED}", re.IGNORECASE)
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
_VERBS = frozenset({"must", "should", "are", "is", "be", "was", "were"})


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
    numbered: bool = False  # its mark is a number or a letter, not a bullet
    label: tuple[str, int] | None = None  # (style, number), when the mark can be counted
    first: bool = False  # its number starts a list: "1.", "a.", "i."
    inline: bool = False  # an item that starts inside another item's line
    note: bool = False  # a footnote: "*a previously collected product can be used"
    section: str | None = None
    is_section: bool = False
    is_heading: bool = False
    introduces: bool = False  # a colon line over one plain paragraph: its lead-in
    group: bool = False  # a line inside an item that opens a group of what the item holds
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


@dataclass
class _Heading:
    level: int
    text: str
    at: int  # its index
    items: int = 0  # the marked items placed since


@dataclass
class _Flat:
    """A list that follows an item ending in a colon and is not indented under it."""

    owner: int
    floor: int  # the indent of its first item
    whole: bool  # up to the owner's next number, not the first item only
    style: str | None = None  # its numbers' style, when it is a numbered list


@dataclass
class _Group:
    """The part of an item that a line inside it opens ("Cohort 1:", then its rules)."""

    at: int  # the line's index
    owner: int  # the item it is inside
    listed: bool  # it opens a list, not one paragraph
    start: _Piece | None = None  # its first item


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


def _opened_by(body: str) -> frozenset[str]:
    """The lists that a line with no mark, ending in a colon, names, however far in it starts: "Exclusion:",
    "Patients will be excluded if:". Such a line is never the words of the item above it."""
    if not body.endswith(":"):
        return frozenset()
    bare = _BARE.fullmatch(body.rstrip(" :"))
    return _names(body, margin=True) | ({bare.group("kind").lower()} if bare else set())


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
        if not re.search(r"[A-Za-z]", prefix):
            prefix = ""  # a section number is not a group's name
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
    glued = [*_GLUED.finditer(body, at), *_GLUED_NUMBER.finditer(body, at)]
    for found in sorted(glued, key=lambda match: match.start("head")):
        if found.start() < at:
            continue  # "5. Exclusion Criteria" is found with its number and again without it
        if body[at : found.start()].strip():
            cuts.append((at, found.start()))
        cuts.append((found.start("head"), found.end("head")))
        at = found.end("head")
    if body[at:].strip():
        cuts.append((at + len(body[at:]) - len(body[at:].lstrip()), len(body)))
    return cuts


def _inline_items(text: str, label: tuple[str, int] | None) -> list[int]:
    """Where further items start inside a line: at a bullet, or at the next number of a lettered series."""
    starts = [found.end() for found in _INLINE_BULLET.finditer(text)]
    if label is not None and len(label[0]) > 2:
        letter, number = label[0][0], label[1]
        for found in _INLINE_LABEL.finditer(text):
            if found.group("letter") == letter and int(found.group("number")) == number + 1:
                starts.append(found.end())
                number += 1
    return sorted(starts)


def _label_of(marks: str) -> tuple[str, int] | None:
    found = _LABEL.search(marks)
    if found is None:
        return None
    number, close = found.group("number"), found.group("close")
    if found.group("letter"):
        return f"{found.group('letter')[0]}1{close}", int(number)
    if number.isdigit():
        return f"1{close}", int(number)
    return f"{'a' if number.islower() else 'A'}{close}", ord(number.lower()) - ord("a") + 1


def _first(marks: str) -> bool:
    found = _LABEL.search(marks)
    return found is not None and found.group("number").lower() in _FIRST_LABELS


def _next_indent(lines: list[tuple[int, str]], offset: int) -> int:
    later = next(line for at, line in lines if at > offset)
    return len(later) - len(later.lstrip())


def _is_marked(content: str) -> bool:
    return bool(_MARKS.match(content))


def _opens_group(
    lines: list[tuple[int, str]], number: int, pieces: list[_Piece], groups: dict[int, str]
) -> int | None:
    """The index of the item that the unmarked line ``number`` opens a group in, if it opens one.

    A line inside an item that ends in a colon does, when the item holds a list from there on. So does one
    with no colon, when the item has a group already and this line has the same shape: it sits between two of
    the item's own rules, or starts with dashes ("--Measurable disease", "--Non-measurable disease").
    """
    line = lines[number][1]
    indent, content = len(line) - len(line.lstrip()), line.strip().translate(_WIDE)
    if not indent or number + 1 == len(lines) or content.startswith("\\*"):
        return None
    text = _plain(_COMMENT.sub("", content))
    follows = lines[number + 1][1]
    deep = len(follows) - len(follows.lstrip())
    listed = _is_marked(follows.strip())
    found = _DASHES.match(content)
    dashes = found.group() if found else ""
    owner = next(
        (at for at in range(len(pieces) - 1, -1, -1) if pieces[at].indent < indent),
        None,
    )
    colon = text.endswith(":")
    # At the end of a rule, before the next one.
    past = owner is not None and deep <= pieces[owner].indent
    if listed and (dashes or (colon and past)):
        # Beside an outer item's earlier group, however far in this line starts.
        same = [at for at, kind in groups.items() if kind == dashes and pieces[at].indent < deep]
        inside = [at for at in same if all(p.indent > pieces[at].indent for p in pieces[at + 1 :])]
        owner = inside[-1] if inside else owner
    if owner is None or not pieces[owner].marked or deep <= pieces[owner].indent:
        return None
    if colon:
        if len(text) > COLON_HEADING_MAX:
            return None
        if owner in groups:
            return owner
        for _, later in lines[number + 1 :]:
            if len(later) - len(later.lstrip()) <= pieces[owner].indent:
                return None
            if _is_marked(later.strip()):
                return owner
        return None
    if not listed or len(text) > HEADING_MAX or text.endswith((".", ";", ",", "?", "!")):
        return None
    if _QUANTITY.match(text) or not re.search(r"[A-Za-z]", text):
        return None
    if dashes:
        return owner
    above = pieces[-1]
    beside = above.group or (above.marked and above.indent == indent == deep)
    return owner if owner in groups and beside else None


def _runs_on(content: str, previous: _Piece) -> bool:
    """Whether a line at the margin is the end of the item above ("... permitted per PI", "discretion.")."""
    return (
        previous.marked
        and not previous.is_section
        and content[:1].islower()
        and not content.endswith(":")
        and not _names(content, margin=True)  # it may open the other list
        and bool(re.search(r"[A-Za-z0-9,]$", previous.body))
    )


def _pieces(block: str) -> list[_Piece]:
    pieces: list[_Piece] = []
    groups: dict[int, str] = {}  # the items that hold a group, and the dashes its line starts with
    lines = [
        (offset, line)
        for offset, line in _lines(block)
        if _COMMENT.sub("", line).strip() not in ("", "-", "\\-")
    ]
    numbers = {offset: number for number, (offset, _) in enumerate(lines)}
    pending: int | None = None  # the start of a separator seen before any piece
    for offset, line in _lines(block):
        indent = len(line) - len(line.lstrip())
        start = offset + indent
        content = line.strip().translate(_WIDE)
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
        label = _label_of(marks.group()) if marks else None
        cuts: list[tuple[int, int]] = []
        inline: set[int] = set()  # where an item starts inside the line
        for low, high in _segments(body):
            starts = [low + at for at in _inline_items(body[low:high], None if low else label)]
            inline.update(starts)
            cuts += zip([low, *starts], [*starts, high], strict=True)
        for number, (low, high) in enumerate(cuts):
            piece_start = start if number == 0 else start + skip + low
            piece_end = start + skip + len(body[:high].rstrip())
            mark = marks.group() if marks and number == 0 else ""
            deeper = 0
            if low in inline and (within := _MARKS.match(body, low, high)):
                mark = within.group()
                deeper = int(bool(marks) and not _NUMBERED.search(mark))
                low = within.end()
            text = _plain(_COMMENT.sub("", body[low:high]))
            marked = bool(mark)
            previous = pieces[-1] if pieces else None
            section = _section_of(text, marked, indent)
            owner = None
            if number == 0 and not marked and section is None and len(cuts) == 1:
                owner = _opens_group(lines, numbers[offset], pieces, groups)
            if (
                number == 0
                and not marked
                and section is None
                and owner is None
                and not _opened_by(text)
                and previous is not None
                and not previous.is_section
                and not (not previous.marked and _opened_by(previous.body))
                and (
                    (indent > previous.indent and not previous.group) or _runs_on(content, previous)
                )
            ):
                previous.end = piece_end  # a continuation line of the item above
                previous.body = f"{previous.body} {text}"
                continue
            if pending is not None:
                piece_start, pending = pending, None
            piece = _Piece(
                piece_start,
                piece_end,
                indent + deeper,
                marked,
                text,
                numbered=bool(_NUMBERED.search(mark)),
                label=_label_of(mark),
                first=_first(mark),
                inline=deeper > 0,
                note=not marked and number == 0 and content.startswith("\\*"),
            )
            if section is not None:
                piece.is_section, piece.section, piece.prefix = True, section[0], section[1]
            if owner is not None:
                piece.group = True
                dashes = _DASHES.match(content)
                groups[owner] = dashes.group() if dashes else ""
                piece.indent = max(
                    pieces[owner].indent + 1, min(indent, _next_indent(lines, offset))
                )
            pieces.append(piece)
    if not pieces and pending is not None:
        pieces.append(_Piece(pending, len(block.rstrip()), 0, False, ""))
    return pieces


def _mark_headings(pieces: list[_Piece]) -> None:
    """A short line, not an item and not a sentence, that a list follows is a heading. One ending in a colon
    with a plain paragraph after it is that paragraph's lead-in only: nothing says it covers more. A line
    that opens a list also records which lists it names (``_place`` reads that)."""
    for index in range(len(pieces) - 2, -1, -1):
        piece = pieces[index]
        beyond = [other for other in pieces[index + 1 : index + 3] if not other.note]
        after = beyond[0] if beyond else pieces[index + 1]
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
            if not piece.marked:
                piece.opens |= _opened_by(piece.body)
        elif margin and not piece.is_section and (run_in := _RUN_IN.match(piece.body)):
            prefix = run_in.group("prefix")
            if _combined(prefix):
                piece.opens = frozenset({INCLUSION, EXCLUSION})
            elif not _sentence_like(prefix):
                piece.opens = frozenset({_kind(run_in)})
        if piece.marked and piece.body.endswith(":"):
            # "* Ability to tolerate collection:" over a plain paragraph: that paragraph is what it says.
            piece.introduces = not (
                after.marked
                or after.is_section
                or after.is_heading
                or after.introduces
                or after.group
            )
        if piece.is_section or piece.marked or piece.indent or piece.note or after.is_section:
            continue
        body = piece.body
        if not re.search(r"[A-Za-z]", body) or body.endswith((".", ";", ",", "?", "!")):
            continue
        colon = body.endswith(":")
        listed = after.marked or after.is_heading
        if not colon and _QUANTITY.match(body):
            continue  # an age or a count on a line of its own is a rule, and a heading is not judged
        if listed and len(body) <= (COLON_HEADING_MAX if colon else HEADING_MAX):
            piece.is_heading = True
        elif colon and not listed and len(body) <= HEADING_MAX:
            piece.introduces = True


def _flat_list(placed: list[_Placed], piece: _Piece) -> _Flat | None:
    """The list ``piece`` starts, when the item just above ends in a colon and ``piece`` is not under it.

    After a **numbered** item, bullets belong to it until its next number. After a **bullet**, nothing says
    where the list ends, so only the first item after it is certain to be in it.
    """
    owner = len(placed) - 1
    if owner < 0 or not piece.marked:
        return None
    above = placed[owner]
    if piece.numbered:
        return _numbered_flat(above, owner, piece)
    if above.piece.is_heading or above.piece.is_section or not above.piece.marked:
        return None
    if not above.piece.body.endswith(":"):
        return None
    if above.piece.numbered:
        if all(placed[at].piece.indent < piece.indent for at in above.parents):
            return _Flat(owner, piece.indent, whole=True)
        return None  # back at the level of an item the numbered one is under
    if piece.indent == above.piece.indent:
        return _Flat(owner, piece.indent, whole=False)
    return None


def _numbered_flat(above: _Placed, owner: int, piece: _Piece) -> _Flat | None:
    """The list a numbered item ending in a colon has, when its numbers are of another style and no further in
    ("4. Normal ECHO defined as:", then "i. ...")."""
    mine, its = piece.label, above.piece.label
    if not (above.piece.numbered and above.piece.body.endswith(":") and mine and its):
        return None
    if above.piece.is_heading or above.piece.is_section or mine[0] == its[0]:
        return None
    if piece.first and piece.indent <= above.piece.indent:
        return _Flat(owner, piece.indent, whole=True, style=mine[0])
    return None


def _over(flat: _Flat, owner: _Piece, piece: _Piece) -> bool:
    """Whether ``piece`` is past the end of a flat list that has its first item already."""
    if not piece.marked or piece.indent < flat.floor:
        return True
    if not flat.whole:
        return piece.indent <= flat.floor
    if not piece.numbered:
        return False
    if flat.style and piece.label and piece.label[0] == flat.style:
        return False
    same = piece.label and owner.label and piece.label[0] == owner.label[0]
    return bool(same) or piece.indent <= flat.floor


def _same_series(placed: list[_Placed], items: list[int], label: tuple[str, int]) -> int | None:
    """The open item whose numbers ``label`` goes on with, past a number we did not see on a line."""
    for at in reversed(items):
        its = placed[at].piece.label
        if its and its[0] == label[0] and 0 < label[1] - its[1] <= 5:
            return at
    return None


def _still_in(
    groups: list[_Group], placed: list[_Placed], piece: _Piece, parents: list[int], beside: bool
) -> list[_Group]:
    """The groups that ``piece`` is in, outermost first. ``beside``: it opens the item's next group."""
    kept: list[_Group] = []
    reached = set(parents)
    for group in groups:
        if group.owner not in reached or (beside and group.owner == parents[-1]):
            break
        first = group.start
        if first is not None and piece.indent <= first.indent:
            if not piece.marked and not piece.note and not piece.group:
                break  # a paragraph after its list, as after a heading's
            if piece.first and piece.label and first.label and piece.label[0] == first.label[0]:
                break  # the numbers start again: another list
        kept.append(group)
        reached.add(group.at)
    return kept


def _place(pieces: list[_Piece]) -> list[_Placed]:
    section: str | None = None
    headings: list[_Heading] = []
    items: list[int] = []  # indexes into ``placed``: the items that may still take nested ones
    flats: list[_Flat] = []  # the flat lists we are in, outermost first
    labels: dict[tuple[str, int], int] = {}  # the latest item with each number, in this section
    placed: list[_Placed] = []
    introducer: int | None = None  # a colon line waiting for its paragraph
    groups: list[_Group] = []  # the groups we are in, outermost first
    for piece in pieces:
        here = len(placed)
        if piece.opens and piece.opens != {section}:
            # It names the other list, or both: nothing after it is placed until a heading we can read.
            piece.is_section, piece.section = True, None
        items = [
            at
            for at in items
            if placed[at].piece.indent < piece.indent
            and (piece.inline or not placed[at].piece.inline)
        ]
        if piece.is_section:
            section = piece.section
            headings = [_Heading(_PREFIX_LEVEL, piece.prefix, here)] if piece.prefix else []
            placed.append(_Placed(piece, section, ()))
            introducer, flats, labels, groups = None, [], {}, []
            continue
        if piece.is_heading:
            level = _COLON_LEVEL if piece.body.endswith(":") else _PLAIN_LEVEL
            headings = [item for item in headings if item.level < level]
            placed.append(_Placed(piece, section, tuple(item.text for item in headings)))
            headings.append(_Heading(level, piece.body.rstrip(" :"), here))
            flats = []
            continue
        before = labels.get((piece.label[0], piece.label[1] - 1)) if piece.label else None
        if before is not None:
            # "2." is beside a "1." that is still open, however far in its line starts; and a heading that
            # came between them and has its own list by now does not cover what the numbers go on with.
            if before in items or any(flat.owner == before for flat in flats):
                items = [at for at in items if at in placed[before].parents]
            ended = [n for n, item in enumerate(headings) if item.at > before and item.items]
            headings = headings[: ended[0]] if ended else headings
        elif not piece.marked and not piece.indent and introducer is None:
            # A paragraph at the margin after a colon heading's list is not in that list.
            headings = [i for i in headings if i.level != _COLON_LEVEL or not i.items]
        elif piece.label and (series := _same_series(placed, items, piece.label)) is not None:
            # "3." inside "1. ... 2. ...": the same numbers going on, not a list of their own.
            items = [at for at in items if at in placed[series].parents]
        for number, flat in enumerate(flats):
            if _over(flat, placed[flat.owner].piece, piece):
                flats = flats[:number]
                break
        if here - 1 not in items and (started := _flat_list(placed, piece)):
            flats.append(started)
        base = [*placed[flats[-1].owner].parents, flats[-1].owner] if flats else []
        parents = [*base, *(at for at in items if at not in base)]
        opens = piece.group and bool(parents)
        under = opens and pieces[here - 1].group  # "Group 1:" with "Group 1a" right under it
        groups = _still_in(groups, placed, piece, parents, opens and not under)
        for group in groups:
            if group.at not in parents:
                parents.insert(parents.index(group.owner) + 1, group.at)
            group.start = group.start or piece
        owner = parents[-1] if opens else -1
        groups = [group for group in groups if group.listed]
        if introducer is not None:
            parents += [at for at in (*placed[introducer].parents, introducer) if at not in parents]
        for at in parents:
            placed[at].has_children = True
        quoted = tuple(item.text for item in headings)
        placed.append(_Placed(piece, section, quoted, parents=tuple(parents)))
        introducer = here if piece.introduces else None
        if opens:
            groups.append(_Group(here, owner, pieces[here + 1].marked or pieces[here + 1].group))
        if piece.marked:
            for item in headings:
                item.items += 1
        if piece.label:
            labels[piece.label] = here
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
    open_lists = {  # the colon items whose list is not indented, and has no number to end it
        above + 1
        for item in placed
        for above in item.parents
        if not placed[above].piece.numbered
        and placed[above].piece.marked
        and item.piece.marked
        and item.piece.indent == placed[above].piece.indent
    }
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
        if position in open_lists or (kind == RULE and piece.marked and piece.body.endswith(":")):
            failures.append(Failure(OPEN_LIST, position))
        if kind in (RULE, LEAD_IN) and _STUCK.search(piece.body):
            failures.append(Failure(GLUED_HEADING, position))
    if open_section is not None:
        failures.append(Failure(EMPTY_SECTION, open_section))
    return Split(tuple(units), tuple(sorted(failures, key=lambda item: (item.position, item.kind))))


def placeable(found: Split) -> bool:
    """Whether every rule is on the trial's inclusion list or its exclusion list."""
    return not any(failure.kind == UNPLACED_RULE for failure in found.failures)
