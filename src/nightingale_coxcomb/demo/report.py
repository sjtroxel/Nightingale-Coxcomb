"""The development report: ``demo/development/reports/<run>.md`` (Part B doc §9).

For a development or rehearsal run. It leads with the mistake this part exists to prevent: a line the silence
key does not list that came back with a label other than "not enough information", **before** the evidence
rule. The key is one reading by Claude of whether the story says anything about a line, and is never an
accuracy figure. A run that is only partly collected is reported as it stands.
"""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Iterable
from pathlib import Path

from nightingale_coxcomb.demo import DemoError, judgments, requests, roles, runfiles

PREAMBLE = (
    "The silence key is one reading by Claude of whether each story says anything about each line. **It is not "
    "an accuracy figure** and is never published as one."
)


class ReportError(DemoError):
    """The report cannot be written."""


def report_path(demo_dir: Path, run_id: str) -> Path:
    return demo_dir / "development" / "reports" / f"{run_id}.md"


def silence_key(demo_dir: Path) -> dict[str, set[int]]:
    """NCT ID -> the positions the key says the story speaks to."""
    path = demo_dir / "development" / "silence-key.json"
    try:
        data = json.loads(path.read_bytes().decode("utf-8"))
        return {
            nct: {entry["position"] for entry in trial["speaks"]}
            for nct, trial in data["trials"].items()
        }
    except (OSError, UnicodeDecodeError, ValueError, KeyError, TypeError, AttributeError) as error:
        raise ReportError(f"{path}: cannot be read ({type(error).__name__})") from error


def _quoted(value: object) -> str:
    return roles.evened(value) if isinstance(value, str) else repr(value)


def _cited(found: runfiles.Evaluation, nct_id: str, value: object) -> str:
    sentences = found.inputs.story_of(nct_id).sentences
    if not isinstance(value, list) or not value:
        return "none"
    out = []
    for index in value:
        if isinstance(index, int) and not isinstance(index, bool) and 0 <= index < len(sentences):
            out.append(f"{index}. {sentences[index]}")
        else:
            out.append(f"{index!r} (not a sentence)")
    return " / ".join(out)


def _section(title: str, rows: Iterable[str]) -> list[str]:
    listed = list(rows)
    return ["", f"## {title}", "", *(listed or ["None."])]


def render(found: runfiles.Evaluation, key: dict[str, set[int]]) -> str:
    run = found.run
    everything: list[tuple[str, roles.Line, judgments.Judged]] = [
        (nct, found.inputs.trials[nct].line(position), result)
        for nct in run["trials"]
        for position, result in sorted(found.results[nct].items())
    ]
    silent = []
    for nct, line, result in everything:
        if result.decided_by != judgments.BY_MODEL or "label" not in result.raw:
            continue
        label = result.raw.get("label")
        if isinstance(label, str) and label.casefold() == requests.NOT_ENOUGH:
            continue
        if line.position in key.get(nct, set()):
            continue
        silent.append(
            f'- {nct} position {line.position} ({line.section}): "{_quoted(label)}"\n'
            f"  - line: {roles.evened(line.text)}\n"
            f"  - quote: {_quoted(result.raw.get('quote'))}\n"
            f"  - reason: {_quoted(result.raw.get('reason'))}\n"
            f"  - cites: {_cited(found, nct, result.raw.get('sentences'))}"
        )
    unlisted = [n for n in run["trials"] if n not in key]
    labels = Counter(result.label for _, _, result in everything if result.label)
    said = Counter(result.model_label for _, _, result in everything if result.model_label)
    pending = [
        c.request_id for c in found.judgment_calls if not found.judgment_stage.final(c.request_id)
    ]
    out = [
        f"# Run {run['run_id']} ({run['kind']}, {run['model']})",
        "",
        PREAMBLE,
        "",
        f"Trials: {', '.join(run['trials'])}. Judgment prompt {run['judgment_prompt']['version']}.",
    ]
    if unlisted:
        out += [
            "",
            f"**The key does not cover {', '.join(unlisted)}**: every label there is listed.",
        ]
    out += _section(
        'Silent lines with a label other than "not enough information" (before the evidence rule)',
        silent,
    )
    out += _section(
        "Counts by label",
        [f"- {label}: {labels[label]}" for label in requests.SITE_LABELS]
        + [f"- the model said {label}: {count}" for label, count in sorted(said.items())],
    )
    out += _section(
        "Whole calls that failed",
        [
            f"- {call.request_id}: {result.failure}"
            for call, result in found.whole
            if result.failure
        ],
    )
    out += _section(
        "Failed lines",
        [
            f"- {nct} position {line.position}: {result.failure}"
            for nct, line, result in everything
            if not result.passed
        ],
    )
    out += _section(
        "Changed by the evidence rule",
        [
            f'- {nct} position {line.position}: the model said "{result.model_label}" with no sentence'
            for nct, line, result in everything
            if result.changed
        ],
    )
    out += _section(
        "Warnings",
        [
            f"- {nct} position {line.position}: {warning}"
            for nct, line, result in everything
            for warning in result.warnings
        ],
    )
    out += _section("Judgment requests with no final outcome", [f"- {i}" for i in pending])
    ignored = sum(result.ignored for _, result in found.whole)
    out += _section("Items for positions never asked about", [f"- {ignored}"] if ignored else [])
    if found.explanation_pin is not None:
        rows = []
        for nct in run["trials"]:
            for position, explanation in sorted(found.explained[nct].items()):
                grade = "-" if explanation.grade is None else f"{explanation.grade:.1f}"
                row = (
                    f"- {nct} position {position}: {found.results[nct][position].label} "
                    f"(grade {grade})"
                )
                if explanation.failures:
                    row += f"\n  - FAILED: {'; '.join(explanation.failures)}"
                if explanation.warnings:
                    row += f"\n  - warnings: {'; '.join(explanation.warnings)}"
                for name, text in (
                    ("means", explanation.means),
                    ("story", explanation.story),
                    ("ask", explanation.ask),
                ):
                    if text:
                        row += f"\n  - {name}: {roles.evened(text)}"
                rows.append(row)
        out += _section(f"Explanations (prompt {found.explanation_pin['version']})", rows)
    return "\n".join(out) + "\n"


def write_report(demo_dir: Path, found: runfiles.Evaluation) -> Path:
    if found.run["kind"] == runfiles.BUILD:
        raise ReportError(
            "the report is for development and rehearsal runs: a build has its sheets"
        )
    path = report_path(demo_dir, found.run["run_id"])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render(found, silence_key(demo_dir)), encoding="utf-8")
    return path
