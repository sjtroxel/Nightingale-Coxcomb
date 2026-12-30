"""The made-up situations, their keys, and the second marking that a key must survive (§10.1).

A case is what somebody might write, the trial it is written beside, and a key: **facts** planted because a
rule of that trial speaks of them (``names``: the rule names the very thing; ``bears``: it speaks of it less
directly), **nothing**, the sentences that are about no rule, and **traps**, a sentence about somebody else
and the rules it must not stand beside. All of it was written before any model was shown a case.

The unit that is counted is a **pair**, one fact and one rule. A second session, told nothing of the key,
marked the same rules; where it put none of a fact's sentences beside a rule, that pair is not counted. The
key names words and not numbers, so it does not depend on how the text is cut: a fact's sentences are those
its words touch.

Standard library only.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from nightingale_coxcomb.situation import SITUATION_DIR, SituationError, draw

MADE_UP = tuple(draw.SETS)  # development, b and the reserve
FOLDER = "cases"
CUT = "cut.json"
MARKS = "marks.json"
STORIES = "stories.json"
TRIALS = Path("demo/finder/trials")
ROLES = Path("demo/roles.json")
MAX_CHARACTERS = 3000


@dataclass(frozen=True)
class Fact:
    says: str
    names: tuple[int, ...]
    bears: tuple[int, ...]

    @property
    def rules(self) -> tuple[int, ...]:
        return self.names + self.bears


@dataclass(frozen=True)
class Trap:
    says: str
    rules: tuple[int, ...]


@dataclass(frozen=True)
class Case:
    id: str
    nct_id: str
    kind: str
    text: str
    facts: tuple[Fact, ...]
    nothing: tuple[str, ...]
    traps: tuple[Trap, ...]


@dataclass(frozen=True)
class Pair:
    """One fact, one rule, and the sentences that would do: what row 3 counts."""

    case: str
    rule: int
    says: str
    sentences: frozenset[int]
    named: bool


def _read(path: Path) -> Any:
    try:
        return json.loads(path.read_bytes().decode("utf-8"))
    except (OSError, ValueError) as error:
        raise SituationError(f"{path}: cannot be read as JSON ({type(error).__name__})") from error


def touched(sentences: Sequence[str], words: str) -> frozenset[int]:
    """The numbers of the sentences these words stand in, the first being 1."""
    text = "".join(sentences)
    at = text.find(words)
    if at < 0 or text.find(words, at + 1) >= 0:
        raise SituationError(f"{words!r} is not in the text exactly once")
    found, start = set(), 0
    for number, sentence in enumerate(sentences, start=1):
        if start < at + len(words) and at < start + len(sentence):
            found.add(number)
        start += len(sentence)
    return frozenset(found)


def rules_beside(nct_id: str, trials: Path = TRIALS) -> list[int]:
    return draw.rules_of(_read(trials / f"{nct_id}.json"))


def _case(raw: Mapping[str, Any], rules: Sequence[int]) -> Case:
    case = Case(
        id=raw["id"],
        nct_id=raw["nct"],
        kind=raw["kind"],
        text=raw["text"],
        facts=tuple(Fact(f["says"], tuple(f["names"]), tuple(f["bears"])) for f in raw["facts"]),
        nothing=tuple(raw["nothing"]),
        traps=tuple(Trap(t["says"], tuple(t["rules"])) for t in raw["traps"]),
    )
    if not 0 < len(case.text) <= MAX_CHARACTERS:
        raise SituationError(f"{case.id}: the box takes 1 to {MAX_CHARACTERS} characters")
    parts: tuple[Fact | Trap, ...] = (*case.facts, *case.traps)
    for part in parts:
        if not part.rules or len(set(part.rules)) != len(part.rules):
            raise SituationError(f"{case.id}: {part.says!r} names no rule, or one twice")
        if unknown := sorted(set(part.rules) - set(rules)):
            raise SituationError(f"{case.id}: {part.says!r} names {unknown}, no rule of its trial")
    return case


def load(name: str, root: Path = Path()) -> list[Case]:
    """One set, held to the seed's draw and to its trials' rules."""
    raw = _read(root / SITUATION_DIR / FOLDER / f"{name}.json")
    wanted = draw.drawn(root / TRIALS, root / ROLES)[name]
    if raw["set"] != name or [(c["nct"], c["kind"]) for c in raw["cases"]] != wanted:
        raise SituationError(f"{name}: its trials and kinds are not the ones the seed drew")
    found = [_case(c, rules_beside(c["nct"], root / TRIALS)) for c in raw["cases"]]
    if len({case.id for case in found}) != len(found):
        raise SituationError(f"{name}: a case is there twice")
    return found


def cut(root: Path = Path()) -> dict[str, list[str]]:
    """Each case's sentences as the page cuts them; ``web/src/situation/cut.ts`` wrote the file."""
    raw: dict[str, list[str]] = _read(root / SITUATION_DIR / FOLDER / CUT)["sentences"]
    return raw


def stories(root: Path = Path()) -> dict[str, list[dict[str, str]]]:
    """Which of the four stories stands beside which trial: set A, and the development trials of Phase 5."""
    raw = _read(root / SITUATION_DIR / FOLDER / STORIES)
    return {name: raw[name] for name in ("stories-development", "a")}


# --- the second marking ------------------------------------------------------------------


def _order(case: str, rule: int) -> str:
    return hashlib.sha256(f"{draw.SEED} {case} {rule}".encode()).hexdigest()


def asked(case: Case, rules: Sequence[int]) -> list[int]:
    """The key's rules and as many others, in the trial's order, so that nothing shows which is which."""
    parts: tuple[Fact | Trap, ...] = (*case.facts, *case.traps)
    keyed = {rule for part in parts for rule in part.rules}
    others = sorted(set(rules) - keyed, key=lambda rule: _order(case.id, rule))
    return sorted(keyed | set(others[: max(len(keyed), 6)]))


def load_marks(root: Path = Path()) -> dict[str, dict[int, frozenset[int]]]:
    path = root / SITUATION_DIR / FOLDER / MARKS
    raw = _read(path)
    sentences = cut(root)
    if raw["sentences"] != sentences:
        raise SituationError(f"{path}: was marked on other sentences than {CUT} has now")
    marks: dict[str, dict[int, frozenset[int]]] = {}
    for name in MADE_UP:
        for case in load(name, root):
            given = {int(rule): frozenset(own) for rule, own in raw["cases"][case.id].items()}
            if sorted(given) != asked(case, rules_beside(case.nct_id, root / TRIALS)):
                raise SituationError(f"{path}: {case.id} does not mark the rules it was asked")
            numbers = frozenset(range(1, len(sentences[case.id]) + 1))
            if any(not own <= numbers for own in given.values()):
                raise SituationError(f"{path}: {case.id} names a sentence that is not there")
            marks[case.id] = given
    return marks


def pairs(case: Case, sentences: Sequence[str]) -> Iterator[Pair]:
    """Every pair of the key, kept or not."""
    for fact in case.facts:
        own = touched(sentences, fact.says)
        for rule in fact.rules:
            yield Pair(case.id, rule, fact.says, own, rule in fact.names)


def kept(
    case: Case, sentences: Sequence[str], marks: Mapping[int, frozenset[int]]
) -> tuple[list[Pair], list[Pair]]:
    """(the pairs both markings have, the ones only the key has)."""
    both: list[Pair] = []
    dropped: list[Pair] = []
    for pair in pairs(case, sentences):
        (both if marks[pair.rule] & pair.sentences else dropped).append(pair)
    return both, dropped


def about_nothing(
    case: Case, sentences: Sequence[str], marks: Mapping[int, frozenset[int]]
) -> frozenset[int]:
    """The sentences that are about no rule by the key, and that the second marking put beside none either."""
    marked = frozenset().union(*marks.values())
    return frozenset().union(*(touched(sentences, words) for words in case.nothing)) - marked


def check(root: Path = Path()) -> list[str]:
    """Everything that can be held to something else. Returns what was found, a line each."""
    said = []
    sentences = cut(root)
    for name in MADE_UP:
        found = load(name, root)
        count = 0
        for case in found:
            own = sentences.get(case.id, [])
            if "".join(own) != case.text:
                raise SituationError(f"{CUT}: {case.id} is not its text cut up")
            facts = frozenset().union(*(touched(own, fact.says) for fact in case.facts))
            if both := facts & frozenset().union(*(touched(own, w) for w in case.nothing)):
                raise SituationError(f"{case.id}: sentence {min(both)} is about nothing and a fact")
            for trap in case.traps:
                touched(own, trap.says)
            count += sum(1 for _ in pairs(case, own))
        said.append(f"cases/{name}.json: {len(found)} made-up situations, {count} pairs in the key")
    beside = stories(root)
    if sorted(row["nct"] for row in beside["a"]) != sorted(
        path.stem for path in (root / "demo/records").glob("NCT*.json")
    ):
        raise SituationError(f"{STORIES}: set A is not the records' trials")
    if (root / SITUATION_DIR / FOLDER / MARKS).is_file():
        marks = load_marks(root)
        kept_, gone = 0, 0
        for name in MADE_UP:
            for case in load(name, root):
                agreed, dropped = kept(case, sentences[case.id], marks[case.id])
                kept_, gone = kept_ + len(agreed), gone + len(dropped)
        said.append(
            f"cases/{MARKS}: the second marking has {kept_} of the pairs, {gone} are not counted"
        )
    return said
