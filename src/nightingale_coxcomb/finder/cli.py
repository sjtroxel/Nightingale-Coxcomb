"""``python -m nightingale_coxcomb.finder <command>``.

| Command | What it does |
|---|---|
| ``snapshot`` | Fetch every trial the finder can list into ``demo/finder/snapshot/<today>/`` (network) |
| ``expected`` | Write what the rules say of every study we hold: ``demo/finder/expected.json`` |
| ``trials`` | Cut every listed trial's rules into its page's lines: ``demo/finder/trials/`` |
| ``words`` | What each explained trial's page shows, and the counts: ``words/`` and ``figures.json`` |
| ``check`` | What can be recomputed from committed files (inside ``make demo-check``) |
| ``live`` | Run every search and read every trial now, and compare (network; ``make finder-live``) |
| ``write`` | Send a run's lists to the writer of plain words. **Paid, after his typed yes** |
| ``gaps`` | Send the lines that passed to the reader of what is missing. **Paid, after his typed yes** |
| ``read`` | Send the trials that are written to the reader. **Paid, after his typed yes** |
| ``round`` | ``write``, wait, ``read``, wait: one key, and a typed yes before each. **Paid** |
| ``rehearse`` | A whole rehearsal: one key, a typed yes before each of three Batches. **Paid** |
| ``build`` | Write and read the trials of ``build.py``: one key, a typed yes a stage. **Paid** |
| ``readers`` | A rehearsal's ``gaps`` and then ``read``: one key, and a typed yes before each. **Paid** |
| ``collect`` | Save an ended Batch's replies and charge them to the ledger |
| ``report`` | What a run's replies came to: ``demo/finder/reports/<run>.md`` |
| ``planting`` | A rehearsal's lines in the seed's order, for the twenty planted mistakes |
| ``sheet`` | The 200 lines Opus reads: ``demo/finder/reports/<run>-200.md`` |
| ``bar`` | Hold a rehearsal to its bar: ``demo/finder/rehearsals/<run>/result.json`` |

Run from the repository root. Exit codes: 0 done; 1 refused or a check failed; 2 a usage error.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from nightingale_coxcomb import ledger
from nightingale_coxcomb.demo import DEMO_DIR, DemoError
from nightingale_coxcomb.finder import (
    FINDER_DIR,
    expected,
    live,
    lock,
    plain,
    rehearsal,
    report,
    runs,
    snapshot,
    trials,
    words,
)
from nightingale_coxcomb.finder import stage as new_or_returned
from nightingale_coxcomb.finder.cancers import load_cancers
from nightingale_coxcomb.finder.run import Runner
from nightingale_coxcomb.run.backends import CountFailed
from nightingale_coxcomb.run.prices import PriceError
from nightingale_coxcomb.run.spend import ChargeNotRecorded, SpendRefused, UnreadableUsage
from nightingale_coxcomb.run.store import AlreadyWritten


def _snapshot() -> int:
    done = snapshot.fetch(load_cancers())
    print(
        f"finder snapshot: wrote {done.folder} ({done.searches} searches, {done.studies} trials, "
        f"data of {done.data_timestamp})"
    )
    return 0


def _expected() -> int:
    body = expected.expected_bytes()
    (FINDER_DIR / expected.NAME).write_bytes(body)
    print(f"finder expected: wrote {FINDER_DIR / expected.NAME} ({len(body) // 1024} KB)")
    return 0


def _trials() -> int:
    built = trials.build(snapshot.load(snapshot.latest()), load_cancers())
    trials.write(built)
    size = sum(len(body) for body in built.values()) // 1024
    print(f"finder trials: wrote {len(built)} files to {trials.TRIALS} ({size} KB)")
    return 0


def _words() -> int:
    built = words.everything(FINDER_DIR)
    words.write(FINDER_DIR, built)
    print(f"finder words: wrote {words.FIGURES} and {len(built) - 1} files to {words.FOLDER}/")
    return 0


def _check() -> int:
    listed = load_cancers()
    print(
        f"finder-check: ok: cancers.json: {len(listed.cancers)} cancers in {len(listed.groups)} groups"
    )
    folder = snapshot.latest()
    found = snapshot.load(folder)
    print(f"finder-check: ok: snapshot/{found.date}: {len(found.studies)} trials verified")
    path = FINDER_DIR / expected.NAME
    if not path.is_file() or path.read_bytes() != expected.expected_bytes(DEMO_DIR):
        print(f"finder-check: FAILED: {expected.NAME} is not what the rules say", file=sys.stderr)
        return 1
    print(f"finder-check: ok: {expected.NAME}: equals the rebuild")
    built = trials.build(found, listed)
    if differ := trials.differing(built):
        print(
            f"finder-check: FAILED: trials/: {len(differ)} files are not what the snapshot gives, "
            f"{differ[0]} first",
            file=sys.stderr,
        )
        return 1
    whole = sum(b'"lines": null' in body for body in built.values())
    print(
        f"finder-check: ok: trials/: {len(built)} trials with a page, {whole} of them shown whole; "
        "equal the rebuild"
    )
    reading = new_or_returned.check(FINDER_DIR / new_or_returned.NAME, built)
    print(
        f"finder-check: ok: {new_or_returned.NAME}: "
        f"{sum(map(len, reading.kept.values()))} lines kept and "
        f"{sum(map(len, reading.dropped.values()))} dropped, every one that has a word"
    )
    if (FINDER_DIR / lock.NAME).exists():
        lock.load(FINDER_DIR)
        print(f"finder-check: ok: {lock.NAME}: the prompts and the checks are the locked ones")
    folders = sorted(path for path in (FINDER_DIR / "runs").glob("*") if path.is_dir())
    for run in folders:
        runs.check_folder(run)
    print(
        f"finder-check: ok: runs/: {len(folders)} runs of plain words, every file as it was saved"
    )
    shown = words.everything(FINDER_DIR)
    if differ := words.differing(FINDER_DIR, shown):
        print(
            f"finder-check: FAILED: {len(differ)} files of the plain words are not what the runs give, "
            f"{differ[0]} first",
            file=sys.stderr,
        )
        return 1
    print(
        f"finder-check: ok: {words.FOLDER}/: {len(shown) - 1} explained trials; equal the rebuild"
    )
    return 0


def _live() -> int:
    listed, before = load_cancers(), snapshot.load(snapshot.latest())
    pages = [path.stem for path in trials.TRIALS.glob("NCT*.json")]
    explained = [path.stem for path in (FINDER_DIR / words.FOLDER).glob("NCT*.json")]
    for line in live.report(listed, before):
        print(line)
    for line in live.reread(listed, before, pages, explained):
        print(line)
    return 0


COMMANDS = {
    "snapshot": _snapshot,
    "expected": _expected,
    "trials": _trials,
    "words": _words,
    "check": _check,
    "live": _live,
}
REFUSALS = (
    DemoError,
    SpendRefused,
    ChargeNotRecorded,
    UnreadableUsage,
    ledger.LedgerError,
    PriceError,
    CountFailed,
    AlreadyWritten,
)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m nightingale_coxcomb.finder", description="The trial finder's build steps."
    )
    commands = parser.add_subparsers(dest="command", required=True)
    for name in sorted(COMMANDS):
        commands.add_parser(name)
    for stage in plain.STAGES:
        sending = commands.add_parser(stage)
        sending.add_argument("--run", required=True, help="the run's name, such as dev-1")
        sending.add_argument(
            "--prompt", help="the prompt's folder, such as plain-v1; a run pins it"
        )
        sending.add_argument("--effort", choices=plain.EFFORTS)
        sending.add_argument("--max-tokens", type=int)
        sending.add_argument("--limit", type=int, help="send only the first N that are waiting")
        sending.add_argument("--dry-run", action="store_true", help="show it; no key, nothing sent")
        sending.add_argument(
            "--wait", action="store_true", help="wait for the Batch, then collect it"
        )
        if stage == plain.WRITE:
            sending.add_argument("--kind", choices=(runs.DEVELOPMENT, runs.REHEARSAL))
            sending.add_argument("--trials", nargs="+", metavar="NCT")
        else:
            sending.add_argument("--words-from", metavar="RUN", help="read that run's words again")
            sending.add_argument("--planted", type=Path, help="mistakes to put into them first")
    both = commands.add_parser("round")
    both.add_argument("--run", required=True)
    both.add_argument("--kind", choices=(runs.DEVELOPMENT,), required=True)
    both.add_argument("--writer", required=True, help="the writer's prompt, such as plain-v2")
    both.add_argument("--reader", required=True, help="the reader's prompt, such as read-v2")
    both.add_argument("--effort", choices=plain.EFFORTS, help="the writer's")
    for name in ("rehearse", "readers", "collect"):
        commands.add_parser(name).add_argument("--run", required=True)
    building = commands.add_parser("build")
    building.add_argument("--run", required=True)
    building.add_argument("--dry-run", action="store_true", help="what is next; no key, no send")
    planting = commands.add_parser("planting")
    planting.add_argument("--run", required=True)
    planting.add_argument("--first", type=int, default=60)
    for name in ("sheet", "bar"):
        commands.add_parser(name).add_argument("--run", required=True)
    showing = commands.add_parser("report")
    showing.add_argument("--run", required=True)
    showing.add_argument("--blind", action="store_true", help="leave out what the reader found")
    return parser


def _rehearsal(asked: argparse.Namespace, runner: Runner) -> int:
    found = runner.evaluate(asked.run)
    seed = lock.load(runner.finder_dir).seed
    if asked.command == "planting":
        print(report.planting(found, seed, asked.first))
        return 0
    folder = rehearsal.folder(runner.finder_dir, asked.run)
    plants = found.plants or rehearsal.load_planted(folder / rehearsal.PLANTED, asked.run)
    drawn = rehearsal.sample(found.written, plants, seed)
    if asked.command == "sheet":
        path = runner.finder_dir / "reports" / f"{asked.run}-200.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        text = rehearsal.sheet(found.inputs.trials, found.written, drawn)
        path.write_text(text, encoding="utf-8")
        print(f"finder sheet: wrote {path}")
        return 0
    verdicts = rehearsal.load_verdicts(folder / rehearsal.VERDICTS, asked.run, drawn)
    # If the bar is met these words are used, and so are any written and read the same way before: none of
    # them is paid for again.
    done = runs.same_words(runner.finder_dir, asked.run)
    lines = report.first_lines(snapshot.load(snapshot.latest()), trials.TRIALS, done)
    spent = ledger.read_rows(runner.ledger_path)
    rows = rehearsal.bar(report.measure(found, verdicts, lines, spent))
    met = all(row.met for row in rows)
    result = {
        "schema_version": 1,
        "run": asked.run,
        "met": met,
        "bar": [vars(row) for row in rows],
    }
    path = folder / rehearsal.RESULT
    path.write_text(rehearsal.dumps(result), encoding="utf-8")
    for row in rows:
        print(f"{'met   ' if row.met else 'MISSED'}  {row.what}: {row.found} (the bar: {row.bar})")
    print(f"finder bar: {'met' if met else 'MISSED'}; wrote {path}")
    return 0


def _plain_words(asked: argparse.Namespace, runner: Runner) -> int:
    if asked.command == "collect":
        runner.collect(asked.run)
    elif asked.command == "rehearse":
        runner.rehearse(asked.run)
    elif asked.command == "build":
        runner.build(asked.run, asked.dry_run)
    elif asked.command == "readers":
        runner.readers(asked.run)
    elif asked.command == "report":
        path = report.write_report(runner.finder_dir, runner.evaluate(asked.run), asked.blind)
        print(f"finder report: wrote {path}")
    elif asked.command == "round":
        runner.round(
            asked.run,
            kind=asked.kind,
            writer=asked.writer,
            reader=asked.reader,
            effort=asked.effort,
        )
    else:
        runner.submit(
            asked.run,
            asked.command,
            kind=getattr(asked, "kind", None),
            trials=getattr(asked, "trials", None),
            prompt=asked.prompt,
            effort=asked.effort,
            max_tokens=asked.max_tokens,
            limit=asked.limit,
            dry_run=asked.dry_run,
            wait=asked.wait,
            words_from=getattr(asked, "words_from", None),
            planted=getattr(asked, "planted", None),
        )
    return 0


def main(argv: Sequence[str] | None = None, runner: Runner | None = None) -> int:
    asked = _parser().parse_args(argv)
    try:
        if asked.command in COMMANDS:
            return COMMANDS[asked.command]()
        if asked.command in ("planting", "sheet", "bar"):
            return _rehearsal(asked, runner or Runner())
        return _plain_words(asked, runner or Runner())
    except REFUSALS as error:
        print(f"finder {asked.command}: {error}", file=sys.stderr)
        return 1
