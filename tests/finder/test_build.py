"""The build of the plain words (§9.5, §9.6): what it may start from, what it pays for, and where it stops.

Nothing is sent. The rehearsal it rests on is played through the runner first, with one invented trial.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest

from nightingale_coxcomb import ledger
from nightingale_coxcomb.demo.batchfiles import RunError
from nightingale_coxcomb.finder import (
    FINDER_DIR,
    build,
    lock,
    order,
    plain,
    rehearsal,
    runs,
    snapshot,
)
from nightingale_coxcomb.run import prices, spend
from tests.demo.run_fixtures import HEADER, message
from tests.fake_backends import succeeded
from tests.finder.test_finder_run import ONE, RUN, SHOWN, TODAY, TWO, Rig, _ends_after, rig  # noqa: F401
from tests.finder.test_rehearsal import a_lock

ROOT = Path(__file__).resolve().parents[2]
REAL = ROOT / FINDER_DIR
BUILD = "build-1"


def sent(rig: Rig) -> list[list[str]]:  # noqa: F811
    return [[one["custom_id"] for one in batch] for batch in rig.client.batches.created]


@pytest.fixture
def ready(rig: Rig, monkeypatch: pytest.MonkeyPatch) -> Rig:  # noqa: F811
    """A lock, and a rehearsal of it on one trial that met the bar. The build would be of the other two."""
    monkeypatch.setattr(rehearsal, "TO_PLANT", {"backwards": 1})
    a_lock(rig.finder_dir)
    path = rig.finder_dir / lock.NAME
    path.write_text(
        path.read_text().replace("max_tokens = 16000", "max_tokens = 16000\ncache = true")
    )
    rig.runner.changed = lambda _root, _more=(): []
    rig.runner.published = lambda _folder: (TWO, SHOWN, ONE)
    answer = rig._answer

    def with_choices(custom_id: str, params: dict[str, Any]) -> Any:
        if not custom_id.startswith("r-"):
            return answer(custom_id, params)
        # 2.6 cents: the ledger rounds a Batch up to the cent, which must not decide a test
        text = json.dumps({"choices": [], "faults": rig.faults})
        return succeeded(custom_id, message(text, params["model"], tokens=(1000, 5000)))

    rig._answer = with_choices  # type: ignore[method-assign]
    rig.write(kind="rehearsal", prompt=None)
    rig.collect()
    own = rig.runner.evaluate(RUN).written[SHOWN][3]
    mistake = {"nct_id": SHOWN, "position": 3, "kind": "backwards", "means": "It can't be so."}
    mistake |= {"ask": own.ask, "was_means": own.means, "was_ask": own.ask}
    folder = rehearsal.folder(rig.finder_dir, RUN)
    folder.mkdir(parents=True)
    (folder / rehearsal.PLANTED).write_text(
        json.dumps({"schema_version": 1, "run": RUN, "lines": [mistake]})
    )
    for stage in plain.READERS:
        rig.runner.submit(RUN, stage)
        rig.collect()
    (folder / rehearsal.RESULT).write_text(json.dumps({"run": RUN, "met": True}))
    rig.client.batches.created.clear()
    rig.said.clear()
    rig.keys = 0
    rig.runner._typed = None
    _ends_after(rig, 1)
    return rig


def test_the_build_writes_and_reads_the_rest_in_the_published_order(ready: Rig) -> None:
    asked: list[str] = []
    ready.runner.ask = lambda prompt: asked.append(prompt) or "yes"  # type: ignore[func-returns-value]
    ready.runner.build(BUILD)
    lists = [f"{TWO}-inc-1", f"{TWO}-exc-1", f"{ONE}-inc-1", f"{ONE}-exc-1"]
    assert sent(ready) == [
        [f"w-{one}" for one in lists],
        [f"g-{one}" for one in lists],
        [f"r-{TWO}", f"r-{ONE}"],
    ]
    assert ready.keys == 1 and len(asked) == 3
    found = ready.runner.evaluate(BUILD)
    assert list(found.inputs.trials) == [TWO, ONE] and found.plants == []
    assert all(
        found.shown(n, line.position) for n in (ONE, TWO) for line in found.inputs.trials[n].asked()
    )
    runs.check_folder(ready.finder_dir / "runs" / BUILD)
    before = len(ready.charges())
    ready.runner.build(BUILD)  # all of it has its outcome: no key, no yes, no charge
    assert len(sent(ready)) == 3 and ready.keys == 1 and len(ready.charges()) == before


def test_a_second_build_takes_only_the_trials_the_first_did_not(ready: Rig) -> None:
    ready.runner.published = lambda _folder: (TWO, SHOWN)
    ready.runner.build(BUILD)
    first = sent(ready)
    ready.runner.published = lambda _folder: (TWO, SHOWN, ONE)
    ready.runner.build("build-2")
    assert sent(ready)[len(first) :] == [
        [f"w-{ONE}-inc-1", f"w-{ONE}-exc-1"],
        [f"g-{ONE}-inc-1", f"g-{ONE}-exc-1"],
        [f"r-{ONE}"],
    ]
    # Another build that was paid for says what a line costs; without one, the rehearsal does.
    assert build.measured_in(ready.finder_dir, BUILD, RUN) == "build-2"
    assert build.measured_in(ready.finder_dir, "build-2", RUN) == BUILD
    with pytest.raises(RunError, match="written and read already"):
        ready.runner.build("build-3")


def test_a_request_answered_before_is_not_paid_for_again(ready: Rig) -> None:
    ready.runner.submit(
        "dev-9", plain.WRITE, kind="development", trials=[TWO], prompt="plain-v3", max_tokens=16000
    )
    ready.runner.wait("dev-9")
    ready.client.batches.created.clear()
    ready.runner.build(BUILD)
    assert sent(ready)[0] == [f"w-{ONE}-inc-1", f"w-{ONE}-exc-1"]
    assert "2 of its 4 requests were answered in dev-9" in "\n".join(ready.said)
    taken = runs.load_taken(ready.finder_dir / "runs" / BUILD)
    assert taken is not None
    assert (taken["passed"], taken["read_in"], taken["written_in"]) == (RUN, [RUN], ["dev-9"])
    assert ready.runner.evaluate(BUILD).shown(TWO, 3)


def test_words_asked_for_in_any_other_way_are_not_taken(ready: Rig) -> None:
    ready.runner.submit(
        "dev-9", plain.WRITE, kind="development", trials=[TWO], prompt="plain-v3", effort="high"
    )
    ready.runner.wait("dev-9")
    ready.client.batches.created.clear()
    ready.runner.build(BUILD)
    assert len(sent(ready)[0]) == 4


def test_nothing_is_built_on_a_lock_whose_rehearsal_has_not_met_the_bar(ready: Rig) -> None:
    result = rehearsal.folder(ready.finder_dir, RUN) / rehearsal.RESULT
    result.write_text(json.dumps({"run": RUN, "met": False}))
    with pytest.raises(RunError, match="no rehearsal of this lock has met the bar"):
        ready.runner.build(BUILD)
    result.write_text(json.dumps({"run": RUN, "met": True}))
    path = ready.finder_dir / lock.NAME
    path.write_text(path.read_text() + "# one more word\n")
    with pytest.raises(RunError, match="no rehearsal of this lock has met the bar"):
        ready.runner.build(BUILD)
    assert ready.keys == 0 and sent(ready) == []


def test_the_build_rests_on_committed_files_the_rehearsals_too(ready: Rig) -> None:
    asked: list[Any] = []

    def changed(_root: Path, more: Any = ()) -> list[str]:
        asked.extend(more)
        return ["src/a.py"]

    ready.runner.changed = changed
    with pytest.raises(RunError, match=r"a build reads only committed files.*src/a\.py"):
        ready.runner.build(BUILD)
    assert asked == [f"{FINDER_DIR}/rehearsals/{RUN}", f"{FINDER_DIR}/runs/{RUN}"]
    assert ready.keys == 0


def test_a_dry_run_says_what_is_next_and_asks_nothing(ready: Rig) -> None:
    ready.runner.build(BUILD, dry_run=True)
    said = "\n".join(ready.said)
    assert "4 request(s) of 4 are waiting" in said and "for all that is left of the build" in said
    assert ready.keys == 0 and sent(ready) == []
    assert not (ready.finder_dir / "runs" / BUILD).exists()


def read_balance(rig: Rig, amount: str) -> None:  # noqa: F811
    with rig.ledger.open("a", encoding="utf-8") as file:
        file.write(f"2026-12-28,balance,anthropic,,{amount},Console,read\n")


def test_a_small_balance_makes_more_batches_and_no_question_about_the_console(ready: Rig) -> None:
    read_balance(ready, "0.24")  # half of it holds one trial's reading at its worst, and not two
    ready.runner.build(BUILD)
    assert sent(ready)[-2:] == [[f"r-{TWO}"], [f"r-{ONE}"]]
    assert "Console reading" not in "\n".join(ready.said)


def questions(rig: Rig, answers: list[str]) -> list[str]:  # noqa: F811
    """Each question he is asked, answered in turn; one more than was expected fails."""
    asked: list[str] = []

    def ask(prompt: str) -> str:
        asked.append(prompt)
        return answers.pop(0)

    rig.runner.ask = ask
    return asked


def test_one_yes_covers_a_stage_however_many_batches_it_takes(ready: Rig) -> None:
    read_balance(ready, "0.24")
    asked = questions(ready, ["yes"] * 3)
    ready.runner.build(BUILD)
    assert len(sent(ready)) == 4 and len(asked) == 3
    said = "\n".join(ready.said)
    assert "THIS YES COVERS THE WHOLE READ STAGE" in said
    assert said.count("covered by your yes to the read stage") == 1


def test_a_no_to_a_stage_sends_none_of_it(ready: Rig) -> None:
    read_balance(ready, "0.24")
    questions(ready, ["yes", "yes", "no"])
    with pytest.raises(spend.Declined):
        ready.runner.build(BUILD)
    assert all(not one.startswith("r-") for batch in sent(ready) for one in batch)


def test_a_stage_that_would_pass_its_ceiling_asks_him_again(ready: Rig) -> None:
    read_balance(ready, "0.34")
    answer = ready._answer

    def dearer(custom_id: str, params: dict[str, Any]) -> Any:
        if not custom_id.startswith("r-"):
            return answer(custom_id, params)
        text = json.dumps({"choices": [], "faults": []})
        return succeeded(custom_id, message(text, params["model"], tokens=(1000, 12000)))

    ready._answer = dearer  # type: ignore[method-assign]
    asked = questions(ready, ["yes", "yes", "yes", "no"])
    with pytest.raises(spend.Declined):
        ready.runner.build(BUILD)
    assert len(asked) == 4 and sent(ready)[-1] == [f"r-{TWO}"]
    assert "does not cover this Batch" in "\n".join(ready.said)


def test_a_failed_send_is_never_covered_by_an_earlier_yes(ready: Rig) -> None:
    read_balance(ready, "0.24")
    create = ready.client.batches.create

    def breaks_on_the_second_reading(*, requests: list[dict[str, Any]]) -> Any:
        if requests[0]["custom_id"] == f"r-{ONE}":
            raise ConnectionError("lost")
        return create(requests=requests)

    ready.client.batches.create = breaks_on_the_second_reading  # type: ignore[method-assign]
    questions(ready, ["yes"] * 3)
    with pytest.raises(RunError, match="could not be created"):
        ready.runner.build(BUILD)
    ready.client.batches.create = create  # type: ignore[method-assign]
    asked = questions(ready, ["no"])
    with pytest.raises(spend.Declined):
        ready.runner.build(BUILD)
    assert len(asked) == 1 and "asked for again" in "\n".join(ready.said)


def test_a_balance_that_holds_not_one_request_stops_before_the_yes(ready: Rig) -> None:
    read_balance(ready, "0.10")
    with pytest.raises(spend.SpendRefused, match="not one more request fits"):
        ready.runner.build(BUILD)
    assert all(not one.startswith("r-") for batch in sent(ready) for one in batch)


def test_a_writer_that_loses_too_many_lines_pays_for_no_reader(ready: Rig) -> None:
    answer = ready._answer

    def spoiled(custom_id: str, params: dict[str, Any]) -> Any:
        made = answer(custom_id, params)
        if custom_id != f"w-{ONE}-inc-1":
            return made
        text = json.dumps({"lines": []})
        return succeeded(custom_id, message(text, params["model"], tokens=(1000, 500)))

    ready._answer = spoiled  # type: ignore[method-assign]
    with pytest.raises(RunError, match="no reader is paid for"):
        ready.runner.build(BUILD)
    assert len(sent(ready)) == 1


def test_readers_that_hold_back_far_too_much_stop_the_build(
    ready: Rig, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(build, "ENOUGH_READ", 1)
    read_balance(ready, "0.24")
    ready.faults = [
        {"position": 3, "why": "it says the opposite", "fault": "backwards", "serious": True}
    ]
    with pytest.raises(RunError, match="hold back more than 25 lines in 100"):
        ready.runner.build(BUILD)
    assert sent(ready)[-1] == [f"r-{TWO}"]  # the second trial's was never sent


def test_a_send_that_failed_goes_again_whole_with_a_warning(ready: Rig) -> None:
    create = ready.client.batches.create

    def broken(**_given: Any) -> Any:
        raise ConnectionError("lost")

    ready.client.batches.create = broken  # type: ignore[method-assign]
    with pytest.raises(RunError, match="could not be created"):
        ready.runner.build(BUILD)
    ready.client.batches.create = create  # type: ignore[method-assign]
    ready.runner.build(BUILD)
    assert len(sent(ready)[0]) == 4
    assert "an earlier send of write Batch 1 did not finish" in "\n".join(ready.said)


def test_a_folder_of_a_build_and_its_list_of_what_it_took_go_together(ready: Rig) -> None:
    ready.runner.build(BUILD)
    folder = ready.finder_dir / "runs" / BUILD
    (folder / runs.TAKEN).unlink()
    with pytest.raises(RunError, match=r"taken\.json"):
        runs.check_folder(folder)
    with pytest.raises(RunError, match=r"taken\.json"):
        ready.runner.evaluate(BUILD)


# --- the limits, by themselves ---


RATES = prices.Rates.model_validate({"input": "1", "output": "5"})
Fits = Callable[..., int]


def many(**changes: Any) -> int:
    given: dict[str, Any] = {"cost": Decimal("0.001"), "most": Decimal(9), "room": Decimal(9)}
    counted = [spend.Counted(f"r-{n}", 1000, 16000) for n in range(20)]
    return build.fits(counted, [50] * 20, rates=RATES, **{**given, **changes})


def test_each_limit_cuts_a_batch_by_itself() -> None:
    worst = spend.worst_case([spend.Counted("r", 1000, 16000)], RATES)
    assert many() == 20
    assert many(most=worst * 3) == 3 and many(most=worst * 3 - Decimal("0.0001")) == 2
    # Each costs $0.05 as measured: the reserve of $0.50 is what is left alone, then 1.5 times the cost.
    assert many(room=Decimal("0.60")) == 2 and many(room=Decimal("0.55")) == 1
    assert many(room=Decimal("0.50")) == 0
    assert many(cost=Decimal("0.02"), room=Decimal("1.6")) == 1  # $1.50 fits it once, not twice


def test_the_most_at_once_is_half_the_balance_or_the_nearest_limit(tmp_path: Path) -> None:
    def rows(*text: str) -> list[ledger.Row]:
        path = tmp_path / "ledger.csv"
        path.write_text("\n".join([HEADER, *text]) + "\n", encoding="utf-8")
        return list(ledger.read_rows(path))

    balance = "2026-12-28,balance,anthropic,,4.00,Console,read"
    month = "2026-12-28,month_spend,anthropic,,17.00,Console,read"
    assert build.most_at_once(rows(balance), TODAY) == Decimal(2)
    assert build.most_at_once(rows(balance, month), TODAY) == Decimal("1.5")
    # Last month's figure says nothing of this month's room, and the spend check asks for a new one.
    assert build.most_at_once(rows(balance, month), date(2027, 1, 2)) == Decimal(2)
    assert build.most_at_once(rows(), TODAY) == spend.WORKSPACE_LIMIT


# --- the real files ---


def test_the_real_builds_are_the_first_three_groups_less_what_was_read() -> None:
    wanted = build.published(REAL)
    studies = snapshot.load(snapshot.latest(REAL / "snapshot")).studies
    first, second, third, _ = order.groups(
        studies,
        [
            p.stem
            for p in (REAL / "trials").glob("NCT*.json")
            if b'"lines": null' not in p.read_bytes()
        ],
    )
    assert list(wanted) == [*first, *second, *third]
    passed = build.passed(REAL, (REAL / "runs" / "rehearsal-5" / lock.NAME).read_bytes())
    done = runs.same_words(REAL, passed)
    assert passed == "rehearsal-5" and runs.same_runs(REAL, passed) == [
        "rehearsal-2",
        "rehearsal-5",
    ]
    assert len(done) == 64 and done < set(wanted) and len(wanted) - len(done) == 189
    # The first build had the first two groups; the third was his decision later the same day.
    before = frozenset(runs.load_run(REAL / "runs" / "build-1")["trials"])
    assert before == {*first, *second} - done and before <= runs.built(REAL)
    assert len(third) == 32 and not set(third) & (before | done)
    assert build.in_order([wanted[3], "NCT99999999", wanted[0]], wanted) == [
        *(wanted[0], wanted[3]),
        "NCT99999999",
    ]
