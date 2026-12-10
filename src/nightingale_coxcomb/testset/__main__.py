"""``python -m nightingale_coxcomb.testset extract-trials | check-trials | build | check``: the test set.

- ``extract-trials``: find the label pairs the SIGIR file lacks, read the trials absent from the whole file
  out of ``trial_info.json``, and write ``benchmark/testset/trials-from-trial-info-v1.json`` once (it
  refuses to overwrite).
- ``check-trials``: prove the committed extract equals ``trial_info.json``: every slice's bytes and
  SHA-256, every record, and the source hash.

- ``align-sheet`` (``make align-sheet``): place every label row by the alignment rules (§7.1), and write the
  review sheet ``docs/phases/evidence/phase-2/alignment-review.md`` once; it prints counts, the sheet's size
  and SHA-256, never a text. It refuses if the sheet exists (he fills it in).
- ``align-status`` (``make align-status``): read the sheet back, refusing unless nothing but an answer line
  changed, and print how many answers there are of each kind (his read, the sample and the rest of A
  apart), what is kept on the answers so far, and any two judgments matched onto one numbered criterion
  (exit 1). Never a reason.

- ``align-map`` (``make align-map``): read the answered sheet and write
  ``benchmark/alignment/alignment-v1.jsonl`` and ``benchmark/exclusions/exclusions-v2.toml`` once (it refuses
  if either exists, before any input is read); it prints counts, each file's size and SHA-256, never a text
  or a reason. It refuses a blank answer line or a collision.
- ``align-check`` (``make align-check``, inside ``make check``): rebuild both in memory from the committed
  sheet and compare them byte for byte with the committed files, naming the file and the first differing line
  number.

- ``build`` (``make testset``): build the 210 calls and write ``benchmark/testset/testset-v1.jsonl`` and
  ``testset-v1.toml`` once (it refuses to overwrite either, before writing anything).
- ``check`` (``make testset-check``): rebuild both in memory and compare them byte for byte with the committed
  ones, naming the file and the first differing line number. ``check --with-trial-info`` also runs
  ``check-trials``' work (the extract against ``trial_info.json``): Phase 2 §13 item 1's proof, run once
  locally, never in CI.

- ``count-local`` (``make count-local``): count every test prompt and every TREC 2021 prompt in Qwen3.5-4B's
  own tokenizer, calibrated against the saved bake-off runs, and write
  ``docs/phases/evidence/phase-2/local-token-counts.json`` once (it refuses if the file exists, before reading
  anything; a calibration whose difference is not one constant writes nothing and prints the pattern).
  ``count-local --check`` recomputes in memory and compares byte for byte (local only: the tokenizer and the
  TREC inputs are not fetched in CI). It sends nothing to any model and prints counts and request IDs only.
  See ``testset/tokens.py``.

``extract-trials`` and ``check-trials`` read ``trial_info.json`` through ``fetch.read_verified``, so it must
be present and match the manifest (``fetch --only nih-trial-info`` puts it there; it is 1.17 GB and on
request); ``build`` and ``check`` never read it. All four print counts, IDs, offsets, lengths, sizes and
hashes, never a
note, a criterion, a trial's text or a line of the test set.

Exit codes, as ``fetch.py``'s: 0 done or every check passed; 1 a check failed (or a trial is not in the
file; for ``align-status``, the sheet was changed outside an answer line, an answer does not parse, or two
judgments are matched onto one numbered criterion; for ``align-map``, a blank answer or a collision; for
``align-check``, a committed map file differs from the rebuild; for ``count-local``, the calibration's
difference is not one constant, or ``--check`` finds the evidence differs); 2 it could not run (an input
missing or changed, the extract already there, the sheet already there or missing, a map file already
there for ``align-map`` or missing for ``align-check``, the evidence already there for ``count-local`` or
missing for ``--check``).
"""

from __future__ import annotations

import argparse
import hashlib
import sys
from collections.abc import Sequence
from pathlib import Path

from nightingale_coxcomb import fetch
from nightingale_coxcomb.instrument import request_builder as rb
from nightingale_coxcomb.instrument.sentences import NumberingError
from nightingale_coxcomb.testset import align, criteria, notes, tokens
from nightingale_coxcomb.testset import build as builder
from nightingale_coxcomb.testset.extract import (
    EXTRACT_PATH,
    TRIAL_INFO_ID,
    ExtractError,
    check_extract,
    missing_pairs,
    write_extract,
)
from nightingale_coxcomb.testset.sources import SigirFileError, load_sigir_trials
from nightingale_coxcomb.testset.trial_info import TrialInfoError, TrialSlice, index, read_trial

EXIT_OK = fetch.EXIT_OK
EXIT_FAILED = fetch.EXIT_MISMATCH
EXIT_ERROR = fetch.EXIT_ERROR


def _extract_trials(manifest: Path, raw: Path, target: Path) -> int:
    label_pairs = criteria.load_criteria(manifest, raw).pairs()
    sigir = load_sigir_trials(manifest, raw)
    missing = missing_pairs(label_pairs, sigir)
    print(
        f"extract-trials: {len(label_pairs)} label pairs; {len(missing.pairs)} with no record in their patient's "
        f"SIGIR list; {len(missing.absent_trials)} trials absent from the whole SIGIR file"
    )
    for patient, trial in missing.pairs:
        print(f"  pair {patient} / {trial}")
    if not missing.absent_trials:
        print("extract-trials: no trial is absent, so there is nothing to extract", file=sys.stderr)
        return EXIT_FAILED
    if target.exists():
        # Checked before the 1.17 GB read, so a second run costs nothing.
        print(
            f"extract-trials COULD NOT RUN: {target} exists; it is write-once (a change is -v2)",
            file=sys.stderr,
        )
        return EXIT_ERROR

    body, entry = fetch.read_verified(TRIAL_INFO_ID, manifest, raw)
    trials = index(body)
    print(f"extract-trials: indexed {len(trials.ids):,} top-level keys in {len(body):,} bytes")
    slices: list[TrialSlice] = []
    for nct_id in missing.absent_trials:
        try:
            found = read_trial(body, trials, nct_id)
        except TrialInfoError as error:
            print(f"extract-trials FAILED: {error}", file=sys.stderr)
            return EXIT_FAILED
        slices.append(found)
        print(
            f"  {nct_id}  offset {found.offset:,}  length {found.length:,}  sha256 {found.sha256}"
        )
    write_extract(target, entry.sha256, slices)
    print(f"extract-trials: wrote {target} ({len(slices)} trials)")
    return EXIT_OK


def _check_trials(manifest: Path, raw: Path, target: Path) -> int:
    body, entry = fetch.read_verified(TRIAL_INFO_ID, manifest, raw)
    trials = index(body)
    extract = check_extract(target, body, trials, entry.sha256)
    print(f"check-trials: indexed {len(trials.ids):,} top-level keys in {len(body):,} bytes")
    for listed in extract.trials:
        print(
            f"  {listed.nct_id}  offset {listed.offset:,}  length {listed.length:,}  sha256 {listed.sha256}"
        )
    print(
        f"check-trials: {target}: {len(extract.trials)} trials, every slice, hash and record equals the file's"
    )
    return EXIT_OK


def _build(manifest: Path, raw: Path, extract: Path, directory: Path) -> int:
    built = builder.write(builder.load_inputs(manifest, raw, extract), directory)
    for line in builder.summary(built):
        print(f"build: {line}")
    print(f"build: wrote {directory / builder.JSONL_NAME} and {directory / builder.TOML_NAME}")
    return EXIT_OK


def _check(manifest: Path, raw: Path, extract: Path, directory: Path) -> int:
    built = builder.check(builder.load_inputs(manifest, raw, extract), directory)
    for line in builder.summary(built):
        print(f"check: {line}")
    print(
        f"check: {directory / builder.JSONL_NAME} and {directory / builder.TOML_NAME} equal the rebuild"
    )
    return EXIT_OK


def _align_sheet(manifest: Path, raw: Path, extract: Path, sheet: Path, v1: Path) -> int:
    if sheet.exists():
        # Checked before any input is read, so a second run costs nothing and cannot touch his answers.
        print(
            f"align-sheet COULD NOT RUN: {sheet} exists; it is write-once, because he fills it in",
            file=sys.stderr,
        )
        return EXIT_ERROR
    alignment = align.align(builder.load_inputs(manifest, raw, extract), align.load_v1(v1))
    body = align.write_sheet(alignment, sheet)
    for line in align.summary_lines(align.summarize(alignment)):
        print(f"align-sheet: {line}")
    print(f"align-sheet: wrote {align.file_summary(body, sheet)}")
    return EXIT_OK


def _align_status(manifest: Path, raw: Path, extract: Path, sheet: Path, v1: Path) -> int:
    alignment = align.align(builder.load_inputs(manifest, raw, extract), align.load_v1(v1))
    answers = align.read_sheet_file(alignment, sheet)
    for line in align.status_lines(answers, alignment):
        print(f"align-status: {line}")
    print(
        f"align-status: {sheet} reads back: nothing but its answer lines differs from the regeneration"
    )
    # Two judgments matched onto one numbered criterion (§7.6) fail the status, after they are printed.
    return EXIT_FAILED if align.collisions(alignment, answers) else EXIT_OK


def _map_files(
    manifest: Path, raw: Path, extract: Path, sheet: Path, v1: Path
) -> tuple[align.Alignment, align.MapFiles]:
    """The alignment from the inputs, the answers from the sheet, and both files' bytes. Writes nothing."""
    first = align.load_v1(v1)
    alignment = align.align(builder.load_inputs(manifest, raw, extract), first)
    answers = align.read_sheet_file(alignment, sheet)
    return alignment, align.build_files(alignment, answers, first)


def _file_line(body: bytes, path: Path) -> str:
    return align.file_summary(body, path)


def _align_map(
    manifest: Path,
    raw: Path,
    extract: Path,
    sheet: Path,
    v1: Path,
    map_path: Path,
    exclusions_path: Path,
) -> int:
    existing = [path for path in (map_path, exclusions_path) if path.exists()]
    if existing:
        # Checked before any input is read, so a second run costs nothing and replaces nothing.
        print(
            f"align-map COULD NOT RUN: {', '.join(str(path) for path in existing)} exists; the map and "
            "the second exclusion list are write-once (a change is the next version of each)",
            file=sys.stderr,
        )
        return EXIT_ERROR
    alignment, files = _map_files(manifest, raw, extract, sheet, v1)
    align.write_map_files(files, map_path, exclusions_path)
    for line in align.map_summary_lines(files, alignment):
        print(f"align-map: {line}")
    print(f"align-map: wrote {_file_line(files.map_body, map_path)}")
    print(f"align-map: wrote {_file_line(files.exclusions_body, exclusions_path)}")
    return EXIT_OK


def _align_check(
    manifest: Path,
    raw: Path,
    extract: Path,
    sheet: Path,
    v1: Path,
    map_path: Path,
    exclusions_path: Path,
) -> int:
    alignment, files = _map_files(manifest, raw, extract, sheet, v1)
    align.check_map_files(files, map_path, exclusions_path)
    for line in align.map_summary_lines(files, alignment):
        print(f"align-check: {line}")
    print(f"align-check: {map_path} and {exclusions_path} equal the rebuild from {sheet}")
    return EXIT_OK


def _count_local(paths: tokens.Paths, *, check: bool) -> int:
    """Count the prompts and write the evidence once, or (``check``) recompute and compare it."""
    run = tokens.check if check else tokens.write
    document = run(paths)
    prefix = "count-local --check" if check else "count-local"
    for line in tokens.headline_lines(document):
        print(f"{prefix}: {line}")
    if check:
        print(f"{prefix}: {paths.evidence} equals the recomputation, byte for byte")
    else:
        body = paths.evidence.read_bytes()
        print(
            f"{prefix}: wrote {paths.evidence} ({len(body):,} bytes, "
            f"sha256 {hashlib.sha256(body).hexdigest()})"
        )
    return EXIT_OK


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m nightingale_coxcomb.testset",
        description="Build and check the test set; extract and check the trials the SIGIR file lacks.",
    )
    parser.add_argument(
        "mode",
        choices=[
            "extract-trials",
            "check-trials",
            "build",
            "check",
            "align-sheet",
            "align-status",
            "align-map",
            "align-check",
            "count-local",
        ],
    )
    parser.add_argument("--manifest", type=Path, default=fetch.MANIFEST)
    parser.add_argument("--raw", type=Path, default=fetch.RAW)
    parser.add_argument("--extract", type=Path, default=EXTRACT_PATH)
    parser.add_argument(
        "--out", type=Path, default=builder.TESTSET_DIR, help="build and check only"
    )
    parser.add_argument("--sheet", type=Path, default=align.SHEET_PATH, help="the align modes only")
    parser.add_argument(
        "--exclusions",
        type=Path,
        default=align.EXCLUSIONS_V1,
        help="the align modes only: the first exclusion list (an input)",
    )
    parser.add_argument(
        "--map", type=Path, default=align.MAP_PATH, help="align-map and align-check only"
    )
    parser.add_argument(
        "--exclusions-v2",
        type=Path,
        default=align.EXCLUSIONS_V2,
        help="align-map and align-check only: the second exclusion list (an output)",
    )
    parser.add_argument(
        "--counts",
        type=Path,
        default=tokens.EVIDENCE_PATH,
        help="count-local only: the evidence file (written once)",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        dest="check_counts",
        help="count-local only: recompute in memory and compare with the evidence byte for byte",
    )
    parser.add_argument(
        "--with-trial-info",
        action="store_true",
        help="check only: also prove the extract against trial_info.json (1.17 GB, never in CI)",
    )
    args = parser.parse_args(argv)
    if args.with_trial_info and args.mode != "check":
        parser.error("--with-trial-info is for `check` only")
    if args.check_counts and args.mode != "count-local":
        parser.error("--check is for `count-local` only")
    try:
        if args.mode == "count-local":
            paths = tokens.Paths(manifest=args.manifest, raw=args.raw, evidence=args.counts)
            return _count_local(paths, check=args.check_counts)
        if args.mode == "align-sheet":
            return _align_sheet(args.manifest, args.raw, args.extract, args.sheet, args.exclusions)
        if args.mode == "align-status":
            return _align_status(args.manifest, args.raw, args.extract, args.sheet, args.exclusions)
        if args.mode in ("align-map", "align-check"):
            run_map = _align_map if args.mode == "align-map" else _align_check
            return run_map(
                args.manifest,
                args.raw,
                args.extract,
                args.sheet,
                args.exclusions,
                args.map,
                args.exclusions_v2,
            )
        if args.mode == "build":
            return _build(args.manifest, args.raw, args.extract, args.out)
        if args.mode == "check":
            code = _check(args.manifest, args.raw, args.extract, args.out)
            if args.with_trial_info:
                code = max(code, _check_trials(args.manifest, args.raw, args.extract))
            return code
        run = _extract_trials if args.mode == "extract-trials" else _check_trials
        return run(args.manifest, args.raw, args.extract)
    except fetch.CheckFailed as error:
        # The input is missing or is not the pinned file; the message names the command that fetches it.
        print(f"{args.mode} COULD NOT RUN: {error}", file=sys.stderr)
        return EXIT_ERROR
    except (
        fetch.ManifestError,
        criteria.CriteriaFileError,
        notes.NotesFileError,
        SigirFileError,
        builder.NotRunnable,
        align.SheetExists,
        align.SheetMissing,
        align.MapExists,
        align.MapMissing,
        tokens.TokensError,
        tokens.EvidenceExists,
        tokens.EvidenceMissing,
    ) as error:
        print(f"{args.mode} COULD NOT RUN: {error}", file=sys.stderr)
        return EXIT_ERROR
    except (
        builder.BuilderError,
        NumberingError,
        rb.Refused,
        align.AlignError,
        tokens.CalibrationError,
        tokens.EvidenceDiffers,
    ) as error:
        # The inputs do not make a test set, or a committed file differs: a failed check. Never text.
        print(f"{args.mode} FAILED: {error}", file=sys.stderr)
        return EXIT_FAILED
    except (ExtractError, TrialInfoError) as error:
        print(f"{args.mode} FAILED: {error}", file=sys.stderr)
        return EXIT_FAILED


if __name__ == "__main__":
    sys.exit(main())
