"""``python -m nightingale_coxcomb.demo <command>``.

| Command | What it does |
|---|---|
| ``snapshot`` | Fetch the recruiting studies into ``demo/snapshot/<today>/``, write-once (network) |
| ``select`` | Apply the hard rules to the latest snapshot; write ``demo/selection/<id>.json`` |
| ``story-number <id>`` | Print the story's numbered sentences; write nothing (needs Punkt) |
| ``story-freeze <id>`` | Check the story and write ``story-v1.json`` once (needs Punkt) |
| ``check`` | What can be recomputed from committed files (``make demo-check``) |
| ``story-check`` | Re-number each frozen story with Punkt (``make story-check``, local only) |

Run from the repository root. Exit codes: 0 done; 1 refused or a check failed; 2 a usage error. No command
calls a model, and only ``snapshot`` uses the network.
"""

from __future__ import annotations

import argparse
import datetime
import sys
import time
from collections.abc import Callable, Sequence
from pathlib import Path

from nightingale_coxcomb import fetch
from nightingale_coxcomb.demo import DEMO_DIR, DemoError, check, ctgov, selection, stories
from nightingale_coxcomb.demo.settings import load_settings
from nightingale_coxcomb.instrument.sentences import load_splitter
from nightingale_coxcomb.run.store import AlreadyWritten

EXIT_OK = 0
EXIT_REFUSED = 1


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
    commands.add_parser("check", help="rebuild and compare what is committed")
    commands.add_parser("story-check", help="re-number the frozen stories with Punkt")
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
) -> int:
    args = _parser().parse_args(argv)
    try:
        return _run(args, demo_dir, opener, sleep, clock, now, splitter_loader)
    except (DemoError, AlreadyWritten, fetch.CheckFailed, fetch.ManifestError, OSError) as error:
        print(f"demo {args.command} REFUSED: {error}", file=sys.stderr)
        return EXIT_REFUSED


def _run(
    args: argparse.Namespace,
    demo_dir: Path,
    opener: ctgov.Opener,
    sleep: Callable[[float], None],
    clock: Callable[[], float],
    now: Callable[[], datetime.datetime],
    splitter_loader: Callable[[], stories.Splitter],
) -> int:
    if args.command == "check":
        return _report(check.run(demo_dir), "demo-check")
    if args.command == "story-check":
        return _report(check.run_stories(demo_dir, splitter_loader), "story-check")
    settings = load_settings(demo_dir / "settings.toml")
    if args.command == "snapshot":
        fetched = ctgov.fetch_snapshot(
            settings, demo_dir / "snapshot", opener=opener, sleep=sleep, clock=clock, now=now
        )
        counts = ", ".join(f"{story} {count}" for story, count in fetched.studies.items())
        print(f"demo snapshot: wrote {fetched.folder} ({counts})")
        print(f"demo snapshot: the data's processing time is {fetched.data_timestamp}")
    elif args.command == "select":
        written = selection.write(settings, demo_dir)
        counts = ", ".join(
            f"{story} {count.passed} of {count.fetched}" for story, count in written.items()
        )
        print(f"demo select: wrote {demo_dir / 'selection'} (passed rules 1-3: {counts})")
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
