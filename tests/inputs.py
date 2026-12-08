"""Tests that read the real pinned inputs (Phase 1 IMPLEMENTATION doc §10).

CI never runs ``make fetch`` (the TREC file is 46 MB; Phase 1.5 fetches the label file only), so these tests
are **skipped in CI by name, with the reason**, as ``make check`` skips ``doctor``. Locally they never skip: a
missing input fails the test and names ``make fetch``, so a laptop that lacks an input cannot pass quietly.

*Changed 2026-12-08 (Phase 1.5 IMPLEMENTATION doc §12.6):* CI fetches the inputs in ``IN_CI`` (the label
file, ``fetch --only``), so a test that needs only those **runs in CI**, and fails there if one is missing,
exactly as it would locally: the known-answer checks must run on GitHub, not skip. A test that needs anything
else still skips in CI.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from nightingale_coxcomb import fetch

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / fetch.MANIFEST
RAW = ROOT / fetch.RAW

# The inputs CI fetches (`.github/workflows/ci.yml`: `fetch --only` names each). Kept equal to the workflow by
# tests/test_ci_inputs.py.
IN_CI = frozenset({"hf-criterion-labels"})


def require(*file_ids: str) -> None:
    """Fail unless every named input is present (its checksum is checked on reading); in CI, skip instead
    unless every named input is one CI fetches (``IN_CI``)."""
    entries = {entry.id: entry for entry in fetch.load_manifest(MANIFEST)}
    missing = [file_id for file_id in file_ids if not (RAW / entries[file_id].dest).is_file()]
    if os.environ.get("CI") and not set(file_ids) <= IN_CI:
        pytest.skip("SKIPPED in CI: reads the pinned inputs, which CI does not fetch (Phase 1 §10)")
    if missing:
        pytest.fail(f"pinned inputs missing: {missing}. Run `make fetch`.")
