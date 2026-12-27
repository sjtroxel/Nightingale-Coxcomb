"""``python -m nightingale_coxcomb.demo <command>``.

| Command | What it does |
|---|---|
| ``snapshot`` | Fetch the recruiting studies into ``demo/snapshot/<today>/``, write-once (network) |
| ``select`` | Apply the hard rules (rule 4 under a splitter lock); write ``demo/selection/<id>.json`` |
| ``splitter-known-answer`` | Extract NIH's paragraphs (local only; ``--check`` compares) |
| ``splitter-draw`` | Halve the known answer by seed, once: ``demo/splitter/draw.json`` |
| ``splitter-score --dev`` | Score the dev half (``--test``: the test half, once, under the lock) |
| ``splitter-lock`` | Name the committed ``splitter.py``, once: ``demo/splitter/lock-v1.json`` |
| ``sample`` | Draw each story's trials: ``demo/sample/<id>.json`` |
| ``split`` | Split every sampled trial: ``demo/split/<NCT ID>.json`` |
| ``summary`` | This part's published figures: ``demo/summary.json`` |
| ``story-number <id>`` | Print the story's numbered sentences; write nothing (needs Punkt) |
| ``story-freeze <id>`` | Check the story and write ``story-v1.json`` once (needs Punkt) |
| ``check`` | What can be recomputed from committed files (``make demo-check``) |
| ``run-submit --run <id> --stage <stage>`` | Send one Batch (**paid**; his key and yes) |
| ``run-collect --run <id>`` | Save an ended Batch's replies, charge the ledger (his key) |
| ``run-report --run <id>`` | The development report of a development or rehearsal run |
| ``records`` | The site's records from build.toml's run: ``demo/records/`` |
| ``story-check`` | Re-number each frozen story with Punkt (``make story-check``, local only) |

Run from the repository root. Exit codes: 0 done; 1 refused or a check failed; 2 a usage error. Only
``run-submit`` and ``run-collect`` talk to Anthropic, and they are run in his own terminal; otherwise only
``snapshot`` uses the network.
"""

from __future__ import annotations

import argparse
import datetime
import json
import subprocess
import sys
import time
from collections.abc import Callable, Sequence
from pathlib import Path

from nightingale_coxcomb import fetch, ledger
from nightingale_coxcomb.demo import (
    DEMO_DIR,
    DemoError,
    builds,
    check,
    ctgov,
    figures,
    known_answer,
    records,
    report,
    requests,
    run,
    runfiles,
    sample,
    selection,
    splitter_score,
    stories,
)
from nightingale_coxcomb.demo.inputs import inputs_of
from nightingale_coxcomb.demo.settings import load_settings
from nightingale_coxcomb.instrument.sentences import load_splitter
from nightingale_coxcomb.run import backends, spend
from nightingale_coxcomb.run import prices as pricing
from nightingale_coxcomb.run.store import AlreadyWritten

EXIT_OK = 0
EXIT_REFUSED = 1
EXIT_INTERRUPTED = 130
_RUN_COMMANDS = ("run-submit", "run-collect", "run-report", "records")


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m nightingale_coxcomb.demo", description="The family demo's build steps."
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("snapshot", help="fetch the dated ClinicalTrials.gov snapshot (network)")
    commands.add_parser("select", help="apply the hard rules to the latest snapshot")
    for name, text in (
        ("story-number", "print a story's numbered sentences"),
        ("story-freeze", "freeze a story (write-once)"),
    ):
        commands.add_parser(name, help=text).add_argument("id")
    answer = commands.add_parser(
        "splitter-known-answer",
        help="extract NIH's paragraphs for the latest snapshot (local only)",
    )
    answer.add_argument("--check", action="store_true", help="compare; write nothing")
    commands.add_parser("splitter-draw", help="halve the known answer, once")
    score = commands.add_parser("splitter-score", help="score one half of the known answer")
    half = score.add_mutually_exclusive_group(required=True)
    half.add_argument("--dev", action="store_const", const=splitter_score.DEV, dest="half")
    half.add_argument("--test", action="store_const", const=splitter_score.TEST, dest="half")
    commands.add_parser("splitter-lock", help="lock the committed splitter.py, once")
    commands.add_parser("sample", help="draw each story's trials")
    commands.add_parser("split", help="split every sampled trial")
    commands.add_parser("summary", help="write demo/summary.json")
    commands.add_parser("check", help="rebuild and compare what is committed")
    commands.add_parser("story-check", help="re-number the frozen stories with Punkt")
    submit = commands.add_parser("run-submit", help="send one Batch (paid: his key and typed yes)")
    submit.add_argument("--run", required=True, help="the run ID: a folder under demo/runs/")
    submit.add_argument("--stage", required=True, choices=requests.STAGES)
    submit.add_argument("--kind", choices=sorted(runfiles.KINDS), help="needed for a new run")
    submit.add_argument("--trials", nargs="+", help="development only: a subset of its trials")
    submit.add_argument("--effort", choices=requests.EFFORTS)
    submit.add_argument("--judgment-max-tokens", type=int)
    submit.add_argument("--explanation-max-tokens", type=int)
    submit.add_argument("--judgment-prompt", help="the version under demo/prompts/")
    submit.add_argument("--explanation-prompt", help="the version under demo/prompts/")
    submit.add_argument("--limit", type=int, help="send only the first N pending requests")
    submit.add_argument(
        "--dry-run", action="store_true", help="say what would be sent; ask for no key"
    )
    for name, text in (
        ("run-collect", "collect an ended Batch and charge the ledger"),
        ("run-report", "write the development report"),
    ):
        commands.add_parser(name, help=text).add_argument("--run", required=True)
    commands.add_parser("records", help="write demo/records/ from build.toml's run")
    return parser


def _report(lines: list[check.Line], name: str) -> int:
    for line in lines:
        if line.ok:
            print(f"{name}: ok: {line.text}")
        else:
            print(f"{name} FAILED: {line.text}", file=sys.stderr)
    return EXIT_OK if all(line.ok for line in lines) else EXIT_REFUSED


def main(
    argv: Sequence[str] | None = None,
    *,
    demo_dir: Path = DEMO_DIR,
    opener: ctgov.Opener = ctgov.urlopen,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
    now: Callable[[], datetime.datetime] = ctgov.utc_now,
    splitter_loader: Callable[[], stories.Splitter] = load_splitter,
    trial_reader: known_answer.TrialReader = known_answer.read_trial_file,
    root: Path = Path(),
    splitter_file: Path = splitter_score.SPLITTER_FILE,
    runner: run.Runner | None = None,
) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.command in _RUN_COMMANDS:
            runner = runner or run.Runner(demo_dir=demo_dir, root=root, splitter_file=splitter_file)
            return _runs(args, runner)
        if args.command == "check":
            return _report(check.run(demo_dir, splitter_file=splitter_file), "demo-check")
        if args.command == "story-check":
            return _report(check.run_stories(demo_dir, splitter_loader), "story-check")
        if args.command.startswith("splitter-") or args.command in ("sample", "split", "summary"):
            return _splitting(args, demo_dir, trial_reader, root, splitter_file)
        return _run(args, demo_dir, opener, sleep, clock, now, splitter_loader, splitter_file)
    except (DemoError, AlreadyWritten, fetch.CheckFailed, fetch.ManifestError, OSError) as error:
        print(f"demo {args.command} REFUSED: {error}", file=sys.stderr)
        return EXIT_REFUSED
    except (
        spend.SpendRefused,
        spend.UnreadableUsage,
        spend.ChargeNotRecorded,
        ledger.LedgerError,
        pricing.PriceError,
        backends.CountFailed,
        subprocess.SubprocessError,  # git could not say which commit is running
    ) as error:
        print(f"demo {args.command} REFUSED: {error}", file=sys.stderr)
        return EXIT_REFUSED
    except KeyboardInterrupt:
        print(f"demo {args.command}: interrupted; run it again", file=sys.stderr)
        return EXIT_INTERRUPTED


def _runs(args: argparse.Namespace, runner: run.Runner) -> int:
    demo_dir, splitter_file = runner.demo_dir, runner.splitter_file
    if args.command == "run-submit":
        runner.submit(
            args.run,
            args.stage,
            kind=args.kind,
            trials=args.trials,
            effort=args.effort,
            judgment_max_tokens=args.judgment_max_tokens,
            explanation_max_tokens=args.explanation_max_tokens,
            judgment_prompt=args.judgment_prompt,
            explanation_prompt=args.explanation_prompt,
            limit=args.limit,
            dry_run=args.dry_run,
        )
    elif args.command == "run-collect":
        runner.collect(args.run)
    elif args.command == "records":
        site = builds.load(demo_dir, splitter_file, runner.inputs)
        if not site.parts:
            raise runfiles.RunError(f"no build is complete: {'; '.join(site.waiting)}")
        built = records.build_all(site.parts, site.shown)
        counted = figures.files(demo_dir, site.parts, built)
        for why in site.waiting:
            print(f"demo records: {why}, so its trials have no record yet", file=sys.stderr)
        figures.write(counted)
        count = records.write_records(demo_dir, built)
        print(f"demo records: wrote {count} trials under {records.folder(demo_dir)}")
        for name, lines in records.tally(built).items():
            print(f"  {lines:>4}  {name}")
        for path in counted:
            print(f"demo records: wrote {path}")
    else:
        run_record = runfiles.load_run(runfiles.run_folder(demo_dir, args.run))
        inputs = inputs_of(demo_dir, splitter_file, run_record["roles_sha256"], runner.inputs)
        found = runfiles.evaluate(demo_dir, args.run, inputs)
        print(f"demo run-report: wrote {report.write_report(demo_dir, found)}")
    return EXIT_OK


def _run(
    args: argparse.Namespace,
    demo_dir: Path,
    opener: ctgov.Opener,
    sleep: Callable[[float], None],
    clock: Callable[[], float],
    now: Callable[[], datetime.datetime],
    splitter_loader: Callable[[], stories.Splitter],
    splitter_file: Path,
) -> int:
    settings = load_settings(demo_dir / "settings.toml")
    if args.command == "snapshot":
        fetched = ctgov.fetch_snapshot(
            settings, demo_dir / "snapshot", opener=opener, sleep=sleep, clock=clock, now=now
        )
        counts = ", ".join(f"{story} {count}" for story, count in fetched.studies.items())
        print(f"demo snapshot: wrote {fetched.folder} ({counts})")
        print(f"demo snapshot: the data's processing time is {fetched.data_timestamp}")
    elif args.command == "select":
        state = splitter_score.lock_state(demo_dir, splitter_file)
        if state == "differs":
            print("demo select: rule 4 NOT applied, the lock does not match", file=sys.stderr)
        locked = state == "matches"
        written = selection.write(settings, demo_dir, locked=locked)
        counts = ", ".join(
            f"{story} {count.passed} of {count.fetched}" for story, count in written.items()
        )
        applied = "1-4" if locked else "1-3"
        print(f"demo select: wrote {demo_dir / 'selection'} (passed rules {applied}: {counts})")
    else:
        story_id = settings.story(args.id).id  # refuses an id that is not a story
        if args.command == "story-number":
            text = stories.read_story(stories.txt_path(demo_dir, story_id), story_id).text
            for index, sentence in enumerate(stories.number(story_id, text, splitter_loader())):
                print(f"{index}. {sentence}")
        else:
            path, sentences = stories.freeze(demo_dir, story_id, splitter_loader())
            print(f"demo story-freeze: wrote {path} ({sentences} sentences)")
    return EXIT_OK


def _splitting(
    args: argparse.Namespace,
    demo_dir: Path,
    trial_reader: known_answer.TrialReader,
    root: Path,
    splitter_file: Path,
) -> int:
    settings = load_settings(demo_dir / "settings.toml")
    name = f"demo {args.command}"
    if args.command == "splitter-known-answer":
        target = known_answer.path(demo_dir)
        if args.check:
            same = target.is_file() and target.read_bytes() == known_answer.build_from_disk(
                demo_dir, trial_reader
            )
            if not same:
                print(f"{name} FAILED: {target} differs from a fresh extract", file=sys.stderr)
                return EXIT_REFUSED
            print(f"{name}: ok: {target} equals a fresh extract")
        else:
            counts, size = known_answer.write(demo_dir, trial_reader)
            print(
                f"{name}: wrote {target}, {size:,} bytes: {counts['kept']} studies kept, "
                f"{counts['dropped']} dropped of {counts['in_nih_file']} in NIH's file"
            )
            if size > 1024 * 1024:
                print(f"{name}: over 1,024 KB: the large-file hook will refuse it", file=sys.stderr)
    elif args.command == "splitter-draw":
        dev, test = splitter_score.write_draw(demo_dir, settings)
        print(f"{name}: wrote {splitter_score.draw_path(demo_dir)}: {dev} dev, {test} test")
    elif args.command == "splitter-score":
        write = splitter_score.write_dev
        if args.half == splitter_score.TEST:
            write = splitter_score.write_test
        record = json.loads(write(demo_dir, settings, splitter_file))
        agreement = record["agreement"]
        print(
            f"{name}: {args.half} half: {agreement['count']} of {agreement['of']} paragraphs agree "
            f"({agreement['share']:.4f}, 95% {agreement['wilson_low']:.4f}-"
            f"{agreement['wilson_high']:.4f}), {len(record['disagreements'])} disagreements"
        )
    elif args.command == "splitter-lock":
        path = splitter_score.write_lock(demo_dir, root, splitter_file)
        print(f"{name}: wrote {path}")
        print(f"{name}: now run `demo select`, and commit the selection with the lock")
    elif args.command == "sample":
        counts = sample.write_sample(demo_dir, settings)
        listed = ", ".join(f"{story} {count}" for story, count in counts.items())
        print(f"{name}: wrote {demo_dir / 'sample'} ({listed})")
    elif args.command == "split":
        written = sample.write_split(demo_dir, settings, splitter_file)
        print(f"{name}: wrote {written} trials under {demo_dir / 'split'}")
    else:
        print(f"{name}: wrote {sample.write_summary(demo_dir, settings, splitter_file)}")
    return EXIT_OK
