"""``python -m nightingale_coxcomb.testset extract-trials | check-trials``: the SIGIR file's missing trials.

- ``extract-trials``: find the label pairs the SIGIR file lacks, read the trials absent from the whole file
  out of ``trial_info.json``, and write ``benchmark/testset/trials-from-trial-info-v1.json`` once (it
  refuses to overwrite).
- ``check-trials``: prove the committed extract equals ``trial_info.json``: every slice's bytes and
  SHA-256, every record, and the source hash.

Both read ``trial_info.json`` through ``fetch.read_verified``, so it must be present and match the manifest
(``fetch --only nih-trial-info`` puts it there; it is 1.17 GB and on request). They print counts, IDs,
offsets, lengths and hashes, never a note, a criterion or a trial's text.

Exit codes, as ``fetch.py``'s: 0 done or every check passed; 1 a check failed (or a trial is not in the file);
2 it could not run (an input missing or changed, the extract already there).
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from nightingale_coxcomb import fetch
from nightingale_coxcomb.testset import criteria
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


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m nightingale_coxcomb.testset",
        description="Extract, and check, the trials the SIGIR file lacks, from NIH's trial_info.json.",
    )
    parser.add_argument("mode", choices=["extract-trials", "check-trials"])
    parser.add_argument("--manifest", type=Path, default=fetch.MANIFEST)
    parser.add_argument("--raw", type=Path, default=fetch.RAW)
    parser.add_argument("--extract", type=Path, default=EXTRACT_PATH)
    args = parser.parse_args(argv)
    run = _extract_trials if args.mode == "extract-trials" else _check_trials
    try:
        return run(args.manifest, args.raw, args.extract)
    except fetch.CheckFailed as error:
        # The input is missing or is not the pinned file; the message names the command that fetches it.
        print(f"{args.mode} COULD NOT RUN: {error}", file=sys.stderr)
        return EXIT_ERROR
    except (fetch.ManifestError, criteria.CriteriaFileError, SigirFileError) as error:
        print(f"{args.mode} COULD NOT RUN: {error}", file=sys.stderr)
        return EXIT_ERROR
    except (ExtractError, TrialInfoError) as error:
        print(f"{args.mode} FAILED: {error}", file=sys.stderr)
        return EXIT_FAILED


if __name__ == "__main__":
    sys.exit(main())
