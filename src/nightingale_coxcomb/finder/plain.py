"""The requests behind a trial's plain words, and the checks on their replies (§9.2, §9.3, §13.6).

**The writer** (``plain-v1``) is asked about one list at a time, at most 25 lines a call. **The reader**
(``read-v1``) is given a whole trial with the plain words that passed the checks here, and is not told who
wrote them. **The second reader** (``gaps-v1``, added 2026-12-28, when the first rehearsal showed that the
first does not see what is left out) is asked only what is missing, and must take each rule apart before it
answers; ``missing`` looks for the same in code. None of them is given a story or anything about a child:
there is no slot for one.

**The prompt text is not here.** Each prompt is a folder under ``demo/finder/prompts/``, never edited in
place. A slot's value is put in as it is and never read again, because a trial's rule may hold braces.

A line whose words fail a check is not shown and is not asked about again. A line the reader finds seriously
at fault is not shown either, and no one argues with it. A trial that was not read shows no plain words.

Standard library only.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from nightingale_coxcomb.demo import reading, splitter
from nightingale_coxcomb.demo.explanations import never_words, numbers
from nightingale_coxcomb.demo.hard_rules import own_titles
from nightingale_coxcomb.demo.judgments import whole_reply
from nightingale_coxcomb.demo.requests import Call, Prompt, check_partition, pack
from nightingale_coxcomb.demo.roles import evened
from nightingale_coxcomb.finder import FinderError

WRITE = "write"
GAPS = "gaps"
READ = "read"
STAGES = (WRITE, GAPS, READ)
READERS = (GAPS, READ)
EFFORTS = ("low", "medium", "high")
MAX_WORDS = 60  # over what a line's two parts say together

LISTS = (splitter.INCLUSION, splitter.EXCLUSION)
_SHORT = {splitter.INCLUSION: "inc", splitter.EXCLUSION: "exc"}
_PURPOSE = {
    splitter.INCLUSION: "Inclusion: what the trial asks for.",
    splitter.EXCLUSION: "Exclusion: whom the trial can't include.",
}

RULE = "rule"
KINDS = (RULE, "introduction", "note", "none", "against_list", "unclear")
FAULTS = (
    *("backwards", "wider", "narrower", "wait", "number", "exception", "person", "together"),
    *("word", "added", "tone", "question", "list"),
)
ALWAYS_SERIOUS = frozenset(("backwards", "number", "list"))  # whatever the reader calls them

SLOTS = {
    WRITE: ("title", "conditions", "list", "purpose", "outline", "positions"),
    GAPS: ("title", "list", "purpose", "outline", "positions"),
    READ: ("title", "inclusion", "exclusion"),
}
_PREFIX = {WRITE: "plain", GAPS: "gaps", READ: "read"}
_FILES = ("system.txt", "user.txt")
_SLOT = re.compile(r"\{([A-Za-z_][A-Za-z0-9_]*)\}")
_VERSION = re.compile(r"(plain|gaps|read)-v[1-9][0-9]{0,2}")

_TOKEN = re.compile(r"[^\W_]+")
# The trial's own list mark: "4.", "b)", "(iii)". A model often leaves it out of a copy.
_OWN_MARK = re.compile(r"^\(?(?:[0-9]{1,3}|[A-Za-z]|[ivxIVX]{1,5})[.)]\s+(?=\S)")
_NUMBER_WORDS = {
    word: str(number)
    for number, word in enumerate(
        (
            *("one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"),
            *("eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen"),
            *("eighteen", "nineteen", "twenty"),
        ),
        start=1,
    )
} | {"thirty": "30", "sixty": "60", "ninety": "90"}
_ORDINALS = {"first": "1", "second": "2", "third": "3", "thirds": "3", "fourth": "4", "half": "2"}
# A number that stands by itself in a rule: not a part of a code ("CD19", "1271.75", "177Lu", "P9404").
_FREE_NUMBER = re.compile(r"(?<![A-Za-z0-9.,/^-])\d[\d,]*(?:\.\d+)?(?![A-Za-z0-9]*\d|[A-Z]|\.\d)")
_GROUP_NOUN = r"(?:[Ss]trat(?:um|a|ums)|STRAT(?:UM|A)|[Cc]ohorts?|COHORTS?|[Pp]hases?|[Aa]rms?|[Gg]roups?|[Pp]arts?)"
_GROUP_NAME = r"(?:[A-F]?[0-9]+[A-Da-d]?|[IVX]+|[A-F])"
_GROUP = re.compile(rf"\b{_GROUP_NOUN}\s+({_GROUP_NAME})\b")
_GROUP_STARTS_WITHIN = 40  # characters: a rule that is for a group says so first
# What a rule says in passing: a group's or a step's own number, a list mark inside the line, a version, a
# section, a formula.
_IN_PASSING = re.compile(
    rf"\b{_GROUP_NOUN}\s+{_GROUP_NAME}\b(?:(?:,|\s+and|\s+&|,\s+and)\s+{_GROUP_NAME}\b)*"
    r"|\b(?:step|day|dose level|version|section|appendix|protocol|criterion|table|v)\s*\.?\s*\d[\d.]*"
    r"|\d+(?:st|nd|rd|th)\s+edition"
    r"|\b(?:19[89]\d|20[0-3][1-9]|20[123]0)\b(?!\s*(?:/|mm|mg|mL|cells|x\b))|\bat least (?:1|one) of\b"
    r"|(?:^|(?<=\s))\(?\d{1,2}[.)](?=\s+[A-Za-z])"
    r"|\[[^\]]*\].*$|\b(?:equation|formula) is:.*$",
    re.IGNORECASE,
)
# The same time twice, "4 weeks (28 days)": either one is enough.
_TIME = r"(\d+(?:\.\d+)?)\s*(?:hours?|days?|weeks?|months?|years?)"
_TWICE = re.compile(rf"{_TIME}\s*\(\s*[≥>=~]*\s*{_TIME}\s*\)", re.IGNORECASE)
# The checks on the writer's words, by generation. What a run sent to its readers must rebuild, so a run keeps
# the generation it was made with: its lock's, or else its writer's prompt's own number.
LATEST = 5
_PAGE_NUMBER = re.compile(r"^\s*\[\d{1,3}\]\s*")  # what the page puts before a line, not the trial
_NOT_THE_RULES = re.compile(r"\bCOVID-19\b|\bTable \d+\b", re.IGNORECASE)  # numbers that are names
# "STEP 1: Patients with ...": a label the writer may leave out when it copies a line's first words.
_LABEL = re.compile(r"^[A-Z][^:.;,]{0,39}:\s+(?=\S)")
# An exclusion line that asks for something, so that its list turns it round: "must sign", "is required".
_ASKS = re.compile(
    r"\b(?:must|should|(?<!anticipated )needs? to|ha(?:s|ve) to|(?:is|are|will be) required)\b",
    re.IGNORECASE,
)
# What makes such a line an ordinary exclusion after all: it names a problem, or says who is left out.
_NAMES_A_PROBLEM = re.compile(
    r"\b(?:not eligible|ineligible|exclu\w+|not be (?:entered|enrolled|eligible|included)|may not|cannot|can't"
    r"|unless|unable|unwilling(?:ness)?|inability|refus\w+|pregnant|(?:do|does|did|has|have) not"
    r"|(?:must|should) not (?:have|be|currently|previously|require|receive|take)"
    r"|(?:must|should) be discussed)\b",
    re.IGNORECASE,
)
# An exclusion line that says who may be in the trial, or that opens with "No earlier ...".
_LETS_IN = re.compile(
    r"\b(?:(?:is|are|remain|(?:will|can|may) be) (?:still |also )?(?:eligible|allowed|permitted|acceptable)"
    r"|(?:will|can|may) be (?:enrolled|included)|(?:may|can) (?:participate|enroll))\b",
    re.IGNORECASE,
)
_NONE_BEFORE = re.compile(
    r"No (?:prior|previous|history|known|evidence|active|current|concurrent)\b", re.IGNORECASE
)
# One that says a person has what the trial wants: "Able to swallow pills", "Signed consent", "Donor meets".
_HAS_IT = re.compile(
    r"(?:(?:(?:the |a |an )?(?:un)?(?:related |patients?|participants?|subjects?|donors?|adults?|parents?)+"
    r"(?: or (?:legal )?guardians?)?\s+)(?:who )?(?:(?:is|are|be) )?|be )?"
    r"(?:able to|ability to|willing(?:ness)?\b|agree(?:s|ment|d)?\b|(?:has|have) agreed|meets\b|adequate\b"
    r"|normal\b|negative\b|signed\b|(?:written |voluntary |signed )*informed consent)",
    re.IGNORECASE,
)
# One that says what must not happen once the trial has begun.
_NOT_LATER = re.compile(
    r"\b(?:must|should|may) not\b(?! have\b).*\b(?:during|while on|after enrol\w+|throughout|on days"
    r"|for the duration|after the last)\b",
    re.IGNORECASE,
)
# A wait of at least so long. An ordinary exclusion says "within" or "less than".
_WAIT = re.compile(
    r"(?<!\bfor )(?<!\bfor a )(?<!\bage )(?:≥|>=|>|\bat least|\bminimum of)\s*\d+(?:\s*(?:-|to)\s*\d+)?\s*(?:hours?|days?|weeks?|months?|half)"
    r"\b(?!\s+of\b)",
    re.IGNORECASE,
)
# Under a line that asks, one that is an ordinary exclusion by itself: "Surgery within 14 days".
_ORDINARY = re.compile(
    r"\bwithin\b|\bless than\b|<"
    r"|^(?:any|treatment with|(?:patients?|participants?|subjects?) (?:has|have|who|taking))\b",
    re.IGNORECASE,
)
# "Do not meet these waits:" turns the lines under it round once more, and so back.
_FAILS_TO = re.compile(r"\b(?:not|fails? to|failed to) (?:meet|met)\b", re.IGNORECASE)
# A line nobody can explain: a scale of daily activity with no score, or a topic and nothing else.
_SCALE = re.compile(
    r"\b(?:Karnofsky|Lansky|ECOG|performance (?:status|score|level))\b", re.IGNORECASE
)
_AGE = re.compile(r"\d+(?:\.\d+)?\s*-?\s*(?:years?|yrs?|yo|y/o|months?)\b", re.IGNORECASE)
_APPENDIX = re.compile(r"\b(?:appendix|section|table)\s+\w+", re.IGNORECASE)
# "Serum creatinine based on age/gender", where the record has lost the table.
_BY_AGE = re.compile(r"\bbased (?:up)?on (?:age|gender|sex)\b", re.IGNORECASE)
_TREATMENT = re.compile(
    r"(?:prior |previous )?(?:(?:cortico)?steroids|(?:hematopoietic )?growth factors|radiotherapy|radiation"
    r"(?: therapy)?|chemotherapy|immunotherapy|biologics|therapy|(?:stem cell |bone marrow )?transplant(?:ation)?)"
    r"\s*[:.]?$",
    re.IGNORECASE,
)
# "Pregnancy and lactation. Females must have ...": a title of a few words before the line itself.
_TITLE = re.compile(
    r"^(?:Pregnancy|Contraception|Birth control|Informed consent)(?:\s+[A-Za-z/-]+){0,3}\.\s+(?=[A-Z])"
)
_NOT_LISTED = re.compile(
    r"(?:additional|other|further) (?:\S+ ){0,3}(?:requirements?|criteria|restrictions?)\b",
    re.IGNORECASE,
)
_WHEELCHAIR = re.compile(r"\bwheelchair\b", re.IGNORECASE)
_JUDGED_POOR = re.compile(r"\b(?:adequate|inadequate|poor)\b", re.IGNORECASE)
_TOPIC = re.compile(
    r"(?:\b(?:testing|matching|function|status|evaluation|diagnostics|requirements|criteria|characteristics)"
    r"|^(?:age|diagnosis|(?:prior|previous) therap(?:y|ies)))\s*[:.]?$",
    re.IGNORECASE,
)
_SAYS_MORE = re.compile(
    r"\d|\b(?:no|not|without|adequate|inadequate|normal|abnormal|poor|impaired|lack|patients?|participants?"
    r"|subjects?|child(?:ren)?|current|recent|active|measurable|agree|undergo|willing|able|unable)\b",
    re.IGNORECASE,
)
_IN_BRACKETS = re.compile(r"\s*\([^()]*\)")
_FIRST_CLAUSE = re.compile(r"(?<=[a-z)])[.;]\s+(?=\S)")
_THIS_GROUP = re.compile(r"\bthis (?:group|cohort|choice|part|stratum|phase)\b", re.IGNORECASE)
_LISTS_MORE = re.compile(r"\bthe full rule\b", re.IGNORECASE)
_YOU = re.compile(r"\b(?:you|your|we|our|the\s+patient)\b", re.IGNORECASE)


class PlainError(FinderError):
    """A trial, a prompt or a request is refused. Nothing is sent."""


# --- a trial's lines --------------------------------------------------------------------


@dataclass(frozen=True)
class Line:
    position: int
    kind: str  # the splitter's
    section: str | None
    lead_ins: tuple[int, ...]  # outermost first
    text: str
    says_none: bool

    @property
    def heading(self) -> bool:
        return self.kind not in (splitter.RULE, splitter.LEAD_IN)

    @property
    def asked(self) -> bool:
        """A rule that says there is none needs no words; a line that opens a group is asked about too."""
        return not self.heading and not self.says_none


@dataclass(frozen=True)
class Trial:
    nct_id: str
    title: str
    conditions: tuple[str, ...]
    lines: tuple[Line, ...]
    sha256: str  # of its file

    def in_list(self, section: str) -> tuple[Line, ...]:
        return tuple(line for line in self.lines if line.section == section)

    def asked(self) -> tuple[Line, ...]:
        return tuple(line for line in self.lines if line.asked)


def load_trial(folder: Path, study: Mapping[str, Any], nct_id: str) -> Trial:
    """The trial's file under ``trials/``, with its title and conditions from the snapshot."""
    path = folder / f"{nct_id}.json"
    try:
        body = path.read_bytes()
        file = json.loads(body)
        protocol = study["protocolSection"]
        conditions = protocol.get("conditionsModule", {}).get("conditions", [])
        if file["nct_id"] != nct_id or file["lines"] is None:
            raise PlainError(f"{nct_id}: its rules are not in two lists, so none can be explained")
        lines = tuple(
            Line(
                position=row["position"],
                kind=row["kind"],
                section=row["list"],
                lead_ins=tuple(row["lead_ins"]),
                text=row["text"],
                says_none=row.get("says_none", False),
            )
            for row in file["lines"]
        )
        title = protocol["identificationModule"].get("briefTitle") or own_titles(dict(study))[0]
    except (OSError, ValueError, KeyError, TypeError, IndexError) as error:
        raise PlainError(f"{path}: cannot be read as a trial ({type(error).__name__})") from error
    return Trial(nct_id, title, tuple(conditions), lines, hashlib.sha256(body).hexdigest())


# --- prompts ----------------------------------------------------------------------------


def load_prompt(folder: Path, stage: str, version: str) -> Prompt:
    """``folder/<version>/``: exactly its two files, with one hash over their names and bytes."""
    found = _VERSION.fullmatch(version)
    if found is None or found[1] != _PREFIX[stage]:
        raise PlainError(f"prompt {version!r} is not a {stage} prompt, such as {_PREFIX[stage]}-v1")
    where = folder / version
    present = {path.name for path in where.iterdir()} if where.is_dir() else set()
    if present != set(_FILES):
        raise PlainError(f"prompt {version}: {where} does not hold exactly {' and '.join(_FILES)}")
    files: dict[str, str] = {}
    digest = hashlib.sha256()
    for name in _FILES:
        body = (where / name).read_bytes()
        digest.update(f"{name}\0{len(body)}\0".encode())
        digest.update(body)
        files[name] = body.decode("utf-8")
        if not files[name].strip():
            raise PlainError(f"prompt {version}: {name} is empty")
    slots = set(_SLOT.findall(files["user.txt"]))
    if slots != set(SLOTS[stage]):
        raise PlainError(f"prompt {version}: user.txt's slots are not {', '.join(SLOTS[stage])}")
    return Prompt(stage, version, digest.hexdigest(), files)


def _filled(prompt: Prompt, values: Mapping[str, str]) -> str:
    if set(values) != set(SLOTS[prompt.stage]):
        raise PlainError(f"the {prompt.stage} request does not give every slot exactly once")
    return _SLOT.sub(lambda match: values[match[1]], prompt.files["user.txt"])


# --- the requests -------------------------------------------------------------------------


@dataclass(frozen=True)
class Setting:
    """How a stage is sent."""

    model: str
    effort: str
    max_tokens: int
    cache: bool = False  # the instructions, for five minutes; the model reads the same text

    def __post_init__(self) -> None:
        if self.effort not in EFFORTS:
            raise PlainError(f"effort must be one of {EFFORTS}, not {self.effort!r}")
        if isinstance(self.max_tokens, bool) or self.max_tokens <= 0:
            raise PlainError("max_tokens must be a positive whole number")


def _object(properties: dict[str, Any]) -> dict[str, Any]:
    return {
        "type": "object",
        "properties": properties,
        "required": list(properties),
        "additionalProperties": False,
    }


def write_schema() -> dict[str, Any]:
    """The same in every call: the positions are not in it, because each new schema costs a compile."""
    item = _object(
        {
            "position": {"type": "integer"},
            "starts": {"type": "string"},
            "kind": {"type": "string", "enum": list(KINDS)},
            "means": {"type": "string"},
            "ask": {"type": "string"},
        }
    )
    return _object({"lines": {"type": "array", "items": item}})


def gaps_schema() -> dict[str, Any]:
    """The rule's parts come first, so that it is taken apart before the plain words are looked at."""
    item = _object(
        {
            "position": {"type": "integer"},
            "parts": {"type": "array", "items": {"type": "string"}},
            "gone": {"type": "array", "items": {"type": "string"}},
            "why": {"type": "string"},
            "serious": {"type": "boolean"},
        }
    )
    return _object({"lines": {"type": "array", "items": item}})


def read_schema(version: str) -> dict[str, Any]:
    """``why`` comes before the verdict, so the model says what it saw before it names it.

    From ``read-v4`` the reply opens with the lines that are choices: told only to look for them, the reader
    let five through (``dev-4``)."""
    item = _object(
        {
            "position": {"type": "integer"},
            "why": {"type": "string"},
            "fault": {"type": "string", "enum": list(FAULTS)},
            "serious": {"type": "boolean"},
        }
    )
    faults = {"type": "array", "items": item}
    if version in ("read-v1", "read-v2", "read-v3"):
        return _object({"faults": faults})
    return _object({"choices": {"type": "array", "items": {"type": "integer"}}, "faults": faults})


def _body(setting: Setting, prompt: Prompt, user: str, schema: dict[str, Any]) -> dict[str, Any]:
    return {
        "model": setting.model,
        "max_tokens": setting.max_tokens,
        "system": [
            {
                "type": "text",
                "text": prompt.files["system.txt"],
                "cache_control": {"type": "ephemeral"},
            }
        ]
        if setting.cache
        else prompt.files["system.txt"],
        "messages": [{"role": "user", "content": user}],
        "output_config": {
            "effort": setting.effort,
            "format": {"type": "json_schema", "schema": schema},
        },
    }


def chunks(trial: Trial, section: str) -> list[tuple[int, ...]]:
    """The positions of each call for a list: a top-level line stays with everything under it."""
    groups: dict[int, list[int]] = {}
    for line in trial.in_list(section):
        if line.asked:
            top = line.lead_ins[0] if line.lead_ins else line.position
            groups.setdefault(top, []).append(line.position)
    packed = pack(list(groups.values()))
    check_partition([line.position for line in trial.in_list(section) if line.asked], packed)
    return packed


def _rows(
    trial: Trial, section: str, under: Mapping[int, Written] | None = None, ask: bool = True
) -> str:
    """A whole list, a line a unit, every heading in its place. ``under`` puts plain words below a line."""
    rows = []
    for line in trial.in_list(section):
        text = evened(line.text)
        if line.heading:
            rows.append(f"# {text}")
            continue
        margin = "  " * len(line.lead_ins)
        rows.append(f"{margin}[{line.position}] {text}")
        words = None if under is None else under.get(line.position)
        if words is not None and words.shown_to_reader:
            rows.append(f"{margin}  MEANS: {words.means}")
            if ask:
                rows.append(f"{margin}  ASK: {words.ask}")
    return "\n".join(rows) if rows else "(The trial lists no rules here.)"


def write_calls(trial: Trial, prompt: Prompt, setting: Setting) -> list[Call]:
    """One call a list, more only past 25 lines; a list with nothing to explain makes none."""
    built = []
    for section in LISTS:
        for number, positions in enumerate(chunks(trial, section), start=1):
            user = _filled(
                prompt,
                {
                    "title": evened(trial.title),
                    "conditions": "; ".join(evened(c) for c in trial.conditions),
                    "list": section,
                    "purpose": _PURPOSE[section],
                    "outline": _rows(trial, section),
                    "positions": ", ".join(str(p) for p in positions),
                },
            )
            built.append(
                Call(
                    f"w-{trial.nct_id}-{_SHORT[section]}-{number}",
                    WRITE,
                    trial.nct_id,
                    section,
                    positions,
                    _body(setting, prompt, user, write_schema()),
                )
            )
    return built


def gaps_calls(
    trial: Trial, written: Mapping[int, Written], prompt: Prompt, setting: Setting
) -> list[Call]:
    """One call a list, more past 25 lines, over the lines whose words passed. The question is not shown."""
    built = []
    for section in LISTS:
        groups: dict[int, list[int]] = {}
        for line in trial.in_list(section):
            words = written.get(line.position)
            if words is not None and words.shown_to_reader:
                top = line.lead_ins[0] if line.lead_ins else line.position
                groups.setdefault(top, []).append(line.position)
        for number, positions in enumerate(pack(list(groups.values())), start=1):
            user = _filled(
                prompt,
                {
                    "title": evened(trial.title),
                    "list": section,
                    "purpose": _PURPOSE[section],
                    "outline": _rows(trial, section, written, ask=False),
                    "positions": ", ".join(str(p) for p in positions),
                },
            )
            request_id = f"g-{trial.nct_id}-{_SHORT[section]}-{number}"
            body = _body(setting, prompt, user, gaps_schema())
            built.append(Call(request_id, GAPS, trial.nct_id, section, positions, body))
    return built


def read_call(
    trial: Trial, written: Mapping[int, Written], prompt: Prompt, setting: Setting
) -> Call | None:
    """The whole trial, with the words that passed. None if no line of it has any."""
    positions = tuple(p for p, words in sorted(written.items()) if words.shown_to_reader)
    if not positions:
        return None
    user = _filled(
        prompt,
        {
            "title": evened(trial.title),
            splitter.INCLUSION: _rows(trial, splitter.INCLUSION, written),
            splitter.EXCLUSION: _rows(trial, splitter.EXCLUSION, written),
        },
    )
    body = _body(setting, prompt, user, read_schema(prompt.version))
    return Call(f"r-{trial.nct_id}", READ, trial.nct_id, "", positions, body)


# --- the checks on what the writer sent back ------------------------------------------------


@dataclass(frozen=True)
class Written:
    """One line's reply. ``failures`` empty means the code's checks passed."""

    position: int
    failures: tuple[str, ...]
    kind: str | None = None
    means: str = ""
    ask: str = ""
    warnings: tuple[str, ...] = ()
    grade: float | None = None

    @property
    def shown_to_reader(self) -> bool:
        return not self.failures and self.kind == RULE


def _tokens(text: str) -> list[str]:
    return [token.casefold() for token in _TOKEN.findall(text)]


def starts_with(line: str, starts: str, label: bool = False) -> bool:
    """``starts`` is the line's own beginning. Marks do not count; the trial's own "4." may be left out, and
    with ``label`` so may one opening label ("STEP 1:")."""
    said = _tokens(starts)
    text = evened(line)
    unmarked = _OWN_MARK.sub("", text, count=1)
    for own in (text, unmarked, *([_LABEL.sub("", unmarked, count=1)] if label else [])):
        words = _tokens(own)
        if said and len(said) >= min(2, len(words)) and words[: len(said)] == said:
            return True
    return False


def sources_of(trial: Trial, line: Line) -> list[str]:
    """What a line's numbers may come from: the line, what it stands under, and the headings before it.

    Every heading of its list, not only the ones the splitter names: of two in a row it names one (§13.5)."""
    above = [
        other.text
        for other in trial.in_list(line.section or "")
        if other.position < line.position and (other.heading or other.position in line.lead_ins)
    ]
    return [line.text, *above]


def _all_numbers(text: str) -> set[str]:
    """Digits, and the number words a rule may use: "fifteen" may be written "15"."""
    return numbers(text) | {_NUMBER_WORDS[t] for t in _tokens(text) if t in _NUMBER_WORDS}


def missing(line: Line, words: Written) -> tuple[str, ...]:
    """What the rule has and its plain words don't, as far as code can see: a number, or a group's name.

    Words that say there is more to read ("The full rule lists more.") are let off a number, never a group. It
    is not one of the checks above, because it came later: what an earlier run sent must still rebuild."""
    if not words.shown_to_reader:
        return ()
    rule = _OWN_MARK.sub("", evened(line.text), count=1)
    # "... before enrollment. Phase 1 only:": those last words open the next lines, and are right to be gone.
    if rule.endswith(":") and ". " in rule:
        rule = rule[: rule.rindex(". ") + 1]
    found = []
    if not _LISTS_MORE.search(words.means):
        said = _all_numbers(words.means)
        said |= {_ORDINALS[token] for token in _tokens(words.means) if token in _ORDINALS}
        for first, again in _TWICE.findall(rule):
            said |= {first, again} if {first, again} & said else set()
        said |= {_plain_number(number) for number in said}
        said |= {"18"} if re.search(r"\badults?\b", words.means, re.IGNORECASE) else set()
        asked = {
            _plain_number(number.replace(",", "").rstrip("."))
            for number in _FREE_NUMBER.findall(_IN_PASSING.sub(" ", rule))
        }
        found += [f"the number {number}" for number in sorted(asked - said - {"0"})]
    groups = {name.upper() for name in _GROUP.findall(rule[:_GROUP_STARTS_WITHIN])}
    named = {name.upper() for name in _GROUP.findall(words.means)}
    if groups and not groups & named and not _THIS_GROUP.search(words.means):
        found.append(f"the group {', '.join(sorted(groups))}")
    return tuple(found)


def _asks(text: str) -> bool:
    """Whether an exclusion line asks for something, lets somebody in, or forbids something later."""
    said = _TITLE.sub("", _OWN_MARK.sub("", evened(text), count=1), count=1)
    first = _FIRST_CLAUSE.split(_IN_BRACKETS.sub("", said), maxsplit=1)[0]
    if (
        _NONE_BEFORE.match(first)
        or _HAS_IT.match(_LABEL.sub("", first))
        or _NOT_LATER.search(first)
    ):
        return True
    if _NAMES_A_PROBLEM.search(first):
        return False
    return any(sign.search(first) for sign in (_ASKS, _LETS_IN, _WAIT))


def against(trial: Trial, line: Line, words: Written) -> bool:
    """Whether an exclusion line told as a rule seems to ask for something, so that its list reverses it.

    Nobody can say what such a line means for a child, so its words are kept back: "Heart side effects must be
    mild", "People who use birth control are eligible" or "No earlier treatment", each on the list of who
    can't be in the trial. So are the lines under one that asks: "Radiation at least 3 months before", under
    "Patients must have recovered:". A line that names a problem is an ordinary exclusion."""
    if line.section != splitter.EXCLUSION or not words.shown_to_reader:
        return False
    above = [one.text for one in trial.lines if one.position in line.lead_ins]
    if any(_FAILS_TO.search(text) for text in above):
        return False
    said = _OWN_MARK.sub("", evened(line.text), count=1)
    return _asks(line.text) or (any(_asks(text) for text in above) and not _ORDINARY.search(said))


def _cut_in_two(trial: Trial, line: Line) -> bool:
    """Whether the record has broken a sentence and this line is its second half ("chemotherapy with ...")."""
    if line.section != splitter.EXCLUSION:
        return False
    before = [one for one in trial.in_list(line.section) if one.position < line.position]
    if not before or before[-1].heading or before[-1].kind == splitter.LEAD_IN:
        return False
    first, second = evened(before[-1].text), evened(line.text)
    return (
        before[-1].lead_ins == line.lead_ins
        and _OWN_MARK.sub("", first, count=1)[:1].isupper()
        and re.match(r"[a-z]{3,} [a-z]", second) is not None
        and not re.search(r"[<>≤≥]", second)
        and first[-1:].isalpha()
        and not re.search(r"\b(?:and|or|AND|OR)$", first)
    )


def unclear(trial: Trial, line: Line, words: Written) -> bool:
    """Whether a line told as a rule does not say what it asks, so that plain words can only guess.

    It is the second half of a sentence, or it names an activity scale and no score, a limit "based on age"
    and no number, requirements that are not listed, or only a topic ("Organ function"; "Corticosteroids", on
    the list of what is asked for)."""
    if line.kind == splitter.LEAD_IN or not words.shown_to_reader:
        return False
    if _cut_in_two(trial, line):
        return True
    said = _OWN_MARK.sub("", evened(line.text), count=1)
    if _NOT_LISTED.match(said) and len(said) < 120:
        return True
    numbered = re.search(r"\d", _AGE.sub(" ", _APPENDIX.sub(" ", said))) is not None
    if _SCALE.search(said) and not _WHEELCHAIR.search(said):
        return not numbered and not _JUDGED_POOR.search(said)
    if _BY_AGE.search(said) and not re.search(r"\bas follows:?$|:$|\bconsent\b|\bassent\b", said):
        return not numbered
    if len(said.split()) > 5 or _SAYS_MORE.search(said):
        return False
    return bool(_TOPIC.search(said)) or (
        line.section == splitter.INCLUSION and _TREATMENT.match(said) is not None
    )


def kept_back(trial: Trial, line: Line, words: Written) -> bool:
    """Whether code keeps a line's words back for the kind of line it is, whatever the readers say."""
    return against(trial, line, words) or unclear(trial, line, words)


def _is_its_own(trial: Trial, line: Line, starts: str) -> bool:
    """Whether ``starts`` can only be this line's: its words stand together in it, and open no other line.

    The first words are asked for so that an explanation cannot land on another line. A writer may leave out
    a long label ("FOR PATIENTS JOINING THE SECOND STUDY: Creatinine ...") or copy the page's own "[2]"."""
    said = _tokens(_PAGE_NUMBER.sub("", starts, count=1))
    if len(said) < 3 and said != _tokens(line.text):
        return False
    # A slip after the third word ("QTc above", for "QTc > 480") still leaves words that only this line has.
    own = _tokens(evened(line.text))
    alike = next((n for n, (a, b) in enumerate(zip(said, own, strict=False)) if a != b), len(said))
    if alike >= 3:
        said = said[:alike]

    def holds(text: str) -> bool:
        words = _tokens(evened(text))
        return any(words[i : i + len(said)] == said for i in range(len(words) - len(said) + 1))

    return holds(line.text) and not any(
        starts_with(other.text, " ".join(said), label=True)
        for other in trial.lines
        if other.position != line.position and evened(other.text) != evened(line.text)
    )


def _plain_number(number: str) -> str:
    """ "3.0" is "3"."""
    return number.rstrip("0").rstrip(".") if "." in number else number


def _check_line(trial: Trial, line: Line, item: Mapping[str, Any], generation: int) -> Written:
    later = generation >= 4  # what is let off since; an earlier run's outcome must stay what it was
    kind = item["kind"]
    means, ask = evened(item["means"]), evened(item["ask"])
    latest = generation >= LATEST
    if not starts_with(line.text, item["starts"], label=later) and not (
        latest and _is_its_own(trial, line, item["starts"])
    ):
        return Written(line.position, ("starts: not this line's own words",), kind)
    if kind != RULE:
        # Its words are kept out: a line that is not a rule is shown as the trial wrote it.
        spoke = ("words for a line that is not a rule, left out",) if means or ask else ()
        return Written(line.position, (), kind, warnings=spoke)
    failures = []
    if not means:
        failures.append("means: blank")
    if not ask.endswith("?"):
        failures.append("ask: not a question")
    together = "\n".join(part for part in (means, ask) if part)
    failures += [
        f'never word "{term}"'
        for term in never_words(together, f"{trial.nct_id} line {line.position}")
    ]
    known = set().union(*(_all_numbers(source) for source in sources_of(trial, line)))
    checked = _NOT_THE_RULES.sub(" ", together) if latest else together
    said_numbers = numbers(checked)
    if later:
        known |= _all_numbers(trial.title) if latest else set()  # a drug's name: "LAM561"
        known = {_plain_number(number) for number in known}
        said_numbers = {_plain_number(number) for number in said_numbers}
    if unknown := sorted(said_numbers - known):
        failures.append(f"a number that is not in the rule or above it: {', '.join(unknown)}")
    found = reading.pooled([part for part in (means, ask) if part])
    if found.words > MAX_WORDS:
        failures.append(f"{found.words} words, more than {MAX_WORDS}")
    said = _YOU.search(means)
    warnings = (f'means says "{said[0].lower()}"',) if said else ()
    grade = reading.grade(found) if found.words and found.sentences else None
    return Written(line.position, tuple(failures), kind, means, ask, warnings, grade)


@dataclass(frozen=True)
class WriteResult:
    failure: str | None  # why the whole call failed
    lines: Mapping[int, Written]
    ignored: int = 0  # entries for positions never asked about


def _items(value: Any, key: str, schema: Mapping[str, Any]) -> list[dict[str, Any]] | None:
    """The reply's list, if every entry has exactly the schema's fields, each of its type."""
    if not isinstance(value, Mapping) or set(value) != set(schema["properties"]):
        return None
    if not isinstance(value[key], list):
        return None
    fields = schema["properties"][key]["items"]["properties"]
    types = {"integer": int, "string": str, "boolean": bool, "array": list}
    for item in value[key]:
        if not isinstance(item, Mapping) or set(item) != set(fields):
            return None
        for name, field in fields.items():
            if type(item[name]) is not types[field["type"]]:
                return None
            if "enum" in field and item[name] not in field["enum"]:
                return None
            if field["type"] == "array" and not all(isinstance(one, str) for one in item[name]):
                return None
    return list(value[key])


def check_written(
    trial: Trial, call: Call, reply: Mapping[str, Any] | None, model: str, generation: int
) -> WriteResult:
    """``reply`` is one line of a ``replies.jsonl``, or None where there is no reply."""
    value, why = whole_reply(reply, model)
    items = None if why else _items(value, "lines", write_schema())
    if items is None:
        why = why or "the reply is not the JSON that was asked for"
        return WriteResult(why, {p: Written(p, (why,)) for p in call.positions})
    by_position: dict[int, list[dict[str, Any]]] = {}
    for item in items:
        by_position.setdefault(item["position"], []).append(item)
    lines = {line.position: line for line in trial.lines}
    found = {}
    for position in call.positions:
        given = by_position.pop(position, [])
        if len(given) != 1:
            said = "left out of the reply" if not given else "in the reply more than once"
            found[position] = Written(position, (said,))
        else:
            found[position] = _check_line(trial, lines[position], given[0], generation)
    return WriteResult(None, found, sum(len(rest) for rest in by_position.values()))


# --- what the readers sent back --------------------------------------------------------------


@dataclass(frozen=True)
class Gap:
    """What the second reader said of one line. ``failure`` is why it counts as not looked at."""

    position: int
    failure: str | None
    parts: tuple[str, ...] = ()
    gone: tuple[str, ...] = ()
    why: str = ""
    serious: bool = False

    @property
    def withholds(self) -> bool:
        """A line that was not looked at is not shown either."""
        return self.failure is not None or self.serious


def check_gaps(call: Call, reply: Mapping[str, Any] | None, model: str) -> dict[int, Gap]:
    value, why = whole_reply(reply, model)
    items = None if why else _items(value, "lines", gaps_schema())
    if items is None:
        why = why or "the reply is not the JSON that was asked for"
        return {p: Gap(p, why) for p in call.positions}
    found = {}
    for position in call.positions:
        given = [item for item in items if item["position"] == position]
        if len(given) != 1:
            said = "left out of the reply" if not given else "in the reply more than once"
            found[position] = Gap(position, said)
            continue
        item = given[0]
        found[position] = Gap(
            position,
            None,
            tuple(evened(part) for part in item["parts"]),
            tuple(evened(part) for part in item["gone"]),
            evened(item["why"]),
            item["serious"],
        )
    return found


@dataclass(frozen=True)
class Fault:
    position: int
    fault: str
    serious: bool
    why: str


@dataclass(frozen=True)
class ReadResult:
    """``failure`` is why the trial counts as unread; then none of its words are shown."""

    failure: str | None
    faults: tuple[Fault, ...] = ()
    ignored: int = 0  # faults of a line that had no plain words
    choices: tuple[int, ...] | None = None  # the lines it called choices; None before ``read-v4``

    def serious(self, position: int) -> bool:
        return any(fault.serious for fault in self.faults if fault.position == position)


def check_read(call: Call, reply: Mapping[str, Any] | None, model: str, version: str) -> ReadResult:
    value, why = whole_reply(reply, model)
    items = None if why else _items(value, "faults", read_schema(version))
    choices = None
    if items is not None and "choices" in value:
        choices = value["choices"]
        if not isinstance(choices, list) or not all(type(p) is int for p in choices):
            items = None
    if items is None:
        return ReadResult(why or "the reply is not the JSON that was asked for")
    own = [item for item in items if item["position"] in call.positions]
    faults = tuple(
        Fault(
            item["position"],
            item["fault"],
            item["serious"] or item["fault"] in ALWAYS_SERIOUS,
            evened(item["why"]),
        )
        for item in own
    )
    return ReadResult(
        None, faults, len(items) - len(own), None if choices is None else tuple(choices)
    )
