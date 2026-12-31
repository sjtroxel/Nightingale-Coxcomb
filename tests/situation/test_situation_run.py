"""The runner of the situation measurement against fakes: what it refuses, sends after a yes, and charges.

No test sends a request or reads a key. The requests are invented.
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest

from nightingale_coxcomb import ledger
from nightingale_coxcomb.demo.batchfiles import RunError
from nightingale_coxcomb.run import prices as pricing
from nightingale_coxcomb.run import spend
from nightingale_coxcomb.run.records import GitState
from nightingale_coxcomb.situation import SituationError, run, runs
from tests.demo.run_fixtures import HEADER, KEY, message
from tests.fake_backends import FakeAnthropic, errored, expired, succeeded

ROOT = Path(__file__).resolve().parents[2]
TODAY = date(2026, 12, 30)
MODEL = "claude-haiku-5-5"
LEDGER_ROWS = (
    "2026-12-28,balance,anthropic,,8.00,Console,read",
    "2026-12-28,month_spend,anthropic,,8.00,Console,read",
)


def a_request(request_id: str, effort: str = "low") -> dict[str, Any]:
    case = request_id.rsplit("-", 1)[0]
    return {
        "id": request_id,
        "case": case,
        "nct": "NCT90000001",
        "effort": effort,
        "rules": [2, 3],
        "sentences": ["He is six. ", "It came back."],
        "body": {
            "model": MODEL,
            "max_tokens": 8000,
            "inference_geo": "us",
            "system": "Put sentences beside rules.",
            "messages": [{"role": "user", "content": f"Made up, {case}."}],
            "output_config": {"effort": effort, "format": {"type": "json_schema", "schema": {}}},
        },
    }


@dataclass
class Rig:
    root: Path
    ledger: Path
    client: FakeAnthropic
    runner: run.Runner = field(default_factory=run.Runner)
    said: list[str] = field(default_factory=list)
    answers: list[str] = field(default_factory=lambda: ["yes"])
    changed: list[str] = field(default_factory=list)
    keys: int = 0
    replaced: dict[str, Any] = field(default_factory=dict)

    @property
    def folder(self) -> Path:
        return self.root / "runs/dev-1"

    def write(self, requests: Sequence[dict[str, Any]] | None = None, **over: Any) -> None:
        raw = {
            "schema_version": 1,
            "form": runs.FORM,
            "run": "dev-1",
            "sets": ["development"],
            "prompt": "pair-v1",
            "prompt_sha256": "a" * 64,
            "model": MODEL,
            "efforts": ["low"],
            "requests": requests or [a_request("d01-low"), a_request("d02-low")],
            **over,
        }
        path = self.root / "requests/dev-1.json"
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps(raw), encoding="utf-8")

    def files(self) -> list[str]:
        return sorted(p.name for p in self.folder.iterdir()) if self.folder.exists() else []

    def charges(self) -> list[list[str]]:
        rows = [row.split(",") for row in self.ledger.read_text().splitlines()]
        return [row for row in rows if row[1] == "charge"]

    def end(self) -> None:
        self.client.batches.status = "ended"
        self.client.batches.result_items = [
            self.replaced.get(sent["custom_id"])
            or succeeded(sent["custom_id"], message('{"rules": []}', MODEL, tokens=(9000, 4000)))
            for sent in self.client.batches.created[-1]
        ]


@pytest.fixture
def rig(tmp_path: Path) -> Rig:
    path = tmp_path / "ledger.csv"
    path.write_text("\n".join([HEADER, *LEDGER_ROWS]) + "\n", encoding="utf-8")
    root = tmp_path / "situation"
    root.mkdir()
    made = Rig(root, path, FakeAnthropic())

    def getpass(_prompt: str) -> str:
        made.keys += 1
        return KEY

    made.runner = run.Runner(
        environ={},
        getpass=getpass,
        ask=lambda _prompt: made.answers[0],
        say=made.said.append,
        today=lambda: TODAY,
        utc=lambda: "2026-12-30T21:00:00Z",
        sleep=lambda _seconds: None,
        make_client=lambda _key: made.client,  # type: ignore[arg-type,return-value]
        root=tmp_path,
        ledger_path=path,
        prices_path=ROOT / "benchmark/prices.toml",
        git=lambda: GitState("d" * 40, True),
        situation_dir=root,
        changed=lambda _root, _paths: made.changed,
    )
    made.write()
    return made


def test_a_dry_run_asks_no_key_and_writes_nothing(rig: Rig) -> None:
    rig.changed = ["src/anything.py"]  # it says what it would cost before anything is committed
    rig.runner.send("dev-1", dry_run=True)
    said = "\n".join(rig.said)
    assert "2 request(s), prompt pair-v1, to claude-haiku-5-5, effort low" in said
    assert "line 9 has $2.00" in said and "Nothing was counted, asked or sent" in said
    assert rig.keys == 0 and rig.files() == [] and rig.client.batches.created == []


@pytest.mark.parametrize("typed", ["Yes", "y", ""])
def test_anything_but_yes_sends_nothing_and_writes_nothing(rig: Rig, typed: str) -> None:
    rig.answers = [typed]
    with pytest.raises(spend.Declined):
        rig.runner.send("dev-1")
    assert rig.client.batches.created == [] and rig.files() == [] and rig.charges() == []


def test_a_run_reads_only_committed_files_but_its_own_replies(rig: Rig) -> None:
    rig.changed = ["web/src/situation/request.ts"]
    with pytest.raises(RunError, match=r"differ from HEAD .*request\.ts"):
        rig.runner.send("dev-1")
    rig.changed = ["demo/situation/runs/dev-2/run.json"]
    with pytest.raises(RunError, match="dev-2"):
        rig.runner.send("dev-1")
    assert rig.keys == 0
    # dev-2 is known now, and is development: what it came to changes nothing that is sent. A try's would.
    raw = json.loads((rig.root / "requests/dev-1.json").read_text())
    for sets, refused in ((["b"], True), (["development"], False)):
        other = json.dumps({**raw, "run": "dev-2", "sets": sets})
        (rig.root / "requests/dev-2.json").write_text(other)
        if refused:
            with pytest.raises(RunError, match="dev-2"):
                rig.runner.send("dev-1")
    rig.changed.append("demo/situation/runs/dev-1/run.json")
    rig.runner.send("dev-1")
    assert len(rig.client.batches.created) == 1


@pytest.mark.parametrize("name", ["a", "b", "reserve"])
def test_a_set_of_the_measurement_is_never_sent_without_a_lock(rig: Rig, name: str) -> None:
    rig.write(sets=["development", name])
    for dry_run in (True, False):
        with pytest.raises(SituationError, match="there is no lock yet"):
            rig.runner.send("dev-1", dry_run=dry_run)
    assert rig.keys == 0


def test_a_key_in_the_environment_is_refused(rig: Rig) -> None:
    rig.runner.environ = {"ANTHROPIC_API_KEY": ""}
    for step in (rig.runner.send, rig.runner.collect):
        with pytest.raises(spend.SpendRefused, match="ANTHROPIC_API_KEY"):
            step("dev-1")


def test_line_9_is_checked_by_the_worst_case(rig: Rig) -> None:
    full = f"2026-12-28,charge,anthropic,9,{ledger.CAPS['9'] - Decimal('0.001')},runner,all of it"
    rig.ledger.write_text("\n".join([HEADER, full, *LEDGER_ROWS]) + "\n", encoding="utf-8")
    with pytest.raises(spend.SpendRefused, match="over line 9's room"):
        rig.runner.send("dev-1")
    assert rig.client.batches.created == [] and rig.files() == []


def test_what_is_written_is_sent_as_it_stands_and_charged_once_at_the_dearer_price(
    rig: Rig,
) -> None:
    rig.runner.send("dev-1")
    (sent,) = rig.client.batches.created
    wanted = json.loads((rig.root / "requests/dev-1.json").read_text())["requests"]
    assert [json.dumps(one["params"]) for one in sent] == [json.dumps(r["body"]) for r in wanted]
    assert all("inference_geo" not in counted for counted in rig.client.counted)
    with pytest.raises(RunError, match="a Batch is open"):
        rig.runner.send("dev-1")
    rig.end()
    rig.runner.collect("dev-1")
    rig.runner.collect("dev-1")  # nothing is open: no second charge
    # 2 x (9000 x 0.055 + 4000 x 0.275) / 1,000,000 = 0.00319, rounded up to the cent
    assert [(row[3], row[4]) for row in rig.charges()] == [("9", "0.01")]
    batch = json.loads((rig.folder / "beside-1.batch.json").read_text())
    assert batch["prices"]["prices"]["batch"] == {"input": "0.055", "output": "0.275"}
    rig.runner.send("dev-1")
    assert rig.said[-1] == "nothing to send: every request has its outcome"


def test_a_request_with_no_answer_goes_again_and_a_refused_one_stops_the_run(rig: Rig) -> None:
    rig.runner.send("dev-1")
    rig.replaced = {"d02-low": expired("d02-low")}
    rig.end()
    rig.runner.collect("dev-1")
    rig.runner.send("dev-1")
    assert [one["custom_id"] for one in rig.client.batches.created[-1]] == ["d02-low"]
    rig.replaced = {"d02-low": errored("d02-low", "invalid_request_error")}
    rig.end()
    with pytest.raises(RunError, match="our request or our account"):
        rig.runner.collect("dev-1")
    with pytest.raises(RunError, match="a person looks"):
        rig.runner.send("dev-1")


def test_a_run_that_was_started_never_changes_its_requests(rig: Rig) -> None:
    rig.runner.send("dev-1")
    rig.write([a_request("d01-low")])
    for step in (rig.runner.send, rig.runner.collect):
        with pytest.raises(RunError, match="a change is a new run"):
            step("dev-1")


def test_a_request_that_is_not_as_the_file_says_is_refused(rig: Rig) -> None:
    def refused(match: str, **over: Any) -> None:
        one = a_request("d01-low")
        one["body"].update(over)
        rig.write([one])
        with pytest.raises(RunError, match=match):
            rig.runner.send("dev-1")

    refused("does not ask for what the file says", inference_geo="global")
    refused("does not ask for", output_config={"effort": "high"})
    refused("is not a request this runner sends", model="claude-opus-5-6")
    refused("is not a request this runner sends", tools=[])
    rig.write([a_request("d01-low"), a_request("d01-low")])
    with pytest.raises(RunError, match="one twice"):
        rig.runner.send("dev-1")
    rig.write(model="claude-opus-5-6")
    with pytest.raises(RunError, match="no plan names the model"):
        rig.runner.send("dev-1")


def test_the_dearer_price_is_a_tenth_more_and_of_that_model_only() -> None:
    prices = pricing.load_prices(ROOT / "benchmark/prices.toml", today=TODAY)
    raised = run.us_prices(prices, MODEL)
    assert raised.rates(MODEL, "standard").output == Decimal("0.55")
    assert raised.rates(MODEL, "batch").input == Decimal("0.055")
    with pytest.raises(pricing.PriceError):
        raised.for_model("claude-sonnet-5-6")


def test_replies_count_only_when_all_of_them_were_read(rig: Rig) -> None:
    rig.runner.send("dev-1")
    rig.end()
    rig.runner.collect("dev-1")
    asked = rig.runner.asked("dev-1")
    with pytest.raises(RunError, match="not read yet"):
        runs.load_replies(rig.folder, asked)
    one = {"beside": [[2, [1]]], "stop": "end_turn"}
    read = {"schema_version": 1, "run": "dev-1", "replies": {"d01-low": one}}
    path = rig.folder / "read.json"
    path.write_text(json.dumps(read))
    with pytest.raises(RunError, match="not a reading of all"):
        runs.load_replies(rig.folder, asked)
    read["replies"]["d02-low"] = {"beside": None, "stop": "refusal"}  # type: ignore[index]
    path.write_text(json.dumps(read))
    replies = runs.load_replies(rig.folder, asked)
    assert replies["d01-low"].beside == {2: frozenset({1})} and replies["d02-low"].beside is None
    assert replies["d01-low"].output_tokens == 4000
