"""``count-tokens``: the Claude arms' input-token counts of every test call (Phase 2 IMPLEMENTATION doc §11).

**He runs it, in his own terminal** (the key typed into ``getpass``, as ``models-check`` does; a key in the
environment is refused, as the paid commands refuse it). It sends no prompt to be answered: Anthropic's free
``count_tokens`` endpoint returns a number and no answer (Phase 2 scope finding 5), through the same
``backends.count_input_tokens`` and the same ``anthropic_body`` that the paid commands use, so the count is of
the body that would be sent.

**The one dated exception** (2026-12-09, §11, ``tests/test_architecture.py``): this is the only module under
``run/`` that may name the test set's file, and it names that one file, once (``TEST_SET_PATH``), and only to
read it. No other runner command reads the test set, and no file here imports ``testset/``: the reader below
is narrow and its own. The file's fields go into a ``MatchingCall``, as the request builder makes one.

**What is counted, per model** (the three Claude IDs): every one of the test set's 210 calls, plus two TREC
2021 calls, since which one the Phase 2.5 pilot uses is open (KNOWN-GAPS): the call with the most criteria
(the pilot's fixed call as written; ties to the lowest request ID) and ``trec-202111__NCT00625846__exc`` (29
criteria, the bake-off's fixed call). 212 counts a model, 636 in all.

**One at a time**, ``PAUSE_SECONDS`` between counts. The counts are saved after each one, so **a failure,
a 429 included, stops the command with every count so far kept, and a rerun skips them**. The saved file
records what the counts were made with (the effort and ``max_tokens`` the body carries, the test set's
SHA-256 and the two TREC calls), and a rerun that finds any of it changed refuses rather than mix two
settings in one file. ``docs/phases/evidence/phase-2/token-counts.json`` holds, per model and request ID, the
count, and once a model is complete its sum, largest and median over the 210 test calls. Nothing in it, and
nothing this module prints, is a prompt: counts, request IDs and totals only.
"""

from __future__ import annotations

import hashlib
import json
import statistics
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

from nightingale_coxcomb.instrument import request_builder as rb
from nightingale_coxcomb.instrument.request_body import anthropic_body
from nightingale_coxcomb.run import backends

TEST_SET_PATH = Path("benchmark/testset/testset-v1.jsonl")
COUNTS_PATH = Path("docs/phases/evidence/phase-2/token-counts.json")
PAUSE_SECONDS = 0.2
EXPECTED_TEST_CALLS = (
    210  # the test set's record says so (a test compares them); a different file is refused
)
FIXED_TREC_CALL = "trec-202111__NCT00625846__exc"  # the bake-off's fixed call: 29 criteria
DOCUMENT_VERSION = 1

# What a test call's line must hold, and its type: the fields the request builder's ``MatchingCall`` has.
_STRINGS = (
    "request_id",
    "patient_id",
    "nct_id",
    "kind",
    "system",
    "user",
    "prompt_version",
    "prompt_sha256",
    "numbering",
)


class CountTokensError(Exception):
    """The command cannot run as asked: the test set is not the one expected, or saved counts do not match."""


# --- the test set's calls, read narrowly ---------------------------------------


def read_test_calls(path: Path = TEST_SET_PATH) -> tuple[list[rb.MatchingCall], str]:
    """Every call of the test set as a ``MatchingCall``, and the SHA-256 of the bytes read.

    A line that is not a call, a request ID twice, or a count other than ``EXPECTED_TEST_CALLS`` is refused.
    This reads the test set's prompts so that their tokens can be counted; it keeps nothing and prints
    nothing.
    """
    try:
        body = path.read_bytes()
    except OSError as error:
        raise CountTokensError(f"cannot read the test set: {error}") from error
    calls: list[rb.MatchingCall] = []
    for number, line in enumerate(body.decode("utf-8").splitlines(), start=1):
        try:
            record = json.loads(line)
            fields = {name: record[name] for name in _STRINGS}
            criterion_count = record["criterion_count"]
        except (ValueError, KeyError, TypeError) as error:
            raise CountTokensError(
                f"line {number} of the test set is not a call: {error!r}"
            ) from error
        if not all(isinstance(value, str) for value in fields.values()):
            raise CountTokensError(f"line {number} of the test set: a text field is not a string")
        if isinstance(criterion_count, bool) or not isinstance(criterion_count, int):
            raise CountTokensError(
                f"line {number} of the test set: criterion_count is not a number"
            )
        if fields["kind"] not in rb.KINDS:
            raise CountTokensError(f"line {number} of the test set: kind {fields['kind']!r}")
        calls.append(
            rb.MatchingCall(
                request_id=fields["request_id"],
                patient_id=fields["patient_id"],
                nct_id=fields["nct_id"],
                kind=cast(rb.Kind, fields["kind"]),
                system=fields["system"],
                user=fields["user"],
                criterion_count=criterion_count,
                prompt_version=fields["prompt_version"],
                prompt_sha256=fields["prompt_sha256"],
                numbering=fields["numbering"],
            )
        )
    if len({call.request_id for call in calls}) != len(calls):
        raise CountTokensError("the test set names a request ID twice")
    if len(calls) != EXPECTED_TEST_CALLS:
        raise CountTokensError(
            f"the test set has {len(calls)} calls, not the {EXPECTED_TEST_CALLS} this command expects"
        )
    return calls, hashlib.sha256(body).hexdigest()


def choose_trec_calls(trec: Sequence[rb.MatchingCall]) -> list[rb.MatchingCall]:
    """The two TREC 2021 calls counted beside the test set: the one with the most criteria (ties to the lowest
    request ID), then ``FIXED_TREC_CALL``. Both are Phase 2.5's candidates for the pilot's fixed call."""
    if not trec:
        raise CountTokensError("no TREC 2021 calls were built")
    most = min(trec, key=lambda call: (-call.criterion_count, call.request_id))
    fixed = next((call for call in trec if call.request_id == FIXED_TREC_CALL), None)
    if fixed is None:
        raise CountTokensError(f"{FIXED_TREC_CALL} is not among the TREC 2021 calls")
    if fixed.request_id == most.request_id:
        raise CountTokensError("the two TREC calls to count are the same call")
    return [most, fixed]


# --- the saved counts -------------------------------------------------------------


@dataclass(frozen=True)
class Setup:
    """What every count in the file is made with. A rerun must find all of it unchanged."""

    models: tuple[str, ...]
    effort: str
    max_tokens: int
    test_sha256: str
    test_calls: tuple[rb.MatchingCall, ...]
    trec_calls: tuple[rb.MatchingCall, ...]

    @property
    def calls(self) -> tuple[rb.MatchingCall, ...]:
        return (*self.test_calls, *self.trec_calls)

    @property
    def total(self) -> int:
        return len(self.models) * len(self.calls)

    def header(self) -> dict[str, Any]:
        return {
            "version": DOCUMENT_VERSION,
            "anthropic": {"effort": self.effort, "max_tokens": self.max_tokens},
            "test_set": {"sha256": self.test_sha256, "calls": len(self.test_calls)},
            "trec_calls": {
                "most_criteria": self.trec_calls[0].request_id,
                "fixed": self.trec_calls[1].request_id,
            },
        }


def _summary(setup: Setup, counts: dict[str, int]) -> dict[str, Any] | None:
    """Sum, largest and median over the test calls, once the model has every count; else None."""
    if any(call.request_id not in counts for call in setup.calls):
        return None
    test = {call.request_id: counts[call.request_id] for call in setup.test_calls}
    request_id = min(test, key=lambda key: (-test[key], key))
    median = statistics.median(test.values())
    return {
        "test_calls": len(test),
        "sum": sum(test.values()),
        "largest": {"request_id": request_id, "count": test[request_id]},
        "median": int(median) if float(median).is_integer() else median,
    }


def _document(setup: Setup, started: str, counts: dict[str, dict[str, int]]) -> dict[str, Any]:
    models: dict[str, Any] = {}
    for model in setup.models:
        entry: dict[str, Any] = {"counts": dict(sorted(counts[model].items()))}
        summary = _summary(setup, counts[model])
        if summary is not None:
            entry["summary"] = summary
        models[model] = entry
    return {
        **setup.header(),
        "started": started,
        "complete": all("summary" in entry for entry in models.values()),
        "models": models,
    }


def save(path: Path, document: dict[str, Any]) -> None:
    """Write the file whole, through a temporary file renamed over it: a stop never leaves half a file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".part")
    temporary.write_text(json.dumps(document, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    temporary.replace(path)


def load_saved(path: Path, setup: Setup) -> tuple[str | None, dict[str, dict[str, int]]]:
    """The counts already saved, and the date they were started, or (None, nothing) if there is no file.

    Refuses a file made with a different setup (the effort, ``max_tokens``, the test set, the two TREC calls
    or the models), and one that holds a count for a call that is not in the setup: it is never merged.
    """
    counts: dict[str, dict[str, int]] = {model: {} for model in setup.models}
    if not path.exists():
        return None, counts
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise CountTokensError(f"cannot read the saved counts {path}: {error}") from error
    if not isinstance(document, dict):
        raise CountTokensError(f"{path} is not a JSON object")
    for key, expected in setup.header().items():
        if document.get(key) != expected:
            raise CountTokensError(
                f"{path} was made with a different {key} ({document.get(key)!r}, not {expected!r}): "
                "its counts are not mixed with these. Nothing was sent"
            )
    models = document.get("models")
    if not isinstance(models, dict) or set(models) != set(setup.models):
        raise CountTokensError(
            f"{path} does not hold the same models as this run. Nothing was sent"
        )
    known = {call.request_id for call in setup.calls}
    for model in setup.models:
        saved = models[model].get("counts") if isinstance(models[model], dict) else None
        if not isinstance(saved, dict):
            raise CountTokensError(f"{path}: no counts for {model}. Nothing was sent")
        for request_id, count in saved.items():
            if request_id not in known or isinstance(count, bool) or not isinstance(count, int):
                raise CountTokensError(
                    f"{path}: a saved count for {model} is not one this run makes"
                )
            counts[model][request_id] = count
    started = document.get("started")
    return (started if isinstance(started, str) else None), counts


def pending(setup: Setup, counts: dict[str, dict[str, int]]) -> list[tuple[str, rb.MatchingCall]]:
    """(model, call) for every count not yet saved, model by model, in the order of the test set."""
    return [
        (model, call)
        for model in setup.models
        for call in setup.calls
        if call.request_id not in counts[model]
    ]


def count_pending(
    client: backends.Client,
    setup: Setup,
    counts: dict[str, dict[str, int]],
    *,
    path: Path,
    started: str,
    sleep: Callable[[float], None],
    pause: float = PAUSE_SECONDS,
) -> None:
    """Count what is not yet counted, one at a time, saving after each. A failure stops it, counts kept."""
    todo = pending(setup, counts)
    for position, (model, call) in enumerate(todo):
        if position:
            sleep(pause)
        body = anthropic_body(call, model=model, effort=setup.effort, max_tokens=setup.max_tokens)
        try:
            counts[model][call.request_id] = backends.count_input_tokens(client, body)
        except backends.CountFailed as error:
            raise backends.RunStopped(
                f"{model}, {call.request_id}: {error} {sum(len(c) for c in counts.values())} of "
                f"{setup.total} counts are saved in {path}"
            ) from error
        save(path, _document(setup, started, counts))


def totals(setup: Setup, counts: dict[str, dict[str, int]]) -> list[str]:
    """One line a model, totals only."""
    lines: list[str] = []
    for model in setup.models:
        summary = _summary(setup, counts[model])
        have = len(counts[model])
        if summary is None:
            lines.append(f"  {model}: {have} of {len(setup.calls)} counts")
            continue
        lines.append(
            f"  {model}: {have} counts; the {summary['test_calls']} test calls: sum {summary['sum']:,}, "
            f"largest {summary['largest']['count']:,} ({summary['largest']['request_id']}), "
            f"median {summary['median']:,}"
        )
    return lines
