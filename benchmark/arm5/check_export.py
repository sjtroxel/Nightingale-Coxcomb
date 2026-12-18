"""Arm 5's export check (Phase 4 Part 2 IMPLEMENTATION doc §9.2): the decider ``compare_gguf.py`` is not.

``compare_gguf.py`` reports and decides nothing, and stage 1's lock hashes it. This script applies **the pass
rule** to the report it makes, so P2 can rest on the property it needs: arm 5's GGUF differs from the base
arm's by the adapter alone.

    PYTHONPATH=llama.cpp/gguf-py venv/bin/python benchmark/arm5/check_export.py FINE.gguf BASE.gguf \\
        --base-sha256 HEX --out docs/phases/evidence/phase-4/arm5-export.json

Run it like ``compare_gguf.py``: the export venv's Python, the tag's ``gguf-py`` on ``PYTHONPATH``. It imports
``compare_gguf``'s pure functions from this folder (``read_gguf`` is the only one that imports ``gguf``).

**It passes only if every one of these holds** (each failure is named in the output):

1. no tensor is present in only one of the two files;
2. at least one tensor differs (an export equal to the base arm's means the adapter did not merge);
3. every differing tensor is a LoRA target (``compare_gguf.outside_lora`` is empty for them);
4. the metadata differs in ``general.name`` at most (the toy run's comparison, ``toy-run.md``).

It hashes both files first, and **refuses** (nothing written) if the base file's SHA-256 is not
``--base-sha256`` (the runbook passes the one in ``benchmark/export/record.md``): the comparison is against
the base arm's file, not against any file of that name. The JSON is written once and holds both SHA-256s, the
tensor counts (in each file, in both, differing), the differing tensors' names, the metadata keys that differ,
the failed conditions, and ``"verdict": "passed"`` or ``"failed"``. **Exit 0 only if passed**; 1 if failed;
2 if refused. ``stage 3`` reads the JSON (``arm5 addendum --stage 3``) and refuses unless it passed.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections.abc import Sequence
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from compare_gguf import (  # the same folder; the path is set just above
    Report,
    compare,
    compare_metadata,
    outside_lora,
    read_gguf,
)

ALLOWED_METADATA = frozenset(
    {"general.name"}
)  # the one key the toy run's comparison found different


def failed_conditions(report: Report, metadata_differing: Sequence[str]) -> list[str]:
    """The pass rule: each condition that does not hold, named. Empty means the export passed."""
    failed: list[str] = []
    only = [*report.only_a, *report.only_b]
    if only:
        failed.append(f"{len(only)} tensors are present in only one file (first: {only[0]})")
    if not report.differ:
        failed.append(
            "no tensor differs: the export equals the base arm's, so the adapter did not merge"
        )
    outside = outside_lora([name for name, _ in report.differ])
    if outside:
        failed.append(
            f"{len(outside)} differing tensors are not LoRA targets (first: {outside[0]})"
        )
    other = [key for key in metadata_differing if key not in ALLOWED_METADATA]
    if other:
        failed.append(
            f"the metadata differs in {len(other)} keys besides general.name (first: {other[0]})"
        )
    return failed


def document(
    fine_sha256: str, base_sha256: str, report: Report, metadata_differing: Sequence[str]
) -> dict[str, object]:
    """What ``arm5-export.json`` holds (the keys ``addendum.ExportCheck`` requires)."""
    failed = failed_conditions(report, metadata_differing)
    return {
        "fine_gguf_sha256": fine_sha256,
        "base_gguf_sha256": base_sha256,
        "tensors_in_fine": report.compared + len(report.only_a),
        "tensors_in_base": report.compared + len(report.only_b),
        "tensors_in_both": report.compared,
        "tensors_differing": len(report.differ),
        "differing_tensors": sorted(name for name, _ in report.differ),
        "metadata_keys_differing": sorted(metadata_differing),
        "failed_conditions": failed,
        "verdict": "failed" if failed else "passed",
    }


def file_sha256(path: str) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="check_export.py")
    parser.add_argument("fine", help="arm 5's GGUF")
    parser.add_argument("base", help="the base arm's GGUF")
    parser.add_argument(
        "--base-sha256",
        required=True,
        help="the base arm's GGUF SHA-256 (benchmark/export/record.md)",
    )
    parser.add_argument("--out", required=True, help="where the JSON goes (written once)")
    args = parser.parse_args(argv)
    out = Path(args.out)
    if out.exists():
        print(f"REFUSED: {out} already exists: the export check is written once", file=sys.stderr)
        return 2
    base_sha256 = file_sha256(args.base)
    if base_sha256 != args.base_sha256:
        print(
            f"REFUSED: {args.base} is {base_sha256}, not the base arm's {args.base_sha256}",
            file=sys.stderr,
        )
        return 2
    fine_sha256 = file_sha256(args.fine)
    tensors_fine, metadata_fine = read_gguf(args.fine)
    tensors_base, metadata_base = read_gguf(args.base)
    report = compare(tensors_fine, tensors_base)
    found = document(
        fine_sha256, base_sha256, report, compare_metadata(metadata_fine, metadata_base)
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("x", encoding="utf-8") as handle:
        handle.write(json.dumps(found, indent=2, sort_keys=True) + "\n")
    print(
        f"tensors: {found['tensors_in_fine']} in fine, {found['tensors_in_base']} in base, "
        f"{found['tensors_in_both']} in both, {found['tensors_differing']} differing"
    )
    for condition in found["failed_conditions"]:  # type: ignore[attr-defined]
        print(f"FAILED: {condition}")
    print(f"verdict: {found['verdict']} (wrote {out})")
    return 0 if found["verdict"] == "passed" else 1


if __name__ == "__main__":
    sys.exit(main())
