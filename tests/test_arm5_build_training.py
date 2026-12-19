"""The training file and its two one-way doors (Phase 4 Part 1 IMPLEMENTATION doc §10.1; planning/05 §3.1)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from nightingale_coxcomb.arm5 import addendum, build_training, draws
from nightingale_coxcomb.arm5 import cli as arm5_cli
from nightingale_coxcomb.instrument.request_builder import MatchingCall
from nightingale_coxcomb.run import store
from nightingale_coxcomb.run.records import Outcome, ReplyRecord
from nightingale_coxcomb.testset.tokens import ASSISTANT_OPEN_THINKING_OFF
from tests.runs import (
    a_call,
    ollama_response,
    provenance,
    reply_record,
    request_record,
)

ROOT = Path(__file__).resolve().parents[1]
MODEL = "nc-qwen3.5-27b-teacher"
DIGEST = "c" * 64
TEACHER = build_training.Teacher(MODEL, DIGEST, "--teacher-digest")
TREC = frozenset(f"trec-2021{n}" for n in range(1, 76))
HELD = frozenset(draws.held_out(TREC, 20261202))
TRAIN_PATIENT = sorted(TREC - HELD)[0]
HELD_PATIENT = sorted(HELD)[0]
GOOD = '{"0": ["r", [0], "included"], "1": ["r", [1], "included"]}'


def count(_prompt: str) -> int:
    return 10  # what the fake replies say for prompt_eval_count


def builder(pairs: Any) -> list[MatchingCall]:
    return [
        a_call(nct, kind, patient) for patient, nct in pairs for kind in ("inclusion", "exclusion")
    ]


def teacher_record(
    call: MatchingCall,
    content: str = GOOD,
    *,
    model: str = MODEL,
    digest: str = DIGEST,
    outcome: Outcome = "reply",
    **reply_changes: Any,
) -> ReplyRecord:
    base = provenance("ollama")
    assert base.ollama is not None
    given = base.model_copy(
        update={
            "requested_model": model,
            "answering_model": None if outcome == "no reply" else model,
            "ollama": base.ollama.model_copy(update={"model_digest": digest}),
        }
    )
    reply = None
    if outcome != "no reply":
        reply = {**ollama_response(content), "model": model, **reply_changes}
    return ReplyRecord(
        request_id=call.request_id,
        outcome=outcome,
        reply=reply,
        provenance=given,
    )


def save(directory: Path, call: MatchingCall, record: ReplyRecord, backend: str = "ollama") -> None:
    directory.mkdir(parents=True, exist_ok=True)
    store.save_request(directory, request_record(call, backend))
    store.save_reply(directory, record)


def a_folder(tmp_path: Path, name: str, *items: Any) -> tuple[str, Path]:
    directory = tmp_path / name
    for item in items:
        call, record, *backend = item
        save(directory, call, record, *backend)
    return name, directory


def build(training: Any, validation: Any, **changes: Any) -> build_training.Built:
    arguments: dict[str, Any] = {
        "trec_ids": TREC,
        "held_out": HELD,
        "teacher": TEACHER,
        "builder": builder,
        "count": count,
        "tokenizer_sha256": "f" * 64,
    }
    arguments.update(changes)
    return build_training.build(training, validation, **arguments)


def training_call(n: int = 1, patient: str = TRAIN_PATIENT) -> MatchingCall:
    return a_call(f"NCT{n:08d}", "inclusion", patient)


def good_run(tmp_path: Path, name: str, patient: str, n: int = 1) -> tuple[str, Path]:
    call = training_call(n, patient)
    return a_folder(tmp_path, name, (call, teacher_record(call)))


def test_a_kept_reply_is_the_rendered_prompt_and_the_verbatim_completion(tmp_path: Path) -> None:
    call = training_call()
    content = (
        '{"0": ["é ☃\u2028\u0085 line\\nbreak\\r", [0], "included"],\n "1": ["r", [1], "included"]}'
    )
    training = a_folder(tmp_path, "t", (call, teacher_record(call, content)))
    built = build([training], [good_run(tmp_path, "v", HELD_PATIENT, 2)])
    [record] = built.training
    assert record["completion"] == content + "<|im_end|>"
    assert (
        record["prompt"].endswith(ASSISTANT_OPEN_THINKING_OFF)
        and "<think>\n\n</think>" in record["prompt"]
    )
    assert "SYSTEM é" in record["prompt"] and record["prompt_tokens"] == 10
    assert record["provenance"]["run_id"] == "t"
    assert record["provenance"]["model_digest"] == DIGEST
    assert len(record["provenance"]["reply_sha256"]) == 64
    line = build_training.jsonl(built.training)
    assert json.loads(line.decode("utf-8").split("\n")[0]) == record, "byte-for-byte round trip"
    assert built.summary["counts"]["training"]["kept"] == 1
    assert built.summary["tokenizer_sha256"] == "f" * 64
    assert built.summary["runs"]["t"]["replies"] == 1


def test_drops_are_counted_by_kind_and_nothing_else_is_dropped(tmp_path: Path) -> None:
    calls = [training_call(n) for n in range(1, 6)]
    items = [
        (calls[0], teacher_record(calls[0])),
        (calls[1], teacher_record(calls[1], "not json")),
        (calls[2], teacher_record(calls[2], done_reason="length")),
        (calls[3], teacher_record(calls[3], outcome="no reply")),
        (calls[4], teacher_record(calls[4], '{"0": ["r", [0], "included"]}')),  # skips a criterion
    ]
    built = build([a_folder(tmp_path, "t", *items)], [good_run(tmp_path, "v", HELD_PATIENT, 9)])
    assert built.summary["counts"]["training"] == {
        "kept": 2,
        "unparseable": 1,
        "cut off": 1,
        "refused": 0,
        "no reply": 1,
        "tokenizer gap": 0,
    }
    assert [r["request_id"] for r in built.training] == [calls[0].request_id, calls[4].request_id]


# --- the two one-way doors and the other refusals --------------------------------------------


def test_a_sigir_patient_is_refused(tmp_path: Path) -> None:
    sigir = a_call(patient="sigir-20141")
    training = a_folder(tmp_path, "t", (sigir, teacher_record(sigir)))
    with pytest.raises(build_training.BuildRefused, match="not a TREC 2021 patient"):
        build([training], [good_run(tmp_path, "v", HELD_PATIENT)])


def test_a_claude_reply_is_refused(tmp_path: Path) -> None:
    call = training_call()
    record = reply_record(call, "anthropic-batch")
    training = a_folder(tmp_path, "t", (call, record, "anthropic-batch"))
    with pytest.raises(build_training.BuildRefused, match="never training data"):
        build([training], [good_run(tmp_path, "v", HELD_PATIENT, 2)])


def test_the_base_arms_reply_is_refused(tmp_path: Path) -> None:
    call = training_call()
    base = teacher_record(call, model="nc-qwen3.5-4b-base")
    with pytest.raises(build_training.BuildRefused, match="not the teacher"):
        build([a_folder(tmp_path, "t", (call, base))], [good_run(tmp_path, "v", HELD_PATIENT, 2)])


def test_the_teachers_name_with_another_digest_is_refused(tmp_path: Path) -> None:
    call = training_call()
    other = teacher_record(call, digest="d" * 64)
    with pytest.raises(build_training.BuildRefused, match="digest"):
        build([a_folder(tmp_path, "t", (call, other))], [good_run(tmp_path, "v", HELD_PATIENT, 2)])


def test_a_held_out_patient_never_goes_to_training(tmp_path: Path) -> None:
    with pytest.raises(build_training.BuildRefused, match="held-out"):
        build(
            [good_run(tmp_path, "t", HELD_PATIENT)],
            [good_run(tmp_path, "v", sorted(HELD)[1], 2)],
        )


def test_a_training_patient_never_goes_to_validation(tmp_path: Path) -> None:
    with pytest.raises(build_training.BuildRefused, match="not held out"):
        build(
            [good_run(tmp_path, "t", TRAIN_PATIENT)],
            [good_run(tmp_path, "v", sorted(TREC - HELD)[1], 2)],
        )


def test_a_request_id_twice_is_refused(tmp_path: Path) -> None:
    call = training_call()
    one = a_folder(tmp_path, "t1", (call, teacher_record(call)))
    two = a_folder(tmp_path, "t2", (call, teacher_record(call)))
    with pytest.raises(build_training.BuildRefused, match="twice"):
        build([one, two], [good_run(tmp_path, "v", HELD_PATIENT, 2)])


def test_a_prompt_whose_count_differs_is_refused(tmp_path: Path) -> None:
    with pytest.raises(build_training.BuildRefused, match="tokens"):
        build(
            [good_run(tmp_path, "t", TRAIN_PATIENT)],
            [good_run(tmp_path, "v", HELD_PATIENT, 2)],
            count=lambda _p: 11,
        )


# U+037E GREEK QUESTION MARK: NFC makes it ";". The pinned tokenizer.json normalizes with NFC; Ollama's
# llama.cpp does not, so it reads the raw character as more tokens (rental A's sample, 2026-12-19).
GREEK_QUESTION_MARK = "\u037e"


def nfc_call(n: int = 1) -> MatchingCall:
    import dataclasses

    return dataclasses.replace(
        training_call(n), user=f"USER 0. a sentence{GREEK_QUESTION_MARK}\n1. b."
    )


def nfc_builder(pairs: Any) -> list[MatchingCall]:
    swapped = {nfc_call(2).request_id: nfc_call(2)}  # call 2 only; the others stay plain
    return [swapped.get(c.request_id, c) for c in builder(pairs)]


def test_a_count_gap_nfc_explains_is_dropped_counted_and_listed(tmp_path: Path) -> None:
    plain, odd = training_call(1), nfc_call(2)
    training = a_folder(tmp_path, "t", (plain, teacher_record(plain)), (odd, teacher_record(odd)))
    built = build(
        [training],
        [good_run(tmp_path, "v", HELD_PATIENT, 9)],
        builder=nfc_builder,
        count=lambda p: 9 if GREEK_QUESTION_MARK in p else 10,  # Ollama said 10 for both
    )
    assert [r["request_id"] for r in built.training] == [plain.request_id]
    assert built.summary["counts"]["training"]["tokenizer gap"] == 1
    assert built.summary["counts"]["training"]["kept"] == 1
    assert built.summary["counts"]["validation"]["tokenizer gap"] == 0
    assert built.summary["tokenizer_gaps"] == {
        odd.request_id: {"counter": 9, "ollama": 10, "split": "training"}
    }


def test_a_count_gap_without_an_nfc_change_still_refuses(tmp_path: Path) -> None:
    with pytest.raises(build_training.BuildRefused, match="tokens"):
        build(
            [good_run(tmp_path, "t", TRAIN_PATIENT)],
            [good_run(tmp_path, "v", HELD_PATIENT, 2)],
            count=lambda _p: 9,  # Ollama counted more, and NFC changes nothing: not explained
        )


def test_an_nfc_prompt_the_counter_counts_higher_still_refuses(tmp_path: Path) -> None:
    odd = nfc_call(2)
    with pytest.raises(build_training.BuildRefused, match="tokens"):
        build(
            [a_folder(tmp_path, "t", (odd, teacher_record(odd)))],
            [good_run(tmp_path, "v", HELD_PATIENT, 9)],
            builder=nfc_builder,
            count=lambda _p: 11,  # NFC only ever makes the counter's side shorter
        )


def test_a_rebuilt_prompt_that_differs_from_the_sent_one_is_refused(tmp_path: Path) -> None:
    def other(pairs: Any) -> list[MatchingCall]:
        import dataclasses

        return [dataclasses.replace(c, user="another") for c in builder(pairs)]

    with pytest.raises(build_training.BuildRefused, match="not the one that was sent"):
        build(
            [good_run(tmp_path, "t", TRAIN_PATIENT)],
            [good_run(tmp_path, "v", HELD_PATIENT, 2)],
            builder=other,
        )


def test_a_filled_window_refuses(tmp_path: Path) -> None:
    call = training_call()
    filled = teacher_record(call, eval_count=16374)
    with pytest.raises(build_training.BuildRefused, match="not an answer"):
        build([a_folder(tmp_path, "t", (call, filled))], [good_run(tmp_path, "v", HELD_PATIENT, 2)])


def test_no_run_of_either_split_is_refused(tmp_path: Path) -> None:
    good = good_run(tmp_path, "t", TRAIN_PATIENT)
    with pytest.raises(build_training.BuildRefused, match="at least one"):
        build([good], [])
    (tmp_path / "empty").mkdir()
    with pytest.raises(build_training.BuildRefused, match="no reply"):
        build([("empty", tmp_path / "empty")], [good])
    with pytest.raises(build_training.BuildRefused, match="no run folder"):
        build([("gone", tmp_path / "gone")], [good])


# --- the command ------------------------------------------------------------------------------


def a_root(tmp_path: Path) -> Path:
    root = tmp_path / "root"
    addendum.write(root, addendum.template_stage1(ROOT))
    held = draws.Draws(20261202, tuple(draws.held_out(TREC, 20261202)), (), (), {})
    (root / draws.HELD_OUT).write_text(draws.render_held_out(held, "2026-12-17"), encoding="utf-8")
    return root


def environment(tmp_path: Path, said: list[str]) -> arm5_cli.Env:
    return arm5_cli.Env(
        say=said.append,
        root=a_root(tmp_path),
        runs_base=tmp_path / "runs",
        trec_ids=lambda: TREC,
        builder=builder,
        counter=lambda: (count, "f" * 64),
    )


def test_the_command_writes_three_files_outside_and_prints_counts_only(tmp_path: Path) -> None:
    said: list[str] = []
    env = environment(tmp_path, said)
    good_run(tmp_path / "runs", "t", TRAIN_PATIENT)
    good_run(tmp_path / "runs", "v", HELD_PATIENT, 2)
    out = tmp_path / "out"
    argv = ["build-training", "--training", "t", "--validation", "v", "--out", str(out)]
    assert arm5_cli.main(argv, env) == arm5_cli.EXIT_FAILED, "no digest yet"
    assert arm5_cli.main([*argv, "--teacher-digest", DIGEST], env) == arm5_cli.EXIT_OK
    assert sorted(p.name for p in out.iterdir()) == [
        "summary.json",
        "training.jsonl",
        "validation.jsonl",
    ]
    summary = json.loads((out / "summary.json").read_text(encoding="utf-8"))
    assert summary["teacher"] == {
        "model": MODEL,
        "model_digest": DIGEST,
        "digest_from": "--teacher-digest",
    }
    assert "SYSTEM" not in "\n".join(said) and "included" not in "\n".join(said)
    assert arm5_cli.main([*argv, "--teacher-digest", DIGEST], env) == arm5_cli.EXIT_FAILED


def test_the_command_writes_nothing_on_a_refusal(tmp_path: Path) -> None:
    said: list[str] = []
    env = environment(tmp_path, said)
    good_run(tmp_path / "runs", "t", TRAIN_PATIENT)
    sigir = a_call(patient="sigir-20141")
    a_folder(tmp_path / "runs", "v", (sigir, teacher_record(sigir)))
    out = tmp_path / "out"
    argv = ["build-training", "--training", "t", "--validation", "v", "--out", str(out)]
    assert arm5_cli.main([*argv, "--teacher-digest", DIGEST], env) == arm5_cli.EXIT_FAILED
    assert not out.exists()


def test_stage_2s_digest_wins_and_a_different_flag_is_refused(tmp_path: Path) -> None:
    said: list[str] = []
    env = environment(tmp_path, said)
    measured = addendum.Measurements.model_validate(
        {
            "gpu": "g",
            "cloud": "secure",
            "price_usd_per_hour": "0.69",
            "price_read_on": "x",
            "teacher_manifest_digest": DIGEST,
            "parallel": 4,
            "setup_minutes": "1",
            "seconds_per_valid_answer": "1",
            "train_tokens_per_second": "1",
            "mean_training_tokens": "1",
            "export_minutes": "1",
            "transfer_minutes": "1",
            "transfer_megabytes_per_second": "1",
            "peak_gpu_memory_mib": "1",
            "toy_run": "passed",
            "zero_step": "passed",
        }
    )
    from decimal import Decimal

    addendum.write(env.root, addendum.template_stage2(measured, Decimal("0")))
    good_run(tmp_path / "runs", "t", TRAIN_PATIENT)
    good_run(tmp_path / "runs", "v", HELD_PATIENT, 2)
    out = tmp_path / "out"
    argv = ["build-training", "--training", "t", "--validation", "v", "--out", str(out)]
    assert arm5_cli.main([*argv, "--teacher-digest", "d" * 64], env) == arm5_cli.EXIT_FAILED
    assert arm5_cli.main(argv, env) == arm5_cli.EXIT_OK
    summary = json.loads((out / "summary.json").read_text(encoding="utf-8"))
    assert summary["teacher"]["digest_from"] == "addendum-2"


def test_a_tampered_held_out_file_is_refused(tmp_path: Path) -> None:
    said: list[str] = []
    env = environment(tmp_path, said)
    good_run(tmp_path / "runs", "t", TRAIN_PATIENT)
    good_run(tmp_path / "runs", "v", HELD_PATIENT, 2)
    path = env.root / draws.HELD_OUT
    path.write_text(
        path.read_text().replace(HELD_PATIENT, sorted(TREC - HELD)[5]), encoding="utf-8"
    )
    argv = ["build-training", "--training", "t", "--validation", "v", "--out", str(tmp_path / "o")]
    assert arm5_cli.main([*argv, "--teacher-digest", DIGEST], env) == arm5_cli.EXIT_FAILED
