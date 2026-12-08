"""The memorization probe's rule: which notes, where to cut, what counts as a match, and what an unprobeable
note does to the summary. ``planning/07`` §11 and §10, Phase 1.5 IMPLEMENTATION doc §10 (D7, decided (a)).

**No note is read in this phase.** The probe runs in Phase 3, after the tag, on the open base model; this
module freezes the three details that decide its result, so none can be chosen after seeing a note.
**Phase 2.5's lock freezes this file**, as part of ``instrument/``.

- **Which notes** (``probe_patients``): the patient IDs sorted, then ``random.Random(SEED).sample(sorted_ids,
  10)``, ``SEED`` the project's analysis seed from ``intervals.py``, on a generator of its own. Returned in
  the order sampled.
- **The first half** (``split_note``): the note as its numbered sentences' texts in order (the numbers are not
  part of the text). Its length is the sum of the sentences' character counts; the cut is **after the first
  sentence at which the running count reaches half**, in integers (``2 * running >= total``). Returns the
  given half and the held-back half. A note that cannot be probed raises ``UnprobeableNote``: fewer than two
  sentences, no characters, a cut that leaves nothing held back, or **a held-back half of fewer than
  ``MATCH_WORDS`` words**, where no continuation could match and the note would count as a no-match it could
  never have been anything but (*changed at Opus's step 4a review, 2026-12-08, his yes*).
- **The match** (``match_continuation``): both texts are first put in Unicode's composed form (NFC), so an
  accented letter typed as a letter and a separate accent mark is the same word as the one-character form
  (*changed at Opus's step 4a review, 2026-12-08, his yes*: a combining mark is not a letter, so the
  decomposed form split the word). Words are maximal runs of letters and digits (``[^\\W_]+``, Unicode:
  ``_`` and punctuation split words, accented letters do not), cut from the text as written and then
  lower-cased, so a character whose lower case is not a letter cannot split a word. A continuation **matches
  if it shares a run of ``MATCH_WORDS`` (10) or more consecutive words with the held-back half, anywhere in
  either** (D7 (a): not only from the held-back half's first word). The held-back half's words run across its
  sentence boundaries. The longest run is returned too, as description.
- **An unprobeable note is reported as not probed, by patient ID** (``summarize_probe``): never replaced by
  another patient and never counted as a no-match. The summary's ``probed`` and ``matched`` counts leave it
  out and ``not_probed`` names it; a result for a patient that was not sampled is refused.

Error messages name patient IDs and counts, never a note's text.

Standard library only (``tests/test_architecture.py``).
"""

from __future__ import annotations

import random
import re
import unicodedata
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Final

from nightingale_coxcomb.instrument.intervals import SEED

PROBE_COUNT: Final = 10
MATCH_WORDS: Final = 10

_WORD: Final = re.compile(r"[^\W_]+")


class MemorizationError(Exception):
    """The probe's inputs do not fit its rule. Names IDs and counts, never a note's text."""


class UnprobeableNote(MemorizationError):
    """A note that cannot be cut into two halves; the probe reports it as not probed."""


# --- which notes ------------------------------------------------------------------


def probe_patients(patient_ids: Iterable[str]) -> tuple[str, ...]:
    """The ``PROBE_COUNT`` patients whose notes are probed, sampled from the sorted IDs at ``SEED``."""
    ids = list(patient_ids)
    if not all(isinstance(patient, str) and patient for patient in ids):
        raise MemorizationError("patient IDs must be non-empty strings")
    repeated = sorted({patient for patient in ids if ids.count(patient) > 1})
    if repeated:
        raise MemorizationError(f"patient IDs repeated: {repeated[:10]}")
    if len(ids) < PROBE_COUNT:
        raise MemorizationError(f"{len(ids)} patient IDs, but {PROBE_COUNT} are needed")
    return tuple(random.Random(SEED).sample(sorted(ids), PROBE_COUNT))


# --- the first half ---------------------------------------------------------------


def split_note(sentences: Sequence[str]) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """(the given half, the held-back half) of a note's sentences, cut as the module docstring says.

    ``UnprobeableNote`` for fewer than two sentences, no characters at all, a cut that leaves nothing
    held back, or a held-back half of fewer than ``MATCH_WORDS`` words (``words``, across its sentences).
    """
    if isinstance(sentences, str) or not all(isinstance(sentence, str) for sentence in sentences):
        raise MemorizationError("a note is a sequence of sentence texts")
    texts = tuple(sentences)
    if len(texts) < 2:
        raise UnprobeableNote(f"a note of {len(texts)} sentence(s) cannot be split in two")
    total = sum(len(sentence) for sentence in texts)
    if total == 0:
        raise UnprobeableNote("a note with no characters cannot be split")
    running = 0
    for index, sentence in enumerate(texts, start=1):
        running += len(sentence)
        if 2 * running >= total:
            given, held_back = texts[:index], texts[index:]
            if not held_back:
                raise UnprobeableNote(
                    f"the cut falls after the last of {len(texts)} sentences: nothing is held back"
                )
            held_words = sum(len(words(sentence)) for sentence in held_back)
            if held_words < MATCH_WORDS:
                raise UnprobeableNote(
                    f"the held-back half has {held_words} words, fewer than the {MATCH_WORDS} a match needs"
                )
            return given, held_back
    raise AssertionError("unreachable: the running count reaches the total")  # pragma: no cover


# --- the match --------------------------------------------------------------------


def words(text: str) -> tuple[str, ...]:
    """The words of ``text`` in composed form (NFC): maximal runs of letters and digits, each lower-cased."""
    return tuple(word.lower() for word in _WORD.findall(unicodedata.normalize("NFC", text)))


@dataclass(frozen=True)
class MatchResult:
    """The longest run of consecutive words shared, and whether it reaches ``MATCH_WORDS``."""

    longest_run: int
    matches: bool

    def __post_init__(self) -> None:
        if type(self.longest_run) is not int or self.longest_run < 0:
            raise MemorizationError("the longest run must be a non-negative int")
        if self.matches is not (self.longest_run >= MATCH_WORDS):
            raise MemorizationError(f"a match is a run of {MATCH_WORDS} words or more, no other")


def _longest_shared_run(a: Sequence[str], b: Sequence[str]) -> int:
    """The longest run of consecutive items that appears in both sequences, anywhere in either."""
    best = 0
    previous = [0] * (len(b) + 1)
    for item in a:
        current = [0] * (len(b) + 1)
        for j, other in enumerate(b, start=1):
            if item == other:
                current[j] = previous[j - 1] + 1
                best = max(best, current[j])
        previous = current
    return best


def match_continuation(continuation: str, held_back: Sequence[str]) -> MatchResult:
    """Does the model's continuation share 10 or more consecutive words with the held-back half?"""
    if not isinstance(continuation, str):
        raise MemorizationError("a continuation is a string")
    if isinstance(held_back, str) or not all(isinstance(sentence, str) for sentence in held_back):
        raise MemorizationError("the held-back half is a sequence of sentence texts")
    held_words = tuple(word for sentence in held_back for word in words(sentence))
    longest = _longest_shared_run(words(continuation), held_words)
    return MatchResult(longest, longest >= MATCH_WORDS)


# --- the summary ------------------------------------------------------------------


@dataclass(frozen=True)
class ProbeEntry:
    """One sampled patient: the match result, or ``None`` when the note could not be probed."""

    patient_id: str
    result: MatchResult | None


@dataclass(frozen=True)
class ProbeSummary:
    """How the probe went, over exactly the ``PROBE_COUNT`` patients sampled, in sampled order.

    ``probed`` and ``matched`` count only the notes that were probed; a note that could not be probed is in
    ``not_probed`` by patient ID and is in no other count: not a match, and not a no-match.
    """

    entries: tuple[ProbeEntry, ...]

    def __post_init__(self) -> None:
        ids = [entry.patient_id for entry in self.entries]
        if len(ids) != PROBE_COUNT or len(set(ids)) != PROBE_COUNT:
            raise MemorizationError(f"a probe summary covers {PROBE_COUNT} distinct patients")

    @property
    def probed(self) -> int:
        return sum(entry.result is not None for entry in self.entries)

    @property
    def matched(self) -> int:
        return sum(entry.result is not None and entry.result.matches for entry in self.entries)

    @property
    def not_probed(self) -> tuple[str, ...]:
        return tuple(entry.patient_id for entry in self.entries if entry.result is None)


def summarize_probe(
    sampled: Sequence[str], results: Mapping[str, MatchResult | None]
) -> ProbeSummary:
    """The summary of the sampled patients' results (``None`` for an unprobeable note), in sampled order.

    Refuses results that are not for exactly the sampled patients: a patient swapped in for an unprobeable
    one, or a sampled patient left out, is an error, never a quiet replacement.
    """
    ids = list(sampled)
    if len(ids) != PROBE_COUNT or len(set(ids)) != PROBE_COUNT:
        raise MemorizationError(f"the sample must be {PROBE_COUNT} distinct patients")
    stray = sorted(set(results) - set(ids))
    absent = [patient for patient in ids if patient not in results]
    if stray or absent:
        raise MemorizationError(
            f"results for patients not sampled: {stray[:10]}; sampled patients with no result: "
            f"{absent[:10]}"
        )
    return ProbeSummary(tuple(ProbeEntry(patient, results[patient]) for patient in ids))
