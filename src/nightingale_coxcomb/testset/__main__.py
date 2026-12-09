"""``python -m nightingale_coxcomb.testset extract-trials | check-trials | build | check``: the test set.

- ``extract-trials``: find the label pairs the SIGIR file lacks, read the trials absent from the whole file
  out of ``trial_info.json``, and write ``benchmark/testset/trials-from-trial-info-v1.json`` once (it
  refuses to overwrite).
- ``check-trials``: prove the committed extract equals ``trial_info.json``: every slice's bytes and
  SHA-256, every record, and the source hash.

- ``build`` (``make testset``): build the 210 calls and write ``benchmark/testset/testset-v1.jsonl`` and
  ``testset-v1.toml`` once (it refuses to overwrite either, before writing anything).
- ``check`` (``make testset-check``): rebuild both in memory and compare them byte for byte with the committed
  ones, naming the file and the first differing line number. ``check --with-trial-info`` also runs
  ``check-trials``' work (the extract against ``trial_info.json``): Phase 2 §13 item 1's proof, run once
  locally, never in CI.

``extract-trials`` and ``check-trials`` read ``trial_info.json`` through ``fetch.read_verified``, so it must
be present and match the manifest (``fetch --only nih-trial-info`` puts it there; it is 1.17 GB and on
request); ``build`` and ``check`` never read it. All four print counts, IDs, offsets, lengths, sizes and
hashes, never a
note, a criterion, a trial's text or a line of the test set.

Exit codes, as ``fetch.py``'s: 0 done or every check passed; 1 a check failed (or a trial is not in the file);
2 it could not run (an input missing or changed, the extract already there).
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from nightingale_coxcomb import fetch
from nightingale_coxcomb.instrument import request_builder as rb
from nightingale_coxcomb.instrument.sentences import NumberingError
from nightingale_coxcomb.testset import build as builder
from nightingale_coxcomb.testset import criteria, notes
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


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m nightingale_coxcomb.testset",
        description="Build and check the test set; extract and check the trials the SIGIR file lacks.",
    )
    parser.add_argument("mode", choices=["extract-trials", "check-trials", "build", "check"])
    parser.add_argument("--manifest", type=Path, default=fetch.MANIFEST)
    parser.add_argument("--raw", type=Path, default=fetch.RAW)
    parser.add_argument("--extract", type=Path, default=EXTRACT_PATH)
    parser.add_argument(
        "--out", type=Path, default=builder.TESTSET_DIR, help="build and check only"
    )
    parser.add_argument(
        "--with-trial-info",
        action="store_true",
        help="check only: also prove the extract against trial_info.json (1.17 GB, never in CI)",
    )
    args = parser.parse_args(argv)
    if args.with_trial_info and args.mode != "check":
        parser.error("--with-trial-info is for `check` only")
    try:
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
    ) as error:
        print(f"{args.mode} COULD NOT RUN: {error}", file=sys.stderr)
        return EXIT_ERROR
    except (builder.BuilderError, NumberingError, rb.Refused) as error:
        # The inputs do not make a test set, or a committed file differs: a failed check. Never text.
        print(f"{args.mode} FAILED: {error}", file=sys.stderr)
        return EXIT_FAILED
    except (ExtractError, TrialInfoError) as error:
        print(f"{args.mode} FAILED: {error}", file=sys.stderr)
        return EXIT_FAILED


if __name__ == "__main__":
    sys.exit(main())
