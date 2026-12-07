"""The parser: one saved reply to one matching call, as one answer per criterion, each with its kind.

**What it is for.** A model's reply to one call (one patient, one trial, inclusion or exclusion) is
supposed to be a JSON object in NIH's format, one entry per criterion number: ``{"0": [reasoning, [sentence
ids], label], ...}``. Real replies are messier: text around the JSON, a code fence, an example object before
the real one, a reply cut off at ``max_tokens``, a refusal, a wrong label, or no reply at all.
``planning/07`` §6.1 says how each counts, and Phase 1.5's scorer counts the kinds this module returns.

**It reads saved records only**, as plain dicts loaded from JSON, never a live reply and never an SDK or
pydantic object. So ``instrument/`` stays free of ``run/`` (``tests/test_architecture.py``) and this file is
standard library plus the request builder's ``Kind``.

**It never repairs anything.** No backtick stripping (NIH strips backticks and the word ``json``; this scan
finds the object inside a fence instead), no trailing-comma fixing, no key renumbering.

**The rules, in brief** (``planning/07`` §6.1; Phase 1 IMPLEMENTATION doc §8):

1. The stop comes first: ``no reply``, then ``refused``, then ``cut off``, each for every criterion, **even if
   the text holds a complete valid object** (a refusal is the arm's answer and is never retried; a cut-off
   reply is wrong whatever it managed to write).
2. Otherwise the object is found: at each ``{`` the text is decoded with ``json.JSONDecoder.raw_decode``. A
   decoded dict is a *candidate* if its keys are a non-empty subset of the call's criterion numbers (or it is
   exactly ``{}`` when the call has no criteria). Candidates nested inside another candidate are dropped; of
   the rest, the one that starts last is taken, so an example object before the real one loses. None: the call
   is ``unparseable``. A position where decoding fails for any reason (malformed JSON, an integer literal over
   Python's 4,300-digit limit, nesting deep enough to raise ``RecursionError``) yields no candidate and the
   scan moves on: a small model in a repetition loop can write any of these, and none may crash the parser.
   This repairs nothing.
3. Per criterion: absent from the object is ``missing``; a value that is not a list of exactly three whose
   third element is a string, or whose normalized label is outside the call's own four, is ``invalid label``
   (the other type's label counts as invalid, and there are no synonyms); else ``ok``.

**Corrected 2026-12-07 (his decision, before this was built):** the first draft of the rule took the object
whose keys were *exactly* the call's criterion numbers. That made the ``missing`` kind impossible, since a
reply that skipped one criterion would have been ``unparseable``, wrong on every criterion instead of one. A
subset keeps ``missing`` real, and a key outside the set (a 1-indexed reply) still disqualifies the object.

**Phase 2.5's lock freezes this file**, as part of ``instrument/``: every rule here changes scores, so a
change after the lock is a new instrument, not an edit.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import Any, Literal

from nightingale_coxcomb.instrument.request_builder import KINDS, Kind

Stop = Literal["end", "cut off", "refused", "no reply"]
CallOutcome = Literal["ok", "unparseable", "cut off", "refused", "no reply"]
Status = Literal["ok", "missing", "invalid label", "unparseable", "cut off", "refused", "no reply"]

# Copied from NIH's prompt (benchmark/prompts/matching-v1/system-*.txt); a test reads the files and compares.
LABELS: Mapping[Kind, frozenset[str]] = MappingProxyType(
    {
        "inclusion": frozenset(
            {"not applicable", "not enough information", "included", "not included"}
        ),
        "exclusion": frozenset(
            {"not applicable", "not enough information", "excluded", "not excluded"}
        ),
    }
)


class UnknownStop(Exception):
    """A saved reply stopped for a reason the doc did not plan for.

    We never send stop sequences or tools, so another value means something unexpected; a person decides how
    it counts. Guessing a mapping here would be choosing an answer.
    """


# --- the view of a saved reply -----------------------------------------------


@dataclass(frozen=True)
class ReplyView:
    """What the parser needs from a saved reply: its text, and why it stopped."""

    text: str
    stop: Stop


NO_REPLY = ReplyView("", "no reply")

_ANTHROPIC_STOPS: Mapping[str, Stop] = MappingProxyType(
    {"end_turn": "end", "max_tokens": "cut off", "refusal": "refused"}
)
_OLLAMA_STOPS: Mapping[str, Stop] = MappingProxyType({"stop": "end", "length": "cut off"})


def anthropic_view(message: Mapping[str, Any]) -> ReplyView:
    """The view of a saved Messages API message: its text blocks joined, and its stop reason."""
    reason = message.get("stop_reason")
    if not isinstance(reason, str) or reason not in _ANTHROPIC_STOPS:
        raise UnknownStop(f"unknown Anthropic stop_reason: {reason!r}")
    text = "".join(block["text"] for block in message["content"] if block.get("type") == "text")
    return ReplyView(text, _ANTHROPIC_STOPS[reason])


def ollama_view(response: Mapping[str, Any]) -> ReplyView:
    """The view of a saved Ollama ``/api/chat`` response: its message content, and its done reason."""
    reason = response.get("done_reason")
    if not isinstance(reason, str) or reason not in _OLLAMA_STOPS:
        raise UnknownStop(f"unknown Ollama done_reason: {reason!r}")
    return ReplyView(response["message"]["content"], _OLLAMA_STOPS[reason])


# --- labels ------------------------------------------------------------------


def normalize_label(label: str) -> str:
    """Lower-case, outer whitespace trimmed, every inner run of whitespace collapsed to one space."""
    return " ".join(label.lower().split())


# --- the result --------------------------------------------------------------


@dataclass(frozen=True)
class CriterionAnswer:
    number: str  # "0", "1", ...
    status: Status
    label: str | None  # the normalized label when status is "ok", else None
    raw: Any  # the value as found in the taken object, or None


@dataclass(frozen=True)
class ParsedCall:
    """One call's outcome, its answers, and a diagnostic count that changes no score.

    ``candidates`` is how many candidate objects were left after the nested filter: ``None`` when the stop
    decided before any scan (cut off, refused, no reply), ``0`` when the call is unparseable.

    Why it exists: under the subset rule, a reply that writes the full object and then a one-criterion
    fragment after it has the fragment taken (it starts last) and the other criteria ``missing``. That is the
    rule as decided (2026-12-07). This count lets Phase 1.5 and the pilot show how often more than one
    candidate appeared, before Phase 2.5's lock freezes the rule.
    """

    outcome: CallOutcome
    answers: tuple[CriterionAnswer, ...]  # exactly one per criterion number, in number order
    candidates: int | None


# --- finding the object ------------------------------------------------------


@dataclass(frozen=True)
class _Candidate:
    start: int
    end: int
    value: dict[str, Any]


def _is_candidate(value: Any, numbers: frozenset[str]) -> bool:
    if not isinstance(value, dict):
        return False
    if not numbers:
        return value == {}
    return bool(value) and set(value) <= numbers


def _find_object(text: str, numbers: frozenset[str]) -> tuple[dict[str, Any] | None, int]:
    """The object the call's answers are read from (or None), and how many candidates were left.

    Nothing is repaired. A position that cannot be decoded yields no candidate: ``ValueError`` covers
    ``JSONDecodeError`` and Python's integer-literal digit limit, and ``RecursionError`` covers nesting too
    deep for the decoder (both checked 2026-12-07 on Python 3.13).
    """
    decoder = json.JSONDecoder()
    candidates: list[_Candidate] = []
    start = text.find("{")
    while start != -1:
        try:
            value, end = decoder.raw_decode(text, start)
        except (ValueError, RecursionError):
            pass
        else:
            if _is_candidate(value, numbers):
                candidates.append(_Candidate(start, end, value))
        start = text.find("{", start + 1)
    outermost = [
        c for c in candidates if not any(o.start < c.start and c.end <= o.end for o in candidates)
    ]
    if not outermost:
        return None, 0
    return max(outermost, key=lambda c: c.start).value, len(outermost)


def _read_label(value: Any, allowed: frozenset[str]) -> str | None:
    """The normalized label if the value is NIH's shape with a label of the call's own set, else None."""
    if not (isinstance(value, list) and len(value) == 3 and isinstance(value[2], str)):
        return None
    label = normalize_label(value[2])
    return label if label in allowed else None


def parse(view: ReplyView, *, kind: Kind, criterion_count: int) -> ParsedCall:
    """One saved reply, read for one call: its outcome, and one answer per criterion number, in order."""
    if criterion_count < 0:
        raise ValueError(f"criterion_count must not be negative: {criterion_count}")
    if kind not in KINDS:
        raise ValueError(f"unknown kind: {kind!r}")
    numbers = tuple(str(number) for number in range(criterion_count))

    # 1-3: the stop decides first, whatever the text holds.
    if view.stop in ("no reply", "refused", "cut off"):
        return ParsedCall(
            view.stop, tuple(CriterionAnswer(n, view.stop, None, None) for n in numbers), None
        )

    # 4: no object.
    taken, candidates = _find_object(view.text, frozenset(numbers))
    if taken is None:
        return ParsedCall(
            "unparseable",
            tuple(CriterionAnswer(n, "unparseable", None, None) for n in numbers),
            0,
        )

    # 5: per criterion.
    allowed = LABELS[kind]
    answers: list[CriterionAnswer] = []
    for number in numbers:
        if number not in taken:
            answers.append(CriterionAnswer(number, "missing", None, None))
            continue
        raw = taken[number]
        label = _read_label(raw, allowed)
        if label is not None:
            answers.append(CriterionAnswer(number, "ok", label, raw))
        else:
            answers.append(CriterionAnswer(number, "invalid label", None, raw))
    return ParsedCall("ok", tuple(answers), candidates)
