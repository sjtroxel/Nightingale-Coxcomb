"""The pod-side files: train.py's and compare_gguf.py's pure parts, pod.sh, export.sh and the Modelfile.

The files under ``benchmark/`` are loaded by path with the standard library alone (their heavy imports
are inside functions). Nothing here rents, downloads or starts anything: ``pod.sh``'s timer is run with
stub ``curl`` and ``runpodctl`` on ``PATH``.
"""

from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

from nightingale_coxcomb.arm5 import addendum

ROOT = Path(__file__).resolve().parents[1]
ARM5 = ROOT / "benchmark/arm5"
POD = ARM5 / "pod.sh"
EXPORT = ROOT / "benchmark/export/export.sh"


def load(name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(f"pod_{name}", ARM5 / f"{name}.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # dataclasses look their module up
    spec.loader.exec_module(module)
    return module


train = load("train")
compare = load("compare_gguf")


def tokenize(text: str) -> list[int]:
    """A fake tokenizer: ``<|im_end|>`` is one token (7), every other character one token."""
    out: list[int] = []
    rest = text
    while rest:
        if rest.startswith("<|im_end|>"):
            out.append(7)
            rest = rest[len("<|im_end|>") :]
        else:
            out.append(100 + ord(rest[0]) % 50)
            rest = rest[1:]
    return out


def record(
    prompt: str = "abc", completion: str = "de<|im_end|>", tokens: int = 3
) -> dict[str, Any]:
    return {"request_id": "r", "prompt": prompt, "completion": completion, "prompt_tokens": tokens}


# --- train.py ---------------------------------------------------------------------------------


def test_the_labels_mask_the_prompt_and_keep_the_completion() -> None:
    found = train.encode(record(), tokenize, 16)
    assert found["input_ids"] == tokenize("abc") + tokenize("de<|im_end|>")
    assert found["labels"] == [-100, -100, -100, *tokenize("de<|im_end|>")]
    assert len(found["labels"]) == len(found["input_ids"]) == 6 and found["input_ids"][-1] == 7


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"tokens": 4}, "on the laptop"),
        ({"completion": "de"}, "does not end with"),
        ({"completion": ""}, "does not end with"),
    ],
)
def test_a_wrong_record_is_refused(changes: dict[str, Any], message: str) -> None:
    with pytest.raises(train.TrainError, match=message):
        train.encode(record(**changes), tokenize, 16)


def test_a_record_over_the_maximum_is_refused_not_truncated() -> None:
    with pytest.raises(train.TrainError, match="max_seq_length"):
        train.encode(record(), tokenize, 5)


def test_the_collators_labels_pass_only_when_they_are_the_ones_built() -> None:
    built = train.encode(record(), tokenize, 16)["labels"]
    assert train.mask_problems(built, built) == []
    assert train.mask_problems([*built, -100, -100], built) == [], "masked padding is fine"
    # An old collator that rebuilt the labels from input_ids: nothing masked, the prompt trained on.
    rebuilt = train.encode(record(), tokenize, 16)["input_ids"]
    assert "0 positions masked, not 3" in train.mask_problems(rebuilt, built)[0]
    assert train.mask_problems([*built, 5], built) == ["the collator's padding is not masked"]
    assert "returned 2 labels" in train.mask_problems(built[:2], built)[0]


def test_the_adapted_modules_are_counted_by_part_and_name() -> None:
    names = [
        "base_model.model.model.language_model.layers.3.self_attn.q_proj",
        "base_model.model.model.language_model.layers.7.self_attn.q_proj",
        "base_model.model.model.language_model.layers.0.mlp.gate_proj",
        "base_model.model.model.visual.blocks.0.mlp.linear_fc1",
        "base_model.model.mtp.layers.0.mlp.down_proj",
    ]
    assert train.adapted_modules(names) == {
        "language:gate_proj": 1,
        "language:q_proj": 2,
        "mtp:down_proj": 1,
        "visual:linear_fc1": 1,
    }


def test_the_best_epoch_is_the_lowest_loss_and_a_tie_is_the_earlier() -> None:
    assert train.best_epoch({1: 0.5, 2: 0.4, 3: 0.45}) == 2
    assert train.best_epoch({3: 0.4, 1: 0.4, 2: 0.5}) == 1
    for bad in ({}, {1: float("nan")}, {1: float("inf")}):
        with pytest.raises(train.TrainError):
            train.best_epoch(bad)


def test_the_training_arguments_come_from_the_addendum() -> None:
    training = addendum.template_stage1(ROOT).model_dump(mode="json")["training"]
    lora = train.lora_arguments(training)
    assert (lora["r"], lora["lora_alpha"], lora["lora_dropout"], lora["bias"]) == (
        16,
        16,
        0.0,
        "none",
    )
    assert lora["target_modules"] == list(addendum.TARGET_MODULES)
    assert lora["random_state"] == 20261202
    args = train.trainer_arguments(training, records=50, epochs=1, output="o")
    assert args["learning_rate"] == 2e-4 and args["weight_decay"] == 0.01
    assert args["optim"] == "adamw_8bit" and args["bf16"] is True
    assert args["gradient_accumulation_steps"] == 16 and args["per_device_train_batch_size"] == 1
    assert args["lr_scheduler_type"] == "linear" and args["max_length"] == 16384
    assert args["dataset_kwargs"] == {"skip_prepare_dataset": True}
    assert args["eval_strategy"] == "epoch" and args["seed"] == 20261202
    assert train.total_steps(50, 16, 1) == 4 and args["warmup_steps"] == 1
    assert train.trainer_arguments(training, 3000, 3, "o")["warmup_steps"] == 29  # 5% of 564


def test_the_weights_check_is_exact(tmp_path: Path) -> None:
    (tmp_path / "a.json").write_bytes(b"abc")
    listed = [("a.json", 3, "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")]
    assert train.check_weights(tmp_path, listed) == []
    assert train.check_weights(tmp_path, [("a.json", 4, "x")]) == ["wrong size: a.json"]
    assert train.check_weights(tmp_path, [("a.json", 3, "0" * 64)]) == ["wrong SHA-256: a.json"]
    assert train.check_weights(tmp_path, [*listed, ("b", 1, "x")]) == ["missing: b"]
    (tmp_path / "extra").write_bytes(b"1")
    assert train.check_weights(tmp_path, listed) == ["not in the weights list: extra"]


def test_the_real_weights_list_parses_and_its_non_weight_files_are_copied(tmp_path: Path) -> None:
    listed = train.parse_weights_list(train.WEIGHTS_LIST.read_text(encoding="utf-8"))
    names = train.publisher_files(listed)
    assert "config.json" in names and "tokenizer.json" in names
    assert not [n for n in names if "safetensors" in n]
    assert len(names) == len(listed) - 3
    source, merged = tmp_path / "w", tmp_path / "m"
    source.mkdir()
    merged.mkdir()
    for name in names:
        (source / name).write_text(name)
    (merged / "config.json").write_text("Unsloth's")
    assert train.copy_publisher_files(source, merged, listed) == names
    assert (merged / "config.json").read_text() == "config.json", "overwritten by the publisher's"


def test_records_are_read_split_on_newlines_only(tmp_path: Path) -> None:
    path = tmp_path / "t.jsonl"
    value = record(completion="a\u2028b\u0085c<|im_end|>")
    path.write_text(json.dumps(value, ensure_ascii=False) + "\n", encoding="utf-8")
    assert train.read_records(path) == [value]
    path.write_text('{"request_id": "r"}\n', encoding="utf-8")
    with pytest.raises(train.TrainError, match="lacks"):
        train.read_records(path)


def test_a_bad_weights_folder_stops_before_any_model_is_loaded(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    stage = tmp_path / "addendum-1.toml"
    stage.write_text(addendum.render(addendum.template_stage1(ROOT)), encoding="utf-8")
    argv = ["--weights", str(tmp_path), "--out", str(tmp_path / "out"), "--addendum", str(stage)]
    assert train.main([*argv, "--steps", "0"]) == 1
    assert "not the publisher's" in capsys.readouterr().err
    assert "torch" not in sys.modules and not (tmp_path / "out").exists()


def test_the_frozen_base_is_kept_bf16_before_unsloth_is_imported(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """The Part 1 rental's finding (deviations entry 7): Unsloth 2026.12 runs the frozen base in int8 on a
    3090 unless ``UNSLOTH_LORA_BASE_INT8=0``. ``main`` sets it before anything can import Unsloth."""
    assert train.ENVIRONMENT == {"UNSLOTH_LORA_BASE_INT8": "0"}
    monkeypatch.delenv("UNSLOTH_LORA_BASE_INT8", raising=False)
    monkeypatch.delenv("HF_HUB_OFFLINE", raising=False)
    stage = tmp_path / "addendum-1.toml"
    stage.write_text(addendum.render(addendum.template_stage1(ROOT)), encoding="utf-8")
    argv = ["--weights", str(tmp_path), "--out", str(tmp_path / "out"), "--addendum", str(stage)]
    assert train.main([*argv, "--steps", "0"]) == 1  # refused at the weights check, before any load
    capsys.readouterr()
    assert os.environ["UNSLOTH_LORA_BASE_INT8"] == "0"
    assert "unsloth" not in sys.modules


# --- compare_gguf.py --------------------------------------------------------------------------


def t(name: str, data: bytes = b"1234", kind: str = "Q4_K", shape: Sequence[int] = (2, 2)) -> Any:
    return (name, kind, tuple(shape), data)


def test_equal_files_compare_equal() -> None:
    report = compare.compare([t("a"), t("b")], [t("b"), t("a")])
    assert report.equal and report.compared == 2 and report.names() == []


def test_every_difference_is_listed() -> None:
    a = [t("only_a"), t("bytes", b"1"), t("shape"), t("type")]
    b = [t("only_b"), t("bytes", b"2"), t("shape", shape=(4,)), t("type", kind="F32")]
    report = compare.compare(a, b)
    assert not report.equal
    assert (report.only_a, report.only_b) == (("only_a",), ("only_b",))
    assert dict(report.differ) == {"bytes": "bytes", "shape": "shape", "type": "type"}
    assert report.names() == ["bytes", "only_a", "only_b", "shape", "type"]
    with pytest.raises(ValueError, match="twice"):
        compare.compare([t("a"), t("a")], [])


def test_metadata_differences_are_listed() -> None:
    assert compare.compare_metadata({"a": "1", "b": "2"}, {"a": "1", "b": "3", "c": "4"}) == [
        "b",
        "c",
    ]


def test_the_lora_report_uses_the_gguf_names() -> None:
    names = [
        "blk.0.attn_q.weight",
        "blk.0.ffn_gate.weight",
        "blk.0.attn_output.weight",
        "blk.0.attn_qkv_gate.weight",
        "blk.0.ssm_out.weight",
        "blk.32.nextn.eh_proj.weight",
        "token_embd.weight",
    ]
    assert compare.outside_lora(names) == names[3:]


# --- pod.sh, export.sh, the Modelfile ---------------------------------------------------------


def run_pod(*args: str, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["bash", str(POD), *args],
        capture_output=True,
        text=True,
        timeout=60,
        env={**os.environ, **(env or {})},
        check=False,
    )


def test_both_scripts_are_valid_bash() -> None:
    for script in (POD, EXPORT):
        done = subprocess.run(["bash", "-n", str(script)], capture_output=True, check=False)
        assert done.returncode == 0, done.stderr


def test_the_usage_lists_every_step() -> None:
    done = run_pod()
    assert done.returncode == 2
    for step in (
        "deadman <minutes>",
        "deadman-status",
        "ollama ",
        "ollama-restart <P>",
        "warm ",
        "ollama-stop",
        "teacher",
        "train-env",
        "export-tools",
        "weights",
        "gpu-watch",
        "done <minutes>",
    ):
        assert step in done.stdout, step
    assert "set -euo" not in done.stdout


def test_the_key_is_never_echoed() -> None:
    for line in POD.read_text(encoding="utf-8").split("\n"):
        if "RUNPOD_API_KEY" in line and ("echo" in line or "printf" in line):
            pytest.fail(f"the key could reach the screen: {line}")


def test_only_the_timer_deletes_the_pod() -> None:
    text = POD.read_text(encoding="utf-8")
    assert text.count("-X DELETE") == 1 and "api.runpod.io/v2/pods/$RUNPOD_POD_ID" in text
    assert "runpodctl pod delete" not in text and "runpodctl remove" not in text


def stub(folder: Path, name: str, body: str) -> None:
    path = folder / name
    path.write_text(f"#!/usr/bin/env bash\n{body}\n", encoding="utf-8")
    path.chmod(0o755)


@pytest.fixture
def stubs(tmp_path: Path) -> dict[str, str]:
    folder = tmp_path / "bin"
    folder.mkdir()
    stub(folder, "curl", f'printf "%s\\n" "$@" >> {tmp_path}/curl.args; printf "%s" "${{CODE}}"')
    stub(folder, "runpodctl", f'echo "$@" >> {tmp_path}/runpodctl.args')
    return {
        "PATH": f"{folder}:{os.environ['PATH']}",
        "NC_PROC_ENVIRON": str(tmp_path / "environ"),
        "NC_WORK": str(tmp_path / "work"),
        "RUNPOD_POD_ID": "pod123",
        "RUNPOD_API_KEY": "not-a-key",
    }


def test_the_timer_deletes_the_pod_and_logs_the_status(
    tmp_path: Path, stubs: dict[str, str]
) -> None:
    done = run_pod("_fire", "0", env={**stubs, "CODE": "200"})
    assert done.returncode == 0, done.stderr
    assert "HTTP 200" in done.stdout and "not-a-key" not in done.stdout
    args = (tmp_path / "curl.args").read_text()
    assert "DELETE" in args and "https://api.runpod.io/v2/pods/pod123" in args
    assert not (tmp_path / "runpodctl.args").exists()


def test_a_refused_delete_stops_the_pod_instead(tmp_path: Path, stubs: dict[str, str]) -> None:
    done = run_pod("_fire", "0", env={**stubs, "CODE": "403"})
    assert done.returncode == 0, done.stderr
    assert "HTTP 403" in done.stdout
    assert (tmp_path / "runpodctl.args").read_text() == "pod stop pod123\n"


def test_no_pod_id_or_key_means_no_timer(tmp_path: Path, stubs: dict[str, str]) -> None:
    (tmp_path / "environ").write_bytes(b"HOME=/x\0")
    for missing in ("RUNPOD_POD_ID", "RUNPOD_API_KEY"):
        done = run_pod("deadman", "5", env={**stubs, missing: ""})
        assert done.returncode == 1 and "NOT armed" in done.stderr
    assert not (tmp_path / "work/deadman.pid").exists()


def test_the_pods_first_processes_variables_are_used_in_an_ssh_session(
    tmp_path: Path, stubs: dict[str, str]
) -> None:
    (tmp_path / "environ").write_bytes(b"A=1\0RUNPOD_POD_ID=pod999\0RUNPOD_API_KEY=not-a-key\0")
    done = run_pod(
        "_fire", "0", env={**stubs, "CODE": "204", "RUNPOD_POD_ID": "", "RUNPOD_API_KEY": ""}
    )
    assert done.returncode == 0, done.stderr
    assert "pod999" in (tmp_path / "curl.args").read_text()


@pytest.mark.parametrize("minutes", ["0", "-1", "x", ""])
def test_a_bad_minute_count_arms_nothing(minutes: str, stubs: dict[str, str]) -> None:
    done = run_pod("deadman", minutes, env=stubs)
    assert done.returncode == 1 and "whole number" in done.stderr


def test_a_timer_is_armed_reported_and_replaced(tmp_path: Path, stubs: dict[str, str]) -> None:
    if shutil.which("setsid") is None:
        pytest.skip("no setsid on this machine")
    env = {**stubs, "CODE": "200"}
    first = run_pod("deadman", "60", env=env)
    assert first.returncode == 0, first.stderr
    pid = int((tmp_path / "work/deadman.pid").read_text())
    try:
        assert "a timer is running" in run_pod("deadman-status", env=env).stdout
        second = run_pod("done", "45", env=env)
        assert second.returncode == 0, second.stderr
        new = int((tmp_path / "work/deadman.pid").read_text())
        old = Path(f"/proc/{pid}/cmdline")
        assert new != pid and (not old.exists() or not old.read_bytes()), (
            "the earlier timer is dead"
        )
    finally:
        os.killpg(int((tmp_path / "work/deadman.pid").read_text()), 9)
    assert not (tmp_path / "curl.args").exists(), "nothing fired"


WARM_ADDENDUM = """
[teacher]
model = "nc-qwen3.5-27b-teacher"
[teacher.settings]
num_ctx = 16384
"""


def ollama_stub(folder: Path, log: Path, created: bool) -> None:
    """A curl that answers Ollama's /api/tags, /api/generate and /api/ps, and logs each call's arguments."""
    models = (
        '{"models": [{"name": "nc-qwen3.5-27b-teacher:latest", "digest": "abc"}]}'
        if created
        else '{"models": []}'
    )
    stub(
        folder,
        "curl",
        f"""printf "%s\\n" "$@" >> {log}
case "$*" in
  *api/tags*) echo '{models}' ;;
  *api/generate*) echo '{{"done": true}}' ;;
  *api/ps*) echo '{{"models": [{{"name": "nc-qwen3.5-27b-teacher:latest", "context_length": 16384, "size_vram": 5, "size": 5}}]}}' ;;
esac""",
    )


def test_warm_loads_the_teacher_at_the_addendums_context(tmp_path: Path) -> None:
    folder = tmp_path / "bin"
    folder.mkdir()
    ollama_stub(folder, tmp_path / "curl.args", created=True)
    (tmp_path / "addendum.toml").write_text(WARM_ADDENDUM, encoding="utf-8")
    env = {"PATH": f"{folder}:{os.environ['PATH']}", "NC_ADDENDUM": str(tmp_path / "addendum.toml")}
    done = run_pod("warm", env=env)
    assert done.returncode == 0, done.stderr
    assert "context 16384" in done.stdout
    args = (tmp_path / "curl.args").read_text()
    assert (
        '"model": "nc-qwen3.5-27b-teacher", "keep_alive": -1, "options": {"num_ctx": 16384}' in args
    )


def test_warm_before_the_teacher_exists_loads_nothing(tmp_path: Path) -> None:
    folder = tmp_path / "bin"
    folder.mkdir()
    ollama_stub(folder, tmp_path / "curl.args", created=False)
    (tmp_path / "addendum.toml").write_text(WARM_ADDENDUM, encoding="utf-8")
    env = {"PATH": f"{folder}:{os.environ['PATH']}", "NC_ADDENDUM": str(tmp_path / "addendum.toml")}
    done = run_pod("warm", env=env)
    assert done.returncode == 0, done.stderr
    assert "not created yet" in done.stdout
    assert "api/generate" not in (tmp_path / "curl.args").read_text()


def test_export_sh_with_no_variable_set_runs_the_same_commands() -> None:
    text = EXPORT.read_text(encoding="utf-8")
    assert "EXPORT_WEIGHTS=${EXPORT_WEIGHTS:-weights}\n" in text
    assert "EXPORT_NAME=${EXPORT_NAME:-base}\n" in text
    assert "MODEL_NAME=${MODEL_NAME:-nc-qwen3.5-4b-base}\n" in text
    rendered = (
        text.replace('"$EXPORT_WEIGHTS"', "weights")
        .replace('"${EXPORT_NAME}-bf16.gguf"', "base-bf16.gguf")
        .replace('"${EXPORT_NAME}-q4_k_m.gguf"', "base-q4_k_m.gguf")
        .replace("'${EXPORT_NAME}-q4_k_m.gguf'", "'base-q4_k_m.gguf'")
    )
    for command in (
        "convert_hf_to_gguf.py weights \\\n      --outtype bf16 --outfile base-bf16.gguf 2>&1",
        'llama-quantize" base-bf16.gguf base-q4_k_m.gguf Q4_K_M 2>&1',
        "sha256sum base-q4_k_m.gguf\n",
        "gguf.GGUFReader('base-q4_k_m.gguf')",
        'cp "$HERE/Modelfile" Modelfile',
        "mkdir -p weights",
        'out="weights/$path"',
    ):
        assert command in rendered, command


@pytest.mark.parametrize(("name", "from_line"), [(None, "base"), ("toy", "toy")])
def test_export_load_writes_the_modelfile_for_its_name(
    tmp_path: Path, name: str | None, from_line: str
) -> None:
    folder = tmp_path / "bin"
    folder.mkdir()
    stub(folder, "ollama", f'echo "$@" > {tmp_path}/ollama.args')
    env = {**os.environ, "EXPORT_DIR": str(tmp_path), "OLLAMA": str(folder / "ollama")}
    env.pop("EXPORT_NAME", None)
    env.pop("MODEL_NAME", None)
    if name:
        env |= {"EXPORT_NAME": name, "MODEL_NAME": "nc-toy"}
    done = subprocess.run(
        ["bash", str(EXPORT), "load"], env=env, capture_output=True, text=True, check=False
    )
    assert done.returncode == 0, done.stderr
    modelfile = (tmp_path / "Modelfile").read_text(encoding="utf-8")
    assert f"FROM ./{from_line}-q4_k_m.gguf\n" in modelfile
    original = (ROOT / "benchmark/export/Modelfile").read_text(encoding="utf-8")
    assert modelfile == original.replace("base-q4_k_m", f"{from_line}-q4_k_m")
    expected = "nc-toy" if name else "nc-qwen3.5-4b-base"
    assert (tmp_path / "ollama.args").read_text() == f"create {expected} -f Modelfile\n"


def test_the_teachers_modelfile_has_the_base_arms_lines() -> None:
    def lines(path: Path) -> list[str]:
        return [
            line
            for line in path.read_text(encoding="utf-8").split("\n")
            if line.startswith(("TEMPLATE", "RENDERER", "PARSER", "PARAMETER"))
        ]

    teacher = ARM5 / "Modelfile.teacher"
    assert lines(teacher) == lines(ROOT / "benchmark/export/Modelfile")
    assert f"\nFROM ./{addendum.TEACHER_FILE}\n" in teacher.read_text(encoding="utf-8")
