"""``python -m nightingale_coxcomb.situation <command>``.

| Command | What it does |
|---|---|
| ``check`` | The made-up situations, their keys and every run agree (inside ``make demo-check``) |
| ``send`` | Send a run's requests to the model. **Paid, after his typed yes** |
| ``time`` | Ask a run's requests one at a time and time each answer. **Paid, after his typed yes** |
| ``collect`` | Save an ended Batch's replies and charge them to line 9 |
| ``report`` | What a run's replies came to: ``demo/situation/reports/<run>.md`` |

The two free steps around them are the function's own code: ``npm --prefix web run situation --``, then
``requests <run> ...`` before ``send`` or ``read <run>`` after ``collect``. Run from the repository root. Exit
codes: 0 done; 1 refused or a check failed; 2 a usage error.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

from nightingale_coxcomb import ledger
from nightingale_coxcomb.demo import DemoError
from nightingale_coxcomb.run import prices as pricing
from nightingale_coxcomb.run.backends import CountFailed, RequestRejected
from nightingale_coxcomb.run.spend import ChargeNotRecorded, SpendRefused, UnreadableUsage
from nightingale_coxcomb.run.store import AlreadyWritten
from nightingale_coxcomb.situation import cases, report, runs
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
    for name in ("send", "time", "collect", "report"):
        one = commands.add_parser(name)
        one.add_argument("--run", required=True, help="the run's name, such as dev-1")
        if name in ("send", "time"):
            one.add_argument("--dry-run", action="store_true", help="show it; no key, nothing sent")
        if name == "send":
            one.add_argument(
                "--wait", action="store_true", help="wait for the Batch, then collect it"
            )
    return parser


def _check(runner: Runner) -> None:
    for line in cases.check(runner.root):
        print(f"situation-check: ok: {line}")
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
        elif asked.command == "send":
            runner.send(asked.run, dry_run=asked.dry_run, wait=asked.wait)
        elif asked.command == "time":
            runner.time(asked.run, dry_run=asked.dry_run)
        elif asked.command == "collect":
            runner.collect(asked.run)
        else:
            one = runner.asked(asked.run)
            replies = runs.load_replies(runner.folder(asked.run), one)
            prices = pricing.load_prices(runner.prices_path, today=runner.today())
            path = report.write(one, replies, prices, runner.situation_dir, runner.root)
            print(f"situation report: wrote {path}")
    except REFUSALS as error:
        print(f"situation {asked.command}: {error}", file=sys.stderr)
        return 1
    return 0
