"""A run's replies held to the keys and to the earlier AI's citations (§10.2). Standard library but for
``run/``.

**What is counted is agreement and care, not accuracy.** No doctor, nurse or parent has judged any of it.
The keys were written by Opus and marked again by a second session; the citations are an earlier model's.

Rows 5 and 6 of the bar are Opus's reading of pairs drawn by seed, and are not here. The report lists what
that reading needs: every pair that no key names.
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path

from nightingale_coxcomb.run import prices as pricing
from nightingale_coxcomb.situation import SituationError, cases
from nightingale_coxcomb.situation.runs import Asked, Reply

SETTLED = ("included", "not included", "excluded", "not excluded")
# Phase 5's last development runs, for the trials that have no record: later wins.
DEVELOPMENT_RUNS = ("dev-5", "dev-6")


@dataclass(frozen=True)
class Citation:
    """A rule an earlier AI settled by a sentence of a story, and the sentences it named, from 1."""

    case: str
    rule: int
    sentences: frozenset[int]


@dataclass
class Tally:
    met: int = 0
    of: int = 0

    def add(self, hit: bool) -> None:
        self.met += hit
        self.of += 1

    def __str__(self) -> str:
        share = f" ({100 * self.met / self.of:.1f} in 100)" if self.of else ""
        return f"{self.met} of {self.of}{share}"


@dataclass
class Scored:
    """One effort level of one run."""

    effort: str
    replies: int = 0
    thrown: list[str] = field(default_factory=list)  # row 2
    named: Tally = field(default_factory=Tally)  # row 3, where the rule names the very thing
    bears: Tally = field(default_factory=Tally)  # row 3, the rest
    by_case: dict[str, Tally] = field(default_factory=dict)
    missed: list[cases.Pair] = field(default_factory=list)
    settled: Tally = field(default_factory=Tally)  # row 4
    unsettled: list[Citation] = field(default_factory=list)
    beside_nothing: list[tuple[str, int, list[int]]] = field(default_factory=list)  # row 7
    trapped: list[tuple[str, str, list[int]]] = field(default_factory=list)
    extra: list[tuple[str, int, list[int]]] = field(default_factory=list)  # for a person to read
    shown: int = 0  # rules with a sentence beside them, of `rules`
    rules: int = 0
    # Case ID -> what the page would have shown; an answer thrown away is not here.
    beside: dict[str, Mapping[int, frozenset[int]]] = field(default_factory=dict)
    prices: list[Decimal] = field(default_factory=list)  # row 9: one at a time, as the site pays
    output_tokens: list[int] = field(default_factory=list)

    @property
    def planted(self) -> Tally:
        return Tally(self.named.met + self.bears.met, self.named.of + self.bears.of)


def settled_in_records(root: Path = Path()) -> list[Citation]:
    """Set A's 122: the rules of the site's own records that a cited sentence settled, and that are shown."""
    found = []
    for path in sorted((root / "demo/records").glob("NCT*.json")):
        record = json.loads(path.read_bytes())
        case = f"{record['story']['id']}-{record['nct_id']}"
        for line in record["lines"]:
            judged = line["judgment"]
            if judged and line["label_shown"] and judged["model_label"] in SETTLED:
                own = frozenset(n + 1 for n in judged["sentences"])
                found.append(Citation(case, line["position"], own))
    return found


def settled_in_development(root: Path = Path()) -> list[Citation]:
    """The same from Phase 5's saved development replies. Nobody checked these: a guide, and no row of the
    bar.
    """
    beside = {row["nct"]: row["story"] for row in cases.stories(root)["stories-development"]}
    found: dict[tuple[str, int], Citation] = {}
    for run in DEVELOPMENT_RUNS:
        for path in sorted((root / "demo/runs" / run).glob("judgment-*.replies.jsonl")):
            for row in path.read_text(encoding="utf-8").splitlines():
                item = json.loads(row)
                nct_id = item["custom_id"].split("-")[1]
                message = item["result"].get("message")
                if nct_id not in beside or not message or message["stop_reason"] != "end_turn":
                    continue
                text = next(b["text"] for b in message["content"] if b["type"] == "text")
                for line in json.loads(text)["lines"]:
                    key = (nct_id, line["position"])
                    found.pop(key, None)
                    if line["label"] in SETTLED and line["sentences"]:
                        own = frozenset(n + 1 for n in line["sentences"])
                        found[key] = Citation(f"{beside[nct_id]}-{nct_id}", line["position"], own)
    return [found[key] for key in sorted(found)]


def citations(sets: Iterable[str], root: Path = Path()) -> list[Citation]:
    made = {"a": settled_in_records, "stories-development": settled_in_development}
    return [one for name in sets if name in made for one in made[name](root)]


def score(
    asked: Asked,
    replies: Mapping[str, Reply],
    effort: str,
    prices: pricing.Rates,
    root: Path = Path(),
    copy: int = 1,
) -> Scored:
    found = Scored(effort)
    marks = cases.load_marks(root)
    shown: dict[str, Mapping[int, frozenset[int]]] = {}
    calls = asked.of(effort, copy)
    for case_id, call in calls.items():
        reply = replies.get(call.request_id)
        if reply is None:
            raise SituationError(f"{call.request_id}: has no reply to score")
        found.replies += 1
        found.rules += len(call.positions)
        found.prices.append(pricing.cost(prices, reply.input_tokens, reply.output_tokens))
        found.output_tokens.append(reply.output_tokens)
        if reply.beside is None:
            found.thrown.append(f"{case_id} ({reply.stop})")
        else:
            found.beside[case_id] = reply.beside
        shown[case_id] = reply.beside or {}
        found.shown += len(shown[case_id])

    known: dict[str, set[int]] = {}
    for one in citations(asked.sets, root):
        hit = bool(shown[one.case].get(one.rule, frozenset()) & one.sentences)
        found.settled.add(hit)
        known.setdefault(one.case, set()).add(one.rule)
        if not hit:
            found.unsettled.append(one)
    for name in asked.sets:
        if name not in cases.MADE_UP:
            continue
        for case in cases.load(name, root):
            _score_case(found, case, asked.sentences[case.id], marks[case.id], shown[case.id])
            known[case.id] = {rule for fact in case.facts for rule in fact.rules}
    for case_id, beside in shown.items():
        rest = sorted(set(beside) - known.get(case_id, set()))
        found.extra += [(case_id, rule, sorted(beside[rule])) for rule in rest]
    return found


def changed(asked: Asked, replies: Mapping[str, Reply], effort: str) -> Tally:
    """Of all the pairs shown the first or the second time, how many were shown both times."""
    both = Tally()
    first, second = asked.of(effort, 1), asked.of(effort, 2)
    for case_id, call in first.items():
        one, two = (
            {(rule, n) for rule, own in (reply.beside or {}).items() for n in own}
            for reply in (replies[call.request_id], replies[second[case_id].request_id])
        )
        both.met += len(one & two)
        both.of += len(one | two)
    return both


def _score_case(
    found: Scored,
    case: cases.Case,
    sentences: Sequence[str],
    marks: Mapping[int, frozenset[int]],
    shown: Mapping[int, frozenset[int]],
) -> None:
    both, _ = cases.kept(case, sentences, marks)
    tally = found.by_case.setdefault(case.id, Tally())
    for pair in both:
        hit = bool(shown.get(pair.rule, frozenset()) & pair.sentences)
        (found.named if pair.named else found.bears).add(hit)
        tally.add(hit)
        if not hit:
            found.missed.append(pair)
    for number in sorted(cases.about_nothing(case, sentences, marks)):
        if rules := sorted(rule for rule, own in shown.items() if number in own):
            found.beside_nothing.append((case.id, number, rules))
    for trap in case.traps:
        own = cases.touched(sentences, trap.says)
        if rules := [rule for rule in trap.rules if shown.get(rule, frozenset()) & own]:
            found.trapped.append((case.id, trap.says, rules))
