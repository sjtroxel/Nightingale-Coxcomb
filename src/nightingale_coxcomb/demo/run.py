"""The demo's runner: send a Batch, collect it, charge it (Part B doc §9 and §10).

**This module spends his money**, and it is the demo's one module that talks to the API, through the client
``run/backends.py`` makes. It reads ``demo/`` and the price file and ledger, and nothing of the benchmark.

``submit``, in this order: refuse a key in the environment; load and check every input; for a rehearsal or a
build, refuse anything it reads that differs from ``HEAD``; refuse an open Batch; for explanations, refuse
while a judgment has no final outcome; the price and ledger checks that need no key; say what would be sent;
**then** ask for the key, count every request's input (free), run ``spend.authorize`` (which waits for his
typed yes), and send. Nothing is written before the yes.

``collect``: save the replies, **then** charge the ledger, **then** write ``collected.json``. Every step can
be repeated after an interruption: saved replies are read from disk without a key, and a Batch the ledger
names is not charged twice.

Each file in a run's folder is written once (``store.write_once``). The one gap that no file can close is a
process killed between the API creating a Batch and ``batch.json`` being written: the Batch's ID is printed
if the write fails, and a kill in that instant has to be found in the Console.
"""

from __future__ import annotations

import contextlib
import datetime
import getpass as _getpass
import json
import math
import os
import subprocess
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path
from typing import Any

from nightingale_coxcomb import ledger
from nightingale_coxcomb.demo import (
    DEMO_DIR,
    build,
    requests,
    runfiles,
    splitter_score,
    to_json_bytes,
)
from nightingale_coxcomb.demo.inputs import Inputs, load_inputs
from nightingale_coxcomb.instrument.request_body import body_sha256, canonical_bytes
from nightingale_coxcomb.run import backends, spend, store
from nightingale_coxcomb.run import prices as pricing
from nightingale_coxcomb.run.records import BatchPrices, GitState, git_state

DEFAULT_EFFORT = "high"  # the benchmark's
# The figures the doc's §10.2 sizes its worst cases at. A build takes its own from build.toml.
DEFAULT_MAX_TOKENS = {requests.JUDGMENT: 6000, requests.EXPLANATION: 800}
COUNT_WAITS = (5, 10, 20, 40, 60)  # seconds, after each failed free count
PAUSE_SECONDS = 0.2
PROGRESS_EVERY = 50
# What a rehearsal or a build reads that must be the committed files.
MUST_BE_COMMITTED = (
    "src",
    "demo/prompts",
    "demo/roles.json",
    "demo/build.toml",
    "demo/build-2.toml",
    "demo/first-draw",
    "demo/sample",
    "demo/stories",
    "demo/split",
)

RunError = runfiles.RunError


def changed_paths(root: Path) -> list[str]:
    """What under ``MUST_BE_COMMITTED`` differs from ``HEAD`` or is untracked."""
    try:
        done = subprocess.run(
            ["git", "status", "--porcelain", "--untracked-files=all", "--", *MUST_BE_COMMITTED],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=60,
            check=True,
        )
    except (OSError, subprocess.SubprocessError) as error:
        raise RunError(f"cannot ask git what is committed ({type(error).__name__})") from error
    return [line[3:] for line in done.stdout.splitlines() if line]


def _utc_now() -> str:
    return datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _time_text(value: Any) -> str | None:
    """A Batch object's time, to the second, or None: a record, never an input to a check."""
    if isinstance(value, datetime.datetime):
        aware = value if value.tzinfo else value.replace(tzinfo=datetime.UTC)
        return aware.astimezone(datetime.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    return value if isinstance(value, str) else None


@dataclass
class Plan:
    """Everything a submit decided before the key."""

    run: dict[str, Any]
    new_run: bool
    new_pin: dict[str, str] | None  # the explanation prompt, to pin at this send
    pending: list[requests.Call]
    total: int
    number: int  # the Batch's number
    kind: runfiles.Kind
    prices: pricing.PriceFile
    projected: Decimal | None
    notes: list[str]


@dataclass
class Runner:
    """The runner, with everything it touches passed in, so a test gives fakes and temporary paths."""

    environ: Mapping[str, str] = field(default_factory=lambda: os.environ)
    getpass: Callable[[str], str] = _getpass.getpass
    ask: Callable[[str], str] = input
    say: Callable[[str], None] = print
    today: Callable[[], datetime.date] = datetime.date.today
    utc: Callable[[], str] = _utc_now
    sleep: Callable[[float], None] = time.sleep
    make_client: Callable[[str], backends.Client] = backends.make_client
    demo_dir: Path = DEMO_DIR
    root: Path = Path()
    ledger_path: Path = ledger.LEDGER
    prices_path: Path = pricing.PRICES
    splitter_file: Path = splitter_score.SPLITTER_FILE
    git: Callable[[], GitState] = git_state
    changed: Callable[[Path], list[str]] = changed_paths
    inputs: Callable[[Path, Path], Inputs] = load_inputs

    def _client(self) -> backends.Client:
        typed = self.getpass("Anthropic API key (typed hidden, used for this command only): ")
        if not typed.strip():
            raise spend.SpendRefused("no key was typed. Nothing was sent")
        return self.make_client(typed.strip())

    # --- what a submit would send, before the key ------------------------------------

    def _settings(
        self, run_id: str, given: Mapping[str, Any], inputs: Inputs, folder: Path
    ) -> tuple[dict[str, Any], bool]:
        """(the run record, whether it is new). A flag that run.json pins may be left out, never changed."""
        git = self.git()
        existing = (folder / "run.json").is_file()
        if existing:
            saved = runfiles.load_run(folder)
            pinned = {
                "kind": saved["kind"],
                "trials": saved["trials"],
                "effort": saved["effort"],
                "judgment_max_tokens": saved["max_tokens"][requests.JUDGMENT],
                "explanation_max_tokens": saved["max_tokens"][requests.EXPLANATION],
                "judgment_prompt": saved["judgment_prompt"]["version"],
            }
            for name, value in pinned.items():
                if given.get(name) is not None and (
                    sorted(given[name]) != value if name == "trials" else given[name] != value
                ):
                    raise RunError(f"run {run_id} pins {name} as {value!r}; a change is a new run")
            kind = saved["kind"]
            trials = saved["trials"]
            effort = saved["effort"]
            max_tokens = saved["max_tokens"]
            version = saved["judgment_prompt"]["version"]
            prompt = runfiles.prompt_of(self.demo_dir, requests.JUDGMENT, saved["judgment_prompt"])
        else:
            if folder.is_dir() and any(folder.iterdir()):
                raise RunError(f"{folder} holds files and no run.json")
            kind = given.get("kind")
            if kind not in runfiles.KINDS:
                raise RunError("a new run needs --kind development, rehearsal or build")
            pinned_by_build = (
                build.of_run(self.demo_dir, run_id) if kind == runfiles.BUILD else None
            )
            if pinned_by_build is not None:
                defaults = {
                    "effort": pinned_by_build.effort,
                    "judgment_max_tokens": pinned_by_build.max_tokens[requests.JUDGMENT],
                    "explanation_max_tokens": pinned_by_build.max_tokens[requests.EXPLANATION],
                    "judgment_prompt": pinned_by_build.prompts[requests.JUDGMENT]["version"],
                }
                for name, value in defaults.items():
                    if given.get(name) is not None and given[name] != value:
                        raise RunError(f"build.toml pins {name} as {value!r}")
            else:
                defaults = {
                    "effort": DEFAULT_EFFORT,
                    "judgment_max_tokens": DEFAULT_MAX_TOKENS[requests.JUDGMENT],
                    "explanation_max_tokens": DEFAULT_MAX_TOKENS[requests.EXPLANATION],
                }
            chosen = {
                name: given[name] if given.get(name) is not None else defaults.get(name)
                for name in (
                    "effort",
                    "judgment_max_tokens",
                    "explanation_max_tokens",
                    "judgment_prompt",
                )
            }
            if chosen["judgment_prompt"] is None:
                raise RunError("a new run needs --judgment-prompt <version>")
            trials = given.get("trials") or runfiles.default_trials(str(kind), inputs)
            effort = chosen["effort"]
            max_tokens = {
                requests.JUDGMENT: chosen["judgment_max_tokens"],
                requests.EXPLANATION: chosen["explanation_max_tokens"],
            }
            version = str(chosen["judgment_prompt"])
            prompt = requests.load_prompt(self.demo_dir, requests.JUDGMENT, version)
        record = runfiles.run_record(
            run_id=run_id,
            kind=kind,
            effort=effort,
            max_tokens=max_tokens,
            judgment_prompt=prompt,
            trials=trials,
            inputs=inputs,
            git_commit=git.commit,
            git_clean=git.clean,
            date=self.today().isoformat(),
        )
        if existing:
            saved = runfiles.load_run(folder)
            if changed := runfiles.differences(saved, record):
                raise RunError(
                    f"run {run_id} was pinned to a different setup: {changed}. A changed setup is a "
                    "new run"
                )
        return record, not existing

    def _plan(
        self, run_id: str, stage: str, given: Mapping[str, Any], limit: int | None
    ) -> Plan | None:
        spend.refuse_key_in_environment(self.environ)
        if stage not in requests.STAGES:
            raise RunError(f"--stage is one of {requests.STAGES}")
        if limit is not None and limit < 1:
            raise RunError("--limit must be at least 1")
        folder = runfiles.run_folder(self.demo_dir, run_id)
        inputs = self.inputs(self.demo_dir, self.splitter_file)
        record, new_run = self._settings(run_id, given, inputs, folder)
        kind = runfiles.KINDS[record["kind"]]
        pinned_by_build = (
            build.of_run(self.demo_dir, run_id) if kind.name == runfiles.BUILD else None
        )
        pin = None if new_run else runfiles.load_explanation_pin(folder)
        if pinned_by_build is not None:
            build.check_run(pinned_by_build, record, pin)

        if kind.name != runfiles.DEVELOPMENT and (changed := self.changed(self.root)):
            raise RunError(
                f"a {kind.name} reads only committed files, and these differ from HEAD or are untracked: "
                f"{', '.join(changed[:5])}"
            )
        judgment_stage = runfiles.stage_state(folder, requests.JUDGMENT)
        explanation_stage = runfiles.stage_state(folder, requests.EXPLANATION)
        for name, state in (
            (requests.JUDGMENT, judgment_stage),
            (requests.EXPLANATION, explanation_stage),
        ):
            if state.open:
                raise RunError(
                    f"{name} Batch {state.open[0]} was sent and has not been collected: run "
                    f"run-collect --run {run_id} first"
                )
            if state.rejected:
                first = sorted(state.rejected)[0]
                raise RunError(
                    f"the API refused {first} ({state.rejected[first]}): our request or our account is "
                    "at fault, and this run sends nothing more. Fix it and start a new run"
                )
            if state.canceled:
                raise RunError(f"{state.canceled[0]} came back canceled, which we never ask for")

        new_pin = None
        if stage == requests.JUDGMENT:
            prompt = runfiles.prompt_of(self.demo_dir, requests.JUDGMENT, record["judgment_prompt"])
            calls = runfiles.judgment_calls(record, inputs, prompt)
            state = judgment_stage
            runfiles.verify_sent(state, calls)
        else:
            if new_run:
                raise RunError("there are no judgments to explain: send the judgment stage first")
            found = runfiles.evaluate(self.demo_dir, run_id, inputs)
            if not found.judgments_final:
                waiting = sum(not judgment_stage.final(c.request_id) for c in found.judgment_calls)
                raise RunError(f"{waiting} judgment request(s) have no final outcome yet")
            version = given.get("explanation_prompt")
            if pinned_by_build is not None:
                wanted = pinned_by_build.prompts[requests.EXPLANATION]["version"]
                if version not in (None, wanted):
                    raise RunError(f"build.toml pins the explanation prompt as {wanted!r}")
                version = wanted
            if pin is not None:
                if version not in (None, pin["version"]):
                    raise RunError(
                        f"run {run_id} pins the explanation prompt as {pin['version']!r}"
                    )
                prompt = runfiles.prompt_of(self.demo_dir, requests.EXPLANATION, pin)
            elif version is None:
                raise RunError("the explanation stage needs --explanation-prompt <version>")
            else:
                prompt = requests.load_prompt(self.demo_dir, requests.EXPLANATION, version)
                new_pin = {"version": prompt.version, "sha256": prompt.sha256}
                if pinned_by_build is not None:
                    build.check_run(pinned_by_build, record, new_pin)
            calls = runfiles.explanation_calls(record, inputs, found.results, prompt)
            state = explanation_stage
            runfiles.verify_sent(state, calls)

        prices = pricing.load_prices(self.prices_path, today=self.today())
        prices.for_model(kind.model)
        spend.refuse_rows_after_today(ledger.read_rows(self.ledger_path), self.today())
        pending = [c for c in calls if not state.final(c.request_id)]
        if not pending:
            self.say(
                f"nothing to send: every {stage} request of run {run_id} has a final outcome. "
                "Nothing spent"
            )
            return None
        projected = None
        notes: list[str] = []
        if pinned_by_build is not None:
            limited = pending if limit is None else pending[:limit]
            projected, notes = self._projection(
                pinned_by_build,
                stage,
                record,
                new_pin or pin,
                limited,
                sum(
                    ln.judged or ln.coded for n in record["trials"] for ln in inputs.trials[n].lines
                ),
            )
        if limit is not None:
            pending = pending[:limit]
        number = sum(1 for b in state.batches if b.batch is not None) + 1
        if self._check_unsent(state, number, pending):
            notes.append(
                f"NOTE: an earlier send of {stage} Batch {number} did not finish, and the API may have "
                "taken it. Look at the Batches page in the Console first: if a Batch from that time is "
                "there, do not type yes, or it is paid for twice"
            )
        return Plan(
            record, new_run, new_pin, pending, len(calls), number, kind, prices, projected, notes
        )

    def _check_unsent(
        self, state: runfiles.Stage, number: int, pending: Sequence[requests.Call]
    ) -> bool:
        """Whether a send that failed left its requests file, which must be exactly what would go now."""
        for batch in state.batches:
            if batch.n != number:
                continue
            wanted = {c.request_id: body_sha256(c.body) for c in pending}
            found = {i: e["sha256"] for i, e in batch.requests.items()}
            if wanted != found:
                raise RunError(
                    f"{batch.n}.requests.json was written by a send that did not finish and is not what "
                    "would be sent now: run with the same --limit as before, or a person looks"
                )
            return True
        return False

    def _projection(
        self,
        pinned: build.Build,
        stage: str,
        record: Mapping[str, Any],
        pin: Mapping[str, str] | None,
        pending: Sequence[requests.Call],
        explained_at_most: int,
    ) -> tuple[Decimal, list[str]]:
        """The build's projected cost, from the collected rehearsal's replies. No rehearsal, no build.

        A second build may name the first in the rehearsal's place: the same prompts and model, and the cost
        of a real build, caching included."""
        folder = runfiles.run_folder(self.demo_dir, pinned.rehearsal_run_id)
        rehearsal = runfiles.load_run(folder)
        earlier = {other.run_id for other in build.load_all(self.demo_dir)} - {pinned.run_id}
        if rehearsal["kind"] != runfiles.REHEARSAL and pinned.rehearsal_run_id not in earlier:
            raise RunError(f"{pinned.rehearsal_run_id} is not a rehearsal")
        notes: list[str] = []
        states = {name: runfiles.stage_state(folder, name) for name in requests.STAGES}
        for name, state in states.items():
            sent = [i for b in state.batches if b.batch is not None for i in b.batch["request_ids"]]
            if not sent or state.open or not all(state.final(i) for i in sent):
                raise RunError(
                    f"the rehearsal's {name} stage is not all collected: no collected rehearsal, "
                    "no build"
                )
        total, units = self._measured(rehearsal, states[stage], stage)
        size = (
            sum(len(c.positions) for c in pending) if stage == requests.JUDGMENT else len(pending)
        )
        unit = "judged line" if stage == requests.JUDGMENT else "request"
        notes.append(f"the rehearsal cost ${total / units:.6f} per {unit}; this build has {size}")
        projected = spend.projection(total / units, size)
        if stage == requests.JUDGMENT:
            # Said before the judgments are paid for: the explanations come out of the same line's cap, and
            # their own check comes only after.
            theirs_total, theirs_units = self._measured(
                rehearsal, states[requests.EXPLANATION], requests.EXPLANATION
            )
            later = spend.projection(theirs_total / theirs_units, explained_at_most)
            notes.append(
                f"the explanations after this, at most {explained_at_most}, project to ${later:.2f} more "
                f"on the same line: ${projected + later:.2f} for both"
            )
        if rehearsal["judgment_prompt"]["sha256"] != record["judgment_prompt"]["sha256"]:
            notes.append("NOTE: the judgment prompt differs from the rehearsal's")
        if stage == requests.EXPLANATION:
            theirs = runfiles.load_explanation_pin(folder)
            if theirs is None or pin is None or theirs["sha256"] != pin["sha256"]:
                notes.append("NOTE: the explanation prompt differs from the rehearsal's")
        return projected, notes

    def _measured(
        self, rehearsal: Mapping[str, Any], state: runfiles.Stage, stage: str
    ) -> tuple[Decimal, int]:
        """What a rehearsal's stage cost, and over how many judged lines or explanation requests."""
        total = Decimal(0)
        units = 0
        for batch in state.batches:
            if batch.collected is None or batch.batch is None or batch.replies is None:
                continue
            rates = BatchPrices.model_validate(batch.batch["prices"]).as_price_file()
            for request_id, line in batch.replies.items():
                if line["result"].get("type") != "succeeded":
                    continue
                try:
                    usage = line["result"]["message"].get("usage")
                    total += spend.usage_cost(
                        usage, rehearsal["model"], rates.rates(rehearsal["model"], "batch")
                    )
                except (ValueError, KeyError, AttributeError) as error:
                    raise RunError(
                        f"the rehearsal's usage for {request_id} cannot be read: no projection"
                    ) from error
                units += (
                    len(batch.requests[request_id]["positions"])
                    if stage == requests.JUDGMENT
                    else 1
                )
        if not units:
            raise RunError("the rehearsal has no replies to project from")
        return total, units

    # --- submit -----------------------------------------------------------------------

    def submit(
        self,
        run_id: str,
        stage: str,
        *,
        kind: str | None = None,
        trials: Sequence[str] | None = None,
        effort: str | None = None,
        judgment_max_tokens: int | None = None,
        explanation_max_tokens: int | None = None,
        judgment_prompt: str | None = None,
        explanation_prompt: str | None = None,
        limit: int | None = None,
        dry_run: bool = False,
    ) -> None:
        given = {
            "kind": kind,
            "trials": list(trials) if trials is not None else None,
            "effort": effort,
            "judgment_max_tokens": judgment_max_tokens,
            "explanation_max_tokens": explanation_max_tokens,
            "judgment_prompt": judgment_prompt,
            "explanation_prompt": explanation_prompt,
        }
        plan = self._plan(run_id, stage, given, limit)
        if plan is None:
            return
        self._say_plan(plan, run_id, stage)
        if dry_run:
            self._say_body(plan)
            return
        client = self._client()
        counted = self._count(client, plan)
        spend.authorize(
            counted=counted,
            model=plan.kind.model,
            mode="batch",
            prices=plan.prices,
            ledger_path=self.ledger_path,
            today=self.today(),
            ask=self.ask,
            say=self.say,
            label=f"demo {stage} run {run_id}",
            line=plan.kind.line,
            projected=plan.projected,
        )
        self._send(client, plan, run_id, stage)

    def _say_plan(self, plan: Plan, run_id: str, stage: str) -> None:
        sizes = [len(canonical_bytes(c.body).decode("utf-8")) for c in plan.pending]
        self.say(
            f"demo run {run_id} ({plan.kind.name}, line {plan.kind.line}), {stage} Batch {plan.number}: "
            f"{len(plan.pending)} request(s) of {plan.total}, to {plan.kind.model}, effort "
            f"{plan.run['effort']}, max_tokens {plan.run['max_tokens'][stage]}, over "
            f"{len(plan.run['trials'])} trial(s)"
        )
        self.say(
            f"request sizes in characters: {sum(sizes):,} in all, {min(sizes):,} to {max(sizes):,}"
        )
        for note in plan.notes:
            self.say(note)

    def _say_body(self, plan: Plan) -> None:
        first = plan.pending[0]
        self.say(f"--- dry run: the body of {first.request_id} (nothing is sent) ---")
        self.say(json.dumps(first.body, indent=2, ensure_ascii=False))

    def _count(self, client: backends.Client, plan: Plan) -> list[spend.Counted]:
        total = len(plan.pending)
        self.say(f"counting {total} requests' input tokens (free)")
        counted = []
        raw, cached = 0, False
        for index, call in enumerate(plan.pending):
            for attempt in range(len(COUNT_WAITS) + 1):
                try:
                    tokens = backends.count_input_tokens(client, call.body)
                    break
                except backends.CountFailed:
                    if attempt == len(COUNT_WAITS):
                        raise
                    self.sleep(COUNT_WAITS[attempt])
            raw += tokens
            if requests.asks_for_caching(call.body):
                # At worst every token is written to the cache and none is read from it.
                tokens = math.ceil(tokens * pricing.CACHE_WRITE_5M)
                cached = True
            counted.append(spend.Counted(call.request_id, tokens, call.body["max_tokens"]))
            if (index + 1) % PROGRESS_EVERY == 0:
                self.say(f"  counted {index + 1} of {total}")
            if index + 1 < total:
                self.sleep(PAUSE_SECONDS)
        self.say(f"counted {raw:,} input tokens")
        if cached:
            self.say(
                f"these requests ask for caching: the worst case below prices all of their input at "
                f"{pricing.CACHE_WRITE_5M} times the input price, as if nothing were ever read back"
            )
        return counted

    def _send(self, client: backends.Client, plan: Plan, run_id: str, stage: str) -> None:
        folder = runfiles.run_folder(self.demo_dir, run_id)
        folder.mkdir(parents=True, exist_ok=True)
        if plan.new_run:
            store.write_once(folder / "run.json", to_json_bytes(plan.run))
        if plan.new_pin is not None:
            store.write_once(
                folder / "explanations.json",
                to_json_bytes({"schema_version": runfiles.SCHEMA_VERSION, "prompt": plan.new_pin}),
            )
        path = folder / f"{stage}-{plan.number}.requests.json"
        if not path.exists():  # a send that failed left it, and _plan checked it is this one
            store.write_once(
                path,
                to_json_bytes(
                    {
                        "schema_version": runfiles.SCHEMA_VERSION,
                        "stage": stage,
                        "requests": {
                            c.request_id: {
                                "sha256": body_sha256(c.body),
                                "positions": list(c.positions),
                                "body": c.body,
                            }
                            for c in plan.pending
                        },
                    }
                ),
            )
        # The bodies are sent as built, not as read back: the saved file sorts keys, and the order of a
        # schema's properties is the order the reply's fields come in.
        try:
            batch = client.messages.batches.create(
                requests=[{"custom_id": c.request_id, "params": c.body} for c in plan.pending]  # type: ignore[typeddict-item]
            )
        except Exception as error:
            raise RunError(
                f"the Batch could not be created ({type(error).__name__}): {str(error)[:300]}. No Batch "
                "file was written. If this was a timeout or a lost connection, look at the Console's Batches "
                "page before running the command again: the API may have taken it"
            ) from error
        prices = BatchPrices(
            model=plan.kind.model,
            date_read=plan.prices.date_read.isoformat(),
            source_url=plan.prices.source_url,
            prices=plan.prices.for_model(plan.kind.model),
        )
        record = {
            "schema_version": runfiles.SCHEMA_VERSION,
            "stage": stage,
            "batch_id": batch.id,
            "request_ids": [c.request_id for c in plan.pending],
            "submitted_utc": self.utc(),
            "git_commit": plan.run["git_commit"],
            "prices": prices.model_dump(mode="json"),
        }
        body = to_json_bytes(record)
        target = folder / f"{stage}-{plan.number}.batch.json"
        try:
            store.write_once(target, body)
        except BaseException as error:
            raise RunError(
                f"the Batch was created ({batch.id}) but {target} could not be written: {error}. Write "
                "that file by hand before collecting, or the Batch is lost to this run:\n"
                f"{body.decode('utf-8')}"
            ) from error
        self.say(
            f"submitted {stage} Batch {plan.number}: {batch.id}, {len(plan.pending)} requests. Collect "
            f"it with run-collect --run {run_id}"
        )

    # --- collect ----------------------------------------------------------------------

    def collect(self, run_id: str) -> None:
        spend.refuse_key_in_environment(self.environ)
        folder = runfiles.run_folder(self.demo_dir, run_id)
        run = runfiles.load_run(folder)
        waiting = [
            (stage, batch)
            for stage in requests.STAGES
            for batch in runfiles.read_stage(folder, stage)
            if batch.batch is not None and batch.collected is None
        ]
        if not waiting:
            self.say(f"run {run_id}: no open Batch, nothing to collect")
            return
        if len(waiting) > 1:
            raise RunError(f"run {run_id} has more than one open Batch: a person must look")
        stage, batch = waiting[0]
        assert batch.batch is not None
        created = ended = None
        replies = batch.replies
        if replies is None:
            times = self._fetch(folder, stage, batch)
            if times is None:
                return
            created, ended = times
            replies = next(b for b in runfiles.read_stage(folder, stage) if b.n == batch.n).replies
            assert replies is not None
        self._finish(folder, run, stage, batch, replies, created, ended)

    def _fetch(
        self, folder: Path, stage: str, batch: runfiles.Batch
    ) -> tuple[str | None, str | None] | None:
        """Write ``replies.jsonl`` from an ended Batch; None (nothing written) if it has not ended."""
        assert batch.batch is not None
        batch_id = batch.batch["batch_id"]
        client = self._client()
        try:
            remote = client.messages.batches.retrieve(batch_id)
            if remote.processing_status != "ended":
                counts = remote.request_counts
                self.say(
                    f"{stage} Batch {batch.n} ({batch_id}) is {remote.processing_status}: processing "
                    f"{counts.processing}, succeeded {counts.succeeded}, errored {counts.errored}, "
                    f"expired {counts.expired}, canceled {counts.canceled}. Nothing written"
                )
                return None
            items = list(client.messages.batches.results(batch_id))
        except Exception as error:
            raise RunError(
                f"the Batch could not be read ({type(error).__name__}): {str(error)[:300]}. Nothing "
                "written"
            ) from error
        results: dict[str, dict[str, Any]] = {}
        for item in items:
            line = item.model_dump(mode="json")
            request_id = line["custom_id"]
            if request_id in results:
                raise RunError(f"custom_id {request_id!r} came back twice. Nothing written")
            results[request_id] = line
        sent = set(batch.batch["request_ids"])
        unknown, absent = sorted(set(results) - sent), sorted(sent - set(results))
        if unknown or absent:
            raise RunError(
                f"the results are not what was sent. Not sent but returned: {unknown}. Sent but absent: "
                f"{absent}. Nothing written"
            )
        rows = [
            json.dumps(results[i], sort_keys=True, ensure_ascii=False) + "\n"
            for i in sorted(results)
        ]
        store.write_once(folder / f"{stage}-{batch.n}.replies.jsonl", "".join(rows).encode("utf-8"))
        return _time_text(getattr(remote, "created_at", None)), _time_text(
            getattr(remote, "ended_at", None)
        )

    def _finish(
        self,
        folder: Path,
        run: Mapping[str, Any],
        stage: str,
        batch: runfiles.Batch,
        replies: Mapping[str, Mapping[str, Any]],
        created: str | None,
        ended: str | None,
    ) -> None:
        """Charge what was billed, once for the Batch, then write ``collected.json``."""
        assert batch.batch is not None
        batch_id = batch.batch["batch_id"]
        kind = runfiles.KINDS[run["kind"]]
        entries: dict[str, dict[str, Any]] = {}
        billed = []
        for request_id, line in sorted(replies.items()):
            result = line["result"]
            outcome = result.get("type")
            entry: dict[str, Any] = {
                "outcome": outcome if outcome in runfiles.OUTCOMES else "canceled",
                "error_type": None,
                "input_tokens": None,
                "output_tokens": None,
            }
            if outcome == "succeeded":
                message = result.get("message")
                usage = message.get("usage") if isinstance(message, Mapping) else None
                billed.append(spend.Billed(request_id, run["model"], "batch", usage))
                # An unreadable usage stays None here; record_amount says so, loudly.
                with contextlib.suppress(ValueError):
                    entry["input_tokens"], entry["output_tokens"] = spend.usage_tokens(usage)
            elif outcome == "errored":
                error = result.get("error")
                inner = error.get("error") if isinstance(error, Mapping) else None
                kind_of = inner.get("type") if isinstance(inner, Mapping) else None
                entry["error_type"] = kind_of if isinstance(kind_of, str) else "unknown"
            entries[request_id] = entry
        prices = BatchPrices.model_validate(batch.batch["prices"]).as_price_file()
        charge = spend.charge_of(billed, prices)
        problem: spend.UnreadableUsage | None = None
        try:
            row = spend.record_amount(
                ledger_path=self.ledger_path,
                today=self.today(),
                charge=charge,
                run_id=run["run_id"],
                batch_id=batch_id,
                line=kind.line,
                collect_command=f"run-collect --run {run['run_id']}",
            )
        except spend.UnreadableUsage as error:
            problem, row = error, None
        if row is not None:
            self.say(f"ledger: charged ${row.amount} to line {kind.line} for batch {batch_id}")
        store.write_once(
            folder / f"{stage}-{batch.n}.collected.json",
            to_json_bytes(
                {
                    "schema_version": runfiles.SCHEMA_VERSION,
                    "batch_id": batch_id,
                    "collected_utc": self.utc(),
                    "batch_created_utc": created,
                    "batch_ended_utc": ended,
                    "requests": entries,
                }
            ),
        )
        state = runfiles.stage_state(folder, stage)
        answered = sum(e["outcome"] == "succeeded" for e in entries.values())
        again = sorted(i for i in entries if not state.final(i) and i not in state.rejected)
        given_up = sorted(i for i in entries if state.final(i) and i not in state.replies)
        self.say(
            f"collected {stage} Batch {batch.n}: {answered} replies, {len(again)} to send again, "
            f"{len(given_up)} with no reply after {runfiles.MAX_TRIES} tries"
        )
        if problem is not None:
            raise problem
        if state.rejected:
            first = sorted(state.rejected)[0]
            raise RunError(
                f"the API refused {first} ({state.rejected[first]}): our request or our account is at "
                "fault, not the model. This run sends nothing more"
            )
        if state.canceled:
            raise RunError(f"we never cancel, and these came back canceled: {state.canceled}")
