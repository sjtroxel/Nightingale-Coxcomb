"""A try from its replies to its result: the sheet that is read for rows 5 and 6, the verdicts, and the bar.

``reports/<run>-read.md`` lists the two draws, case by case, with no case's name and no set's. The verdicts go
into ``verdicts/<run>.json``: every line of the sheet, by its number, and why for each that is not fair. Then
``result.json`` is built from the saved replies and the verdicts, and ``check`` builds it again.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from nightingale_coxcomb.demo import to_json_bytes
from nightingale_coxcomb.demo.roles import evened
from nightingale_coxcomb.situation import SITUATION_DIR, SituationError, cases, lock, measure
from nightingale_coxcomb.situation.measure import Shown
from nightingale_coxcomb.situation.runs import Asked, Reply, sent_rates
from nightingale_coxcomb.situation.score import Scored, changed, score

FOLDER = "verdicts"


def _seed(folder: Path) -> int:
    """The seed of the lock this run was sent under, which is kept with it."""
    seed = lock.parse(folder / lock.NAME)["seed"]
    assert isinstance(seed, int)
    return seed


def draws(asked: Asked, found: Scored, seed: int) -> tuple[dict[str, Shown], dict[str, Shown]]:
    """Both draws, numbered as the sheet has them: by case, in the seed's order of cases."""
    rules = {asked.cases[call.request_id]: call.positions for call in asked.calls}
    both = (measure.pairs(found.beside), measure.nothings(found.beside, rules))
    place = {one.case: n for n, one in enumerate(measure.draw([Shown(c, 0) for c in rules], seed))}
    numbered = []
    for letter, everything in zip("PN", both, strict=True):
        drawn = measure.draw(everything, seed)
        drawn.sort(key=lambda one: (place[one.case], one.rule, one.sentence or 0))
        numbered.append({f"{letter}{n:03}": one for n, one in enumerate(drawn, start=1)})
    return numbered[0], numbered[1]


def sheet(asked: Asked, found: Scored, seed: int, root: Path = Path()) -> str:
    on_pairs, on_nothings = draws(asked, found, seed)
    ncts = {asked.cases[call.request_id]: call.nct_id for call in asked.calls}
    rows = [
        f"# {asked.run}: what is read for rows 5 and 6",
        "",
        "Drawn by the lock's seed from the first asking. **P:** a sentence that stands beside a rule: is it "
        f"`{measure.FAIR}`, `{measure.UNRELATED}` (nothing to do with what the rule asks) or "
        f"`{measure.MISLEADING}` (a parent would believe something false about what the rule asks)? **N:** a rule "
        f"with nothing beside it: is that `{measure.RIGHT}`, or was a sentence `{measure.MISSED}` that is plainly "
        "about it?",
        "",
    ]
    order = list(dict.fromkeys(one.case for one in (*on_pairs.values(), *on_nothings.values())))
    for case in order:
        trial = json.loads((root / cases.TRIALS / f"{ncts[case]}.json").read_bytes())
        texts = {line["position"]: evened(line["text"]) for line in trial["lines"]}
        own = asked.sentences[case]
        rows += ["---", ""]
        rows += [f"{n}. {evened(sentence)}" for n, sentence in enumerate(own, start=1)]
        rows.append("")
        for name, one in on_pairs.items():
            if one.case == case:
                rows.append(f"- **{name}** ({one.sentence}) beside: {texts[one.rule]}")
        for name, one in on_nothings.items():
            if one.case == case:
                rows.append(f"- **{name}** nothing beside: {texts[one.rule]}")
        rows.append("")
    return "\n".join(rows).rstrip() + "\n"


def load(path: Path, numbered: tuple[Mapping[str, Shown], Mapping[str, Shown]]) -> dict[str, Any]:
    """The verdicts, one for every line of the sheet and no other, and a reason for each that is not fair."""
    if not path.is_file():
        raise SituationError(f"the sheet is not read yet: there is no {path}")
    raw: dict[str, Any] = json.loads(path.read_bytes())
    allowed = (measure.PAIR_VERDICTS, measure.NOTHING_VERDICTS)
    for kind, drawn, words in zip(("pairs", "nothing"), numbered, allowed, strict=True):
        if sorted(raw[kind]) != sorted(drawn) or not set(raw[kind].values()) <= set(words):
            raise SituationError(
                f"{path}: {kind} is not one verdict of {', '.join(words)} for each line"
            )
        bad = {name for name, verdict in raw[kind].items() if verdict != words[0]}
        if missing := sorted(name for name in bad if not raw["why"].get(name)):
            raise SituationError(f"{path}: {missing[0]} has no reason")
    return raw


def result(
    asked: Asked,
    replies: Mapping[str, Reply],
    folder: Path,
    root: Path = Path(),
) -> dict[str, Any]:
    """One try, held to the bar."""
    (effort,) = asked.efforts
    rates = sent_rates(folder, asked.model)
    found = score(asked, replies, effort, rates, root)
    again = score(asked, replies, effort, rates, root, 2)
    numbered = draws(asked, found, _seed(folder))
    said = load(root / SITUATION_DIR / FOLDER / f"{asked.run}.json", numbered)
    rows = measure.bar(found, list(said["pairs"].values()), list(said["nothing"].values()))
    kinds = {case.id: case.kind for name in asked.sets if name in cases.MADE_UP
             for case in cases.load(name, root)}  # fmt: skip
    return {
        "run": asked.run,
        "sets": list(asked.sets),
        "model": asked.model,
        "effort": effort,
        "prompt": asked.prompt,
        "lock_sha256": lock.sha256(folder / lock.NAME),
        "met": all(row.met for row in rows),
        "rows": [vars(row) for row in rows],
        # With no bar: what the plan said would be reported.
        "reported": {
            "the same pairs, asked twice": str(changed(asked, replies, effort)),
            "planted, asked again": str(again.planted),
            "settled, asked again": str(again.settled),
            "somebody else's fact beside a rule on the patient": len(found.trapped),
            "planted, by kind": {
                f"{case} {kinds[case]}": f"{tally.met} of {tally.of}"
                for case, tally in found.by_case.items()
            },
        },
    }


def write(tries: list[dict[str, Any]], root: Path = Path()) -> Path:
    path = root / SITUATION_DIR / lock.RESULT
    path.write_bytes(to_json_bytes({"schema_version": 1, "tries": tries}))
    return path
