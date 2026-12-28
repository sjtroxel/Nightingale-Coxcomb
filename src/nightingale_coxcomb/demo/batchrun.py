"""Sending a Batch, collecting it and charging it, once each (Phase 5 Part B doc §9 and §10).

**This module spends his money.** *Moved here from ``run.py`` on 2026-12-28* so that the trial finder's runner
(``finder/run.py``) and the demo's have one copy of it. It knows no story, no trial and no prompt: a runner
decides what to send and why, asks ``spend.authorize`` for his typed yes, and hands the calls here.

``send`` writes the requests, sends them, then writes the Batch's ID. ``finish`` charges the ledger and then
writes ``collected.json``. Every step can be repeated after an interruption: saved replies are read from disk
without a key, and a Batch the ledger names is not charged twice.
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
from pathlib import Path
from typing import Any

from nightingale_coxcomb import ledger
from nightingale_coxcomb.demo import batchfiles, requests, to_json_bytes
from nightingale_coxcomb.demo.batchfiles import RunError
from nightingale_coxcomb.instrument.request_body import body_sha256
from nightingale_coxcomb.run import backends, spend, store
from nightingale_coxcomb.run import prices as pricing
from nightingale_coxcomb.run.records import BatchPrices, GitState, git_state

COUNT_WAITS = (5, 10, 20, 40, 60)  # seconds, after each failed free count
PAUSE_SECONDS = 0.2
PROGRESS_EVERY = 50

UNFINISHED = (
    "NOTE: an earlier send of {stage} Batch {number} did not finish, and the API may have taken it. Look at the "
    "Batches page in the Console first: if a Batch from that time is there, do not type yes, or it is paid for "
    "twice"
)


class Unreachable(RunError):
    """The Batch's state or results could not be read just now. Nothing was written: it can be tried again."""


def changed_among(root: Path, paths: Sequence[str]) -> list[str]:
    """What under ``paths`` differs from ``HEAD`` or is untracked."""
    try:
        done = subprocess.run(
            ["git", "status", "--porcelain", "--untracked-files=all", "--", *paths],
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
class BatchRunner:
    """What every runner touches, passed in, so a test gives fakes and temporary paths."""

    environ: Mapping[str, str] = field(default_factory=lambda: os.environ)
    getpass: Callable[[str], str] = _getpass.getpass
    ask: Callable[[str], str] = input
    say: Callable[[str], None] = print
    today: Callable[[], datetime.date] = datetime.date.today
    utc: Callable[[], str] = _utc_now
    sleep: Callable[[float], None] = time.sleep
    make_client: Callable[[str], backends.Client] = backends.make_client
    root: Path = Path()
    ledger_path: Path = ledger.LEDGER
    prices_path: Path = pricing.PRICES
    git: Callable[[], GitState] = git_state

    def _client(self) -> backends.Client:
        typed = self.getpass("Anthropic API key (typed hidden, used for this command only): ")
        if not typed.strip():
            raise spend.SpendRefused("no key was typed. Nothing was sent")
        return self.make_client(typed.strip())

    def _check_unsent(
        self, state: batchfiles.Stage, number: int, pending: Sequence[requests.Call]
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

    def _count(
        self, client: backends.Client, calls: Sequence[requests.Call]
    ) -> list[spend.Counted]:
        total = len(calls)
        self.say(f"counting {total} requests' input tokens (free)")
        counted = []
        raw, cached = 0, False
        for index, call in enumerate(calls):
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

    def _send(
        self,
        client: backends.Client,
        folder: Path,
        stage: str,
        number: int,
        calls: Sequence[requests.Call],
        *,
        model: str,
        prices: pricing.PriceFile,
        git_commit: str,
        collect_command: str,
    ) -> None:
        path = folder / f"{stage}-{number}.requests.json"
        if not path.exists():  # a send that failed left it, and _plan checked it is this one
            store.write_once(
                path,
                to_json_bytes(
                    {
                        "schema_version": batchfiles.SCHEMA_VERSION,
                        "stage": stage,
                        "requests": {
                            c.request_id: {
                                "sha256": body_sha256(c.body),
                                "positions": list(c.positions),
                                "body": c.body,
                            }
                            for c in calls
                        },
                    }
                ),
            )
        # The bodies are sent as built, not as read back: the saved file sorts keys, and the order of a
        # schema's properties is the order the reply's fields come in.
        try:
            batch = client.messages.batches.create(
                requests=[{"custom_id": c.request_id, "params": c.body} for c in calls]  # type: ignore[typeddict-item]
            )
        except Exception as error:
            raise RunError(
                f"the Batch could not be created ({type(error).__name__}): {str(error)[:300]}. No Batch "
                "file was written. If this was a timeout or a lost connection, look at the Console's Batches "
                "page before running the command again: the API may have taken it"
            ) from error
        recorded = BatchPrices(
            model=model,
            date_read=prices.date_read.isoformat(),
            source_url=prices.source_url,
            prices=prices.for_model(model),
        )
        record = {
            "schema_version": batchfiles.SCHEMA_VERSION,
            "stage": stage,
            "batch_id": batch.id,
            "request_ids": [c.request_id for c in calls],
            "submitted_utc": self.utc(),
            "git_commit": git_commit,
            "prices": recorded.model_dump(mode="json"),
        }
        body = to_json_bytes(record)
        target = folder / f"{stage}-{number}.batch.json"
        try:
            store.write_once(target, body)
        except BaseException as error:
            raise RunError(
                f"the Batch was created ({batch.id}) but {target} could not be written: {error}. Write "
                "that file by hand before collecting, or the Batch is lost to this run:\n"
                f"{body.decode('utf-8')}"
            ) from error
        self.say(
            f"submitted {stage} Batch {number}: {batch.id}, {len(calls)} requests. Collect "
            f"it with {collect_command}"
        )

    def _fetch(
        self, folder: Path, stage: str, batch: batchfiles.Batch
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
            raise Unreachable(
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
        run_id: str,
        stage: str,
        batch: batchfiles.Batch,
        replies: Mapping[str, Mapping[str, Any]],
        created: str | None,
        ended: str | None,
        *,
        model: str,
        line: str,
        collect_command: str,
    ) -> None:
        """Charge what was billed, once for the Batch, then write ``collected.json``."""
        assert batch.batch is not None
        batch_id = batch.batch["batch_id"]
        entries: dict[str, dict[str, Any]] = {}
        billed = []
        for request_id, answer in sorted(replies.items()):
            result = answer["result"]
            outcome = result.get("type")
            entry: dict[str, Any] = {
                "outcome": outcome if outcome in batchfiles.OUTCOMES else "canceled",
                "error_type": None,
                "input_tokens": None,
                "output_tokens": None,
            }
            if outcome == "succeeded":
                message = result.get("message")
                usage = message.get("usage") if isinstance(message, Mapping) else None
                billed.append(spend.Billed(request_id, model, "batch", usage))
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
                run_id=run_id,
                batch_id=batch_id,
                line=line,
                collect_command=collect_command,
            )
        except spend.UnreadableUsage as error:
            problem, row = error, None
        if row is not None:
            self.say(f"ledger: charged ${row.amount} to line {line} for batch {batch_id}")
        store.write_once(
            folder / f"{stage}-{batch.n}.collected.json",
            to_json_bytes(
                {
                    "schema_version": batchfiles.SCHEMA_VERSION,
                    "batch_id": batch_id,
                    "collected_utc": self.utc(),
                    "batch_created_utc": created,
                    "batch_ended_utc": ended,
                    "requests": entries,
                }
            ),
        )
        state = batchfiles.stage_state(folder, stage)
        answered = sum(e["outcome"] == "succeeded" for e in entries.values())
        again = sorted(i for i in entries if not state.final(i) and i not in state.rejected)
        given_up = sorted(i for i in entries if state.final(i) and i not in state.replies)
        self.say(
            f"collected {stage} Batch {batch.n}: {answered} replies, {len(again)} to send again, "
            f"{len(given_up)} with no reply after {batchfiles.MAX_TRIES} tries"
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
