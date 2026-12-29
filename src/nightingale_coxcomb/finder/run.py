"""The finder's runner: send the plain words' Batches, collect them, charge them to line 8 (§9.6).

**This module spends his money**, through ``demo/batchrun.py``, which the demo's runner uses too. It decides
what to send: ``write`` sends a run's lists to the writer, and ``read`` sends each trial that has been written
to the reader. Every send waits for his typed yes, after the checks of ``run/spend.py``.

In this order: refuse a key in the environment; load and check every input; refuse an open Batch; the price
and ledger checks that need no key; say what would be sent; **then** ask for the key, count every request's
input (free), run ``spend.authorize``, and send. Nothing is written before the yes.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from nightingale_coxcomb import ledger
from nightingale_coxcomb.demo import batchfiles, to_json_bytes
from nightingale_coxcomb.demo.batchfiles import RunError
from nightingale_coxcomb.demo.batchrun import (
    UNFINISHED,
    BatchRunner,
    Unreachable,
    changed_among,
)
from nightingale_coxcomb.demo.requests import Call, Prompt
from nightingale_coxcomb.finder import FINDER_DIR, lock, plain, rehearsal, report, runs
from nightingale_coxcomb.finder.plain import GAPS, READ, WRITE, Setting
from nightingale_coxcomb.instrument.request_body import canonical_bytes
from nightingale_coxcomb.run import backends, spend, store
from nightingale_coxcomb.run import prices as pricing

# The writer may think at length, at a quarter of a dollar a million tokens; the reader at low effort (§9.3).
# A reply that is cut off is paid for and lost, so both have room to spare. The writer's was 16,000 until its
# first Batch spent 10,909 on 8 lines (2026-12-28); a call may hold 25.
# What a rehearsal reads that must be the committed files.
MUST_BE_COMMITTED = (
    "src",
    "demo/roles.json",
    *(f"{FINDER_DIR}/{name}" for name in ("prompts", "trials", "snapshot", lock.NAME, *runs.KINDS)),
)
WAIT_SECONDS = 30.0
MAX_WAITS = 240  # two hours; a Batch may take up to a day, and `collect` works at any time
MAX_UNREACHABLE = 5  # in a row
MAX_READING_WAITS = 360  # three hours, for Opus's 200 lines
COMMAND = "uv run --no-sync python -m nightingale_coxcomb.finder"
DEFAULTS = {
    WRITE: Setting(runs.MODELS[WRITE], "medium", 32000, cache=True),
    GAPS: Setting(runs.MODELS[GAPS], "medium", 32000, cache=True),
    READ: Setting(runs.MODELS[READ], "low", 16000, cache=True),
}


def changed_paths(root: Path) -> list[str]:
    return changed_among(root, MUST_BE_COMMITTED)


@dataclass
class Plan:
    """Everything a send decided before the key."""

    calls: list[Call]
    total: int
    number: int  # the Batch's
    setting: Setting
    files: dict[str, bytes]  # what this send pins, by file name
    prices: pricing.PriceFile
    git_commit: str
    notes: list[str]


@dataclass
class Runner(BatchRunner):
    """The runner, with everything it touches passed in, so a test gives fakes and temporary paths."""

    finder_dir: Path = FINDER_DIR
    changed: Callable[[Path], list[str]] = changed_paths
    _typed: backends.Client | None = None  # so that one command asks for the key once
    inputs: Callable[[Path, Sequence[str]], runs.Inputs] = runs.load_inputs

    def _client(self) -> backends.Client:
        if self._typed is None:
            self._typed = super()._client()
        return self._typed

    def folder(self, run_id: str) -> Path:
        return batchfiles.folder_of(self.finder_dir / "runs", run_id)

    def _load(self, nct_ids: Sequence[str]) -> runs.Inputs:
        return self.inputs(self.finder_dir, nct_ids)

    def evaluate(self, run_id: str) -> runs.Evaluation:
        folder = self.folder(run_id)
        return runs.evaluate(
            self.finder_dir, folder, self._load(list(runs.load_run(folder)["trials"]))
        )

    # --- what a send would be, before the key --------------------------------------------

    def _setting(
        self,
        stage: str,
        saved: dict[str, Any] | None,
        prompt: str | None,
        effort: str | None,
        max_tokens: int | None,
        locked: lock.Lock | None,
    ) -> tuple[Prompt, Setting]:
        """The stage's prompt and setting. What the run has pinned may be left out, never changed."""
        prompts = self.finder_dir / "prompts"
        if locked is not None:
            if (prompt, effort, max_tokens) != (None, None, None):
                raise RunError("the lock names the prompt and its settings: give none")
            return locked.stages[stage]
        if saved is None:
            if prompt is None:
                raise RunError(f"the {stage} stage needs --prompt, such as {stage}'s v1")
            default = DEFAULTS[stage]
            return plain.load_prompt(prompts, stage, prompt), Setting(
                default.model,
                effort or default.effort,
                max_tokens or default.max_tokens,
                default.cache,
            )
        given = {"prompt": prompt, "effort": effort, "max_tokens": max_tokens}
        has = {**saved, "prompt": saved["prompt"]["version"]}
        for name, value in given.items():
            if value is not None and value != has[name]:
                raise RunError(f"this run pins {name} as {has[name]!r}; a change is a new run")
        return runs.pinned(prompts, stage, saved)

    def _plan(
        self,
        run_id: str,
        stage: str,
        *,
        kind: str | None,
        trials: Sequence[str] | None,
        prompt: str | None,
        effort: str | None,
        max_tokens: int | None,
        limit: int | None,
        words_from: str | None = None,
        planted: Path | None = None,
    ) -> Plan | None:
        spend.refuse_key_in_environment(self.environ)
        if limit is not None and limit < 1:
            raise RunError("--limit must be at least 1")
        folder = self.folder(run_id)
        git = self.git()
        files: dict[str, bytes] = {}
        notes: list[str] = []
        if (folder / "run.json").is_file():
            found = self.evaluate(run_id)
            if kind not in (None, found.run["kind"]) or (
                trials is not None and sorted(trials) != sorted(found.run["trials"])
            ):
                raise RunError(f"run {run_id} pins its kind and trials; a change is a new run")
            states = _states(found)
        elif stage != WRITE and words_from is not None:
            found = self.evaluate(words_from)
            found.plants = []
            found.reader, found.read_stage = None, batchfiles.Stage([])
            found.gaps_reader, found.gaps_stage = None, batchfiles.Stage([])
            states = _states(found)
            files = runs.written_files(self.folder(words_from))
            files[runs.WORDS_FROM] = to_json_bytes(
                {"schema_version": runs.SCHEMA_VERSION, "run": words_from}
            )
            again = {"run_id": run_id, "git_commit": git.commit, "git_clean": git.clean}
            if found.run["kind"] == runs.REHEARSAL:
                again["kind"] = runs.PRACTICE
                found.run = {**found.run, **again}
            files["run.json"] = to_json_bytes(
                {**found.run, **again, "date": self.today().isoformat()}
            )
        elif stage != WRITE:
            raise RunError("there is nothing to read: send the write stage first")
        else:
            if folder.is_dir() and any(folder.iterdir()):
                raise RunError(f"{folder} holds files and no run.json")
            found = None
            states = {name: batchfiles.Stage([]) for name in plain.STAGES}
        for name, state in states.items():
            _refuse_unless_ready(run_id, name, state)
        locked = None
        if (found.run["kind"] if found is not None else kind) == runs.REHEARSAL:
            locked = self._locked(folder)
            files.setdefault(lock.NAME, locked.body)
            if (folder / lock.NAME).exists():
                del files[lock.NAME]

        if stage == WRITE:
            saved = None if found is None else found.run["writer"]
            loaded, setting = self._setting(stage, saved, prompt, effort, max_tokens, locked)
            if found is None:
                known = self._load([]).known
                usual = known.development if locked is None else known.to_rehearse
                named = runs.check_trials(kind or "", trials or usual, known)
                inputs = self._load(named)
                files["run.json"] = to_json_bytes(
                    runs.run_record(
                        run_id=run_id,
                        kind=str(kind),
                        inputs=inputs,
                        writer=runs.setting_record(setting, loaded),
                        git_commit=git.commit,
                        git_clean=git.clean,
                        date=self.today().isoformat(),
                    )
                )
                calls = runs.write_calls(inputs, loaded, setting)
            else:
                calls = found.write_calls
        else:
            assert found is not None  # refused above
            pinned = found.reader if stage == READ else found.gaps_reader
            loaded, setting = self._setting(
                stage,
                None if pinned is None else dict(pinned),
                prompt,
                effort,
                max_tokens,
                locked,
            )
            # Both readers are sent the same words, so the first to go pins the mistakes in them.
            fresh = found.reader is None and found.gaps_reader is None
            if locked is not None and fresh:
                files[rehearsal.PLANTED] = self._planted(run_id, found)
            elif planted is not None:
                if not fresh:
                    raise RunError(
                        f"run {run_id} has been read already: mistakes go in before that"
                    )
                found.plants = rehearsal.load_planted(planted, run_id, bar=False)
                files[rehearsal.PLANTED] = planted.read_bytes()
            if pinned is None:
                files[runs.PIN_FILES[stage]] = to_json_bytes(
                    {
                        "schema_version": runs.SCHEMA_VERSION,
                        "reader": runs.setting_record(setting, loaded),
                    }
                )
            calls = found.reader_calls(stage, loaded, setting)
            if waiting := [n for n in found.inputs.trials if n not in found.written]:
                notes.append(
                    f"{len(waiting)} trial(s) are not written yet and are left out, {waiting[0]} first"
                )

        prices = pricing.load_prices(self.prices_path, today=self.today())
        prices.for_model(setting.model)
        spend.refuse_rows_after_today(ledger.read_rows(self.ledger_path), self.today())
        state = states[stage]
        pending = [call for call in calls if not state.final(call.request_id)]
        if not pending:
            for note in notes:
                self.say(note)
            self.say(f"nothing to send: every {stage} request that can go has its outcome")
            return None
        pending = pending[:limit]
        number = sum(1 for batch in state.batches if batch.batch is not None) + 1
        if self._check_unsent(state, number, pending):
            notes.append(UNFINISHED.format(stage=stage, number=number))
        return Plan(pending, len(calls), number, setting, files, prices, git.commit, notes)

    def _locked(self, folder: Path) -> lock.Lock:
        """A rehearsal runs the lock, from committed files, and once: a second would be tuning on them."""
        found = lock.load(self.finder_dir)
        if changed := self.changed(self.root):
            raise RunError(
                "a rehearsal reads only committed files, and these differ from HEAD or are untracked: "
                f"{', '.join(changed[:5])}"
            )
        for other in sorted((self.finder_dir / "runs").glob(f"*/{lock.NAME}")):
            if other.parent != folder and other.read_bytes() == found.body:
                raise RunError(f"{other.parent.name} already rehearsed this lock")
            if other.parent == folder and other.read_bytes() != found.body:
                raise RunError(f"{folder.name} was started under another lock")
        return found

    def _planted(self, run_id: str, found: runs.Evaluation) -> bytes:
        """The twenty mistakes, checked against the words they stand in for, before anything is sent."""
        if len(found.written) != len(found.inputs.trials):
            raise RunError("a rehearsal is read only when all of its trials are written")
        path = rehearsal.folder(self.finder_dir, run_id) / rehearsal.PLANTED
        if not path.is_file():
            raise RunError(f"the mistakes are not planted yet: there is no {path}")
        found.plants = rehearsal.load_planted(path, run_id)
        return path.read_bytes()

    # --- send and collect -----------------------------------------------------------------

    def submit(
        self,
        run_id: str,
        stage: str,
        *,
        kind: str | None = None,
        trials: Sequence[str] | None = None,
        prompt: str | None = None,
        effort: str | None = None,
        max_tokens: int | None = None,
        limit: int | None = None,
        dry_run: bool = False,
        wait: bool = False,
        words_from: str | None = None,
        planted: Path | None = None,
    ) -> None:
        """``words_from`` reads another run's written words again, in a run of their own, with the mistakes
        of the file ``planted`` in them."""
        plan = self._plan(
            run_id,
            stage,
            kind=kind,
            trials=trials,
            prompt=prompt,
            effort=effort,
            max_tokens=max_tokens,
            limit=limit,
            words_from=words_from,
            planted=planted,
        )
        if plan is None:
            return
        lines = sum(len(call.positions) for call in plan.calls)
        sizes = [len(canonical_bytes(call.body).decode("utf-8")) for call in plan.calls]
        self.say(
            f"finder run {run_id} (line {runs.LEDGER_LINE}), {stage} Batch {plan.number}: "
            f"{len(plan.calls)} request(s) of {plan.total}, {lines} lines, to {plan.setting.model}, effort "
            f"{plan.setting.effort}, max_tokens {plan.setting.max_tokens}"
        )
        self.say(f"request sizes in characters: {sum(sizes):,} in all, {max(sizes):,} the largest")
        for note in plan.notes:
            self.say(note)
        if dry_run:
            first = plan.calls[0]
            self.say(f"--- dry run: the body of {first.request_id} (nothing is sent) ---")
            self.say(json.dumps(first.body, indent=2, ensure_ascii=False))
            return
        client = self._client()
        spend.authorize(
            counted=self._count(client, plan.calls),
            model=plan.setting.model,
            mode="batch",
            prices=plan.prices,
            ledger_path=self.ledger_path,
            today=self.today(),
            ask=self.ask,
            say=self.say,
            label=f"finder {stage} run {run_id}",
            line=runs.LEDGER_LINE,
        )
        folder = self.folder(run_id)
        folder.mkdir(parents=True, exist_ok=True)
        for name, body in plan.files.items():
            store.write_once(folder / name, body)
        self._send(
            client,
            folder,
            stage,
            plan.number,
            plan.calls,
            model=plan.setting.model,
            prices=plan.prices,
            git_commit=plan.git_commit,
            collect_command=f"{COMMAND} collect --run {run_id}",
        )
        if wait:
            self.wait(run_id)

    def wait(self, run_id: str) -> None:
        """Collect the open Batch once it ends. Stopping it loses nothing: ``collect`` does the same later."""
        self.say(
            "waiting for it to finish, then collecting it. You can leave this running, or stop it with "
            f"Ctrl-C and lose nothing: {COMMAND} collect --run {run_id}"
        )
        folder = self.folder(run_id)
        unreachable = 0
        for _ in range(MAX_WAITS):
            self.sleep(WAIT_SECONDS)
            try:
                self.collect(run_id)
                unreachable = 0
            except Unreachable as error:
                unreachable += 1
                if unreachable == MAX_UNREACHABLE:
                    raise
                self.say(f"{error}. Trying again")
            if not any(batchfiles.stage_state(folder, stage).open for stage in plain.STAGES):
                return
        raise RunError(
            f"the Batch has not finished in two hours. Nothing is lost: collect it later with {COMMAND} "
            f"collect --run {run_id}"
        )

    def round(
        self,
        run_id: str,
        *,
        kind: str,
        writer: str,
        reader: str,
        effort: str | None = None,
        trials: Sequence[str] | None = None,
    ) -> None:
        """Write, wait, read, wait: one key, and his typed yes before each of the two Batches."""
        self.submit(
            run_id, WRITE, kind=kind, trials=trials, prompt=writer, effort=effort, wait=True
        )
        self.submit(run_id, READ, prompt=reader, wait=True)

    def readers(self, run_id: str) -> None:
        """Both readers of a run whose settings are locked: one key, and a typed yes before each Batch."""
        self.submit(run_id, GAPS, wait=True)
        self.submit(run_id, READ, wait=True)

    def rehearse(self, run_id: str) -> None:
        """The whole rehearsal: one key, and a typed yes before each of the three Batches.

        It stops before a reader is paid for if the writer and the code have already missed a row. Then it
        waits for Opus's two files, the planted mistakes and the verdicts, and checks them, before the readers
        are asked. Stopped and run again, it goes on where it was."""
        if not (self.folder(run_id) / "run.json").is_file():
            self.submit(run_id, WRITE, kind=runs.REHEARSAL, wait=True)
        elif batchfiles.stage_state(self.folder(run_id), WRITE).open:
            self.wait(run_id)
        found = self.evaluate(run_id)
        if len(found.written) != len(found.inputs.trials):
            raise RunError("some of the writer's calls have no reply yet: a person looks")
        rows = report.writer_rows(found)
        if missed := rows.missed():
            raise RunError(
                f"the bar is missed already, so nothing more is paid for: {'; '.join(missed)}"
            )
        self.say(
            f"the writer's own rows are met: {rows.lost} of {rows.lines} lines lost, {rows.miscalled} miscalled, "
            f"{rows.odd_kept} of {rows.odd} odd lines kept back"
        )
        folder = rehearsal.folder(self.finder_dir, run_id)
        self.say(
            "waiting for Claude to plant the mistakes and read its 200 lines. Leave this running"
        )
        for _ in range(MAX_READING_WAITS):
            if (folder / rehearsal.VERDICTS).is_file():
                break
            self.sleep(WAIT_SECONDS)
        else:
            raise RunError("nobody wrote the verdicts in three hours. Run this again to go on")
        plants = rehearsal.load_planted(folder / rehearsal.PLANTED, run_id)
        rehearsal.plant(found.written, plants)
        drawn = rehearsal.sample(found.written, plants, lock.load(self.finder_dir).seed)
        rehearsal.load_verdicts(folder / rehearsal.VERDICTS, run_id, drawn)
        self.say("both are written down. Now the two readers")
        self.readers(run_id)

    def collect(self, run_id: str) -> None:
        spend.refuse_key_in_environment(self.environ)
        folder = self.folder(run_id)
        runs.load_run(folder)
        waiting = [
            (stage, batch)
            for stage in plain.STAGES
            for batch in batchfiles.read_stage(folder, stage)
            if batch.batch is not None and batch.collected is None
        ]
        if not waiting:
            self.say(f"run {run_id}: no open Batch, nothing to collect")
            return
        if len(waiting) > 1:
            raise RunError(f"run {run_id} has more than one open Batch: a person must look")
        stage, batch = waiting[0]
        created = ended = None
        replies = batch.replies
        if replies is None:
            times = self._fetch(folder, stage, batch)
            if times is None:
                return
            created, ended = times
            replies = batchfiles.read_stage(folder, stage)[batch.n - 1].replies
            assert replies is not None
        self._finish(
            folder,
            run_id,
            stage,
            batch,
            replies,
            created,
            ended,
            model=runs.MODELS[stage],
            line=runs.LEDGER_LINE,
            collect_command=f"{COMMAND} collect --run {run_id}",
        )


def _states(found: runs.Evaluation) -> dict[str, batchfiles.Stage]:
    return {WRITE: found.write_stage, GAPS: found.gaps_stage, READ: found.read_stage}


def _refuse_unless_ready(run_id: str, stage: str, state: batchfiles.Stage) -> None:
    if state.open:
        raise RunError(
            f"{stage} Batch {state.open[0]} was sent and has not been collected: run "
            f"{COMMAND} collect --run {run_id} first"
        )
    if state.rejected:
        first = sorted(state.rejected)[0]
        raise RunError(
            f"the API refused {first} ({state.rejected[first]}): our request or our account is at fault, "
            "and this run sends nothing more. Fix it and start a new run"
        )
    if state.canceled:
        raise RunError(f"{state.canceled[0]} came back canceled, which we never ask for")
