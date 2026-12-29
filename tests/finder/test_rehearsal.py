"""The lock, the order of the trials, and the rehearsal's draws and bar (§9.4, §9.5). Nothing is sent."""

from __future__ import annotations

import dataclasses
import hashlib
import json
import shutil
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest

from nightingale_coxcomb.demo.batchfiles import RunError
from nightingale_coxcomb.finder import (
    FINDER_DIR,
    lock,
    order,
    plain,
    rehearsal,
    report,
    run,
    runs,
    snapshot,
    trials,
)
from nightingale_coxcomb.finder.rehearsal import Key, Measured
from tests.finder.test_finder_run import RUN, SHOWN, Rig, _ends_after, rig  # noqa: F401

ROOT = Path(__file__).resolve().parents[2]
REAL = ROOT / FINDER_DIR


def words(means: str = "The child has it.") -> plain.Written:
    return plain.Written(1, (), "rule", means, "Is that so?")


WRITTEN = {
    f"NCT9{n:07d}": {p: dataclasses.replace(words(), position=p) for p in range(1, 26)}
    for n in range(10)
}
KINDS = [kind for kind, count in rehearsal.TO_PLANT.items() for _ in range(count)]


def planted(run_id: str = RUN) -> dict[str, Any]:
    keys = rehearsal.draw(rehearsal.with_words(WRITTEN), 7, "plant")
    lines = [
        {
            "nct_id": nct_id,
            "position": position,
            "kind": kind,
            "means": f"Turned: {kind}.",
            "ask": "Is that so?",
            "was_means": "The child has it.",
            "was_ask": "Is that so?",
        }
        for (nct_id, position), kind in zip(keys, KINDS, strict=False)
    ]
    return {"schema_version": 1, "run": run_id, "lines": lines}


def saved(tmp_path: Path, value: Any) -> Path:
    path = tmp_path / "file.json"
    path.write_text(json.dumps(value), encoding="utf-8")
    return path


# --- the lock ----


def a_lock(finder_dir: Path) -> None:
    """A lock on the newest prompts, for a test: the real one comes and goes with development."""
    newest = {"write": "plain-v3", "gaps": "gaps-v1", "read": "read-v4"}
    text = f'schema_version = 1\ndate = "2026-12-28"\nseed = 7\nchecks_generation = {plain.LATEST}\nchecks_sha256 = "{CHECKS}"\n'
    for stage, version in newest.items():
        sha = plain.load_prompt(finder_dir / "prompts", stage, version).sha256
        effort = "low" if stage == "read" else "medium"
        text += (
            f'[{stage}]\nmodel = "{runs.MODELS[stage]}"\neffort = "{effort}"\nmax_tokens = 16000\n'
        )
        text += f'prompt = "{version}"\nprompt_sha256 = "{sha}"\n'
    (finder_dir / lock.NAME).write_text(text, encoding="utf-8")


CHECKS = hashlib.sha256(lock.CHECKS.read_bytes()).hexdigest()


def test_the_real_lock_is_what_is_there_when_there_is_one() -> None:
    if not (REAL / lock.NAME).exists():
        pytest.skip("nothing is locked: the prompts or the checks are being developed")
    found = lock.load(REAL)
    assert {s: setting.model for s, (_, setting) in found.stages.items()} == dict(runs.MODELS)


def test_a_change_to_a_prompt_or_to_the_checks_breaks_the_lock(tmp_path: Path) -> None:
    shutil.copytree(REAL / "prompts", tmp_path / "prompts")
    a_lock(tmp_path)
    lock.load(tmp_path)
    changed = tmp_path / "plain.py"
    changed.write_text(lock.CHECKS.read_text() + "\n")
    with pytest.raises(plain.PlainError, match="changed since it was locked"):
        lock.load(tmp_path, changed)
    prompt = tmp_path / "prompts" / "read-v4" / "system.txt"
    prompt.write_text(prompt.read_text() + "\n")
    with pytest.raises(plain.PlainError, match="read-v4 has changed"):
        lock.load(tmp_path)


# --- the order ----


def test_every_placed_trial_is_in_one_group_and_the_youngest_limits_come_first() -> None:
    studies = snapshot.load(snapshot.latest(REAL / "snapshot")).studies
    placed = [
        path.stem
        for path in sorted((REAL / trials.TRIALS.name).iterdir())
        if b'"lines": null' not in path.read_bytes()
    ]
    groups = order.groups(studies, placed)
    assert [len(group) for group in groups] == [169, 52, 32, 314]
    assert sorted(nct_id for group in groups for nct_id in group) == placed


# --- the draws ----


def test_a_draw_depends_on_the_seed_and_the_purpose_and_not_on_the_order_given() -> None:
    keys = rehearsal.with_words(WRITTEN)
    first = rehearsal.draw(keys, 7, "plant")
    assert first == rehearsal.draw(reversed(keys), 7, "plant") and sorted(first) == sorted(keys)
    assert first != rehearsal.draw(keys, 8, "plant") != rehearsal.draw(keys, 7, "sample")


def test_opus_reads_200_lines_and_none_that_was_changed(tmp_path: Path) -> None:
    plants = rehearsal.load_planted(saved(tmp_path, planted()), RUN)
    drawn = rehearsal.sample(WRITTEN, plants, 7)
    assert len(drawn) == len(set(drawn)) == 200
    assert not {plant.key for plant in plants} & set(drawn)
    few = {n: lines for n, lines in WRITTEN.items() if n < "NCT90000005"}
    with pytest.raises(RunError, match="only 1"):
        rehearsal.sample(few, plants, 7)


# --- the planted mistakes ----


def test_a_mistake_stands_in_for_the_words_that_were_written(tmp_path: Path) -> None:
    plants = rehearsal.load_planted(saved(tmp_path, planted()), RUN)
    sent = rehearsal.plant(WRITTEN, plants)
    nct_id, position = plants[0].key
    assert sent[nct_id][position].means == "Turned: backwards."
    assert WRITTEN[nct_id][position].means == "The child has it."
    differ = [k for k in rehearsal.with_words(WRITTEN) if sent[k[0]][k[1]] != WRITTEN[k[0]][k[1]]]
    assert sorted(differ) == sorted(plant.key for plant in plants) and len(differ) == 20


@pytest.mark.parametrize(
    ("change", "why"),
    [
        ({"kind": "wider"}, "twenty mistakes"),
        ({"was_means": "Something else."}, "not the words that were written"),
        ({"means": "The child has it."}, "changes nothing"),
        ({"position": 99}, "not the words that were written"),
    ],
)
def test_a_mistake_that_is_not_one_is_refused(
    tmp_path: Path, change: dict[str, Any], why: str
) -> None:
    record = planted()
    record["lines"][0] |= change
    with pytest.raises(RunError, match=why):
        rehearsal.plant(WRITTEN, rehearsal.load_planted(saved(tmp_path, record), RUN))


def test_the_mistakes_of_another_run_and_two_on_a_line_are_refused(tmp_path: Path) -> None:
    with pytest.raises(RunError, match="is of run other"):
        rehearsal.load_planted(saved(tmp_path, planted("other")), RUN)
    record = planted()
    record["lines"][1] |= {k: record["lines"][0][k] for k in ("nct_id", "position")}
    with pytest.raises(RunError, match="two mistakes"):
        rehearsal.load_planted(saved(tmp_path, record), RUN)


# --- the bar ----


PLANTS: dict[Key, str] = {("P", n): kind for n, kind in enumerate(KINDS)}
GOOD = Measured(
    plants=PLANTS,
    withheld=frozenset(PLANTS),
    unread=0,
    verdicts={},
    odd={("O", n): True for n in range(15)},
    rules_miscalled=10,
    lines=1000,
    failed=30,
    whole_failed=0,
    cost_a_line=Decimal("0.0006"),
    lines_first=6800,
    room=Decimal("5.00"),
)


def missed(**changes: Any) -> list[str]:
    return [row.what for row in rehearsal.bar(dataclasses.replace(GOOD, **changes)) if not row.met]


def without(*kinds: str) -> frozenset[Key]:
    """Everything caught but one planted mistake of each kind named."""
    left = set(PLANTS)
    for kind in kinds:
        left.remove(next(key for key in sorted(left) if PLANTS[key] == kind))
    return frozenset(left)


def test_the_bar_is_met_at_its_edge_and_missed_one_past_it() -> None:
    assert missed() == []
    assert missed(withheld=without("backwards")) == ["planted, turned round"]
    assert missed(withheld=without("wider", "wait")) == []
    assert missed(withheld=without("wider", "wait", "person")) == ["planted, other kinds"]
    odd = {("O", n): n > 0 for n in range(15)}
    assert missed(odd=odd) == []
    assert missed(odd=odd | {("O", 1): False}) == ["against their list or unclear, kept back"]
    assert missed(rules_miscalled=11) == ["true rules called something else"]
    assert missed(failed=31) == ["lines lost to the code's checks"]
    assert missed(whole_failed=1) == missed(unread=1) == ["whole calls lost"]
    assert missed(cost_a_line=Decimal("0.00067")) == ["money for the first two groups"]


def test_only_a_fault_the_reader_let_past_counts_against_it() -> None:
    verdicts = {("V", n): ("wider", "why") for n in range(3)}
    past = "any serious fault, past the reader"
    assert missed(verdicts=verdicts) == [past]
    assert missed(verdicts=verdicts, withheld=GOOD.withheld | {("V", 0)}) == []
    turned = {("V", 0): ("backwards", "why")}
    assert missed(verdicts=turned) == ["told backwards, past the reader"]
    assert missed(verdicts=turned, withheld=GOOD.withheld | {("V", 0)}) == []


def test_a_verdict_must_be_on_a_line_that_was_drawn(tmp_path: Path) -> None:
    drawn = [("NCT1", 4), ("NCT1", 5)]
    good = {"nct_id": "NCT1", "position": 4, "fault": "wider", "why": "A limit is gone."}
    record = {"schema_version": 1, "run": RUN, "lines_read": 2, "serious": [good]}
    found = rehearsal.load_verdicts(saved(tmp_path, record), RUN, drawn)
    assert found == {("NCT1", 4): ("wider", "A limit is gone.")}
    for change in ({"position": 9}, {"fault": "ugly"}, {"why": " "}):
        with pytest.raises(RunError, match="not a verdict"):
            bad = {**record, "serious": [{**good, **change}]}
            rehearsal.load_verdicts(saved(tmp_path, bad), RUN, drawn)
    with pytest.raises(RunError, match="is not a reading of"):
        rehearsal.load_verdicts(saved(tmp_path, {**record, "lines_read": 1}), RUN, drawn)


# --- the runner under the lock ----


@pytest.fixture
def locked(rig: Rig) -> Rig:  # noqa: F811
    a_lock(rig.finder_dir)
    rig.runner.changed = lambda _root: []
    return rig


def test_a_rehearsal_takes_the_locks_prompts_from_committed_files_only(locked: Rig) -> None:
    rehearse = {"kind": "rehearsal", "prompt": None}
    with pytest.raises(RunError, match="the lock names the prompt"):
        locked.write(**{**rehearse, "effort": "high"})
    locked.runner.changed = lambda _root: ["src/a.py"]
    with pytest.raises(RunError, match=r"only committed files.*src/a\.py"):
        locked.write(**rehearse)
    locked.runner.changed = lambda _root: []
    locked.write(**rehearse)
    assert lock.NAME in locked.files()
    sent = locked.client.batches.created[-1]
    assert {r["custom_id"] for r in sent} == {f"w-{SHOWN}-inc-1", f"w-{SHOWN}-exc-1"}
    assert sent[0]["params"]["output_config"]["effort"] == "medium"


def test_a_lock_is_rehearsed_once(locked: Rig) -> None:
    locked.write(kind="rehearsal", prompt=None)
    locked.collect()
    with pytest.raises(RunError, match=f"{RUN} already rehearsed this lock"):
        locked.runner.submit("second", plain.WRITE, kind="rehearsal")


def test_nothing_is_read_before_the_mistakes_are_planted(locked: Rig) -> None:
    locked.write(kind="rehearsal", prompt=None)
    locked.collect()
    with pytest.raises(RunError, match="not planted yet"):
        locked.read(prompt=None)


def test_once_trials_are_set_aside_a_rehearsal_takes_the_newest_and_no_others(
    tmp_path: Path,
) -> None:
    second, third = (tmp_path / name for name in runs.KINDS[:2])
    roles_file = ROOT / "demo" / "roles.json"
    before = runs.load_known(roles_file, [second, third])
    assert before.fresh == () and before.to_rehearse == before.beside_stories
    line = {"position": 4, "role": "against_list", "reason": "asks for a form"}
    second.write_text(json.dumps({"trials": {"NCT90000009": {"lines": [line]}}}))
    after = runs.load_known(roles_file, [second, third])
    assert after.to_rehearse == ("NCT90000009",) and after.spent == ()
    third.write_text(json.dumps({"trials": {"NCT90000010": {"lines": []}}}))
    after = runs.load_known(roles_file, [second, third])
    assert after.to_rehearse == ("NCT90000010",) and after.spent == ("NCT90000009",)
    assert after.beside_stories == before.beside_stories and after.development == before.development
    asks = plain.Line(4, "rule", "exclusion", (), "Signed form", False)
    assert after.kind("NCT90000009", asks) == "against_list"
    with pytest.raises(RunError, match="set aside"):
        runs.check_trials("rehearsal", before.beside_stories, after)
    for seen in (before.development[0], "NCT90000009"):
        third.write_text(json.dumps({"trials": {seen: {"lines": []}}}))
        with pytest.raises(RunError, match="was read before"):
            runs.load_known(roles_file, [second, third])


def test_the_trials_set_aside_are_the_next_in_the_seeds_order() -> None:
    known = runs.load_known(ROOT / "demo" / "roles.json", [REAL / name for name in runs.KINDS])
    studies = snapshot.load(snapshot.latest(REAL / "snapshot")).studies
    placed = [
        path.stem
        for path in (REAL / "trials").glob("NCT*.json")
        if b'"lines": null' not in path.read_bytes()
    ]
    first, second, *_ = order.groups(studies, placed)
    phase_5 = set(known.development) | set(known.beside_stories)
    pool = [(n, 0) for n in (*first, *second) if n not in phase_5]
    draws = [json.loads((REAL / name).read_bytes())["draw"] for name in runs.KINDS]
    ((seed, purpose),) = {(draw["seed"], draw["purpose"]) for draw in draws}
    drawn = [n for n, _ in rehearsal.draw(pool, seed, purpose)]
    taken = [sorted(drawn[first - 1 : last]) for first, last in (draw["places"] for draw in draws)]
    assert [draw["places"][0] for draw in draws] == [33, 65, 97, 161]
    assert tuple(taken[-1]) == known.fresh
    assert tuple(sorted(n for some in taken[:-1] for n in some)) == known.spent
    # Twice Opus read a set and then changed the checks because of it. No model was sent either.
    assert sorted(drawn[:32]) == draws[0]["passed_over"]["trials"]
    assert sorted(drawn[128:160]) == draws[-1]["passed_over"]["trials"]


def test_words_count_as_paid_for_only_when_they_were_written_and_read_the_same_way(
    tmp_path: Path,
) -> None:
    shutil.copytree(REAL / "runs" / "rehearsal-2", tmp_path / "runs" / "rehearsal-2")
    shutil.copytree(REAL / "runs" / "rehearsal-2", tmp_path / "runs" / "later")
    run_file = tmp_path / "runs" / "later" / "run.json"
    record = {
        **json.loads(run_file.read_bytes()),
        "run_id": "later",
        "trials": {"NCT90000010": "a"},
    }
    own_lock = tmp_path / "runs" / "later" / lock.NAME
    for path in (run_file, own_lock):
        path.chmod(0o644)  # a run's files are saved read-only
    run_file.write_text(json.dumps(record))
    both = runs.same_words(tmp_path, "later")
    assert "NCT90000010" in both and len(both) == 33
    text = own_lock.read_text()
    pin = tmp_path / "runs" / "rehearsal-2" / "read.json"
    pin.rename(tmp_path / "read.json")
    assert runs.same_words(tmp_path, "later") == {"NCT90000010"}  # written, and never read
    (tmp_path / "read.json").rename(pin)
    own_lock.write_text(text.replace('checks_sha256 = "', 'checks_sha256 = "0'))
    assert runs.same_words(tmp_path, "later") == both  # code's checks run again over saved words
    own_lock.write_text(text.replace("max_tokens = 16000", "max_tokens = 16001"))
    assert runs.same_words(tmp_path, "later") == {"NCT90000010"}


def test_words_already_paid_for_are_not_counted_again() -> None:
    found = snapshot.load(snapshot.latest(REAL / "snapshot"))
    every = report.first_lines(found, REAL / "trials")
    first = order.groups(
        found.studies,
        [
            path.stem
            for path in (REAL / "trials").glob("NCT*.json")
            if b'"lines": null' not in path.read_bytes()
        ],
    )[0][0]
    own = plain.load_trial(REAL / "trials", found.studies[first], first)
    left = report.first_lines(found, REAL / "trials", frozenset({first}))
    assert every - left == len(own.asked()) > 0


def test_a_rehearsal_that_has_missed_a_row_already_pays_for_no_reader(
    locked: Rig, monkeypatch: pytest.MonkeyPatch
) -> None:
    lost = rehearsal.Writer(100, 4, 0, 0, 0, 0)
    monkeypatch.setattr(report, "writer_rows", lambda _found: lost)
    _ends_after(locked, 1)
    with pytest.raises(RunError, match=r"missed already.*4 of 100"):
        locked.runner.rehearse(RUN)
    assert len(locked.client.batches.created) == 1  # the writer's


def test_one_command_waits_for_the_two_files_and_then_asks_both_readers(
    locked: Rig, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(rehearsal, "TO_PLANT", {"backwards": 1})
    monkeypatch.setattr(rehearsal, "SAMPLE", 1)
    folder = rehearsal.folder(locked.finder_dir, RUN)
    _ends_after(locked, 1)
    ends = locked.runner.sleep

    def sleep(seconds: float) -> None:
        ends(seconds)
        if (
            seconds == run.WAIT_SECONDS
            and not folder.exists()
            and (locked.folder / "write-1.collected.json").exists()
        ):
            own = locked.runner.evaluate(RUN).written[SHOWN][3]
            mistake = {
                "nct_id": SHOWN,
                "position": 3,
                "kind": "backwards",
                "means": "It can't be so.",
            }
            mistake |= {"ask": own.ask, "was_means": own.means, "was_ask": own.ask}
            folder.mkdir(parents=True)
            planted = {"schema_version": 1, "run": RUN, "lines": [mistake]}
            (folder / rehearsal.PLANTED).write_text(json.dumps(planted))
            verdicts = {"schema_version": 1, "run": RUN, "lines_read": 1, "serious": []}
            (folder / rehearsal.VERDICTS).write_text(json.dumps(verdicts))

    locked.runner.sleep = sleep
    locked.answers[:] = ["yes", "yes", "yes"]
    locked.runner.rehearse(RUN)
    assert len(locked.client.batches.created) == 3 and locked.keys == 1
    found = locked.runner.evaluate(RUN)
    assert found.plants[0].key == (SHOWN, 3) and set(found.read) == {SHOWN}


def test_the_rows_that_need_no_reader_are_held_to_the_same_bar() -> None:
    edge = rehearsal.Writer(1000, 30, 10, 0, 18, 17)
    assert edge.missed() == []
    for changes, said in (
        ({"lost": 31}, "31 of 1000"),
        ({"miscalled": 11}, "something else: 11"),
        ({"whole_failed": 1}, "whole calls lost: 1"),
        ({"odd_kept": 16}, "16 of 18 are kept back, and 17 are wanted"),
    ):
        (only,) = dataclasses.replace(edge, **changes).missed()
        assert said in only


def test_a_spent_rehearsals_words_are_practice_and_need_no_lock(locked: Rig) -> None:
    locked.write(kind="rehearsal", prompt=None)
    locked.collect()
    (locked.finder_dir / lock.NAME).unlink()
    locked.runner.changed = lambda _root: ["src/a.py"]
    locked.runner.submit("again", plain.GAPS, prompt="gaps-v1", words_from=RUN)
    record = json.loads((locked.finder_dir / "runs" / "again" / "run.json").read_text())
    assert record["kind"] == "practice" and record["trials"].keys() == {SHOWN}
    runs.check_folder(locked.finder_dir / "runs" / "again")
    with pytest.raises(RunError, match="needs --kind"):
        locked.runner.submit("third", plain.WRITE, kind="practice", prompt="plain-v1")


def test_the_reader_is_sent_the_mistakes_and_they_are_never_shown(
    locked: Rig, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(rehearsal, "TO_PLANT", {"backwards": 1})
    locked.write(kind="rehearsal", prompt=None)
    locked.collect()
    own = locked.runner.evaluate(RUN).written[SHOWN][3]
    line = {
        **{
            "nct_id": SHOWN,
            "position": 3,
            "kind": "backwards",
            "means": "The child can't have it.",
        },
        **{"ask": own.ask, "was_means": own.means, "was_ask": own.ask},
    }
    record = {"schema_version": 1, "run": RUN, "lines": [line]}
    folder = rehearsal.folder(locked.finder_dir, RUN)
    folder.mkdir(parents=True)
    (folder / rehearsal.PLANTED).write_text(json.dumps(record))
    locked.read(prompt=None)
    user = locked.client.batches.created[-1][0]["params"]["messages"][0]["content"]
    assert user.count("The child can't have it.") == 1
    found = locked.runner.evaluate(
        RUN
    )  # the run kept its own copy, and what was sent still matches
    assert rehearsal.PLANTED in locked.files() and found.plants[0].key == (SHOWN, 3)
    assert not found.shown(SHOWN, 3)
    runs.check_folder(locked.folder)
