"""The student's training on the rented machine (Phase 4 Part 1 IMPLEMENTATION doc §10.2). Never in uv.lock.

Runs in the pod's own venv (``pod.sh train-env``). Every heavy import is inside the function that needs it, so
the pure parts are tested on the laptop with the standard library alone.

1. **Before any model is loaded**, every file in ``--weights`` is checked against
   ``benchmark/export/weights-sha256.txt`` (path, size, SHA-256).
2. ``prompt`` and ``completion`` are tokenized **separately** and joined; labels are -100 over the prompt,
   so the loss is on the completion only. The prompt's token count must equal the record's (the laptop's
   count).
3. Unsloth loads ``Qwen3.5-4B`` in bf16 and adds the LoRA adapter with the stage-1 addendum's values; TRL's
   ``SFTTrainer`` trains on the pre-tokenized records (``skip_prepare_dataset``, which also means TRL does not
   truncate: a record longer than ``max_seq_length`` is refused here). The batches are made by
   ``DataCollatorForSeq2Seq``, which keeps the labels given; **before the first step, the first training and
   validation examples are passed through the trainer's own collator and refused unless the labels come out
   exactly as built** (an older TRL collator rebuilt labels from ``input_ids`` and would have trained on the
   prompt too; review of step 2, 2026-12-17). The modules that carry the adapter and the trainable weight
   count are recorded. After each epoch: the validation loss, the adapter saved to ``out/epoch-<k>/``, and
   ``losses.json``.
4. The epoch with the lowest validation loss (a tie: the earlier) is reloaded and merged into ``out/merged/``,
   and the publisher's non-weight files are copied over Unsloth's copies.

``--steps 0``: no training; an untouched adapter is created and merged into ``out/merged-zero/`` (§13.2).

**The frozen base stays bf16** (*fixed 2026-12-18, `lock-arm5-1-2.json`, deviations entry 7*): on the Part 1
rental's RTX 3090, Unsloth 2026.12 ran a LoRA's frozen 16-bit base in int8 by default ("int8 LoRA base on 128
Linear layers"), which stage 1's ``precision = "bf16"`` does not allow. ``main`` sets
``UNSLOTH_LORA_BASE_INT8=0`` before Unsloth is imported (the toy run set it by hand), and both records carry
the environment it ran with.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import shutil
import sys
import tomllib
from collections import Counter
from collections.abc import Callable, Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any

END_OF_TURN = "<|im_end|>"
IGNORE = -100
HERE = Path(__file__).resolve().parent
WEIGHTS_LIST = HERE.parent / "export" / "weights-sha256.txt"
# Set by ``main`` before any Unsloth import, and recorded: stage 1's bf16 holds for the frozen base too.
ENVIRONMENT = {"UNSLOTH_LORA_BASE_INT8": "0"}

Listed = list[tuple[str, int, str]]  # (path, size, SHA-256)


class TrainError(Exception):
    """The script cannot go on as asked."""


# --- the pure parts ------------------------------------------------------------------------------


def parse_weights_list(text: str) -> Listed:
    listed: Listed = []
    for line in text.split("\n"):
        if not line:
            continue
        path, size, sha = line.split(" ")
        listed.append((path, int(size), sha))
    if not listed:
        raise TrainError("the weights list is empty")
    return listed


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(1 << 20):
            digest.update(chunk)
    return digest.hexdigest()


def check_weights(folder: Path, listed: Listed) -> list[str]:
    """Every difference between the folder and the list: a missing, extra, short or changed file."""
    problems: list[str] = []
    wanted = {path for path, _, _ in listed}
    found = {p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file()}
    problems += [f"not in the weights list: {name}" for name in sorted(found - wanted)]
    for name, size, sha in listed:
        path = folder / name
        if not path.is_file():
            problems.append(f"missing: {name}")
        elif path.stat().st_size != size:
            problems.append(f"wrong size: {name}")
        elif _sha256(path) != sha:
            problems.append(f"wrong SHA-256: {name}")
    return problems


def publisher_files(listed: Listed) -> list[str]:
    """The publisher's files that are not weights: everything but the shards and their index."""
    return [
        name
        for name, _, _ in listed
        if not name.endswith(".safetensors") and not name.endswith(".safetensors.index.json")
    ]


def read_records(path: Path) -> list[dict[str, Any]]:
    """One JSON object per line, split on "\\n" only (a completion may hold U+2028)."""
    records = [json.loads(line) for line in path.read_text(encoding="utf-8").split("\n") if line]
    if not records:
        raise TrainError(f"{path} holds no record")
    for record in records:
        missing = {"request_id", "prompt", "completion", "prompt_tokens"} - set(record)
        if missing:
            raise TrainError(f"{path}: a record lacks {sorted(missing)}")
    return records


def encode(
    record: Mapping[str, Any], tokenize: Callable[[str], Sequence[int]], max_length: int
) -> dict[str, list[int]]:
    """``input_ids`` (prompt, then completion) and ``labels`` (-100 over the prompt's tokens)."""
    name = record["request_id"]
    if not record["completion"].endswith(END_OF_TURN):
        raise TrainError(f"{name}: the completion does not end with {END_OF_TURN}")
    prompt = list(tokenize(record["prompt"]))
    completion = list(tokenize(record["completion"]))
    if len(prompt) != record["prompt_tokens"]:
        raise TrainError(
            f"{name}: the prompt is {len(prompt)} tokens here and {record['prompt_tokens']} on the laptop"
        )
    if not completion:
        raise TrainError(f"{name}: the completion has no token")
    if len(prompt) + len(completion) > max_length:
        raise TrainError(
            f"{name}: {len(prompt) + len(completion)} tokens is over max_seq_length {max_length}; "
            "nothing is truncated"
        )
    return {
        "input_ids": prompt + completion,
        "labels": [IGNORE] * len(prompt) + completion,
    }


def mask_problems(collated: Sequence[int], built: Sequence[int]) -> list[str]:
    """How the collator's labels for one example differ from ``encode``'s: they must be equal, and any padding
    after them must be ``IGNORE``. An empty list is a pass."""
    problems: list[str] = []
    head, tail = list(collated[: len(built)]), list(collated[len(built) :])
    if len(collated) < len(built):
        problems.append(f"the collator returned {len(collated)} labels for {len(built)} tokens")
    elif head != list(built):
        masked_built = sum(1 for label in built if label == IGNORE)
        masked_found = sum(1 for label in head if label == IGNORE)
        problems.append(
            f"the collator's labels are not the ones built: {masked_found} positions masked, not "
            f"{masked_built} (the prompt's tokens)"
        )
    if any(label != IGNORE for label in tail):
        problems.append("the collator's padding is not masked")
    return problems


def adapted_modules(names: Iterable[str]) -> dict[str, int]:
    """How many modules of each kind carry the adapter, by part of the model and the module's own name
    (e.g. ``language:q_proj``): the record of what the seven target names reached in this checkpoint."""
    found: Counter[str] = Counter()
    for name in names:
        parts = name.split(".")
        part = "visual" if "visual" in parts else "mtp" if "mtp" in parts else "language"
        found[f"{part}:{parts[-1]}"] += 1
    return dict(sorted(found.items()))


def best_epoch(losses: Mapping[int, float]) -> int:
    """The epoch with the lowest validation loss; a tie goes to the earlier one."""
    if not losses:
        raise TrainError("no validation loss was recorded")
    for epoch, loss in losses.items():
        if not math.isfinite(loss):
            raise TrainError(f"epoch {epoch}'s validation loss is not a number: {loss}")
    return min(losses, key=lambda epoch: (losses[epoch], epoch))


def lora_arguments(training: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "r": training["lora_r"],
        "lora_alpha": training["lora_alpha"],
        "lora_dropout": training["lora_dropout"],
        "target_modules": list(training["target_modules"]),
        "bias": training["bias"],
        "random_state": training["seed"],
        "use_gradient_checkpointing": "unsloth",  # memory only; it changes no result
        "max_seq_length": training["max_seq_length"],
    }


def total_steps(records: int, accumulation: int, epochs: int, batch: int = 1) -> int:
    """Optimizer steps: each epoch's batches, grouped by ``accumulation`` (a last partial group counts)."""
    return math.ceil(math.ceil(records / batch) / accumulation) * epochs


def trainer_arguments(
    training: Mapping[str, Any], records: int, epochs: int, output: str
) -> dict[str, Any]:
    """``SFTConfig``'s arguments from the addendum. Warmup is given in steps (5% of the total)."""
    steps = total_steps(records, training["accumulation_steps"], epochs, training["batch_size"])
    return {
        "output_dir": output,
        "per_device_train_batch_size": training["batch_size"],
        "per_device_eval_batch_size": 1,
        "gradient_accumulation_steps": training["accumulation_steps"],
        "num_train_epochs": epochs,
        "learning_rate": training["learning_rate"],
        "lr_scheduler_type": training["lr_scheduler"],
        "warmup_steps": math.ceil(training["warmup_fraction"] * steps),
        "weight_decay": training["weight_decay"],
        "optim": training["optimizer"],
        "bf16": training["precision"] == "bf16",
        "seed": training["seed"],
        "data_seed": training["seed"],
        "max_length": training["max_seq_length"],
        "eval_strategy": "epoch",
        "save_strategy": "no",
        "logging_strategy": "steps",
        "logging_steps": 1,
        "report_to": "none",
        "dataset_kwargs": {"skip_prepare_dataset": True},
    }


def versions() -> dict[str, str]:
    from importlib import metadata

    found: dict[str, str] = {}
    for name in ("unsloth", "transformers", "trl", "peft", "torch", "datasets", "bitsandbytes"):
        try:
            found[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            found[name] = "not installed"
    return found


def copy_publisher_files(weights: Path, merged: Path, listed: Listed) -> list[str]:
    names = publisher_files(listed)
    for name in names:
        shutil.copyfile(weights / name, merged / name)
    return names


# --- the run -------------------------------------------------------------------------------------


def _load(source: Path, max_length: int) -> tuple[Any, Any]:
    from unsloth import FastLanguageModel

    return FastLanguageModel.from_pretrained(
        model_name=str(source),
        max_seq_length=max_length,
        load_in_4bit=False,
        load_in_16bit=True,
        full_finetuning=False,
    )


def adapter_record(model: Any) -> dict[str, Any]:
    """The modules the adapter was added to, and the weights that train (the PEFT model, after
    ``get_peft_model``)."""
    return {
        "adapted_modules": adapted_modules(
            name for name, module in model.named_modules() if hasattr(module, "lora_A")
        ),
        "trainable_weights": sum(p.numel() for p in model.parameters() if p.requires_grad),
    }


def _merge(
    model: Any,
    processor: Any,
    weights: Path,
    merged: Path,
    listed: Listed,
    epoch: int,
    adapter: Mapping[str, Any],
) -> None:
    model.save_pretrained_merged(str(merged), processor, save_method="merged_16bit")
    copied = copy_publisher_files(weights, merged, listed)
    record = {
        "epoch": epoch,
        "publisher_files_copied": copied,
        "versions": versions(),
        "adapter": dict(adapter),
        "environment": {name: os.environ.get(name) for name in ENVIRONMENT},
    }
    (merged / "MERGE-RECORD.json").write_text(
        json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )


def merge_zero(args: argparse.Namespace, training: Mapping[str, Any], listed: Listed) -> None:
    from unsloth import FastLanguageModel

    model, processor = _load(args.weights, training["max_seq_length"])
    model = FastLanguageModel.get_peft_model(model, **lora_arguments(training))
    adapter = adapter_record(model)
    print(f"adapter: {adapter}")
    _merge(model, processor, args.weights, args.out / "merged-zero", listed, 0, adapter)


def train(
    args: argparse.Namespace,
    training: Mapping[str, Any],
    listed: Listed,
    train_records: list[dict[str, Any]],
    validation_records: list[dict[str, Any]],
) -> None:
    # isort: off
    from unsloth import FastLanguageModel  # imported before transformers, as Unsloth asks
    import torch
    from datasets import Dataset
    from transformers import DataCollatorForSeq2Seq, TrainerCallback
    from trl import SFTConfig, SFTTrainer

    # isort: on

    epochs = args.epochs if args.epochs is not None else training["max_epochs"]
    max_length = training["max_seq_length"]
    model, processor = _load(args.weights, max_length)
    tokenizer = getattr(processor, "tokenizer", processor)  # a vision checkpoint gives a processor

    def tokenize(text: str) -> list[int]:
        return tokenizer(text, add_special_tokens=False)["input_ids"]

    encoded = [encode(r, tokenize, max_length) for r in train_records]
    held = [encode(r, tokenize, max_length) for r in validation_records]
    model = FastLanguageModel.get_peft_model(model, **lora_arguments(training))
    adapter = adapter_record(model)
    print(f"adapter: {adapter}")
    losses: dict[str, Any] = {
        "adapter": adapter,
        "training": [],
        "validation": {},
        "train_records": len(encoded),
        "validation_records": len(held),
        "train_tokens_per_epoch": sum(len(e["input_ids"]) for e in encoded),
        "epochs": epochs,
        "environment": {name: os.environ.get(name) for name in ENVIRONMENT},
    }

    def save_losses() -> None:
        (args.out / "losses.json").write_text(
            json.dumps(losses, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )

    class AfterEachEpoch(TrainerCallback):  # type: ignore[misc]
        def on_evaluate(self, arguments: Any, state: Any, control: Any, **kwargs: Any) -> None:
            epoch = round(state.epoch)
            losses["validation"][str(epoch)] = kwargs["metrics"]["eval_loss"]
            losses["training"] = [
                {"step": e["step"], "epoch": e["epoch"], "loss": e["loss"]}
                for e in state.log_history
                if "loss" in e
            ]
            kwargs["model"].save_pretrained(str(args.out / f"epoch-{epoch}"))
            save_losses()

    config = SFTConfig(
        **trainer_arguments(training, len(encoded), epochs, str(args.out / "trainer"))
    )
    trainer = SFTTrainer(
        model=model,
        processing_class=tokenizer,
        train_dataset=Dataset.from_list(encoded),
        eval_dataset=Dataset.from_list(held),
        args=config,
        # Keeps the labels encode() built, padding them with IGNORE; checked just below, before any step.
        data_collator=DataCollatorForSeq2Seq(tokenizer=tokenizer, label_pad_token_id=IGNORE),
        callbacks=[AfterEachEpoch()],
    )
    for name, dataset, built in (
        ("training", trainer.train_dataset, encoded[0]),
        ("validation", trainer.eval_dataset, held[0]),
    ):
        collated = trainer.data_collator([dataset[0]])["labels"][0].tolist()
        if problems := mask_problems(collated, built["labels"]):
            raise TrainError(f"the first {name} example: " + "; ".join(problems))
    print("the collator keeps the labels: the loss is on the completion only")
    torch.cuda.reset_peak_memory_stats()
    outcome = trainer.train()
    runtime = outcome.metrics["train_runtime"]  # includes the validation passes
    losses["train_runtime_seconds"] = runtime
    losses["tokens_per_second"] = losses["train_tokens_per_epoch"] * epochs / runtime
    losses["peak_gpu_memory_reserved_mib"] = torch.cuda.max_memory_reserved() / 2**20
    chosen = best_epoch({int(k): v for k, v in losses["validation"].items()})
    losses["chosen_epoch"] = chosen
    save_losses()

    del trainer, model
    torch.cuda.empty_cache()
    model, processor = _load(args.out / f"epoch-{chosen}", max_length)
    _merge(model, processor, args.weights, args.out / "merged", listed, chosen, adapter)


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="train.py")
    p.add_argument("--training", type=Path, help="the builder's training.jsonl")
    p.add_argument("--validation", type=Path, help="the builder's validation.jsonl")
    p.add_argument("--weights", type=Path, required=True, help="the publisher's downloaded folder")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--addendum", type=Path, required=True, help="addendum-1.toml")
    p.add_argument("--epochs", type=int, default=None, help="default: the addendum's max_epochs")
    p.add_argument("--steps", type=int, default=None, choices=[0], help="0: the zero-step merge")
    return p


def main(argv: Sequence[str] | None = None) -> int:
    args = parser().parse_args(argv)
    os.environ["HF_HUB_OFFLINE"] = (
        "1"  # everything is local: a missing file fails, nothing downloads
    )
    os.environ.update(ENVIRONMENT)  # before any Unsloth import: the frozen base stays bf16
    try:
        training = tomllib.loads(args.addendum.read_text(encoding="utf-8"))["training"]
        listed = parse_weights_list(WEIGHTS_LIST.read_text(encoding="utf-8"))
        if problems := check_weights(args.weights, listed):
            raise TrainError("the weights are not the publisher's: " + "; ".join(problems[:5]))
        merged = args.out / ("merged-zero" if args.steps == 0 else "merged")
        if merged.exists():
            raise TrainError(f"{merged} already exists: nothing is overwritten")
        args.out.mkdir(parents=True, exist_ok=True)
        if args.steps == 0:
            merge_zero(args, training, listed)
        else:
            if args.training is None or args.validation is None:
                raise TrainError("--training and --validation are required")
            train(
                args,
                training,
                listed,
                read_records(args.training),
                read_records(args.validation),
            )
    except (TrainError, OSError, KeyError, ValueError) as error:
        print(f"train.py REFUSED: {error}", file=sys.stderr)
        return 1
    print(f"done: {merged}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
