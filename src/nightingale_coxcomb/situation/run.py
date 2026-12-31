"""Sends a run's requests, collects them and charges them to line 9. **This module spends his money.**

It is ``demo/batchrun.py``'s runner with one kind of request. Before anything is sent, in this order: refuse
a key in the environment; the request file, and that this run was not started with another; every input
committed; the sets it may send; an open Batch; the price and ledger checks. Then the key, a free count of
every request, the checks of ``run/spend.py``, and his typed yes. Nothing is written before the yes.

The reading stays in the United States, which costs 1.1 times the price (``us_prices``).
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from time import perf_counter

from nightingale_coxcomb import ledger
from nightingale_coxcomb.demo import batchfiles, to_json_bytes
from nightingale_coxcomb.demo.batchfiles import RunError
from nightingale_coxcomb.demo.batchrun import (
    UNFINISHED,
    BatchRunner,
    Unreachable,
    changed_among,
)
from nightingale_coxcomb.demo.requests import Call
from nightingale_coxcomb.run import backends, spend, store
from nightingale_coxcomb.run import prices as pricing
from nightingale_coxcomb.situation import SITUATION_DIR, lock, runs, timing

COMMAND = "uv run --no-sync python -m nightingale_coxcomb.situation"
MUST_BE_COMMITTED = (
    "src",
    "web/src/situation",
    str(SITUATION_DIR),
    "demo/finder/trials",
    "demo/stories",
)
US_ONLY = Decimal("1.1")  # platform.claude.com, "Data residency", read 2026-12-30
WAIT_SECONDS = 30.0
MAX_WAITS = 240  # two hours; `collect` works at any time after
MAX_UNREACHABLE = 5  # in a row


def us_prices(prices: pricing.PriceFile, model: str) -> pricing.PriceFile:
    """The one model's prices for a request that must stay in the United States."""
    found = prices.for_model(model)

    def dearer(rates: pricing.Rates) -> pricing.Rates:
        return pricing.Rates.model_validate(
            {"input": str(rates.input * US_ONLY), "output": str(rates.output * US_ONLY)}
        )

    raised = pricing.ModelPrices(
        max_prompt_tokens=found.max_prompt_tokens,
        standard=dearer(found.standard),
        batch=dearer(found.batch),
    )
    return pricing.PriceFile(
        source_url=prices.source_url, date_read=prices.date_read, models={model: raised}
    )


@dataclass
class Runner(BatchRunner):
    situation_dir: Path = SITUATION_DIR
    changed: Callable[[Path, Sequence[str]], list[str]] = changed_among
    clock: Callable[[], float] = perf_counter
    _typed: backends.Client | None = None  # so that one command asks for the key once

    def _client(self) -> backends.Client:
        if self._typed is None:
            self._typed = super()._client()
        return self._typed

    def folder(self, run_id: str) -> Path:
        return batchfiles.folder_of(self.situation_dir / "runs", run_id)

    def asked(self, run_id: str) -> runs.Asked:
        self.folder(run_id)  # refuses a name that is no run's
        return runs.load_asked(self.situation_dir / "requests" / f"{run_id}.json")

    def _refuse_unless_committed(self, run_id: str) -> None:
        changed = [
            path
            for path in self.changed(self.root, MUST_BE_COMMITTED)
            if not self._is_a_reply(path, run_id)
        ]
        if changed:
            raise RunError(
                "a paid run reads only committed files, and these differ from HEAD or are untracked: "
                f"{', '.join(changed[:5])}"
            )

    def _asked_to_send(self, run_id: str) -> tuple[runs.Asked, bool]:
        """The run's requests, and whether it was started. Refused if they may not be sent."""
        spend.refuse_key_in_environment(self.environ)
        asked = self.asked(run_id)
        started = runs.check_pinned(self.folder(run_id), asked)
        if asked.measures:
            if asked.form != runs.FORM:
                raise RunError(f"{run_id}: was written in an older form of a request")
            lock.refuse_unless_the_next(
                run=run_id,
                sets=asked.sets,
                model=asked.model,
                efforts=asked.efforts,
                copies=asked.copies,
                prompt=asked.prompt,
                prompt_sha=asked.prompt_sha256,
                started=self._other_tries(run_id),
                root=self.root,
            )
        return asked, started

    def _other_tries(self, run_id: str) -> list[str]:
        """The runs of the measurement's sets that were sent already."""
        started = [path.parent.name for path in (self.situation_dir / "runs").glob("*/run.json")]
        return sorted(name for name in started if name != run_id and self.asked(name).measures)

    def _is_a_reply(self, path: str, run_id: str) -> bool:
        """What this run has saved, or what a run of development came to. Neither changes what is sent."""
        found = re.match(rf"{re.escape(str(SITUATION_DIR))}/runs/([^/]+)/", path)
        if found is None:
            return False
        if found[1] == run_id:
            return True
        asked = self.situation_dir / "requests" / f"{found[1]}.json"
        return asked.is_file() and not runs.load_asked(asked).measures

    def send(self, run_id: str, *, dry_run: bool = False, wait: bool = False) -> None:
        asked, started = self._asked_to_send(run_id)
        folder = self.folder(run_id)
        state = batchfiles.stage_state(folder, runs.STAGE)
        batchfiles.verify_sent(state, asked.calls)
        if state.open:
            raise RunError(f"a Batch is open: run {COMMAND} collect --run {run_id} first")
        if state.rejected or state.canceled:
            raise RunError("the API refused or canceled a request of this run: a person looks")
        prices = us_prices(pricing.load_prices(self.prices_path, today=self.today()), asked.model)
        rows = ledger.read_rows(self.ledger_path)
        spend.refuse_rows_after_today(rows, self.today())
        calls = [call for call in asked.calls if not state.final(call.request_id)]
        if not calls:
            self.say("nothing to send: every request has its outcome")
            return
        number = sum(1 for batch in state.batches if batch.batch is not None) + 1
        unsent = self._check_unsent(state, number, calls)
        limit = calls[0].body["max_tokens"]
        self.say(
            f"situation run {run_id} (line {runs.LEDGER_LINE}): {len(calls)} request(s), prompt {asked.prompt}, "
            f"to {asked.model}, effort {' and '.join(asked.efforts)}, max_tokens {limit}, kept in the United "
            f"States ({US_ONLY} times the price)"
        )
        if unsent:
            self.say(UNFINISHED.format(stage=runs.STAGE, number=number))
        if dry_run:
            self._say_dry(calls, prices, asked.model, spend.line_room(rows, runs.LEDGER_LINE))
            return
        self._refuse_unless_committed(run_id)
        git = self.git()
        client = self._client()
        spend.authorize(
            counted=self._count(client, calls),
            model=asked.model,
            mode="batch",
            prices=prices,
            ledger_path=self.ledger_path,
            today=self.today(),
            ask=self.ask,
            say=self.say,
            label=f"situation run {run_id}",
            line=runs.LEDGER_LINE,
        )
        folder.mkdir(parents=True, exist_ok=True)
        if not started:
            record = runs.run_record(asked, git_commit=git.commit, date=self.today().isoformat())
            store.write_once(folder / "run.json", to_json_bytes(record))
            if asked.measures:
                locked = (self.root / SITUATION_DIR / lock.NAME).read_bytes()
                store.write_once(folder / lock.NAME, locked)
        self._send(
            client,
            folder,
            runs.STAGE,
            number,
            calls,
            model=asked.model,
            prices=prices,
            git_commit=git.commit,
            collect_command=f"{COMMAND} collect --run {run_id}",
        )
        if wait:
            self.wait(run_id)

    def _say_dry(
        self,
        calls: Sequence[Call],
        prices: pricing.PriceFile,
        model: str,
        room: Decimal,
    ) -> None:
        """What it could cost at the most, with no key and nothing counted."""
        sizes = [len(json.dumps(call.body, ensure_ascii=False)) for call in calls]
        most = sum(
            (
                pricing.cost(prices.rates(model, "batch"), size, call.body["max_tokens"])
                for size, call in zip(sizes, calls, strict=True)
            ),
            Decimal(0),
        )
        self.say(
            f"dry run: {sum(sizes):,} characters in all, {max(sizes):,} in the largest. If every character were "
            f"a token and every reply ran to its limit, ${most:.2f}; line {runs.LEDGER_LINE} has ${room:.2f}. "
            "Nothing was counted, asked or sent"
        )

    def time(self, run_id: str, *, dry_run: bool = False) -> None:
        """Ask one at a time, as the site will, and write down how long each answer took. Stopped and run
        again, it asks only what has no answer yet."""
        asked, started = self._asked_to_send(run_id)
        if asked.measures:
            raise RunError("the measurement is sent by Batch and never timed: only development is")
        folder = self.folder(run_id)
        done = timing.load(folder, asked)
        prices = us_prices(pricing.load_prices(self.prices_path, today=self.today()), asked.model)
        spend.refuse_rows_after_today(ledger.read_rows(self.ledger_path), self.today())
        calls = [call for call in asked.calls if call.request_id not in done]
        if calls:
            self.say(
                f"situation run {run_id} (line {runs.LEDGER_LINE}): {len(calls)} request(s), one at a time, at "
                f"the full price, prompt {asked.prompt}, to {asked.model}, effort "
                f"{' and '.join(asked.efforts)}"
            )
            if dry_run:
                self.say("dry run: nothing was counted, asked or sent")
                return
            self._refuse_unless_committed(run_id)
            git = self.git()
            client = self._client()
            spend.authorize(
                counted=self._count(client, calls),
                model=asked.model,
                mode="standard",
                prices=prices,
                ledger_path=self.ledger_path,
                today=self.today(),
                ask=self.ask,
                say=self.say,
                label=f"situation run {run_id}",
                line=runs.LEDGER_LINE,
            )
            folder.mkdir(parents=True, exist_ok=True)
            if not started:
                record = runs.run_record(
                    asked, git_commit=git.commit, date=self.today().isoformat()
                )
                store.write_once(folder / "run.json", to_json_bytes(record))
            self._time_each(client, folder, run_id, calls, prices, asked.model)
            done = timing.load(folder, asked)
        for line in timing.summary(done, timing.failures(folder)):
            self.say(line)

    def _time_each(
        self,
        client: backends.Client,
        folder: Path,
        run_id: str,
        calls: Sequence[Call],
        prices: pricing.PriceFile,
        model: str,
    ) -> None:
        """Each answer is saved as it comes. What came is charged even if something stops the rest."""
        billed = []
        try:
            for call in calls:
                began = self.clock()
                try:
                    message, error = (
                        backends.ask_once(client, call.body, timeout=timing.TIMEOUT),
                        None,
                    )
                except backends.NoAnswer as failed:
                    message, error = None, str(failed)
                seconds = round(self.clock() - began, 2)
                timing.save(folder, call.request_id, seconds, message, error)
                if message is not None:
                    billed.append(
                        spend.Billed(call.request_id, model, "standard", message.get("usage"))
                    )
                self.say(f"  {call.request_id}: {seconds} s{'' if error is None else f', {error}'}")
        finally:
            row = spend.record_amount(
                ledger_path=self.ledger_path,
                today=self.today(),
                charge=spend.charge_of(billed, prices),
                run_id=run_id,
                line=runs.LEDGER_LINE,
            )
            if row is not None:
                self.say(f"ledger: charged ${row.amount} to line {runs.LEDGER_LINE}")

    def wait(self, run_id: str) -> None:
        """Collect the open Batch once it ends. Stopping this loses nothing: ``collect`` does it later."""
        self.say(
            "waiting for it to finish, then collecting it. You can leave this running, or stop it with "
            f"Ctrl-C and lose nothing: {COMMAND} collect --run {run_id}"
        )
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
            if not batchfiles.stage_state(self.folder(run_id), runs.STAGE).open:
                return
        raise RunError(
            f"the Batch has not finished in two hours. Nothing is lost: {COMMAND} collect --run {run_id}"
        )

    def collect(self, run_id: str) -> None:
        spend.refuse_key_in_environment(self.environ)
        asked = self.asked(run_id)
        folder = self.folder(run_id)
        if not runs.check_pinned(folder, asked):
            raise RunError(f"run {run_id} was never sent")
        waiting = [
            batch
            for batch in batchfiles.read_stage(folder, runs.STAGE)
            if batch.batch is not None and batch.collected is None
        ]
        if not waiting:
            self.say(f"run {run_id}: no open Batch, nothing to collect")
            return
        batch = waiting[0]
        created = ended = None
        replies = batch.replies
        if replies is None:
            times = self._fetch(folder, runs.STAGE, batch)
            if times is None:
                return
            created, ended = times
            replies = batchfiles.read_stage(folder, runs.STAGE)[batch.n - 1].replies
            assert replies is not None
        self._finish(
            folder,
            run_id,
            runs.STAGE,
            batch,
            replies,
            created,
            ended,
            model=asked.model,
            line=runs.LEDGER_LINE,
            collect_command=f"{COMMAND} collect --run {run_id}",
        )
