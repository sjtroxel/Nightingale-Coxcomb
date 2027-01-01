"""``python -m nightingale_coxcomb.requests_check``: every official request is the one the frozen inputs make.

Phase 6 Part B IMPLEMENTATION doc §8 item 1. ``testset-check`` holds the test set to NIH's files, and
``results-check`` holds the results to the saved replies. This is the link between them: each request saved
under ``benchmark/runs/official/`` is built again from the frozen test set, the frozen settings and the
frozen code that builds a body, and must be the same **byte for byte** in the one canonical serialization,
with the hash that was saved beside it.

**What it proves, and what it does not.** What was sent is what was frozen before the runs. It does not
prove that the methods page explains how a request is built: a fresh session tests that, without this code.

**Which runs:** the ten that hold a request for each of the 210 test calls. The memorization probe asks
another question, and ``results-check`` holds its requests to the notes. A run folder that is in neither
list fails, so a run added later cannot go unchecked, and so does a request too many or too few.

It sends nothing, and a message names a run and a request ID, never a note or a rule.
Exit codes: 0 all equal; 1 a fault.
"""

from __future__ import annotations

import json
import sys
import tomllib
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from nightingale_coxcomb import assemble
from nightingale_coxcomb.arm5.addendum import TEACHER_MODEL
from nightingale_coxcomb.instrument import request_body as rb
from nightingale_coxcomb.instrument.comparisons import OPEN_BASE
from nightingale_coxcomb.instrument.request_builder import MatchingCall

EXIT_OK = 0
EXIT_FAILED = 1
SETTINGS = Path("benchmark/settings/eval-v1.toml")
SUFFIX = ".request.json"
# What a request record says of its call, beside the body.
ABOUT = ("request_id", "patient_id", "nct_id", "kind", "criterion_count")


def read_calls(path: Path) -> dict[str, MatchingCall]:
    """The test set's calls by request ID."""
    calls: dict[str, MatchingCall] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        row.pop("trial_source")
        calls[row["request_id"]] = MatchingCall(**row)
    return calls


def claude_runs(settings: Mapping[str, Any]) -> dict[str, str]:
    """Each Claude run and the model it asked."""
    models = settings["claude"]["models"]
    runs = {"eval-v1-sonnet": models["sonnet"], "eval-v1-opus": models["opus"]}
    return runs | dict.fromkeys(assemble.HAIKU_RUNS, models["haiku"])


def local_runs(settings: Mapping[str, Any]) -> dict[str, str]:
    """Each run through Ollama and the model it asked."""
    return {
        assemble.ARM_RUNS[OPEN_BASE]: settings["local"]["base_model"],
        assemble.FINE_RUN: assemble.FINE_MODEL,
        assemble.TEACHER_RUN: TEACHER_MODEL,
    }


def body_for(run: str, call: MatchingCall, settings: Mapping[str, Any]) -> dict[str, Any]:
    """The body this run's request for this call must have."""
    claude = claude_runs(settings)
    if run in claude:
        chosen = settings["claude"]
        return rb.anthropic_body(
            call, model=claude[run], effort=chosen["effort"], max_tokens=chosen["max_tokens"]
        )
    local = settings["local"]
    return rb.ollama_body(
        call,
        model=local_runs(settings)[run],
        num_ctx=local["num_ctx"],
        num_predict=local["num_predict"],
        seed=local["seed"],
        top_k=local["top_k"],
        top_p=local["top_p"],
        presence_penalty=local["presence_penalty"],
        think=local["think"],
    )


def faults_of_run(
    folder: Path, calls: Mapping[str, MatchingCall], settings: Mapping[str, Any]
) -> list[str]:
    """What is wrong with one run's requests."""
    run = folder.name
    saved = {path.name.removesuffix(SUFFIX): path for path in folder.glob(f"*{SUFFIX}")}
    faults = [f"{run}: no request for {rid}" for rid in sorted(calls.keys() - saved.keys())]
    faults += [f"{run}: a request for no test call, {rid}" for rid in sorted(saved.keys() - calls)]
    for rid in sorted(saved.keys() & calls.keys()):
        record = json.loads(saved[rid].read_text(encoding="utf-8"))
        body = body_for(run, calls[rid], settings)
        if any(record[name] != getattr(calls[rid], name) for name in ABOUT):
            faults.append(f"{run}: {rid} says something else of its call than the test set does")
        if rb.canonical_bytes(record["body"]) != rb.canonical_bytes(body):
            faults.append(f"{run}: {rid} is not the request the frozen inputs make")
        elif record["body_sha256"] != rb.body_sha256(body):
            faults.append(f"{run}: {rid} was saved with another request's hash")
    return faults


def run_check(root: Path = Path()) -> int:
    settings = tomllib.loads((root / SETTINGS).read_text(encoding="utf-8"))
    calls = read_calls(root / assemble.TEST_SET)
    official = root / assemble.OFFICIAL_RUNS
    expected = claude_runs(settings).keys() | local_runs(settings).keys()
    found = {path.name for path in official.iterdir() if path.is_dir()}
    faults = [f"no folder for {run}" for run in sorted(expected - found)]
    faults += [
        f"{run} is a run this check does not know"
        for run in sorted(found - expected - {assemble.PROBE_RUN})
    ]
    if len(calls) != assemble.TEST_CALLS:
        faults.append(f"the test set has {len(calls)} calls, not {assemble.TEST_CALLS}")
    runs = sorted(expected & found)
    for run in runs:
        faults += faults_of_run(official / run, calls, settings)
    for fault in faults[:20]:
        print(f"requests-check FAILED: {fault}", file=sys.stderr)
    if faults:
        print(f"requests-check FAILED: {len(faults)} in all", file=sys.stderr)
        return EXIT_FAILED
    print(
        f"requests-check: {len(runs) * len(calls)} requests of {len(runs)} official runs, each equal "
        "byte for byte to the one the frozen test set and settings make"
    )
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(run_check())
