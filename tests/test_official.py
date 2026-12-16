"""The official send path (Phase 3 IMPLEMENTATION doc §6, §9; D1, D2, D6), end to end on fakes.

On a synthetic locked checkout in ``tmp_path`` (``tests/lock_tree.py``): 210 made-up test calls, the real
settings file, a committed ledger, and a stand-in ``assemble.py`` frozen by a scoring lock. The Anthropic
client and Ollama are fakes; no test sends anything, asks for a real key or touches the real ledger.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest

from nightingale_coxcomb import assemble, ledger
from nightingale_coxcomb.run import (
    backends,
    cli,
    gate,
    lock,
    lock_scoring,
    official,
    record_checks,
    spend,
    store,
)
from nightingale_coxcomb.run import prices as pricing
from nightingale_coxcomb.run.records import BatchRecord, git_state, load
from tests import lock_tree
from tests.fake_backends import (
    FakeAnthropic,
    FakeOllama,
    as_client,
    ollama_ok,
    status_error,
    succeeded,
)
from tests.lock_tree import put
from tests.runs import anthropic_message

ROOT = lock_tree.ROOT
TODAY = date(2026, 12, 15)
PILOT_SUMMARY = ROOT / "docs/phases/evidence/phase-2.5/pilot-summary.json"
LEDGER = "docs/spend-ledger.csv"
LEDGER_TEXT = (
    "date,kind,provider,line,amount_usd,source,note\n"
    "2026-12-15,balance,anthropic,,19.00,Console,a test balance\n"
    "2026-12-15,month_spend,anthropic,,0.00,Console,a test month\n"
)
ASSEMBLE = "src/nightingale_coxcomb/assemble.py"
IDS = lock_tree.request_ids()


# --- the rig ------------------------------------------------------------------------------------


@dataclass
class Rig:
    root: Path
    runner: cli.Runner
    client: FakeAnthropic
    asked: list[str] = field(default_factory=list)
    said: list[str] = field(default_factory=list)
    slept: list[float] = field(default_factory=list)

    def run(self, *argv: str) -> int:
        return cli.main(list(argv), runner=self.runner)

    @property
    def screen(self) -> str:
        return "\n".join(self.said)

    def folder(self, run_id: str) -> Path:
        return self.root / official.OFFICIAL_RUNS / run_id

    def rows(self) -> list[ledger.Row]:
        return ledger.read_rows(self.root / LEDGER)


def tree(tmp_path: Path, *, scoring: bool = True) -> Path:
    root = lock_tree.build(tmp_path / "tree")
    put(root, LEDGER, LEDGER_TEXT)
    put(root, ASSEMBLE, "x = 'the scoring assembly, a stand-in'\n")
    lock_tree.commit_all(root, "ledger and assembly")
    lock.write(root)
    lock_tree.commit_all(root, "the lock")
    if scoring:
        lock_scoring.write(root)
        lock_tree.commit_all(root, "the scoring lock")
    models_check(root)
    return root


MODELS_CHECK = f"docs/phases/evidence/phase-3/models-check-{TODAY.isoformat()}.json"


def models_check(root: Path, lifecycle: str = "active") -> None:
    """Today's models check (F9), untracked, as `models-check --out` writes it."""
    models = [{"id": m, "lifecycle": lifecycle} for m in cli.CLAUDE_MODEL_IDS]
    put(root, MODELS_CHECK, json.dumps({"checked_on": TODAY.isoformat(), "models": models}))


def a_rig(root: Path, *, answer: str = "yes") -> Rig:
    client = FakeAnthropic()
    rig = Rig(root, cli.Runner(), client)
    rig_sleeps: list[float] = []

    def asked(prompt: str) -> str:
        rig.asked.append(prompt)
        return answer

    def make_client(_key: str) -> backends.Client:
        return as_client(client)

    rig.runner = cli.Runner(
        root=root,
        getpass=asked,
        ask=asked,
        say=rig.said.append,
        make_client=make_client,
        http=FakeOllama(),
        environ={},
        today=lambda: TODAY,
        ledger_path=root / LEDGER,
        prices_path=ROOT / pricing.PRICES,
        pilot_summary_out=PILOT_SUMMARY,
        git=lambda: git_state(root),
        runs_base=root / "benchmark/runs/dev",
        sleep=rig_sleeps.append,
    )
    rig.slept = rig_sleeps
    return rig


def collect_all(rig: Rig, run_id: str, model: str, ids: list[str] | None = None) -> None:
    """End the open Batch with a reply from ``model`` for each of ``ids`` (default: the Batch's own)."""
    folder = rig.folder(run_id)
    numbers = sorted(
        int(p.name.split("-")[1].split(".")[0])
        for p in folder.glob("batch-*.json")
        if "collected" not in p.name
    )
    batch = load(BatchRecord, (folder / f"batch-{numbers[-1]}.json").read_bytes())
    message = {**anthropic_message("{}"), "model": model}
    rig.client.batches.status = "ended"
    rig.client.batches.result_items = [succeeded(i, message) for i in (ids or batch.request_ids)]
    assert rig.run("official-collect", "--run", run_id) == cli.EXIT_OK, rig.screen


# --- the run set and its parts (unit) ----------------------------------------------------------------


def test_the_run_set_is_fixed_and_the_claude_order_is_cheapest_first() -> None:
    assert [spec.run_id for spec in official.OFFICIAL] == [
        "eval-v1-base",
        "eval-v1-probe",
        "eval-v1-haiku",
        "eval-v1-sonnet",
        "eval-v1-opus",
        *(f"eval-v1-haiku-run{n}" for n in range(2, 6)),
    ]
    assert official.CLAUDE_ORDER[:4] == (
        ("eval-v1-haiku", 1),
        ("eval-v1-sonnet", 1),
        ("eval-v1-opus", 1),
        ("eval-v1-opus", 2),
    )


def test_opus_is_two_halves_of_105_in_file_order_and_the_rehearsal_three_then_two() -> None:
    opus = official.SPECS["eval-v1-opus"]
    assert official.part_ids(opus, 1, IDS) == tuple(IDS[:105])
    assert official.part_ids(opus, 2, IDS) == tuple(IDS[105:])
    rehearsal = official.SPECS["rehearsal-haiku"]
    five = [f"trec-2021{n}__NCT0000000{n}__inc" for n in range(5)]
    assert official.part_ids(rehearsal, 1, five) == tuple(five[:3])
    assert official.part_ids(rehearsal, 2, five) == tuple(five[3:])
    with pytest.raises(official.OfficialError, match="the 210 test calls"):
        official.part_ids(official.SPECS["eval-v1-haiku"], 1, IDS[:209])


def test_part_is_required_for_a_run_in_parts_and_refused_for_one_in_one() -> None:
    assert official.check_part(official.SPECS["eval-v1-haiku"], None) == 1
    with pytest.raises(official.OfficialError, match="--part is not taken"):
        official.check_part(official.SPECS["eval-v1-haiku"], 2)
    with pytest.raises(official.OfficialError, match="give --part 1 or --part 2"):
        official.check_part(official.SPECS["eval-v1-opus"], None)
    with pytest.raises(official.OfficialError, match="not one of the fixed runs"):
        official.spec_for("eval-v1-gpt5", "batch")
    with pytest.raises(official.OfficialError, match="is a local run"):
        official.spec_for("eval-v1-base", "batch")


def test_the_projection_reads_the_pilots_measured_cost_per_call() -> None:
    assert official.pilot_cost_per_call(PILOT_SUMMARY, "haiku", "high") == Decimal("0.00047242")
    assert official.pilot_cost_per_call(PILOT_SUMMARY, "opus", "high") == Decimal("0.0108868")
    with pytest.raises(official.OfficialError, match="0 entries"):
        official.pilot_cost_per_call(PILOT_SUMMARY, "opus", "low")


def test_a_batch_that_billed_nothing_needs_no_charge_row(tmp_path: Path) -> None:
    folder = tmp_path / "run"
    folder.mkdir()
    (folder / "x.reply.json").write_text("{}")
    batch = {"n": 1, "batch_id": "b1", "request_ids": ["x"], "created_utc": "2026-12-15T10:00:00Z"}
    store.write_once(folder / "batch-1.json", json.dumps(batch).encode())
    collected = {
        "n": 1,
        "batch_id": "b1",
        "collected_utc": "2026-12-15T10:05:00Z",
        "succeeded": [],
        "resubmit": [],
        "no_reply": ["x"],
        "rejected": [],
        "canceled": [],
    }
    store.write_once(folder / "batch-1.collected.json", json.dumps(collected).encode())
    assert official.incomplete_reason(folder, ["x"], []) is None
    collected["succeeded"], collected["no_reply"] = ["x"], []
    other = tmp_path / "run2"
    other.mkdir()
    (other / "x.reply.json").write_text("{}")
    store.write_once(other / "batch-1.collected.json", json.dumps(collected).encode())
    assert "not named in a ledger charge row" in (
        official.incomplete_reason(other, ["x"], []) or ""
    )


# --- end to end: the scoring lock, the order, the commit rule, the ledger ---------------------------


def test_an_official_batch_is_refused_until_the_scoring_lock_is_committed(tmp_path: Path) -> None:
    rig = a_rig(tree(tmp_path, scoring=False))
    assert rig.run("official-submit", "--run", "eval-v1-haiku") == cli.EXIT_FAILED
    assert rig.asked == [] and rig.client.batches.created == []
    assert not rig.folder("eval-v1-haiku").exists()


def test_haiku_is_sent_on_line_2_with_the_commit_and_the_lock_in_the_batch_record(
    tmp_path: Path,
) -> None:
    root = tree(tmp_path)
    rig = a_rig(root)
    head = lock.head_commit(root)
    lock_sha = lock.load(root / lock.LOCK)[1]
    assert rig.run("official-submit", "--run", "eval-v1-haiku") == cli.EXIT_OK, rig.screen
    [sent] = rig.client.batches.created
    assert len(sent) == 210 and {r["custom_id"] for r in sent} == set(IDS)
    assert {r["params"]["model"] for r in sent} == {"claude-haiku-5-5"}
    assert {r["params"]["max_tokens"] for r in sent} == {6000}
    assert {r["params"]["output_config"]["effort"] for r in sent} == {"high"}
    record = load(BatchRecord, (rig.folder("eval-v1-haiku") / "batch-1.json").read_bytes())
    assert record.git_commit == head and record.lock_sha256 == lock_sha
    assert "Line 2's check is the projection" in rig.screen
    assert rig.asked[-1] == "Type yes to spend: "


def test_the_whole_claude_order_is_enforced_and_each_reply_carries_the_lock(tmp_path: Path) -> None:
    root = tree(tmp_path)
    rig = a_rig(root)
    lock_sha = lock.load(root / lock.LOCK)[1]
    assert rig.run("official-submit", "--run", "eval-v1-haiku") == cli.EXIT_OK
    # Sonnet waits for Haiku to be collected and charged.
    assert rig.run("official-submit", "--run", "eval-v1-sonnet") == cli.EXIT_FAILED
    collect_all(rig, "eval-v1-haiku", "claude-haiku-5-5")
    reply = store.read_reply(rig.folder("eval-v1-haiku"), IDS[0])
    assert reply.provenance.lock_sha256 == lock_sha
    assert reply.provenance.git_commit == lock.head_commit(root)
    charges = [row for row in rig.rows() if row.kind == "charge"]
    assert len(charges) == 1 and charges[0].line == "2" and "msgbatch_1" in charges[0].note
    # The ledger now differs from HEAD by one appended row: D6 lets the gate open anyway.
    assert rig.run("official-submit", "--run", "eval-v1-sonnet") == cli.EXIT_OK, rig.screen
    collect_all(rig, "eval-v1-sonnet", "claude-sonnet-5-5")
    # Opus's second half waits for its first.
    assert rig.run("official-submit", "--run", "eval-v1-opus", "--part", "2") == cli.EXIT_FAILED
    assert rig.run("official-submit", "--run", "eval-v1-opus", "--part", "1") == cli.EXIT_OK
    assert len(rig.client.batches.created[-1]) == 105
    collect_all(rig, "eval-v1-opus", "claude-opus-5-5")
    assert rig.run("official-submit", "--run", "eval-v1-opus", "--part", "2") == cli.EXIT_OK
    assert {r["custom_id"] for r in rig.client.batches.created[-1]} == set(IDS[105:])
    collect_all(rig, "eval-v1-opus", "claude-opus-5-5")
    assert rig.run("official-submit", "--run", "eval-v1-haiku-run2") == cli.EXIT_OK
    assert [row.line for row in rig.rows() if row.kind == "charge"] == ["2", "2", "2", "2"]


def test_a_refusal_before_the_yes_names_the_run_that_is_not_complete(tmp_path: Path) -> None:
    rig = a_rig(tree(tmp_path))
    with pytest.raises(official.OfficialError, match="eval-v1-haiku is not complete"):
        rig.runner.official_submit("eval-v1-sonnet", None)
    assert rig.asked == []


def test_a_commit_while_a_batch_is_open_stops_the_collect(tmp_path: Path) -> None:
    root = tree(tmp_path)
    rig = a_rig(root)
    assert rig.run("official-submit", "--run", "eval-v1-haiku") == cli.EXIT_OK
    put(root, "notes.md", "a doc edit\n")
    lock_tree.commit_all(root, "a commit made too early")
    rig.client.batches.status = "ended"
    with pytest.raises(official.OfficialError, match="No commit is made while a Batch is open"):
        rig.runner.official_collect("eval-v1-haiku")
    assert not list(rig.folder("eval-v1-haiku").glob("*.reply.json"))


def test_a_reply_from_another_model_is_kept_and_the_official_run_goes_on(tmp_path: Path) -> None:
    rig = a_rig(tree(tmp_path))
    assert rig.run("official-submit", "--run", "eval-v1-haiku") == cli.EXIT_OK
    message = {**anthropic_message("{}"), "model": "claude-other"}
    good = {**anthropic_message("{}"), "model": "claude-haiku-5-5"}
    rig.client.batches.status = "ended"
    rig.client.batches.result_items = [succeeded(i, message if i == IDS[0] else good) for i in IDS]
    assert rig.run("official-collect", "--run", "eval-v1-haiku") == cli.EXIT_OK, rig.screen
    assert "Kept; it is scored as 'no reply'; the run goes on" in rig.screen
    assert len(list(rig.folder("eval-v1-haiku").glob("*.reply.json"))) == 210


def test_the_status_shows_counts_and_never_a_label(tmp_path: Path) -> None:
    rig = a_rig(tree(tmp_path))
    rig.run("official-submit", "--run", "eval-v1-haiku")
    collect_all(rig, "eval-v1-haiku", "claude-haiku-5-5")
    rig.said.clear()
    assert rig.run("official-status", "--run", "eval-v1-haiku") == cli.EXIT_OK
    assert "210 replies, 0 no reply, 0 with no record" in rig.screen
    assert "parser outcome" in rig.screen and "made-up" not in rig.screen


# --- the gate's ledger exception (D6) -------------------------------------------------------------------


def test_the_gate_allows_appended_ledger_rows_and_nothing_else(tmp_path: Path) -> None:
    root = tree(tmp_path)

    def reader(_host: str, _model: str) -> backends.OllamaIdentity:
        return backends.OllamaIdentity(lock_tree.SETTINGS_VERSION, "d" * 64, "Q4_K_M")

    path = root / LEDGER
    path.write_text(
        LEDGER_TEXT + "2026-12-15,charge,anthropic,2,0.10,runner,appended\n", encoding="utf-8"
    )
    assert gate.check_official("haiku", root=root, reader=reader)
    path.write_text(LEDGER_TEXT.replace("19.00", "99.00"), encoding="utf-8")
    with pytest.raises(
        gate.GateClosed, match=f"a tracked file differs from HEAD: {re.escape(LEDGER)}"
    ):
        gate.check_official("haiku", root=root, reader=reader)
    path.unlink()
    with pytest.raises(gate.GateClosed, match=re.escape(LEDGER)):
        gate.check_official("haiku", root=root, reader=reader)


def test_any_other_tracked_change_still_closes_the_gate(tmp_path: Path) -> None:
    root = tree(tmp_path)
    put(root, ".gitignore", "changed\n")
    with pytest.raises(gate.GateClosed, match=r"a tracked file differs from HEAD: \.gitignore"):
        gate.check_official("haiku", root=root)


# --- the scoring lock (D2) --------------------------------------------------------------------------


def test_the_scoring_lock_is_written_once_and_names_the_lock_beside_it(tmp_path: Path) -> None:
    root = tree(tmp_path)
    scoring = lock_scoring.load(root / lock_scoring.FIRST)
    assert list(scoring.files) == [ASSEMBLE]
    assert scoring.lock_sha256 == lock.load(root / lock.LOCK)[1]
    assert lock_scoring.check(root) == []
    path, _ = lock_scoring.write(root)
    assert path.name == "lock-scoring-2.json"  # a later one is a new file, never an overwrite


def test_a_changed_assembly_closes_every_official_command_and_the_reveal(tmp_path: Path) -> None:
    root = tree(tmp_path)
    put(root, ASSEMBLE, "x = 'changed after the scoring lock'\n")
    lock_tree.commit_all(root, "an assembly change")
    assert lock_scoring.check(root) == [f"the scoring assembly differs from its lock: {ASSEMBLE}"]
    with pytest.raises(gate.GateClosed, match="differs from its lock"):
        gate.check_scoring_lock(root)
    with pytest.raises(gate.GateClosed, match="differs from its lock"):
        gate.check_scoring(root=root)
    rig = a_rig(root)
    assert rig.run("official-submit", "--run", "eval-v1-haiku") == cli.EXIT_FAILED
    assert rig.asked == []


def test_the_scoring_lock_refuses_an_uncommitted_assembly(tmp_path: Path) -> None:
    root = tree(tmp_path, scoring=False)
    put(root, ASSEMBLE, "x = 'not committed'\n")
    with pytest.raises(lock_scoring.LockScoringError, match="not committed as they are"):
        lock_scoring.write(root)
    assert not (root / lock_scoring.FIRST).exists()


def test_check_scoring_passes_on_a_clean_tree_with_both_locks(tmp_path: Path) -> None:
    root = tree(tmp_path)
    assert gate.check_scoring(root=root) == lock.load(root / lock.LOCK)[1]


# --- the official guard in the backends --------------------------------------------------------------


def test_an_official_context_refuses_a_trec_call_and_a_dev_one_a_test_call(tmp_path: Path) -> None:
    from nightingale_coxcomb.instrument.request_builder import Refused
    from tests.fake_backends import context
    from tests.runs import a_call

    dev = context(tmp_path)
    with pytest.raises(Refused, match="development runs accept TREC 2021 patients only"):
        backends.check_calls([a_call(patient="sigir-20141")], dev)
    test_call = a_call(patient="sigir-20141")
    official_ctx = backends.Context(
        directory=tmp_path,
        settings=dev.settings,
        trec_ids=frozenset(),
        git=dev.git,
        inputs={},
        lock_sha256="c" * 64,
        official_ids=frozenset({test_call.request_id}),
    )
    backends.check_calls([test_call], official_ctx)
    with pytest.raises(Refused, match="not one of this official run's test calls"):
        backends.check_calls([a_call()], official_ctx)


def test_the_spend_check_on_line_2_cannot_be_reached_without_a_projection() -> None:
    assert spend.OFFICIAL_LINE == "2" and spend.LINES == ("1", "2")


# --- the base arm and the probe's order -----------------------------------------------------------------


def base_ollama() -> FakeOllama:
    fake = FakeOllama()
    fake.version, fake.digest = (
        lock_tree.SETTINGS_VERSION,
        lock.load(ROOT / lock.LOCK)[0].local.base_digest,
    )
    fake.model = "nc-qwen3.5-4b-base:latest"
    fake.chat = [ollama_ok(model="nc-qwen3.5-4b-base") for _ in IDS]
    return fake


def test_the_base_arm_runs_the_210_calls_under_the_lock_with_the_settings_frozen(
    tmp_path: Path,
) -> None:
    root = tree(tmp_path)
    rig = a_rig(root)
    http = base_ollama()
    rig.runner.http = http
    assert rig.run("official-local", "--run", "eval-v1-base") == cli.EXIT_OK, rig.screen
    assert len(http.chat_bodies) == 210
    body = http.chat_bodies[0]
    assert body["model"] == "nc-qwen3.5-4b-base" and body["think"] is False
    assert body["options"]["num_ctx"] == 16384 and body["options"]["num_predict"] == 8192
    assert body["options"]["temperature"] == 0 and body["options"]["seed"] == 20261202
    reply = store.read_reply(rig.folder("eval-v1-base"), IDS[0])
    assert reply.provenance.lock_sha256 == lock.load(root / lock.LOCK)[1]
    assert rig.asked == []  # free: no key, no yes


def test_the_base_arm_is_refused_on_another_ollama_version(tmp_path: Path) -> None:
    rig = a_rig(tree(tmp_path))
    http = base_ollama()
    http.version = "0.40.23"
    rig.runner.http = http
    assert rig.run("official-local", "--run", "eval-v1-base") == cli.EXIT_FAILED
    assert http.chat_bodies == []


def test_the_probe_waits_for_the_base_arm(tmp_path: Path) -> None:
    rig = a_rig(tree(tmp_path))
    rig.runner.http = base_ollama()
    with pytest.raises(official.OfficialError, match="runs after eval-v1-base is complete"):
        rig.runner.official_probe("eval-v1-probe")


def test_lock_check_also_checks_the_scoring_lock(tmp_path: Path) -> None:
    root = tree(tmp_path)
    rig = a_rig(root)
    assert rig.run("lock-check") == cli.EXIT_OK
    assert "1 scoring file(s) match benchmark/lock-scoring.json" in rig.screen
    put(root, ASSEMBLE, "x = 'changed'\n")
    assert rig.run("lock-check") == cli.EXIT_FAILED


# --- the reveal's summary --------------------------------------------------------------------------------


def _figure(count: int, of: int) -> dict[str, Any]:
    value = count / of
    return {
        "count": count,
        "of": of,
        "value": value,
        "interval": {"level": 0.95, "low": value - 0.02, "high": value + 0.02},
        "left_out": 0,
    }


def test_the_summary_shows_every_arm_the_floor_and_the_primaries_wording() -> None:
    arm = {
        "figures": {"accuracy": _figure(800, 959), "rates": {"cut off": _figure(10, 959)}},
        "cost": {"batch": {"per_1000": "0.1234"}},
        "time": {"kind": "batch", "batch_seconds": [120.0, 95.0]},
    }
    local = {
        "figures": {"accuracy": _figure(700, 959), "rates": {"cut off": _figure(40, 959)}},
        "cost": None,
        "time": {"kind": "local", "per_call_seconds": 21.4},
    }
    difference = {"value": -0.104, "interval": {"level": 0.983, "low": -0.15, "high": -0.06}}
    results = {
        "n": 959,
        "floor": _figure(624, 959),
        "results": {"claude-haiku-5-5": arm, "open-base": local},
        "comparisons": {
            "primaries": [
                {
                    "name": "P1",
                    "a": "open-base",
                    "b": "claude-haiku-5-5",
                    "result": {
                        "comparison": {"difference": difference},
                        "wording": "distinguishable on this benchmark",
                    },
                },
                {"name": "P2", "a": "open-fine-tuned", "b": "open-base", "result": None},
            ]
        },
    }
    text = "\n".join(cli.summary_lines(results))
    assert "N = 959 judgments; the floor (constant per type) 624 of 959 = 65.1%" in text
    assert (
        "| claude-haiku-5-5 | 83.4 | 81.4 to 85.4 | 800 of 959 | 1.0 | 0.1234 | 120 s, 95 s |"
        in text
    )
    assert "| open-base | 73.0 |" in text and "21.4 s a call" in text
    assert "**P1** (open-base minus claude-haiku-5-5): -10.4 points" in text
    assert "distinguishable on this benchmark" in text and "**P2**" in text


# --- the live counts ------------------------------------------------------------------------------------


class FlakyCount:
    """A count endpoint that fails ``failures`` times in a row, once, then answers."""

    def __init__(self, client: FakeAnthropic, failures: int) -> None:
        self.client, self.failures = client, failures
        self.real = client.messages.count_tokens

    def __call__(self, **kwargs: Any) -> Any:
        if self.failures:
            self.failures -= 1
            raise status_error(429, "rate_limit_error")
        return self.real(**kwargs)


def test_a_failed_free_count_is_tried_again_and_the_batch_still_goes(tmp_path: Path) -> None:
    rig = a_rig(tree(tmp_path))
    rig.client.messages.count_tokens = FlakyCount(rig.client, 2)
    assert rig.run("official-submit", "--run", "eval-v1-haiku") == cli.EXIT_OK, rig.screen
    assert rig.slept[:2] == [5, 20] and len(rig.client.batches.created) == 1
    assert "counted 210,000 input tokens over 210 requests" in rig.screen


def test_four_failed_counts_refuse_before_the_yes(tmp_path: Path) -> None:
    rig = a_rig(tree(tmp_path))
    rig.client.messages.count_tokens = FlakyCount(rig.client, 4)
    assert rig.run("official-submit", "--run", "eval-v1-haiku") == cli.EXIT_FAILED
    assert "Type yes to spend: " not in rig.asked and rig.client.batches.created == []


# --- the second review's fixes ---------------------------------------------------------------------------


def test_the_batch_records_its_prices_and_is_charged_at_them(tmp_path: Path) -> None:
    rig = a_rig(tree(tmp_path))
    assert rig.run("official-submit", "--run", "eval-v1-haiku") == cli.EXIT_OK
    record = load(BatchRecord, (rig.folder("eval-v1-haiku") / "batch-1.json").read_bytes())
    assert record.prices is not None and record.prices.model == "claude-haiku-5-5"
    assert record.prices.date_read == "2026-12-10"
    assert str(record.prices.prices.batch.output) == "0.25"
    collect_all(rig, "eval-v1-haiku", "claude-haiku-5-5")
    replies = [store.read_reply(rig.folder("eval-v1-haiku"), i) for i in IDS]
    due = spend.charge_for(replies, record.prices.as_price_file()).amount
    [charge] = [row for row in rig.rows() if row.kind == "charge"]
    assert charge.amount == due


def test_a_submit_is_refused_without_todays_models_check_or_with_a_model_not_active(
    tmp_path: Path,
) -> None:
    root = tree(tmp_path)
    (root / MODELS_CHECK).unlink()
    rig = a_rig(root)
    with pytest.raises(official.OfficialError, match="no readable models check for today"):
        rig.runner.official_submit("eval-v1-haiku", None)
    models_check(root, lifecycle="deprecated")
    with pytest.raises(official.OfficialError, match="does not show"):
        rig.runner.official_submit("eval-v1-haiku", None)
    assert rig.asked == [] and rig.client.batches.created == []


def test_a_rejected_request_stops_every_later_submit_of_its_run(tmp_path: Path) -> None:
    rig = a_rig(tree(tmp_path))
    assert rig.run("official-submit", "--run", "eval-v1-haiku") == cli.EXIT_OK
    folder = rig.folder("eval-v1-haiku")
    attempt = {"request_id": IDS[0], "n": 1, "error_type": "invalid_request_error"}
    (folder / f"{IDS[0]}.attempt-1.json").write_text(json.dumps(attempt))
    with pytest.raises(official.OfficialError, match="invalid_request_error"):
        rig.runner.official_submit("eval-v1-haiku", None)


def test_a_resend_waits_for_the_runs_own_earlier_batch_to_be_charged(tmp_path: Path) -> None:
    rig = a_rig(tree(tmp_path))
    assert rig.run("official-submit", "--run", "eval-v1-haiku") == cli.EXIT_OK
    collected = {
        "n": 1,
        "batch_id": "msgbatch_1",
        "collected_utc": "2026-12-15T10:05:00Z",
        "succeeded": [IDS[0]],
        "resubmit": IDS[1:],
        "no_reply": [],
        "rejected": [],
        "canceled": [],
    }
    store.write_once(
        rig.folder("eval-v1-haiku") / "batch-1.collected.json", json.dumps(collected).encode()
    )
    with pytest.raises(official.OfficialError, match="not named in a ledger charge row"):
        rig.runner.official_submit("eval-v1-haiku", None)
    assert len(rig.client.batches.created) == 1


def test_an_uncommitted_scoring_lock_is_refused(tmp_path: Path) -> None:
    root = tree(tmp_path, scoring=False)
    lock_scoring.write(root)  # written, not committed
    assert lock_scoring.check(root) == ["benchmark/lock-scoring.json is not committed in HEAD"]
    rig = a_rig(root)
    with pytest.raises(gate.GateClosed, match="not committed in HEAD"):
        rig.runner.official_submit("eval-v1-haiku", None)
    assert rig.asked == []


def test_a_scoring_lock_written_beside_another_lock_is_refused(tmp_path: Path) -> None:
    root = tree(tmp_path)
    path = root / lock_scoring.FIRST
    document = json.loads(path.read_text())
    document["lock_sha256"] = "0" * 64
    path.chmod(0o644)
    path.write_text(json.dumps(document, indent=2, sort_keys=True) + "\n")
    lock_tree.commit_all(root, "an edited scoring lock")
    assert lock_scoring.check(root) == [
        "the scoring lock was written beside another benchmark/lock.json"
    ]


def test_an_open_batch_with_no_commit_recorded_is_refused_at_collect(tmp_path: Path) -> None:
    folder = tmp_path / "run"
    folder.mkdir()
    batch = {"n": 1, "batch_id": "b1", "request_ids": ["x"], "created_utc": "2026-12-15T10:00:00Z"}
    store.write_once(folder / "batch-1.json", json.dumps(batch).encode())
    with pytest.raises(official.OfficialError, match="recorded no commit at submit"):
        official.refuse_moved_head(folder, "a" * 40)


def test_an_earlier_part_with_an_open_batch_is_not_complete(tmp_path: Path) -> None:
    folder = tmp_path / "run"
    folder.mkdir()
    (folder / "x.reply.json").write_text("{}")  # an interrupted collect wrote every reply...
    batch = {"n": 1, "batch_id": "b1", "request_ids": ["x"], "created_utc": "2026-12-15T10:00:00Z"}
    store.write_once(
        folder / "batch-1.json", json.dumps(batch).encode()
    )  # ...but no collected.json
    assert (
        official.incomplete_reason(folder, ["x"], []) == "1 submitted Batch(es) are not collected"
    )


def test_the_projection_printed_and_checked_is_for_the_pending_requests(tmp_path: Path) -> None:
    rig = a_rig(tree(tmp_path))
    assert rig.run("official-submit", "--run", "eval-v1-haiku") == cli.EXIT_OK
    # 210 x $0.00047242 x 1.5
    assert "Projection     $0.1488" in rig.screen


@pytest.mark.parametrize("command", ["official-submit", "official-collect"])
def test_a_key_in_the_environment_refuses_both_paid_commands(tmp_path: Path, command: str) -> None:
    rig = a_rig(tree(tmp_path))
    rig.runner.environ = {"ANTHROPIC_API_KEY": "x"}
    assert rig.run(command, "--run", "eval-v1-haiku") == cli.EXIT_FAILED
    assert rig.asked == []


def test_the_reveal_is_refused_when_a_record_check_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    rig = a_rig(tree(tmp_path))
    monkeypatch.setattr(cli.Runner, "record_checks", lambda self, write: cli.EXIT_FAILED)

    def never(_paths: object) -> int:
        raise AssertionError("scored past a failed record check")

    monkeypatch.setattr(assemble, "run_write", never)
    with pytest.raises(official.OfficialError, match="a record check failed"):
        rig.runner.reveal()


def test_the_ledger_rule_is_a_prefix_not_a_substring(tmp_path: Path) -> None:
    """An early row changed and a row appended is not "only appended" (the review's T3)."""
    root = tree(tmp_path)
    changed = LEDGER_TEXT.replace("a test balance", "a test balancE")
    (root / LEDGER).write_text(changed + "2026-12-15,charge,anthropic,2,0.10,runner,appended\n")
    assert not gate.ledger_only_appended(root)
    # HEAD's whole ledger still inside the file, but with bytes before it: contained, not a prefix.
    (root / LEDGER).write_text("a line put before the header\n" + LEDGER_TEXT)
    assert not gate.ledger_only_appended(root)


# --- record-checks --rehearsal -----------------------------------------------------------------------


def test_record_checks_rehearsal_with_write_is_refused_before_anything_is_read(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    rig = a_rig(tree(tmp_path))

    def never(*_args: object) -> object:
        raise AssertionError("read something before refusing")

    for name in ("_official_calls", "_rehearsal_calls", "_eval_settings"):
        monkeypatch.setattr(cli.Runner, name, never)
    with pytest.raises(official.OfficialError, match="--write is not taken with --rehearsal"):
        rig.runner.record_checks(write=True, rehearsal=True)
    assert rig.run("record-checks", "--rehearsal", "--write") == cli.EXIT_FAILED


@pytest.mark.parametrize(
    ("argv", "rehearsal"),
    [(("record-checks",), False), (("record-checks", "--rehearsal"), True), ((), False)],
    ids=["record-checks", "rehearsal", "reveal"],
)
def test_only_the_flag_reaches_the_rehearsal_mode_and_the_reveal_cannot(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    argv: tuple[str, ...],
    rehearsal: bool,
) -> None:
    rig = a_rig(tree(tmp_path))
    seen: list[tuple[str, object]] = []

    def calls_of(kind: str) -> object:
        def build(_self: object) -> list[object]:
            seen.append(("calls", kind))
            return []

        return build

    def inputs(*_args: object, **kwargs: object) -> None:
        seen.append(("rehearsal", kwargs["rehearsal"]))

    monkeypatch.setattr(cli.Runner, "_official_calls", calls_of("official"))
    monkeypatch.setattr(cli.Runner, "_rehearsal_calls", calls_of("rehearsal"))
    monkeypatch.setattr(cli.Runner, "_probeable", lambda _self, _spec, _calls: [])
    monkeypatch.setattr(record_checks, "default_inputs", inputs)
    failing = record_checks.Check("Lock", problems=["no"])
    monkeypatch.setattr(record_checks, "run_checks", lambda _inputs: [failing])
    if argv:
        assert rig.run(*argv) == cli.EXIT_FAILED
    else:
        monkeypatch.setattr(gate, "check_scoring", lambda **_kwargs: "x")
        with pytest.raises(official.OfficialError, match="a record check failed"):
            rig.runner.reveal()
    mode = "rehearsal" if rehearsal else "official"
    assert seen == [("calls", mode), ("rehearsal", rehearsal)]
