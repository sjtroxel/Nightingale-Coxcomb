"""A run's folder: which requests it was, what came back, and what the function would have shown (§10).

``demo/situation/requests/<run>.json`` is written by the function's own code (``npm run situation --
requests``) and is sent as it stands; nothing here builds or changes a request. ``runs/<run>/`` holds
``run.json``, the Batch's files (``demo/batchfiles.py``) and ``read.json``, the replies as the function's
own check read them (``npm run situation -- read``). A Vitest test rebuilds both files from the code of
today.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from nightingale_coxcomb.demo import batchfiles
from nightingale_coxcomb.demo.batchfiles import RunError
from nightingale_coxcomb.demo.requests import Call
from nightingale_coxcomb.run import prices as pricing
from nightingale_coxcomb.run.records import BatchPrices

SCHEMA_VERSION = 1
STAGE = "beside"
LEDGER_LINE = "9"
MODELS = ("claude-haiku-5-5", "claude-sonnet-5-6")
FORM = 2  # ``request.ts``'s; the first run was written in the form before it
DEVELOPMENT_SETS = ("stories-development", "development")
_FILE = (
    "schema_version", "run", "sets", "prompt", "prompt_sha256", "model", "efforts", "requests",
)  # fmt: skip
_REQUEST = ("id", "case", "nct", "effort", "rules", "sentences", "body")
_BODY = ("model", "max_tokens", "inference_geo", "system", "messages", "output_config")
_ID = re.compile(r"[a-zA-Z0-9_-]{1,64}")


@dataclass(frozen=True)
class Asked:
    """One request file: what is sent, and what its replies are held to."""

    run: str
    sets: tuple[str, ...]
    prompt: str
    prompt_sha256: str
    model: str
    efforts: tuple[str, ...]
    copies: int  # how many times each was asked
    form: int
    sha256: str
    calls: tuple[Call, ...]
    cases: Mapping[str, str]  # request ID -> the case's
    effort_of: Mapping[str, str]
    copy_of: Mapping[str, int]
    sentences: Mapping[str, Sequence[str]]  # case ID -> as it was cut

    @property
    def measures(self) -> bool:
        """Whether it asks a set of the measurement, which is seen once and only under the lock."""
        return not set(self.sets) <= set(DEVELOPMENT_SETS)

    def of(self, effort: str, copy: int = 1) -> dict[str, Call]:
        """Case ID -> its request at this effort, the first time it was asked or a later one."""
        return {
            self.cases[call.request_id]: call
            for call in self.calls
            if self.effort_of[call.request_id] == effort and self.copy_of[call.request_id] == copy
        }


def load_asked(path: Path) -> Asked:
    raw = batchfiles.load(path)
    # The first run has no `form`, and only a run that asks more than once has `copies`.
    maybe = [k for k in ("form", "copies") if isinstance(raw, dict) and k in raw]
    batchfiles.exactly(raw, (*_FILE, *maybe), str(path))
    copies = raw.get("copies", 1)
    if raw["schema_version"] != SCHEMA_VERSION or raw["run"] != path.stem:
        raise RunError(f"{path}: is not the requests of run {path.stem}")
    if raw["model"] not in MODELS:
        raise RunError(f"{path}: no plan names the model {raw['model']!r}")
    calls = []
    for one in raw["requests"]:
        own = ("copy",) if copies > 1 else ()
        batchfiles.exactly(one, (*_REQUEST, *own), str(path))
        body = one["body"]
        if tuple(body) != _BODY or body["model"] != raw["model"] or not _ID.fullmatch(one["id"]):
            raise RunError(f"{path}: {one['id']} is not a request this runner sends")
        if body["inference_geo"] != "us" or body["output_config"]["effort"] != one["effort"]:
            raise RunError(f"{path}: {one['id']} does not ask for what the file says")
        calls.append(Call(one["id"], STAGE, one["nct"], "", tuple(one["rules"]), body))
    rows = raw["requests"]
    if not calls or len({call.request_id for call in calls}) != len(calls):
        raise RunError(f"{path}: has no request, or one twice")
    return Asked(
        run=raw["run"],
        sets=tuple(raw["sets"]),
        prompt=raw["prompt"],
        prompt_sha256=raw["prompt_sha256"],
        model=raw["model"],
        efforts=tuple(raw["efforts"]),
        copies=copies,
        form=raw.get("form", 1),
        sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        calls=tuple(calls),
        cases={row["id"]: row["case"] for row in rows},
        effort_of={row["id"]: row["effort"] for row in rows},
        copy_of={row["id"]: row.get("copy", 1) for row in rows},
        sentences={row["case"]: row["sentences"] for row in rows},
    )


def run_record(asked: Asked, *, git_commit: str, date: str) -> dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION,
        "run": asked.run,
        "requests_sha256": asked.sha256,
        "git_commit": git_commit,
        "date": date,
    }


def check_pinned(folder: Path, asked: Asked) -> bool:
    """Whether the run was started, and then with these very requests."""
    path = folder / "run.json"
    if not path.is_file():
        if folder.is_dir() and any(folder.iterdir()):
            raise RunError(f"{folder} holds files and no run.json")
        return False
    if batchfiles.load(path).get("requests_sha256") != asked.sha256:
        raise RunError(f"{asked.run} was started with other requests: a change is a new run")
    return True


def sent_rates(folder: Path, model: str) -> pricing.Rates:
    """What a reading costs one at a time, at the prices saved with the run's first Batch, so that a price
    file read again later never changes a result."""
    batch = batchfiles.read_stage(folder, STAGE)[0].batch
    if batch is None:
        raise RunError(f"{folder}: its Batch was never sent")
    return BatchPrices.model_validate(batch["prices"]).as_price_file().rates(model, "standard")


@dataclass(frozen=True)
class Reply:
    """One request's answer: the pairs the page would show, or None if it was thrown away."""

    beside: Mapping[int, frozenset[int]] | None
    stop: str | None
    input_tokens: int
    output_tokens: int


def load_replies(folder: Path, asked: Asked) -> dict[str, Reply]:
    """Every request that has its answer. ``read.json`` must speak of all that the Batch's files hold."""
    state = batchfiles.stage_state(folder, STAGE)
    batchfiles.verify_sent(state, asked.calls)
    path = folder / "read.json"
    if not path.is_file():
        raise RunError(
            f"{folder}: not read yet: npm --prefix web run situation -- read {asked.run}"
        )
    read = json.loads(path.read_bytes())["replies"]
    if sorted(read) != sorted(state.replies):
        raise RunError(f"{path}: is not a reading of all of this run's replies")
    found = {}
    for request_id, one in read.items():
        usage = state.replies[request_id]["result"]["message"]["usage"]
        beside = one["beside"]
        found[request_id] = Reply(
            None if beside is None else {rule: frozenset(own) for rule, own in beside},
            one["stop"],
            usage["input_tokens"],
            usage["output_tokens"],
        )
    return found
