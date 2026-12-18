"""The teacher's and arm 5's scoring (Phase 4 Part 2 IMPLEMENTATION doc §5.3, §5.6; its step 2 prompt §4).

As ``tests/test_assemble.py`` does: constructed run folders in ``tmp_path`` for the 210 real test calls, the
real frozen inputs (the label file is one of the inputs CI fetches). The base arm answers as GPT-4 did (842 of
959), the teacher as the floor does (624 of 959), so the teacher-beats-base rule fails; a second small world
swaps them, so it holds. No note, criterion or label is printed.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from nightingale_coxcomb import assemble
from nightingale_coxcomb.arm5 import addendum, lock_arm5
from nightingale_coxcomb.instrument.memorization import probe_patients
from nightingale_coxcomb.instrument.results import serialize
from nightingale_coxcomb.run import gate
from tests.test_assemble import (
    HAIKU,
    OPUS,
    SONNET,
    base_run,
    claude_run,
    failure_kinds,
    floor_answers,
    gpt4_answers,
    paths_for,
    probe_run,
    provenance,
    real,
    write_json,
)

TEACHER, FINE = "nc-qwen3.5-27b-teacher", "nc-qwen3.5-4b-fine"
TEACHER_DIGEST, FINE_DIGEST = "b" * 64, "c" * 64
VERSION = "0.40.22"
LOCKS = {1: b'{"stage": 1}\n', 2: b'{"stage": 2}\n', 3: b'{"stage": 3}\n'}
STAGE2_SHA = hashlib.sha256(LOCKS[2]).hexdigest()
STAGE3_SHA = hashlib.sha256(LOCKS[3]).hexdigest()
LEDGER = (
    "date,kind,provider,line,amount_usd,source,note\n"
    "2026-12-05,balance,anthropic,,10.85,Console,a balance\n"
    '2026-12-17,balance,gpu,,10.00,RunPod,"starting deposit"\n'
    '2026-12-17,charge,gpu,4,0.01,RunPod,"terminate test (Part 1 doc): about 5 minutes"\n'
    '2026-12-17,charge,gpu,4,0.80,RunPod,"Part 1 rental (doc): the toy"\n'
    '2026-12-19,charge,gpu,4,1.50,RunPod,"rental A, the teacher (doc)"\n'
    '2026-12-21,charge,gpu,4,0.25,RunPod,"rental B, training"\n'
    '2026-12-30,charge,gpu,4,9.99,RunPod,"a later rental (doc)"\n'
    "2026-12-18,charge,anthropic,2,0.30,runner,run eval-v1-haiku; batch msgbatch_1\n"
)


def stage_files(root: Path, *, fine: bool = True) -> None:
    arm5 = root / "benchmark/arm5"
    arm5.mkdir(parents=True, exist_ok=True)
    (arm5 / "addendum-1.toml").write_text(
        f'stage = 1\n[teacher]\nmodel = "{TEACHER}"\nollama_version = "{VERSION}"\n', "utf-8"
    )
    (arm5 / "addendum-2.toml").write_text(
        'stage = 2\n[card]\ngpu = "RTX 3090"\ncloud = "community"\nprice_usd_per_hour = "0.237"\n'
        f'price_read_on = "2026-12-17"\n[teacher]\nollama_manifest_digest = "{TEACHER_DIGEST}"\n'
        "parallel = 4\n",
        "utf-8",
    )
    for stage, body in LOCKS.items():
        if stage < 3 or fine:
            (root / f"benchmark/lock-arm5-{stage}.json").write_bytes(body)
    if fine:
        (arm5 / "addendum-3.toml").write_text(
            f'stage = 3\nexported_gguf_sha256 = "{"e" * 64}"\n'
            f'ollama_manifest_digest = "{FINE_DIGEST}"\nadapter_sha256 = "{"f" * 64}"\nchosen_epoch = 2\n'
            'teacher_gpu = "RTX 3090"\nteacher_cloud = "community"\n'
            'teacher_price_usd_per_hour = "0.237"\ntraining_gpu = "RTX 3090"\n'
            'training_cloud = "community"\ntraining_price_usd_per_hour = "0.25"\n',
            "utf-8",
        )


def ollama_run(
    folder: Path,
    model: str,
    answers: Callable[[assemble.TestCall], str],
    *,
    stage_sha: str,
    digest: str,
    day: str,
    special: dict[str, Callable[[dict[str, Any]], None]] | None = None,
) -> None:
    folder.mkdir(parents=True)
    for index, call in enumerate(real().calls):
        record = {
            "request_id": call.request_id,
            "outcome": "reply",
            "reply": {
                "message": {"content": answers(call)},
                "done_reason": "stop",
                "eval_count": 300 + index % 3,
                "prompt_eval_count": 1500 + index,
                "load_duration": 0,
            },
            "provenance": provenance(
                model,
                "ollama",
                seconds=7.0 + index % 4,
                addendum_lock_sha256=stage_sha,
                started_utc=f"{day}T10:{index // 60:02d}:{index % 60:02d}Z",
                ollama={"version": VERSION, "model_digest": digest},
            ),
        }
        if special and call.request_id in special:
            special[call.request_id](record)
        write_json(folder / f"{call.request_id}.reply.json", record)
    write_json(
        folder / "invocation-1.json",
        {
            "n": 1,
            "parallel": 4,
            "started_utc": f"{day}T10:00:00Z",
            "ended_utc": f"{day}T10:30:00Z",
            "seconds": 1800.0,
            "sent": 150,
            "skipped": 0,
            "no_reply": 0,
            "ended_by": "RunStopped",
        },
    )
    write_json(
        folder / "invocation-2.json",
        {
            "n": 2,
            "parallel": 4,
            "started_utc": f"{day}T11:00:00Z",
            "ended_utc": f"{day}T11:10:00Z",
            "seconds": 600.0,
            "sent": 60,
            "skipped": 150,
            "no_reply": 0,
            "ended_by": None,
        },
    )


def with_part2(paths: assemble.Paths, root: Path) -> assemble.Paths:
    (root / "docs").mkdir(exist_ok=True)
    (root / "docs/spend-ledger.csv").write_text(LEDGER, "utf-8")
    return dataclasses.replace(
        paths,
        addendum_dir=root / "benchmark/arm5",
        stage_lock_dir=root / "benchmark",
        ledger=root / "docs/spend-ledger.csv",
        teacher_results=root / "results/eval-v1-teacher.json",
        teacher_extras=root / "results/eval-v1-teacher-extras.json",
        arm5_results=root / "results/eval-v1-arm5.json",
        arm5_extras=root / "results/eval-v1-arm5-extras.json",
    )


@dataclasses.dataclass
class World:
    paths: assemble.Paths
    phase3: assemble.Built  # built before any Part 2 folder existed
    root: Path


@pytest.fixture(scope="module")
def world(tmp_path_factory: pytest.TempPathFactory) -> World:
    root = tmp_path_factory.mktemp("part2")
    runs = root / "runs"
    claude_run(runs / "eval-v1-haiku", HAIKU, gpt4_answers)
    claude_run(runs / "eval-v1-sonnet", SONNET, floor_answers)
    claude_run(runs / "eval-v1-opus", OPUS, gpt4_answers, failure_kinds())
    base_run(runs / "eval-v1-base", gpt4_answers)
    for n in range(2, 6):
        claude_run(runs / f"eval-v1-haiku-run{n}", HAIKU, floor_answers if n == 5 else gpt4_answers)
    probe_run(runs / "eval-v1-probe", probe_patients(sorted(real().notes))[0])
    paths = with_part2(paths_for(root, runs), root)
    phase3 = assemble.build(paths)
    stage_files(root)
    ollama_run(
        runs / "eval-v1-teacher", TEACHER, floor_answers, stage_sha=STAGE2_SHA,
        digest=TEACHER_DIGEST, day="2026-12-19",
    )  # fmt: skip
    ollama_run(
        runs / "eval-v1-fine", FINE, gpt4_answers, stage_sha=STAGE3_SHA,
        digest=FINE_DIGEST, day="2026-12-21",
    )  # fmt: skip
    return World(paths, phase3, root)


def document(body: bytes) -> dict[str, Any]:
    value = json.loads(body)
    assert isinstance(value, dict)
    return value


# --- Phase 3's record does not move ------------------------------------------------------------------------


def test_phase_3s_pair_rebuilds_byte_for_byte_with_both_part_2_folders_present(
    world: World,
) -> None:
    assert (world.paths.runs / "eval-v1-teacher").is_dir()
    assert (world.paths.runs / "eval-v1-fine").is_dir()
    again = assemble.build(world.paths)
    assert again.results == world.phase3.results
    assert again.extras == world.phase3.extras


def test_arm_ids_and_build_are_still_phase_3s() -> None:
    assert list(assemble.ARM_RUNS) == [HAIKU, SONNET, OPUS, "open-base"]
    assert assemble.ARM_RUNS["open-base"] == "eval-v1-base"


def test_the_four_phase_3_arms_and_the_floor_are_the_same_bytes_in_arm_5s_results(
    world: World,
) -> None:
    phase3 = document(world.phase3.results)
    arm5 = document(assemble.build_arm5(world.paths).results)
    for result_id in (HAIKU, SONNET, OPUS, "open-base"):
        assert serialize(arm5["results"][result_id]) == serialize(phase3["results"][result_id]), (
            result_id
        )
    assert serialize(arm5["floor"]) == serialize(phase3["floor"])
    assert arm5["results"]["gpt-4"] == phase3["results"]["gpt-4"]
    assert arm5["n"] == phase3["n"] and arm5["redraws"] == phase3["redraws"]
    assert arm5["memorization"] == phase3["memorization"]


# --- the teacher's scoring ---------------------------------------------------------------------------------


def test_the_teachers_score_holds_the_base_arm_and_the_teacher_and_the_rule(world: World) -> None:
    built = assemble.build_teacher(world.paths)
    results = document(built.results)
    assert list(results["results"]) == ["open-base", "teacher"]
    teacher = results["results"]["teacher"]
    assert teacher["role"] == "reference" and teacher["time"] is None and teacher["cost"] is None
    assert teacher["figures"]["accuracy"]["count"] == 624  # as the floor answers
    assert results["results"]["open-base"]["figures"]["accuracy"]["count"] == 842
    assert results["results"]["open-base"]["time"]["kind"] == "local"
    assert results["memorization"] is None and "gpt-4" not in results["results"]
    rule = results["comparisons"]["teacher_rule"]
    assert rule["holds"] is False  # the teacher is worse than the base arm here
    difference = rule["comparison"]["difference"]
    assert (difference["numerator_a"], difference["numerator_b"]) == (624, 842)
    assert difference["interval"]["level"] == 0.95
    assert [p["result"] for p in results["comparisons"]["primaries"]] == [None, None, None]
    assert results["comparisons"]["secondaries"] == []


def test_the_teacher_beats_base_rule_holds_when_the_teacher_is_better(
    tmp_path: Path,
) -> None:
    runs = tmp_path / "runs"
    base_run(runs / "eval-v1-base", floor_answers)
    paths = with_part2(paths_for(tmp_path, runs), tmp_path)
    stage_files(tmp_path, fine=False)
    ollama_run(
        runs / "eval-v1-teacher", TEACHER, gpt4_answers, stage_sha=STAGE2_SHA,
        digest=TEACHER_DIGEST, day="2026-12-19",
    )  # fmt: skip
    rule = document(assemble.build_teacher(paths).results)["comparisons"]["teacher_rule"]
    assert rule["holds"] is True and rule["comparison"]["difference"]["interval"]["low"] > 0


def test_the_teachers_extras_hold_what_the_frozen_schema_has_no_place_for(world: World) -> None:
    extras = document(assemble.build_teacher(world.paths).extras)
    assert extras["schema"] == assemble.SCHEMA_TEACHER_EXTRAS and extras["n"] == 959
    teacher = extras["teacher"]
    assert teacher["model"] == TEACHER and teacher["ollama_manifest_digest"] == TEACHER_DIGEST
    assert teacher["tokens"]["eval_count"]["replies"] == 210
    assert teacher["tokens"]["largest_prompt_eval_count"] == 1500 + 209
    assert teacher["run"] == {"failed_attempts": 0, "no_reply": 0, "reply_from_another_model": 0}
    timing = teacher["timing"]
    assert timing["label"] == "under parallel load (P = 4)" and timing["parallel"] == 4
    assert timing["answered_call_seconds"]["replies"] == 210
    assert timing["answered_call_seconds"]["largest"] == 10.0
    assert [(i["n"], i["seconds"], i["sent"]) for i in timing["invocations"]] == [
        (1, 1800.0, 150),
        (2, 600.0, 60),
    ]
    assert teacher["card"] == {
        "cloud": "community",
        "gpu": "RTX 3090",
        "price_read_on": "2026-12-17",
        "price_usd_per_hour": "0.237",
    }
    assert extras["base"]["tokens"]["eval_count"]["replies"] == 210


# --- arm 5's scoring --------------------------------------------------------------------------------------


def test_arm_5s_score_adds_the_teacher_and_arm_5_and_p2(world: World) -> None:
    results = document(assemble.build_arm5(world.paths).results)
    assert set(results["results"]) == {
        HAIKU,
        SONNET,
        OPUS,
        "open-base",
        "open-fine-tuned",
        "teacher",
        "gpt-4",
    }
    fine = results["results"]["open-fine-tuned"]
    assert fine["role"] == "arm" and fine["time"]["kind"] == "local"
    assert results["results"]["teacher"]["time"] is None
    p2 = next(p for p in results["comparisons"]["primaries"] if p["name"] == "P2")
    assert p2["result"] is not None and p2["result"]["comparison"]["a"] == "open-fine-tuned"
    pairs = {(c["a"], c["b"]) for c in results["comparisons"]["secondaries"]}
    assert ("teacher", "open-fine-tuned") in pairs
    assert results["comparisons"]["teacher_rule"]["holds"] is False
    assert results["memorization"] is not None


def test_arm_5s_one_time_costs_are_the_ledgers_gpu_charges_up_to_its_last_reply(
    world: World,
) -> None:
    results = document(assemble.build_arm5(world.paths).results)
    costs = results["results"]["open-fine-tuned"]["one_time_costs"]
    assert (
        [(item["label"], item["usd"]) for item in costs["items"]]
        == [
            ("2026-12-17: terminate test", "0.01"),
            ("2026-12-17: Part 1 rental", "0.8"),
            ("2026-12-19: rental A, the teacher", "1.5"),
            ("2026-12-21: rental B, training", "0.25"),
        ]
    )  # the 12-30 row is after arm 5's last reply (12-21); the balance and anthropic rows are not charges
    assert costs["total_usd"] == "2.56"
    for other in ("open-base", "teacher", HAIKU):
        assert results["results"][other]["one_time_costs"] is None


def test_a_later_ledger_row_never_changes_the_rebuilt_file(world: World) -> None:
    before = assemble.build_arm5(world.paths)
    ledger = world.paths.ledger
    text = ledger.read_text("utf-8")
    ledger.write_text(
        text + "2027-01-05,charge,gpu,4,3.00,RunPod,a rental after the score\n", "utf-8"
    )
    try:
        assert assemble.build_arm5(world.paths).results == before.results
    finally:
        ledger.write_text(text, "utf-8")


def test_a_ledger_with_no_gpu_charge_refuses_the_build(world: World, tmp_path: Path) -> None:
    empty = tmp_path / "ledger.csv"
    empty.write_text(
        LEDGER.splitlines()[0] + "\n2026-12-05,balance,anthropic,,10.85,c,n\n", "utf-8"
    )
    with pytest.raises(assemble.AssembleError, match="no gpu charge row"):
        assemble.build_arm5(dataclasses.replace(world.paths, ledger=empty))


def test_arm_5s_extras_hold_the_teachers_and_its_own_facts(world: World) -> None:
    extras = document(assemble.build_arm5(world.paths).extras)
    assert extras["schema"] == assemble.SCHEMA_ARM5_EXTRAS
    assert extras["teacher"]["timing"]["label"] == "under parallel load (P = 4)"
    fine = extras["fine"]
    assert fine["model"] == FINE and fine["ollama_version"] == VERSION
    assert fine["tokens"]["eval_count"]["replies"] == 210
    assert fine["stage3"]["chosen_epoch"] == 2 and fine["stage3"]["training_gpu"] == "RTX 3090"
    assert fine["stage3"]["ollama_manifest_digest"] == FINE_DIGEST


# --- what a Part 2 run must carry ------------------------------------------------------------------------


def broken(tmp_path: Path, world: World, **kwargs: Any) -> assemble.Paths:
    """The base arm and a teacher run made with ``kwargs`` in place of the good ones."""
    runs = tmp_path / "runs"
    base_run(runs / "eval-v1-base", gpt4_answers)
    paths = with_part2(paths_for(tmp_path, runs), tmp_path)
    stage_files(tmp_path, fine=False)
    options: dict[str, Any] = {
        "stage_sha": STAGE2_SHA,
        "digest": TEACHER_DIGEST,
        "day": "2026-12-19",
        **kwargs,
    }
    ollama_run(runs / "eval-v1-teacher", options.pop("model", TEACHER), floor_answers, **options)
    return paths


def test_a_record_with_another_stage_lock_hash_refuses_the_build(
    tmp_path: Path, world: World
) -> None:
    paths = broken(tmp_path, world, stage_sha="0" * 64)
    with pytest.raises(assemble.AssembleError, match="arm-5 stage lock hash is not the current"):
        assemble.build_teacher(paths)


def test_a_record_with_no_stage_lock_hash_refuses_the_build(tmp_path: Path, world: World) -> None:
    paths = broken(tmp_path, world, stage_sha=None)
    with pytest.raises(assemble.AssembleError, match="arm-5 stage lock hash"):
        assemble.build_teacher(paths)


def test_replies_under_another_digest_refuse_the_build_with_a_count(
    tmp_path: Path, world: World
) -> None:
    paths = broken(tmp_path, world, digest="0" * 64)
    with pytest.raises(assemble.AssembleError, match="210 replies were answered under another"):
        assemble.build_teacher(paths)


def test_one_reply_under_another_version_is_counted(tmp_path: Path, world: World) -> None:
    some = real().calls[7].request_id
    paths = broken(
        tmp_path,
        world,
        special={some: lambda record: record["provenance"]["ollama"].update(version="0.0.1")},
    )
    with pytest.raises(
        assemble.AssembleError, match=rf"1 replies were answered under another.*{some}"
    ):
        assemble.build_teacher(paths)


def test_a_teacher_run_that_asked_another_model_refuses_the_build(
    tmp_path: Path, world: World
) -> None:
    paths = broken(tmp_path, world, model="nc-qwen3.5-4b-base")
    with pytest.raises(assemble.AssembleError, match="asked another model"):
        assemble.build_teacher(paths)


def test_a_missing_run_folder_or_stage_lock_refuses_the_build(tmp_path: Path, world: World) -> None:
    paths = broken(tmp_path, world)
    (tmp_path / "benchmark/lock-arm5-2.json").unlink()
    with pytest.raises(assemble.AssembleError, match="stage 2 has no arm-5 lock"):
        assemble.build_teacher(paths)
    with pytest.raises(assemble.AssembleError, match="no run folder"):
        assemble.build_arm5(dataclasses.replace(world.paths, runs=tmp_path / "nowhere"))


def test_an_addendum_without_a_value_is_refused_not_defaulted(tmp_path: Path, world: World) -> None:
    paths = broken(tmp_path, world)
    (tmp_path / "benchmark/arm5/addendum-2.toml").write_text("stage = 2\n", "utf-8")
    with pytest.raises(assemble.AssembleError, match=r"no card|no teacher\.parallel"):
        assemble.build_teacher(paths)


# --- the stage lock, found as the real code finds it ---------------------------------------------------


def test_the_stage_lock_is_found_as_lock_arm5_current_finds_it(tmp_path: Path) -> None:
    (tmp_path / "benchmark").mkdir()
    for name in (
        "lock-arm5-1.json",
        "lock-arm5-2.json",
        "lock-arm5-2-2.json",
        "lock-arm5-2-3.json",
    ):
        (tmp_path / "benchmark" / name).write_text("{}", "utf-8")
    for stage in (1, 2):
        real_one = lock_arm5.current(tmp_path, stage)
        assert real_one is not None
        assert assemble.stage_lock_path(tmp_path / "benchmark", stage) == tmp_path / real_one
    with pytest.raises(assemble.AssembleError, match="stage 3 has no arm-5 lock"):
        assemble.stage_lock_path(tmp_path / "benchmark", 3)
    (tmp_path / "benchmark/lock-arm5-1-3.json").write_text("{}", "utf-8")  # a gap
    with pytest.raises(assemble.AssembleError, match="gap"):
        assemble.stage_lock_path(tmp_path / "benchmark", 1)
    (tmp_path / "benchmark/lock-arm5-oops.json").write_text("{}", "utf-8")
    with pytest.raises(assemble.AssembleError, match="is not an arm-5 lock's name"):
        assemble.stage_lock_path(tmp_path / "benchmark", 2)


def test_the_real_stage_locks_and_addenda_read_as_the_real_code_reads_them() -> None:
    paths = assemble.Paths()
    root = Path(__file__).resolve().parents[1]
    paths = dataclasses.replace(
        paths,
        addendum_dir=root / paths.addendum_dir,
        stage_lock_dir=root / paths.stage_lock_dir,
    )
    stages = assemble.read_stages(paths, fine=False)
    stage1, stage2 = addendum.load_stage1(root), addendum.load_stage2(root)
    assert stages.teacher_model == stage1.teacher.model == "nc-qwen3.5-27b-teacher"
    assert stages.teacher_ollama_version == stage1.teacher.ollama_version
    assert stages.teacher_digest == stage2.teacher.ollama_manifest_digest
    assert stages.teacher_parallel == stage2.teacher.parallel == 4
    current = lock_arm5.current(root, 2)
    assert current is not None
    assert stages.stage2_lock_sha256 == hashlib.sha256((root / current).read_bytes()).hexdigest()
    assert stages.card["gpu"] == stage2.card.gpu


def test_the_models_the_assembly_names_are_the_gates() -> None:
    assert assemble.FINE_MODEL == gate.FINE_MODEL == addendum.FINE_MODEL


# --- writing once, and the check ----------------------------------------------------------------------


def test_each_pair_is_written_once_and_checked_byte_for_byte(
    world: World, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    paths = dataclasses.replace(
        world.paths,
        results=tmp_path / "eval-v1.json",
        extras=tmp_path / "eval-v1-extras.json",
        teacher_results=tmp_path / "t.json",
        teacher_extras=tmp_path / "t-extras.json",
        arm5_results=tmp_path / "a.json",
        arm5_extras=tmp_path / "a-extras.json",
    )
    assert assemble.run_check(paths) == assemble.EXIT_OK
    assert capsys.readouterr().out == "assemble check: no official results yet; nothing to check\n"
    assemble.run_write_teacher(paths)
    assert not paths.results.exists() and not paths.arm5_results.exists()
    with pytest.raises(assemble.AssembleError, match="written once"):
        assemble.run_write_teacher(paths)
    capsys.readouterr()
    assert assemble.run_check(paths) == assemble.EXIT_OK
    out = capsys.readouterr().out
    assert "nothing to check" in out and f"{paths.teacher_results} matches" in out
    assemble.run_write_arm5(paths)
    with pytest.raises(assemble.AssembleError, match="written once"):
        assemble.run_write_arm5(paths)
    assert assemble.run_check(paths) == assemble.EXIT_OK
    # a changed byte, then a pair with one file missing
    paths.arm5_results.write_bytes(paths.arm5_results.read_bytes() + b" ")
    assert assemble.run_check(paths) == assemble.EXIT_FAILED
    assert f"{paths.arm5_results} differs from a fresh build" in capsys.readouterr().err
    paths.arm5_results.unlink()
    assert assemble.run_check(paths) == assemble.EXIT_FAILED
    assert "one file without the other" in capsys.readouterr().err


def test_a_write_refuses_if_either_file_of_the_pair_exists(world: World, tmp_path: Path) -> None:
    paths = dataclasses.replace(
        world.paths, teacher_results=tmp_path / "t.json", teacher_extras=tmp_path / "t-extras.json"
    )
    paths.teacher_extras.write_text("{}", "utf-8")
    with pytest.raises(assemble.AssembleError, match="already exists"):
        assemble.run_write_teacher(paths)
    assert not paths.teacher_results.exists()


# --- what the reveals print, read from the real results files ----------------------------------------


def test_the_teachers_summary_is_four_lines_and_no_label_a_judgment_or_other_arm(
    world: World,
) -> None:
    from nightingale_coxcomb.run import cli

    lines = cli.teacher_summary_lines(document(assemble.build_teacher(world.paths).results))
    assert lines == [
        "N = 959 judgments",
        "teacher accuracy over N: 65.1% (624 of 959), 95% interval "
        + lines[1].split("95% interval ")[1],
        "teacher minus base: -22.7 points, 95% interval " + lines[2].split("95% interval ")[1],
        "the teacher-beats-base rule does not hold",
    ]
    assert all(" to " in line for line in lines[1:3])


def test_arm_5s_summary_names_p2_its_wording_the_teacher_and_the_gap(world: World) -> None:
    from nightingale_coxcomb.run import cli

    lines = cli.arm5_summary_lines(document(assemble.build_arm5(world.paths).results))
    assert lines[0] == "N = 959 judgments"
    assert lines[1].startswith("P2 (open-fine-tuned minus open-base): 0.0 points, 98.3% interval ")
    assert lines[1].endswith(
        "not distinguishable on this benchmark"
    )  # fine answers as the base does
    assert lines[2].startswith("teacher accuracy over N: 65.1% (624 of 959), 95% interval ")
    assert lines[3].startswith("teacher minus arm 5: -22.7 points, 95% interval ")
    assert len(lines) == 4
