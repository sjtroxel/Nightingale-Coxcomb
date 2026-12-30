"""``python -m nightingale_coxcomb.situation <command>``.

| Command | What it does |
|---|---|
| ``check`` | The made-up situations, their keys and every run agree (inside ``make demo-check``) |
| ``lock`` | Lock the prompt, the settings and the code: ``demo/situation/lock.toml``, once |
| ``send`` | Send a run's requests to the model. **Paid, after his typed yes** |
| ``time`` | Ask a run's requests one at a time and time each answer. **Paid, after his typed yes** |
| ``collect`` | Save an ended Batch's replies and charge them to line 9 |
| ``sheet`` | What is read for rows 5 and 6 of the bar: ``reports/<run>-read.md`` |
| ``bar`` | Hold a try to its bar, once the sheet is read: ``demo/situation/result.json`` |
| ``report`` | What a run's replies came to: ``demo/situation/reports/<run>.md`` |

The two free steps around them are the function's own code: ``npm --prefix web run situation --``, then
``requests <run> ...`` before ``send`` or ``read <run>`` after ``collect``. Run from the repository root. Exit
codes: 0 done; 1 refused or a check failed; 2 a usage error.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from nightingale_coxcomb import ledger
from nightingale_coxcomb.demo import DemoError
from nightingale_coxcomb.run import prices as pricing
from nightingale_coxcomb.run import store
from nightingale_coxcomb.run.backends import CountFailed, RequestRejected
from nightingale_coxcomb.run.spend import ChargeNotRecorded, SpendRefused, UnreadableUsage
from nightingale_coxcomb.run.store import AlreadyWritten
from nightingale_coxcomb.situation import SITUATION_DIR, cases, lock, report, runs, score, verdicts
from nightingale_coxcomb.situation.run import Runner

REFUSALS = (
    DemoError,
    SpendRefused,
    ChargeNotRecorded,
    UnreadableUsage,
    ledger.LedgerError,
    pricing.PriceError,
    CountFailed,
    RequestRejected,
    AlreadyWritten,
)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m nightingale_coxcomb.situation",
        description="The measurement of the box where a family writes its own situation.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check")
    locking = commands.add_parser("lock")
    for name in ("prompt", "effort", "model"):
        locking.add_argument(f"--{name}", required=True)
    locking.add_argument("--seed", type=int, required=True)
    for name in ("send", "time", "collect", "report", "sheet", "bar"):
        one = commands.add_parser(name)
        one.add_argument("--run", required=True, help="the run's name, such as dev-1")
        if name in ("send", "time"):
            one.add_argument("--dry-run", action="store_true", help="show it; no key, nothing sent")
        if name == "send":
            one.add_argument(
                "--wait", action="store_true", help="wait for the Batch, then collect it"
            )
    return parser


def _sheet(runner: Runner, one: runs.Asked, replies: dict[str, runs.Reply]) -> Path:
    folder = runner.folder(one.run)
    rates = runs.sent_rates(folder, one.model)
    found = score.score(one, replies, one.efforts[0], rates, runner.root)
    seed = lock.parse(folder / lock.NAME)["seed"]
    path = runner.situation_dir / "reports" / f"{one.run}-read.md"
    path.parent.mkdir(exist_ok=True)
    path.write_text(verdicts.sheet(one, found, seed, runner.root), encoding="utf-8")
    return path


def _bar(runner: Runner, one: runs.Asked, replies: dict[str, runs.Reply]) -> Path:
    this = verdicts.result(one, replies, runner.folder(one.run), runner.root)
    for row in this["rows"]:
        word = "met   " if row["met"] else "MISSED"
        print(f"{word}  {row['row']}. {row['what']}: {row['found']} (the bar: {row['bar']})")
    before = [found for found in lock.tries(runner.root) if found["run"] != one.run]
    return verdicts.write([*before, this], runner.root)


def _check_results(runner: Runner) -> None:
    """The lock names what is here, and every try's result is what its replies and verdicts come to."""
    if not (runner.root / SITUATION_DIR / lock.NAME).is_file():
        return
    locked = lock.load(runner.root)
    print(
        f"situation-check: ok: {lock.NAME}: {locked.prompt} at {locked.effort} effort, all as locked"
    )
    tries = lock.tries(runner.root)
    for saved in tries:
        one = runner.asked(saved["run"])
        folder = runner.folder(one.run)
        again = verdicts.result(one, runs.load_replies(folder, one), folder, runner.root)
        if json.loads(json.dumps(again)) != saved:
            raise DemoError(
                f"{lock.RESULT}: {one.run} is not what its replies and verdicts come to"
            )
    print(f"situation-check: ok: {lock.RESULT}: {len(tries)} tries, equal the rebuild")


def _check(runner: Runner) -> None:
    for line in cases.check(runner.root):
        print(f"situation-check: ok: {line}")
    _check_results(runner)
    asked = sorted((runner.situation_dir / "requests").glob("*.json"))
    replies = 0
    for path in asked:
        one = runs.load_asked(path)
        folder = runner.folder(one.run)
        if runs.check_pinned(folder, one) and (folder / "read.json").is_file():
            replies += len(runs.load_replies(folder, one))
    print(
        f"situation-check: ok: {len(asked)} runs written, {replies} replies read as they were saved"
    )


def main(argv: Sequence[str] | None = None, runner: Runner | None = None) -> int:
    asked = _parser().parse_args(argv)
    runner = runner or Runner()
    try:
        if asked.command == "check":
            _check(runner)
        elif asked.command == "lock":
            text = lock.render(
                date=runner.today().isoformat(),
                seed=asked.seed,
                model=asked.model,
                effort=asked.effort,
                prompt=asked.prompt,
                root=runner.root,
            )
            path = runner.root / SITUATION_DIR / lock.NAME
            store.write_once(path, text.encode("utf-8"))
            lock.load(runner.root)
            print(f"situation lock: wrote {path}")
        elif asked.command == "send":
            runner.send(asked.run, dry_run=asked.dry_run, wait=asked.wait)
        elif asked.command == "time":
            runner.time(asked.run, dry_run=asked.dry_run)
        elif asked.command == "collect":
            runner.collect(asked.run)
        else:
            one = runner.asked(asked.run)
            replies = runs.load_replies(runner.folder(asked.run), one)
            if asked.command == "report":
                prices = pricing.load_prices(runner.prices_path, today=runner.today())
                path = report.write(one, replies, prices, runner.situation_dir, runner.root)
            elif asked.command == "sheet":
                path = _sheet(runner, one, replies)
            else:
                path = _bar(runner, one, replies)
            print(f"situation {asked.command}: wrote {path}")
    except REFUSALS as error:
        print(f"situation {asked.command}: {error}", file=sys.stderr)
        return 1
    return 0
