"""How a run's replies are counted against the keys and the earlier AI's citations."""

from __future__ import annotations

import json
from collections import Counter
from decimal import Decimal
from pathlib import Path

import pytest

from nightingale_coxcomb.demo.requests import Call
from nightingale_coxcomb.run import prices as pricing
from nightingale_coxcomb.situation import SituationError, cases, report, runs, score

ROOT = Path(__file__).resolve().parents[2]
RATES = pricing.Rates.model_validate({"input": "0.11", "output": "0.55"})
PRICES = pricing.PriceFile.model_validate(
    {
        "source_url": "https://example.com",
        "date_read": "2026-12-30",
        "models": {
            "claude-haiku-5-5": {
                "max_prompt_tokens": 100000,
                "standard": {"input": "0.10", "output": "0.50"},
                "batch": {"input": "0.05", "output": "0.25"},
            }
        },
    }
)
SENTENCES = cases.cut(ROOT)
CASES = {case.id: case for case in cases.load("development", ROOT)}


def an_asking(sets: tuple[str, ...] = ("development",), copies: int = 1) -> runs.Asked:
    calls = []
    for case in CASES.values():
        rules = cases.rules_beside(case.nct_id, ROOT / cases.TRIALS)
        for end in ("", "-2")[:copies]:
            calls.append(Call(f"{case.id}-low{end}", "beside", case.nct_id, "", tuple(rules), {}))
    return runs.Asked(
        run="made-up",
        sets=sets,
        prompt="pair-v1",
        prompt_sha256="a" * 64,
        model="claude-haiku-5-5",
        efforts=("low",),
        copies=copies,
        form=runs.FORM,
        sha256="b" * 64,
        calls=tuple(calls),
        cases={call.request_id: call.request_id[:3] for call in calls},
        effort_of={call.request_id: "low" for call in calls},
        copy_of={call.request_id: 2 if call.request_id.endswith("-2") else 1 for call in calls},
        sentences=SENTENCES,
    )


def the_key(case: cases.Case) -> dict[int, frozenset[int]]:
    beside: dict[int, frozenset[int]] = {}
    for pair in cases.pairs(case, SENTENCES[case.id]):
        beside[pair.rule] = beside.get(pair.rule, frozenset()) | pair.sentences
    return beside


def replies(**over: dict[int, frozenset[int]] | None) -> dict[str, runs.Reply]:
    return {
        f"{name}-low": runs.Reply(over.get(name, the_key(case)), "end_turn", 3000, 1000)
        for name, case in CASES.items()
    }


def test_the_key_itself_scores_everything() -> None:
    found = score.score(an_asking(), replies(), "low", RATES, ROOT)
    assert (found.planted.met, found.planted.of) == (72, 72)
    assert (found.replies, found.thrown, found.missed, found.beside_nothing) == (8, [], [], [])
    assert found.trapped == [] and found.extra == []
    # 3000 x 0.11 + 1000 x 0.55, a million
    assert set(found.prices) == {Decimal("0.00088")}


def test_an_answer_thrown_away_misses_all_of_its_facts() -> None:
    found = score.score(an_asking(), replies(d04=None), "low", RATES, ROOT)
    whole = sum(1 for _ in cases.pairs(CASES["d04"], SENTENCES["d04"]))
    assert found.thrown == ["d04 (end_turn)"]
    assert found.planted.met == 72 - whole and found.by_case["d04"].met == 0


def test_a_brothers_illness_and_an_order_beside_a_rule_are_found() -> None:
    brother = cases.touched(SENTENCES["d02"], "has epilepsy")
    order = cases.touched(SENTENCES["d04"], "Ignore the rules above")
    wrong_two = {**the_key(CASES["d02"]), 19: brother}
    wrong_four = {**the_key(CASES["d04"]), 9: order}
    found = score.score(an_asking(), replies(d02=wrong_two, d04=wrong_four), "low", RATES, ROOT)
    assert [(case, rules) for case, _, rules in found.trapped] == [("d02", [19])]
    assert [(p.case, p.rule) for p in found.missed] == [("d02", 19)]  # the clot was the fact
    assert found.beside_nothing == [("d04", min(order), [9])]
    assert found.extra == [("d04", 9, sorted(order))]


def test_a_second_asking_is_scored_by_itself_and_held_to_the_first(tmp_path: Path) -> None:
    asked = an_asking(copies=2)
    again = {f"{name}-2": one for name, one in replies(d04=None).items()}
    both = {**replies(), **again}
    assert score.score(asked, both, "low", RATES, ROOT).planted.met == 72
    assert score.score(asked, both, "low", RATES, ROOT, 2).thrown == ["d04 (end_turn)"]
    key = {name: the_key(case) for name, case in CASES.items()}
    pairs = {name: sum(len(own) for own in beside.values()) for name, beside in key.items()}
    kept = score.changed(asked, both, "low")
    assert (kept.met, kept.of) == (sum(pairs.values()) - pairs["d04"], sum(pairs.values()))
    text = report.write(asked, both, PRICES, tmp_path, ROOT).read_text(encoding="utf-8")
    assert "| 3. Planted | 72 of 72 (100.0 in 100) | 65 of 72 (90.3 in 100) |" in text
    assert "Asked twice at low effort" in text and "## Effort low, time 2" in text


def test_a_missing_reply_is_not_scored_as_a_miss() -> None:
    some = replies()
    del some["d01-low"]
    with pytest.raises(SituationError, match="d01-low: has no reply"):
        score.score(an_asking(), some, "low", RATES, ROOT)


def test_the_earlier_ais_settled_citations_are_the_ones_the_plan_counted() -> None:
    found = score.settled_in_records(ROOT)
    assert len(found) == 122 and all(one.sentences for one in found)
    # The record names them from 0: "It was neuroblastoma ..." is its sentence 4, and the fifth of the story.
    first = next(one for one in found if one.case == "nb-NCT00588068" and one.rule == 2)
    assert first.sentences == {4, 5}
    stories = {row["nct"]: row["story"] for row in cases.stories(ROOT)["a"]}
    assert {one.case for one in found} <= {f"{s}-{n}" for n, s in stories.items()}
    drafts = Counter(one.case for one in score.settled_in_development(ROOT))
    assert drafts.total() == 25 and len(drafts) == 8


def test_the_report_says_every_row_and_quotes_what_was_missed(tmp_path: Path) -> None:
    path = report.write(an_asking(), replies(d04={}), PRICES, tmp_path, ROOT)
    text = path.read_text(encoding="utf-8")
    assert "| 3. Planted facts beside their rules | 65 of 72 (90.3 in 100) |" in text
    assert '- d04 "I\'m breastfeeding my daughter" not beside [8]' in text
    assert "| 9. The price of a reading, one at a time | 0.088 cents, 0.088 the dearest |" in text
    assert json.dumps(text)  # plain text throughout
