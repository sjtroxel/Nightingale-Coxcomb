"""The arm-5 addendum's stages and their locks (Phase 4 Part 1 IMPLEMENTATION doc §6)."""

from __future__ import annotations

import json
import re
import shutil
import tomllib
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from nightingale_coxcomb.arm5 import addendum, draws, lock_arm5
from nightingale_coxcomb.arm5 import cli as arm5_cli
from nightingale_coxcomb.run import eval_settings
from tests.runs import git

ROOT = Path(__file__).resolve().parents[1]

MEASUREMENTS: dict[str, Any] = {
    "gpu": "RTX 4090",
    "cloud": "secure",
    "price_usd_per_hour": 0.69,
    "price_read_on": "2026-12-20",
    "teacher_manifest_digest": "a" * 64,
    "parallel": 4,
    "setup_minutes": 20,
    "seconds_per_valid_answer": 6.5,
    "train_tokens_per_second": 1500,
    "mean_training_tokens": 3000,
    "export_minutes": 10,
    "transfer_minutes": 15,
    "transfer_megabytes_per_second": 12.5,
    "peak_gpu_memory_mib": 10500,
    "toy_run": "passed",
    "zero_step": "passed",
}


def measurements_file(tmp_path: Path, **changes: Any) -> Path:
    path = tmp_path / "measurements.json"
    data = {**MEASUREMENTS, **changes}
    path.write_text(json.dumps({k: v for k, v in data.items() if v is not None}), encoding="utf-8")
    return path


# --- stage 1 ---------------------------------------------------------------------------------


def test_the_teachers_settings_are_the_base_arms_every_one() -> None:
    stage = addendum.template_stage1(ROOT)
    local = eval_settings.load_eval_settings(ROOT / "benchmark/settings/eval-v1.toml").local
    for name in type(stage.teacher.settings).model_fields:
        assert getattr(stage.teacher.settings, name) == getattr(local, name), name
    assert stage.teacher.ollama_version == local.ollama_version == "0.40.22"


def test_stage_1_holds_the_doc_tables_values() -> None:
    stage = addendum.template_stage1(ROOT)
    checks = (ROOT / "docs/phases/evidence/phase-4/checks.md").read_text(encoding="utf-8")
    for value in (
        stage.teacher.repo,
        stage.teacher.revision,
        stage.teacher.file,
        stage.teacher.sha256,
    ):
        assert value in checks, value
    assert f"{stage.teacher.bytes:,}" in checks
    t = stage.training
    assert (t.lora_r, t.lora_alpha, t.lora_dropout, t.bias) == (16, 16, 0.0, "none")
    assert list(t.target_modules) == [
        "q_proj",
        "k_proj",
        "v_proj",
        "o_proj",
        "gate_proj",
        "up_proj",
        "down_proj",
    ]
    assert (t.learning_rate, t.lr_scheduler, t.warmup_fraction, t.weight_decay) == (
        2e-4,
        "linear",
        0.05,
        0.01,
    )
    assert (t.optimizer, t.batch_size, t.accumulation_steps, t.max_seq_length, t.max_epochs) == (
        "adamw_8bit",
        1,
        16,
        16384,
        3,
    )
    assert t.seed == 20261202 and t.precision == "bf16"
    s = stage.sample
    assert (s.min_calls, s.max_calls, s.validation_divisor, s.headroom, s.validation_factor) == (
        1000,
        3000,
        10,
        "1.25",
        "1.1",
    )
    assert (stage.teacher.parallel_calls, stage.teacher.parallel_min_valid) == (20, 18)
    assert stage.draws.held_out_seed == 20261202
    assert (stage.draws.training_seed_base, stage.draws.validation_seed_base) == (
        20261217,
        20261218,
    )


def test_the_export_pins_are_export_shs() -> None:
    script = (ROOT / "benchmark/export/export.sh").read_text(encoding="utf-8")
    stage = addendum.template_stage1(ROOT)
    assert f"REVISION={stage.training.base_revision}\n" in script
    assert re.search(rf"^LLAMA_TAG={stage.export.llama_cpp_tag}\s", script, re.MULTILINE)
    assert f"REPO={stage.training.base_model}\n" in script


def test_stage_1_renders_to_toml_and_reads_back(tmp_path: Path) -> None:
    stage = addendum.template_stage1(ROOT)
    text = addendum.render(stage)
    assert addendum.Stage1.model_validate(tomllib.loads(text)) == stage
    path = addendum.write(tmp_path, stage)
    assert path == Path("benchmark/arm5/addendum-1.toml")
    assert (tmp_path / path).read_text(encoding="utf-8") == text
    assert addendum.load_stage1(tmp_path) == stage
    with pytest.raises(addendum.AddendumError, match="already exists"):
        addendum.write(tmp_path, stage)


@pytest.mark.parametrize(
    "change",
    [
        lambda d: d.pop("export"),
        lambda d: d["training"].pop("seed"),
        lambda d: d["teacher"]["settings"].pop("seed"),
        lambda d: d.update(surprise=1),
        lambda d: d["sample"].update(surprise=1),
    ],
)
def test_an_unknown_or_missing_key_is_refused(change: Any) -> None:
    data = tomllib.loads(addendum.render(addendum.template_stage1(ROOT)))
    change(data)
    with pytest.raises(ValidationError):
        addendum.Stage1.model_validate(data)


# --- stage 2 ---------------------------------------------------------------------------------


def test_stage_2_holds_measurements_and_the_size_rules_result(tmp_path: Path) -> None:
    measured = addendum.load_measurements(measurements_file(tmp_path))
    stage = addendum.template_stage2(measured, Decimal("0.02"))
    text = addendum.render(stage)
    assert addendum.Stage2.model_validate(tomllib.loads(text)) == stage
    assert stage.teacher.parallel == 4 and stage.card.price_usd_per_hour == Decimal("0.69")
    assert stage.size.viable == (stage.size.n >= 1000)
    assert stage.size.validation == -(-stage.size.n // 10)
    keys = {
        key for table in tomllib.loads(text).values() if isinstance(table, dict) for key in table
    }
    for stage1_only in ("learning_rate", "lora_r", "sha256", "revision", "target_modules", "seed"):
        assert stage1_only not in keys, stage1_only


@pytest.mark.parametrize(
    "changes",
    [
        {"seconds_per_valid_answer": None},
        {"seconds_per_valid_answer": 0},
        {"price_usd_per_hour": True},
        {"setup_minutes": -1},
        {"parallel": 0},
        {"teacher_manifest_digest": "short"},
        {"extra": 1},
        {"cloud": "spot"},
    ],
)
def test_a_missing_or_wrong_measurement_is_refused(tmp_path: Path, changes: dict[str, Any]) -> None:
    with pytest.raises(addendum.AddendumError):
        addendum.load_measurements(measurements_file(tmp_path, **changes))


def test_the_command_renders_stage_2_with_the_ledgers_gpu_spend(tmp_path: Path) -> None:
    ledger_path = tmp_path / "ledger.csv"
    ledger_path.write_text(
        "date,kind,provider,line,amount_usd,source,note\n"
        "2026-12-20,charge,gpu,4,0.50,console,terminate test\n",
        encoding="utf-8",
    )
    said: list[str] = []
    env = arm5_cli.Env(say=said.append, root=tmp_path, ledger_path=ledger_path)
    argv = [
        "addendum",
        "--stage",
        "2",
        "--measurements",
        str(measurements_file(tmp_path)),
        "--write",
    ]
    assert arm5_cli.main(argv, env) == arm5_cli.EXIT_OK
    assert addendum.load_stage2(tmp_path).size.gpu_spent_usd == Decimal("0.50")
    assert arm5_cli.main(["addendum", "--stage", "2"], env) == arm5_cli.EXIT_FAILED


# --- the locks -------------------------------------------------------------------------------


def a_repo(tmp_path: Path, commit: bool = True) -> Path:
    """A repository holding everything stage 1's lock hashes, the addendum and a ``lock.json``."""
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-q")
    for name in lock_arm5.DEPENDENCIES[1]:
        path = repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(f"the file {name}\n".encode())
    addendum.write(repo, addendum.template_stage1(ROOT))
    (repo / "benchmark/lock.json").write_text("{}\n", encoding="utf-8")
    if commit:
        git(repo, "add", "-A")
        git(repo, "commit", "-qm", "stage 1")
    return repo


def test_stage_1_lock_is_written_once_and_checks(tmp_path: Path) -> None:
    repo = a_repo(tmp_path)
    assert lock_arm5.check(repo) == ([], [])
    path, recorded = lock_arm5.write(repo, 1)
    assert path == Path("benchmark/lock-arm5-1.json")
    assert set(recorded.files) == set(lock_arm5.DEPENDENCIES[1])
    assert recorded.previous_sha256 is None
    assert recorded.written_from_commit == git(repo, "rev-parse", "HEAD").strip()
    assert lock_arm5.check(repo) == ([], ["benchmark/lock-arm5-1.json"])
    with pytest.raises(lock_arm5.LockArm5Error, match="never overwritten"):
        lock_arm5.write(repo, 1)


def test_the_dependencies_name_the_files_the_doc_names() -> None:
    assert set(lock_arm5.DEPENDENCIES[1]) == {
        "benchmark/arm5/held-out-v1.toml",
        "benchmark/arm5/order-training-v1.txt",
        "benchmark/arm5/order-validation-v1.txt",
        "benchmark/arm5/train.py",
        "benchmark/arm5/pod.sh",
        "benchmark/arm5/compare_gguf.py",
        "benchmark/export/export.sh",
        "benchmark/export/Modelfile",
        "benchmark/arm5/Modelfile.teacher",
    }
    for name in lock_arm5.DEPENDENCIES[1]:
        if name not in {path.as_posix() for path in draws.FILES}:
            assert (ROOT / name).is_file(), name


def test_a_changed_or_missing_file_fails_the_check_and_is_fixed_by_a_second_lock(
    tmp_path: Path,
) -> None:
    repo = a_repo(tmp_path)
    lock_arm5.write(repo, 1)
    (repo / "benchmark/arm5/pod.sh").write_text("changed\n", encoding="utf-8")
    problems, _ = lock_arm5.check(repo)
    assert problems and "pod.sh" in problems[0]
    with pytest.raises(lock_arm5.LockArm5Error, match="not committed"):
        lock_arm5.write(repo, 1)
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "fix")
    path, _ = lock_arm5.write(repo, 1)
    assert path == Path("benchmark/lock-arm5-1-2.json")
    assert lock_arm5.current(repo, 1) == path
    assert lock_arm5.check(repo)[0] == []
    (repo / "benchmark/arm5/Modelfile.teacher").unlink()
    assert lock_arm5.check(repo)[0]


@pytest.mark.parametrize("how", ["untracked", "modified", "ignored"])
def test_write_refuses_a_file_that_is_not_committed_as_it_is(tmp_path: Path, how: str) -> None:
    repo = a_repo(tmp_path, commit=False)
    names = [p for p in lock_arm5.DEPENDENCIES[1] if p != "benchmark/arm5/train.py"]
    git(repo, "add", *names, "benchmark/arm5/addendum-1.toml", "benchmark/lock.json")
    if how == "modified":
        git(repo, "add", "benchmark/arm5/train.py")
    if how == "ignored":
        (repo / ".gitignore").write_text("train.py\n", encoding="utf-8")
    git(repo, "commit", "-qm", "partial")
    if how == "modified":
        (repo / "benchmark/arm5/train.py").write_text("other\n", encoding="utf-8")
    with pytest.raises(lock_arm5.LockArm5Error):
        lock_arm5.write(repo, 1)
    assert not (repo / "benchmark/lock-arm5-1.json").exists()


def test_stage_2_names_stage_1s_lock_and_needs_it(tmp_path: Path) -> None:
    repo = a_repo(tmp_path)
    with pytest.raises(lock_arm5.LockArm5Error, match="stage 1"):
        lock_arm5.write(repo, 2)
    lock_arm5.write(repo, 1)
    measured = addendum.load_measurements(measurements_file(tmp_path))
    addendum.write(repo, addendum.template_stage2(measured, Decimal("0")))
    for name in lock_arm5.DEPENDENCIES[2]:
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        (repo / name).write_text("{}\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "stage 2")
    path, recorded = lock_arm5.write(repo, 2)
    first = (repo / "benchmark/lock-arm5-1.json").read_bytes()
    assert recorded.previous_sha256 == __import__("hashlib").sha256(first).hexdigest()
    assert lock_arm5.check(repo) == ([], ["benchmark/lock-arm5-1.json", path.as_posix()])
    (repo / "benchmark/lock-arm5-1.json").unlink()
    assert any("stage 1" in problem for problem in lock_arm5.check(repo)[0])


def test_an_unreadable_addendum_is_never_locked(tmp_path: Path) -> None:
    repo = a_repo(tmp_path, commit=False)
    path = repo / "benchmark/arm5/addendum-1.toml"
    path.chmod(0o644)
    path.write_text("stage = 1\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "x")
    with pytest.raises(addendum.AddendumError):
        lock_arm5.write(repo, 1)


def test_the_check_command_passes_and_says_so_with_no_lock(tmp_path: Path) -> None:
    said: list[str] = []
    env = arm5_cli.Env(say=said.append, root=tmp_path)
    assert arm5_cli.main(["lock-arm5-check"], env) == arm5_cli.EXIT_OK
    assert said == ["lock-arm5-check: no arm-5 lock yet; nothing to check"]
    (tmp_path / "benchmark").mkdir()
    (tmp_path / "benchmark/lock-arm5-oops.json").write_text("{}", encoding="utf-8")
    assert arm5_cli.main(["lock-arm5-check"], env) == arm5_cli.EXIT_FAILED, "a stray name fails"
    (tmp_path / "benchmark/lock-arm5-oops.json").unlink()
    (tmp_path / "benchmark/lock-arm5-1-1.json").write_text("{}", encoding="utf-8")
    assert arm5_cli.main(["lock-arm5-check"], env) == arm5_cli.EXIT_FAILED, "-1 is never used"


def test_the_lock_command_writes_only_with_write(tmp_path: Path) -> None:
    repo = a_repo(tmp_path)
    said: list[str] = []
    env = arm5_cli.Env(say=said.append, root=repo)
    assert arm5_cli.main(["lock-arm5", "--stage", "1"], env) == arm5_cli.EXIT_OK
    assert not (repo / "benchmark/lock-arm5-1.json").exists()
    assert arm5_cli.main(["lock-arm5", "--stage", "1", "--write"], env) == arm5_cli.EXIT_OK
    assert arm5_cli.main(["lock-arm5", "--stage", "1", "--write"], env) == arm5_cli.EXIT_FAILED
    shutil.rmtree(repo / "benchmark/export")
    assert arm5_cli.main(["lock-arm5-check"], env) == arm5_cli.EXIT_FAILED
