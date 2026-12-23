"""The review sheets he reads, and the reader that trusts only what he filled in (Part B doc §11).

One Markdown file a trial, ``demo/review/<run>/<NCT ID>.md``. A sheet has five fillable places: ``Opus:``, the
``do not show`` box, ``Why:``, ``Read by:`` and ``Date:``. The reader writes the sheet again from the run and
accepts a difference only in those places, so a card deleted or edited by accident is refused by name. **A
trial is signed only when both last lines are filled and the date is a real one.** Anything typed in a box
counts as a mark: "not sure" counts as no.
"""

from __future__ import annotations

import datetime
import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from nightingale_coxcomb.demo import DemoError, judgments, roles, runfiles

OPUS = "Opus: "
BOX = "- [ ] do not show"
WHY = "Why: "
READ_BY = "Read by: "
DATE = "Date: "

_FILLABLE = {
    OPUS: re.compile(r"Opus:(.*)"),
    BOX: re.compile(r"- \[(.*)\] do not show\s*"),
    WHY: re.compile(r"Why:(.*)"),
    READ_BY: re.compile(r"Read by:(.*)"),
    DATE: re.compile(r"Date:(.*)"),
}
_CARD = re.compile(r"### Position ([0-9]+)")
_DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")

HOW_TO_READ = (
    "Ask three things of each card: does it say what the rule says; does the sentence support the label; would "
    'it frighten or comfort someone wrongly. "Not sure" counts as no. To keep a card off the site, put an x in '
    "its box."
)


class SheetError(DemoError):
    """A sheet is refused."""


@dataclass(frozen=True)
class SheetState:
    read_by: str
    date: str
    marked: Mapping[int, str]  # position -> why (may be blank)

    @property
    def signed(self) -> bool:
        return bool(self.read_by) and bool(self.date)


def sheet_path(demo_dir: Path, run_id: str, nct_id: str) -> Path:
    return demo_dir / "review" / run_id / f"{nct_id}.md"


def no_explanation_because(
    line: roles.Line,
    result: judgments.Judged | None,
    failures: tuple[str, ...] | None,
) -> str | None:
    """Why a line has no explanation to show, or None if it has one."""
    if line.role not in roles.JUDGED and line.role not in roles.CODED:
        return f"its role ({line.role}) asks for none"
    if result is None:
        return "it has no judgment"
    if not result.passed:
        return f"its judgment failed a check: {result.failure}"
    if failures is None:
        return "no explanation was made"
    if failures:
        return f"its explanation failed a check: {'; '.join(failures)}"
    return None


def render(found: runfiles.Evaluation, nct_id: str) -> str:
    """The sheet for one trial, its five fillable places empty."""
    trial = found.inputs.trials[nct_id]
    story = found.inputs.stories[trial.story_id]
    results = found.results[nct_id]
    explained = found.explained[nct_id]
    out = [
        f"# {roles.evened(found.inputs.info[nct_id].title)} ({nct_id})",
        "",
        f"Run {found.run['run_id']}. Story: {trial.story_id}.",
        "",
        HOW_TO_READ,
        "",
        "## The story",
        "",
    ]
    out += [f"{index}. {sentence}" for index, sentence in enumerate(story.sentences)]
    section = None
    for line in trial.lines:
        if line.role is None:
            continue
        if line.section != section:
            section = line.section
            out += ["", f"## The {section} list"]
        out += ["", f"### Position {line.position}", ""]
        out += [
            f"> {text}"
            for text in [roles.evened(h) for h in line.headings]
            + [roles.evened(trial.line(p).text) for p in line.lead_ins]
        ]
        out += [f"The line, on the {line.section} list: {roles.evened(line.text)}", ""]
        result = results.get(line.position)
        explanation = explained.get(line.position)
        failures = None if explanation is None else explanation.failures
        why = no_explanation_because(line, result, failures)
        if why is not None:
            out.append(f"No explanation: {why}.")
            continue
        assert result is not None and explanation is not None
        out.append(f"Label: {result.label}")
        if result.changed:
            out.append(
                f'(The model said "{result.model_label}"; changed because it cited no sentence.)'
            )
        if result.sentences:
            out.append("Cited sentences:")
            out += [f"- {i}. {story.sentences[i]}" for i in result.sentences]
        else:
            out.append("Cited sentences: none.")
        out += [
            "",
            f"What it means: {roles.evened(explanation.means or '')}",
            f"What the story says: {roles.evened(explanation.story or '')}",
            f"Question to ask: {roles.evened(explanation.ask or '') or '(none)'}",
        ]
        warnings = [*result.warnings, *explanation.warnings]
        if warnings:
            out.append(f"Warnings: {'; '.join(warnings)}")
        out += ["", OPUS, BOX, WHY]
    out += ["", "---", "", READ_BY, DATE]
    return "\n".join(out) + "\n"


def _split(text: str) -> list[str]:
    """The lines, with one newline at the end whatever an editor left there."""
    return (text.replace("\r\n", "\n").rstrip("\n") + "\n").split("\n")


def _matches(written: str, wanted: str) -> bool:
    pattern = _FILLABLE.get(wanted)
    if pattern is None:
        return written.rstrip() == wanted.rstrip()
    return pattern.fullmatch(written) is not None


def _card_at(expected: list[str], index: int) -> str:
    for line in reversed(expected[: index + 1]):
        if match := _CARD.fullmatch(line):
            return f"the card for position {match[1]}"
    return "the top of the sheet"


def read_sheet(text: str, template: str, where: str) -> SheetState:
    """What he filled in, or ``SheetError`` if anything else in the sheet differs from a fresh one."""
    written, expected = _split(text), _split(template)
    for index, wanted in enumerate(expected):
        if index >= len(written) or not _matches(written[index], wanted):
            raise SheetError(
                f"{where}: {_card_at(expected, index)} is missing or was changed outside the five "
                "places that can be filled in"
            )
    if len(written) != len(expected):
        raise SheetError(f"{where}: has lines added after the end")
    marked: dict[int, str] = {}
    position = None
    box = False
    read_by = date = ""
    for line, wanted in zip(written, expected, strict=True):
        if match := _CARD.fullmatch(wanted):
            position, box = int(match[1]), False
        elif wanted == BOX:
            found = _FILLABLE[BOX].fullmatch(line)
            assert found is not None and position is not None
            box = bool(found[1].strip())
            if box:
                marked[position] = ""
        elif wanted == WHY:
            found = _FILLABLE[WHY].fullmatch(line)
            assert found is not None and position is not None
            reason = found[1].strip()
            if reason and not box:
                raise SheetError(
                    f"{where}: the card for position {position} gives a why with an empty box"
                )
            if box:
                marked[position] = reason
        elif wanted == READ_BY:
            found = _FILLABLE[READ_BY].fullmatch(line)
            assert found is not None
            read_by = found[1].strip()
        elif wanted == DATE:
            found = _FILLABLE[DATE].fullmatch(line)
            assert found is not None
            date = found[1].strip()
    if date and not _real_date(date):
        raise SheetError(f"{where}: {date!r} on the Date line is not a date as YYYY-MM-DD")
    return SheetState(read_by, date, marked)


def _real_date(text: str) -> bool:
    if not _DATE.fullmatch(text):
        return False
    try:
        datetime.date.fromisoformat(text)
    except ValueError:
        return False
    return True


def is_blank(text: str) -> bool:
    """Nothing filled in: every fillable line empty and every box unmarked."""
    for line in _split(text):
        for pattern in _FILLABLE.values():
            match = pattern.fullmatch(line)
            if match is not None and match[1].strip():
                return False
    return True


def write_sheets(demo_dir: Path, found: runfiles.Evaluation) -> list[Path]:
    """One sheet a trial. A sheet anyone has filled in is never replaced: nothing is written then."""
    run_id = found.run["run_id"]
    if not found.complete:
        raise SheetError(f"run {run_id}: not every request has a final outcome yet")
    wanted = {sheet_path(demo_dir, run_id, n): render(found, n) for n in found.run["trials"]}
    for path, body in wanted.items():
        if path.exists():
            old = path.read_text(encoding="utf-8")
            if old != body and not is_blank(old):
                raise SheetError(f"{path} is filled in and a new sheet would differ: not replaced")
    for path, body in wanted.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")
    return list(wanted)


def states(demo_dir: Path, found: runfiles.Evaluation) -> dict[str, SheetState]:
    """Every trial's sheet that exists, checked. A trial with no sheet has not been read."""
    run_id = found.run["run_id"]
    read = {}
    for nct_id in found.run["trials"]:
        path = sheet_path(demo_dir, run_id, nct_id)
        if not path.exists():
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as error:
            raise SheetError(f"{path}: cannot be read ({type(error).__name__})") from error
        read[nct_id] = read_sheet(text, render(found, nct_id), str(path))
    folder = demo_dir / "review" / run_id
    if folder.is_dir():
        extra = sorted(p.name for p in folder.iterdir() if p.stem not in found.run["trials"])
        if extra:
            raise SheetError(f"{folder}/{extra[0]}: not a sheet of this run")
    return read
