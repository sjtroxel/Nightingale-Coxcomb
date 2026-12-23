"""``demo/records/<NCT ID>.json``: what Phase 6 reads (Part B doc §12).

One entry for **every rule and lead-in** of the trial, whatever its role or outcome. ``shown`` is true only
with every check passed, the trial signed and no mark; otherwise ``not_shown_because`` is one of a fixed list.
"""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

from nightingale_coxcomb.demo import DemoError, requests, review, roles, runfiles, to_json_bytes

SCHEMA_VERSION = 1

BY_ROLE = "its role asks for no explanation"
BY_JUDGMENT = "the judgment failed a check"
BY_EXPLANATION = "the explanation failed a check"
BY_MARK = "marked do not show"
BY_UNREAD = "the trial has not been read"
NOT_SHOWN = (BY_ROLE, BY_JUDGMENT, BY_EXPLANATION, BY_MARK, BY_UNREAD)


class RecordError(DemoError):
    """The records cannot be built."""


def _line(
    found: runfiles.Evaluation,
    nct_id: str,
    line: roles.Line,
    sheet: review.SheetState | None,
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
            "option": result.option,
            "label": result.label,
            "changed": result.changed,
        }
    parts = None
    if explanation is not None and explanation.means is not None:
        parts = {"means": explanation.means, "story": explanation.story, "ask": explanation.ask}
    carried = line.judged or line.coded
    signed = sheet is not None and sheet.signed
    marked = sheet is not None and line.position in sheet.marked
    if not carried:
        why = BY_ROLE
    elif result is None or not result.passed:
        why = BY_JUDGMENT
    elif explanation is None or not explanation.passed:
        why = BY_EXPLANATION
    elif marked:
        why = BY_MARK
    elif not signed:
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
        "read_by_person": signed and carried and explanation is not None and explanation.passed,
        "shown": why is None,
        "not_shown_because": why,
    }


def build_records(
    found: runfiles.Evaluation, sheets: Mapping[str, review.SheetState]
) -> dict[str, bytes]:
    """``NCT ID -> bytes`` for every trial of a complete run."""
    run = found.run
    if not found.complete:
        raise RecordError(f"run {run['run_id']}: not every request has a final outcome yet")
    built = {}
    for nct_id in run["trials"]:
        trial = found.inputs.trials[nct_id]
        story = found.inputs.stories[trial.story_id]
        sheet = sheets.get(nct_id)
        read = None
        if sheet is not None and sheet.signed:
            read = {"by": sheet.read_by, "date": sheet.date}
        lines = [
            _line(found, nct_id, line, sheet)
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
                "read": read,
                "lines": lines,
            }
        )
    return built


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
