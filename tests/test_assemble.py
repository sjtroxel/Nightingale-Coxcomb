"""The scoring assembly (Phase 3 IMPLEMENTATION doc §10.2): proved before any official reply exists.

**The known answer, end to end.** Constructed official run folders, in ``tmp_path``, for the 210 test calls:
one arm whose every reply carries **GPT-4's saved labels and sentences** on every mapped criterion, one whose
replies carry **the constant-per-type floor**, and one holding **every failure kind**. The whole assembly runs
over them as if they were the official runs. The GPT-4 arm must score exactly what the committed reference
file holds for GPT-4 on the 959 (842 of 959; ruling-out recall 27 of 32, precision 27 of 40), figure for
figure; the floor arm, 624 of 959.

The test set, the alignment map, the exclusion list, the prompts, the prices and the label file are the
real, frozen ones. No note, criterion or label is printed. **These run in CI** (the label file is one of the
inputs CI fetches, ``tests/inputs.py``).
"""

from __future__ import annotations

import functools
import hashlib
import json
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

import pytest

from nightingale_coxcomb import assemble, fetch
from nightingale_coxcomb.instrument.alignment import ALIGNMENT_V1, load_map
from nightingale_coxcomb.instrument.analysis import NOT_ENOUGH_INFORMATION
from nightingale_coxcomb.instrument.exclusions import EXCLUSIONS_V2, apply, load_exclusions
from nightingale_coxcomb.instrument.labels import LABELS_ID, load_labels
from nightingale_coxcomb.instrument.memorization import probe_patients, split_note
from nightingale_coxcomb.instrument.predictions import Prediction
from nightingale_coxcomb.run import prices as pricing
from tests import inputs, old_prices
from tests.results_fixtures import ROOT

REFERENCE = ROOT / "benchmark" / "results" / "reference-gpt4.json"
BASE = "nc-qwen3.5-4b-base"
LOCAL = {"base_model": BASE, "base_digest": "d" * 64, "ollama_version": "0.40.22"}
LOCK_BYTES = (json.dumps({"a stand-in lock": True, "local": LOCAL}) + "\n").encode()
LOCK_SHA = hashlib.sha256(LOCK_BYTES).hexdigest()
HAIKU, SONNET, OPUS = "claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5"
PRICE_FILE = pricing.load_prices(old_prices.PATH, today=date(2026, 12, 15))


def usage(index: int) -> dict[str, Any]:
    """Every third call thinks 110 tokens, the rest 20 (mean 50, median 20); call 0 reads 1,000 from cache."""
    return {
        "input_tokens": 1000,
        "output_tokens": 200,
        "cache_read_input_tokens": 1000 if index == 0 else 0,
        "output_tokens_details": {"thinking_tokens": 110 if index % 3 == 0 else 20},
    }


def recorded_prices(model: str) -> dict[str, Any]:
    """What ``official-submit`` writes into a Batch record: the model's prices as they stood at submit."""
    return {
        "model": model,
        "date_read": PRICE_FILE.date_read.isoformat(),
        "source_url": PRICE_FILE.source_url,
        "prices": PRICE_FILE.for_model(model).model_dump(mode="json"),
    }


Answers = Callable[[assemble.TestCall], str]


# --- the real inputs, read once -----------------------------------------------------------------


@dataclass(frozen=True)
class Real:
    calls: tuple[assemble.TestCall, ...]
    gpt4: Mapping[
        tuple[str, int], Prediction
    ]  # (request ID, criterion number) -> GPT-4's prediction
    notes: Mapping[str, tuple[str, ...]]


@functools.cache
def real() -> Real:
    inputs.require(LABELS_ID)
    calls = assemble.read_test_set(ROOT / assemble.TEST_SET)
    data = load_labels(ROOT / fetch.MANIFEST, ROOT / fetch.RAW)
    applied = apply(data.judgments, load_exclusions(ROOT / EXCLUSIONS_V2))
    kept = {judgment.annotation_id for judgment in applied.kept}
    by_id = {p.annotation_id: p for p in data.gpt4 if p.annotation_id in kept}
    gpt4 = {
        (line.request_id, line.criterion_number): by_id[line.annotation_id]
        for line in load_map(ROOT / ALIGNMENT_V1).lines
    }
    users: dict[str, list[str]] = {}
    for call in calls:
        users.setdefault(call.patient_id, []).append(call.user)
    prompts = ROOT / assemble.PROMPT_DIR
    notes = assemble.notes_from_prompts(
        users,
        (prompts / "user.txt").read_text(encoding="utf-8"),
        (prompts / "consent.txt").read_text(encoding="utf-8"),
    )
    return Real(calls, gpt4, notes)


# --- constructed replies -----------------------------------------------------------------------


def _entry(prediction: Prediction | None, fallback: str) -> list[Any] | None:
    """One criterion's NIH-shaped answer: GPT-4's (or the fallback label), or None to leave it out."""
    if prediction is None:
        return ["r", [], fallback]
    if prediction.outcome == "missing":
        return None
    label = prediction.label if prediction.outcome == "ok" else "not a label"
    sentences: Any = list(prediction.sentences) if prediction.sentences is not None else "none"
    return ["r", sentences, label]


def gpt4_answers(call: assemble.TestCall) -> str:
    fallback = "not applicable"
    found: dict[str, Any] = {}
    for number in range(call.criterion_count):
        entry = _entry(real().gpt4.get((call.request_id, number)), fallback)
        if entry is not None:
            found[str(number)] = entry
    return json.dumps(found)


def floor_answers(call: assemble.TestCall) -> str:
    label = NOT_ENOUGH_INFORMATION if call.kind == "inclusion" else "not excluded"
    return json.dumps({str(n): ["r", "none", label] for n in range(call.criterion_count)})


def provenance(model: str, backend: str, **extra: Any) -> dict[str, Any]:
    return {
        "backend": backend,
        "requested_model": model,
        "answering_model": extra.pop("answering", model),
        "lock_sha256": extra.pop("lock_sha256", LOCK_SHA),
        "seconds": extra.pop("seconds", None),
        **extra,
    }


def claude_record(call: assemble.TestCall, model: str, text: str, **kind: Any) -> dict[str, Any]:
    message = {
        "model": kind.get("answering", model),
        "stop_reason": kind.get("stop", "end_turn"),
        "content": [{"type": "thinking", "thinking": ""}, {"type": "text", "text": text}],
        "usage": usage(real().calls.index(call)),
    }
    return {
        "request_id": call.request_id,
        "outcome": "reply",
        "reply": message,
        "provenance": provenance(model, "anthropic-batch", answering=kind.get("answering", model)),
    }


def no_reply_record(call: assemble.TestCall, model: str) -> dict[str, Any]:
    return {
        "request_id": call.request_id,
        "outcome": "no reply",
        "reply": None,
        "provenance": provenance(model, "anthropic-batch", answering=None),
    }


def write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value), encoding="utf-8")


def claude_run(
    folder: Path, model: str, answers: Answers, special: Mapping[str, Any] | None = None
) -> None:
    folder.mkdir(parents=True)
    for call in real().calls:
        record = (special or {}).get(call.request_id)
        if record is None:
            record = claude_record(call, model, answers(call))
        elif callable(record):
            record = record(call, model)
        write_json(folder / f"{call.request_id}.reply.json", record)
    write_json(
        folder / "batch-1.json", {"batch_id": "msgbatch_1", "prices": recorded_prices(model)}
    )
    write_json(
        folder / "batch-1.collected.json",
        {
            "batch_id": "msgbatch_1",
            "batch_created_utc": "2026-12-16T10:00:00Z",
            "batch_ended_utc": "2026-12-16T10:01:40Z",
        },
    )


def base_run(folder: Path, answers: Answers) -> None:
    folder.mkdir(parents=True)
    for index, call in enumerate(real().calls):
        reply = {
            "message": {"content": answers(call)},
            "done_reason": "stop",
            "eval_count": 300,
            "prompt_eval_count": 1500,
            # The cold load is not the first: call 5 loads longest (3 s), call 0 2 s.
            "load_duration": {0: 2_000_000_000, 5: 3_000_000_000}.get(index, 0),
        }
        record = {
            "request_id": call.request_id,
            "outcome": "reply",
            "reply": reply,
            "provenance": provenance(BASE, "ollama", seconds=10.0),
        }
        write_json(folder / f"{call.request_id}.reply.json", record)


def probe_provenance(**changes: Any) -> dict[str, Any]:
    return {
        "lock_sha256": LOCK_SHA,
        "requested_model": BASE,
        "answering_model": BASE,
        "ollama": {"version": LOCAL["ollama_version"], "model_digest": LOCAL["base_digest"]},
        **changes,
    }


def probe_run(folder: Path, match: str) -> None:
    """The probe: every sampled note's first half sent; ``match``'s continuation is its own held-back half."""
    folder.mkdir(parents=True)
    for patient in probe_patients(sorted(real().notes)):
        given, held_back = split_note(real().notes[patient])
        write_json(folder / f"{patient}.probe-request.json", {"body": {"prompt": " ".join(given)}})
        text = " ".join(held_back) if patient == match else "zebra " * 20
        write_json(
            folder / f"{patient}.probe-reply.json",
            {
                "outcome": "reply",
                "reply": {"response": text},
                "provenance": probe_provenance(),
            },
        )


# --- the failure kinds, on one arm --------------------------------------------------------------


def failure_kinds() -> dict[str, Any]:
    """Six calls of the Opus arm, each failing a different way; every other call answers as GPT-4."""
    calls = list(real().calls)
    first = calls[0]

    def missing_one(call: assemble.TestCall, model: str) -> dict[str, Any]:
        answers = json.loads(gpt4_answers(call))
        answers.pop("0", None)
        return claude_record(call, model, json.dumps(answers))

    return {
        first.request_id: no_reply_record,
        calls[1].request_id: lambda c, m: claude_record(c, m, gpt4_answers(c), stop="max_tokens"),
        calls[2].request_id: lambda c, m: claude_record(c, m, "", stop="refusal"),
        calls[3].request_id: lambda c, m: claude_record(c, m, "I cannot produce JSON."),
        calls[4].request_id: missing_one,
        calls[5].request_id: lambda c, m: claude_record(
            c, m, gpt4_answers(c), answering="claude-other"
        ),
    }


# --- the build, once ---------------------------------------------------------------------------


def paths_for(root: Path, runs: Path) -> assemble.Paths:
    lock = root / "lock.json"
    lock.write_bytes(LOCK_BYTES)
    return assemble.Paths(
        manifest=ROOT / fetch.MANIFEST,
        raw=ROOT / fetch.RAW,
        exclusions=ROOT / EXCLUSIONS_V2,
        alignment=ROOT / ALIGNMENT_V1,
        test_set=ROOT / assemble.TEST_SET,
        prompt_dir=ROOT / assemble.PROMPT_DIR,
        lock=lock,
        runs=runs,
        instrument_dir=assemble.INSTRUMENT_DIR,
        results=root / "results" / "eval-v1.json",
        extras=root / "results" / "eval-v1-extras.json",
        # Part 2's results too: left at their defaults they are the repo's own files, which exist after the
        # teacher's reveal (2026-12-18), and run_check would score them against this fixture's runs.
        teacher_results=root / "results" / "eval-v1-teacher.json",
        teacher_extras=root / "results" / "eval-v1-teacher-extras.json",
        arm5_results=root / "results" / "eval-v1-arm5.json",
        arm5_extras=root / "results" / "eval-v1-arm5-extras.json",
    )


@pytest.fixture(scope="module")
def built(
    tmp_path_factory: pytest.TempPathFactory,
) -> tuple[dict[str, Any], dict[str, Any], assemble.Paths]:
    root = tmp_path_factory.mktemp("assemble")
    runs = root / "runs"
    claude_run(runs / "eval-v1-haiku", HAIKU, gpt4_answers)
    claude_run(runs / "eval-v1-sonnet", SONNET, floor_answers)
    claude_run(runs / "eval-v1-opus", OPUS, gpt4_answers, failure_kinds())
    base_run(runs / "eval-v1-base", gpt4_answers)
    for n in range(2, 6):  # run 5 answers as the floor, so the five do not all agree
        claude_run(runs / f"eval-v1-haiku-run{n}", HAIKU, floor_answers if n == 5 else gpt4_answers)
    match = probe_patients(sorted(real().notes))[0]
    probe_run(runs / "eval-v1-probe", match)
    paths = paths_for(root, runs)
    out = assemble.build(paths)
    return json.loads(out.results), json.loads(out.extras), paths


def figures(document: dict[str, Any], result_id: str) -> dict[str, Any]:
    return dict(document["results"][result_id]["figures"])


# --- the known answers ---------------------------------------------------------------------------


def test_replies_carrying_gpt4s_saved_answers_score_exactly_gpt4s_reference(built: Any) -> None:
    results, _, _ = built
    reference = json.loads(REFERENCE.read_text(encoding="utf-8"))
    mine = figures(results, HAIKU)
    assert mine["accuracy"]["count"] == 842 and mine["accuracy"]["of"] == 959
    assert mine["ruling_out_recall"]["count"] == 27 and mine["ruling_out_recall"]["of"] == 32
    assert mine["ruling_out_precision"]["count"] == 27 and mine["ruling_out_precision"]["of"] == 40
    assert mine == reference["results"]["gpt-4"]["figures"]  # every figure, evidence included


def test_the_same_answers_through_the_local_reader_score_the_same(built: Any) -> None:
    results, _, _ = built
    assert figures(results, "open-base") == figures(results, HAIKU)


def test_the_floors_answers_score_exactly_the_floor(built: Any) -> None:
    results, _, _ = built
    assert figures(results, SONNET)["accuracy"]["count"] == 624
    assert results["floor"]["count"] == 624 and results["floor"]["of"] == 959


def test_gpt4_and_the_primaries_are_written_with_their_wording(built: Any) -> None:
    results, _, _ = built
    assert "gpt-4" in results["results"]
    primaries = {p["name"]: p for p in results["comparisons"]["primaries"]}
    assert (
        primaries["P1"]["result"]["wording"] == "not distinguishable on this benchmark"
    )  # identical arms
    assert primaries["P2"]["result"] is None  # arm 5 is Phase 4's: absent, and named
    assert primaries["P3"]["result"] is not None


# --- the failure kinds ------------------------------------------------------------------------------


def test_every_failure_kind_lands_on_every_criterion_of_its_call(built: Any) -> None:
    results, _, _ = built
    calls = real().calls
    shown = {call.request_id: call.criterion_count for call in calls}
    labeled: dict[str, int] = {}
    for (request_id, _), _prediction in real().gpt4.items():
        labeled[request_id] = labeled.get(request_id, 0) + 1
    rates = figures(results, OPUS)["rates"]
    # Each failing call's labeled judgments, counted by kind (a call with no labeled judgment counts 0).
    assert rates["no reply"]["count"] == labeled.get(calls[0].request_id, 0) + labeled.get(
        calls[5].request_id, 0
    )
    assert rates["cut off"]["count"] == labeled.get(calls[1].request_id, 0)
    assert rates["refused"]["count"] == labeled.get(calls[2].request_id, 0)
    assert rates["unparseable"]["count"] == labeled.get(calls[3].request_id, 0)
    zero_is_labeled = (calls[4].request_id, 0) in real().gpt4
    assert rates["missing"]["count"] == (1 if zero_is_labeled else 0)
    assert shown  # the call shapes were read


def test_a_reply_from_another_model_is_counted_in_the_extras(built: Any) -> None:
    _, extras, _ = built
    opus = extras["runs"]["eval-v1-opus"]
    assert opus["reply_from_another_model"] == 1 and opus["no_reply"] == 1


# --- cost, time, tokens --------------------------------------------------------------------------


def test_the_cost_is_every_billed_usage_at_both_prices(built: Any) -> None:
    results, _, _ = built
    cost = results["results"][HAIKU]["cost"]
    # 210 replies x (1,000 in x $0.05 + 200 out x $0.25) per million at the Batch price, plus the first
    # reply's 1,000 cache-read tokens at the input price: the cache fields are billed.
    assert cost["batch"]["total"] == "0.02105"
    assert cost["standard"]["total"] == "0.0421"
    opus = results["results"][OPUS]["cost"]
    assert (
        opus["batch"]["calls"] == 209
    )  # the "no reply" record billed nothing; the other model's reply did


def test_the_time_is_each_batch_and_the_local_calls_less_their_load(built: Any) -> None:
    results, _, _ = built
    assert results["results"][HAIKU]["time"]["batch_seconds"] == [100.0]
    local = results["results"]["open-base"]["time"]
    assert local["load_seconds"] == 3.0  # the largest load, not the first call's
    assert local["total_seconds"] == pytest.approx(8.0 + 7.0 + 208 * 10.0)
    assert local["calls"] == 210 and local["n"] == 959


def test_the_extras_hold_the_five_haiku_runs_and_the_tokens(built: Any) -> None:
    _, extras, _ = built
    haiku = extras["haiku_runs"]
    assert [run["run_id"] for run in haiku["runs"]] == [
        "eval-v1-haiku",
        *(f"eval-v1-haiku-run{n}" for n in range(2, 6)),
    ]
    assert haiku["range"] == pytest.approx((842 - 624) / 959, abs=1e-6)
    # Four runs answer as GPT-4 and one as the floor: they agree exactly where GPT-4 and the floor do.
    assert 0 < haiku["all_agree"]["count"] < 959
    tokens = extras["tokens"][HAIKU]
    assert tokens["thinking"]["mean"] == 50 and tokens["thinking"]["median"] == 20.0
    assert tokens["visible"]["largest"] == 180 and tokens["thinking"]["largest"] == 110
    assert extras["tokens"]["open-base"]["eval_count"]["median"] == 300.0


def test_the_probe_matches_only_the_note_whose_continuation_is_its_own(built: Any) -> None:
    results, extras, _ = built
    probe = results["memorization"]
    assert probe["matched"] == 1
    assert probe["probed"] + len(probe["not_probed"]) == 10
    assert extras["probe_not_counted"] == {}


# --- the notes -----------------------------------------------------------------------------------


def test_every_test_note_is_read_without_its_consent_sentence() -> None:
    notes = real().notes
    consent = (ROOT / assemble.PROMPT_DIR / "consent.txt").read_text(encoding="utf-8").strip()
    assert len(notes) == 53
    assert all(sentences and consent not in sentences for sentences in notes.values())


def test_a_note_without_the_consent_sentence_is_refused() -> None:
    template = "Note:\n{patient}\n\nTrial:\n{trial}\n"
    good = "Note:\n0. A.\n1. B.\n2. Consent.\n\nTrial:\nT\n"
    assert assemble.notes_from_prompts({"p": [good, good]}, template, "Consent.") == {
        "p": ("A.", "B.")
    }
    # A sentence may hold a line break of its own (a TREC note does): the cut is at the next number.
    broken = "Note:\n0. A first\nline.\n1. B.\n2. Consent.\n\nTrial:\nT\n"
    assert assemble.notes_from_prompts({"p": [broken]}, template, "Consent.") == {
        "p": ("A first\nline.", "B.")
    }
    for bad in (
        "Note:\n0. A.\n1. B.\n\nTrial:\nT\n",  # no consent sentence
        "Note:\n1. A.\n2. Consent.\n\nTrial:\nT\n",  # not numbered from 0
        "Note:\n0. \n1. Consent.\n\nTrial:\nT\n",  # an empty sentence
    ):
        with pytest.raises(assemble.AssembleError):
            assemble.notes_from_prompts({"p": [bad]}, template, "Consent.")
    other = "Note:\n0. C.\n1. Consent.\n\nTrial:\nT\n"
    with pytest.raises(assemble.AssembleError, match="2 different notes"):
        assemble.notes_from_prompts({"p": [good, other]}, template, "Consent.")


# --- refusals ------------------------------------------------------------------------------------


def test_a_record_with_another_lock_hash_is_refused(tmp_path: Path) -> None:
    call = real().calls[0]
    folder = tmp_path / "run"
    folder.mkdir()
    record = claude_record(call, HAIKU, "{}")
    record["provenance"]["lock_sha256"] = "0" * 64
    write_json(folder / f"{call.request_id}.reply.json", record)
    with pytest.raises(assemble.AssembleError, match="lock hash is not eval-v1's"):
        assemble.read_run(folder, [call], LOCK_SHA, HAIKU)


def test_a_call_with_no_record_is_refused_never_guessed(tmp_path: Path) -> None:
    folder = tmp_path / "run"
    folder.mkdir()
    with pytest.raises(assemble.AssembleError, match="has no reply record"):
        assemble.read_run(folder, [real().calls[0]], LOCK_SHA, HAIKU)


def test_check_passes_before_the_reveal_and_fails_on_a_changed_byte(
    built: Any, tmp_path: Path
) -> None:
    _, _, paths = built
    assert assemble.run_check(paths) == assemble.EXIT_OK  # nothing written yet
    assert assemble.run_write(paths) == assemble.EXIT_OK
    assert assemble.run_check(paths) == assemble.EXIT_OK
    with pytest.raises(assemble.AssembleError, match="written once"):
        assemble.run_write(paths)
    body = paths.extras.read_bytes()
    paths.extras.write_bytes(body.replace(b'"n": 959', b'"n": 958'))
    assert assemble.run_check(paths) == assemble.EXIT_FAILED


def test_the_command_line_offers_check_only() -> None:
    with pytest.raises(SystemExit):
        assemble.main(["write"])


# --- the rules the second review found untested ---------------------------------------------------------


def test_all_five_agree_counts_all_wrong_as_agreement_too(built: Any) -> None:
    """D4's figure: four runs answer as GPT-4 and one as the floor, so the five agree exactly where GPT-4 and
    the floor are both right or both wrong, computed here by the frozen scorer, independently."""
    _, extras, paths = built
    from nightingale_coxcomb.instrument.analysis import floor_predictions
    from nightingale_coxcomb.instrument.scorer import score

    data = load_labels(paths.manifest, paths.raw)
    applied = apply(data.judgments, load_exclusions(paths.exclusions))
    kept = {j.annotation_id for j in applied.kept}
    gpt4 = score(applied.kept, [p for p in data.gpt4 if p.annotation_id in kept])
    floor = score(applied.kept, floor_predictions(applied.kept))
    same = sum(
        (a.verdict == "correct") == (b.verdict == "correct")
        for a, b in zip(gpt4, floor, strict=True)
    )
    both_wrong = sum(
        a.verdict != "correct" and b.verdict != "correct" for a, b in zip(gpt4, floor, strict=True)
    )
    assert both_wrong > 0  # so a definition that counts only all-correct would fail here
    assert extras["haiku_runs"]["all_agree"]["count"] == same


def _copy_runs(built: Any, tmp_path: Path) -> assemble.Paths:
    import shutil

    _, _, paths = built
    runs = tmp_path / "runs"
    shutil.copytree(paths.runs, runs)
    return paths_for(tmp_path, runs)


def _rewrite(path: Path, change: Callable[[dict[str, Any]], None]) -> None:
    value = json.loads(path.read_text(encoding="utf-8"))
    change(value)
    path.write_text(json.dumps(value), encoding="utf-8")


def test_a_probe_reply_from_another_model_or_ollama_is_not_counted(
    built: Any, tmp_path: Path
) -> None:
    paths = _copy_runs(built, tmp_path)
    sampled = probe_patients(sorted(real().notes))
    folder = paths.runs / "eval-v1-probe"
    _rewrite(
        folder / f"{sampled[0]}.probe-reply.json",
        lambda r: r["provenance"].update(answering_model="x"),
    )
    _rewrite(
        folder / f"{sampled[1]}.probe-reply.json",
        lambda r: r["provenance"]["ollama"].update(version="0.40.23"),
    )
    out = assemble.build(paths)
    results, extras = json.loads(out.results), json.loads(out.extras)
    assert extras["probe_not_counted"] == {
        sampled[0]: "answered by another model",
        sampled[1]: "answered under another Ollama version or model digest",
    }
    assert (
        results["memorization"]["matched"] == 0
    )  # the one match was sampled[0]'s, now not counted


def test_the_probes_sent_half_and_lock_hash_are_checked(built: Any, tmp_path: Path) -> None:
    paths = _copy_runs(built, tmp_path)
    patient = probe_patients(sorted(real().notes))[2]
    folder = paths.runs / "eval-v1-probe"
    _rewrite(
        folder / f"{patient}.probe-request.json", lambda r: r["body"].update(prompt="another half")
    )
    with pytest.raises(assemble.AssembleError, match="another first half"):
        assemble.build(paths)
    paths = _copy_runs(built, tmp_path / "b")
    folder = paths.runs / "eval-v1-probe"
    _rewrite(
        folder / f"{patient}.probe-reply.json",
        lambda r: r["provenance"].update(lock_sha256="0" * 64),
    )
    with pytest.raises(assemble.AssembleError, match="lock hash is not eval-v1's"):
        assemble.build(paths)


def test_the_prices_are_the_ones_each_batch_recorded(built: Any, tmp_path: Path) -> None:
    paths = _copy_runs(built, tmp_path)
    batch = paths.runs / "eval-v1-sonnet" / "batch-1.json"
    _rewrite(batch, lambda r: r.update(prices=None))
    with pytest.raises(assemble.AssembleError, match="recorded no prices"):
        assemble.build(paths)
    paths = _copy_runs(built, tmp_path / "b")
    second = paths.runs / "eval-v1-sonnet" / "batch-2.json"
    write_json(
        second,
        {
            "batch_id": "msgbatch_2",
            "prices": {**recorded_prices(SONNET), "date_read": "2027-01-10"},
        },
    )
    with pytest.raises(assemble.AssembleError, match="recorded different prices"):
        assemble.build(paths)


def test_a_reply_without_a_thinking_count_or_for_another_model_is_refused(tmp_path: Path) -> None:
    call = real().calls[0]
    folder = tmp_path / "run"
    folder.mkdir()
    record = claude_record(call, HAIKU, "{}")
    del record["reply"]["usage"]["output_tokens_details"]
    write_json(folder / f"{call.request_id}.reply.json", record)
    with pytest.raises(assemble.AssembleError, match="no thinking count"):
        assemble.read_run(folder, [call], LOCK_SHA, HAIKU)
    with pytest.raises(assemble.AssembleError, match="asked another model than its run's"):
        assemble.read_run(folder, [call], LOCK_SHA, SONNET)
    record = claude_record(call, HAIKU, "{}")
    record["request_id"] = real().calls[1].request_id
    (folder / f"{call.request_id}.reply.json").unlink()
    write_json(folder / f"{call.request_id}.reply.json", record)
    with pytest.raises(assemble.AssembleError, match="names another request"):
        assemble.read_run(folder, [call], LOCK_SHA, HAIKU)
