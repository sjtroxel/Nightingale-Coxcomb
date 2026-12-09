"""Tests that read the real pinned inputs (Phase 1 IMPLEMENTATION doc §10).

CI never runs ``make fetch`` (the TREC file is 46 MB; Phase 1.5 fetches the label file only), so these tests
are **skipped in CI by name, with the reason**, as ``make check`` skips ``doctor``. Locally they never skip: a
missing input fails the test and names ``make fetch``, so a laptop that lacks an input cannot pass quietly.

*Changed 2026-12-08 (Phase 1.5 IMPLEMENTATION doc §12.6):* CI fetches the inputs in ``IN_CI`` (the label
file, ``fetch --only``), so a test that needs only those **runs in CI**, and fails there if one is missing,
exactly as it would locally: the known-answer checks must run on GitHub, not skip. A test that needs anything
else still skips in CI.

*Changed 2026-12-09 (Phase 2 step 1):* CI also fetches the SIGIR trials file (8.6 MB), so the test set's
loader and the extract's missing-pair check run there. NIH's 1.17 GB ``trial_info.json`` is on request
(``on_request`` in the manifest) and CI never fetches it: a test that needs it skips in CI by name, and a
missing one locally fails naming ``fetch --only <id>``, not ``make fetch``.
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
# tests/test_ci_inputs.py. The SIGIR trials file joined the label file on 2026-12-09 (Phase 2).
IN_CI = frozenset({"hf-criterion-labels", "sigir-retrieved-trials"})


def require(*file_ids: str) -> None:
    """Fail unless every named input is present (its checksum is checked on reading); in CI, skip instead
    unless every named input is one CI fetches (``IN_CI``)."""
    entries = {entry.id: entry for entry in fetch.load_manifest(MANIFEST)}
    missing = [file_id for file_id in file_ids if not (RAW / entries[file_id].dest).is_file()]
    if os.environ.get("CI") and not set(file_ids) <= IN_CI:
        pytest.skip("SKIPPED in CI: reads the pinned inputs, which CI does not fetch (Phase 1 §10)")
    if missing:
        # An input on request is not fetched by `make fetch`: name the command that does fetch it.
        commands = sorted({fetch.fetch_command(entries[file_id]) for file_id in missing})
        pytest.fail(f"pinned inputs missing: {missing}. Run {' and '.join(commands)}.")
