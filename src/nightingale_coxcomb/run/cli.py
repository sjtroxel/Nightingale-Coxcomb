"""The runner's command line: ``uv run python -m nightingale_coxcomb.run <command>``.

Step 6 adds the first command, ``measure-ollama``: free, local, and the one a person may run in a terminal or
through Claude Code. Step 7 adds the rest (``pick-pair``, ``local``, ``models-check``, ``standard``,
``batch-submit``, ``batch-collect``, ``official``); **the paid commands are run by him in his own terminal,
never through Claude Code**, so the key never passes through the conversation (scope decision 2).

Exit codes, as ``ledger.py``'s: 0 done, 1 a check failed, 2 the command could not run.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from nightingale_coxcomb.instrument import request_builder as rb
from nightingale_coxcomb.instrument.sentences import NumberedNote, load_splitter, number_trec_note
from nightingale_coxcomb.run import backends, truncation
from nightingale_coxcomb.run.records import load_settings

EXIT_OK = 0
EXIT_FAILED = 1
EXIT_ERROR = 2

MEASUREMENT_OUT = Path("scratch/ollama-measure.json")


def all_trec_calls() -> list[rb.MatchingCall]:
    """Every TREC 2021 call, inclusion then exclusion for each pair, in the pairs' sorted order."""
    prompt = rb.load_prompt()
    trec_ids = rb.load_trec_patient_ids()
    splitter = load_splitter()
    notes: dict[str, NumberedNote] = {}
    calls: list[rb.MatchingCall] = []
    for pair in rb.load_trec_pairs():
        if pair.patient_id not in notes:
            notes[pair.patient_id] = number_trec_note(
                pair.patient_id, pair.note, prompt.consent, splitter
            )
        for kind in rb.KINDS:
            calls.append(
                rb.build(
                    patient_id=pair.patient_id,
                    nct_id=pair.nct_id,
                    trial=pair.trial,
                    kind=kind,
                    note=notes[pair.patient_id],
                    prompt=prompt,
                    trec_ids=trec_ids,
                )
            )
    return calls


def measure_ollama_command(out: Path) -> int:
    settings = load_settings()
    try:
        calls = all_trec_calls()
        results = truncation.measure_ollama(backends.urllib_http, settings.ollama, calls)
    except backends.RunStopped as error:
        print(f"measure-ollama COULD NOT RUN: {error}", file=sys.stderr)
        return EXIT_ERROR
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(results, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"measure-ollama: done; every measurement is in {out}")
    return EXIT_OK


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m nightingale_coxcomb.run",
        description="The runner. Step 6 has one command; the rest arrive in step 7.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    measure = commands.add_parser(
        "measure-ollama",
        help="Measure how the local Ollama treats an over-long prompt and a repeated one (free)",
    )
    measure.add_argument("--out", type=Path, default=MEASUREMENT_OUT, help="where the numbers go")
    args = parser.parse_args(argv)
    if args.command == "measure-ollama":
        return measure_ollama_command(args.out)
    parser.error(f"unknown command {args.command!r}")


if __name__ == "__main__":
    sys.exit(main())
