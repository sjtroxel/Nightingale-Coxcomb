"""``demo/finder/words/<NCT ID>.json``: the plain words each explained trial's page shows (§6, §13.7).

One entry for every line the writer was asked about, in the trial's order. ``means`` and ``ask`` are there
only when the line is shown: it passed the code's checks when it was sent to the readers and passes today's
too, the trial was read, no reader found anything serious, and Opus's sweep did not hold it back
(``held-back.json``). Otherwise both are null and ``not_shown_because`` says why, as one of a fixed list.

``trial_sha256`` ties a file to the very lines in ``trials/`` that were explained. The site refuses one that
does not match, so words can't outlive the rule they were written for.

``figures.json`` counts what became of every line, for the methods page. **No figure is an accuracy:** nobody
has an answer key for these words, and no person has read them all.
"""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from nightingale_coxcomb.demo import to_json_bytes
from nightingale_coxcomb.demo.batchfiles import RunError, exactly, load
from nightingale_coxcomb.finder import plain, runs

FOLDER = "words"
HELD_BACK = "held-back.json"
REPLACED = "asks-replaced.json"
FIGURES = "figures.json"
SCHEMA_VERSION = 1

NOT_A_RULE = "the writer called it something other than a rule"
BY_CODE = "a check in code"
BY_PLANT = "a mistake was planted in it, so its own words were never read"
BY_READER = "a reader found something serious"
UNREAD = "it was not read"
BY_SWEEP = "the last read found something serious"
NOT_SHOWN = (NOT_A_RULE, BY_CODE, BY_PLANT, BY_READER, UNREAD, BY_SWEEP)

Key = tuple[str, int]


def today(found: runs.Evaluation) -> dict[Key, plain.Written]:
    """Every saved line held to the newest checks, whatever checks its run was made under."""
    checked: dict[Key, plain.Written] = {}
    for call in found.write_calls:
        trial = found.inputs.trials[call.nct_id]
        reply = found.write_stage.replies.get(call.request_id)
        result = plain.check_written(trial, call, reply, runs.MODELS[plain.WRITE], plain.LATEST)
        checked |= {(call.nct_id, position): words for position, words in result.lines.items()}
    return checked


def why_not(
    found: runs.Evaluation, key: Key, now: plain.Written, held_back: Iterable[Key]
) -> str | None:
    """Why a line shows no plain words, or None when it shows them. The first reason that holds."""
    nct_id, position = key
    then = found.written[nct_id][position]
    if then.failures or now.failures:
        return BY_CODE
    if now.kind != plain.RULE:
        return NOT_A_RULE
    if key in {plant.key for plant in found.plants}:
        return BY_PLANT
    if found.missing(nct_id, position) or found.kept_back(nct_id, position):
        return BY_CODE
    read = found.read.get(nct_id)
    gap = found.gaps.get(nct_id, {}).get(position)
    if read is None or read.failure is not None or gap is None or gap.failure is not None:
        return UNREAD
    if gap.serious or read.serious(position):
        return BY_READER
    if key in held_back:
        return BY_SWEEP
    # ``shown`` is the rule the bar was held to. Nothing may be shown that it would not show.
    if not found.shown(nct_id, position):
        raise RunError(f"{nct_id} position {position}: is not shown, and no reason holds")
    return None


def load_held_back(path: Path) -> dict[Key, str]:
    """What the sweep held back, with why. No file: nothing."""
    if not path.exists():
        return {}
    record = exactly(load(path), ("schema_version", "lines"), str(path))
    held: dict[Key, str] = {}
    for item in record["lines"]:
        item = exactly(item, ("nct_id", "position", "fault", "why"), str(path))
        key = (item["nct_id"], item["position"])
        if key in held or item["fault"] not in plain.FAULTS or not item["why"].strip():
            raise RunError(f"{path}: {key[0]} position {key[1]} is there twice, or says nothing")
        held[key] = item["why"]
    return held


@dataclass(frozen=True)
class Replaced:
    """Questions that took for granted that the child has a grave illness besides the cancer (§13.9). Their
    plain words stay. ``instead`` is what the writer had to ask of a rule on how long a child may live."""

    instead: str
    asks: Mapping[Key, str]  # what the writer asked, so that a change of its words is noticed


def load_replaced(path: Path) -> Replaced:
    """No file: nothing."""
    if not path.exists():
        return Replaced("", {})
    record = exactly(load(path), ("schema_version", "instead", "lines"), str(path))
    asks: dict[Key, str] = {}
    for item in record["lines"]:
        item = exactly(item, ("nct_id", "position", "ask", "why"), str(path))
        key = (item["nct_id"], item["position"])
        if key in asks or not item["why"].strip():
            raise RunError(f"{path}: {key[0]} position {key[1]} is there twice, or says nothing")
        asks[key] = item["ask"]
    return Replaced(record["instead"], asks)


def trial_words(
    found: runs.Evaluation,
    nct_id: str,
    now: Mapping[Key, plain.Written],
    held: Iterable[Key],
    replaced: Replaced,
) -> dict[str, Any]:
    trial = found.inputs.trials[nct_id]
    lines = []
    for line in trial.asked():
        key = (nct_id, line.position)
        words = now[key]
        why = why_not(found, key, words, held)
        ask = words.ask
        if key in replaced.asks:
            if why is not None or ask != replaced.asks[key]:
                raise RunError(f"{REPLACED}: {nct_id} position {line.position} does not ask that")
            ask = replaced.instead
        lines.append(
            {
                "position": line.position,
                "kind": words.kind,
                "means": words.means if why is None else None,
                "ask": ask if why is None else None,
                "not_shown_because": why,
            }
        )
    return {
        "schema_version": SCHEMA_VERSION,
        "nct_id": nct_id,
        "trial_sha256": trial.sha256,
        "run": found.run["run_id"],
        "lines": lines,
    }


def as_bytes(record: Mapping[str, Any]) -> bytes:
    """One line of the file for each line of the trial, so that a change can be read."""
    rows = [f"  {json.dumps(k)}: {json.dumps(v)}" for k, v in record.items() if k != "lines"]
    own = ",\n".join(f"    {json.dumps(line, ensure_ascii=False)}" for line in record["lines"])
    rows.append(f'  "lines": [\n{own}\n  ]')
    return ("{\n" + ",\n".join(rows) + "\n}\n").encode("utf-8")


def build(
    found: Sequence[runs.Evaluation], held: Mapping[Key, str], replaced: Replaced
) -> dict[str, bytes]:
    """Every file of ``words/``, by name. A trial whose reading is not finished has none."""
    built: dict[str, bytes] = {}
    for one in found:
        now = today(one)
        for nct_id in one.read:
            name = f"{nct_id}.json"
            if name in built:
                raise RunError(f"{nct_id} was explained by two runs")
            built[name] = as_bytes(trial_words(one, nct_id, now, held, replaced))
    explained = {name[:-5] for name in built}
    for file, keys in ((HELD_BACK, held), (REPLACED, replaced.asks)):
        if stray := sorted({nct_id for nct_id, _ in keys} - explained):
            raise RunError(f"{file}: {stray[0]} has no plain words")
    return built


def sources(finder_dir: Path) -> list[str]:
    """The builds, and before each one the rehearsals whose words it did not pay for again."""
    names: list[str] = []
    for path in sorted((finder_dir / "runs").glob(f"*/{runs.TAKEN}")):
        taken = runs.load_taken(path.parent)
        assert taken is not None
        names += [name for name in (*taken["read_in"], path.parent.name) if name not in names]
    return names


def evaluations(finder_dir: Path) -> list[runs.Evaluation]:
    found = []
    for name in sources(finder_dir):
        folder = finder_dir / "runs" / name
        inputs = runs.load_inputs(finder_dir, list(runs.load_run(folder)["trials"]))
        found.append(runs.evaluate(finder_dir, folder, inputs))
    return found


def _who(found: runs.Evaluation, key: Key) -> str:
    """Which reader held a line back."""
    gap = found.gaps[key[0]][key[1]].serious
    read = found.read[key[0]].serious(key[1])
    return "both" if gap and read else "the reader of what is missing" if gap else "the reader"


def figures(
    found: Sequence[runs.Evaluation], built: Mapping[str, bytes], replaced: Replaced
) -> dict[str, Any]:
    by_run: dict[str, Counter[str]] = {}
    readers: Counter[str] = Counter()
    shown_in: list[int] = []
    of = {nct_id: one for one in found for nct_id in one.read}
    for body in built.values():
        record = json.loads(body)
        counts = by_run.setdefault(record["run"], Counter())
        for line in record["lines"]:
            why = line["not_shown_because"]
            counts[why or "shown"] += 1
            if why == BY_READER:
                readers[_who(of[record["nct_id"]], (record["nct_id"], line["position"]))] += 1
        shown_in.append(sum(line["not_shown_because"] is None for line in record["lines"]))
    total = sum(by_run.values(), Counter[str]())
    names = ("shown", *NOT_SHOWN)
    return {
        "schema_version": SCHEMA_VERSION,
        "trials": {"explained": len(built), "with_no_line_shown": shown_in.count(0)},
        "lines": {"in_all": sum(total.values()), **{name: total[name] for name in names}},
        "held_back_by_a_reader": dict(sorted(readers.items())),
        "questions_replaced": len(replaced.asks),
        "by_run": {
            run: {"in_all": sum(counts.values()), **{name: counts[name] for name in names}}
            for run, counts in sorted(by_run.items())
        },
        "read_by_a_person": 0,
    }


def everything(finder_dir: Path) -> dict[str, bytes]:
    """``figures.json`` and every file of ``words/``, by its path under ``demo/finder/``."""
    found = evaluations(finder_dir)
    if not found:
        return {}
    replaced = load_replaced(finder_dir / REPLACED)
    built = build(found, load_held_back(finder_dir / HELD_BACK), replaced)
    return {
        FIGURES: to_json_bytes(figures(found, built, replaced)),
        **{f"{FOLDER}/{name}": body for name, body in built.items()},
    }


def differing(finder_dir: Path, built: Mapping[str, bytes]) -> list[str]:
    """What is missing, changed or left over."""
    there = {f"{FOLDER}/{path.name}" for path in (finder_dir / FOLDER).glob("*")}
    there |= {FIGURES} if (finder_dir / FIGURES).exists() else set()
    changed = {n for n in built if n in there and (finder_dir / n).read_bytes() != built[n]}
    return sorted(changed | (there ^ set(built)))


def write(finder_dir: Path, built: Mapping[str, bytes]) -> None:
    folder = finder_dir / FOLDER
    folder.mkdir(parents=True, exist_ok=True)
    for path in folder.glob("NCT*.json"):
        if f"{FOLDER}/{path.name}" not in built:
            path.unlink()
    for name, body in built.items():
        (finder_dir / name).write_bytes(body)
