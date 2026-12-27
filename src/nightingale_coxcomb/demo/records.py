"""``demo/records/<NCT ID>.json``: what Phase 6 reads (Part B doc §12).

One entry for **every rule and lead-in** of the trial, whatever its role or outcome. ``shown`` is about the
explanation, ``label_shown`` about the label, and ``not_shown_because`` is one of a fixed list. Nothing is
shown until every read of §11.1 is finished. ``read_by`` names the models that read a card. **No person reads
the explanations**, and each record says so (``person_read`` is 0).

**The model's ``option`` flag is left out on purpose:** the build's read found it wrong on rules that must all
be met (§18c), so no page may be built on it. It stays in the raw replies.
"""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Container, Mapping, Sequence
from pathlib import Path
from typing import Any

from nightingale_coxcomb.demo import (
    DemoError,
    builds,
    reads,
    requests,
    roles,
    runfiles,
    to_json_bytes,
)

SCHEMA_VERSION = 1

BY_ROLE = "its role asks for no explanation"
BY_JUDGMENT = "the judgment failed a check"
BY_EXPLANATION = "the explanation failed a check"
BY_LABEL = "a read found the label wrong"
BY_READER = "a read found the explanation wrong"
BY_UNREAD = "the reads are not finished"
NOT_SHOWN = (
    BY_ROLE,
    BY_JUDGMENT,
    BY_LABEL,
    BY_EXPLANATION,
    BY_READER,
    BY_UNREAD,
)


class RecordError(DemoError):
    """The records cannot be built."""


def _line(
    found: runfiles.Evaluation,
    nct_id: str,
    line: roles.Line,
    read: reads.Reads,
) -> dict[str, Any]:
    result = found.results[nct_id].get(line.position)
    explanation = found.explained[nct_id].get(line.position)
    judged = None
    if result is not None:
        reason = result.raw.get("reason")
        judged = {
            "decided_by": result.decided_by,
            "model_label": result.model_label,
            "reason": reason if isinstance(reason, str) else None,
            "sentences": list(result.sentences),
            "timing": result.timing,
            "label": result.label,
            "changed": result.changed,
        }
    parts = None
    if explanation is not None and explanation.means is not None:
        parts = {"means": explanation.means, "story": explanation.story, "ask": explanation.ask}
    card = (nct_id, line.position)
    readable = explanation is not None and explanation.passed
    finding = read.findings.get(card)
    ready = readable and read.finished and read.read_by_all(card)
    if not (line.judged or line.coded):
        why = BY_ROLE
    elif result is None or not result.passed:
        why = BY_JUDGMENT
    elif finding is not None and finding.fault == reads.LABEL:
        why = BY_LABEL
    elif not readable:
        why = BY_EXPLANATION
    elif finding is not None:
        why = BY_READER
    elif not ready:
        why = BY_UNREAD
    else:
        why = None
    warnings = [] if result is None else list(result.warnings)
    warnings += [] if explanation is None else list(explanation.warnings)
    return {
        "position": line.position,
        "kind": line.kind,
        "role": line.role,
        "list": line.section,
        "text": line.text,
        "headings": list(line.heading_positions),
        "lead_ins": list(line.lead_ins),
        "judgment": judged,
        "explanation": parts,
        "checks": {
            "judgment": "not judged" if result is None else (result.failure or "passed"),
            "explanation": (
                "not made"
                if explanation is None
                else ("passed" if explanation.passed else "; ".join(explanation.failures))
            ),
        },
        "warnings": warnings,
        "reading_grade": (
            None
            if explanation is None or explanation.grade is None
            else round(explanation.grade, 2)
        ),
        "read_by": list(read.read_by(card)) if readable else [],
        "shown": why is None,
        # A wrong explanation leaves its label standing, once the reads that checked the label are finished.
        "label_shown": why is None or (why == BY_READER and ready),
        "not_shown_because": why,
    }


def _reads(read: reads.Reads, nct_id: str, readable: list[reads.Card]) -> dict[str, Any]:
    """Who read this trial's explanations: each model by name and count. No person has."""
    mine = [card for card in readable if card[0] == nct_id]
    dates = {reads.MODELS[key]: model.date for key, model in read.models.items()}
    if read.tie_break is not None:
        dates[reads.THIRD[read.tie_break.reader]] = read.tie_break.date
    return {
        "explanations": len(mine),
        "models": [
            {
                "name": name,
                "date": dates[name],
                "explanations": sum(name in read.read_by(card) for card in mine),
            }
            for name in reads.NAMES.values()
            if name in dates
        ],
        "person_read": 0,
    }


def build_all(parts: Sequence[builds.Part], shown: Container[str]) -> dict[str, bytes]:
    """The records of every build's trials that the site shows, each trial from one build."""
    built: dict[str, bytes] = {}
    for part in parts:
        mine = build_records(part.found, part.read, shown)
        if both := sorted(set(mine) & set(built)):
            raise RecordError(f"{both[0]}: two builds explain it")
        built |= mine
    return {nct_id: built[nct_id] for nct_id in sorted(built)}


def build_records(
    found: runfiles.Evaluation, read: reads.Reads, shown: Container[str] | None = None
) -> dict[str, bytes]:
    """``NCT ID -> bytes`` for every trial of a complete run, or only for those in ``shown``."""
    run = found.run
    if not found.complete:
        raise RecordError(f"run {run['run_id']}: not every request has a final outcome yet")
    readable = reads.cards(found)
    built = {}
    for nct_id in run["trials"]:
        if shown is not None and nct_id not in shown:
            continue  # the corrected draw left it out
        trial = found.inputs.trials[nct_id]
        story = found.inputs.stories[trial.story_id]
        lines = [
            _line(found, nct_id, line, read)
            for line in trial.lines
            if line.role is not None  # every rule and lead-in; headings are not lines of their own
        ]
        built[nct_id] = to_json_bytes(
            {
                "schema_version": SCHEMA_VERSION,
                "nct_id": nct_id,
                "title": found.inputs.info[nct_id].title,
                "story": {"id": story.id, "version": story.version, "sha256": story.sha256},
                "snapshot_date": found.inputs.roles.snapshot_date,
                "model": run["model"],
                "run_id": run["run_id"],
                "prompts": {
                    requests.JUDGMENT: run["judgment_prompt"],
                    requests.EXPLANATION: found.explanation_pin,
                },
                "roles_sha256": run["roles_sha256"],
                "split_sha256": run["splits"][nct_id],
                "reads": _reads(read, nct_id, readable),
                "lines": lines,
            }
        )
    return built


def tally(built: Mapping[str, bytes]) -> dict[str, int]:
    """How many lines are shown, and how many are not for each reason, over every trial."""
    counts = Counter(
        line["not_shown_because"] or "shown"
        for body in built.values()
        for line in json.loads(body)["lines"]
    )
    return {key: counts[key] for key in ("shown", *NOT_SHOWN) if counts[key]}


def folder(demo_dir: Path) -> Path:
    return demo_dir / "records"


def write_records(demo_dir: Path, built: Mapping[str, bytes]) -> int:
    target = folder(demo_dir)
    target.mkdir(parents=True, exist_ok=True)
    for stale in target.glob("NCT*.json"):  # derived: rebuilt whole
        if stale.stem not in built:
            stale.unlink()
    for nct_id, body in built.items():
        (target / f"{nct_id}.json").write_bytes(body)
    return len(built)
