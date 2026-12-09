"""NIH's ``trial_info.json``: an index of its trials, and one trial read at a time, with no whole-file parse.

The file is 1.17 GB, one JSON object keyed by NCT ID. ``json.loads`` of all of it would build several
gigabytes of Python objects, and the test set needs three trials from it (Phase 2 IMPLEMENTATION doc §5.2).
So the file is read as bytes (``fetch.read_verified`` has already hashed them) and cut at its top-level keys.

**Why the cut is safe.** NIH wrote the file with ``json.dump(..., indent=4)``, so every top-level key sits
on its own line as ``\\n    "NCT<8 digits>": {``. A JSON string cannot hold a raw newline (it is written
as a backslash and an ``n``), so no string value can contain that pattern; and a nested key is indented 8
spaces or more, so it does not match either. The pattern can only be a top-level key. Measured on the real
file 2026-12-09: it starts with ``{`` and a newline and ends with ``}``, a newline and ``}`` (no closing
newline); 448,631 top-level keys, each ``NCT`` and 8 digits, all distinct, every one matching; no other key
at 4 spaces. A file that breaks any of this is **refused**, never half-read: a body that does not start with
``{`` or end with ``}`` (and a newline before it), a key that appears twice, a body with no key, and (*added
2026-12-09, Opus's review*) a top-level key of any other form or with a value that is not an object, or bytes
before the first key.

**What a trial is.** The slice from the value's opening ``{`` to the byte before the next key's leading
newline (for the last key, before the final closing newline and ``}``), its one trailing comma removed.
``json.loads`` of that slice alone, which must be a JSON object. The slice's offset, length and SHA-256 come
back with the record, so a stranger can check the extract against the file.

Standard library only (``tests/test_architecture.py``).
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from typing import Any

# A top-level key and its value's opening brace. The leading newline is part of the match.
_TOP_LEVEL_KEY = re.compile(rb'\n    "(NCT[0-9]{8})": \{')


class TrialInfoError(Exception):
    """The trial file is not in the shape the reader relies on, or a trial cannot be read. Names IDs only."""


@dataclass(frozen=True)
class TrialIndex:
    """Where each top-level key sits in one body.

    ``ids`` is every NCT ID in the file's order; ``key_starts[i]`` is the offset of ``ids[i]``'s leading
    newline, ``value_starts[i]`` the offset of its value's opening brace; ``end`` is the offset of the
    closing newline before the file's last brace; ``size`` is the body's length (``read_trial`` refuses a
    different body).
    """

    ids: tuple[str, ...]
    key_starts: tuple[int, ...]
    value_starts: tuple[int, ...]
    end: int
    size: int
    position: dict[str, int]


@dataclass(frozen=True)
class TrialSlice:
    """One trial as read: its record, and exactly which bytes of the file it came from."""

    nct_id: str
    offset: int
    length: int
    sha256: str
    record: dict[str, Any]


def index(body: bytes) -> TrialIndex:
    """Every top-level key of ``body`` in one pass. Raises TrialInfoError for a body not in NIH's shape."""
    if not body.startswith(b"{"):
        raise TrialInfoError("the trial file does not start with `{`")
    # One closing newline is allowed (this file has none); the last brace must close the top-level object.
    trimmed = len(body) - 1 if body.endswith(b"\n") else len(body)
    if trimmed < 1 or body[trimmed - 1 : trimmed] != b"}":
        raise TrialInfoError("the trial file does not end with `}`")
    end = trimmed - 2
    if end < 0 or body[end : end + 1] != b"\n":
        raise TrialInfoError("the trial file's last `}` is not on its own line")

    ids: list[str] = []
    key_starts: list[int] = []
    value_starts: list[int] = []
    position: dict[str, int] = {}
    for match in _TOP_LEVEL_KEY.finditer(body):
        nct_id = match.group(1).decode("ascii")
        if nct_id in position:
            raise TrialInfoError(f"{nct_id} appears as a top-level key more than once")
        position[nct_id] = len(ids)
        ids.append(nct_id)
        key_starts.append(match.start())
        value_starts.append(match.end() - 1)
    if not ids:
        raise TrialInfoError("the trial file holds no top-level key of the form NCT and 8 digits")
    # Added 2026-12-09 (Opus's review of step 1): every line at 4 spaces that opens a string is a top-level
    # key in indented JSON, so their count must equal the matches. Otherwise a key of another form, or one
    # whose value is not an object, would be skipped without a word and its bytes folded into the trial
    # before it.
    if body.count(b'\n    "') != len(ids):
        raise TrialInfoError(
            "the trial file has a top-level key that is not NCT and 8 digits with an object value"
        )
    if key_starts[0] != 1:
        raise TrialInfoError("the trial file has bytes between its opening `{` and its first key")
    if key_starts[-1] >= end:
        raise TrialInfoError("the trial file's last key comes after its closing brace")
    return TrialIndex(tuple(ids), tuple(key_starts), tuple(value_starts), end, len(body), position)


def read_trial(body: bytes, trials: TrialIndex, nct_id: str) -> TrialSlice:
    """One trial: its slice parsed alone, with the slice's offset, length and SHA-256."""
    if len(body) != trials.size:
        raise TrialInfoError("this body is not the one the index was made from")
    if nct_id not in trials.position:
        raise TrialInfoError(f"{nct_id} is not a top-level key of the trial file")
    at = trials.position[nct_id]
    start = trials.value_starts[at]
    stop = trials.key_starts[at + 1] if at + 1 < len(trials.ids) else trials.end
    chunk = body[start:stop]
    if chunk.endswith(b","):
        chunk = chunk[:-1]
    try:
        record = json.loads(chunk.decode("utf-8"))
    except (ValueError, RecursionError) as error:
        raise TrialInfoError(
            f"{nct_id}: its slice is not valid UTF-8 JSON ({type(error).__name__})"
        ) from error
    if not isinstance(record, dict):
        raise TrialInfoError(f"{nct_id}: its value is not a JSON object")
    return TrialSlice(nct_id, start, len(chunk), hashlib.sha256(chunk).hexdigest(), record)
