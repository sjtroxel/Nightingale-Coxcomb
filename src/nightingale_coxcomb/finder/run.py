"""The finder's runner: send the plain words' Batches, collect them, charge them to line 8 (§9.6).

**This module spends his money**, through ``demo/batchrun.py``, which the demo's runner uses too. It decides
what to send: ``write`` sends a run's lists to the writer, and ``read`` sends each trial that has been written
to the reader. Every send waits for his typed yes, after the checks of ``run/spend.py``.

In this order: refuse a key in the environment; load and check every input; refuse an open Batch; the price
and ledger checks that need no key; say what would be sent; **then** ask for the key, count every request's
input (free), run ``spend.authorize``, and send. Nothing is written before the yes.

``build`` is the one command of step 5: every list written, then every trial read by both readers, in as many
Batches as the limits of ``build.py`` make it. **His yes covers a stage of the build, not one Batch** (his,
2026-12-29, for the build only: the balance cuts it into about 17). Every check of ``spend.authorize`` still
runs before every Batch, and ``_ask_for`` says when he is asked again. Stopped anywhere and run again, it goes
on where it was.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from decimal import Decimal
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
from nightingale_coxcomb.finder import FINDER_DIR, build, lock, plain, rehearsal, report, runs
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


def changed_paths(root: Path, more: Sequence[str] = ()) -> list[str]:
    return changed_among(root, (*MUST_BE_COMMITTED, *more))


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
    unsent: bool = False  # a send of these very calls failed, and the API may have taken it
    costs: dict[str, Decimal] | None = None  # a build's, for each line at each stage
    to_come: Decimal = Decimal(0)  # a build's: all that is left of it, at those costs


@dataclass
class Yes:
    """One typed yes, for one stage of the build in one sitting."""

    room: Decimal  # line 8's, when it was asked for
    ceiling: Decimal  # the stage asks again before it would pass this
    typed: bool = False


@dataclass
class Runner(BatchRunner):
    """The runner, with everything it touches passed in, so a test gives fakes and temporary paths."""

    finder_dir: Path = FINDER_DIR
    changed: Callable[..., list[str]] = changed_paths
    published: Callable[[Path], tuple[str, ...]] = build.published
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
        saved = runs.load_run(folder)
        named = list(saved["trials"])
        if saved["kind"] == runs.BUILD:
            named = build.in_order(named, self.published(self.finder_dir))
        return runs.evaluate(self.finder_dir, folder, self._load(named))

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
        whole = found.run["kind"] if found is not None else kind
        building = whole == runs.BUILD
        if whole in (runs.REHEARSAL, runs.BUILD):
            locked = self._locked(folder, building)
            files.setdefault(lock.NAME, locked.body)
            if (folder / lock.NAME).exists():
                del files[lock.NAME]

        if stage == WRITE:
            saved = None if found is None else found.run["writer"]
            loaded, setting = self._setting(stage, saved, prompt, effort, max_tokens, locked)
            if found is None:
                named: Sequence[str]
                passed = ""
                if building:
                    assert locked is not None
                    if trials is not None:
                        raise RunError(
                            "a build takes the published trials in their order: give none"
                        )
                    passed = build.passed(self.finder_dir, locked.body)
                    done = runs.same_words(self.finder_dir, passed) | runs.built(self.finder_dir)
                    named = [n for n in self.published(self.finder_dir) if n not in done]
                    if not named:
                        raise RunError("every trial of the build has been written and read already")
                else:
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
                if building:
                    taken = runs.taken_record(self.finder_dir, passed, calls)
                    files[runs.TAKEN] = to_json_bytes(taken)
                    had = runs.answers(self.finder_dir, taken["written_in"], calls)
                    states[WRITE].replies |= had
                    notes.append(
                        f"{len(had)} of its {len(calls)} requests were answered in "
                        f"{', '.join(taken['written_in'])}: those words are used, and not paid for again"
                    )
            else:
                inputs = found.inputs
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
            inputs = found.inputs
            if locked is not None and fresh and not building:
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
        number = sum(1 for batch in state.batches if batch.batch is not None) + 1
        plan = Plan(pending, len(calls), number, setting, files, prices, git.commit, notes)
        if building:
            # A send that failed left its requests, and only the same ones may go again.
            for left in (batch.requests for batch in state.batches if batch.batch is None):
                plan.calls = [call for call in pending if call.request_id in left]
            passed = json.loads(files[runs.TAKEN])["passed"] if found is None else _passed(folder)
            measured = build.measured_in(self.finder_dir, run_id, passed)
            plan.costs = build.a_line(self.finder_dir, measured, found)
            plan.to_come = build.still_to_come(
                plan.costs,
                stage,
                sum(len(call.positions) for call in pending),
                sum(len(trial.asked()) for trial in inputs.trials.values()),
            )
        else:
            plan.calls = pending[:limit]
        if self._check_unsent(state, number, plan.calls):
            plan.unsent = True
            notes.append(UNFINISHED.format(stage=stage, number=number))
        return plan

    def _locked(self, folder: Path, building: bool = False) -> lock.Lock:
        """A rehearsal and the build run the lock, from committed files. A rehearsal runs it once: a second
        would be tuning on its trials. The build runs one that has met the bar."""
        found = lock.load(self.finder_dir)
        # The build also rests on what the rehearsals came to and on the words it takes from them.
        changed = (
            self.changed(self.root, self._rests_on(folder, found.body))
            if building
            else self.changed(self.root)
        )
        if changed:
            raise RunError(
                f"a {'build' if building else 'rehearsal'} reads only committed files, and these differ from "
                f"HEAD or are untracked: {', '.join(changed[:5])}"
            )
        if building:
            if (own := folder / lock.NAME).exists() and own.read_bytes() != found.body:
                raise RunError(f"{folder.name} was started under another lock")
            return found
        for other in sorted((self.finder_dir / "runs").glob(f"*/{lock.NAME}")):
            if other.parent != folder and other.read_bytes() == found.body:
                raise RunError(f"{other.parent.name} already rehearsed this lock")
            if other.parent == folder and other.read_bytes() != found.body:
                raise RunError(f"{folder.name} was started under another lock")
        return found

    def _rests_on(self, folder: Path, body: bytes) -> list[str]:
        passed = build.passed(self.finder_dir, body)
        others = [
            path.parent.name
            for path in sorted((self.finder_dir / "runs").glob("*/run.json"))
            if path.parent != folder
        ]
        return [
            f"{FINDER_DIR}/rehearsals/{passed}",
            *(f"{FINDER_DIR}/runs/{name}" for name in others),
        ]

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
        self._pay(run_id, stage, plan, client, self._count(client, plan.calls))
        if wait:
            self.wait(run_id)

    def _pay(
        self,
        run_id: str,
        stage: str,
        plan: Plan,
        client: backends.Client,
        counted: Sequence[spend.Counted],
        projected: Decimal | None = None,
        ask: Callable[[str], str] | None = None,
    ) -> None:
        """The checks, his typed yes, and the send. Nothing is written before the yes."""
        spend.authorize(
            counted=counted,
            model=plan.setting.model,
            mode="batch",
            prices=plan.prices,
            ledger_path=self.ledger_path,
            today=self.today(),
            ask=ask or self.ask,
            say=self.say,
            label=f"finder {stage} run {run_id}",
            line=runs.LEDGER_LINE,
            projected=projected,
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

    def build(self, run_id: str, dry_run: bool = False) -> None:
        """Step 5: write every list, then send every trial to both readers. One key, a yes for each stage.

        It stops by itself if the code loses too many of the writer's lines, before a reader is paid, or if
        the readers hold back far more than they did in the rehearsal. A person looks then."""
        folder = self.folder(run_id)
        for stage in plain.STAGES:
            yes: Yes | None = None
            while True:
                if batchfiles.stage_state(folder, stage).open:
                    self.wait(run_id)
                if stage == READ and batchfiles.stage_state(folder, READ).batches:
                    self._readers_held(run_id)
                plan = self._plan(
                    run_id,
                    stage,
                    kind=runs.BUILD,
                    trials=None,
                    prompt=None,
                    effort=None,
                    max_tokens=None,
                    limit=None,
                )
                if plan is None:
                    break
                self._say_build(run_id, stage, plan)
                if dry_run:
                    self.say("--- dry run: nothing was counted, asked or sent ---")
                    return
                yes = yes or self._yes_for(stage, plan)
                self._build_batch(run_id, stage, plan, yes)
                self.wait(run_id)
            if stage == WRITE:
                self._writer_held(run_id)
        self.say(f"the build {run_id} is written and read")

    def _say_build(self, run_id: str, stage: str, plan: Plan) -> None:
        assert plan.costs is not None
        lines = sum(len(call.positions) for call in plan.calls)
        room = spend.line_room(ledger.read_rows(self.ledger_path), runs.LEDGER_LINE)
        self.say("")
        self.say(
            f"finder build {run_id} (line {runs.LEDGER_LINE}), {stage}: {len(plan.calls)} request(s) of "
            f"{plan.total} are waiting, {lines} lines, to {plan.setting.model}, effort {plan.setting.effort}"
        )
        for note in plan.notes:
            self.say(note)
        self.say(
            f"measured cost: ${plan.costs[stage] * lines:.2f} for these, ${plan.to_come:.2f} for all that is "
            f"left of the build. Line {runs.LEDGER_LINE} has ${room:.2f}, and ${rehearsal.RESERVE} of it is "
            "held back"
        )
        if stage == WRITE and plan.to_come > room - rehearsal.RESERVE:
            raise spend.SpendRefused(
                f"the whole build does not fit line {runs.LEDGER_LINE}. Nothing was sent"
            )

    def _yes_for(self, stage: str, plan: Plan) -> Yes:
        """What a yes to this stage would cover: 1.5 times its measured cost, and never the reserve."""
        assert plan.costs is not None
        lines = sum(len(call.positions) for call in plan.calls)
        room = spend.line_room(ledger.read_rows(self.ledger_path), runs.LEDGER_LINE)
        ceiling = min(spend.projection(plan.costs[stage], lines), room - rehearsal.RESERVE)
        return Yes(room, ceiling)

    def _ask_for(self, stage: str, plan: Plan, yes: Yes, expected: Decimal) -> Callable[[str], str]:
        """Answers ``spend.authorize`` for a stage he has said yes to. He is asked himself for the first
        Batch, for a reading of the Console, for a send that failed before, and past the ceiling."""

        def ask(prompt: str) -> str:
            if "yes to spend" not in prompt:
                return self.ask(prompt)
            now = spend.line_room(ledger.read_rows(self.ledger_path), runs.LEDGER_LINE)
            spent = yes.room - now
            if yes.typed and not plan.unsent and spent + expected <= yes.ceiling:
                self.say(
                    f"covered by your yes to the {stage} stage: ${spent:.2f} of ${yes.ceiling:.2f} so far"
                )
                return spend.YES
            if yes.typed or plan.unsent:
                self.say(
                    "your yes to this stage does not cover this Batch, so it is asked for again:"
                )
                answer = self.ask(prompt)
            else:
                self.say(
                    f"THIS YES COVERS THE WHOLE {stage.upper()} STAGE, in as many Batches as it takes. It "
                    f"asks you again before the stage would pass ${yes.ceiling:.2f}"
                )
                answer = self.ask(prompt)
                yes.typed = answer == spend.YES
            return answer

        return ask

    def _build_batch(self, run_id: str, stage: str, plan: Plan, yes: Yes) -> None:
        """Count what one Batch could hold, cut it to what the limits allow, and send that after a yes."""
        assert plan.costs is not None
        rows = ledger.read_rows(self.ledger_path)
        rates = plan.prices.rates(plan.setting.model, "batch")
        most = build.most_at_once(rows, self.today())
        if not plan.unsent:
            # No more than could fit if their input were free: counting takes a while.
            each = pricing.cost(rates, 0, plan.setting.max_tokens)
            plan.calls = plan.calls[: max(1, int(most / each))]
        client = self._client()
        counted = self._count(client, plan.calls)
        if not plan.unsent:
            number = build.fits(
                counted,
                [len(call.positions) for call in plan.calls],
                rates=rates,
                cost=plan.costs[stage],
                most=most,
                room=spend.line_room(rows, runs.LEDGER_LINE),
            )
            if not number:
                raise spend.SpendRefused(
                    f"not one more request fits: the worst case may be ${most:.2f}, and line "
                    f"{runs.LEDGER_LINE} keeps ${rehearsal.RESERVE} back. Nothing was sent, and nothing "
                    "that came back is lost"
                )
            plan.calls, counted = plan.calls[:number], counted[:number]
        lines = sum(len(call.positions) for call in plan.calls)
        self.say(f"this Batch, {stage} {plan.number}: {len(plan.calls)} request(s), {lines} lines")
        projected = spend.projection(plan.costs[stage], lines)
        ask = self._ask_for(stage, plan, yes, plan.costs[stage] * lines)
        self._pay(run_id, stage, plan, client, counted, projected, ask)

    def _writer_held(self, run_id: str) -> None:
        found = self.evaluate(run_id)
        gone, lines = build.lost(found)
        self.say(
            f"written: {len(found.written)} trials, {lines} lines; code lost {gone} of them "
            f"({100 * gone / max(lines, 1):.1f} in 100)"
        )
        if gone * 100 > build.LOST_IN_100 * lines:
            raise RunError(
                f"the code lost more than {build.LOST_IN_100} lines in 100, so no reader is paid for: a "
                "person looks"
            )

    def _readers_held(self, run_id: str) -> None:
        found = self.evaluate(run_id)
        held, sent = build.withheld(found)
        if not sent:
            return
        self.say(
            f"read: {len(found.read)} of {len(found.read_calls)} trials; {sent - held} of their {sent} lines "
            f"will be shown, {held} are held back"
        )
        if sent >= build.ENOUGH_READ and held * 100 > build.WITHHELD_IN_100 * sent:
            raise RunError(
                f"the readers hold back more than {build.WITHHELD_IN_100} lines in 100, far more than in the "
                "rehearsal: a person looks before more is paid for"
            )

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


def _passed(folder: Path) -> str:
    taken = runs.load_taken(folder)
    assert taken is not None  # ``runs.evaluate`` has refused a build without one
    return str(taken["passed"])


def _states(found: runs.Evaluation) -> dict[str, batchfiles.Stage]:
    return {stage: found.stage(stage) for stage in plain.STAGES}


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
