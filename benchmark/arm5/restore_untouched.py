"""Put back the tensors LoRA never touches, if the merged save dropped them (Phase 4 Part 1 IMPLEMENTATION doc
§13.2; smaller choice 6, written before any merge was seen). Built 2026-12-17 at the review of step 2, before
the rental.

``restore A_PUBLISHER_FOLDER A_MERGED_FOLDER``: every tensor in the publisher's checked download that the
merged folder lacks is copied, **byte for byte**, into ``model-restored.safetensors`` in the merged folder,
and named in its ``model.safetensors.index.json`` (both ways a converter may find it). **Only the
multi-token-prediction block (``mtp.``) and the vision tower (``model.visual.``) may be restored**: a missing
tensor anywhere else (the language model, which the adapter changes) refuses the whole run, and nothing is
written. Tensors the merged folder already holds are never touched or compared here: ``compare_gguf.py``
compares the exported result.

Nothing missing: nothing is written, and it says so. Each run that writes records ``RESTORE-RECORD.json`` (the
names, their source shards and their bytes' SHA-256). The standard library only: it reads and writes the
safetensors format directly (an 8-byte little-endian header length, a JSON header of dtype, shape and byte
offsets, then the bytes), so it runs on the pod's own Python and is tested on the laptop without the training
environment.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import struct
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

UNTOUCHED_PREFIXES = ("mtp.", "model.visual.")
INDEX = "model.safetensors.index.json"
RESTORED = "model-restored.safetensors"
RECORD = "RESTORE-RECORD.json"
CHUNK = 1 << 24


class RestoreError(Exception):
    """Nothing was written."""


def read_header(path: Path) -> tuple[dict[str, Any], int]:
    """The safetensors header (without ``__metadata__``) and the byte where the tensor data starts."""
    with path.open("rb") as handle:
        raw = handle.read(8)
        if len(raw) != 8:
            raise RestoreError(f"{path} is not a safetensors file")
        (length,) = struct.unpack("<Q", raw)
        header = json.loads(handle.read(length))
    header.pop("__metadata__", None)
    return header, 8 + length


def tensor_files(folder: Path) -> dict[str, Path]:
    """Every tensor name in a folder's safetensors files, and the file holding it (a name twice refuses)."""
    found: dict[str, Path] = {}
    files = sorted(folder.glob("*.safetensors"))
    if not files:
        raise RestoreError(f"{folder} holds no .safetensors file")
    for path in files:
        header, _ = read_header(path)
        for name in header:
            if name in found:
                raise RestoreError(f"{name} is in both {found[name].name} and {path.name}")
            found[name] = path
    return found


def untouched(name: str) -> bool:
    return name.startswith(UNTOUCHED_PREFIXES)


def missing_names(publisher: Mapping[str, Path], merged: Mapping[str, Path]) -> list[str]:
    """The publisher's tensors the merged folder lacks; refused if any is outside the untouched parts."""
    missing = sorted(set(publisher) - set(merged))
    touched = [name for name in missing if not untouched(name)]
    if touched:
        raise RestoreError(
            f"the merged folder lacks {len(touched)} tensor(s) the adapter's model owns, e.g. {touched[:3]}: "
            "smaller choice 6 does not cover them. Nothing was written"
        )
    return missing


def _copy(source: Path, start: int, end: int, sink: Any, digest: Any) -> None:
    with source.open("rb") as handle:
        handle.seek(start)
        left = end - start
        while left:
            chunk = handle.read(min(CHUNK, left))
            if not chunk:
                raise RestoreError(f"{source} ends before its header says")
            sink.write(chunk)
            digest.update(chunk)
            left -= len(chunk)


def write_restored(
    names: Sequence[str], publisher: Mapping[str, Path], target: Path
) -> list[dict[str, Any]]:
    """One safetensors file holding ``names``, each tensor's bytes copied from its publisher shard."""
    headers: dict[Path, tuple[dict[str, Any], int]] = {}
    plan: list[tuple[str, Path, dict[str, Any], int]] = []
    offset = 0
    out_header: dict[str, Any] = {}
    for name in names:
        source = publisher[name]
        if source not in headers:
            headers[source] = read_header(source)
        entry, data_start = headers[source][0][name], headers[source][1]
        begin, end = entry["data_offsets"]
        size = end - begin
        out_header[name] = {
            "dtype": entry["dtype"],
            "shape": entry["shape"],
            "data_offsets": [offset, offset + size],
        }
        plan.append((name, source, entry, data_start))
        offset += size
    out_header["__metadata__"] = {"format": "pt"}
    encoded = json.dumps(out_header, separators=(",", ":")).encode("utf-8")
    encoded += b" " * (-len(encoded) % 8)  # the header padded to 8 bytes, as safetensors writes it
    record: list[dict[str, Any]] = []
    with target.open("xb") as sink:  # "x": never overwrite
        sink.write(struct.pack("<Q", len(encoded)))
        sink.write(encoded)
        for name, source, entry, data_start in plan:
            begin, end = entry["data_offsets"]
            digest = hashlib.sha256()
            _copy(source, data_start + begin, data_start + end, sink, digest)
            record.append(
                {
                    "name": name,
                    "from": source.name,
                    "bytes": end - begin,
                    "sha256": digest.hexdigest(),
                }
            )
    return record


def restore(publisher_folder: Path, merged_folder: Path) -> list[dict[str, Any]]:
    """Restore what is missing; return a record per tensor written (empty: nothing missing or written)."""
    target = merged_folder / RESTORED
    if target.exists() or (merged_folder / RECORD).exists():
        raise RestoreError(f"{merged_folder} was already restored once. Nothing was written")
    publisher = tensor_files(publisher_folder)
    merged = tensor_files(merged_folder)
    names = missing_names(publisher, merged)
    if not names:
        return []
    index_path = merged_folder / INDEX
    index: dict[str, Any] | None = None
    if index_path.exists():
        index = json.loads(index_path.read_text(encoding="utf-8"))
        if not isinstance(index.get("weight_map"), dict):
            raise RestoreError(f"{index_path} has no weight_map. Nothing was written")
    record = write_restored(names, publisher, target)
    if index is not None:
        before = index_path.with_name(INDEX + ".before-restore")
        before.write_bytes(index_path.read_bytes())
        for name in names:
            index["weight_map"][name] = RESTORED
        metadata = index.setdefault("metadata", {})
        if isinstance(metadata.get("total_size"), int):
            metadata["total_size"] += sum(item["bytes"] for item in record)
        index_path.write_text(json.dumps(index, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (merged_folder / RECORD).write_text(
        json.dumps(
            {
                "publisher": str(publisher_folder),
                "restored": record,
                "index_updated": index is not None,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    return record


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="restore_untouched.py")
    commands = parser.add_subparsers(dest="command", required=True)
    command = commands.add_parser("restore", help="copy back the untouched tensors a merge dropped")
    command.add_argument("publisher", type=Path, help="the publisher's checked download")
    command.add_argument("merged", type=Path, help="train.py's merged folder")
    args = parser.parse_args(argv)
    try:
        record = restore(args.publisher, args.merged)
    except (RestoreError, OSError, ValueError, KeyError) as error:
        print(f"restore_untouched.py REFUSED: {error}", file=sys.stderr)
        return 1
    if not record:
        print(
            "NOTHING MISSING: the merged folder holds every publisher tensor; nothing was written"
        )
        return 0
    parts: dict[str, int] = {}
    for item in record:
        part = next(prefix for prefix in UNTOUCHED_PREFIXES if item["name"].startswith(prefix))
        parts[part] = parts.get(part, 0) + 1
    print(
        f"RESTORED {len(record)} tensor(s), {sum(i['bytes'] for i in record):,} bytes, into {RESTORED}: "
        + ", ".join(f"{n} under {p}" for p, n in sorted(parts.items()))
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
