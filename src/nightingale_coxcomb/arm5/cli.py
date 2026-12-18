"""``python -m nightingale_coxcomb.arm5 <command>``. Nothing here sends anything anywhere.

| Command | Writes | What it does |
|---|---|---|
| ``draws`` | nothing | Counts per pool and label, and the first 5 IDs of each ordering |
| ``draws --write`` | 3 files, once | The held-out slice and the two orderings (``benchmark/arm5/``) |
| ``draws --check`` | nothing | The committed three against a rebuild (needs TREC; not in CI) |
| ``addendum --stage 1\\|2\\|3 [--write] [...]`` | one stage, once | Render a stage; 2 and 3 take inputs |
| ``lock-arm5 --stage n [--write]`` | the lock, once | A stage's hashes |
| ``lock-arm5-check`` | nothing | Every existing stage lock against the tree (``make check``) |
| ``timing --runs ID ... [--pool ID ...] [--write]`` | 2 files, once | Timing, the parallel rule |
| ``build-training --training ID ... --validation ID ... --out DIR`` | 3 files, once | The JSONL |
| ``size --measurements PATH`` | nothing | The size rule (§11), every term |

No command prints a note, a criterion or a reply's text.
"""

from __future__ import annotations

import argparse
import hashlib
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from pathlib import Path

from pydantic import ValidationError

from nightingale_coxcomb import fetch, ledger
from nightingale_coxcomb.arm5 import (
    addendum,
    build_training,
    draws,
    lock_arm5,
    size,
    timing,
)
from nightingale_coxcomb.instrument import request_builder as rb
from nightingale_coxcomb.run import backends, eval_settings, lock, store
from nightingale_coxcomb.run.cli import build_calls_for
from nightingale_coxcomb.testset import tokens

EXIT_OK = 0
EXIT_FAILED = 1


class Arm5Error(Exception):
    """A command cannot run as asked. Nothing was written."""


def _counter() -> tuple[Callable[[str], int], str]:
    counter, info = tokens.load_counter()
    return counter.count_text, info.sha256


@dataclass
class Env:
    """Everything a command reads or writes that a test replaces. ``Env()`` is the real thing."""

    say: Callable[[str], None] = print
    today: Callable[[], date] = date.today
    root: Path = Path()
    runs_base: Path = store.DEV_RUNS
    ledger_path: Path = ledger.LEDGER
    trec_ids: Callable[[], frozenset[str]] = rb.load_trec_patient_ids
    labeled_calls: Callable[[], list[draws.LabeledCall]] = draws.load_labeled_calls
    builder: build_training.Builder = build_calls_for
    counter: Callable[[], tuple[Callable[[str], int], str]] = field(default=_counter)
    http: backends.Http = (
        backends.urllib_http
    )  # stage 3 reads the laptop's Ollama (free; no model call)

    def directory(self, run_id: str) -> Path:
        if not store.RUN_ID.fullmatch(run_id):
            raise Arm5Error(f"run ID {run_id!r} must match [a-z0-9][a-z0-9-]{{0,63}}")
        return self.runs_base / run_id

    # --- draws ---

    def draws(self, write: bool, check: bool) -> int:
        built = draws.build(
            self.trec_ids(),
            self.labeled_calls(),
            draws.held_out_seed(self.root / "benchmark/settings/eval-v1.toml"),
        )
        if check:
            problems = draws.check(self.root, built)
            for problem in problems:
                self.say(f"draws: {problem}")
            if not problems:
                self.say(f"draws: the three files in {draws.FOLDER} equal the rebuild")
            return EXIT_FAILED if problems else EXIT_OK
        self.say(f"held-out slice: {len(built.held_out)} patients, seed {built.seed}")
        for pool, counts in built.counts.items():
            total = sum(counts.values())
            by_label = ", ".join(f"{draws.LABEL_NAMES[n]} {counts[n]}" for n in draws.LABELS)
            self.say(f"{pool}: {total} calls ({by_label})")
        for pool, ids in (("training", built.training), ("validation", built.validation)):
            self.say(f"{pool} ordering, first 5:")
            for request_id in ids[:5]:
                self.say(f"  {request_id}")
        _, cut = draws.training_file(built.training)
        size_kb = len(draws.order_bytes(built.training)) / 1024
        self.say(
            f"training ordering: {len(built.training)} lines, {size_kb:.1f} KB"
            + (f"; over the limit, so the first {draws.ORDER_CUT_LINES} are written" if cut else "")
        )
        self.say(
            f"validation ordering: {len(built.validation)} lines, "
            f"{len(draws.order_bytes(built.validation)) / 1024:.1f} KB"
        )
        if write:
            rendered = draws.write(self.root, built, self.today().isoformat())
            for path, data in rendered.items():
                self.say(f"wrote {path} ({len(data)} bytes)")
        return EXIT_OK

    # --- the addendum and its locks ---

    def _stage3(self, adapter: Path | None) -> addendum.Stage3:
        """Stage 3 from the files Part 2 wrote and the laptop's Ollama. Every refusal is named; nothing is
        written. The export check is read first, so a failed one never reaches Ollama."""
        if adapter is None:
            raise Arm5Error(
                "stage 3 is rendered from --adapter PATH (the chosen epoch's adapter file)"
            )
        export = addendum.load_export_check(self.root / addendum.EXPORT_RECORD)
        if export.verdict != "passed":
            raise Arm5Error(
                f"{addendum.EXPORT_RECORD}'s verdict is {export.verdict!r}, not 'passed': "
                f"{'; '.join(export.failed_conditions) or 'no reason given'}"
            )
        epoch = addendum.chosen_epoch(
            self.root / addendum.TRAINING_EVIDENCE / "losses.json",
            self.root / addendum.TRAINING_EVIDENCE / "MERGE-RECORD.json",
        )
        if (why := addendum.freeze_difference(self.root)) is not None:
            raise Arm5Error(why)
        rentals = addendum.load_rentals(self.root / addendum.RENTALS)
        try:
            adapter_sha256 = hashlib.sha256(adapter.read_bytes()).hexdigest()
        except OSError as error:
            raise Arm5Error(f"cannot read the adapter {adapter}: {error}") from error
        host = eval_settings.load_eval_settings(self.root / eval_settings.EVAL_SETTINGS).local.host
        try:
            identity = backends.read_identity(self.http, host, addendum.FINE_MODEL)
        except backends.RunStopped as error:
            raise Arm5Error(
                f"the Ollama at {host} does not list {addendum.FINE_MODEL} (create it from "
                f"benchmark/arm5/Modelfile.fine first): {error}"
            ) from error
        return addendum.template_stage3(
            export, identity.model_digest, adapter_sha256, epoch, rentals
        )

    def addendum(
        self, stage: int, write: bool, measurements: Path | None, adapter: Path | None = None
    ) -> int:
        stage_model: addendum.Stage1 | addendum.Stage2 | addendum.Stage3
        if stage == 3:
            stage_model = self._stage3(adapter)
        elif stage == 1:
            stage_model = addendum.template_stage1(self.root)
        elif stage == 2:
            if measurements is None:
                raise Arm5Error("stage 2 is rendered from --measurements PATH")
            spent = size.gpu_spent(ledger.read_rows(self.ledger_path))
            stage_model = addendum.template_stage2(addendum.load_measurements(measurements), spent)
        else:
            raise Arm5Error(f"the addendum has stages 1, 2 and 3, not {stage}")
        text = addendum.render(stage_model)
        self.say(text.rstrip("\n"))
        if write:
            self.say(f"wrote {addendum.write(self.root, stage_model)}")
        return EXIT_OK

    def lock(self, stage: int, write: bool) -> int:
        if write:
            path, recorded = lock_arm5.write(self.root, stage)
            self.say(f"wrote {path}: {len(recorded.files) + 1} files hashed")
        else:
            recorded = lock_arm5.compute(self.root, stage)
            self.say(f"addendum-{stage}.toml {recorded.addendum_sha256}")
            for name, digest in recorded.files.items():
                self.say(f"{name} {digest}")
            self.say(f"lock.json {recorded.lock_sha256}")
            self.say(f"previous {recorded.previous_sha256}")
            self.say("nothing was written (--write writes the lock once)")
        return EXIT_OK

    def lock_check(self) -> int:
        problems, checked = lock_arm5.check(self.root)
        for problem in problems:
            self.say(f"lock-arm5-check: {problem}")
        if problems:
            return EXIT_FAILED
        if not checked:
            self.say("lock-arm5-check: no arm-5 lock yet; nothing to check")
        else:
            self.say(f"lock-arm5-check: {', '.join(checked)} match the tree")
        return EXIT_OK

    # --- the runs ---

    def timing(self, run_ids: Sequence[str], pool_ids: Sequence[str], write: bool) -> int:
        count, _ = self.counter()
        runs = [timing.read_run(self.directory(r), r, count) for r in run_ids]
        pool = [timing.read_run(self.directory(r), r, count) for r in pool_ids]
        data = timing.document(runs, pool)
        self.say(timing.markdown(data).rstrip("\n"))
        for run in data["runs"]:
            for difference in run["prompt_count_differences"]:
                self.say(
                    f"  {run['run_id']} {difference['request_id']}: Ollama {difference['ollama']}, "
                    f"counter {difference['counter']}"
                )
        if write:
            for path in timing.write(self.root, data):
                self.say(f"wrote {path}")
        return EXIT_OK

    def build_training(
        self,
        training: Sequence[str],
        validation: Sequence[str],
        out: Path,
        teacher_digest: str | None,
    ) -> int:
        build_training.refuse_existing(out)
        stage1 = addendum.load_stage1(self.root)
        stage2_path = self.root / addendum.path_of(2)
        if stage2_path.exists():
            digest = addendum.load_stage2(self.root).teacher.ollama_manifest_digest
            source = "addendum-2"
            if teacher_digest is not None and teacher_digest != digest:
                raise Arm5Error("--teacher-digest is not the digest addendum-2.toml records")
        elif teacher_digest is not None:
            digest, source = teacher_digest, "--teacher-digest"
        else:
            raise Arm5Error(
                "there is no addendum-2.toml yet: give the teacher's manifest digest with --teacher-digest"
            )
        trec_ids = self.trec_ids()
        held = draws.load_held_out(self.root / draws.HELD_OUT)
        if list(held.patients) != draws.held_out(trec_ids, held.seed):
            raise Arm5Error(f"{draws.HELD_OUT} is not the draw its seed makes")
        count, tokenizer_sha256 = self.counter()
        built = build_training.build(
            [(r, self.directory(r)) for r in training],
            [(r, self.directory(r)) for r in validation],
            trec_ids=trec_ids,
            held_out=frozenset(held.patients),
            teacher=build_training.Teacher(stage1.teacher.model, digest, source),
            builder=self.builder,
            count=count,
            tokenizer_sha256=tokenizer_sha256,
        )
        build_training.write(out, built)
        for split, counts in built.summary["counts"].items():
            self.say(f"{split}: " + ", ".join(f"{kind} {n}" for kind, n in counts.items()))
        self.say(f"wrote {out}: training.jsonl, validation.jsonl, summary.json")
        return EXIT_OK

    def size(self, measurements: Path) -> int:
        spent: Decimal = size.gpu_spent(ledger.read_rows(self.ledger_path))
        result = size.compute(addendum.load_measurements(measurements).size_inputs(), spent)
        for line in size.lines(result):
            self.say(line)
        return EXIT_OK


def parser() -> argparse.ArgumentParser:
    top = argparse.ArgumentParser(
        prog="python -m nightingale_coxcomb.arm5",
        description="Phase 4's arm-5 tools. Nothing here sends anything.",
    )
    commands = top.add_subparsers(dest="command", required=True)
    draw = commands.add_parser("draws", help="The held-out slice and the orderings")
    mode = draw.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true", help="write the three files, once")
    mode.add_argument("--check", action="store_true", help="compare the files with a rebuild")
    add = commands.add_parser("addendum", help="Render a stage of the addendum")
    add.add_argument("--stage", type=int, required=True, choices=(1, 2, 3))
    add.add_argument(
        "--adapter", type=Path, default=None, help="stage 3: the chosen epoch's adapter file"
    )
    add.add_argument("--write", action="store_true", help="write it, once")
    add.add_argument("--measurements", type=Path, default=None, help="stage 2's measurements JSON")
    lock = commands.add_parser("lock-arm5", help="A stage's lock")
    lock.add_argument("--stage", type=int, required=True, choices=addendum.STAGES)
    lock.add_argument("--write", action="store_true", help="write the lock, once")
    commands.add_parser("lock-arm5-check", help="Every existing stage lock against the tree")
    times = commands.add_parser("timing", help="The timing summary and the parallel rule")
    times.add_argument("--runs", nargs="+", required=True, metavar="ID", help="the timing runs")
    times.add_argument(
        "--pool", nargs="+", default=[], metavar="ID", help="runs added to the chosen count's rate"
    )
    times.add_argument("--write", action="store_true", help="write timing.json and timing.md, once")
    build = commands.add_parser("build-training", help="The training and validation files")
    build.add_argument("--training", nargs="+", required=True, metavar="ID")
    build.add_argument("--validation", nargs="+", required=True, metavar="ID")
    build.add_argument("--out", type=Path, required=True, help="where the files go")
    build.add_argument("--teacher-digest", default=None, help="until addendum-2 records it")
    sized = commands.add_parser("size", help="The size rule, every term")
    sized.add_argument("--measurements", type=Path, required=True)
    return top


def main(argv: Sequence[str] | None = None, env: Env | None = None) -> int:
    args = parser().parse_args(argv)
    env = env or Env()
    try:
        if args.command == "draws":
            return env.draws(args.write, args.check)
        if args.command == "addendum":
            return env.addendum(args.stage, args.write, args.measurements, args.adapter)
        if args.command == "lock-arm5":
            return env.lock(args.stage, args.write)
        if args.command == "lock-arm5-check":
            return env.lock_check()
        if args.command == "timing":
            return env.timing(args.runs, args.pool, args.write)
        if args.command == "build-training":
            return env.build_training(args.training, args.validation, args.out, args.teacher_digest)
        return env.size(args.measurements)
    except (
        Arm5Error,
        addendum.AddendumError,
        build_training.BuildRefused,
        draws.DrawError,
        lock_arm5.LockArm5Error,
        size.SizeError,
        timing.TimingError,
        ledger.LedgerError,
        eval_settings.EvalSettingsError,
        lock.LockError,
        tokens.TokensError,
        fetch.ManifestError,
        fetch.CheckFailed,
        rb.Refused,
        store.AlreadyWritten,
        ValidationError,  # an unreadable record
        OSError,
    ) as error:
        print(f"REFUSED: {error}", file=sys.stderr)
        return EXIT_FAILED
