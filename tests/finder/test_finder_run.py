"""The finder's runner against fakes: what it refuses, what it sends after a yes, and what it charges once.

No test sends a request or reads a key. The trials are invented; the prompts are the real ones.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
from anthropic._models import construct_type
from anthropic.types.messages import MessageBatchIndividualResponse

from nightingale_coxcomb import ledger
from nightingale_coxcomb.demo import DEMO_DIR, roles
from nightingale_coxcomb.demo.batchfiles import RunError
from nightingale_coxcomb.finder import FINDER_DIR, cli, plain, report, run, runs
from nightingale_coxcomb.run import spend
from nightingale_coxcomb.run import store as run_store
from nightingale_coxcomb.run.records import GitState
from tests.demo.run_fixtures import HEADER, KEY, message
from tests.fake_backends import FakeAnthropic, errored, expired, succeeded

ROOT = Path(__file__).resolve().parents[2]
TODAY = date(2026, 12, 28)
LEDGER_ROWS = (
    "2026-12-28,balance,anthropic,,8.00,Console,read",
    "2026-12-28,month_spend,anthropic,,8.00,Console,read",
)
ONE, TWO = "NCT90000001", "NCT90000002"
SHOWN = "NCT90000003"
RUN = "dev-1"


def line(position: int, kind: str, section: str, text: str, *lead_ins: int) -> plain.Line:
    return plain.Line(position, kind, section, lead_ins, text, False)


def a_trial(nct_id: str) -> plain.Trial:
    inc, exc = plain.LISTS
    return plain.Trial(
        nct_id,
        "A pretend study",
        ("Pretend illness",),
        (
            line(1, "section_heading", inc, "Inclusion Criteria:"),
            line(2, "lead_in", inc, "Must have one pretend illness of these:"),
            line(3, "rule", inc, "Pretend illness type A", 2),
            line(4, "section_heading", exc, "Exclusion Criteria:"),
            line(5, "rule", exc, "Has another pretend illness"),
        ),
        "a" * 64,
    )


KNOWN = runs.Known((ONE, TWO), {ONE: {2: roles.REQUIREMENT}, TWO: {}, SHOWN: {}})


def load(_folder: Path, nct_ids: Sequence[str]) -> runs.Inputs:
    return runs.Inputs("2026-12-28", {n: a_trial(n) for n in nct_ids}, KNOWN)


def write_text(params: dict[str, Any]) -> str:
    """A reply that passes every check, made from the body that was sent."""
    user = params["messages"][0]["content"]
    asked = re.search(r"each once: ([0-9, ]+)", user)
    assert asked is not None
    lines = []
    for position in asked[1].split(", "):
        text = re.search(rf"^ *\[{position}\] (.*)$", user, re.MULTILINE)
        assert text is not None
        lines.append(
            {
                "position": int(position),
                "starts": " ".join(text[1].split()[:5]),
                "kind": "rule",
                "means": "The child has this pretend thing.",
                "ask": "Does your child have this?",
            }
        )
    return json.dumps({"lines": lines})


def gaps_text(params: dict[str, Any], gone: Sequence[int]) -> str:
    asked = re.search(r"each once: ([0-9, ]+)", params["messages"][0]["content"])
    assert asked is not None
    lines = [
        {
            "position": position,
            "parts": ["the thing"],
            "gone": ["a limit"] if position in gone else [],
            "why": "",
            "serious": position in gone,
        }
        for position in map(int, asked[1].split(", "))
    ]
    return json.dumps({"lines": lines})


@dataclass
class Rig:
    finder_dir: Path
    ledger: Path
    client: FakeAnthropic
    runner: run.Runner = field(default_factory=run.Runner)
    said: list[str] = field(default_factory=list)
    answers: list[str] = field(default_factory=lambda: ["yes"])
    keys: int = 0
    faults: list[dict[str, Any]] = field(default_factory=list)
    gone: tuple[int, ...] = ()  # the positions the second reader finds something serious gone from
    replaced: dict[str, MessageBatchIndividualResponse] = field(default_factory=dict)

    @property
    def folder(self) -> Path:
        return self.finder_dir / "runs" / RUN

    def files(self) -> list[str]:
        return sorted(path.name for path in self.folder.iterdir()) if self.folder.exists() else []

    def charges(self) -> list[list[str]]:
        rows = [row.split(",") for row in self.ledger.read_text().splitlines()]
        return [row for row in rows if row[1] == "charge"]

    def write(self, **given: Any) -> None:
        if not (self.folder / "run.json").exists():
            given = {"kind": "development", "prompt": "plain-v1", **given}
        self.runner.submit(RUN, plain.WRITE, **given)

    def read(self, **given: Any) -> None:
        if not (self.folder / "read.json").exists():
            given = {"prompt": "read-v1", **given}
        self.runner.submit(RUN, plain.READ, **given)

    def collect(self) -> None:
        self.client.batches.status = "ended"
        self.client.batches.result_items = [
            self.replaced.get(sent["custom_id"]) or self._answer(sent["custom_id"], sent["params"])
            for sent in self.client.batches.created[-1]
        ]
        self.runner.collect(RUN)

    def _answer(self, custom_id: str, params: dict[str, Any]) -> MessageBatchIndividualResponse:
        text = (
            write_text(params)
            if custom_id.startswith("w-")
            else gaps_text(params, self.gone)
            if custom_id.startswith("g-")
            else json.dumps({"faults": self.faults if custom_id == f"r-{ONE}" else []})
        )
        return succeeded(custom_id, message(text, params["model"], tokens=(1000, 500)))


@pytest.fixture
def rig(tmp_path: Path) -> Rig:
    finder_dir = tmp_path / "finder"
    shutil.copytree(ROOT / FINDER_DIR / "prompts", finder_dir / "prompts")
    ledger = tmp_path / "ledger.csv"
    ledger.write_text("\n".join([HEADER, *LEDGER_ROWS]) + "\n", encoding="utf-8")
    made = Rig(finder_dir, ledger, FakeAnthropic())

    def getpass(_prompt: str) -> str:
        made.keys += 1
        return KEY

    made.runner = run.Runner(
        environ={},
        getpass=getpass,
        ask=lambda _prompt: made.answers[0],
        say=made.said.append,
        today=lambda: TODAY,
        utc=lambda: "2026-12-28T20:00:00Z",
        sleep=lambda _seconds: None,
        make_client=lambda _key: made.client,  # type: ignore[arg-type,return-value]
        root=tmp_path,
        ledger_path=ledger,
        prices_path=ROOT / "benchmark/prices.toml",
        git=lambda: GitState("d" * 40, True),
        finder_dir=finder_dir,
        inputs=load,
    )
    return made


# --- before anything is paid for --------------------------------------------------------------


def test_a_dry_run_asks_no_key_and_writes_nothing(rig: Rig) -> None:
    rig.write(dry_run=True)
    said = "\n".join(rig.said)
    assert "4 request(s) of 4, 6 lines, to claude-haiku-5-5, effort medium" in said
    assert f"w-{ONE}-inc-1" in said and '"json_schema"' in said
    assert rig.keys == 0 and rig.files() == [] and rig.client.batches.created == []


@pytest.mark.parametrize("typed", ["Yes", "y", ""])
def test_anything_but_yes_sends_nothing_and_writes_nothing(rig: Rig, typed: str) -> None:
    rig.answers = [typed]
    with pytest.raises(spend.Declined):
        rig.write()
    assert rig.client.batches.created == [] and rig.files() == [] and rig.charges() == []


def test_a_key_in_the_environment_is_refused_before_anything_is_read(rig: Rig) -> None:
    rig.runner.environ = {"ANTHROPIC_API_KEY": ""}
    with pytest.raises(spend.SpendRefused, match="ANTHROPIC_API_KEY"):
        rig.write()
    with pytest.raises(spend.SpendRefused, match="ANTHROPIC_API_KEY"):
        rig.read()
    with pytest.raises(spend.SpendRefused, match="ANTHROPIC_API_KEY"):
        rig.runner.collect(RUN)
    assert rig.keys == 0


def test_a_trial_beside_a_story_is_refused_and_no_flag_lets_it_in(rig: Rig) -> None:
    with pytest.raises(RunError, match=f"development trials only; {SHOWN}"):
        rig.write(trials=[ONE, SHOWN])
    with pytest.raises(RunError, match="needs --kind"):
        rig.write(kind="practice")
    with pytest.raises(plain.PlainError, match=r"lock\.toml"):
        rig.write(kind="build", prompt=None)
    with pytest.raises(plain.PlainError, match=r"lock\.toml"):
        rig.write(kind="rehearsal", prompt=None)  # nothing is locked here
    assert rig.keys == 0


def test_the_ledgers_room_for_line_8_is_checked_by_the_worst_case(rig: Rig) -> None:
    spent = ledger.CAPS["8"] - Decimal("0.001")
    full = f"2026-12-28,charge,anthropic,8,{spent},runner,nearly all of it"
    rig.ledger.write_text("\n".join([HEADER, full, *LEDGER_ROWS]) + "\n", encoding="utf-8")
    with pytest.raises(spend.SpendRefused, match="over line 8's room"):
        rig.write()
    assert rig.client.batches.created == [] and rig.files() == []


# --- a whole round ------------------------------------------------------------------------------


def test_a_round_is_written_read_and_charged_once_each_to_line_8(rig: Rig) -> None:
    rig.write(limit=2)
    assert rig.files() == ["run.json", "write-1.batch.json", "write-1.requests.json"]
    with pytest.raises(RunError, match="has not been collected"):
        rig.write()
    rig.collect()
    rig.collect()  # nothing is open: no second charge
    assert [(row[3], row[4]) for row in rig.charges()] == [("8", "0.01")]

    # One trial is written whole, so it alone can be read.
    rig.read()
    assert "1 trial(s) are not written yet and are left out" in "\n".join(rig.said)
    sent = rig.client.batches.created[-1]
    assert [r["custom_id"] for r in sent] == [f"r-{ONE}"]
    assert sent[0]["params"]["model"] == "claude-sonnet-5-6"
    assert sent[0]["params"]["output_config"]["effort"] == "low"
    rig.faults = [{"position": 3, "why": "Turned round.", "fault": "backwards", "serious": True}]
    rig.collect()

    rig.write()  # the other trial's two lists, and only they
    assert [r["custom_id"] for r in rig.client.batches.created[-1]] == [
        f"w-{TWO}-inc-1",
        f"w-{TWO}-exc-1",
    ]
    rig.collect()
    rig.read()
    assert [r["custom_id"] for r in rig.client.batches.created[-1]] == [f"r-{TWO}"]
    rig.collect()
    assert len(rig.charges()) == 4

    found = rig.runner.evaluate(RUN)
    assert not found.shown(ONE, 3) and found.shown(ONE, 2) and found.shown(ONE, 5)
    assert all(found.shown(TWO, position) for position in (2, 3, 5))
    rig.said.clear()
    rig.write()
    rig.read()
    assert all("nothing to send" in said for said in rig.said) and len(rig.said) == 2
    runs.check_folder(rig.folder)


@pytest.mark.filterwarnings("ignore:Pydantic serializer warnings")
def test_a_trial_that_was_not_read_shows_nothing(rig: Rig) -> None:
    rig.write()
    rig.collect()
    assert not any(rig.runner.evaluate(RUN).shown(ONE, position) for position in (2, 3, 5))
    # Billed, and nothing usable in it. The installed SDK does not list this stop reason, so it is made as the
    # client makes it, which refuses nothing; the warning is that the word is new to it.
    cut = message("", "claude-sonnet-5-6", stop="schema_enforcement_failed")
    raw = {"custom_id": f"r-{ONE}", "result": {"type": "succeeded", "message": cut}}
    rig.replaced = {f"r-{ONE}": construct_type(value=raw, type_=MessageBatchIndividualResponse)}  # type: ignore[dict-item]
    rig.read()
    rig.collect()
    found = rig.runner.evaluate(RUN)
    assert "schema_enforcement_failed" in str(found.read[ONE].failure) and not found.shown(ONE, 3)
    assert len(rig.charges()) == 2  # it was billed, so it is charged
    assert found.shown(TWO, 3)


def test_a_request_that_was_never_answered_goes_again_and_one_that_is_our_fault_stops(
    rig: Rig,
) -> None:
    first = f"w-{ONE}-inc-1"
    rig.replaced = {first: expired(first)}
    rig.write()
    rig.collect()
    assert ONE not in rig.runner.evaluate(RUN).written
    rig.write()
    assert [r["custom_id"] for r in rig.client.batches.created[-1]] == [first]
    rig.replaced = {first: errored(first, "invalid_request_error")}
    with pytest.raises(RunError, match="our request or our account"):
        rig.collect()
    with pytest.raises(RunError, match="sends nothing more"):
        rig.write()


def test_what_a_run_pins_is_never_changed(rig: Rig) -> None:
    rig.write(limit=1)
    rig.collect()
    for given in ({"effort": "low"}, {"max_tokens": 5}, {"prompt": "plain-v2"}, {"trials": [ONE]}):
        with pytest.raises(RunError, match="pins"):
            rig.write(**given)
    prompt = rig.finder_dir / "prompts" / "plain-v1" / "system.txt"
    prompt.write_text(prompt.read_text() + "One more rule.\n")
    with pytest.raises(RunError, match="has changed since the run pinned it"):
        rig.write()


def test_nothing_can_be_read_before_it_is_written(rig: Rig) -> None:
    with pytest.raises(RunError, match="send the write stage first"):
        rig.read()


@pytest.mark.parametrize("name", ["write-1.replies.jsonl", "write-1.collected.json"])
def test_a_collect_that_was_cut_short_is_finished_and_charged_once(
    rig: Rig, monkeypatch: pytest.MonkeyPatch, name: str
) -> None:
    rig.write()
    real = run_store.write_once

    def killed(path: Path, data: bytes) -> None:
        if path.name == name:
            raise KeyboardInterrupt
        real(path, data)

    monkeypatch.setattr(run_store, "write_once", killed)
    with pytest.raises(KeyboardInterrupt):
        rig.collect()
    monkeypatch.undo()
    rig.collect()
    assert len(rig.charges()) == 1 and "write-1.collected.json" in rig.files()


def test_a_run_folder_with_a_strange_file_or_a_changed_body_is_refused(rig: Rig) -> None:
    rig.write()
    rig.collect()
    path = rig.folder / "write-1.requests.json"
    path.chmod(0o644)
    path.write_text(path.read_text().replace("A pretend study", "Another study", 1))
    with pytest.raises(RunError, match="does not match its SHA-256"):
        runs.check_folder(rig.folder)
    (rig.folder / "judgment-1.requests.json").write_text("{}")
    with pytest.raises(RunError, match="not a file of a run"):
        runs.check_folder(rig.folder)


def test_a_runs_words_can_be_read_again_and_are_not_paid_for_again(rig: Rig) -> None:
    rig.write()
    rig.collect()
    rig.read()
    rig.collect()
    rig.runner.submit("again", plain.READ, prompt="read-v2", words_from=RUN)
    sent = rig.client.batches.created[-1]
    assert [r["custom_id"] for r in sent] == [f"r-{ONE}", f"r-{TWO}"]
    rig.client.batches.result_items = [rig._answer(r["custom_id"], r["params"]) for r in sent]
    rig.runner.collect("again")
    assert len(rig.charges()) == 3  # one writing and two readings
    found = rig.runner.evaluate("again")
    assert found.written == rig.runner.evaluate(RUN).written and found.shown(TWO, 3)
    folder = rig.finder_dir / "runs" / "again"
    runs.check_folder(folder)
    assert f"The words are {RUN}'s" in report.write_report(rig.finder_dir, found).read_text()

    path = folder / "write-1.batch.json"
    path.chmod(0o644)
    path.write_bytes(path.read_bytes() + b"\n")
    with pytest.raises(RunError, match=f"is not {RUN}'s"):
        runs.check_folder(folder)


def test_the_second_reader_withholds_what_it_finds_gone_and_is_charged_to_line_8(rig: Rig) -> None:
    rig.write()
    rig.collect()
    rig.gone = (3,)
    rig.runner.submit(RUN, plain.GAPS, prompt="gaps-v1")
    sent = rig.client.batches.created[-1]
    assert {r["custom_id"] for r in sent} == {
        f"g-{n}-{s}-1" for n in (ONE, TWO) for s in ("inc", "exc")
    }
    assert sent[0]["params"]["model"] == "claude-haiku-5-5"
    assert not rig.runner.evaluate(RUN).shown(ONE, 2)  # sent, and not back yet
    rig.collect()
    rig.read()
    rig.collect()
    found = rig.runner.evaluate(RUN)
    assert found.shown(ONE, 2) and not found.shown(ONE, 3) and not found.shown(TWO, 3)
    assert [row[3] for row in rig.charges()] == ["8", "8", "8"]
    runs.check_folder(rig.folder)
    assert "gone, SERIOUS: a limit" in report.render(found)
    assert "gone, SERIOUS" not in report.render(found, blind=True)


def test_mistakes_can_be_planted_in_a_development_run_before_anyone_reads_it(rig: Rig) -> None:
    rig.write()
    rig.collect()
    own = rig.runner.evaluate(RUN).written[ONE][3]
    line = {
        **{"nct_id": ONE, "position": 3, "kind": "wider", "means": "The child has something."},
        **{"ask": own.ask, "was_means": own.means, "was_ask": own.ask},
    }
    path = rig.finder_dir / "omissions.json"
    path.write_text(json.dumps({"schema_version": 1, "run": "gap-1", "lines": [line]}))
    rig.runner.submit("gap-1", plain.GAPS, prompt="gaps-v1", words_from=RUN, planted=path)
    first = rig.client.batches.created[-1][0]["params"]["messages"][0]["content"]
    assert "MEANS: The child has something." in first
    rig.client.batches.status = "ended"
    rig.client.batches.result_items = [
        rig._answer(r["custom_id"], r["params"]) for r in rig.client.batches.created[-1]
    ]
    rig.runner.collect("gap-1")
    found = rig.runner.evaluate("gap-1")
    assert not found.shown(ONE, 3) and [plant.key for plant in found.plants] == [(ONE, 3)]
    # The first reader is sent the same words, and no others can be planted now.
    with pytest.raises(RunError, match="mistakes go in before that"):
        rig.runner.submit("gap-1", plain.READ, prompt="read-v4", planted=path)
    rig.runner.submit("gap-1", plain.READ, prompt="read-v4")
    sent = rig.client.batches.created[-1][0]["params"]["messages"][0]["content"]
    assert "MEANS: The child has something." in sent


# --- waiting, and a whole round in one command ----------------------------------------------------


def _ends_after(rig: Rig, polls: int, broken: int = 0) -> list[float]:
    """The open Batch ends at the ``polls``-th look; the first ``broken`` looks cannot reach it."""
    slept: list[float] = []
    since: list[int] = [
        0,
        0,
    ]  # the Batches made when this one was first waited for, and the looks at it

    def sleep(seconds: float) -> None:
        if seconds != run.WAIT_SECONDS:
            return  # the pauses between free counts
        slept.append(seconds)
        made = len(rig.client.batches.created)
        since[1] = 1 if made != since[0] else since[1] + 1
        since[0] = made
        rig.client.batches.status = "ended" if since[1] >= polls else "in_progress"
        rig.client.batches.result_items = [
            rig._answer(sent["custom_id"], sent["params"])
            for sent in rig.client.batches.created[-1]
        ]

    rig.runner.sleep = sleep
    if broken:
        real, left = rig.client.batches.retrieve, [broken]

        def retrieve(batch_id: str) -> Any:
            if left[0]:
                left[0] -= 1
                raise ConnectionError("no network")
            return real(batch_id)

        rig.client.batches.retrieve = retrieve  # type: ignore[method-assign]
    return slept


def test_a_round_asks_for_the_key_once_and_for_a_yes_before_each_batch(rig: Rig) -> None:
    asked: list[str] = []
    rig.runner.ask = lambda prompt: asked.append(prompt) or "yes"  # type: ignore[func-returns-value]
    slept = _ends_after(rig, 3)
    rig.runner.round(RUN, kind="development", writer="plain-v1", reader="read-v1")
    assert rig.keys == 1 and len(asked) == 2 and len(slept) == 6
    assert len(rig.charges()) == 2
    assert rig.runner.evaluate(RUN).shown(TWO, 3)


def test_a_no_to_the_reader_keeps_what_the_writer_wrote(rig: Rig) -> None:
    said = ["yes", "no"]
    rig.runner.ask = lambda _prompt: said.pop(0)
    _ends_after(rig, 1)
    with pytest.raises(spend.Declined):
        rig.runner.round(RUN, kind="development", writer="plain-v1", reader="read-v1")
    found = rig.runner.evaluate(RUN)
    assert len(found.written) == 2 and not found.read and len(rig.charges()) == 1


def test_waiting_outlasts_a_lost_connection_and_gives_up_on_a_dead_one(rig: Rig) -> None:
    _ends_after(rig, 1, broken=run.MAX_UNREACHABLE - 1)
    rig.write(wait=True)
    assert len(rig.charges()) == 1

    _ends_after(rig, 1, broken=run.MAX_UNREACHABLE)
    with pytest.raises(RunError, match="could not be read"):
        rig.read(wait=True)
    rig.runner.collect(RUN)  # nothing was lost
    assert len(rig.charges()) == 2


def test_a_batch_that_takes_all_day_is_left_open_and_can_be_collected(
    rig: Rig, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(run, "MAX_WAITS", 2)
    _ends_after(rig, 9)
    with pytest.raises(RunError, match="Nothing is lost"):
        rig.write(wait=True)
    rig.collect()
    assert len(rig.charges()) == 1


# --- the report, the commands, and what is opened -------------------------------------------------


def test_the_report_names_the_kinds_that_differ_the_faults_and_the_money(rig: Rig) -> None:
    rig.write()
    rig.collect()
    rig.faults = [{"position": 3, "why": "Turned round.", "fault": "backwards", "serious": False}]
    rig.read()
    rig.collect()
    path = report.write_report(rig.finder_dir, rig.runner.evaluate(RUN))
    text = path.read_text()
    # Phase 5 calls TWO's opening line an introduction, and ONE's a requirement, which is a rule.
    assert f"{TWO} [2] (inclusion): rule, and Phase 5 said introduction" in text
    assert f"{ONE} [2] (inclusion): rule" not in text
    assert "reader, SERIOUS, backwards: Turned round." in text
    assert "- Lines: 6; failed a check: 0; plain words that would be shown: 5" in text
    # 4 calls at 1,000 in and 500 out: 4 x (0.05 + 0.125) / 1000.
    assert "Writer: $0.0007 for 6 lines" in text


def test_a_blind_report_says_nothing_of_what_the_reader_found(rig: Rig) -> None:
    rig.write()
    rig.collect()
    rig.faults = [{"position": 3, "why": "Turned round.", "fault": "backwards", "serious": True}]
    rig.read()
    rig.collect()
    text = report.write_report(rig.finder_dir, rig.runner.evaluate(RUN), blind=True).read_text()
    assert report.BLIND in text and "The child has this pretend thing." in text
    assert "Turned round" not in text and "backwards" not in text and "SERIOUS" not in text
    assert "would be shown: (left out)" in text


def test_the_commands_reach_the_runner_and_a_refusal_is_one_line(
    rig: Rig, capsys: pytest.CaptureFixture[str]
) -> None:
    send = ["write", "--run", RUN, "--kind", "development", "--prompt", "plain-v1", "--limit", "2"]
    assert cli.main([*send, "--dry-run"], rig.runner) == 0 and rig.keys == 0
    assert cli.main(send, rig.runner) == 0
    assert len(rig.client.batches.created[-1]) == 2
    assert cli.main(send, rig.runner) == 1
    assert "has not been collected" in capsys.readouterr().err


def test_the_known_kinds_are_phase_5s_and_its_eight_trials_are_the_ones() -> None:
    known = runs.load_known(ROOT / DEMO_DIR / "roles.json")
    assert known.development == roles.development_trials(ROOT / DEMO_DIR)
    assert len(known.development) == 8 and len(known.listed) == 40


WATCH = """
import sys
from pathlib import Path
from nightingale_coxcomb.finder import cli
root = Path.cwd().resolve()
seen = set()
def hook(event, args):
    if event == "open" and isinstance(args[0], str):
        path = Path(args[0]).resolve()
        if path.is_relative_to(root):
            seen.add(path.relative_to(root).as_posix())
sys.addaudithook(hook)
code = cli.main(["write", "--run", "never", "--kind", "development", "--prompt", "plain-v1", "--dry-run"])
Path(sys.argv[1]).write_text("\\n".join(sorted(seen)))
sys.exit(code)
"""


def test_a_real_run_opens_no_story_no_test_patient_and_nothing_of_scratch(tmp_path: Path) -> None:
    """A dry run over the real eight trials, with every file it opens written down (§9.6)."""
    out = tmp_path / "opened.txt"
    done = subprocess.run(
        [sys.executable, "-c", WATCH, str(out)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert done.returncode == 0, done.stderr
    assert "21 request(s) of 21, 275 lines" in done.stdout
    allowed = re.compile(
        r"demo/finder/(?:snapshot|trials|prompts)/.*|demo/finder/kinds-[2-5]\.json|demo/roles\.json"
        r"|benchmark/prices\.toml|docs/spend-ledger\.csv|src/.*\.pyc?|\.venv/.*|\.git/.*"
    )
    opened = out.read_text().splitlines()
    assert [path for path in opened if not allowed.fullmatch(path)] == []
    assert sum(path.startswith("demo/finder/trials/") for path in opened) == 8
