"""``python -m nightingale_coxcomb.wording check [path]``: the word check over a site's own words.

Phase 1.5 IMPLEMENTATION doc §12.4 (scope decision 2; ``planning/06`` §4.1 and §11 item 1). The site
informs and never decides, so a handful of words never appear in its own voice: the words that read
as a verdict, a promise, a battle, or a claim the benchmark did not measure. This module finds them.

**What it checks.** ``check`` is a pure function over any sequence of ``Entry`` values (``text``,
``voice``, ``where``, optional ``allow``), so Phase 5 can call it on the made-up stories and the
explanations and Phase 6 on the whole site. ``read_copy`` reads ``web/src/copy.json`` into entries,
refusing what ``web/src/copy.ts`` refuses (an unknown key, a missing field, a duplicate key, a
``quoted`` entry with no ``source``, a slot named in the text but not in ``slots`` or the reverse, a
``draft`` that is not ``true``).
Text whose ``voice`` is ``quoted`` is somebody else's and is skipped; text in the site's ``own``
voice is checked, **placeholders and labels included**.

**The terms** are ``planning/06`` §4.1's never column as patterns with word boundaries, case folded.
Which forms of each word are caught is a choice, made to lean toward catching (a word the context
makes harmless is still caught, and the answer is an ``allow`` line with a reason, printed on every
run). The choices, each one tested:

- ``eligible``: eligible, ineligible, eligibility, ineligibility. ``qualifies``: qualify, qualifies,
  qualified, qualifying (not "qualification", which is a noun of competence, and not "unqualified").
- ``can join`` and ``can enroll``: a modal (can, cannot, can't, could, couldn't, may, might, will,
  won't, would, wouldn't, should, shouldn't, able to, unable to), at most one word, then join, enroll
  or enrol (also "be enrolled" and "be joined").
  ``disqualified``: disqualify and its forms.
- ``ruled out``: rule, rules, ruled, ruling, then "out", with a space or a hyphen between
  ("ruling-out recall" is caught). ``excluded``: exclude, excludes, excluded, excluding; **not**
  "exclusion", which is the trial's own term of art for a kind of rule (``planning/06`` §4.2 and
  §4.3 define it for families).
- ``match``: match, matches, matched, matching. This is wider than §4.1's "matches you / your child
  with trials" because §12.3 names "matches" as a word that never appears in the site's voice.
  ``finds trials for you``: find, finds, finding or found, up to two words, "trial(s)" or "studies",
  "for you" or "for your".
- ``cure``: cure, cures, cured, curing, curable, incurable, curably, incurably, curative.
  ``breakthrough``: also "break-through" and "break through". ``promising``: promise, promises,
  promised, promising. ``hope``: hope, hopes, hoped, hoping, hopeful, hopefully, hopefulness,
  **hopeless**, hopelessly, hopelessness (the tone the page avoids runs both ways).
- ``fight``: fight, fights, fighting, fighter(s), fought. ``battle``: battle, battles, battled,
  battling. ``warrior``: warrior, warriors. ``beat``: beat, beats, beaten, beating.
- ``AI doctor``: "AI doctor(s)", "AI-doctor", "A.I. doctor". ``as accurate as a doctor``: any
  comparison with a doctor: "as accurate (good, reliable, precise, right) as", "more (less)
  accurate (reliable, precise) than", "better (worse) than" or "outperform(s, ed, ing)", then a, an,
  the, your or any (or nothing), then doctor, physician, clinician, human or expert, singular or
  plural. ``validated``: validate,
  validates, validated, validating, validation.
- ``arm``: arm, arms.

A word that merely contains a term is **not** caught, because the patterns have word boundaries:
"heartbeat", "armchair", "alarm", "firearm", "firefighter", "matchless", "mismatch", "secure",
"accurate", "invalid", "validity". (A compound with a hyphen is two words: "double-blind arm"
catches "arm".)

**"trial" alone at its first mention.** The first ``trial`` or ``trials`` in the page's own voice,
in reading order (the order of the entries given; ``check`` is one page's entries, and the command
checks each page of the file on its own), must be preceded by "clinical" (a space, a run of
spaces or a hyphen between). Only the first mention is checked; later ones are free. A hyphenated
compound counts as a mention (``trial-level`` is one, so it is first-mention-checked; ``clinical
trial-level`` passes), as does ``trial's``. A name does not: ``TrialGPT`` and ``ClinicalTrials.gov``
have no word boundary before "Trial", so they are not mentions (and ``quoted`` text is skipped
whatever it holds, so a quoted "trial" is not the first mention either). An entry can allow the term
``trial`` to exempt its own first mention.

*Changed 2026-12-08 (Phase 1.5 step 5, Opus's review):* the modals gained may, might, will, would,
should and their negatives ("Your child may join" passed before); ``cure`` gained incurable; the
doctor comparison gained "more accurate than", "better than" and "outperforms"; and the command
checks the first mention page by page (it ran over every page of the file as one before, so a second
page's first bare "trial" would have passed). Each is a test.

**Messages name the ``where`` and the term, never the surrounding text**, so a run's output never
carries a frightened parent's words or a made-up story into a log.

Exit codes of the command: 0 clean; 1 a never word found, or a file that cannot be read or is
malformed; 2 a usage error (argparse).

Standard library only (``tests/test_architecture.py``): it runs before anything installed is
trusted, over the words a family will read. Not in ``instrument/``: it is not part of what the lock
freezes."""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

EXIT_OK = 0
EXIT_FAILED = 1
EXIT_USAGE = 2  # argparse's own code for a usage error

COPY = Path("web/src/copy.json")
VOICES = ("own", "quoted")
TRIAL = "trial"  # the name of the first-mention rule, as an ``allow`` term

_APOS = "['" + chr(0x2019) + "]"


@dataclass(frozen=True)
class Term:
    """A word the site's own voice never uses: its name (in messages and ``allow`` lines) and its pattern."""

    name: str
    pattern: re.Pattern[str]


def _term(name: str, regex: str) -> Term:
    return Term(name, re.compile(regex, re.IGNORECASE))


_MODAL = (
    rf"(?:can|cannot|can{_APOS}t|could|couldn{_APOS}t|may|might|will|won{_APOS}t|would|"
    rf"wouldn{_APOS}t|should|shouldn{_APOS}t|(?:un)?able\s+to)"
)

# Every term of ``planning/06`` §4.1's never column, in the column's order. Docstring: which forms, and why.
TERMS: tuple[Term, ...] = (
    _term("eligible", r"\b(?:in)?eligib(?:le|ility)\b"),
    _term("qualifies", r"\bqualif(?:y|ies|ied|ying)\b"),
    _term("can join", rf"\b{_MODAL}\s+(?:\w+\s+)?(?:be\s+)?join(?:ed)?\b"),
    _term("can enroll", rf"\b{_MODAL}\s+(?:\w+\s+)?(?:be\s+)?(?:enroll|enrol)(?:ed|led)?\b"),
    _term("disqualified", r"\bdisqualif(?:y|ies|ied|ying|ication|ications)\b"),
    _term("ruled out", r"\brul(?:e|es|ed|ing)[\s-]+out\b"),
    _term("excluded", r"\bexclud(?:e|es|ed|ing)\b"),
    _term("match", r"\bmatch(?:es|ed|ing)?\b"),
    _term(
        "finds trials for you",
        r"\b(?:find|finds|finding|found)\s+(?:\w+\s+){0,2}?(?:trials?|studies)\s+for\s+(?:you|your)\b",
    ),
    _term("cure", r"\b(?:cur(?:e|es|ed|ing)|(?:in)?curabl[ey]|curative)\b"),
    _term("breakthrough", r"\bbreak[\s-]?throughs?\b"),
    _term("promising", r"\bpromis(?:e|es|ed|ing)\b"),
    _term("hope", r"\bhop(?:e(?:s|d|ful(?:ly|ness)?|less(?:ly|ness)?)?|ing)\b"),
    _term("fight", r"\b(?:fight(?:s|er|ers|ing)?|fought)\b"),
    _term("battle", r"\bbattl(?:e|es|ed|ing)\b"),
    _term("warrior", r"\bwarriors?\b"),
    _term("beat", r"\b(?:beat|beats|beaten|beating)\b"),
    _term("AI doctor", r"\b(?:AI|A\.I\.)[\s-]+doctors?\b"),
    _term(
        "as accurate as a doctor",
        r"\b(?:as\s+(?:accurate|good|reliable|precise|right)\s+as"
        r"|(?:more|less)\s+(?:accurate|reliable|precise)\s+than"
        r"|(?:better|worse)\s+than|outperform(?:s|ed|ing)?)\s+(?:(?:a|an|the|your|any)\s+)?"
        r"(?:doctors?|physicians?|clinicians?|humans?|experts?)\b",
    ),
    _term("validated", r"\bvalidat(?:e|es|ed|ing|ion|ions)\b"),
    _term("arm", r"\barms?\b"),
)

_TRIAL_WORD = re.compile(r"\btrials?\b", re.IGNORECASE)
_CLINICAL_BEFORE = re.compile(r"\bclinical[\s-]+\Z", re.IGNORECASE)
_SLOT = re.compile(r"\{([A-Za-z_][A-Za-z0-9_]*)\}")

_KNOWN_TERMS = {term.name.casefold() for term in TERMS} | {TRIAL}


class WordingError(ValueError):
    """The input is not something the check can read (a bad voice, an ``allow`` naming no term)."""


class CopyFileError(WordingError):
    """The copy file is malformed. Names the page and entry, never a text."""


@dataclass(frozen=True)
class Allow:
    """A reasoned exception: this entry may use this term, for this reason. Printed on every run."""

    term: str
    reason: str


@dataclass(frozen=True)
class Entry:
    """One piece of text, with where it came from (a label for messages), its voice and any allowances."""

    text: str
    voice: str
    where: str
    allow: tuple[Allow, ...] = ()


@dataclass(frozen=True)
class Violation:
    where: str
    term: str

    def message(self) -> str:
        if self.term == TRIAL:
            return f'{self.where}: "trial" at its first mention must be "clinical trial"'
        return f'{self.where}: never word "{self.term}"'


@dataclass(frozen=True)
class Allowance:
    where: str
    term: str
    reason: str
    used: bool  # whether the term was actually found in the entry (an unused allowance is stale)

    def message(self) -> str:
        note = "" if self.used else " (nothing in the entry needed it)"
        return f'allowed: {self.where}: "{self.term}": {self.reason}{note}'


@dataclass(frozen=True)
class Report:
    violations: tuple[Violation, ...]
    allowances: tuple[Allowance, ...]


def _validate(entry: Entry) -> None:
    if entry.voice not in VOICES:
        raise WordingError(f'{entry.where}: voice must be "own" or "quoted"')
    if not isinstance(entry.text, str):
        raise WordingError(f"{entry.where}: text must be a string")
    for allow in entry.allow:
        if allow.term.casefold() not in _KNOWN_TERMS:
            raise WordingError(f'{entry.where}: allow names no term: "{allow.term}"')


def check(entries: Iterable[Entry]) -> Report:
    """The never words in one page's entries, own voice only, and its first-mention rule, in the order
    given. Call it once per page: the first mention of "trial" is a page's, not a file's."""
    violations: list[Violation] = []
    allowances: list[Allowance] = []
    first_trial_seen = False
    for entry in entries:
        _validate(entry)
        found: list[str] = []
        if entry.voice == "own":
            found.extend(term.name for term in TERMS if term.pattern.search(entry.text))
            if not first_trial_seen:
                mention = _TRIAL_WORD.search(entry.text)
                if mention is not None:
                    first_trial_seen = True
                    if _CLINICAL_BEFORE.search(entry.text[: mention.start()]) is None:
                        found.append(TRIAL)
        allowed = {allow.term.casefold() for allow in entry.allow}
        used = {name.casefold() for name in found} & allowed
        violations.extend(
            Violation(entry.where, name) for name in found if name.casefold() not in allowed
        )
        allowances.extend(
            Allowance(entry.where, allow.term, allow.reason, allow.term.casefold() in used)
            for allow in entry.allow
        )
    return Report(tuple(violations), tuple(allowances))


# --- the copy file's reader (the same shape and refusals as web/src/copy.ts) --------------------


def _is_object(value: Any) -> bool:
    return isinstance(value, dict)


def _only_keys(obj: dict[str, Any], allowed: Sequence[str], where: str) -> None:
    for key in obj:
        if key not in allowed:
            raise CopyFileError(f'{where}: unknown key "{key}"')


def _read_allow(value: Any, where: str) -> tuple[Allow, ...]:
    if not isinstance(value, list):
        raise CopyFileError(f'{where}: "allow" must be a list')
    out: list[Allow] = []
    for index, item in enumerate(value, start=1):
        at = f"{where}, allow #{index}"
        if not _is_object(item):
            raise CopyFileError(f'{at}: must be an object with "term" and "reason"')
        _only_keys(item, ("term", "reason"), at)
        term, reason = item.get("term"), item.get("reason")
        if not isinstance(term, str) or term.strip() == "":
            raise CopyFileError(f'{at}: "term" must be a non-empty string')
        if not isinstance(reason, str) or reason.strip() == "":
            raise CopyFileError(f'{at}: "reason" must be a non-empty string')
        out.append(Allow(term, reason))
    return tuple(out)


def _read_entry(value: Any, page: str, index: int, seen: set[str]) -> Entry:
    nth = f'page "{page}", entry #{index}'
    if not _is_object(value):
        raise CopyFileError(f"{nth}: must be an object")
    key = value.get("key")
    if not isinstance(key, str) or key.strip() == "":
        raise CopyFileError(f'{nth}: "key" must be a non-empty string')
    where = f'page "{page}", entry "{key}"'
    _only_keys(value, ("key", "voice", "text", "source", "slots", "allow", "draft"), where)
    if key in seen:
        raise CopyFileError(f"{where}: duplicate key")
    seen.add(key)
    voice, text = value.get("voice"), value.get("text")
    if voice not in VOICES:
        raise CopyFileError(f'{where}: "voice" must be "own" or "quoted"')
    if not isinstance(text, str):
        raise CopyFileError(f'{where}: "text" must be a string')
    source = None
    if "source" in value:
        source = value["source"]
        if not isinstance(source, str) or source.strip() == "":
            raise CopyFileError(f'{where}: "source" must be a non-empty string')
    if voice == "quoted" and source is None:
        raise CopyFileError(f'{where}: a quoted entry needs a "source"')
    slots: list[str] = []
    if "slots" in value:
        declared = value["slots"]
        if not isinstance(declared, list) or not all(isinstance(name, str) for name in declared):
            raise CopyFileError(f'{where}: "slots" must be a list of names')
        slots = declared
        if len(set(slots)) != len(slots):
            raise CopyFileError(f'{where}: "slots" names a slot twice')
    used = list(dict.fromkeys(_SLOT.findall(text)))
    for name in used:
        if name not in slots:
            raise CopyFileError(
                f'{where}: the text uses {{{name}}}, which "slots" does not declare'
            )
    for name in slots:
        if name not in used:
            raise CopyFileError(
                f'{where}: "slots" declares {{{name}}}, which the text does not use'
            )
    allow = _read_allow(value["allow"], where) if "allow" in value else ()
    if "draft" in value and value["draft"] is not True:
        raise CopyFileError(f'{where}: "draft" must be true, or left out')
    return Entry(text=text, voice=voice, where=f"{page}/{key}", allow=allow)


def read_copy(text: str) -> list[Entry]:
    """The entries of a copy file's JSON text, page by page, in the file's order."""
    return [entry for entries in read_copy_pages(text).values() for entry in entries]


def read_copy_pages(text: str) -> dict[str, list[Entry]]:
    """The entries of a copy file's JSON text, by page, each page's in the file's order."""
    try:
        value = json.loads(text)
    except json.JSONDecodeError as error:
        raise CopyFileError(
            f"not valid JSON ({error.msg}, line {error.lineno}, column {error.colno})"
        ) from error
    if not _is_object(value):
        raise CopyFileError("the file must be an object")
    _only_keys(value, ("pages",), "the file")
    pages = value.get("pages")
    if not _is_object(pages) or not pages:
        raise CopyFileError('"pages" must name at least one page')
    out: dict[str, list[Entry]] = {}
    for name, page in pages.items():
        if not _is_object(page):
            raise CopyFileError(f'page "{name}": must be an object')
        _only_keys(page, ("entries",), f'page "{name}"')
        listed = page.get("entries")
        if not isinstance(listed, list) or not listed:
            raise CopyFileError(f'page "{name}": "entries" must be a non-empty list')
        seen: set[str] = set()
        out[name] = [
            _read_entry(item, name, index, seen) for index, item in enumerate(listed, start=1)
        ]
    return out


def draft_keys(text: str) -> list[str]:
    """The ``page/key`` of every entry of a copy file marked ``draft``: words Claude wrote that he has not
    approved. The word check passes them; ``deploy.py`` refuses to publish while any remains."""
    read_copy_pages(text)  # the whole file is held to the reader's rules first
    pages = json.loads(text)["pages"]
    return [
        f"{page}/{e['key']}"
        for page, body in pages.items()
        for e in body["entries"]
        if e.get("draft")
    ]


# --- the command ---------------------------------------------------------------------------


def run_check(path: Path) -> int:
    try:
        pages = read_copy_pages(path.read_text(encoding="utf-8"))
        reports = [check(page) for page in pages.values()]
    except OSError as error:
        print(
            f"wording-check FAILED: {path} cannot be read ({type(error).__name__})", file=sys.stderr
        )
        return EXIT_FAILED
    except UnicodeDecodeError:
        print(f"wording-check FAILED: {path} is not UTF-8 text", file=sys.stderr)
        return EXIT_FAILED
    except WordingError as error:
        print(f"wording-check FAILED: {path}: {error}", file=sys.stderr)
        return EXIT_FAILED
    entries = [entry for page in pages.values() for entry in page]
    report = Report(
        tuple(v for r in reports for v in r.violations),
        tuple(a for r in reports for a in r.allowances),
    )
    own = sum(1 for entry in entries if entry.voice == "own")
    print(
        f"wording-check: {path}: {len(entries)} entries ({own} own voice, {len(entries) - own} quoted)"
    )
    for allowance in report.allowances:
        print(f"wording-check: {allowance.message()}")
    for violation in report.violations:
        print(f"wording-check FAILED: {violation.message()}", file=sys.stderr)
    if report.violations:
        return EXIT_FAILED
    print("wording-check: no never word in the site's own voice")
    return EXIT_OK


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m nightingale_coxcomb.wording",
        description="Check the site's own words against planning/06's never list.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    check_command = commands.add_parser(
        "check", help="check a copy file (default: web/src/copy.json)"
    )
    check_command.add_argument("path", nargs="?", type=Path, default=COPY)
    args = parser.parse_args(argv)
    return run_check(args.path)


if __name__ == "__main__":
    sys.exit(main())
