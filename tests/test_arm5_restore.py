"""``benchmark/arm5/restore_untouched.py`` on small fake safetensors folders (no real weights, no library).

The one rule (Part 1 IMPLEMENTATION doc §13.2, smaller choice 6): a tensor the merge dropped comes back byte
for byte from the publisher's shards **only** if LoRA never touches it (``mtp.``, ``model.visual.``);
anything else missing refuses, and a refusal writes nothing.
"""

from __future__ import annotations

import importlib.util
import json
import struct
import sys
from pathlib import Path
from types import ModuleType

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "pod_restore_untouched", ROOT / "benchmark/arm5/restore_untouched.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


restore = _load()


def write_safetensors(path: Path, tensors: dict[str, bytes]) -> None:
    """A minimal safetensors file: each tensor a flat run of BF16 values (2 bytes each)."""
    header: dict[str, object] = {}
    offset = 0
    for name, data in tensors.items():
        header[name] = {
            "dtype": "BF16",
            "shape": [len(data) // 2],
            "data_offsets": [offset, offset + len(data)],
        }
        offset += len(data)
    encoded = json.dumps(header).encode()
    path.write_bytes(struct.pack("<Q", len(encoded)) + encoded + b"".join(tensors.values()))


def read_tensors(path: Path) -> dict[str, bytes]:
    header, start = restore.read_header(path)
    data = path.read_bytes()
    return {
        name: data[start + entry["data_offsets"][0] : start + entry["data_offsets"][1]]
        for name, entry in header.items()
    }


PUBLISHER = {
    "model-00001.safetensors": {
        "model.language_model.layers.0.mlp.up_proj.weight": b"\x01\x02" * 4,
        "model.visual.blocks.0.attn.qkv.weight": b"\x03\x04" * 3,
    },
    "model-00002.safetensors": {
        "model.language_model.norm.weight": b"\x05\x06" * 2,
        "mtp.fc.weight": b"\x07\x08" * 5,
        "mtp.norm.weight": b"\x09\x0a",
    },
}


def publisher_folder(tmp_path: Path) -> Path:
    folder = tmp_path / "publisher"
    folder.mkdir()
    for name, tensors in PUBLISHER.items():
        write_safetensors(folder / name, tensors)
    return folder


def merged_folder(tmp_path: Path, drop: set[str], index: bool = True) -> Path:
    """The merge's output: the language tensors changed (as training changes them), ``drop`` left out."""
    folder = tmp_path / "merged"
    folder.mkdir()
    tensors = {
        name: (b"\xee" * len(data) if name.startswith("model.language_model") else data)
        for shard in PUBLISHER.values()
        for name, data in shard.items()
        if name not in drop
    }
    write_safetensors(folder / "model.safetensors", tensors)
    if index:
        (folder / restore.INDEX).write_text(
            json.dumps(
                {
                    "metadata": {"total_size": sum(len(d) for d in tensors.values())},
                    "weight_map": dict.fromkeys(tensors, "model.safetensors"),
                }
            ),
            encoding="utf-8",
        )
    return folder


def test_the_dropped_mtp_block_comes_back_byte_for_byte(tmp_path: Path) -> None:
    publisher = publisher_folder(tmp_path)
    merged = merged_folder(tmp_path, {"mtp.fc.weight", "mtp.norm.weight"})
    assert restore.main(["restore", str(publisher), str(merged)]) == 0
    back = read_tensors(merged / restore.RESTORED)
    assert back == {"mtp.fc.weight": b"\x07\x08" * 5, "mtp.norm.weight": b"\x09\x0a"}
    index = json.loads((merged / restore.INDEX).read_text())
    assert index["weight_map"]["mtp.fc.weight"] == restore.RESTORED
    assert index["weight_map"]["model.language_model.norm.weight"] == "model.safetensors"
    assert index["metadata"]["total_size"] == sum(
        len(d) for s in PUBLISHER.values() for d in s.values()
    )
    assert (merged / (restore.INDEX + ".before-restore")).exists()
    record = json.loads((merged / restore.RECORD).read_text())
    assert [r["name"] for r in record["restored"]] == ["mtp.fc.weight", "mtp.norm.weight"]
    assert record["restored"][0]["from"] == "model-00002.safetensors"


def test_the_language_models_own_tensors_are_never_touched(tmp_path: Path) -> None:
    publisher = publisher_folder(tmp_path)
    merged = merged_folder(tmp_path, {"mtp.norm.weight"})
    before = (merged / "model.safetensors").read_bytes()
    restore.restore(publisher, merged)
    assert (merged / "model.safetensors").read_bytes() == before
    trained = read_tensors(merged / "model.safetensors")
    assert trained["model.language_model.norm.weight"] == b"\xee" * 4, "the merge's values kept"


def test_the_header_is_padded_and_reads_back(tmp_path: Path) -> None:
    publisher = publisher_folder(tmp_path)
    merged = merged_folder(tmp_path, {"model.visual.blocks.0.attn.qkv.weight"})
    restore.restore(publisher, merged)
    raw = (merged / restore.RESTORED).read_bytes()
    (length,) = struct.unpack("<Q", raw[:8])
    assert length % 8 == 0
    header, start = restore.read_header(merged / restore.RESTORED)
    assert header["model.visual.blocks.0.attn.qkv.weight"]["data_offsets"] == [0, 6]
    assert len(raw) == start + 6


def test_a_missing_language_tensor_refuses_and_writes_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    publisher = publisher_folder(tmp_path)
    merged = merged_folder(tmp_path, {"mtp.fc.weight", "model.language_model.norm.weight"})
    index_before = (merged / restore.INDEX).read_bytes()
    assert restore.main(["restore", str(publisher), str(merged)]) == 1
    assert "the adapter's model owns" in capsys.readouterr().err
    assert not (merged / restore.RESTORED).exists() and not (merged / restore.RECORD).exists()
    assert (merged / restore.INDEX).read_bytes() == index_before


def test_nothing_missing_writes_nothing(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    publisher = publisher_folder(tmp_path)
    merged = merged_folder(tmp_path, set())
    assert restore.main(["restore", str(publisher), str(merged)]) == 0
    assert "NOTHING MISSING" in capsys.readouterr().out
    assert sorted(p.name for p in merged.iterdir()) == ["model.safetensors", restore.INDEX]


def test_a_second_run_is_refused(tmp_path: Path) -> None:
    publisher = publisher_folder(tmp_path)
    merged = merged_folder(tmp_path, {"mtp.norm.weight"})
    restore.restore(publisher, merged)
    with pytest.raises(restore.RestoreError, match="already restored"):
        restore.restore(publisher, merged)


def test_a_folder_without_an_index_gets_the_file_only(tmp_path: Path) -> None:
    publisher = publisher_folder(tmp_path)
    merged = merged_folder(tmp_path, {"mtp.norm.weight"}, index=False)
    record = restore.restore(publisher, merged)
    assert [r["name"] for r in record] == ["mtp.norm.weight"]
    assert not (merged / restore.INDEX).exists()
    assert json.loads((merged / restore.RECORD).read_text())["index_updated"] is False


def test_a_tensor_in_two_files_refuses(tmp_path: Path) -> None:
    publisher = publisher_folder(tmp_path)
    write_safetensors(publisher / "model-00003.safetensors", {"mtp.norm.weight": b"\x00\x00"})
    merged = merged_folder(tmp_path, {"mtp.norm.weight"})
    with pytest.raises(restore.RestoreError, match="in both"):
        restore.restore(publisher, merged)


def test_the_untouched_prefixes_match_the_publishers_names() -> None:
    """Every publisher tensor is the language model's, the vision tower's or the MTP block's, by the committed
    weights list's index file names: the two prefixes cover exactly the parts LoRA never targets."""
    assert restore.untouched("mtp.layers.0.mlp.down_proj.weight")
    assert restore.untouched("model.visual.merger.linear_fc1.weight")
    assert not restore.untouched("model.language_model.layers.0.mlp.down_proj.weight")
    assert not restore.untouched("model.language_model.embed_tokens.weight")
