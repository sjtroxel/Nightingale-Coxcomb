"""The label-blind alignment review: the rules, the sample, the sheet he fills in, and its read-back.

**What it is for** (Phase 2 IMPLEMENTATION doc §7). The label file names each judged criterion by its words;
the model answers by number, one answer for each numbered criterion of a trial's inclusion or exclusion text.
This module places every judgment on a numbered criterion by the rules of §7.1, written before any label was
seen, proposes an exclusion where the rules cannot place it, and writes the sheet he reads: every row the
rules did not place plainly, and a seeded sample of the ones they did (§7.3). It reads the criterion texts
through ``testset/criteria.py`` and the trials through ``testset/build.py``: no label column, no note.

**The numbers are the model's.** ``numbered_criteria`` repeats the loop of NIH's ``parse_criteria``, and every
request's items are cross-checked against ``request_builder.parse_criteria`` itself, so the number on the
sheet is the number the model answers by. ``instrument/`` is not changed to expose it.

**The rules** (each row, in annotation-ID order; exact comparison, no normalization of any kind): v1
(already excluded by ``exclusions-v1.toml``); A (exactly one numbered criterion shares its first 60
characters); C (two or more share them and are identical: the lowest number, or the next one up for each
further judgment on the same set, in annotation-ID order); D (two or more share them, differ, and exactly one
equals the full text); B (no prefix match, and the text lies inside exactly one numbered criterion); F
(anything else, with its reason). Then E: a numbered criterion that A, B, C or D placed two or more judgments
on takes every one of them, excluded.

**The sheet** is written once (``"xb"``) and he fills in its ``answer <id>:`` lines. ``read_sheet``
regenerates it from the same inputs, blanks every answer line in both, and refuses unless they are equal byte
for byte, so nothing but an answer can have changed; then it parses the answers. It names line numbers and
annotation IDs, never a line's text; the commands print counts only, and never his reasons.

**The map and the second exclusion list** (step 3c) are written from the answered sheet: ``build_files``
turns the alignment and his parsed answers into the bytes of ``alignment-v1.jsonl`` (one line per judgment
projected to a match) and ``exclusions-v2.toml`` (v1's two rows, then every other judgment projected to an
exclusion), after refusing a blank answer line or a collision, and reads both back through their own readers
before anything is written. ``instrument/alignment.py`` applies the map; this module only writes it, and never
reads a label.

**What it never does.** It sends nothing, reads no label, and prints no criterion, trial or sheet text. No
count is written in this file: every count is computed, and the real-file tests pin them.
"""

from __future__ import annotations

import hashlib
import random
import re
import unicodedata
from collections import Counter, defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Literal

from nightingale_coxcomb.instrument import alignment as applier
from nightingale_coxcomb.instrument import exclusions as exclusions_reader
from nightingale_coxcomb.instrument import request_builder as rb
from nightingale_coxcomb.instrument.exclusions import Exclusion, ExclusionError, ExclusionList
from nightingale_coxcomb.instrument.request_body import canonical_bytes
from nightingale_coxcomb.testset import build
from nightingale_coxcomb.testset.criteria import Criterion

PREFIX = 60
SHORT_PREFIX = 30
# The project's evaluation seed (planning/07 §3); the sample's size is §7.3's.
SAMPLE_SEED = 20261202
SAMPLE_SIZE = 100

EXCLUSIONS_V1 = exclusions_reader.EXCLUSIONS_V1
SHEET_PATH = Path("docs/phases/evidence/phase-2/alignment-review.md")

Rule = Literal["A", "B", "C", "D", "E", "F", "v1"]
Proposal = tuple[Literal["match"], int] | tuple[Literal["exclude"]]
RULES_IN_SHEET_ORDER: tuple[Rule, ...] = ("E", "F", "B", "C", "D")
PLACING_RULES: tuple[Rule, ...] = ("A", "B", "C", "D")

# F's reasons, in the order they are tried (the first that applies). Each reason's text starts with its
# phrase.
F_INSIDE_SEVERAL = "inside several numbered criteria"
F_CONTAINS_WHOLE = "contains one or more whole numbered criteria"
F_SHORT_PREFIX = "matches a numbered criterion on the first 30 characters but not 60"
F_RAW_ONLY = "in the trial's raw text but in no numbered criterion"
F_NOT_FOUND = "not found in this kind's criteria"
F_SHARED_PREFIX = "several numbered criteria share its first 60 characters"

# Characters that would break a one-line blockquote or the file's whitespace rules; none is in the real texts.
_BREAKING = "\n\r\t\x0b\x0c\x85\u2028\u2029"


class AlignError(Exception):
    """The inputs cannot be aligned, or a sheet cannot be made or read. Names IDs and numbers, never text."""


class SheetExists(AlignError):
    """The sheet is already there: it is write-once, because he fills it in."""


class SheetMissing(AlignError):
    """There is no sheet to read."""


class SheetChanged(AlignError):
    """The file differs from the regeneration somewhere that is not an answer line."""


class AnswerError(AlignError):
    """An answer line does not parse, names an ID the sheet does not hold, or repeats one."""


class MapExists(AlignError):
    """A map file is already there: the map and the second exclusion list are write-once."""


class MapMissing(AlignError):
    """A committed map file is not there to be checked."""


class MapDiffers(AlignError):
    """A committed map file differs from what the sheet and the rules make now."""


# --- the numbered criteria ---------------------------------------------------


def numbered_criteria(raw: str) -> tuple[str, ...]:
    """The criteria ``rb.parse_criteria`` numbers, in order: the stripped blocks of ``raw``, less the
    headings (a block holding "inclusion criteria" or "exclusion criteria") and any under 5 characters."""
    items: list[str] = []
    for block in raw.split("\n\n"):
        criterion = block.strip()
        lowered = criterion.lower()
        if "inclusion criteria" in lowered or "exclusion criteria" in lowered:
            continue
        if len(criterion) < 5:
            continue
        items.append(criterion)
    return tuple(items)


def checked_criteria(raw: str, request_id: str) -> tuple[str, ...]:
    """``numbered_criteria``, after the cross-check with ``rb.parse_criteria`` (the model's own numbering)."""
    items = numbered_criteria(raw)
    shown, count = rb.parse_criteria(raw)
    if "".join(f"{i}. {c}\n" for i, c in enumerate(items)) != shown or len(items) != count:
        raise AlignError(
            f"{request_id}: the numbered criteria do not equal what parse_criteria numbers, so the "
            "sheet's numbers would not be the model's"
        )
    return items


# --- one row, and the whole alignment ----------------------------------------


@dataclass(frozen=True)
class Row:
    """One judgment: where the rules placed it, and what is proposed.

    ``rule`` is the rule it ends under; ``first_rule`` is set for an E row (the rule that placed it before E
    took it). ``number`` is the numbered criterion it was placed on (A, B, C, D and E rows), or ``None`` (F
    and v1). ``reason`` is a machine-made sentence of IDs and numbers, never a text.
    """

    annotation_id: int
    patient_id: str
    trial_id: str
    kind: rb.Kind
    request_id: str
    rule: Rule
    first_rule: Rule | None
    proposal: Proposal
    reason: str
    number: int | None

    @property
    def origin(self) -> Rule:
        """The rule that first placed it (the same as ``rule`` except for an E row)."""
        return self.first_rule or self.rule


@dataclass(frozen=True)
class Alignment:
    """Every row, and what the sheet needs besides: each call's numbered criteria, each row's text."""

    rows: tuple[Row, ...]
    criteria: Mapping[str, tuple[str, ...]]  # request ID -> the numbered criteria the model sees
    texts: Mapping[
        int, str | None
    ]  # annotation ID -> the judged criterion's text (None: annotation 883's)
    provenance: tuple[tuple[str, str], ...]  # (input's name, SHA-256), for the sheet's header


@dataclass(frozen=True)
class _Verdict:
    rule: Rule
    number: int | None
    reason: str
    hits: tuple[int, ...]


def _nums(numbers: Sequence[int]) -> str:
    return ", ".join(str(number) for number in numbers)


def _verdict(text: str, items: Sequence[str], raw: str) -> _Verdict:
    """The rule for one text against one call's numbered criteria (``raw``: the criteria, unnumbered)."""
    head = text[:PREFIX]
    hits = tuple(i for i, item in enumerate(items) if item[:PREFIX] == head)
    if len(hits) == 1:
        reason = f"its first {PREFIX} characters equal numbered criterion {hits[0]} only"
        return _Verdict("A", hits[0], reason, hits)
    if len(hits) >= 2:
        if len({items[i] for i in hits}) == 1:
            return _Verdict("C", hits[0], "", hits)  # its reason is made once its set is known
        equal = tuple(i for i in hits if items[i] == text)
        if len(equal) == 1:
            reason = (
                f"its first {PREFIX} characters equal numbered criteria {_nums(hits)}; "
                f"only criterion {equal[0]} equals its full text"
            )
            return _Verdict("D", equal[0], reason, hits)
        verb = "none equals it" if not equal else "more than one equals it"
        reason = f"{F_SHARED_PREFIX} and {verb}: criteria {_nums(hits)}"
        return _Verdict("F", None, reason, hits)

    inside = tuple(i for i, item in enumerate(items) if text in item)
    if len(inside) == 1:
        reason = f"the criterion text lies inside numbered criterion {inside[0]} only"
        return _Verdict("B", inside[0], reason, hits)
    if len(inside) >= 2:
        return _Verdict("F", None, f"{F_INSIDE_SEVERAL}: {_nums(inside)}", hits)
    whole = tuple(i for i, item in enumerate(items) if item in text)
    if whole:
        return _Verdict("F", None, f"{F_CONTAINS_WHOLE}: {_nums(whole)}", hits)
    short = tuple(i for i, item in enumerate(items) if item[:SHORT_PREFIX] == text[:SHORT_PREFIX])
    if short:
        return _Verdict("F", None, f"{F_SHORT_PREFIX}: {_nums(short)}", hits)
    if head in raw:
        return _Verdict("F", None, F_RAW_ONLY, hits)
    return _Verdict("F", None, F_NOT_FOUND, hits)


def load_v1(path: Path = EXCLUSIONS_V1) -> ExclusionList:
    """The first exclusion list, through the instrument's own reader (``tomllib`` inside it)."""
    try:
        return exclusions_reader.load_exclusions(path)
    except exclusions_reader.ExclusionError as error:
        raise AlignError(f"exclusions-v1 cannot be read: {error}") from error


def align(inputs: build.Inputs, v1: ExclusionList) -> Alignment:
    """Place every label row by the rules of §7.1, then apply rule E. Names IDs only when it refuses."""
    rows_in = sorted(inputs.criteria.rows, key=lambda row: row.annotation_id)
    by_id = {row.annotation_id: row for row in rows_in}

    already_excluded: set[int] = set()
    for entry in v1.entries:
        target = by_id.get(entry.annotation_id)
        if target is None:
            raise AlignError(
                f"exclusions-v1 names annotation {entry.annotation_id}: no such judgment"
            )
        if (target.patient_id, target.trial_id) != (entry.patient_id, entry.trial_id):
            raise AlignError(
                f"exclusions-v1, annotation {entry.annotation_id}: its patient or trial is not the "
                "judgment's"
            )
        already_excluded.add(entry.annotation_id)

    extracted = {trial.nct_id: trial.record for trial in inputs.extract.trials}
    items_by_request: dict[str, tuple[str, ...]] = {}
    raw_by_request: dict[str, str] = {}
    for patient_id, trial_id in inputs.criteria.pairs():
        record, _, _ = build.resolve_trial(patient_id, trial_id, inputs.sigir, extracted)
        for kind in rb.KINDS:
            rid = rb.request_id(patient_id, trial_id, kind)
            try:
                raw = record[f"{kind}_criteria"]
            except KeyError as error:
                raise AlignError(f"{rid}: the trial's record has no {kind}_criteria") from error
            items_by_request[rid] = checked_criteria(raw, rid)
            raw_by_request[rid] = raw

    verdicts: list[tuple[Criterion, str, _Verdict | None]] = []
    for row in rows_in:
        rid = rb.request_id(row.patient_id, row.trial_id, row.kind)
        if row.annotation_id in already_excluded:
            verdicts.append((row, rid, None))
            continue
        if not row.text:
            raise AlignError(
                f"annotation {row.annotation_id}: no criterion text, and exclusions-v1 does not name it"
            )
        verdicts.append((row, rid, _verdict(row.text, items_by_request[rid], raw_by_request[rid])))

    # Rule C: one set of identical criteria (same call, same hits) carries several judgments, which take the
    # hits in ascending order by annotation ID (the rows are in that order already).
    sets: dict[tuple[str, tuple[int, ...]], list[int]] = defaultdict(list)
    for row, rid, verdict in verdicts:
        if verdict is not None and verdict.rule == "C":
            sets[(rid, verdict.hits)].append(row.annotation_id)
    for (rid, hits), members in sets.items():
        if len(members) > len(hits):
            raise AlignError(
                f"{rid}: {len(members)} judgments on a set of {len(hits)} identical numbered criteria; "
                "the rules do not cover it"
            )

    placed: list[Row] = []
    for row, rid, verdict in verdicts:
        if verdict is None:
            placed.append(
                Row(
                    row.annotation_id,
                    row.patient_id,
                    row.trial_id,
                    row.kind,
                    rid,
                    "v1",
                    None,
                    ("exclude",),
                    "already excluded by exclusions-v1",
                    None,
                )
            )
            continue
        number, reason = verdict.number, verdict.reason
        if verdict.rule == "C":
            members = sets[(rid, verdict.hits)]
            turn = members.index(row.annotation_id)
            number = verdict.hits[turn]
            reason = (
                f"numbered criteria {_nums(verdict.hits)} are identical; this is judgment {turn + 1} of "
                f"{len(members)} on them, and takes criterion {number}"
            )
        proposal: Proposal = ("exclude",) if number is None else ("match", number)
        placed.append(
            Row(
                row.annotation_id,
                row.patient_id,
                row.trial_id,
                row.kind,
                rid,
                verdict.rule,
                None,
                proposal,
                reason,
                number,
            )
        )

    # Rule E: a criterion two or more rows were placed on takes every one of them.
    carried: dict[tuple[str, int], list[int]] = defaultdict(list)
    for item in placed:
        if item.rule in PLACING_RULES and item.number is not None:
            carried[(item.request_id, item.number)].append(item.annotation_id)
    final: list[Row] = []
    for item in placed:
        key = (item.request_id, item.number) if item.number is not None else None
        if key is not None and item.rule in PLACING_RULES and len(carried[key]) >= 2:
            ids = carried[key]
            final.append(
                replace(
                    item,
                    rule="E",
                    first_rule=item.rule,
                    proposal=("exclude",),
                    reason=(
                        f"numbered criterion {key[1]} would carry {len(ids)} judgments: {_nums(ids)}"
                    ),
                )
            )
        else:
            final.append(item)

    provenance = (
        ("label file", inputs.label_file_sha256),
        ("SIGIR trials file", inputs.sigir.sha256),
        ("trial extract", inputs.extract_sha256),
        ("exclusions-v1", v1.sha256),
    )
    return Alignment(
        tuple(final),
        items_by_request,
        {row.annotation_id: row.text for row in rows_in},
        provenance,
    )


# --- the sample, the rows for his read, the counts ---------------------------


def draw_sample(pool: Sequence[int], size: int = SAMPLE_SIZE) -> tuple[int, ...]:
    """``size`` of ``pool`` (annotation IDs, sorted) from ``random.Random(SAMPLE_SEED)``, shown sorted."""
    if size > len(pool):
        raise AlignError(f"a sample of {size} cannot be drawn from a pool of {len(pool)}")
    return tuple(sorted(random.Random(SAMPLE_SEED).sample(sorted(pool), size)))


def sample_ids(alignment: Alignment, size: int = SAMPLE_SIZE) -> tuple[int, ...]:
    """The sample of A: drawn from A's rows that E did not take, sorted by annotation ID."""
    return draw_sample([row.annotation_id for row in alignment.rows if row.rule == "A"], size)


def read_ids(alignment: Alignment) -> tuple[int, ...]:
    """Every row for his read outside the sample: E, F, B, C and D rows, by annotation ID."""
    return tuple(row.annotation_id for row in alignment.rows if row.rule in RULES_IN_SHEET_ORDER)


def differs(alignment: Alignment, row: Row) -> bool:
    """Whether the numbered criterion a row is placed on is not, in full, the row's own text."""
    if row.number is None:
        return False
    return alignment.criteria[row.request_id][row.number] != alignment.texts[row.annotation_id]


FLAG_DIFFERS = "full text differs"
FLAG_SHARES = "shares its first {prefix} characters with {kind} criterion"
FLAG_CONTAINS = "also contains numbered criteria"


def other_kind(kind: rb.Kind) -> rb.Kind:
    return "exclusion" if kind == "inclusion" else "inclusion"


def shared_prefix_hits(alignment: Alignment, row: Row) -> tuple[int, ...]:
    """The numbers of the other kind's criteria (same patient, same trial) that share the row's first
    ``PREFIX`` characters. The other call's ID is built by ``rb.request_id``, never by string surgery."""
    text = alignment.texts[row.annotation_id]
    if not text:
        return ()
    other = rb.request_id(row.patient_id, row.trial_id, other_kind(row.kind))
    return tuple(
        i for i, item in enumerate(alignment.criteria[other]) if item[:PREFIX] == text[:PREFIX]
    )


def contained_criteria(alignment: Alignment, row: Row) -> tuple[int, ...]:
    """The numbers of the call's other numbered criteria that lie whole inside the row's text."""
    text = alignment.texts[row.annotation_id]
    if not text:
        return ()
    return tuple(
        i
        for i, item in enumerate(alignment.criteria[row.request_id])
        if i != row.number and item and item in text
    )


def row_flags(alignment: Alignment, row: Row, *, shared_prefix: bool = True) -> list[str]:
    """Why code flags an A row, in this order, as many as apply: the full text differs from its numbered
    criterion; the first ``PREFIX`` characters are shared by criteria of the other kind (the rest of A only);
    the text also holds whole numbered criteria of its call (only on a row whose full text differs).
    One function, used by the sample and by the rest of A."""
    flags: list[str] = []
    differing = differs(alignment, row)
    if differing:
        flags.append(FLAG_DIFFERS)
    if shared_prefix:
        hits = shared_prefix_hits(alignment, row)
        if hits:
            kind = other_kind(row.kind)
            flags.append(f"{FLAG_SHARES.format(prefix=PREFIX, kind=kind)} {_nums(hits)}")
    if differing:
        inside = contained_criteria(alignment, row)
        if inside:
            flags.append(f"{FLAG_CONTAINS} {_nums(inside)}")
    return flags


def rest_ids(alignment: Alignment, sample_size: int = SAMPLE_SIZE) -> tuple[int, ...]:
    """§7.3's check of all of A, code first: every A row outside the sample whose full text differs from its
    numbered criterion, or whose first ``PREFIX`` characters a criterion of the other kind shares. Sorted."""
    sampled = set(sample_ids(alignment, sample_size))
    return tuple(
        row.annotation_id
        for row in alignment.rows
        if row.rule == "A"
        and row.annotation_id not in sampled
        and (differs(alignment, row) or shared_prefix_hits(alignment, row))
    )


@dataclass(frozen=True)
class Summary:
    total: int
    by_origin: Mapping[str, int]  # the rule that first placed each row (v1 and F included)
    by_rule: Mapping[str, int]  # the rule each row ends under
    e_criteria: int
    e_judgments: int
    e_by_origin: Mapping[str, int]
    placed: int
    kept: int
    read_rows: int
    pool: int
    sample: tuple[int, ...]
    flagged: int  # sampled rows whose full text differs from their criterion's
    rest: tuple[int, ...]  # the rest of A, flagged by code (§7.3)
    rest_flags: Mapping[
        str, int
    ]  # how many of the rest carry each flag (by the flag's leading words)
    sample_contains: int  # sampled rows flagged `also contains numbered criteria`

    @property
    def answer_lines(self) -> int:
        return self.read_rows + len(self.sample) + len(self.rest)


def _flag_counts(flags: Sequence[str]) -> dict[str, int]:
    """How many times each kind of flag appears (the three kinds, whatever numbers follow)."""
    counts = {FLAG_DIFFERS: 0, "shares": 0, FLAG_CONTAINS: 0}
    for flag in flags:
        if flag == FLAG_DIFFERS:
            counts[FLAG_DIFFERS] += 1
        elif flag.startswith(FLAG_CONTAINS):
            counts[FLAG_CONTAINS] += 1
        else:
            counts["shares"] += 1
    return counts


def summarize(alignment: Alignment, sample_size: int = SAMPLE_SIZE) -> Summary:
    rows = alignment.rows
    e_rows = [row for row in rows if row.rule == "E"]
    sample = sample_ids(alignment, sample_size)
    rest = rest_ids(alignment, sample_size)
    by_id = {row.annotation_id: row for row in rows}
    return Summary(
        total=len(rows),
        by_origin=dict(Counter(row.origin for row in rows)),
        by_rule=dict(Counter(row.rule for row in rows)),
        e_criteria=len({(row.request_id, row.number) for row in e_rows}),
        e_judgments=len(e_rows),
        e_by_origin=dict(Counter(row.origin for row in e_rows)),
        placed=sum(1 for row in rows if row.number is not None),
        kept=sum(1 for row in rows if row.proposal[0] == "match"),
        read_rows=len(read_ids(alignment)),
        pool=sum(1 for row in rows if row.rule == "A"),
        sample=sample,
        flagged=sum(1 for i in sample if differs(alignment, by_id[i])),
        rest=rest,
        rest_flags=_flag_counts([flag for i in rest for flag in row_flags(alignment, by_id[i])]),
        sample_contains=sum(
            1
            for i in sample
            if any(
                flag.startswith(FLAG_CONTAINS)
                for flag in row_flags(alignment, by_id[i], shared_prefix=False)
            )
        ),
    )


def _by_rule_text(counts: Mapping[str, int], rules: Sequence[str]) -> str:
    return ", ".join(f"{rule} {counts.get(rule, 0)}" for rule in rules)


def summary_lines(summary: Summary) -> list[str]:
    """The counts a command prints: no text, no ID of a row."""
    origin = summary.by_origin
    return [
        f"{summary.total:,} judgments; by the rule that first placed each: "
        + _by_rule_text(origin, ("A", "B", "C", "D", "F", "v1")),
        f"rule E: {summary.e_criteria} numbered criteria carry {summary.e_judgments} judgments "
        f"({_by_rule_text(summary.e_by_origin, ('A', 'B', 'C', 'D'))}), every one proposed for exclusion",
        f"placed {summary.placed:,}; kept {summary.kept:,} if he agrees with every proposal",
        f"rows for his read {summary.read_rows} ("
        + _by_rule_text(summary.by_rule, ("E", "F", "B", "C", "D"))
        + ")",
        f"A's pool for the sample {summary.pool}; the sample {len(summary.sample)}, of which "
        f"{summary.flagged} carry the flag `full text differs` and {summary.sample_contains} the flag "
        "`also contains numbered criteria`",
        f"the rest of A, flagged by code: {len(summary.rest)} rows ("
        f"{summary.rest_flags[FLAG_DIFFERS]} full text differs, {summary.rest_flags['shares']} share "
        f"their first {PREFIX} characters with the other kind, {summary.rest_flags[FLAG_CONTAINS]} also "
        "contain numbered criteria)",
        f"answer lines {summary.answer_lines} (his read {summary.read_rows}, the sample "
        f"{len(summary.sample)}, the rest of A {len(summary.rest)})",
    ]


# --- escaping ----------------------------------------------------------------

# Every ASCII punctuation character, which CommonMark lets a backslash precede: the superset of the characters
# that matter here (it adds `&` for entity references and the rest for simplicity), so that the round trip
# below is exact for any string.
_PUNCTUATION = re.compile(r"([!-/:-@\[-`{-~])")
_ESCAPED = re.compile(r"\\([!-/:-@\[-`{-~])")


def escape(text: str) -> str:
    """``text`` with a backslash before each ASCII punctuation character, so Markdown renders exactly it."""
    return _PUNCTUATION.sub(r"\\\1", text)


def unescape(text: str) -> str:
    """The inverse of ``escape``."""
    return _ESCAPED.sub(r"\1", text)


def _one_line(text: str, where: str) -> str:
    """``text`` escaped for a single blockquote line; refuses a text the layout cannot show faithfully."""
    if any(char in text for char in _BREAKING) or text != text.strip():
        raise AlignError(
            f"{where}: the text holds a line break or tab, or leading or trailing whitespace, which "
            "the sheet cannot show faithfully"
        )
    return escape(text)


# --- the sheet ---------------------------------------------------------------


class _Out:
    """The sheet's lines, with at most one blank line in a row and none at the start."""

    def __init__(self) -> None:
        self.lines: list[str] = []

    def line(self, text: str = "") -> None:
        if text == "" and (not self.lines or self.lines[-1] == ""):
            return
        self.lines.append(text)

    def text(self) -> str:
        while self.lines and self.lines[-1] == "":
            self.lines.pop()
        return "\n".join(self.lines) + "\n"


def _quote(text: str, where: str) -> str:
    return f"> {_one_line(text, where)}"


def _proposal_text(row: Row) -> str:
    if row.proposal[0] == "exclude":
        return "exclude"
    suffix = f" (part of criterion {row.proposal[1]})" if row.origin == "B" else ""
    return f"match {row.proposal[1]}{suffix}"


def _answer(out: _Out, annotation_id: int) -> None:
    out.line()
    out.line(f"answer {annotation_id}:")
    out.line()


def _row_block(out: _Out, alignment: Alignment, row: Row, level: str) -> None:
    out.line()
    out.line(f"{level} Annotation {row.annotation_id}")
    out.line()
    out.line(f"- patient `{row.patient_id}`, trial `{row.trial_id}`, {row.kind}")
    first = f" (first placed by rule {row.first_rule})" if row.first_rule else ""
    out.line(f"- rule {row.rule}{first}; proposal: {_proposal_text(row)}")
    out.line(f"- reason: {row.reason}")
    out.line()
    out.line("The criterion text:")
    out.line()
    out.line(_quote(_required(alignment, row), f"annotation {row.annotation_id}"))
    _answer(out, row.annotation_id)


def _required(alignment: Alignment, row: Row) -> str:
    text = alignment.texts[row.annotation_id]
    if text is None:
        raise AlignError(f"annotation {row.annotation_id}: no text to show")
    return text


def _numbered_list(
    out: _Out, request_id: str, items: Sequence[str], proposed: Sequence[int]
) -> None:
    """The call's numbered criteria as one blockquote, each marked ``**[proposed]**`` if a row proposes it."""
    if not items:
        out.line("(this call has no numbered criteria)")
        return
    for number, item in enumerate(items):
        if number:
            out.line(">")
        mark = " **[proposed]**" if number in proposed else ""
        out.line(f"> {number}{mark}: {_one_line(item, f'{request_id}, criterion {number}')}")


def render_sheet(alignment: Alignment, sample_size: int = SAMPLE_SIZE) -> str:
    """The whole sheet, from the alignment alone: the same inputs always give the same bytes."""
    summary = summarize(alignment, sample_size)
    by_rule: dict[str, list[Row]] = defaultdict(list)
    for row in alignment.rows:
        by_rule[row.rule].append(row)
    by_id = {row.annotation_id: row for row in alignment.rows}
    out = _Out()

    out.line("# Alignment review, Phase 2")
    out.line()
    out.line(
        "This is the label-blind alignment review (Phase 2 IMPLEMENTATION doc §7). It was decided before any "
        "label was seen: no label, no note and no answer of NIH's or GPT-4's is in this file."
    )
    out.line()
    out.line(
        "The model answers by number, one answer for each numbered criterion of a trial's inclusion or "
        "exclusion text, counted from 0 as the prompt shows them. Each judgment in NIH's label file names its "
        "criterion by its words. Code matched each judgment to a numbered criterion by rules written before "
        "this review (§7.1). This sheet is where you check the matches the rules could not make plainly, and "
        "a sample of the ones they could."
    )
    out.line()
    out.line("Counts, by the rule that first placed each judgment:")
    out.line()
    origin = summary.by_origin
    out.line(
        f"- A {origin.get('A', 0)}, B {origin.get('B', 0)}, C {origin.get('C', 0)}, D {origin.get('D', 0)}: "
        f"placed on a numbered criterion, {summary.placed} in all"
    )
    out.line(f"- F {origin.get('F', 0)}: not placed, proposed for exclusion with a reason")
    out.line(f"- v1 {origin.get('v1', 0)}: already excluded by exclusions-v1, no answer needed")
    out.line(
        f"- E: {summary.e_criteria} numbered criteria would carry {summary.e_judgments} judgments between "
        f"them ({_by_rule_text(summary.e_by_origin, ('A', 'B', 'C', 'D'))}); every one is proposed for "
        "exclusion"
    )
    out.line(f"- kept, if you agree with every proposal: {summary.kept}")
    out.line()
    out.line(
        f"Rows for your read: {summary.read_rows} ("
        f"{_by_rule_text(summary.by_rule, ('E', 'F', 'B', 'C', 'D'))}, as they stand after E). The sample "
        f"of A: {len(summary.sample)} drawn from a pool of {summary.pool}; "
        f"{summary.flagged} of them carry the flag `{FLAG_DIFFERS}` and {summary.sample_contains} the "
        f"flag `{FLAG_CONTAINS}`. The rest of A, flagged by code (§7.3): {len(summary.rest)} rows, "
        f"{summary.rest_flags[FLAG_DIFFERS]} with the flag `{FLAG_DIFFERS}`, "
        f"{summary.rest_flags['shares']} with a first-{PREFIX}-characters match to a criterion of the "
        f"other kind, and {summary.rest_flags[FLAG_CONTAINS]} with the flag `{FLAG_CONTAINS}`. "
        f"Answer lines in all: {summary.answer_lines}."
    )
    out.line()
    out.line("Inputs, by SHA-256:")
    out.line()
    for name, digest in alignment.provenance:
        out.line(f"- {name} `{digest}`")
    out.line()
    out.line("## How to answer")
    out.line()
    out.line(
        "Every row for your read, every sampled row and every row of the rest of A has one line "
        "`answer 1234:` (with its own annotation ID) on a line of its own, with nothing after the colon. "
        "Write your answer after the colon, in one of three forms:"
    )
    out.line()
    out.line("- `answer 1234: agree` : the proposal stands (for a sampled row: the match is right)")
    out.line("- `answer 1234: match 7: your reason` : it belongs on numbered criterion 7")
    out.line(
        "- `answer 1234: exclude: your reason` : it matches no numbered criterion, or is not to be scored"
    )
    out.line()
    out.line(
        "A reason is one line, in your own words. Nothing else in this file is yours to edit: "
        "`make align-status` reads the file back and refuses it if any other line has changed. Every text "
        "below is escaped so that it renders as exactly its own characters, so read the sheet rendered "
        "(VS Code's preview, or GitHub). §7.3 checks all of A if any sampled row is wrong; this sheet "
        "already carries that check, in the section after the sample, so that one read covers both. "
        "A `match` that puts a judgment on a numbered criterion another judgment is already matched to is "
        "refused by `make align-status`, so exclude both, or match one elsewhere."
    )

    # E: one subsection per overloaded criterion.
    e_rows = by_rule.get("E", [])
    out.line()
    out.line(
        f"## E: criteria that would carry two or more judgments ({summary.e_criteria} criteria, "
        f"{summary.e_judgments} judgments)"
    )
    out.line()
    out.line(
        "One answer cannot be scored as two judgments that may carry different labels, and whether they do "
        "could only be seen by reading the labels, which this review does not do. So every judgment on such "
        "a criterion is proposed for exclusion."
    )
    groups: dict[tuple[str, int], list[Row]] = defaultdict(list)
    for row in e_rows:
        if row.number is None:
            raise AlignError(f"annotation {row.annotation_id}: an E row with no criterion number")
        groups[(row.request_id, row.number)].append(row)
    for (rid, number), members in sorted(groups.items()):
        out.line()
        out.line(f"### `{rid}`, numbered criterion {number}")
        out.line()
        out.line(f"Numbered criterion {number}, as the model sees it:")
        out.line()
        out.line(_quote(alignment.criteria[rid][number], f"{rid}, criterion {number}"))
        out.line()
        out.line("The judgments on it:")
        for row in members:
            _row_block(out, alignment, row, "####")

    # F, B, C, D: grouped by call, the call's numbered criteria once.
    sections: dict[str, tuple[str, str]] = {
        "F": (
            "F: not placed",
            "None of the rules placed these. Each is proposed for exclusion with its reason, unless you find "
            "its match by eye: then answer `match <n>` with your reason.",
        ),
        "B": (
            "B: inside exactly one numbered criterion",
            "Each is proposed as matched to that criterion, marked as part of it: the physicians judged part "
            "of a rule the model sees whole.",
        ),
        "C": (
            "C: identical duplicates",
            "Two or more numbered criteria are identical, so the match is the lowest-numbered one; "
            "judgments on one set take them in annotation-ID order.",
        ),
        "D": (
            "D: the full text picks one",
            "Two or more numbered criteria start alike; exactly one equals the judgment's full text.",
        ),
    }
    for rule in ("F", "B", "C", "D"):
        title, blurb = sections[rule]
        rows = by_rule.get(rule, [])
        out.line()
        out.line(f"## {title} ({len(rows)} rows)")
        out.line()
        out.line(blurb)
        calls: dict[str, list[Row]] = defaultdict(list)
        for row in rows:
            calls[row.request_id].append(row)
        for rid, members in sorted(calls.items()):
            out.line()
            out.line(f"### `{rid}`")
            out.line()
            items = alignment.criteria[rid]
            out.line(
                f"The trial's {members[0].kind} criteria, numbered as the model sees them "
                f"({len(items)}):"
            )
            out.line()
            proposed = [row.proposal[1] for row in members if row.proposal[0] == "match"]
            _numbered_list(out, rid, items, proposed)
            for row in members:
                _row_block(out, alignment, row, "####")

    # The sample of A.
    out.line()
    out.line(f"## The sample of A ({len(summary.sample)} of {summary.pool})")
    out.line()
    out.line(
        f"Rule A matched each of these to the one numbered criterion whose first {PREFIX} characters equal "
        f"its own. They were drawn with `random.Random({SAMPLE_SEED})` from the {summary.pool} A judgments "
        "that are scored (the ones E took are not in the pool), and are listed by annotation ID. A row "
        f"flagged `{FLAG_DIFFERS}` has a numbered criterion that is not, in full, its own text; one "
        f"flagged `{FLAG_CONTAINS}` has other whole numbered criteria of its call inside its text."
    )
    for annotation_id in summary.sample:
        row = by_id[annotation_id]
        if row.number is None:
            raise AlignError(f"annotation {annotation_id}: an A row with no criterion number")
        out.line()
        out.line(f"### Annotation {annotation_id}")
        out.line()
        flag = "".join(f"; flag: {text}" for text in row_flags(alignment, row, shared_prefix=False))
        out.line(f"- call `{row.request_id}`, matched to numbered criterion {row.number}{flag}")
        out.line()
        out.line("The criterion text:")
        out.line()
        out.line(_quote(_required(alignment, row), f"annotation {annotation_id}"))
        out.line()
        out.line(f"Numbered criterion {row.number}:")
        out.line()
        out.line(
            _quote(
                alignment.criteria[row.request_id][row.number], f"{row.request_id}, {row.number}"
            )
        )
        _answer(out, annotation_id)

    # The rest of A, flagged by code (§7.3), grouped by call like F and B.
    out.line()
    out.line(f"## The rest of A, flagged by code ({len(summary.rest)} rows)")
    out.line()
    out.line(
        "§7.3 checks all of A, code first. These are every A row outside the sample whose full text "
        f"differs from its numbered criterion, or whose first {PREFIX} characters a criterion of the other "
        "kind shares. Each is proposed as matched, as rule A placed it: `agree` keeps the match, or answer "
        "`match <n>` or `exclude` with a reason. The call's numbered criteria are listed in full because a "
        "row that holds other criteria is judged against all of them."
    )
    rest_calls: dict[str, list[Row]] = defaultdict(list)
    for annotation_id in summary.rest:
        rest_calls[by_id[annotation_id].request_id].append(by_id[annotation_id])
    for rid, members in sorted(rest_calls.items()):
        out.line()
        out.line(f"### `{rid}`")
        out.line()
        items = alignment.criteria[rid]
        out.line(
            f"The trial's {members[0].kind} criteria, numbered as the model sees them ({len(items)}):"
        )
        out.line()
        _numbered_list(out, rid, items, [m.number for m in members if m.number is not None])
        for row in members:
            out.line()
            out.line(f"#### Annotation {row.annotation_id}")
            out.line()
            out.line(f"- patient `{row.patient_id}`, trial `{row.trial_id}`, {row.kind}")
            out.line(f"- rule {row.rule}; proposal: {_proposal_text(row)}")
            out.line(f"- flags: {'; '.join(row_flags(alignment, row))}")
            out.line()
            out.line("The criterion text:")
            out.line()
            out.line(_quote(_required(alignment, row), f"annotation {row.annotation_id}"))
            _answer(out, row.annotation_id)

    out.line()
    out.line("## Already excluded by exclusions-v1 (no answer needed)")
    out.line()
    for row in by_rule.get("v1", []):
        out.line(f"- {row.annotation_id}")

    text = out.text()
    bad = [n for n, line in enumerate(text.split("\n")[:-1], 1) if line != line.rstrip()]
    if bad:
        raise AlignError(f"the sheet would have trailing whitespace on lines {bad[:5]}")
    return text


# --- writing it, once --------------------------------------------------------


def write_sheet(
    alignment: Alignment, path: Path = SHEET_PATH, sample_size: int = SAMPLE_SIZE
) -> bytes:
    """Write the sheet once. Refuses, before writing anything, if the file exists: he fills it in."""
    if path.exists():
        raise SheetExists(f"{path} exists: the sheet is write-once, because he fills it in")
    body = render_sheet(alignment, sample_size).encode("utf-8")
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        # "x" fails if the file exists, so a second writer cannot overwrite his answers.
        with path.open("xb") as handle:
            handle.write(body)
    except FileExistsError as error:
        raise SheetExists(f"{path} exists: the sheet is write-once") from error
    return body


def file_summary(body: bytes, path: Path) -> str:
    return f"{path}: {len(body):,} bytes, sha256 {hashlib.sha256(body).hexdigest()}"


# --- reading it back ---------------------------------------------------------

ANSWER_LINE = re.compile(r"answer ([0-9]+):(.*)")
_MATCH = re.compile(r"match (0|[1-9][0-9]*): (.+)")
_EXCLUDE = re.compile(r"exclude: (.+)")


@dataclass(frozen=True)
class Answer:
    """One answer line, parsed. ``reason`` is his own words: no command prints it."""

    kind: Literal["blank", "agree", "match", "exclude"]
    number: int | None = None
    reason: str | None = None


def _blank(line: str) -> str:
    found = ANSWER_LINE.fullmatch(line)
    return f"answer {found.group(1)}:" if found else line


def _parse(rest: str, annotation_id: int, line_number: int, calls: int) -> Answer:
    """One answer's text after the colon. ``calls`` is the criterion count of the row's call."""
    where = f"annotation {annotation_id}, line {line_number}"
    answer = rest.strip()
    if not answer:
        return Answer("blank")
    if answer == "agree":
        return Answer("agree")
    matched = _MATCH.fullmatch(answer)
    if matched:
        number = int(matched.group(1))
        if number >= calls:
            raise AnswerError(
                f"{where}: `match {number}` is outside this call's {calls} numbered criteria"
            )
        return Answer("match", number, matched.group(2).strip())
    excluded = _EXCLUDE.fullmatch(answer)
    if excluded:
        return Answer("exclude", None, excluded.group(1).strip())
    raise AnswerError(
        f"{where}: the answer is not `agree`, `match <n>: <reason>` or `exclude: <reason>` "
        "(a reason is required)"
    )


def read_sheet(
    text: str, alignment: Alignment, sample_size: int = SAMPLE_SIZE
) -> dict[int, Answer]:
    """Refuse unless ``text`` equals the regenerated sheet outside its answer lines; then parse them."""
    expected = render_sheet(alignment, sample_size)
    valid = (
        set(read_ids(alignment))
        | set(sample_ids(alignment, sample_size))
        | set(rest_ids(alignment, sample_size))
    )
    lines = text.split("\n")

    seen: dict[int, tuple[int, str]] = {}
    for number, line in enumerate(lines, 1):
        found = ANSWER_LINE.fullmatch(line)
        if not found:
            continue
        annotation_id = int(found.group(1))
        if annotation_id not in valid:
            raise AnswerError(f"line {number}: annotation {annotation_id} is not in the sheet")
        if annotation_id in seen:
            raise AnswerError(
                f"lines {seen[annotation_id][0]} and {number} both answer annotation {annotation_id}"
            )
        seen[annotation_id] = (number, found.group(2))

    got = [_blank(line) for line in lines]
    want = [_blank(line) for line in expected.split("\n")]
    for index in range(max(len(got), len(want))):
        if index >= len(got) or index >= len(want) or got[index] != want[index]:
            raise SheetChanged(
                f"the sheet differs from its regeneration outside an answer line, first at line {index + 1}"
            )

    by_id = {row.annotation_id: row for row in alignment.rows}
    answers: dict[int, Answer] = {}
    for annotation_id, (number, rest) in seen.items():
        calls = len(alignment.criteria[by_id[annotation_id].request_id])
        answers[annotation_id] = _parse(rest, annotation_id, number, calls)
    return answers


def read_sheet_file(
    alignment: Alignment, path: Path = SHEET_PATH, sample_size: int = SAMPLE_SIZE
) -> dict[int, Answer]:
    try:
        text = path.read_bytes().decode("utf-8")
    except FileNotFoundError as error:
        raise SheetMissing(f"{path} does not exist: `make align-sheet` writes it once") from error
    except (OSError, UnicodeDecodeError) as error:
        raise SheetChanged(
            f"{path} cannot be read as UTF-8 text ({type(error).__name__})"
        ) from error
    return read_sheet(text, alignment, sample_size)


@dataclass(frozen=True)
class Status:
    lines: int
    blank: int
    agree: int
    match: int
    exclude: int


def status(answers: Mapping[int, Answer], ids: Sequence[int]) -> Status:
    chosen = [answers[i] for i in ids]
    kinds = Counter(answer.kind for answer in chosen)
    return Status(len(chosen), kinds["blank"], kinds["agree"], kinds["match"], kinds["exclude"])


def projected(alignment: Alignment, answers: Mapping[int, Answer]) -> dict[int, Proposal]:
    """Every row's proposal except v1's, replaced by his answer where he gave ``match <n>`` or ``exclude``.
    ``agree`` and a blank keep the proposal (an E row answered ``agree`` stays excluded)."""
    result: dict[int, Proposal] = {}
    for row in alignment.rows:
        if row.rule == "v1":
            continue
        answer = answers.get(row.annotation_id)
        if answer is not None and answer.kind == "match" and answer.number is not None:
            result[row.annotation_id] = ("match", answer.number)
        elif answer is not None and answer.kind == "exclude":
            result[row.annotation_id] = ("exclude",)
        else:
            result[row.annotation_id] = row.proposal
    return result


def collisions(
    alignment: Alignment, answers: Mapping[int, Answer]
) -> list[tuple[str, int, tuple[int, ...]]]:
    """Every (request ID, criterion number) that two or more rows' projected ``match`` lands on, with the
    annotation IDs, sorted: §7.6's "no two map lines share a request ID and criterion number", checked
    while he reads."""
    request = {row.annotation_id: row.request_id for row in alignment.rows}
    landed: dict[tuple[str, int], list[int]] = defaultdict(list)
    for annotation_id, proposal in projected(alignment, answers).items():
        if proposal[0] == "match":
            landed[(request[annotation_id], proposal[1])].append(annotation_id)
    return sorted(
        (rid, number, tuple(sorted(ids))) for (rid, number), ids in landed.items() if len(ids) >= 2
    )


def status_lines(
    answers: Mapping[int, Answer], alignment: Alignment, sample_size: int = SAMPLE_SIZE
) -> list[str]:
    """The counts ``align-status`` prints: his read, the sample and the rest of A apart, the §7.3 trigger,
    what is kept on the answers so far, and the collisions. Never a reason, never a text."""
    reading = status(answers, read_ids(alignment))
    sampled = status(answers, sample_ids(alignment, sample_size))
    rest = status(answers, rest_ids(alignment, sample_size))
    other = sampled.match + sampled.exclude
    lines = []
    for name, part in (("his read", reading), ("the sample", sampled), ("the rest of A", rest)):
        lines.append(
            f"{name}: {part.lines} answer lines; {part.blank} blank, {part.agree} agree, "
            f"{part.match} match, {part.exclude} exclude"
        )
    lines.append(
        "a sampled row answered other than agree: "
        + (f"YES ({other}): all of A is checked (§7.3)" if other else "no")
    )
    kept = sum(1 for proposal in projected(alignment, answers).values() if proposal[0] == "match")
    lines.append(f"kept on the answers so far (a blank row at its proposal): {kept:,}")
    found = collisions(alignment, answers)
    if not found:
        lines.append("collisions: none")
    else:
        lines.append(f"collisions: {len(found)}")
        lines.extend(
            f"  {rid} criterion {number}: {', '.join(str(i) for i in ids)}"
            for rid, number, ids in found
        )
    return lines


# --- the map and the second exclusion list -----------------------------------

MAP_PATH = applier.ALIGNMENT_V1
EXCLUSIONS_V2 = exclusions_reader.EXCLUSIONS_V2

# 883's text is null in the label file, not empty (step 1 found it, §14a, and said v2 would say so); 886's
# reason stands. Keyed by annotation ID, applied to v1's entries as the parsed list gives them.
V1_REASON_CORRECTIONS: Mapping[int, str] = {
    883: "the criterion text is missing (null in the label file): not a rule a model can judge"
}

SOURCE_E = "Phase 2 IMPLEMENTATION doc §7.1, rule E (D1); the review sheet, 2026-12-09"
SOURCE_F = "Phase 2 IMPLEMENTATION doc §7.1, rule F; the review sheet, 2026-12-09"
SOURCE_REVIEW = (
    "the review sheet, 2026-12-09: filled by Claude (Opus 5.5) label-blind, decided by him "
    "(Phase 2 IMPLEMENTATION doc §14a, step 3b)"
)

Origin = Literal["v1", "E", "F", "review"]
ORIGINS: tuple[Origin, ...] = ("v1", "E", "F", "review")
MAP_RULES: tuple[str, ...] = ("A", "B", "C", "D", "review")


@dataclass(frozen=True)
class V2Entry:
    """One entry of the second exclusion list, and where it came from (for the counts)."""

    entry: Exclusion
    origin: Origin


@dataclass(frozen=True)
class MapFiles:
    """The two files as the sheet and the rules make them: the records, the entries and the bytes."""

    records: tuple[dict[str, Any], ...]
    entries: tuple[V2Entry, ...]
    map_body: bytes
    exclusions_body: bytes


def _ids_text(ids: Sequence[int], shown: int = 5) -> str:
    more = f" and {len(ids) - shown} more" if len(ids) > shown else ""
    return ", ".join(str(i) for i in ids[:shown]) + more


def _record(row: Row, number: int, answer: Answer | None) -> dict[str, Any]:
    """One map line for a row projected to ``match number``. His own ``match <n>`` is rule ``review``."""
    if answer is not None and answer.kind == "match":
        rule, note = "review", answer.reason
        if not note:
            raise AlignError(f"annotation {row.annotation_id}: a `match` answer without a reason")
    elif row.rule in PLACING_RULES:
        rule = row.rule
        if rule == "A":
            note = None
        elif rule == "B":
            note = f"part of criterion {number}"
        else:
            note = row.reason
    else:
        raise AlignError(
            f"annotation {row.annotation_id}: projected to a match, but rule {row.rule} placed no "
            "criterion and there is no `match` answer"
        )
    return {
        "annotation_id": row.annotation_id,
        "patient_id": row.patient_id,
        "trial_id": row.trial_id,
        "kind": row.kind,
        "request_id": row.request_id,
        "criterion_number": number,
        "rule": rule,
        "note": note,
    }


def _exclusion(
    row: Row, answer: Answer | None, carried: Mapping[tuple[str, int], Sequence[int]]
) -> V2Entry:
    """The entry for a row projected to ``exclude``: his own reason, or rule E's or rule F's."""
    origin: Origin
    if answer is not None and answer.kind == "exclude":
        reason, source, origin = answer.reason, SOURCE_REVIEW, "review"
        if not reason:
            raise AlignError(
                f"annotation {row.annotation_id}: an `exclude` answer without a reason"
            )
    elif row.rule == "E" and row.number is not None:
        ids = carried[(row.request_id, row.number)]
        reason = (
            f"rule E: numbered criterion {row.number} of {row.request_id} would carry {len(ids)} "
            f"judgments ({_nums(ids)}); one answer cannot be scored as several"
        )
        source, origin = SOURCE_E, "E"
    elif row.rule == "F":
        reason, source, origin = f"rule F: {row.reason}", SOURCE_F, "F"
    else:
        raise AlignError(
            f"annotation {row.annotation_id}: projected to an exclusion, but rule {row.rule} proposed "
            "a match and there is no `exclude` answer"
        )
    exclusion = Exclusion(row.annotation_id, row.patient_id, row.trial_id, reason, source)
    return V2Entry(exclusion, origin)


def build_files(alignment: Alignment, answers: Mapping[int, Answer], v1: ExclusionList) -> MapFiles:
    """Both files' bytes, in memory. Refuses, before anything is written, a blank answer line, a collision,
    a v1 that is not the alignment's v1 rows, a row projected to neither a match nor an exclusion, and any
    byte string that does not read back to exactly the entries intended. Names IDs, never text."""
    blank = sorted(i for i, answer in answers.items() if answer.kind == "blank")
    if blank:
        raise AlignError(
            f"{len(blank)} answer lines are blank, first annotations {_ids_text(blank)}"
        )
    found = collisions(alignment, answers)
    if found:
        raise AlignError(
            f"{len(found)} criteria would carry two judgments, first {found[0][0]} criterion "
            f"{found[0][1]}: {_ids_text(found[0][2])}"
        )
    v1_rows = sorted(row.annotation_id for row in alignment.rows if row.rule == "v1")
    if sorted(entry.annotation_id for entry in v1.entries) != v1_rows:
        raise AlignError("exclusions-v1 does not name exactly the rows the alignment holds as v1")

    carried: dict[tuple[str, int], list[int]] = defaultdict(list)
    for row in alignment.rows:
        if row.rule == "E" and row.number is not None:
            carried[(row.request_id, row.number)].append(row.annotation_id)

    projection = projected(alignment, answers)
    records: list[dict[str, Any]] = []
    entries: list[V2Entry] = [
        V2Entry(
            replace(entry, reason=V1_REASON_CORRECTIONS.get(entry.annotation_id, entry.reason)),
            "v1",
        )
        for entry in v1.entries
    ]
    for row in sorted(alignment.rows, key=lambda item: item.annotation_id):
        if row.rule == "v1":
            continue
        proposal = projection[row.annotation_id]
        answer = answers.get(row.annotation_id)
        if proposal[0] == "match":
            records.append(_record(row, proposal[1], answer))
        elif proposal[0] == "exclude":
            entries.append(_exclusion(row, answer, carried))
        else:
            raise AlignError(
                f"annotation {row.annotation_id}: projected to neither match nor exclude"
            )

    map_body = b"".join(canonical_bytes(record) + b"\n" for record in records)
    exclusions_body = exclusions_text(entries).encode("utf-8")
    check_round_trips(records, entries, map_body, exclusions_body)
    return MapFiles(tuple(records), tuple(entries), map_body, exclusions_body)


# --- the second exclusion list as TOML ---------------------------------------


def toml_string(text: str, where: str) -> str:
    """``text`` as a TOML basic string: a backslash, a double quote and every control character escaped, and
    nothing else. Refuses what this small escaper cannot show: an empty string or a lone surrogate."""
    if not text:
        raise AlignError(f"{where}: an empty string")
    out: list[str] = []
    for char in text:
        if char == "\\":
            out.append("\\\\")
        elif char == '"':
            out.append('\\"')
        elif unicodedata.category(char) == "Cc":
            out.append(f"\\u{ord(char):04X}")
        elif unicodedata.category(char) == "Cs":
            raise AlignError(f"{where}: a lone surrogate, which no TOML string can hold")
        else:
            out.append(char)
    return '"' + "".join(out) + '"'


def exclusions_header() -> str:
    return (
        "# The exclusion list, second version (Phase 2 IMPLEMENTATION doc §7.4; Phase 2 step 3c).\n"
        "# Judgments that are not rules a model can judge, or that no one numbered criterion stands for, left out\n"
        "# of every arm's score and of GPT-4's re-score: v1's two rows, then the alignment review's (rule E, rule\n"
        "# F, and every answer that excluded a row).\n"
        "# Never edited in place: a change is exclusions-v3.toml. Its SHA-256 goes into every results file.\n"
        f"# Written by `make align-map` from {SHEET_PATH.as_posix()}, and proved by `make align-check`.\n"
        "# Each row's patient and trial are checked against the label file's own ID columns when the list is applied.\n"
    )


def exclusions_text(entries: Sequence[V2Entry]) -> str:
    blocks = [exclusions_header(), "version = 2\n"]
    for item in entries:
        entry = item.entry
        where = f"annotation {entry.annotation_id}"
        blocks.append(
            "[[exclude]]\n"
            f"annotation_id = {entry.annotation_id}\n"
            f"patient_id = {toml_string(entry.patient_id, where)}\n"
            f"trial_id = {toml_string(entry.trial_id, where)}\n"
            f"reason = {toml_string(entry.reason, where + ', reason')}\n"
            f"source = {toml_string(entry.source, where + ', source')}\n"
        )
    return "\n".join(blocks)


def check_round_trips(
    records: Sequence[dict[str, Any]],
    entries: Sequence[V2Entry],
    map_body: bytes,
    exclusions_body: bytes,
) -> None:
    """Both byte strings read back, through the readers that will apply them, to exactly what was intended."""
    try:
        parsed_map = applier.parse_map(map_body)
    except applier.MapError as error:
        raise AlignError(f"the map this would write does not read back: {error}") from error
    if parsed_map.lines != tuple(applier.MapLine(**record) for record in records):
        raise AlignError("the map this would write does not read back to the lines intended")
    try:
        parsed = exclusions_reader.parse_exclusions(exclusions_body)
    except ExclusionError as error:
        raise AlignError(
            f"the exclusion list this would write does not read back: {error}"
        ) from error
    if parsed.version != 2 or parsed.entries != tuple(item.entry for item in entries):
        raise AlignError(
            "the exclusion list this would write does not read back to the entries intended"
        )


# --- writing them once, checking them, and the counts ------------------------


def write_map_files(
    files: MapFiles, map_path: Path = MAP_PATH, exclusions_path: Path = EXCLUSIONS_V2
) -> None:
    """Write both files once. Refuses, before writing anything, if either exists."""
    targets = (map_path, exclusions_path)
    existing = [path.name for path in targets if path.exists()]
    if existing:
        raise MapExists(f"{existing} exist: the map and the second exclusion list are write-once")
    for path, body in zip(targets, (files.map_body, files.exclusions_body), strict=True):
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            # "x" fails if the file exists, so nothing is ever replaced.
            with path.open("xb") as handle:
                handle.write(body)
        except FileExistsError as error:
            raise MapExists(f"{path.name} exists: it is write-once") from error


def check_map_files(
    files: MapFiles, map_path: Path = MAP_PATH, exclusions_path: Path = EXCLUSIONS_V2
) -> None:
    """The committed files equal the rebuild byte for byte. A missing file is ``MapMissing`` (checked first);
    a difference is ``MapDiffers``, naming the file and the first differing line number, never the line."""
    pairs = ((map_path, files.map_body), (exclusions_path, files.exclusions_body))
    committed: list[bytes] = []
    for path, _ in pairs:
        try:
            committed.append(path.read_bytes())
        except OSError as error:
            raise MapMissing(f"{path} cannot be read ({type(error).__name__})") from error
    for (path, rebuilt), body in zip(pairs, committed, strict=True):
        if body != rebuilt:
            raise MapDiffers(
                f"{path}: differs from what the sheet and the rules make now, first at line "
                f"{build._first_difference(body, rebuilt)}"
            )


def map_summary_lines(files: MapFiles, alignment: Alignment) -> list[str]:
    """The counts ``align-map`` and ``align-check`` print: no text, no reason, no note."""
    by_rule = Counter(str(record["rule"]) for record in files.records)
    by_kind = Counter(str(record["kind"]) for record in files.records)
    by_origin = Counter(str(item.origin) for item in files.entries)
    used = len({record["request_id"] for record in files.records})
    return [
        f"{len(files.records):,} map lines, by rule: {_by_rule_text(by_rule, MAP_RULES)}",
        f"by kind: {_by_rule_text(by_kind, rb.KINDS)}; on {used} of {len(alignment.criteria)} calls",
        f"{len(files.entries)} exclusion entries, by source: {_by_rule_text(by_origin, ORIGINS)}",
    ]
