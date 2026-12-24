"""The sheets a person reads, and the reader that trusts only what they filled in (Part B doc §11.1).

Two Markdown files at most, in ``demo/review/<run>/``: ``person-20.md``, the cards drawn at random, and
``person-disputed.md``, the cards the model reads sent to him (written only if there are any). A card has one
fillable place, ``Fine (yes or no):``; the sheet ends with ``Read by:`` and ``Date:``. The reader writes the
sheet again from the run and accepts a difference only in those places.

**A sheet counts only when it is signed:** a name, a real date, and an answer on every card. **"Not sure"
counts as no**, and so does anything else that is not a yes. A model's name on ``Read by:`` is refused.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

from nightingale_coxcomb.demo import DemoError, reads, roles, runfiles
from nightingale_coxcomb.demo.reads import Card, Reads

RANDOM = "person-20.md"
DISPUTED = "person-disputed.md"
MAX_NOT_FINE = 1  # of the random cards; more, and nothing is shown (§11.1 item 4)

FINE = "Fine (yes or no): "
READ_BY = "Read by: "
DATE = "Date: "
_FILLABLE = {
    FINE: re.compile(r"Fine \(yes or no\):(.*)"),
    READ_BY: re.compile(r"Read by:(.*)"),
    DATE: re.compile(r"Date:(.*)"),
}
_CARD = re.compile(r"### (NCT[0-9]{8}) position ([0-9]+)")
_YES = ("yes", "y", "fine")
_A_MODEL = re.compile(
    r"claude|opus|sonnet|haiku|fable|gpt|gemini|\bsol\b|\bmodel\b|\bai\b", re.IGNORECASE
)

HOW_TO_READ = (
    "Ask three things of each card: does it say what the rule says; does the sentence support the label; would "
    'it frighten or comfort someone wrongly. Answer yes if it is fine. "Not sure" counts as no. No notes are '
    "needed."
)


class SheetError(DemoError):
    """A sheet is refused."""


@dataclass(frozen=True)
class SheetState:
    read_by: str
    date: str
    answers: Mapping[Card, bool | None]  # None: not answered yet

    @property
    def signed(self) -> bool:
        return bool(self.read_by) and bool(self.date) and None not in self.answers.values()


@dataclass(frozen=True)
class Reading:
    """Everything known about who read what."""

    models: Reads = field(default_factory=Reads)
    random: SheetState | None = None
    disputed: SheetState | None = None

    @property
    def signed(self) -> tuple[SheetState, ...]:
        return tuple(s for s in (self.random, self.disputed) if s is not None and s.signed)

    def person_answer(self, card: Card) -> bool | None:
        """His answer from a signed sheet; None if no person has read the card."""
        for sheet in self.signed:
            if card in sheet.answers:
                return sheet.answers[card]
        return None

    @property
    def not_fine(self) -> int:
        """How many of the random cards he found not fine, once that sheet is signed."""
        if self.random is None or not self.random.signed:
            return 0
        return sum(answer is False for answer in self.random.answers.values())

    @property
    def held(self) -> bool:
        return self.not_fine > MAX_NOT_FINE

    @property
    def finished(self) -> bool:
        """Both models have read, and every card meant for a person has a person's answer."""
        disputed = self.models.with_outcome(reads.PERSON)
        return (
            self.models.both
            and self.random is not None
            and self.random.signed
            and (not disputed or (self.disputed is not None and self.disputed.signed))
        )


def folder(demo_dir: Path, run_id: str) -> Path:
    return demo_dir / "review" / run_id


def _card_lines(found: runfiles.Evaluation, card: Card, question: str | None) -> list[str]:
    nct_id, position = card
    trial = found.inputs.trials[nct_id]
    story = found.inputs.stories[trial.story_id]
    line = trial.line(position)
    result, explanation = found.results[nct_id][position], found.explained[nct_id][position]
    out = [f"### {nct_id} position {position}", ""]
    out += [f"Trial: {roles.evened(found.inputs.info[nct_id].title)}", ""]
    above = [roles.evened(h) for h in line.headings]
    above += [roles.evened(trial.line(p).text) for p in line.lead_ins]
    out += [f"> {text}" for text in above]
    out += [""] if above else []
    out += [f"The rule, on the {line.section} list: {roles.evened(line.text)}", ""]
    out.append(f"Label: {result.label}")
    if result.sentences:
        out.append("Cited sentences:")
        out += [f"- {i}. {story.sentences[i]}" for i in result.sentences]
    else:
        out.append("Cited sentences: none.")
    out += [
        "",
        f"What it means: {roles.evened(explanation.means or '')}",
        "",
        f"What the story says: {roles.evened(explanation.story or '')}",
        "",
        f"Question to ask: {roles.evened(explanation.ask or '') or '(none)'}",
        "",
    ]
    if question is not None:
        out += [f"Why this one came to you: {roles.evened(question)}", ""]
    return [*out, FINE]


def render(
    found: runfiles.Evaluation, title: str, cards: Sequence[Card], why: Mapping[Card, str]
) -> str:
    """A sheet with its fillable places empty: the cards under their story, in the order given."""
    out = [f"# {title}", "", f"Run {found.run['run_id']}. {len(cards)} cards.", "", HOW_TO_READ]
    story_id = None
    for card in cards:
        story = found.inputs.stories[found.inputs.trials[card[0]].story_id]
        if story.id != story_id:
            story_id = story.id
            out += ["", f"## Story: {story.id}", ""]
            out += [f"{index}. {sentence}" for index, sentence in enumerate(story.sentences)]
        out += ["", *_card_lines(found, card, why.get(card))]
    out += ["", "---", "", READ_BY, DATE]
    return "\n".join(out) + "\n"


def templates(found: runfiles.Evaluation, models: Reads) -> dict[str, tuple[str, tuple[Card, ...]]]:
    """``file name -> (blank sheet, its cards)``. Only once both models have read: the draw rests on it."""
    if not models.both:
        raise SheetError("no sheet for a person until both model reads are in reads.toml")
    drawn = reads.draw(found, models)
    made = {RANDOM: (render(found, "Cards drawn at random", drawn, {}), drawn)}
    story_of = {n: found.inputs.trials[n].story_id for n in found.run["trials"]}
    disputed = tuple(sorted(models.with_outcome(reads.PERSON), key=lambda c: (story_of[c[0]], *c)))
    if disputed:
        why = {card: models.findings[card].why for card in disputed}
        made[DISPUTED] = (render(found, "Cards the model reads left open", disputed, why), disputed)
    return made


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
            return f"the card for {match[1]} position {match[2]}"
    return "the top of the sheet"


def _filled(line: str, place: str) -> str:
    match = _FILLABLE[place].fullmatch(line)
    assert match is not None  # read_sheet has compared every line by now
    return match[1].strip()


def read_sheet(text: str, template: str, where: str) -> SheetState:
    """What was filled in, or ``SheetError`` if anything else in the sheet differs from a fresh one."""
    written, expected = _split(text), _split(template)
    for index, wanted in enumerate(expected):
        if index >= len(written) or not _matches(written[index], wanted):
            raise SheetError(
                f"{where}: {_card_at(expected, index)} is missing or was changed outside the "
                "places that can be filled in"
            )
    if len(written) != len(expected):
        raise SheetError(f"{where}: has lines added after the end")
    answers: dict[Card, bool | None] = {}
    card: Card | None = None
    read_by = date = ""
    for line, wanted in zip(written, expected, strict=True):
        if match := _CARD.fullmatch(wanted):
            card = (match[1], int(match[2]))
        elif wanted == FINE:
            assert card is not None
            answer = _filled(line, FINE).casefold().rstrip(".")
            answers[card] = None if not answer else answer in _YES
        elif wanted == READ_BY:
            read_by = _filled(line, READ_BY)
        elif wanted == DATE:
            date = _filled(line, DATE)
    if _A_MODEL.search(read_by):
        raise SheetError(f"{where}: a model is not a person: its read goes in {reads.FILE}")
    if date and not reads.real_date(date):
        raise SheetError(f"{where}: {date!r} on the Date line is not a date as YYYY-MM-DD")
    return SheetState(read_by, date, answers)


def is_blank(text: str) -> bool:
    """Nothing filled in."""
    return not any(
        match[1].strip()
        for line in _split(text)
        for pattern in _FILLABLE.values()
        if (match := pattern.fullmatch(line)) is not None
    )


def write_sheets(demo_dir: Path, found: runfiles.Evaluation) -> list[Path]:
    """The person's sheets. One that anyone has filled in is never replaced: nothing is written then."""
    run_id = found.run["run_id"]
    if not found.complete:
        raise SheetError(f"run {run_id}: not every request has a final outcome yet")
    target = folder(demo_dir, run_id)
    wanted = {
        target / name: body
        for name, (body, _) in templates(found, reads.load(demo_dir, found)).items()
    }
    for path in (target / RANDOM, target / DISPUTED):
        if path.exists():
            old = path.read_text(encoding="utf-8")
            if old != wanted.get(path) and not is_blank(old):
                raise SheetError(f"{path} is filled in and a new sheet would differ: not replaced")
    target.mkdir(parents=True, exist_ok=True)
    if target / DISPUTED not in wanted:
        (target / DISPUTED).unlink(missing_ok=True)  # blank, by the check above
    for path, body in wanted.items():
        path.write_text(body, encoding="utf-8")
    return list(wanted)


def load(demo_dir: Path, found: runfiles.Evaluation) -> Reading:
    """``reads.toml`` and the sheets that exist, each checked."""
    target = folder(demo_dir, found.run["run_id"])
    models = reads.load(demo_dir, found)
    if not target.is_dir():
        return Reading(models)
    extra = sorted(p.name for p in target.iterdir() if p.name not in (reads.FILE, RANDOM, DISPUTED))
    if extra:
        raise SheetError(f"{target / extra[0]}: not a file of the reads")
    states: dict[str, SheetState] = {}
    if any((target / name).exists() for name in (RANDOM, DISPUTED)):
        made = templates(found, models)
        for name in (RANDOM, DISPUTED):
            path = target / name
            if not path.exists():
                continue
            if name not in made:
                raise SheetError(f"{path}: {reads.FILE} sends no card to a person")
            try:
                text = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError) as error:
                raise SheetError(f"{path}: cannot be read ({type(error).__name__})") from error
            states[name] = read_sheet(text, made[name][0], str(path))
    return Reading(models, states.get(RANDOM), states.get(DISPUTED))
