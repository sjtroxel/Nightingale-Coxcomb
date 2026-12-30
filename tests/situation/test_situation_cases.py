"""The made-up situations and their keys: the committed ones, and what a wrong one is refused for."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

import pytest

from nightingale_coxcomb.situation import SITUATION_DIR, SituationError, cases, draw

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def copy(tmp_path: Path) -> Path:
    """A repository with its own copy of the cases, and everything else linked."""
    shutil.copytree(ROOT / SITUATION_DIR / "cases", tmp_path / SITUATION_DIR / "cases")
    (tmp_path / "demo/finder").mkdir()
    for name in ("demo/finder/trials", "demo/roles.json", "demo/records"):
        (tmp_path / name).symlink_to(ROOT / name)
    return tmp_path


def change(root: Path, name: str, edit: Any) -> None:
    path = root / SITUATION_DIR / "cases" / name
    raw = json.loads(path.read_bytes())
    edit(raw)
    path.write_text(json.dumps(raw), encoding="utf-8")


def test_the_committed_material_holds_together() -> None:
    said = cases.check(ROOT)
    assert said == [
        "cases/development.json: 8 made-up situations, 72 pairs in the key",
        "cases/b.json: 16 made-up situations, 136 pairs in the key",
        "cases/reserve.json: 16 made-up situations, 133 pairs in the key",
        "cases/marks.json: the second marking has 341 of the pairs, 0 are not counted",
    ]


def test_no_trial_is_drawn_twice_or_was_used_before() -> None:
    drawn = draw.drawn(ROOT / cases.TRIALS, ROOT / cases.ROLES)
    trials = [nct_id for pairs in drawn.values() for nct_id, _ in pairs]
    assert len(trials) == len(set(trials)) == 40
    assert not set(trials) & set(json.loads((ROOT / cases.ROLES).read_bytes())["trials"])
    assert [kind for _, kind in drawn["b"]] == [kind for _, kind in drawn["reserve"]]
    assert all(len(cases.rules_beside(n, ROOT / cases.TRIALS)) >= 10 for n in trials)


def test_words_touch_the_sentences_they_stand_in() -> None:
    sentences = ["He is six. ", "It came ", "back."]
    assert cases.touched(sentences, "is six") == {1}
    assert cases.touched(sentences, "came back") == {2, 3}
    assert cases.touched(sentences, "six. It") == {1, 2}
    for words in ("seven", "e"):  # not there, and there more than once
        with pytest.raises(SituationError, match="exactly once"):
            cases.touched(sentences, words)


@pytest.mark.parametrize(
    ("name", "edit", "said"),
    [
        ("b.json", lambda r: r["cases"][0].update(nct="NCT05333458"), "not the ones the seed drew"),
        ("b.json", lambda r: r["cases"].reverse(), "not the ones the seed drew"),
        ("b.json", lambda r: r["cases"][0].update(text="x" * 3001), "1 to 3000 characters"),
        ("b.json", lambda r: r["cases"][0]["facts"][0].update(names=[1]), "no rule of its trial"),
        ("b.json", lambda r: r["cases"][0]["facts"][0].update(bears=[2]), "or one twice"),
        ("b.json", lambda r: r["cases"][0]["facts"][0].update(says="nobody"), "exactly once"),
        ("b.json", lambda r: r["cases"][1].update(id="b01"), "is there twice"),
        ("b.json", lambda r: r["cases"][0].update(nothing=["My son is 11"]), "about nothing and a"),
        ("cut.json", lambda r: r["sentences"]["b01"].pop(), "is not its text cut up"),
        ("cut.json", lambda r: r["sentences"].update(b99=["x"]), "marked on other sentences"),
        ("marks.json", lambda r: r["cases"]["b01"].popitem(), "does not mark the rules"),
        ("marks.json", lambda r: r["cases"]["b01"].update({"2": [9]}), "a sentence that is not"),
        ("stories.json", lambda r: r["a"].pop(), "set A is not the records' trials"),
    ],
)
def test_what_does_not_fit_is_refused(copy: Path, name: str, edit: Any, said: str) -> None:
    cases.check(copy)
    change(copy, name, edit)
    with pytest.raises(SituationError, match=said):
        cases.check(copy)


def test_the_marker_is_asked_as_many_other_rules_as_the_keys() -> None:
    for name in cases.MADE_UP:
        for case in cases.load(name, ROOT):
            rules = cases.rules_beside(case.nct_id, ROOT / cases.TRIALS)
            keyed = {rule for fact in case.facts for rule in fact.rules}
            asked = cases.asked(case, rules)
            assert keyed <= set(asked) <= set(rules) and asked == sorted(asked)
            assert len(set(asked) - keyed) >= min(len(keyed), len(rules) - len(keyed))


def test_a_pair_only_the_key_has_is_not_counted() -> None:
    case = cases.Case(
        "x", "NCT", "plain", "He is six. It came back. We pray.",
        (cases.Fact("He is six", (2,), ()), cases.Fact("It came back", (3,), (4,))),
        ("We pray",), (),
    )  # fmt: skip
    sentences = ["He is six. ", "It came back. ", "We pray."]
    marks = {2: frozenset({1}), 3: frozenset({1}), 4: frozenset({2, 3})}
    both, dropped = cases.kept(case, sentences, marks)
    assert [(p.rule, p.named) for p in both] == [(2, True), (4, False)]
    assert [p.rule for p in dropped] == [3]
    # The second marking put it beside a rule, so it is no longer certain to be about nothing.
    assert cases.about_nothing(case, sentences, marks) == frozenset()
