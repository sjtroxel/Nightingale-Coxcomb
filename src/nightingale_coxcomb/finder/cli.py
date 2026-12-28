"""``python -m nightingale_coxcomb.finder <command>``.

| Command | What it does |
|---|---|
| ``snapshot`` | Fetch every trial the finder can list into ``demo/finder/snapshot/<today>/`` (network) |
| ``expected`` | Write what the rules say of every study we hold: ``demo/finder/expected.json`` |
| ``trials`` | Cut every listed trial's rules into its page's lines: ``demo/finder/trials/`` |
| ``check`` | What can be recomputed from committed files (inside ``make demo-check``) |
| ``live`` | Run every search now and compare (network; ``make finder-live``) |

Run from the repository root. Exit codes: 0 done; 1 refused or a check failed; 2 a usage error.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

from nightingale_coxcomb.demo import DEMO_DIR, DemoError
from nightingale_coxcomb.finder import FINDER_DIR, expected, live, snapshot, trials
from nightingale_coxcomb.finder.cancers import load_cancers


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
    return 0


def _live() -> int:
    for line in live.report(load_cancers(), snapshot.load(snapshot.latest())):
        print(line)
    return 0


COMMANDS = {
    "snapshot": _snapshot,
    "expected": _expected,
    "trials": _trials,
    "check": _check,
    "live": _live,
}


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m nightingale_coxcomb.finder", description="The trial finder's build steps."
    )
    parser.add_argument("command", choices=sorted(COMMANDS))
    asked = parser.parse_args(argv)
    try:
        return COMMANDS[asked.command]()
    except DemoError as error:
        print(f"finder {asked.command}: {error}", file=sys.stderr)
        return 1
