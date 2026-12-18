"""Stage 3 of the arm-5 addendum, its lock's dependencies, ``Modelfile.fine`` and ``check_export.py``.

Phase 4 Part 2 IMPLEMENTATION doc §5.4, §9; its step 2 prompt §6-§7. Fakes and ``tmp_path`` only: no Ollama,
no GPU, no GGUF file is read (the export check's reader is replaced).
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import shutil
import sys
from collections.abc import Sequence
from decimal import Decimal
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
from pydantic import ValidationError

from nightingale_coxcomb.arm5 import addendum, lock_arm5
from nightingale_coxcomb.arm5 import cli as arm5_cli
from nightingale_coxcomb.run import eval_settings
from tests.fake_backends import FakeOllama

ROOT = Path(__file__).resolve().parents[1]
ARM5 = ROOT / "benchmark/arm5"
FINE_DIGEST = "d" * 64
EVIDENCE = Path("docs/phases/evidence/phase-4")


def load(name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(f"stage3_{name}", ARM5 / f"{name}.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


check_export = load("check_export")


# --- the lock's dependencies and the Modelfile ---------------------------------------------------------


def test_stage_3_hashes_the_files_the_prompt_names() -> None:
    assert set(lock_arm5.DEPENDENCIES[3]) == {
        "benchmark/arm5/pip-freeze-train.txt",
        "benchmark/arm5/restore_untouched.py",
        "benchmark/arm5/Modelfile.fine",
        "benchmark/arm5/check_export.py",
        "docs/phases/evidence/phase-4/training/losses.json",
        "docs/phases/evidence/phase-4/training/MERGE-RECORD.json",
        "docs/phases/evidence/phase-4/training/summary.json",
        "docs/phases/evidence/phase-4/training/pip-freeze-train.txt",
        "docs/phases/evidence/phase-4/arm5-export.json",
        "docs/phases/evidence/phase-4/rentals.json",
    }
    assert str(addendum.EXPORT_RECORD) == "docs/phases/evidence/phase-4/arm5-export.json"
    assert str(addendum.RENTALS) == "docs/phases/evidence/phase-4/rentals.json"
    for name in lock_arm5.DEPENDENCIES[3]:
        if not name.startswith(
            "docs/"
        ):  # the evidence is written in Part 2; the files are here now
            assert (ROOT / name).is_file(), name


def test_modelfile_fine_is_the_base_arms_with_its_from_line_changed() -> None:
    base = (ROOT / "benchmark/export/Modelfile").read_text(encoding="utf-8").splitlines(True)
    fine = (ARM5 / "Modelfile.fine").read_text(encoding="utf-8").splitlines(True)
    assert len(base) == len(fine)
    differing = [(a, b) for a, b in zip(base, fine, strict=True) if a != b]
    assert differing == [("FROM ./base-q4_k_m.gguf\n", "FROM ./fine-q4_k_m.gguf\n")]


# --- stage 3 itself -----------------------------------------------------------------------------------------


def good_export(**changes: Any) -> dict[str, Any]:
    return {
        "fine_gguf_sha256": "a" * 64,
        "base_gguf_sha256": "b" * 64,
        "tensors_in_fine": 393,
        "tensors_in_base": 393,
        "tensors_in_both": 393,
        "tensors_differing": 3,
        "differing_tensors": [
            "blk.0.attn_q.weight",
            "blk.0.ffn_up.weight",
            "blk.1.ffn_down.weight",
        ],
        "metadata_keys_differing": ["general.name"],
        "failed_conditions": [],
        "verdict": "passed",
        **changes,
    }


GOOD_RENTALS = {
    "teacher_gpu": "RTX 3090",
    "teacher_cloud": "community",
    "teacher_price_usd_per_hour": 0.237,
    "training_gpu": "RTX 4090",
    "training_cloud": "secure",
    "training_price_usd_per_hour": 0.69,
}
LOSSES = {"validation": {"1": 0.42, "2": 0.31, "3": 0.35}, "chosen_epoch": 2, "epochs": 3}


def arm5_root(tmp_path: Path, **changes: Any) -> Path:
    """Every file stage 3 is rendered from, and the real ``eval-v1.toml``; no addendum-3 yet."""
    root = tmp_path / "repo"
    files: dict[str, Any] = {
        "export": good_export(),
        "rentals": GOOD_RENTALS,
        "losses": LOSSES,
        "merge": {"epoch": 2},
        "freeze": "torch==2.14.1\n",
        "train_freeze": "torch==2.14.1\n",
        **changes,
    }
    for name, body in (
        (addendum.EXPORT_RECORD, files["export"]),
        (addendum.RENTALS, files["rentals"]),
        (addendum.TRAINING_EVIDENCE / "losses.json", files["losses"]),
        (addendum.TRAINING_EVIDENCE / "MERGE-RECORD.json", files["merge"]),
    ):
        if body is not None:
            (root / name).parent.mkdir(parents=True, exist_ok=True)
            (root / name).write_text(json.dumps(body), encoding="utf-8")
    for name, text in (
        (addendum.TRAINING_EVIDENCE / "pip-freeze-train.txt", files["freeze"]),
        (addendum.TRAINING_FREEZE, files["train_freeze"]),
    ):
        if text is not None:
            (root / name).parent.mkdir(parents=True, exist_ok=True)
            (root / name).write_text(text, encoding="utf-8")
    (root / eval_settings.EVAL_SETTINGS).parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(ROOT / eval_settings.EVAL_SETTINGS, root / eval_settings.EVAL_SETTINGS)
    (root / "adapter.safetensors").write_bytes(b"an adapter")
    return root


def env(root: Path, said: list[str], ollama: FakeOllama | None = None) -> arm5_cli.Env:
    fake = ollama or FakeOllama()
    if ollama is None:
        fake.digest, fake.model = FINE_DIGEST, "nc-qwen3.5-4b-fine:latest"
    return arm5_cli.Env(say=said.append, root=root, http=fake)


def stage3(root: Path, said: list[str], *extra: str, ollama: FakeOllama | None = None) -> int:
    argv = ["addendum", "--stage", "3", "--adapter", str(root / "adapter.safetensors"), *extra]
    return arm5_cli.main(argv, env(root, said, ollama))


def test_stage_3_is_rendered_from_the_files_and_the_laptops_ollama(tmp_path: Path) -> None:
    root = arm5_root(tmp_path)
    said: list[str] = []
    assert stage3(root, said, "--write") == arm5_cli.EXIT_OK, said
    written = addendum.load(3, root)
    assert isinstance(written, addendum.Stage3)
    assert written.exported_gguf_sha256 == "a" * 64
    assert written.ollama_manifest_digest == FINE_DIGEST
    assert written.adapter_sha256 == hashlib.sha256(b"an adapter").hexdigest()
    assert written.chosen_epoch == 2
    assert (written.teacher_gpu, written.teacher_cloud) == ("RTX 3090", "community")
    assert written.teacher_price_usd_per_hour == Decimal("0.237")
    assert (written.training_gpu, written.training_cloud) == ("RTX 4090", "secure")
    assert written.training_price_usd_per_hour == Decimal("0.69")
    text = (root / addendum.path_of(3)).read_text(encoding="utf-8")
    assert "stage = 3" in text and "teacher_price_usd_per_hour" in text
    assert stage3(root, [], "--write") == arm5_cli.EXIT_FAILED  # written once


def test_without_write_it_prints_and_writes_nothing(tmp_path: Path) -> None:
    root = arm5_root(tmp_path)
    said: list[str] = []
    assert stage3(root, said) == arm5_cli.EXIT_OK
    assert not (root / addendum.path_of(3)).exists()
    assert f'ollama_manifest_digest = "{FINE_DIGEST}"' in "\n".join(said)


def refused(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    *,
    ollama: FakeOllama | None = None,
    adapter: bool = True,
    **changes: Any,
) -> str:
    root = arm5_root(tmp_path, **changes)
    argv = ["addendum", "--stage", "3", "--write"]
    if adapter:
        argv += ["--adapter", str(root / "adapter.safetensors")]
    assert arm5_cli.main(argv, env(root, [], ollama)) == arm5_cli.EXIT_FAILED
    assert not (root / addendum.path_of(3)).exists()
    return capsys.readouterr().err


def test_a_failed_export_check_is_refused_before_ollama_is_asked(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    ollama = FakeOllama()
    failed = good_export(verdict="failed", failed_conditions=["no tensor differs"])
    err = refused(tmp_path, capsys, ollama=ollama, export=failed)
    assert "verdict is 'failed'" in err and "no tensor differs" in err
    assert ollama.requests == []


def test_an_export_check_with_a_missing_key_is_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    broken = good_export()
    del broken["fine_gguf_sha256"]
    assert "cannot read the export check" in refused(tmp_path, capsys, export=broken)
    assert "cannot read the export check" in refused(tmp_path / "b", capsys, export=None)


def test_an_ollama_that_does_not_list_arm_5_is_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    ollama = FakeOllama()
    ollama.tags_listed = False
    err = refused(tmp_path, capsys, ollama=ollama)
    assert "does not list nc-qwen3.5-4b-fine" in err and "Modelfile.fine" in err


def test_another_model_in_ollama_is_not_arm_5(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    ollama = FakeOllama()
    ollama.model = "nc-qwen3.5-4b-base:latest"
    assert "does not list nc-qwen3.5-4b-fine" in refused(tmp_path, capsys, ollama=ollama)


@pytest.mark.parametrize(
    ("changes", "words"),
    [
        ({"merge": {"epoch": 1}}, "is not the epoch with the lowest validation loss"),
        ({"merge": {"epoch": "2"}}, "is not the epoch with the lowest validation loss"),
        ({"merge": {}}, "cannot read the training record"),
        ({"merge": None}, "cannot read the training record"),
        ({"losses": None}, "cannot read the training record"),
        ({"losses": {"validation": {}}}, "has no validation loss"),
        ({"losses": {"validation": {"1": "bad"}}}, "is not a number"),
        ({"losses": {**LOSSES, "chosen_epoch": 3}}, "own chosen_epoch"),
        ({"train_freeze": "torch==2.15.0\n"}, "Part 2 trained on other versions"),
        ({"freeze": None}, "cannot read the freezes"),
        ({"rentals": {**GOOD_RENTALS, "training_gpu": None}}, "cannot read the rentals"),
        ({"rentals": {k: v for k, v in GOOD_RENTALS.items() if k != "teacher_cloud"}}, "rentals"),
        ({"rentals": {**GOOD_RENTALS, "extra": 1}}, "cannot read the rentals"),
        ({"rentals": {**GOOD_RENTALS, "training_cloud": "elsewhere"}}, "cannot read the rentals"),
        ({"rentals": {**GOOD_RENTALS, "teacher_price_usd_per_hour": 0}}, "cannot read the rentals"),
    ],
)
def test_each_missing_or_mismatched_input_is_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], changes: dict[str, Any], words: str
) -> None:
    assert words in refused(tmp_path, capsys, **changes)


def test_without_an_adapter_or_with_a_missing_one_it_is_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert "--adapter PATH" in refused(tmp_path, capsys, adapter=False)
    root = arm5_root(tmp_path / "b")
    argv = ["addendum", "--stage", "3", "--adapter", str(root / "none.safetensors"), "--write"]
    assert arm5_cli.main(argv, env(root, [])) == arm5_cli.EXIT_FAILED
    assert "cannot read the adapter" in capsys.readouterr().err


def test_the_chosen_epoch_is_the_lowest_validation_loss_and_a_tie_goes_to_the_earlier(
    tmp_path: Path,
) -> None:
    losses, merge = tmp_path / "losses.json", tmp_path / "merge.json"

    def epoch(validation: dict[str, float], merged: Any) -> int:
        losses.write_text(json.dumps({"validation": validation}), encoding="utf-8")
        merge.write_text(json.dumps({"epoch": merged}), encoding="utf-8")
        return addendum.chosen_epoch(losses, merge)

    assert epoch({"1": 0.5, "2": 0.4, "3": 0.45}, 2) == 2
    assert epoch({"1": 0.4, "2": 0.4, "3": 0.5}, 1) == 1  # a tie: the earlier
    with pytest.raises(addendum.AddendumError, match="is not the epoch with the lowest"):
        epoch({"1": 0.4, "2": 0.4, "3": 0.5}, 2)
    assert epoch({"10": 0.1, "9": 0.2}, 10) == 10  # epochs are numbers, not strings


def test_stage_3_models_refuse_an_unknown_or_missing_key_and_a_bad_price() -> None:
    base = addendum.template_stage3(
        addendum.ExportCheck.model_validate(good_export()),
        FINE_DIGEST,
        "f" * 64,
        2,
        addendum.Rentals.model_validate(GOOD_RENTALS),
    )
    data = base.model_dump(mode="json")
    for change in ({"extra": 1}, {"chosen_epoch": 0}, {"training_cloud": "x"}):
        with pytest.raises(ValidationError):
            addendum.Stage3.model_validate({**data, **change})
    del data["teacher_gpu"]
    with pytest.raises(ValidationError):
        addendum.Stage3.model_validate(data)
    assert addendum.render(base).count("\n") > 10  # renders and reads back


# --- check_export.py ----------------------------------------------------------------------------------------


def t(name: str, data: bytes = b"1234", kind: str = "Q4_K", shape: Sequence[int] = (2, 2)) -> Any:
    return (name, kind, tuple(shape), data)


GOOD_A = [t("blk.0.attn_q.weight", b"1"), t("blk.0.ffn_up.weight", b"1"), t("blk.0.ssm_a")]
GOOD_B = [t("blk.0.attn_q.weight", b"2"), t("blk.0.ffn_up.weight", b"2"), t("blk.0.ssm_a")]
OUTSIDE = [t("blk.0.attn_q.weight", b"1"), t("blk.0.ffn_up.weight", b"1"), t("blk.0.ssm_a", b"9")]


def verdict(
    a: Sequence[Any], b: Sequence[Any], metadata: Sequence[str] = ("general.name",)
) -> list[str]:
    return list(check_export.failed_conditions(check_export.compare(a, b), metadata))


def test_the_pass_rule_passes_an_export_that_differs_in_lora_targets_alone() -> None:
    assert verdict(GOOD_A, GOOD_B) == []
    assert verdict(GOOD_A, GOOD_B, ()) == []  # general.name need not differ


@pytest.mark.parametrize(
    ("a", "b", "metadata", "words"),
    [
        ([*GOOD_A, t("only_fine")], GOOD_B, ("general.name",), "present in only one file"),
        (GOOD_A, [*GOOD_B, t("only_base")], ("general.name",), "present in only one file"),
        (GOOD_B, GOOD_B, (), "the adapter did not merge"),
        (
            OUTSIDE,
            GOOD_B,
            ("general.name",),
            "1 differing tensors are not LoRA targets (first: blk.0.ssm_a)",
        ),
        (GOOD_A, GOOD_B, ("general.name", "general.size_label"), "besides general.name"),
        (GOOD_A, GOOD_B, ("tokenizer.ggml.model",), "besides general.name"),
    ],
)
def test_each_failing_condition_is_named_alone(
    a: Sequence[Any], b: Sequence[Any], metadata: Sequence[str], words: str
) -> None:
    found = verdict(a, b, metadata)
    assert len(found) == 1 and words in found[0], found


def test_the_document_has_every_key_the_stage_reads_and_validates_there() -> None:
    report = check_export.compare(GOOD_A, GOOD_B)
    passed = check_export.document("a" * 64, "b" * 64, report, ["general.name"])
    assert passed["verdict"] == "passed" and passed["failed_conditions"] == []
    assert passed["tensors_in_fine"] == passed["tensors_in_base"] == passed["tensors_in_both"] == 3
    assert passed["tensors_differing"] == 2
    assert passed["differing_tensors"] == ["blk.0.attn_q.weight", "blk.0.ffn_up.weight"]
    addendum.ExportCheck.model_validate(passed)  # the contract with stage 3
    failed = check_export.document("a" * 64, "b" * 64, check_export.compare(GOOD_B, GOOD_B), [])
    assert failed["verdict"] == "failed"
    assert addendum.ExportCheck.model_validate(failed).verdict == "failed"


def run_main(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    a: Sequence[Any],
    b: Sequence[Any],
    **options: Any,
) -> int:
    files = {"fine": tmp_path / "fine.gguf", "base": tmp_path / "base.gguf"}
    files["fine"].write_bytes(b"fine bytes")
    files["base"].write_bytes(b"base bytes")
    contents = {str(files["fine"]): (a, {"general.name": "x"}), str(files["base"]): (b, {})}
    monkeypatch.setattr(
        check_export, "read_gguf", lambda path: (iter(contents[path][0]), contents[path][1])
    )
    argv = [
        str(files["fine"]),
        str(files["base"]),
        "--base-sha256",
        options.get("base_sha256", hashlib.sha256(b"base bytes").hexdigest()),
        "--out",
        str(tmp_path / "out" / "arm5-export.json"),
    ]
    return int(check_export.main(argv))


def test_main_writes_the_verdict_once_and_exits_zero_only_if_passed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert run_main(tmp_path, monkeypatch, GOOD_A, GOOD_B) == 0
    found = json.loads((tmp_path / "out/arm5-export.json").read_text(encoding="utf-8"))
    assert found["verdict"] == "passed"
    assert found["fine_gguf_sha256"] == hashlib.sha256(b"fine bytes").hexdigest()
    assert found["base_gguf_sha256"] == hashlib.sha256(b"base bytes").hexdigest()
    assert run_main(tmp_path, monkeypatch, GOOD_A, GOOD_B) == 2  # written once: refused


def test_main_exits_one_on_a_failed_check_and_still_writes_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run_main(tmp_path, monkeypatch, GOOD_B, GOOD_B) == 1
    found = json.loads((tmp_path / "out/arm5-export.json").read_text(encoding="utf-8"))
    assert found["verdict"] == "failed" and "did not merge" in found["failed_conditions"][0]
    assert "verdict: failed" in capsys.readouterr().out


def test_main_refuses_a_base_file_that_is_not_the_base_arms_and_writes_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run_main(tmp_path, monkeypatch, GOOD_A, GOOD_B, base_sha256="0" * 64) == 2
    assert "not the base arm's" in capsys.readouterr().err
    assert not (tmp_path / "out").exists()
