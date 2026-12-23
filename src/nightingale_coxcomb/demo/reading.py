"""Reading level: Flesch-Kincaid grade and SMOG, with counts of our own (Part B doc §8.3).

Our own short module so CI can recompute both with nothing to download. The formulas:

- **Flesch-Kincaid grade** = 0.39 x (words / sentences) + 11.8 x (syllables / words) - 15.59
- **SMOG** = 1.0430 x sqrt(polysyllables x 30 / sentences) + 3.1291, where a polysyllable is a word of three
  or more syllables. It is taken over a trial page's explanations pooled.

**How things are counted.** A sentence ends at ``.``, ``!`` or ``?`` followed by a space or the end. A decimal
("1.73") has no space after its point, so it does not end one; neither does an abbreviation in
``ABBREVIATIONS``, nor "m2." followed by a lowercase letter or a digit. A word is a run of letters and digits,
holding points, commas, apostrophes and hyphens ("1,000" and "well-known" are one word each). Syllables are
counted by rule, with a small table of exceptions; a number with no letter counts as one. The rules are
approximate, and the counts are exposed so they can be compared with another counter.

Standard library only.
"""

from __future__ import annotations

import math
import re
from collections.abc import Iterable
from dataclasses import dataclass

ABBREVIATIONS = frozenset(("dr.", "mr.", "mrs.", "ms.", "e.g.", "i.e.", "vs.", "approx.", "u.s."))

_END = re.compile(r"[.!?]+(?=[\"')\]\u2019\u201d]*(?:\s|$))")
_WORD = re.compile(r"[^\W_]+(?:[.,'\u2019-][^\W_]+)*")
_LETTERS = re.compile(r"[^a-z]")
_VOWELS = re.compile(r"[aeiouy]+")

# Words the rules get wrong. Lowercase, letters and apostrophes only.
EXCEPTIONS = {
    "anyone": 3,
    "area": 3,
    "aren't": 1,
    "being": 2,
    "can't": 1,
    "couldn't": 2,
    "create": 2,
    "creatinine": 4,
    "didn't": 2,
    "doesn't": 2,
    "don't": 1,
    "everything": 3,
    "fluid": 2,
    "hasn't": 2,
    "haven't": 2,
    "idea": 3,
    "isn't": 2,
    "people": 2,
    "platelet": 2,
    "platelets": 2,
    "quiet": 2,
    "science": 2,
    "something": 2,
    "sometimes": 2,
    "technique": 2,
    "therefore": 2,
    "tongue": 1,
    "unique": 2,
    "wasn't": 2,
    "weren't": 1,
    "won't": 1,
    "wouldn't": 2,
    "shouldn't": 2,
}


@dataclass(frozen=True)
class Counts:
    sentences: int
    words: int
    syllables: int
    polysyllables: int


def _ends_a_sentence(text: str, start: int, end: int) -> bool:
    """Whether the terminator ``text[start:end]`` ends a sentence."""
    if text[start] != ".":
        return True
    before = text[:end].split()
    token = before[-1].lstrip("([\"'\u2018\u201c").lower() if before else ""
    if token in ABBREVIATIONS:
        return False
    if re.search(r"(?:^|[^a-z0-9])m2\.$", token):
        after = text[end:].lstrip(" \n\t\"')]\u2019\u201d")
        if after[:1].islower() or after[:1].isdigit():
            return False
    return True


def sentences(text: str) -> list[str]:
    """The sentences of ``text`` that hold a word."""
    found = []
    begin = 0
    for match in _END.finditer(text):
        if _ends_a_sentence(text, match.start(), match.end()):
            found.append(text[begin : match.end()])
            begin = match.end()
    found.append(text[begin:])
    return [piece for piece in found if _WORD.search(piece)]


def words(text: str) -> list[str]:
    return _WORD.findall(text)


def _rule_count(word: str) -> int:
    """Vowel groups, adjusted for a silent final "e", "-ed" and "-es", and for two vowels said apart."""
    count = len(_VOWELS.findall(word))
    consonant_le = re.search(r"[bcdfgkpstz]le[ds]?$", word) is not None
    silent_e = word.endswith("e") and not word.endswith(("ee", "oe", "ye", "ie", "ue"))
    silent_ed = word.endswith("ed") and len(word) > 3 and word[-3] not in "tdaeiouy"
    silent_es = (
        word.endswith("es")
        and len(word) > 3
        and word[-3] not in "sxzcgaeiouy"
        and not word.endswith(("ches", "shes"))
    )
    if (silent_e or silent_ed or silent_es) and not consonant_le:
        count -= 1
    # Two vowels that are usually said apart: "ra-di-ation", "os-te-o", "ac-tu-al", "bi-opsy", "go-ing".
    count += len(re.findall(r"(?<![tcsx])ia", word))
    count += len(re.findall(r"(?<![tsxcg])io", word))
    count += len(re.findall(r"eo", word))
    count += len(re.findall(r"(?<![qg])ua", word))
    count += len(re.findall(r"[aeou]ing", word))
    return max(count, 1)


def syllables(word: str) -> int:
    """The syllables of one word; a hyphenated word is the sum of its parts."""
    parts = [part for part in re.split(r"[-]", word) if part]
    if len(parts) > 1:
        return sum(syllables(part) for part in parts)
    token = word.lower().replace("\u2019", "'")
    token = token.removesuffix("'s")
    if token in EXCEPTIONS:
        return EXCEPTIONS[token]
    letters = _LETTERS.sub("", token)
    if not letters:
        return 1
    if letters in EXCEPTIONS:
        return EXCEPTIONS[letters]
    return _rule_count(letters)


def counts(text: str) -> Counts:
    found = words(text)
    each = [syllables(word) for word in found]
    return Counts(
        sentences=len(sentences(text)),
        words=len(found),
        syllables=sum(each),
        polysyllables=sum(1 for n in each if n >= 3),
    )


def pooled(texts: Iterable[str]) -> Counts:
    """The counts of several texts, each cut into sentences on its own."""
    all_counts = [counts(text) for text in texts]
    return Counts(
        sum(c.sentences for c in all_counts),
        sum(c.words for c in all_counts),
        sum(c.syllables for c in all_counts),
        sum(c.polysyllables for c in all_counts),
    )


def _not_empty(found: Counts) -> Counts:
    if not found.words or not found.sentences:
        raise ValueError("there is no text to measure: a reading level is never zero for nothing")
    return found


def grade(found: Counts) -> float:
    found = _not_empty(found)
    return 0.39 * found.words / found.sentences + 11.8 * found.syllables / found.words - 15.59


def flesch_kincaid(text: str) -> float:
    return grade(counts(text))


def smog(texts: Iterable[str]) -> float:
    found = _not_empty(pooled(texts))
    return 1.0430 * math.sqrt(found.polysyllables * 30 / found.sentences) + 3.1291
