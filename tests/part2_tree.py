"""A synthetic checkout for Phase 4 Part 2's gate, runs and record checks.

``tests/lock_tree.py``'s locked tree with the arm-5 stage locks on top (stages 1, 2 and 3), a stand-in
``assemble.py`` frozen by a scoring lock, and 210 made-up test calls. Nothing here reads a real record, and
nothing is sent anywhere.
"""

from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path

from nightingale_coxcomb.arm5 import addendum, lock_arm5
from nightingale_coxcomb.run import lock, lock_scoring
from tests import lock_tree
from tests.lock_tree import commit_all, put

ROOT = lock_tree.ROOT
LEDGER = "docs/spend-ledger.csv"
LEDGER_TEXT = (
    "date,kind,provider,line,amount_usd,source,note\n"
    "2026-12-15,balance,anthropic,,19.00,Console,a test balance\n"
    "2026-12-15,month_spend,anthropic,,0.00,Console,a test month\n"
)
ASSEMBLE = "src/nightingale_coxcomb/assemble.py"
TEACHER_DIGEST = "b" * 64
FINE_DIGEST = "c" * 64
PARALLEL = 4

MEASUREMENTS = {
    "gpu": "RTX 3090",
    "cloud": "community",
    "price_usd_per_hour": 0.237,
    "price_read_on": "2026-12-17",
    "teacher_manifest_digest": TEACHER_DIGEST,
    "parallel": PARALLEL,
    "setup_minutes": 89,
    "seconds_per_valid_answer": 7.37,
    "train_tokens_per_second": 766.5,
    "mean_training_tokens": 1809.64,
    "export_minutes": 5,
    "transfer_minutes": 9,
    "transfer_megabytes_per_second": 10.8,
    "peak_gpu_memory_mib": 18768,
    "toy_run": "passed",
    "zero_step": "passed",
}


def stage3() -> addendum.Stage3:
    return addendum.Stage3(
        stage=3,
        exported_gguf_sha256="e" * 64,
        ollama_manifest_digest=FINE_DIGEST,
        adapter_sha256="f" * 64,
        chosen_epoch=2,
        teacher_gpu="RTX 3090",
        teacher_cloud="community",
        teacher_price_usd_per_hour=Decimal("0.237"),
        training_gpu="RTX 3090",
        training_cloud="community",
        training_price_usd_per_hour=Decimal("0.25"),
    )


def add_stage(root: Path, number: int) -> None:
    """One stage: its stand-in dependencies and its addendum committed, then its lock, committed."""
    for name in lock_arm5.DEPENDENCIES[number]:
        put(root, name, f"a stand-in for {name}\n")
    if number == 1:
        addendum.write(root, addendum.template_stage1(root))
    elif number == 2:
        path = root / "measurements.json"
        path.write_text(json.dumps(MEASUREMENTS), encoding="utf-8")
        addendum.write(
            root, addendum.template_stage2(addendum.load_measurements(path), Decimal("0"))
        )
        path.unlink()
    else:
        addendum.write(root, stage3())
    commit_all(root, f"stage {number}")
    lock_arm5.write(root, number)
    commit_all(root, f"stage {number}'s lock")


def tree(tmp_path: Path, *, stages: int = 3, scoring: bool = True) -> Path:
    """The locked tree with ``stages`` of the arm-5 locks (0 to 3), and the scoring lock if ``scoring``."""
    root = lock_tree.build(tmp_path / "tree")
    put(root, LEDGER, LEDGER_TEXT)
    put(root, ASSEMBLE, "x = 'the scoring assembly, a stand-in'\n")
    commit_all(root, "ledger and assembly")
    lock.write(root)
    commit_all(root, "the lock")
    for number in range(1, stages + 1):
        add_stage(root, number)
    if scoring:
        lock_scoring.write(root)
        commit_all(root, "the scoring lock")
    return root
