"""The family demo's code (Phase 5 Part A IMPLEMENTATION doc §4.2).

Standard library only, except ``stories.py``, which reads Punkt through ``instrument/sentences.py``. Nothing
here calls a model, and nothing under ``instrument/`` is changed, so the locks stay green.

Every refusal is a ``DemoError``: the command prints it on stderr and exits non-zero, with no traceback.
Messages name the study or story and the field, never a trial's or a story's text.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

# The demo's folder, relative to the repository root (every command is run from there).
DEMO_DIR = Path("demo")


class DemoError(Exception):
    """A check refused: nothing is guessed, and nothing more is written."""


def to_json_bytes(value: Any) -> bytes:
    """The one way this package writes JSON: stable bytes for the same value."""
    return (json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")


def draw_value(*parts: object) -> str:
    """The seeded draw: SHA-256 of the parts joined by ``:``. Not ``random``, whose output is not promised."""
    return hashlib.sha256(":".join(str(part) for part in parts).encode("utf-8")).hexdigest()
