"""The training file (Phase 4 Part 1 IMPLEMENTATION doc §10.1): the teacher's replies, TREC 2021 only.

**The two one-way doors** (``planning/05`` §3.1), each a refusal before a single line is written:

- a patient that is not TREC 2021's (so every SIGIR test patient);
- a reply that is not the teacher's: any backend but ``ollama`` (so every Claude reply), or an Ollama
  reply whose model name or manifest digest is not the teacher's (so the base arm's);

and the split: a held-out patient in a training run, or any other patient in a validation run; a request
ID twice; a rebuilt prompt that is not the one sent, or whose token count differs from what Ollama
counted, unless NFC explains the gap (below). A reply that is saved and not an answer (a filled window)
is an instrument fault and refuses too.

**Dropped, and counted by kind:** unparseable, cut off, refused, no reply, tokenizer gap. A kept reply is
kept whole.

**A tokenizer gap** (2026-12-19, rental A's sample; Part 2 IMPLEMENTATION doc §7): the pinned
``tokenizer.json`` normalizes with NFC and Ollama's llama.cpp does not, so a prompt holding a character NFC
changes (U+037E GREEK QUESTION MARK, from trial text, became ";") is fewer tokens by the counter than Ollama
read. The pod would train on tokens the student is never shown, so the record is dropped, counted, and
listed in ``summary.json`` by request ID. Only when NFC changes the prompt and Ollama counted more; any
other difference still refuses.

``prompt`` is ``testset.tokens.render`` of the request builder's own system and user strings, rebuilt here
and never read from a reply; ``completion`` is the reply's ``message.content`` verbatim followed by
``<|im_end|>``. The pod applies no chat template.
"""

from __future__ import annotations

import hashlib
import json
import unicodedata
from collections import Counter
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from nightingale_coxcomb.instrument.parser import parse
from nightingale_coxcomb.instrument.request_builder import MatchingCall
from nightingale_coxcomb.run import store
from nightingale_coxcomb.run.records import (
    NotAnAnswer,
    ReplyRecord,
    RequestRecord,
    load,
    view_of,
)
from nightingale_coxcomb.testset.tokens import render

END_OF_TURN = "<|im_end|>"
TRAINING_NAME = "training.jsonl"
VALIDATION_NAME = "validation.jsonl"
SUMMARY_NAME = "summary.json"
DROP_KINDS = ("unparseable", "cut off", "refused", "no reply", "tokenizer gap")

Count = Callable[[str], int]
Pair = tuple[str, str]
Builder = Callable[[Sequence[Pair]], list[MatchingCall]]


class BuildRefused(Exception):
    """The training file is not built. Nothing was written."""


@dataclass(frozen=True)
class Teacher:
    model: str
    digest: str
    digest_from: str  # "addendum-2" or "--teacher-digest"


@dataclass(frozen=True)
class _Found:
    run_id: str
    split: str  # "training" or "validation"
    reply: ReplyRecord
    request: RequestRecord
    reply_sha256: str


@dataclass(frozen=True)
class Built:
    training: tuple[dict[str, Any], ...]
    validation: tuple[dict[str, Any], ...]
    summary: dict[str, Any]


def _read(run_id: str, directory: Path, split: str) -> list[_Found]:
    if not directory.is_dir():
        raise BuildRefused(f"there is no run folder {directory}")
    ids = sorted(store.saved_replies(directory))
    if not ids:
        raise BuildRefused(f"{run_id} holds no reply")
    found: list[_Found] = []
    for request_id in ids:
        reply_file = directory / f"{request_id}.reply.json"
        request_file = directory / f"{request_id}.request.json"
        if not request_file.is_file():
            raise BuildRefused(f"{run_id}: {request_id} has a reply and no request record")
        data = reply_file.read_bytes()
        reply = load(ReplyRecord, data)
        request = load(RequestRecord, request_file.read_bytes())
        if reply.request_id != request_id or request.request_id != request_id:
            raise BuildRefused(f"{run_id}: {request_id}'s records name another request")
        found.append(_Found(run_id, split, reply, request, hashlib.sha256(data).hexdigest()))
    return found


def _nfc_explains(prompt: str, counted: int, ollama: object) -> bool:
    """NFC changes the prompt, and only in the one direction it can: Ollama read more tokens."""
    return (
        isinstance(ollama, int)
        and ollama > counted
        and unicodedata.normalize("NFC", prompt) != prompt
    )


def _check_door(
    item: _Found, trec_ids: frozenset[str], teacher: Teacher, held_out: frozenset[str]
) -> None:
    request, record = item.request, item.reply
    patient = request.patient_id
    who = f"{item.run_id}: {record.request_id}"
    if patient not in trec_ids or not record.request_id.startswith(f"{patient}__"):
        raise BuildRefused(f"{who}: patient {patient!r} is not a TREC 2021 patient")
    provenance = record.provenance
    if provenance.backend != "ollama" or request.backend != "ollama":
        raise BuildRefused(
            f"{who}: a {provenance.backend} reply is never training data (only the teacher's, on Ollama)"
        )
    if provenance.requested_model != teacher.model or provenance.answering_model not in (
        None,
        teacher.model,
    ):
        raise BuildRefused(
            f"{who}: asked {provenance.requested_model!r}, answered {provenance.answering_model!r}: "
            f"not the teacher {teacher.model!r}"
        )
    ollama = provenance.ollama
    if ollama is None or ollama.model_digest != teacher.digest:
        raise BuildRefused(f"{who}: the model digest is not the teacher's")
    if item.split == "training" and patient in held_out:
        raise BuildRefused(f"{who}: a held-out patient's record would go to training")
    if item.split == "validation" and patient not in held_out:
        raise BuildRefused(f"{who}: a validation record's patient is not held out")


def build(
    training_runs: Sequence[tuple[str, Path]],
    validation_runs: Sequence[tuple[str, Path]],
    *,
    trec_ids: frozenset[str],
    held_out: frozenset[str],
    teacher: Teacher,
    builder: Builder,
    count: Count,
    tokenizer_sha256: str,
) -> Built:
    """Every record, checked; nothing is written here."""
    if not training_runs or not validation_runs:
        raise BuildRefused("name at least one training run and one validation run")
    found: list[_Found] = []
    for split, runs in (("training", training_runs), ("validation", validation_runs)):
        for run_id, directory in runs:
            found += _read(run_id, directory, split)
    # The doors first, on every record, before any request is rebuilt.
    seen: set[str] = set()
    for item in found:
        _check_door(item, trec_ids, teacher, held_out)
        if item.reply.request_id in seen:
            raise BuildRefused(f"{item.reply.request_id} appears twice in the runs")
        seen.add(item.reply.request_id)

    pairs = list(dict.fromkeys((item.request.patient_id, item.request.nct_id) for item in found))
    calls = {call.request_id: call for call in builder(pairs)}

    kept: dict[str, list[dict[str, Any]]] = {"training": [], "validation": []}
    counts: dict[str, Counter[str]] = {"training": Counter(), "validation": Counter()}
    gaps: dict[str, dict[str, Any]] = {}
    for item in found:
        request_id = item.reply.request_id
        call = calls.get(request_id)
        if call is None:
            raise BuildRefused(f"the request builder did not make {request_id}")
        sent = item.request.body["messages"]
        if [m["content"] for m in sent] != [call.system, call.user]:
            raise BuildRefused(f"{request_id}: the rebuilt prompt is not the one that was sent")
        prompt = render(call.system, call.user)
        tokens = count(prompt)
        record = item.reply
        if record.outcome == "no reply":
            counts[item.split]["no reply"] += 1
            continue
        assert record.reply is not None
        ollama_tokens = record.reply.get("prompt_eval_count")
        if ollama_tokens != tokens and _nfc_explains(prompt, tokens, ollama_tokens):
            counts[item.split]["tokenizer gap"] += 1
            gaps[request_id] = {"counter": tokens, "ollama": ollama_tokens, "split": item.split}
            continue
        if ollama_tokens != tokens:
            raise BuildRefused(
                f"{request_id}: the prompt is {tokens} tokens by the counter and "
                f"{record.reply.get('prompt_eval_count')!r} by Ollama"
            )
        try:
            view = view_of(record)
        except NotAnAnswer as error:
            raise BuildRefused(f"{request_id}: the reply is not an answer: {error}") from error
        outcome = parse(view, kind=call.kind, criterion_count=call.criterion_count).outcome
        if outcome != "ok":
            counts[item.split][outcome] += 1
            continue
        counts[item.split]["kept"] += 1
        ollama = record.provenance.ollama
        assert ollama is not None
        kept[item.split].append(
            {
                "request_id": request_id,
                "prompt": prompt,
                "completion": view.text + END_OF_TURN,
                "prompt_tokens": tokens,
                "provenance": {
                    "run_id": item.run_id,
                    "backend": record.provenance.backend,
                    "model": record.provenance.requested_model,
                    "model_digest": ollama.model_digest,
                    "reply_sha256": item.reply_sha256,
                },
            }
        )
    per_run: dict[str, dict[str, Any]] = {}
    for item in found:
        entry = per_run.setdefault(item.run_id, {"split": item.split, "replies": []})
        entry["replies"].append(f"{item.reply.request_id} {item.reply_sha256}")
    summary = {
        "counts": {
            split: {kind: counts[split][kind] for kind in ("kept", *DROP_KINDS)}
            for split in ("training", "validation")
        },
        "runs": {
            run_id: {
                "split": entry["split"],
                "replies": len(entry["replies"]),
                "records_sha256": hashlib.sha256(
                    ("\n".join(sorted(entry["replies"])) + "\n").encode()
                ).hexdigest(),
            }
            for run_id, entry in per_run.items()
        },
        "teacher": {
            "model": teacher.model,
            "model_digest": teacher.digest,
            "digest_from": teacher.digest_from,
        },
        "tokenizer_sha256": tokenizer_sha256,
        "tokenizer_gaps": dict(sorted(gaps.items())),
    }
    return Built(tuple(kept["training"]), tuple(kept["validation"]), summary)


def jsonl(records: Sequence[dict[str, Any]]) -> bytes:
    """One JSON object per line, UTF-8. Split a reader on "\\n" only: a completion may hold U+2028."""
    return "".join(json.dumps(record, ensure_ascii=False) + "\n" for record in records).encode(
        "utf-8"
    )


def refuse_existing(out: Path) -> None:
    there = [
        name for name in (TRAINING_NAME, VALIDATION_NAME, SUMMARY_NAME) if (out / name).exists()
    ]
    if there:
        raise BuildRefused(f"{out / there[0]} already exists: nothing is overwritten")


def write(out: Path, built: Built) -> None:
    refuse_existing(out)
    training, validation = jsonl(built.training), jsonl(built.validation)  # encode before any write
    summary = (json.dumps(built.summary, indent=2, sort_keys=True) + "\n").encode("utf-8")
    out.mkdir(parents=True, exist_ok=True)
    store.write_once(out / TRAINING_NAME, training)
    store.write_once(out / VALIDATION_NAME, validation)
    store.write_once(out / SUMMARY_NAME, summary)
