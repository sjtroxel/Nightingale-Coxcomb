"""The arm-5 addendum (Phase 4 Part 1 IMPLEMENTATION doc §6): three write-once stages, each strict.

``benchmark/arm5/addendum-1.toml`` (hashed before the teacher's first call), ``addendum-2.toml`` (after
the toy run) and ``addendum-3.toml`` (Part 2, after the export). Every model refuses an unknown or missing
key and has no default. **Stage 1 holds the doc §6.2 table's values**, rendered from the constants here;
the teacher's sampling settings and Ollama's version are read from ``eval-v1.toml``'s ``[local]``, so the
teacher and the base arm cannot drift apart. Stage 2 holds only measurements and computations from them:
no training setting. Stage 3 (Part 2) holds arm 5's identity and both rentals' cards.

Money and measured rates are written as TOML strings and read as ``Decimal``, never as a float.
"""

from __future__ import annotations

import json
import tomllib
from collections.abc import Mapping
from decimal import Decimal
from pathlib import Path
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from nightingale_coxcomb.arm5 import draws, size
from nightingale_coxcomb.run import eval_settings, store

FOLDER = Path("benchmark/arm5")
STAGES = (1, 2, 3)

# The teacher (D2; docs/phases/evidence/phase-4/checks.md).
TEACHER_REPO = "bartowski/Qwen_Qwen3.5-27B-GGUF"
TEACHER_REVISION = "d7b113c40283f4d99f4eb0ec20d126ad653cc736"
TEACHER_FILE = "Qwen_Qwen3.5-27B-Q4_K_M.gguf"
TEACHER_BYTES = 17_984_872_928
TEACHER_SHA256 = "81657841d62f1821c748d0fea6c260b7d3508844fe4e9250253ef81c4e4d9edf"
TEACHER_MODEL = "nc-qwen3.5-27b-teacher"
TEACHER_MODELFILE = "benchmark/arm5/Modelfile.teacher"

PARALLEL_CALLS = 20  # the timing run's calls
PARALLEL_MIN_VALID = 18  # planning/07 §10.1's threshold

# The training settings (§6.2's row; Unsloth's guides).
BASE_MODEL = "Qwen/Qwen3.5-4B"
BASE_REVISION = "851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a"
TARGET_MODULES = ("q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj")
MAX_SEQ_LENGTH = 16384
TRAINING_SEED = 20261202

EXPORT_SCRIPT = "benchmark/export/export.sh"
EXPORT_MODELFILE = "benchmark/export/Modelfile"
LLAMA_TAG = "b12931"
QUANTIZATION = "Q4_K_M"

Sha256 = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
Sha40 = Annotated[str, Field(pattern=r"^[0-9a-f]{40}$")]
Positive = Annotated[Decimal, Field(gt=0, allow_inf_nan=False)]
NotNegative = Annotated[Decimal, Field(ge=0, allow_inf_nan=False)]


class AddendumError(Exception):
    """The addendum (or its measurements) cannot be read or written as asked. Nothing was written."""


class _Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


# --- stage 1 -----------------------------------------------------------------------------------


class TeacherSettings(_Frozen):
    num_ctx: int
    num_predict: int
    seed: int
    top_k: int
    top_p: float
    presence_penalty: float
    think: Literal[False]


class Teacher(_Frozen):
    repo: str
    revision: Sha40
    file: str
    bytes: Annotated[int, Field(gt=0, strict=True)]
    sha256: Sha256
    model: str  # the name `ollama create` gives it (§7.1; the training builder refuses any other)
    ollama_version: str
    modelfile: str
    parallel_rule: str
    parallel_calls: int
    parallel_min_valid: int
    settings: TeacherSettings


class DrawsTable(_Frozen):
    held_out: str
    training_ordering: str
    validation_ordering: str
    held_out_seed: int
    training_seed_base: int
    validation_seed_base: int


class Sample(_Frozen):
    size_rule: str
    min_calls: int
    max_calls: int
    validation_divisor: int
    headroom: str
    validation_factor: str


class TrainingFile(_Frozen):
    patients: str
    model: str
    parse: str
    drop: tuple[str, ...]
    completion_suffix: str
    split: str


class Training(_Frozen):
    base_model: str
    base_revision: Sha40
    precision: str
    lora_r: int
    lora_alpha: int
    lora_dropout: float
    target_modules: tuple[str, ...]
    bias: str
    learning_rate: float
    lr_scheduler: str
    warmup_fraction: float
    weight_decay: float
    optimizer: str
    batch_size: int
    accumulation_steps: int
    loss: str
    max_seq_length: int
    max_epochs: int
    seed: int
    stopping: str


class Export(_Frozen):
    script: str
    llama_cpp_tag: str
    quantization: str
    modelfile: str


class Stage1(_Frozen):
    stage: Literal[1]
    teacher: Teacher
    draws: DrawsTable
    sample: Sample
    training_file: TrainingFile
    training: Training
    export: Export


# --- stage 2 -----------------------------------------------------------------------------------


class Card(_Frozen):
    gpu: str
    cloud: Literal["community", "secure"]
    price_usd_per_hour: Positive
    price_read_on: str


class TeacherRun(_Frozen):
    ollama_manifest_digest: Sha256
    parallel: Annotated[int, Field(ge=1, strict=True)]


class Rates(_Frozen):
    setup_minutes: NotNegative
    seconds_per_valid_answer: Positive
    train_tokens_per_second: Positive
    mean_training_tokens: Positive
    export_minutes: NotNegative
    transfer_minutes: NotNegative
    transfer_megabytes_per_second: Positive
    peak_gpu_memory_mib: Positive


class Size(_Frozen):
    a_usd: NotNegative
    t_usd: NotNegative
    fixed_usd: NotNegative
    remaining_usd: Decimal
    gpu_spent_usd: NotNegative
    n: int
    validation: int
    viable: bool


class Outcomes(_Frozen):
    toy_run: Literal["passed", "failed"]
    zero_step: Literal["passed", "failed"]


class Stage2(_Frozen):
    stage: Literal[2]
    card: Card
    teacher: TeacherRun
    rates: Rates
    size: Size
    outcomes: Outcomes


# --- stage 3 (Part 2 writes it) ----------------------------------------------------------------


class Stage3(_Frozen):
    """Arm 5's identity (Part 2 IMPLEMENTATION doc §5.4, D6): the exported GGUF, the digest Ollama gives the
    model made from it, the adapter's hash, the epoch kept, and the two rentals' cards and prices (flat:
    the four original values keep their place, the rentals' six follow)."""

    stage: Literal[3]
    exported_gguf_sha256: Sha256
    ollama_manifest_digest: Sha256
    adapter_sha256: Sha256
    chosen_epoch: Annotated[int, Field(ge=1, strict=True)]
    teacher_gpu: str
    teacher_cloud: Literal["community", "secure"]
    teacher_price_usd_per_hour: Positive
    training_gpu: str
    training_cloud: Literal["community", "secure"]
    training_price_usd_per_hour: Positive


MODELS: Mapping[int, type[_Frozen]] = {1: Stage1, 2: Stage2, 3: Stage3}


# --- the measurements stage 2 is rendered from --------------------------------------------------


class Measurements(_Frozen):
    """``docs/phases/evidence/phase-4/measurements.json``: what `arm5 timing` and the toy run's record give.

    Every key is required; a missing number is never zero.
    """

    gpu: str
    cloud: Literal["community", "secure"]
    price_usd_per_hour: Positive
    price_read_on: str
    teacher_manifest_digest: Sha256
    parallel: Annotated[int, Field(ge=1, strict=True)]
    setup_minutes: NotNegative
    seconds_per_valid_answer: Positive
    train_tokens_per_second: Positive
    mean_training_tokens: Positive
    export_minutes: NotNegative
    transfer_minutes: NotNegative
    transfer_megabytes_per_second: Positive
    peak_gpu_memory_mib: Positive
    toy_run: Literal["passed", "failed"]
    zero_step: Literal["passed", "failed"]

    def size_inputs(self) -> size.SizeInputs:
        return size.SizeInputs(
            price_usd_per_hour=self.price_usd_per_hour,
            seconds_per_valid_answer=self.seconds_per_valid_answer,
            setup_minutes=self.setup_minutes,
            train_tokens_per_second=self.train_tokens_per_second,
            mean_training_tokens=self.mean_training_tokens,
            export_minutes=self.export_minutes,
            transfer_minutes=self.transfer_minutes,
        )


# --- the files stage 3 is rendered from ---------------------------------------------------------------

EVIDENCE = Path("docs/phases/evidence/phase-4")
EXPORT_RECORD = EVIDENCE / "arm5-export.json"  # ``check_export.py``'s output
RENTALS = EVIDENCE / "rentals.json"  # the two rentals' cards and prices, written by hand
TRAINING_EVIDENCE = (
    EVIDENCE / "training"
)  # losses.json, MERGE-RECORD.json, summary.json, the freeze
TRAINING_FREEZE = Path("benchmark/arm5/pip-freeze-train.txt")  # the toy's versions (Part 2 D5)
FINE_MODEL = "nc-qwen3.5-4b-fine"  # tests keep this equal to ``run/gate.FINE_MODEL``


class ExportCheck(_Frozen):
    """``arm5-export.json``: ``benchmark/arm5/check_export.py``'s verdict on arm 5's GGUF against the base
    arm's. Every key is required."""

    fine_gguf_sha256: Sha256
    base_gguf_sha256: Sha256
    tensors_in_fine: Annotated[int, Field(ge=0, strict=True)]
    tensors_in_base: Annotated[int, Field(ge=0, strict=True)]
    tensors_in_both: Annotated[int, Field(ge=0, strict=True)]
    tensors_differing: Annotated[int, Field(ge=0, strict=True)]
    differing_tensors: tuple[str, ...]
    metadata_keys_differing: tuple[str, ...]
    failed_conditions: tuple[str, ...]
    verdict: Literal["passed", "failed"]


class Rentals(_Frozen):
    """``rentals.json``: each rental's card and price (D6: recorded in stage 3). Every key is required."""

    teacher_gpu: str
    teacher_cloud: Literal["community", "secure"]
    teacher_price_usd_per_hour: Positive
    training_gpu: str
    training_cloud: Literal["community", "secure"]
    training_price_usd_per_hour: Positive


def _load_json[M: _Frozen](model: type[M], path: Path, what: str) -> M:
    try:
        return model.model_validate(
            json.loads(path.read_text(encoding="utf-8"), parse_float=Decimal)
        )
    except (OSError, ValueError, ValidationError) as error:
        raise AddendumError(f"cannot read {what} {path}: {error}") from error


def load_export_check(path: Path) -> ExportCheck:
    return _load_json(ExportCheck, path, "the export check")


def load_rentals(path: Path) -> Rentals:
    return _load_json(Rentals, path, "the rentals")


def chosen_epoch(losses_path: Path, merge_path: Path) -> int:
    """The epoch stage 3 records: ``MERGE-RECORD.json``'s epoch, **and** the epoch with the lowest validation
    loss in ``losses.json`` (a tie goes to the earlier, as ``train.py``'s ``best_epoch`` picks). The two must
    agree, and so must ``losses.json``'s own ``chosen_epoch`` if it has one."""
    try:
        losses = json.loads(losses_path.read_text(encoding="utf-8"))
        merged = json.loads(merge_path.read_text(encoding="utf-8"))
        validation = {int(epoch): loss for epoch, loss in losses["validation"].items()}
        merged_epoch = merged["epoch"]
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        raise AddendumError(
            f"cannot read the training record ({losses_path}, {merge_path}): {error}"
        ) from error
    if not validation:
        raise AddendumError(f"{losses_path} has no validation loss")
    for epoch, loss in validation.items():
        if isinstance(loss, bool) or not isinstance(loss, int | float) or loss != loss:
            raise AddendumError(f"{losses_path}: epoch {epoch}'s validation loss is not a number")
    lowest = min(validation, key=lambda epoch: (validation[epoch], epoch))
    if (
        isinstance(merged_epoch, bool)
        or not isinstance(merged_epoch, int)
        or merged_epoch != lowest
    ):
        raise AddendumError(
            f"the merged epoch ({merged_epoch!r} in {merge_path}) is not the epoch with the lowest "
            f"validation loss in {losses_path} ({lowest})"
        )
    recorded = losses.get("chosen_epoch")
    if recorded is not None and recorded != lowest:
        raise AddendumError(f"{losses_path}'s own chosen_epoch ({recorded!r}) is not {lowest}")
    return lowest


def freeze_difference(root: Path) -> str | None:
    """Why rental B's freeze is not the toy's (Part 2 D5), or None if they are the same bytes."""
    name = TRAINING_EVIDENCE / "pip-freeze-train.txt"
    try:
        theirs = (root / name).read_bytes()
        ours = (root / TRAINING_FREEZE).read_bytes()
    except OSError as error:
        return f"cannot read the freezes: {error}"
    if theirs != ours:
        return f"{name} is not {TRAINING_FREEZE} byte for byte: Part 2 trained on other versions"
    return None


def template_stage3(
    export: ExportCheck, ollama_digest: str, adapter_sha256: str, epoch: int, rentals: Rentals
) -> Stage3:
    """Stage 3. Refused (``AddendumError``) unless the export check passed."""
    if export.verdict != "passed":
        raise AddendumError(
            f"the export check did not pass ({'; '.join(export.failed_conditions) or 'no reason given'}): "
            "stage 3 is not written"
        )
    return Stage3(
        stage=3,
        exported_gguf_sha256=export.fine_gguf_sha256,
        ollama_manifest_digest=ollama_digest,
        adapter_sha256=adapter_sha256,
        chosen_epoch=epoch,
        teacher_gpu=rentals.teacher_gpu,
        teacher_cloud=rentals.teacher_cloud,
        teacher_price_usd_per_hour=rentals.teacher_price_usd_per_hour,
        training_gpu=rentals.training_gpu,
        training_cloud=rentals.training_cloud,
        training_price_usd_per_hour=rentals.training_price_usd_per_hour,
    )


def load_measurements(path: Path) -> Measurements:
    try:
        data = json.loads(path.read_text(encoding="utf-8"), parse_float=Decimal)
        return Measurements.model_validate(data)
    except (OSError, ValueError, ValidationError) as error:
        raise AddendumError(f"cannot read the measurements {path}: {error}") from error


# --- reading -----------------------------------------------------------------------------------


def path_of(stage: int) -> Path:
    if stage not in STAGES:
        raise AddendumError(f"the addendum has stages 1, 2 and 3, not {stage}")
    return FOLDER / f"addendum-{stage}.toml"


def _load[M: _Frozen](model: type[M], path: Path) -> M:
    try:
        return model.model_validate(tomllib.loads(path.read_text(encoding="utf-8")))
    except (OSError, ValueError, ValidationError) as error:
        raise AddendumError(f"cannot read the addendum {path}: {error}") from error


def load_stage1(root: Path = Path()) -> Stage1:
    return _load(Stage1, root / path_of(1))


def load_stage2(root: Path = Path()) -> Stage2:
    return _load(Stage2, root / path_of(2))


def load(stage: int, root: Path = Path()) -> _Frozen:
    return _load(MODELS[stage], root / path_of(stage))


# --- the templates -----------------------------------------------------------------------------


def template_stage1(root: Path = Path()) -> Stage1:
    """Stage 1 from the doc's constants and ``eval-v1.toml``'s ``[local]``."""
    local = eval_settings.load_eval_settings(root / eval_settings.EVAL_SETTINGS).local
    return Stage1(
        stage=1,
        teacher=Teacher(
            repo=TEACHER_REPO,
            revision=TEACHER_REVISION,
            file=TEACHER_FILE,
            bytes=TEACHER_BYTES,
            sha256=TEACHER_SHA256,
            model=TEACHER_MODEL,
            ollama_version=local.ollama_version,
            modelfile=TEACHER_MODELFILE,
            parallel_rule=(
                "the parallel count with the lowest seconds per valid answer in the timing run, among "
                "those whose 20 replies were valid at least 18 times; a tie goes to the smaller count. "
                "Seconds per valid answer is the run's wall clock over its valid replies, with the teacher "
                "loaded at num_ctx before the run starts (pod.sh warm), so no run's clock holds the load"
            ),
            parallel_calls=PARALLEL_CALLS,
            parallel_min_valid=PARALLEL_MIN_VALID,
            settings=TeacherSettings(
                num_ctx=local.num_ctx,
                num_predict=local.num_predict,
                seed=local.seed,
                top_k=local.top_k,
                top_p=local.top_p,
                presence_penalty=local.presence_penalty,
                think=local.think,
            ),
        ),
        draws=DrawsTable(
            held_out=draws.HELD_OUT.as_posix(),
            training_ordering=draws.ORDER_TRAINING.as_posix(),
            validation_ordering=draws.ORDER_VALIDATION.as_posix(),
            held_out_seed=draws.held_out_seed(root / eval_settings.EVAL_SETTINGS),
            training_seed_base=draws.TRAINING_SEED_BASE,
            validation_seed_base=draws.VALIDATION_SEED_BASE,
        ),
        sample=Sample(
            size_rule=(
                "N = min(max_calls, floor((R - F) / (validation_factor * a + t))); arm 5 is cut if "
                "N < min_calls; validation is the first ceil(N / validation_divisor) calls"
            ),
            min_calls=size.MIN_CALLS,
            max_calls=size.MAX_CALLS,
            validation_divisor=size.VALIDATION_DIVISOR,
            headroom=str(size.HEADROOM),
            validation_factor=str(size.VALIDATION_FACTOR),
        ),
        training_file=TrainingFile(
            patients="TREC 2021 only",
            model="the teacher's manifest digest only",
            parse="planning/07 §6.1, by the frozen parser; replies kept whole",
            drop=("unparseable", "cut off", "refused", "no reply"),
            completion_suffix="<|im_end|>",
            split="validation is the held-out patients' calls; training is every other patient's",
        ),
        training=Training(
            base_model=BASE_MODEL,
            base_revision=BASE_REVISION,
            precision="bf16",
            lora_r=16,
            lora_alpha=16,
            lora_dropout=0.0,
            target_modules=TARGET_MODULES,
            bias="none",
            learning_rate=2e-4,
            lr_scheduler="linear",
            warmup_fraction=0.05,
            weight_decay=0.01,
            optimizer="adamw_8bit",
            batch_size=1,
            accumulation_steps=16,
            loss="completion tokens only",
            max_seq_length=MAX_SEQ_LENGTH,
            max_epochs=3,
            seed=TRAINING_SEED,
            stopping="the epoch with the lowest validation loss; a tie goes to the earlier epoch",
        ),
        export=Export(
            script=EXPORT_SCRIPT,
            llama_cpp_tag=LLAMA_TAG,
            quantization=QUANTIZATION,
            modelfile=EXPORT_MODELFILE,
        ),
    )


def template_stage2(measurements: Measurements, spent: Decimal) -> Stage2:
    """Stage 2: the card, the teacher's identity on the pod, the rates, N and V by §11, the outcomes."""
    result = size.compute(measurements.size_inputs(), spent)
    cent = Decimal("0.00000001")
    return Stage2(
        stage=2,
        card=Card(
            gpu=measurements.gpu,
            cloud=measurements.cloud,
            price_usd_per_hour=measurements.price_usd_per_hour,
            price_read_on=measurements.price_read_on,
        ),
        teacher=TeacherRun(
            ollama_manifest_digest=measurements.teacher_manifest_digest,
            parallel=measurements.parallel,
        ),
        rates=Rates(
            setup_minutes=measurements.setup_minutes,
            seconds_per_valid_answer=measurements.seconds_per_valid_answer,
            train_tokens_per_second=measurements.train_tokens_per_second,
            mean_training_tokens=measurements.mean_training_tokens,
            export_minutes=measurements.export_minutes,
            transfer_minutes=measurements.transfer_minutes,
            transfer_megabytes_per_second=measurements.transfer_megabytes_per_second,
            peak_gpu_memory_mib=measurements.peak_gpu_memory_mib,
        ),
        size=Size(
            a_usd=result.a.quantize(cent),
            t_usd=result.t.quantize(cent),
            fixed_usd=result.fixed.quantize(cent),
            remaining_usd=result.remaining,
            gpu_spent_usd=result.spent,
            n=result.n,
            validation=result.validation,
            viable=result.viable,
        ),
        outcomes=Outcomes(toy_run=measurements.toy_run, zero_step=measurements.zero_step),
    )


# --- rendering and writing ---------------------------------------------------------------------


def _toml_value(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int | float):
        return repr(value)
    if isinstance(value, list):
        return "[" + ", ".join(_toml_value(item) for item in value) + "]"
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    raise AddendumError(f"cannot write {type(value).__name__} to TOML")


def _toml_table(name: str, table: Mapping[str, Any], out: list[str]) -> None:
    out.append(f"\n[{name}]")
    nested: list[tuple[str, Mapping[str, Any]]] = []
    for key, value in table.items():
        if isinstance(value, dict):
            nested.append((f"{name}.{key}", value))
        else:
            out.append(f"{key} = {_toml_value(value)}")
    for child_name, child in nested:
        _toml_table(child_name, child, out)


def render(addendum: _Frozen) -> str:
    """The stage's TOML; read back and compared, so what is written is what was built."""
    data = addendum.model_dump(mode="json")
    stage = data.pop("stage")
    out = [
        "# The arm-5 addendum (Phase 4 Part 1 IMPLEMENTATION doc §6). Written once by `arm5 addendum`;",
        "# hashed by `lock-arm5`. Never edited: a fix is a new lock and an entry in the deviations log.",
        f"stage = {stage}",
    ]
    for key, value in data.items():
        if isinstance(value, dict):
            _toml_table(key, value, out)
        else:
            out.append(f"{key} = {_toml_value(value)}")
    text = "\n".join(out) + "\n"
    if type(addendum).model_validate(tomllib.loads(text)) != addendum:
        raise AddendumError("the rendered addendum does not read back to the same values")
    return text


def write(root: Path, addendum: _Frozen) -> Path:
    """Write one stage once (``addendum-<n>.toml``); refused if it exists."""
    stage: int = addendum.stage  # type: ignore[attr-defined]
    target = path_of(stage)
    if (root / target).exists():
        raise AddendumError(f"{target} already exists: an addendum stage is written once")
    (root / FOLDER).mkdir(parents=True, exist_ok=True)
    store.write_once(root / target, render(addendum).encode("utf-8"))
    return target
