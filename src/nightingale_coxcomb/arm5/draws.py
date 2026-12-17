"""The held-out slice and the two orderings (Phase 4 Part 1 IMPLEMENTATION doc §5).

All three are drawn by code from fixed seeds and written once; ``arm5 draws --check`` re-derives them byte
for byte. Every ID here is a TREC 2021 ID: the calls are read from the pinned ``retrieved_trials.json``,
and a patient outside ``queries.jsonl`` is refused.

**The held-out slice** (``planning/07`` §3): 10 of the 75 patients, seed ``[seeds] held_out_slice`` of
``eval-v1.toml`` (never typed again), by the same written-out draw ``run.cli.draw_pairs`` uses (so no
``random.sample``). **The orderings** (§5.2, §5.3): each TREC label's calls, sorted by request ID,
shuffled by ``random.Random(base + label)``, then interleaved round-robin in the order 2, 1, 0 (eligible,
excluded, not relevant), so every prefix holds equal numbers from each label, within one, until a stratum
runs out. **The sample is the first N of the ordering**, so which calls the teacher answers is fixed
before N exists.

A call's label is its pair's key in ``retrieved_trials.json``. ``instrument.request_builder.load_trec_pairs``
drops it, so this module reads the same verified file and builds each request ID with the builder's own
``request_id``.
"""

from __future__ import annotations

import json
import random
import tomllib
from collections import deque
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from pydantic import BaseModel, ConfigDict, ValidationError, model_validator

from nightingale_coxcomb import fetch
from nightingale_coxcomb.instrument import request_builder as rb
from nightingale_coxcomb.run import eval_settings, store
from nightingale_coxcomb.run.records import TREC_REQUEST_ID

TRAINING_SEED_BASE = 20261217
VALIDATION_SEED_BASE = 20261218
HELD_OUT_COUNT = 10
LABELS = (2, 1, 0)  # the interleave's order: eligible, excluded, not relevant (TREC 2021)
LABEL_NAMES = {2: "eligible (2)", 1: "excluded (1)", 0: "not relevant (0)"}

FOLDER = Path("benchmark/arm5")
HELD_OUT = FOLDER / "held-out-v1.toml"
ORDER_TRAINING = FOLDER / "order-training-v1.txt"
ORDER_VALIDATION = FOLDER / "order-validation-v1.txt"
FILES = (HELD_OUT, ORDER_TRAINING, ORDER_VALIDATION)

# The pre-commit large-file hook is 1,024 KB; an ordering over 1,000 KB is written as its first lines only
# (IMPLEMENTATION doc §18, smaller choice 2), more than the size rule can ever ask for.
MAX_ORDER_BYTES = 1000 * 1024
ORDER_CUT_LINES = 6000


class DrawError(Exception):
    """A draw cannot be made, written or checked as asked. Nothing was written."""


@dataclass(frozen=True)
class LabeledCall:
    patient_id: str
    label: int
    request_id: str


# --- the draws -----------------------------------------------------------------------------------


def held_out_seed(settings: Path = eval_settings.EVAL_SETTINGS) -> int:
    return eval_settings.load_eval_settings(settings).seeds.held_out_slice


def held_out(patient_ids: Collection[str], seed: int | None = None) -> list[str]:
    """``HELD_OUT_COUNT`` patients of the sorted IDs, in the order drawn (``cli.draw_pairs``' loop)."""
    ordered = sorted(set(patient_ids))
    if len(ordered) < HELD_OUT_COUNT:
        raise DrawError(f"{len(ordered)} patients cannot give a slice of {HELD_OUT_COUNT}")
    rng = random.Random(held_out_seed() if seed is None else seed)
    chosen: list[int] = []
    while len(chosen) < HELD_OUT_COUNT:
        position = rng.randrange(len(ordered))
        if position not in chosen:
            chosen.append(position)
    return [ordered[position] for position in chosen]


def ordering(calls_by_label: Mapping[int, Sequence[str]], seed_base: int) -> list[str]:
    """Sorted, shuffled by ``Random(seed_base + label)``, then interleaved in the order 2, 1, 0."""
    unknown = sorted(set(calls_by_label) - set(LABELS))
    if unknown:
        raise DrawError(f"unknown TREC labels: {unknown}")
    queues: dict[int, deque[str]] = {}
    for label in LABELS:
        ids = sorted(calls_by_label.get(label, ()))
        random.Random(seed_base + label).shuffle(ids)
        queues[label] = deque(ids)
    out: list[str] = []
    while any(queues.values()):
        for label in LABELS:
            if queues[label]:
                out.append(queues[label].popleft())
    if len(set(out)) != len(out):
        raise DrawError("a request ID is in the ordering twice")
    return out


def load_labeled_calls(manifest: Path = fetch.MANIFEST, raw: Path = fetch.RAW) -> list[LabeledCall]:
    """Every TREC 2021 call (inclusion and exclusion of each pair) with its pair's label."""
    body, _ = fetch.read_verified(rb.TREC_TRIALS_ID, manifest, raw)
    calls: list[LabeledCall] = []
    seen: set[str] = set()
    for instance in json.loads(body):
        patient_id = instance["patient_id"]
        for label in LABELS:
            for trial in instance.get(str(label), []):
                for kind in rb.KINDS:
                    request_id = rb.request_id(patient_id, trial["NCTID"], kind)
                    if request_id in seen:
                        raise DrawError(f"{request_id} is listed under two pairs or two labels")
                    seen.add(request_id)
                    calls.append(LabeledCall(patient_id, label, request_id))
    return calls


def by_label(calls: Sequence[LabeledCall], patients: Collection[str]) -> dict[int, list[str]]:
    wanted = set(patients)
    found: dict[int, list[str]] = {label: [] for label in LABELS}
    for call in calls:
        if call.patient_id in wanted:
            found[call.label].append(call.request_id)
    return found


@dataclass(frozen=True)
class Draws:
    seed: int
    held_out: tuple[str, ...]
    training: tuple[str, ...]  # the whole ordering; the file may hold only its first lines
    validation: tuple[str, ...]
    # pool name -> label -> calls, for the printout
    counts: Mapping[str, Mapping[int, int]]


def build(
    patient_ids: Collection[str], calls: Sequence[LabeledCall], seed: int | None = None
) -> Draws:
    used_seed = held_out_seed() if seed is None else seed
    everyone = set(patient_ids)
    strangers = sorted({call.patient_id for call in calls} - everyone)
    if strangers:
        raise DrawError(f"calls name patients outside TREC 2021: {strangers[:3]}")
    slice_ = held_out(everyone, used_seed)
    training_patients = everyone - set(slice_)
    training = by_label(calls, training_patients)
    validation = by_label(calls, slice_)
    return Draws(
        seed=used_seed,
        held_out=tuple(slice_),
        training=tuple(ordering(training, TRAINING_SEED_BASE)),
        validation=tuple(ordering(validation, VALIDATION_SEED_BASE)),
        counts={
            "training": {label: len(training[label]) for label in LABELS},
            "validation": {label: len(validation[label]) for label in LABELS},
        },
    )


# --- the files -----------------------------------------------------------------------------------


class HeldOutFile(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    seed: int
    drawn_on: str
    patients: tuple[str, ...]

    @model_validator(mode="after")
    def _ten_distinct(self) -> HeldOutFile:
        if len(self.patients) != HELD_OUT_COUNT or len(set(self.patients)) != HELD_OUT_COUNT:
            raise ValueError(f"the held-out slice is {HELD_OUT_COUNT} distinct patients")
        return self


def render_held_out(draws: Draws, drawn_on: str) -> str:
    lines = [
        "# The held-out training slice (planning/07 §3; Phase 4 Part 1 IMPLEMENTATION doc §5.1).",
        "# Written once by `arm5 draws --write`; the IDs are in the order drawn.",
        f"seed = {draws.seed}",
        f"drawn_on = {json.dumps(drawn_on)}",
        "patients = [",
        *[f"  {json.dumps(patient)}," for patient in draws.held_out],
        "]",
    ]
    return "\n".join(lines) + "\n"


def load_held_out(path: Path = HELD_OUT) -> HeldOutFile:
    try:
        return HeldOutFile.model_validate(tomllib.loads(path.read_text(encoding="utf-8")))
    except (OSError, ValueError, ValidationError) as error:
        raise DrawError(f"cannot read the held-out slice {path}: {error}") from error


def order_bytes(ids: Sequence[str]) -> bytes:
    return ("\n".join(ids) + "\n").encode("ascii")


def training_file(ids: Sequence[str]) -> tuple[bytes, bool]:
    """The training ordering's file, and whether it was cut to its first lines."""
    whole = order_bytes(ids)
    if len(whole) <= MAX_ORDER_BYTES:
        return whole, False
    return order_bytes(ids[:ORDER_CUT_LINES]), True


def render_all(draws: Draws, drawn_on: str) -> dict[Path, bytes]:
    return {
        HELD_OUT: render_held_out(draws, drawn_on).encode("utf-8"),
        ORDER_TRAINING: training_file(draws.training)[0],
        ORDER_VALIDATION: order_bytes(draws.validation),
    }


def write(root: Path, draws: Draws, drawn_on: str) -> dict[Path, bytes]:
    """Write all three, once. Refused before any is written if any exists."""
    there = [path for path in FILES if (root / path).exists()]
    if there:
        raise DrawError(f"{there[0]} already exists: the draws are made once. Nothing was written")
    rendered = render_all(draws, drawn_on)
    (root / FOLDER).mkdir(parents=True, exist_ok=True)
    for path, data in rendered.items():
        store.write_once(root / path, data)
    return rendered


def check(root: Path, draws: Draws) -> list[str]:
    """Every way the three committed files differ from a rebuild (the held-out file's date is its own)."""
    try:
        drawn_on = load_held_out(root / HELD_OUT).drawn_on
    except DrawError as error:
        return [str(error)]
    problems: list[str] = []
    for path, data in render_all(draws, drawn_on).items():
        try:
            found = (root / path).read_bytes()
        except OSError:
            problems.append(f"{path} is missing")
            continue
        if found != data:
            problems.append(f"{path} differs from the rebuild")
    return problems


def read_ordering(path: Path) -> list[str]:
    """A committed ordering's request IDs, in order; every line a TREC 2021 request ID, none twice."""
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise DrawError(f"cannot read the ordering {path}: {error}") from error
    if not text.endswith("\n"):
        raise DrawError(f"{path} does not end with a newline: it may be cut short")
    ids = text[:-1].split("\n")
    bad = [line for line in ids if not TREC_REQUEST_ID.fullmatch(line)]
    if bad:
        raise DrawError(f"{path}: not TREC 2021 request IDs: {bad[:3]}")
    if len(set(ids)) != len(ids):
        raise DrawError(f"{path} names a request ID twice")
    return ids
