"""What a run came to, written out: ``demo/situation/reports/<run>.md`` (§10)."""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from decimal import Decimal
from pathlib import Path

from nightingale_coxcomb.demo.roles import evened
from nightingale_coxcomb.run import prices as pricing
from nightingale_coxcomb.situation import cases
from nightingale_coxcomb.situation.run import US_ONLY, us_prices
from nightingale_coxcomb.situation.runs import Asked, Reply
from nightingale_coxcomb.situation.score import Scored, changed, score


def _rule_texts(nct_id: str, root: Path) -> dict[int, str]:
    trial = json.loads((root / cases.TRIALS / f"{nct_id}.json").read_bytes())
    return {line["position"]: evened(line["text"]) for line in trial["lines"]}


def _short(text: str, most: int = 220) -> str:
    text = evened(text)
    return text if len(text) <= most else f"{text[:most].rstrip()} ..."


def _middle(numbers: Sequence[int]) -> int:
    return sorted(numbers)[len(numbers) // 2]


def _summary(levels: Sequence[tuple[str, Scored]]) -> list[str]:
    """Every level side by side, for a run of more than one."""

    def row(name: str, values: Sequence[object]) -> str:
        return f"| {name} | {' | '.join(str(value) for value in values)} |"

    scored = [one for _, one in levels]
    return [
        "## Side by side",
        "",
        row("", [name for name, _ in levels]),
        f"|{'---|' * (len(levels) + 1)}",
        row("2. Thrown away", [len(s.thrown) for s in scored]),
        row("3. Planted", [s.planted for s in scored]),
        row("3. ... the very thing", [s.named for s in scored]),
        row("4. Settled", [s.settled for s in scored]),
        row("7. About nothing", [len(s.beside_nothing) for s in scored]),
        row("Somebody else's", [len(s.trapped) for s in scored]),
        row("Pairs outside the keys", [len(s.extra) for s in scored]),
        row("Tokens out, the most", [max(s.output_tokens) for s in scored]),
        "",
    ]


def _level(found: Scored, asked: Asked, root: Path, copy: int) -> list[str]:
    ncts = {asked.cases[call.request_id]: call.nct_id for call in asked.calls}
    texts = {case: _rule_texts(nct_id, root) for case, nct_id in ncts.items()}

    def rule(case: str, number: int) -> str:
        return f"[{number}] {_short(texts[case][number])}"

    def said(case: str, numbers: Sequence[int]) -> str:
        own = asked.sentences[case]
        return "; ".join(f"({n}) {_short(own[n - 1])}" for n in numbers)

    cents = [price * 100 for price in found.prices]
    rows = [
        f"## Effort {found.effort}{'' if copy == 1 else f', time {copy}'}",
        "",
        "| Row of the bar | Found |",
        "|---|---|",
        f"| 2. Answers thrown away | {len(found.thrown)} of {found.replies} |",
        f"| 3. Planted facts beside their rules | {found.planted} |",
        f"| 3. ... where the rule names the very thing | {found.named} |",
        f"| 4. The earlier AI's settled citations | {found.settled} |",
        f"| 7. Sentences about nothing, beside a rule | {len(found.beside_nothing)} |",
        f"| 9. The price of a reading, one at a time | {sum(cents, Decimal(0)) / len(cents):.3f} cents, "
        f"{max(cents):.3f} the dearest |",
        f"| Somebody else's fact beside a rule on the patient | {len(found.trapped)} |",
        f"| Rules with a sentence beside them | {found.shown} of {found.rules} |",
        f"| Tokens out | {_middle(found.output_tokens)} in the middle, {max(found.output_tokens)} the most |",
        "",
    ]
    if found.thrown:
        rows += [f"Thrown away: {', '.join(found.thrown)}.", ""]
    if found.by_case:
        per = ", ".join(f"{case} {tally.met}/{tally.of}" for case, tally in found.by_case.items())
        rows += [f"Planted pairs, case by case: {per}.", ""]
    sections = (
        ("Planted pairs missed", [
            f"- {p.case} {'' if p.named else '(bears on it) '}\"{_short(p.says)}\" not beside {rule(p.case, p.rule)}"
            for p in found.missed
        ]),
        ("Settled citations with none of their sentences", [
            f"- {c.case} {rule(c.case, c.rule)} -- {said(c.case, sorted(c.sentences))}"
            for c in found.unsettled
        ]),
        ("Sentences about nothing, beside a rule", [
            f"- {case} {said(case, [number])} beside {'; '.join(rule(case, r) for r in rules)}"
            for case, number, rules in found.beside_nothing
        ]),
        ("Somebody else's fact beside a rule on the patient", [
            f"- {case} \"{says}\" beside {'; '.join(rule(case, r) for r in rules)}"
            for case, says, rules in found.trapped
        ]),
        ("Beside a rule no key or citation names, to be read", [
            f"- {case} {rule(case, number)} -- {said(case, own)}" for case, number, own in found.extra
        ]),
    )  # fmt: skip
    for title, lines in sections:
        if lines:
            rows += [f"### {title} ({len(lines)})", "", *lines, ""]
    return rows


def write(
    asked: Asked,
    replies: Mapping[str, Reply],
    prices: pricing.PriceFile,
    folder: Path,
    root: Path = Path(),
) -> Path:
    rates = us_prices(prices, asked.model).rates(asked.model, "standard")
    rows = [
        f"# {asked.run}: {asked.prompt}, {asked.model}",
        "",
        f"Sets: {', '.join(asked.sets)}. Written by `python -m nightingale_coxcomb.situation report`. It counts "
        "agreement with keys that AI models wrote, and not accuracy. Prices are what one reading costs when "
        f"it is asked alone and kept in the United States ({US_ONLY} times the price).",
        "",
    ]
    levels = [
        (effort, copy, score(asked, replies, effort, rates, root, copy))
        for effort in asked.efforts
        for copy in range(1, asked.copies + 1)
    ]
    if len(levels) > 1:
        rows += _summary([(e if c == 1 else f"{e}, time {c}", found) for e, c, found in levels])
    if asked.copies > 1:
        rows += [
            f"Asked twice at {effort} effort, {changed(asked, replies, effort)} of the pairs shown either "
            "time were shown both times.\n"
            for effort in asked.efforts
        ]
    for _, copy, found in levels:
        rows += _level(found, asked, root, copy)
    path = folder / "reports" / f"{asked.run}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(rows).rstrip() + "\n", encoding="utf-8")
    return path
