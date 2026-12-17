"""The zero-step identity check's comparison (Phase 4 Part 1 IMPLEMENTATION doc §13.2).

``compare A.gguf B.gguf`` lists tensors present in only one file; for tensors in both, a different name,
type, shape or SHA-256 of the tensor's bytes; and the metadata keys that differ. **Exit 0 only if every
tensor is equal** (metadata may differ and is only listed). ``--allow-from-publisher`` also lists which
differing tensors are outside the LoRA target modules, for smaller choice 6: it decides nothing, it
reports.

Run with the export venv's Python and the tag's gguf-py, as ``export.sh inspect`` does:
``PYTHONPATH=llama.cpp/gguf-py venv/bin/python benchmark/arm5/compare_gguf.py compare A.gguf B.gguf``.
Only ``read_gguf`` imports ``gguf``, so the comparison itself is tested without it.

The GGUF names differ from the publisher's: the seven target modules q_proj, k_proj, v_proj, o_proj,
gate_proj, up_proj and down_proj are ``attn_q``, ``attn_k``, ``attn_v``, ``attn_output``, ``ffn_gate``,
``ffn_up`` and ``ffn_down`` there (read from the base arm's GGUF). A name is matched by whole
dot-separated part, so ``attn_qkv_gate`` (the linear-attention layers' projection) is not ``attn_q``.
"""

from __future__ import annotations

import argparse
import hashlib
import sys
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass

LORA_GGUF_PARTS = frozenset(
    {"attn_q", "attn_k", "attn_v", "attn_output", "ffn_gate", "ffn_up", "ffn_down"}
)

Tensor = tuple[str, str, tuple[int, ...], bytes]  # (name, type, shape, bytes)


@dataclass(frozen=True)
class Report:
    only_a: tuple[str, ...]
    only_b: tuple[str, ...]
    differ: tuple[tuple[str, str], ...]  # (name, what differs)
    compared: int

    @property
    def equal(self) -> bool:
        return not (self.only_a or self.only_b or self.differ)

    def names(self) -> list[str]:
        """Every tensor that is missing on a side or differs."""
        return sorted({*self.only_a, *self.only_b, *(name for name, _ in self.differ)})


def _fingerprints(tensors: Iterable[Tensor]) -> dict[str, tuple[str, tuple[int, ...], str]]:
    found: dict[str, tuple[str, tuple[int, ...], str]] = {}
    for name, kind, shape, data in tensors:
        if name in found:
            raise ValueError(f"the tensor {name} is in one file twice")
        found[name] = (kind, tuple(shape), hashlib.sha256(data).hexdigest())
    return found


def compare(a: Iterable[Tensor], b: Iterable[Tensor]) -> Report:
    left, right = _fingerprints(a), _fingerprints(b)
    differ: list[tuple[str, str]] = []
    for name in sorted(set(left) & set(right)):
        what = [
            label
            for label, x, y in zip(("type", "shape", "bytes"), left[name], right[name], strict=True)
            if x != y
        ]
        if what:
            differ.append((name, ", ".join(what)))
    return Report(
        only_a=tuple(sorted(set(left) - set(right))),
        only_b=tuple(sorted(set(right) - set(left))),
        differ=tuple(differ),
        compared=len(set(left) & set(right)),
    )


def compare_metadata(a: Mapping[str, str], b: Mapping[str, str]) -> list[str]:
    """The metadata keys that differ or are in one file only."""
    return sorted(key for key in set(a) | set(b) if a.get(key) != b.get(key))


def outside_lora(names: Sequence[str]) -> list[str]:
    """The names that are not one of the LoRA target modules' weights."""
    return [name for name in names if not LORA_GGUF_PARTS & set(name.split("."))]


def read_gguf(path: str) -> tuple[Iterator[Tensor], dict[str, str]]:
    """Every tensor and metadata value, through the tag's own reader (imported here only).

    The tensors come one at a time, so only one tensor's bytes are in memory while it is hashed.
    """
    import gguf

    reader = gguf.GGUFReader(path)
    tensors = (
        (t.name, t.tensor_type.name, tuple(int(n) for n in t.shape), t.data.tobytes())
        for t in reader.tensors
    )
    metadata = {
        name: repr(field.contents())
        for name, field in reader.fields.items()
        if not name.startswith("GGUF.")
    }
    return tensors, metadata


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="compare_gguf.py")
    commands = parser.add_subparsers(dest="command", required=True)
    command = commands.add_parser("compare", help="compare two GGUF files, tensor by tensor")
    command.add_argument("a")
    command.add_argument("b")
    command.add_argument(
        "--allow-from-publisher",
        action="store_true",
        help="also list the differing tensors that LoRA never touches (a report, not a decision)",
    )
    args = parser.parse_args(argv)
    tensors_a, metadata_a = read_gguf(args.a)
    tensors_b, metadata_b = read_gguf(args.b)
    report = compare(tensors_a, tensors_b)
    print(
        f"tensors: {report.compared + len(report.only_a)} in A, "
        f"{report.compared + len(report.only_b)} in B, {report.compared} in both"
    )
    for side, names in (("only in A", report.only_a), ("only in B", report.only_b)):
        for name in names:
            print(f"{side}: {name}")
    for name, what in report.differ:
        print(f"differs ({what}): {name}")
    for key in compare_metadata(metadata_a, metadata_b):
        print(f"metadata differs: {key}")
    if args.allow_from_publisher:
        outside = outside_lora(report.names())
        print(f"differing or missing tensors outside the LoRA targets: {len(outside)}")
        for name in outside:
            print(f"  {name}")
    print("EVERY TENSOR EQUAL" if report.equal else "TENSORS DIFFER")
    return 0 if report.equal else 1


if __name__ == "__main__":
    sys.exit(main())
