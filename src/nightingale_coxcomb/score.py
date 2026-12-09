"""``python -m nightingale_coxcomb.score write|check``: the two committed result files and their check.

Phase 1.5 IMPLEMENTATION doc §11. This is the only module that touches files for the results: it reads the
label file (through ``labels.load_labels``, checked against the manifest), the exclusion list and the
instrument's source, hands the shapes to ``instrument/`` to score and to ``instrument/results.py`` to write,
and writes or compares the bytes. It imports ``instrument/`` and ``fetch`` only, never ``run/`` (§3).

**What it builds**, the same way for both modes: the label file's judgments with the exclusion list applied
(``exclusions-v2.toml``: 959 of 1,015, since Phase 2 step 3c; v1's 1,013 stays on disk and the instrument's
reference tests); the one set of seeded patient re-draws over their patients (the same 53, since each keeps at
least 3 judgments); NIH's saved GPT-4 answers scored on the 959 (the figures that sit beside every later
result) and on all 1,015 (the figures as NIH published them); the constant-per-type floor on the 959;
``compare`` over GPT-4 alone (the primaries absent, their missing IDs named: the "absent, named" path on real
data); and the SHA-256 of every ``.py`` file directly in ``instrument/``, so a published number is tied to the
exact code that made it (D3).

- ``write`` writes ``benchmark/results/reference-gpt4.json`` and ``web/src/data/page.json`` (``make score``),
  creating their folders, and prints each path with its byte count.
- ``check`` builds the same bytes **in memory** and compares them with the committed files (``make
  score-check``, inside ``make check`` and so in CI). A file that is missing, or differs in any byte, fails
  with its path and the first differing line, and says to run ``make score`` and commit the result. Each
  match prints one line, then one line with the elapsed seconds, to the terminal only and never into a file.

**The consequence, on purpose (D3):** any edit to any file in ``instrument/`` changes a hash, so ``make
check`` fails until ``make score`` is run and the result committed. That is a stale file failing CI, not a
bug.

**Exit codes:** 0 everything matches or was written; 1 a check failed (a committed file missing or different,
or an input missing, mismatched or malformed); 2 a usage error (argparse). The paths are parameters of
``Paths``, with the real ones as defaults, so a test never writes into the repo.

Standard library only for its own imports (``tests/test_architecture.py``).
"""

from __future__ import annotations

import argparse
import hashlib
import re
import sys
import time
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from nightingale_coxcomb import fetch
from nightingale_coxcomb.instrument.analysis import AnalysisError, analyse, floor_predictions
from nightingale_coxcomb.instrument.comparisons import (
    GPT4,
    ComparisonError,
    accuracy_counts,
    compare,
)
from nightingale_coxcomb.instrument.exclusions import (
    EXCLUSIONS_V2,
    ExclusionError,
    apply,
    load_exclusions,
)
from nightingale_coxcomb.instrument.intervals import (
    ALPHA_95,
    IntervalError,
    interval,
    make_redraws,
)
from nightingale_coxcomb.instrument.labels import LABELS_ID, LabelFileError, load_labels
from nightingale_coxcomb.instrument.results import (
    ArmResult,
    Identities,
    ResultsError,
    page_bytes,
    reference_bytes,
)
from nightingale_coxcomb.instrument.scorer import ScoringError, score

EXIT_OK = 0
EXIT_FAILED = 1
EXIT_USAGE = 2  # argparse's own code for a usage error

INSTRUMENT_DIR = Path(__file__).resolve().parent / "instrument"
REFERENCE = Path("benchmark/results/reference-gpt4.json")
PAGE = Path("web/src/data/page.json")

_REVISION = re.compile(r"/resolve/([0-9a-f]{40})/")


class ScoreError(Exception):
    """An input does not fit what the scorer needs. Names IDs, paths and numbers, never text."""


# Every way the inputs or the figures can be refused, each naming IDs and numbers and never text. Anything not
# listed is a bug and is left to raise.
_EXPECTED = (
    OSError,
    fetch.CheckFailed,
    fetch.ManifestError,
    LabelFileError,
    ExclusionError,
    ScoringError,
    AnalysisError,
    ComparisonError,
    IntervalError,
    ResultsError,
    ScoreError,
)


@dataclass(frozen=True)
class Paths:
    """Every file ``score`` reads or writes. The defaults are the real ones, relative to the repo root."""

    manifest: Path = fetch.MANIFEST
    raw: Path = fetch.RAW
    exclusions: Path = EXCLUSIONS_V2
    instrument_dir: Path = INSTRUMENT_DIR
    reference: Path = REFERENCE
    page: Path = PAGE


@dataclass(frozen=True)
class Built:
    """The two files' bytes, as the scorer produces them."""

    reference: bytes
    page: bytes


# --- what is read ------------------------------------------------------------------


def revision_of(url: str, file_id: str = LABELS_ID) -> str:
    """The 40-hex revision in a Hugging Face ``/resolve/<revision>/`` URL; a URL without one is refused."""
    found = _REVISION.findall(url)
    if len(found) != 1:
        raise ScoreError(
            f"the manifest URL for {file_id} has no single /resolve/<40 hex>/ revision"
        )
    return str(found[0])


def instrument_hashes(directory: Path) -> dict[str, str]:
    """The SHA-256 of each ``.py`` file directly in ``directory``, keyed ``instrument/<name>.py``."""
    files = sorted(path for path in directory.glob("*.py") if path.is_file())
    if not files:
        raise ScoreError(f"no instrument source files in {directory}")
    return {
        f"instrument/{path.name}": hashlib.sha256(path.read_bytes()).hexdigest() for path in files
    }


def _label_url(manifest: Path) -> str:
    for entry in fetch.load_manifest(manifest):
        if entry.id == LABELS_ID:
            return entry.url
    raise ScoreError(f"no input with id {LABELS_ID!r} in {manifest}")


# --- the build ---------------------------------------------------------------------


def build(paths: Paths | None = None) -> Built:
    """Score NIH's saved GPT-4 answers and return both files' bytes. Reads files; writes nothing."""
    paths = paths or Paths()
    data = load_labels(paths.manifest, paths.raw)
    applied = apply(data.judgments, load_exclusions(paths.exclusions))

    kept_ids = {judgment.annotation_id for judgment in applied.kept}
    scored_kept = score(applied.kept, [p for p in data.gpt4 if p.annotation_id in kept_ids])
    scored_all = score(data.judgments, data.gpt4)

    # One set of re-draws serves every figure on both N: the same 53 patients (every one keeps at least 3
    # judgments under v2; tests/test_score.py pins it).
    redraws = make_redraws({judgment.patient_id for judgment in applied.kept})
    kept_figures = analyse(scored_kept, redraws)
    all_figures = analyse(scored_all, redraws)
    floor = interval(
        accuracy_counts(score(applied.kept, floor_predictions(applied.kept)), redraws),
        redraws,
        ALPHA_95,
    )
    comparisons = compare({GPT4: scored_kept}, redraws)

    identities = Identities(
        labels_id=LABELS_ID,
        labels_revision=revision_of(_label_url(paths.manifest)),
        labels_sha256=data.sha256,
        instrument=instrument_hashes(paths.instrument_dir),
    )
    return Built(
        reference=reference_bytes(
            identities,
            applied,
            redraws,
            {GPT4: ArmResult(kept_figures)},
            floor,
            comparisons,
            as_published=all_figures,
        ),
        page=page_bytes(identities, applied, all_figures, kept_figures),
    )


# --- the modes ---------------------------------------------------------------------


def first_difference(expected: bytes, found: bytes) -> int:
    """The 1-based number of the first line on which the two differ (or where one ends early)."""
    a, b = expected.split(b"\n"), found.split(b"\n")
    for number, (left, right) in enumerate(zip(a, b, strict=False), start=1):
        if left != right:
            return number
    return min(len(a), len(b)) + 1


def run_write(paths: Paths) -> int:
    built = build(paths)
    for path, body in ((paths.reference, built.reference), (paths.page, built.page)):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
        print(f"score: wrote {path} ({len(body):,} bytes)")
    return EXIT_OK


def run_check(paths: Paths) -> int:
    started = time.perf_counter()
    built = build(paths)
    failed = False
    for path, body in ((paths.reference, built.reference), (paths.page, built.page)):
        try:
            committed = path.read_bytes()
        except OSError as error:
            print(
                f"score-check FAILED: {path} cannot be read ({type(error).__name__}): "
                "run `make score` and commit the result",
                file=sys.stderr,
            )
            failed = True
            continue
        if committed != body:
            print(
                f"score-check FAILED: {path} differs from what the scorer produces, first at line "
                f"{first_difference(body, committed)}: run `make score` and commit the result",
                file=sys.stderr,
            )
            failed = True
            continue
        print(f"score-check: {path} matches ({len(body):,} bytes)")
    print(f"score-check: {time.perf_counter() - started:.2f} s")
    return EXIT_FAILED if failed else EXIT_OK


def main(argv: Sequence[str] | None = None, paths: Paths | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m nightingale_coxcomb.score",
        description="Re-score NIH's saved GPT-4 answers: write the committed result files, or check them.",
    )
    parser.add_argument("mode", choices=["write", "check"])
    args = parser.parse_args(argv)
    paths = paths or Paths()
    try:
        return run_write(paths) if args.mode == "write" else run_check(paths)
    except _EXPECTED as error:
        print(f"score {args.mode} FAILED: {error}", file=sys.stderr)
        return EXIT_FAILED


if __name__ == "__main__":
    sys.exit(main())
