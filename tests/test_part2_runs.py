"""The teacher's and arm 5's official runs and their record checks.

Phase 4 Part 2 IMPLEMENTATION doc §5.2 and its step 2 prompt §2-§3, end to end on fakes, in
``tests/part2_tree.py``'s synthetic checkout. Nothing is sent to anything real.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

import pytest

from nightingale_coxcomb import ledger
from nightingale_coxcomb.run import (
    backends,
    cli,
    gate,
    lock,
    lock_scoring,
    official,
    record_checks,
    store,
)
from nightingale_coxcomb.run import prices as pricing
from nightingale_coxcomb.run.eval_settings import load_eval_settings
from nightingale_coxcomb.run.records import (
    OllamaSettings,
    ReplyRecord,
    RunRecord,
    git_state,
    load,
)
from tests import lock_tree, part2_tree
from tests.fake_backends import FakeOllama, ollama_ok
from tests.lock_tree import commit_all, put
from tests.runs import ollama_response, provenance

ROOT = lock_tree.ROOT
TODAY = date(2026, 12, 15)
IDS = lock_tree.request_ids()
TEACHER, FINE = "nc-qwen3.5-27b-teacher", "nc-qwen3.5-4b-fine"
TEACHER_RUN, FINE_RUN = official.SPECS["eval-v1-teacher"], official.SPECS["eval-v1-fine"]
RESULTS = "benchmark/results/eval-v1-teacher.json"


@dataclass
class Rig:
    root: Path
    runner: cli.Runner
    said: list[str] = field(default_factory=list)
    asked: list[str] = field(default_factory=list)

    def run(self, *argv: str) -> int:
        return cli.main(list(argv), runner=self.runner)

    @property
    def screen(self) -> str:
        return "\n".join(self.said)

    def folder(self, run_id: str) -> Path:
        return self.root / official.OFFICIAL_RUNS / run_id


def a_rig(root: Path, http: FakeOllama) -> Rig:
    rig = Rig(root, cli.Runner())

    def asked(prompt: str) -> str:
        rig.asked.append(prompt)
        return "yes"

    rig.runner = cli.Runner(
        root=root,
        getpass=asked,
        ask=asked,
        say=rig.said.append,
        http=http,
        environ={},
        today=lambda: TODAY,
        ledger_path=root / part2_tree.LEDGER,
        prices_path=ROOT / pricing.PRICES,
        git=lambda: git_state(root),
        runs_base=root / "benchmark/runs/dev",
    )
    return rig


def ollama_for(model: str, digest: str) -> FakeOllama:
    fake = FakeOllama()
    fake.version, fake.digest, fake.model = lock_tree.SETTINGS_VERSION, digest, f"{model}:latest"
    fake.chat = [ollama_ok(model=model) for _ in IDS]
    return fake


@pytest.fixture
def root(tmp_path: Path) -> Path:
    return part2_tree.tree(tmp_path)


def sha256_of(root: Path, name: str) -> str:
    import hashlib

    return hashlib.sha256((root / name).read_bytes()).hexdigest()


# --- the run set ----------------------------------------------------------------------------------------


def test_the_part_2_runs_are_fixed_local_runs_outside_the_official_set() -> None:
    assert [(spec.run_id, spec.arm, spec.kind) for spec in official.PART2] == [
        ("eval-v1-teacher", "teacher", "local"),
        ("eval-v1-fine", "fine", "local"),
    ]
    assert not {spec.run_id for spec in official.PART2} & {
        spec.run_id for spec in official.OFFICIAL
    }
    assert official.SPECS["eval-v1-teacher"] is official.PART2[0]
    assert official.spec_for("eval-v1-fine", "local") is official.PART2[1]
    with pytest.raises(official.OfficialError, match="is a local run, not a batch run"):
        official.spec_for("eval-v1-teacher", "batch")


# --- official-local: the teacher ----------------------------------------------------------------------


def test_the_teacher_is_sent_in_parallel_through_the_tunnel_with_stage_2s_count(root: Path) -> None:
    http = ollama_for(TEACHER, part2_tree.TEACHER_DIGEST)
    rig = a_rig(root, http)
    assert rig.run("official-local", "--run", "eval-v1-teacher") == cli.EXIT_OK, rig.screen
    assert len(http.chat_bodies) == 210
    body = http.chat_bodies[0]
    assert body["model"] == TEACHER and body["think"] is False
    assert body["options"]["num_ctx"] == 16384 and body["options"]["seed"] == 20261202
    folder = rig.folder("eval-v1-teacher")
    pin = load(RunRecord, (folder / "run.json").read_bytes())
    assert pin.parallel == part2_tree.PARALLEL == 4
    assert isinstance(pin.settings, OllamaSettings) and pin.settings.host == gate.TEACHER_HOST
    record = store.read_reply(folder, IDS[0])
    assert record.provenance.lock_sha256 == lock.load(root / lock.LOCK)[1]
    assert record.provenance.addendum_lock_sha256 == sha256_of(root, "benchmark/lock-arm5-2.json")
    assert [p.name for p in folder.glob("invocation-*.json")] == ["invocation-1.json"]
    assert rig.asked == []  # free


def test_a_teacher_run_resumes_with_the_same_count_and_skips_what_it_has(root: Path) -> None:
    http = ollama_for(TEACHER, part2_tree.TEACHER_DIGEST)
    http.chat = [ollama_ok(model=TEACHER) for _ in range(5)] + [
        backends.HttpFailure("the tunnel dropped") for _ in range(205)
    ]
    rig = a_rig(root, http)
    assert rig.run("official-local", "--run", "eval-v1-teacher") == cli.EXIT_ERROR
    first = len(store.saved_replies(rig.folder("eval-v1-teacher")))
    assert 5 <= first < 210
    http.chat = [ollama_ok(model=TEACHER) for _ in range(210 - first)]
    assert rig.run("official-local", "--run", "eval-v1-teacher") == cli.EXIT_OK, rig.screen
    assert len(store.saved_replies(rig.folder("eval-v1-teacher"))) == 210
    assert len(list(rig.folder("eval-v1-teacher").glob("invocation-*.json"))) == 2


def test_the_teacher_is_refused_on_another_digest_and_nothing_is_sent(root: Path) -> None:
    http = ollama_for(TEACHER, "0" * 64)
    rig = a_rig(root, http)
    assert rig.run("official-local", "--run", "eval-v1-teacher") == cli.EXIT_FAILED
    assert http.chat_bodies == []
    assert not rig.folder("eval-v1-teacher").exists()


def test_between_c2_and_c3_no_part_2_run_is_sent(
    root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    put(root, part2_tree.ASSEMBLE, "x = 'a changed assembly'\n")
    commit_all(root, "C2")
    http = ollama_for(TEACHER, part2_tree.TEACHER_DIGEST)
    rig = a_rig(root, http)
    assert rig.run("official-local", "--run", "eval-v1-teacher") == cli.EXIT_FAILED
    assert "the scoring assembly differs from its lock" in capsys.readouterr().err
    assert http.chat_bodies == []


# --- official-local: arm 5 -------------------------------------------------------------------------------


def test_arm_5_runs_one_call_at_a_time_as_the_base_arm_does(root: Path) -> None:
    http = ollama_for(FINE, part2_tree.FINE_DIGEST)
    rig = a_rig(root, http)
    assert rig.run("official-local", "--run", "eval-v1-fine") == cli.EXIT_OK, rig.screen
    assert len(http.chat_bodies) == 210 and http.chat_bodies[0]["model"] == FINE
    folder = rig.folder("eval-v1-fine")
    assert list(folder.glob("invocation-*.json")) == []  # the sequential runner writes none
    assert "parallel" not in (folder / "run.json").read_text()
    record = store.read_reply(folder, IDS[0])
    assert record.provenance.addendum_lock_sha256 == sha256_of(root, "benchmark/lock-arm5-3.json")


def test_arm_5_is_refused_without_stage_3(tmp_path: Path) -> None:
    root = part2_tree.tree(tmp_path, stages=2)
    http = ollama_for(FINE, part2_tree.FINE_DIGEST)
    rig = a_rig(root, http)
    assert rig.run("official-local", "--run", "eval-v1-fine") == cli.EXIT_FAILED
    assert http.chat_bodies == []


# --- the base arm is what it was ---------------------------------------------------------------------------


def test_a_base_arm_record_carries_no_addendum_field_and_its_pin_no_parallel(root: Path) -> None:
    locked, _ = lock.load(root / lock.LOCK)
    http = ollama_for("nc-qwen3.5-4b-base", locked.local.base_digest)
    rig = a_rig(root, http)
    assert rig.run("official-local", "--run", "eval-v1-base") == cli.EXIT_OK, rig.screen
    folder = rig.folder("eval-v1-base")
    assert "addendum_lock_sha256" not in (folder / f"{IDS[0]}.reply.json").read_text()
    assert "parallel" not in (folder / "run.json").read_text()
    assert store.read_reply(folder, IDS[0]).provenance.addendum_lock_sha256 is None


# --- the dry run and the status ----------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("arm", "model", "digest", "stage"),
    [
        ("teacher", TEACHER, part2_tree.TEACHER_DIGEST, "benchmark/lock-arm5-2.json"),
        ("fine", FINE, part2_tree.FINE_DIGEST, "benchmark/lock-arm5-3.json"),
    ],
)
def test_the_dry_run_builds_the_210_calls_and_names_the_stage_lock(
    root: Path, arm: str, model: str, digest: str, stage: str
) -> None:
    http = ollama_for(model, digest)
    rig = a_rig(root, http)
    before = {p: p.read_bytes() for p in root.rglob("*") if p.is_file() and ".git" not in p.parts}
    assert rig.run("official", "--arm", arm, "--dry-run") == cli.EXIT_OK, rig.screen
    assert http.chat_bodies == [] and rig.asked == []
    assert {p: p.read_bytes() for p in before} == before
    assert "test calls built and checked: 210" in rig.screen
    assert f"arm-5 stage lock sha256: {sha256_of(root, stage)}" in rig.screen
    assert f'"model": "{model}"' in rig.screen and rig.said[-1] == "dry run: nothing sent"


def test_the_status_counts_a_part_2_run_and_nothing_else(root: Path) -> None:
    http = ollama_for(FINE, part2_tree.FINE_DIGEST)
    rig = a_rig(root, http)
    assert rig.run("official-local", "--run", "eval-v1-fine") == cli.EXIT_OK
    rig.said.clear()
    assert rig.run("official-status", "--run", "eval-v1-fine") == cli.EXIT_OK
    assert "eval-v1-fine: 210 calls; 210 replies, 0 no reply, 0 with no record" in rig.screen
    assert rig.run("official-status", "--run", "eval-v1-teacher") == cli.EXIT_OK
    assert "eval-v1-teacher: 210 calls; 0 replies, 0 no reply, 210 with no record" in rig.screen


# --- the guard on the teacher's sample -----------------------------------------------------------------


def results_file(rule: Any) -> str:
    return json.dumps({"comparisons": {"teacher_rule": rule}}) + "\n"


def refusal_of(rig: Rig, command: str = "x") -> str:
    with pytest.raises(official.OfficialError) as caught:
        rig.runner._refuse_unless_teacher_rule_holds(command)
    return str(caught.value)


@pytest.mark.parametrize("run_id", ["arm5-teacher-training", "arm5-teacher-validation"])
def test_the_sample_is_refused_before_anything_is_read_until_the_rule_holds(
    root: Path, run_id: str
) -> None:
    rig = a_rig(root, FakeOllama())
    calls = "arm5-training" if "training" in run_id else "arm5-validation"
    # Nothing committed: refused, though the settings file named is not even there.
    with pytest.raises(official.OfficialError, match="teacher-beats-base rule"):
        rig.runner.local(run_id, None, settings=Path("no-such.toml"), calls=calls)
    assert rig.run("local", "--run", run_id, "--calls", calls) == cli.EXIT_FAILED
    assert "is not committed in HEAD" in refusal_of(rig)


def test_the_guard_reads_the_committed_file_and_nothing_else(root: Path) -> None:
    rig = a_rig(root, FakeOllama())
    put(root, RESULTS, results_file({"holds": True}))
    assert "is not committed in HEAD" in refusal_of(rig)  # on disk only
    commit_all(root, "a results file that says it holds")
    rig.runner._refuse_unless_teacher_rule_holds("x")  # holds, committed, unchanged: allowed
    put(root, RESULTS, results_file({"holds": False}))  # edited on disk after the commit
    assert "on disk is not the one committed in HEAD" in refusal_of(rig)


@pytest.mark.parametrize(
    "text",
    [
        results_file({"holds": False}),
        results_file(None),
        results_file({"holds": "true"}),
        results_file({}),
        "{}\n",
        "not json\n",
    ],
    ids=["fails", "no rule", "a string", "no key", "no comparisons", "unreadable"],
)
def test_a_rule_that_does_not_hold_or_cannot_be_read_never_opens_the_sample(
    root: Path, text: str
) -> None:
    rig = a_rig(root, FakeOllama())
    put(root, RESULTS, text)
    commit_all(root, "a results file")
    assert "must hold" in refusal_of(rig)


def test_no_other_run_is_touched_by_the_guard(root: Path) -> None:
    rig = a_rig(root, FakeOllama())
    for run_id in ("arm5-toy-teacher", "arm5-timing-p4", "skeleton", "arm5-fine-check"):
        with pytest.raises(cli.SetupError, match="cannot read the settings"):
            rig.runner.local(run_id, None, settings=Path("no-such.toml"))


# --- the record checks --------------------------------------------------------------------------------------


STARTED = "2026-12-20T10:00:00Z"


def put_run(root: Path, spec: official.RunSpec, **faults: Any) -> Path:
    """A complete Part 2 run folder, with two made-up calls, and a fault or two if asked."""
    stage = 2 if spec.arm == "teacher" else 3
    folder = root / spec.base / spec.run_id
    folder.mkdir(parents=True)
    settings = load_eval_settings(root / lock.SETTINGS)
    sent = gate.request_settings(spec.arm, settings, root)
    assert isinstance(sent, OllamaSettings)
    locked, lock_sha = lock.load(root / lock.LOCK)
    store.pin_run(
        folder,
        RunRecord(
            backend="ollama",
            settings=faults.get("pin", sent),
            prompt_version="matching-v1",
            prompt_sha256="0" * 64,
            inputs={},
            created_utc=STARTED,
            parallel=faults.get("parallel", part2_tree.PARALLEL if spec.arm == "teacher" else None),
        ),
    )
    version = locked.local.ollama_version
    digest = part2_tree.TEACHER_DIGEST if spec.arm == "teacher" else part2_tree.FINE_DIGEST
    for request_id in IDS[:2]:
        part = provenance("ollama").ollama
        assert part is not None
        record = ReplyRecord(
            request_id=request_id,
            outcome="reply",
            reply={**ollama_response(), "model": sent.model},
            provenance=provenance(
                "ollama",
                requested_model=faults.get("requested", sent.model),
                answering_model=sent.model,
                lock_sha256=lock_sha,
                addendum_lock_sha256=faults.get(
                    "addendum", sha256_of(root, f"benchmark/lock-arm5-{stage}.json")
                ),
                git_commit=locked.written_from_commit,
                started_utc=STARTED,
                ollama=part.model_copy(
                    update={
                        "version": faults.get("version", version),
                        "model_digest": faults.get("digest", digest),
                    }
                ),
            ),
        )
        store.save_reply(folder, record)
    return folder


def part2_inputs(root: Path, specs: list[official.RunSpec]) -> record_checks.Inputs:
    locked, lock_sha = lock.load(root / lock.LOCK)
    settings = load_eval_settings(root / lock.SETTINGS)
    locks, identity, parallel = record_checks.part2_expectations(root, specs)
    return record_checks.Inputs(
        root=root,
        lock_sha256=lock_sha,
        locked=locked,
        settings_for=lambda arm: gate.request_settings(arm, settings, root),
        test_ids=IDS[:2],
        probe_patients=[],
        rows=ledger.read_rows(root / part2_tree.LEDGER),
        prices=pricing.load_prices(ROOT / pricing.PRICES, today=TODAY),
        frozen_at=lambda _commit: [],
        runs_ok=lambda: (0, ["runs-check: fine"]),
        specs=specs,
        addendum_locks=locks,
        local_identity=identity,
        teacher_parallel=parallel,
    )


def failed(inputs: record_checks.Inputs) -> dict[str, list[str]]:
    return {c.name: c.problems for c in record_checks.run_checks(inputs) if not c.passed}


def test_good_part_2_records_pass_and_each_check_says_what_it_read(root: Path) -> None:
    put_run(root, TEACHER_RUN)
    put_run(root, FINE_RUN)
    inputs = part2_inputs(root, [TEACHER_RUN, FINE_RUN])
    checks = {c.name: c for c in record_checks.run_checks(inputs)}
    assert [name for name, c in checks.items() if not c.passed] == []
    ours = locked_version = lock.load(root / lock.LOCK)[0].local.ollama_version
    assert f"eval-v1-teacher: 2 replies, Ollama {ours}, digest {'b' * 12}" in (
        checks["Local identity"].found
    )
    assert f"eval-v1-fine: 2 replies, Ollama {locked_version}, digest {'c' * 12}" in (
        checks["Local identity"].found
    )
    assert "eval-v1-teacher: pin matches the gate's settings" in checks["Settings"].found


@pytest.mark.parametrize(
    ("spec", "fault", "check", "words"),
    [
        (TEACHER_RUN, {"addendum": "0" * 64}, "Lock", "not the arm-5 stage lock's hash"),
        (TEACHER_RUN, {"addendum": None}, "Lock", "not the arm-5 stage lock's hash"),
        (FINE_RUN, {"addendum": "0" * 64}, "Lock", "not the arm-5 stage lock's hash"),
        (TEACHER_RUN, {"version": "0.0.1"}, "Local identity", "eval-v1-teacher/"),
        (TEACHER_RUN, {"digest": "0" * 64}, "Local identity", "eval-v1-teacher/"),
        (FINE_RUN, {"digest": part2_tree.TEACHER_DIGEST}, "Local identity", "eval-v1-fine/"),
        (TEACHER_RUN, {"parallel": 1}, "Settings", "its pin's parallel count is 1, not 4"),
        (TEACHER_RUN, {"parallel": None}, "Settings", "its pin's parallel count is None, not 4"),
        (FINE_RUN, {"parallel": 4}, "Settings", "not none (sequential)"),
        (TEACHER_RUN, {"requested": "qwen3.5:4b"}, "Model", "requested another model"),
        (FINE_RUN, {"requested": TEACHER}, "Model", "requested another model"),
    ],
)
def test_each_part_2_fault_is_named_by_its_check(
    root: Path, spec: official.RunSpec, fault: dict[str, Any], check: str, words: str
) -> None:
    put_run(root, spec, **fault)
    found = failed(part2_inputs(root, [spec]))
    assert check in found, found
    assert any(words in problem for problem in found[check]), found[check]


def test_a_pin_that_is_not_the_gates_settings_is_named(root: Path) -> None:
    other = OllamaSettings(
        host="http://127.0.0.1:11435",
        model=TEACHER,
        num_ctx=16384,
        num_predict=8192,
        seed=1,
        top_k=20,
        top_p=0.95,
        presence_penalty=0.0,
        think=False,
    )
    put_run(root, TEACHER_RUN, pin=other)
    assert (
        "its pin is not the gate's settings"
        in failed(part2_inputs(root, [TEACHER_RUN]))["Settings"][0]
    )


def test_a_required_run_that_is_absent_or_incomplete_fails_complete(root: Path) -> None:
    put_run(root, TEACHER_RUN)
    found = failed(part2_inputs(root, [TEACHER_RUN, FINE_RUN]))
    assert found == {"Complete": ["eval-v1-fine: no run folder"]}
    (root / TEACHER_RUN.base / "eval-v1-teacher" / f"{IDS[1]}.reply.json").unlink()
    found = failed(part2_inputs(root, [TEACHER_RUN, FINE_RUN]))
    assert "eval-v1-teacher: 1 calls with no record" in found["Complete"][0]


def test_the_expectations_are_the_stages_and_an_unreadable_stage_is_refused(
    tmp_path: Path,
) -> None:
    root = part2_tree.tree(tmp_path, stages=2)
    locks, identity, parallel = record_checks.part2_expectations(root, [TEACHER_RUN])
    assert locks == {"teacher": sha256_of(root, "benchmark/lock-arm5-2.json")}
    assert identity == {"teacher": (lock_tree.SETTINGS_VERSION, part2_tree.TEACHER_DIGEST)}
    assert parallel == 4
    with pytest.raises(official.OfficialError, match="cannot read what the Part 2 runs"):
        record_checks.part2_expectations(root, [FINE_RUN])  # no stage 3
    assert record_checks.part2_expectations(root, []) == ({}, {}, None)


def test_default_inputs_adds_only_the_runs_asked_for(root: Path) -> None:
    settings = load_eval_settings(root / lock.SETTINGS)

    def inputs(part2: list[official.RunSpec]) -> record_checks.Inputs:
        return record_checks.default_inputs(
            root,
            lambda arm: gate.request_settings(arm, settings, root),
            IDS,
            [],
            pricing.load_prices(ROOT / pricing.PRICES, today=TODAY),
            part2=part2,
        )

    assert inputs([]).specs == official.OFFICIAL
    assert inputs([TEACHER_RUN]).specs == (*official.OFFICIAL, TEACHER_RUN)
    both = inputs([TEACHER_RUN, FINE_RUN])
    assert both.specs == (*official.OFFICIAL, TEACHER_RUN, FINE_RUN)
    assert set(both.addendum_locks) == {"teacher", "fine"} and both.teacher_parallel == 4
    with pytest.raises(official.OfficialError, match="no Part 2 runs"):
        record_checks.default_inputs(
            root,
            lambda arm: gate.request_settings(arm, settings),
            IDS,
            [],
            pricing.load_prices(ROOT / pricing.PRICES, today=TODAY),
            rehearsal=True,
            part2=[TEACHER_RUN],
        )


def test_the_scoring_lock_is_read_as_the_highest_at_each_commit(root: Path) -> None:
    """A commit holding ``lock-scoring.json`` and ``lock-scoring-2.json`` answers to the second."""
    _, lock_sha = lock.load(root / lock.LOCK)
    check = record_checks.scoring_at_commit(root, lock_sha)
    first = lock.head_commit(root)
    assert check(first) == []
    put(root, part2_tree.ASSEMBLE, "x = 'the new assembly'\n")
    commit_all(root, "C2")
    between = lock.head_commit(root)
    assert any("differs from benchmark/lock-scoring.json" in p for p in check(between))
    lock_scoring.write(root)
    commit_all(root, "C3")
    both = lock.head_commit(root)
    assert (root / "benchmark/lock-scoring.json").is_file()
    assert (root / "benchmark/lock-scoring-2.json").is_file()
    assert check(both) == []
    # the old commit still answers to the old lock, and the middle one is still wrong
    assert check(first) == [] and check(between)
    fresh = record_checks.scoring_at_commit(root, lock_sha)  # nothing cached
    assert fresh(both) == [] and fresh(between)
