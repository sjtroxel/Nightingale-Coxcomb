"""The runner's command line: ``uv run python -m nightingale_coxcomb.run <command>``.

| Command | Paid | What it does |
|---|---|---|
| ``measure-ollama`` | no | Step 6's measurements, to a file |
| ``pick-pair`` | no | Draws the skeleton's pair (seeded), writes it to the settings (step 8 runs it) |
| ``local --run ID [--pairs N]`` | no | The local backend over the skeleton's pair, or N seeded pairs |
| ``models-check`` | no (needs the key) | ``models.retrieve`` for the three Claude IDs, to evidence |
| ``standard --run ID`` | yes | Haiku 5.5, standard API |
| ``batch-submit --run ID`` | yes | Haiku 5.5 by Batch: submit |
| ``batch-collect --run ID`` | no (needs the key) | Collect the Batch, and append its charge |
| ``official ...`` | - | Always refused in this phase, with the reason (``gate.py``) |

**The paid commands are run by him in his own terminal, never through Claude Code**, so the key never passes
through the conversation (scope decision 2). The key is typed into ``getpass``, held in memory for the one
command, and never printed, logged or written to any file.

**The order in a paid command** (IMPLEMENTATION doc §9): the key-variable refusal; the settings and the
prices (a stale price file is refused); the calls built and ``check_calls`` (a test patient is refused here,
before any prompt, client or backend); ``getpass``; the free token counts; the ledger read and the checks
(with the fresh-reading prompt if due); the printout and the typed ``yes``; the backend; the charge.

**The charge is never lost or doubled.** ``standard`` appends it in a ``finally``, so a Ctrl-C or a
stopping error still records what the replies this command saved cost, then re-raises. ``batch-collect``
charges every collected Batch of the run that the ledger does not yet name, once, from every succeeded
reply of that Batch.

**Exit codes**, as ``ledger.py``'s: 0 done; 1 a check refused, or the run cannot be resumed; 2 the command
could not run, or the run stopped and **can** be run again to resume; 130 Ctrl-C. Three kinds of stop are
kept apart, and none prints a traceback (``exit_code_for``): ``RunStopped`` says "run it again to resume";
``NotAnAnswer`` and ``RunSetupChanged`` say "this run cannot be resumed: start a new run ID"; a refused
check says what was refused and that nothing was sent.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import sys
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date
from getpass import getpass as _hidden_input
from pathlib import Path

from nightingale_coxcomb import ledger
from nightingale_coxcomb.instrument import request_builder as rb
from nightingale_coxcomb.instrument.request_body import anthropic_body
from nightingale_coxcomb.instrument.sentences import NumberedNote, load_splitter, number_trec_note
from nightingale_coxcomb.run import backends, gate, spend, store, truncation
from nightingale_coxcomb.run import prices as pricing
from nightingale_coxcomb.run.records import (
    SETTINGS,
    Backend,
    CollectedRecord,
    GitState,
    NotAnAnswer,
    ReplyRecord,
    Settings,
    git_state,
    load,
    load_settings,
    manifest_inputs,
)

EXIT_OK = 0
EXIT_FAILED = 1
EXIT_ERROR = 2
EXIT_INTERRUPTED = 130

MEASUREMENT_OUT = Path("scratch/ollama-measure.json")
MODELS_CHECK_OUT = Path("docs/phases/evidence/phase-1/models-check.json")
# The three Claude arms (docs/phases/phase-2-test-set-and-local-model.md, the Models API check).
CLAUDE_MODEL_IDS = ("claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5")
PAIR_SEED = 20261207  # the skeleton's draw (IMPLEMENTATION doc §9, `pick-pair`)


class SetupError(Exception):
    """The command cannot run as asked: a bad run ID, no pair in the settings, an unreadable settings file."""


# --- the calls ---------------------------------------------------------------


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


Pair = tuple[str, str]  # (patient ID, NCT ID)


def trec_pair_index() -> list[Pair]:
    """Every TREC 2021 pair, sorted by patient then trial: the list the seeded draw picks from (15,437)."""
    return [(pair.patient_id, pair.nct_id) for pair in rb.load_trec_pairs()]


def draw_pairs(index: Sequence[Pair], count: int, seed: int = PAIR_SEED) -> list[Pair]:
    """``count`` distinct positions of the sorted ``index``, drawn with ``random.Random(seed)``.

    Written out rather than ``random.sample``, so the draw is the same on every Python, and the first draw
    is the same pair whatever ``count`` is: the skeleton's pair is the first of any larger draw.
    """
    if count < 1:
        raise SetupError(f"--pairs must be at least 1, not {count}")
    if count > len(index):
        raise SetupError(f"--pairs {count} asks for more than the {len(index)} pairs there are")
    ordered = sorted(index)
    rng = random.Random(seed)
    chosen: list[int] = []
    while len(chosen) < count:
        position = rng.randrange(len(ordered))
        if position not in chosen:
            chosen.append(position)
    return [ordered[position] for position in chosen]


def build_calls_for(pairs: Sequence[Pair]) -> list[rb.MatchingCall]:
    """Both kinds, inclusion then exclusion, for each pair; refuses a pair that is not a TREC 2021 pair."""
    prompt = rb.load_prompt()
    trec_ids = rb.load_trec_patient_ids()
    splitter = load_splitter()
    by_key = {(pair.patient_id, pair.nct_id): pair for pair in rb.load_trec_pairs()}
    notes: dict[str, NumberedNote] = {}
    calls: list[rb.MatchingCall] = []
    for key in pairs:
        pair = by_key.get(key)
        if pair is None:
            raise rb.Refused(f"{key} is not one of the TREC 2021 pairs; nothing was built")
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


# --- the runner --------------------------------------------------------------


@dataclass(frozen=True)
class _Plan:
    """What a paid command holds once the typed ``yes`` is in: nothing has been sent yet."""

    ctx: backends.Context
    calls: list[rb.MatchingCall]
    client: backends.Client
    prices: pricing.PriceFile
    directory: Path


@dataclass
class Runner:
    """Everything a command touches that a test replaces: the terminal, the clock, the client, the ledger
    and the folders. ``Runner()`` is the real thing; a test builds one with fakes and temporary paths.
    """

    environ: Mapping[str, str] = field(default_factory=lambda: os.environ)
    getpass: Callable[[str], str] = _hidden_input
    ask: Callable[[str], str] = input
    say: Callable[[str], None] = print
    today: Callable[[], date] = date.today
    make_client: Callable[[str], backends.Client] = backends.make_client
    http: backends.Http = backends.urllib_http
    settings_path: Path = SETTINGS
    prices_path: Path = pricing.PRICES
    ledger_path: Path = ledger.LEDGER
    runs_base: Path = store.DEV_RUNS
    models_check_out: Path = MODELS_CHECK_OUT
    pair_index: Callable[[], list[Pair]] = trec_pair_index
    build_calls: Callable[[Sequence[Pair]], list[rb.MatchingCall]] = build_calls_for
    trec_ids: Callable[[], frozenset[str]] = rb.load_trec_patient_ids
    git: Callable[[], GitState] = git_state
    inputs: Callable[[], Mapping[str, str]] = manifest_inputs

    # --- shared pieces ---

    def _settings(self) -> Settings:
        try:
            return load_settings(self.settings_path)
        except (OSError, ValueError) as error:  # pydantic's ValidationError is a ValueError
            raise SetupError(f"cannot read the settings {self.settings_path}: {error}") from error

    def _directory(self, run_id: str) -> Path:
        """The run's folder, validated and **not created**: a refused command writes nothing."""
        if not store.RUN_ID.fullmatch(run_id):
            raise SetupError(f"run ID {run_id!r} must match [a-z0-9][a-z0-9-]{{0,63}}")
        return self.runs_base / run_id

    def _context(self, directory: Path, settings: Settings) -> backends.Context:
        return backends.Context(
            directory=directory,
            settings=settings,
            trec_ids=self.trec_ids(),
            git=self.git(),
            inputs=self.inputs(),
            say=self.say,
        )

    def _skeleton_calls(self, settings: Settings) -> list[rb.MatchingCall]:
        pair = settings.skeleton
        if pair is None:
            raise SetupError(
                f"{self.settings_path} has no [skeleton] pair yet: `pick-pair` writes it (step 8)"
            )
        return self.build_calls([(pair.patient_id, pair.nct_id)])

    def _client(self) -> backends.Client:
        """Ask for the key, hidden, and make the client. The key lives in this frame only."""
        typed = self.getpass("Anthropic API key (typed hidden, used for this command only): ")
        if not typed.strip():
            raise spend.SpendRefused("no key was typed. Nothing was sent")
        return self.make_client(typed.strip())

    # --- the free commands ---

    def pick_pair(self) -> int:
        settings = self._settings()
        if settings.skeleton is not None:
            raise SetupError(
                f"{self.settings_path} already holds the skeleton's pair "
                f"({settings.skeleton.patient_id}, {settings.skeleton.nct_id}): it is never redrawn"
            )
        patient_id, nct_id = draw_pairs(self.pair_index(), 1, PAIR_SEED)[0]
        text = self.settings_path.read_text(encoding="utf-8")
        block = (
            f"\n# Drawn by `pick-pair` on {self.today().isoformat()}: the first draw of "
            f"random.Random({PAIR_SEED}) over the TREC 2021 pairs sorted by patient, then trial.\n"
            "[skeleton]\n"
            f"patient_id = {json.dumps(patient_id)}\n"
            f"nct_id = {json.dumps(nct_id)}\n"
            f"seed = {PAIR_SEED}\n"
        )
        separator = "" if text.endswith("\n") else "\n"
        self.settings_path.write_text(text + separator + block, encoding="utf-8")
        load_settings(self.settings_path)  # the file must still read: a bad write fails loudly here
        self.say(f"pick-pair: wrote [skeleton] to {self.settings_path}: {patient_id}, {nct_id}")
        return EXIT_OK

    def local(self, run_id: str, pairs: int | None) -> int:
        settings = self._settings()
        directory = self._directory(run_id)
        ctx = self._context(directory, settings)
        calls = (
            self._skeleton_calls(settings)
            if pairs is None
            else self.build_calls(draw_pairs(self.pair_index(), pairs, PAIR_SEED))
        )
        backends.check_calls(calls, ctx)
        directory.mkdir(parents=True, exist_ok=True)
        summary = backends.run_ollama(self.http, calls, ctx)
        self.say(
            f"local {run_id}: sent {summary.sent}, skipped {summary.skipped} (already saved), "
            f"no reply {summary.no_reply}"
        )
        return EXIT_OK

    def models_check(self) -> int:
        spend.refuse_key_in_environment(self.environ)
        client = self._client()
        found = backends.retrieve_models(client, CLAUDE_MODEL_IDS)
        record = {"checked_on": self.today().isoformat(), "models": found}
        text = json.dumps(record, indent=2, sort_keys=True) + "\n"
        self.models_check_out.parent.mkdir(parents=True, exist_ok=True)
        store.write_once(self.models_check_out, text.encode("utf-8"))
        for info in found:
            self.say(
                f"  {info['id']}: {info.get('display_name')}, {info.get('lifecycle')}, "
                f"max_input_tokens {info.get('max_input_tokens')}, max_tokens {info.get('max_tokens')}"
            )
        self.say(
            f"models-check: {len(found)} models read; the result is in {self.models_check_out}"
        )
        return EXIT_OK

    # --- the paid commands ---

    def _plan(self, run_id: str, mode: pricing.Mode) -> _Plan | None:
        """Everything up to and including the typed ``yes``; None if every request already has a reply."""
        spend.refuse_key_in_environment(self.environ)
        settings = self._settings()
        prices = pricing.load_prices(self.prices_path, today=self.today())
        directory = self._directory(run_id)
        ctx = self._context(directory, settings)
        calls = self._skeleton_calls(settings)
        # A test patient stops here: no prompt, client or backend yet.
        backends.check_calls(calls, ctx)
        backend: Backend = "anthropic-batch" if mode == "batch" else "anthropic-standard"
        # A run that cannot be resumed is refused here, not after the key, the counts and the yes.
        backends.precheck_resume(ctx, backend, calls)
        # So is a ledger the charge could not be added to afterwards (a row dated after today).
        spend.refuse_rows_after_today(ledger.read_rows(self.ledger_path), self.today())
        done = store.saved_replies(directory) if directory.is_dir() else set()
        pending = [call for call in calls if call.request_id not in done]
        if not pending:
            self.say(
                f"nothing to send: every request of run {run_id} already has a reply. Nothing spent"
            )
            return None
        if mode == "batch" and (open_ones := backends.open_batches(directory)):
            raise backends.OpenBatch(
                f"batch {open_ones[0]} was submitted and has not been collected: run batch-collect first"
            )
        client = self._client()
        s = settings.anthropic
        counted = [
            spend.Counted(
                call.request_id,
                backends.count_input_tokens(
                    client,
                    anthropic_body(call, model=s.model, effort=s.effort, max_tokens=s.max_tokens),
                ),
                s.max_tokens,
            )
            for call in pending
        ]
        command = "batch-submit" if mode == "batch" else "standard"
        spend.authorize(
            counted=counted,
            model=s.model,
            mode=mode,
            prices=prices,
            ledger_path=self.ledger_path,
            today=self.today(),
            ask=self.ask,
            say=self.say,
            label=f"{command} run {run_id}",
        )
        return _Plan(ctx, calls, client, prices, directory)

    def _charge_new_replies(self, plan: _Plan, run_id: str, before: set[str]) -> None:
        """Charge the replies this command saved (those not in ``before``), once, on line 1."""
        new = sorted(store.saved_replies(plan.directory) - before)
        records = [store.read_reply(plan.directory, request_id) for request_id in new]
        row = spend.record_charge(
            ledger_path=self.ledger_path,
            today=self.today(),
            records=records,
            prices=plan.prices,
            run_id=run_id,
        )
        if row is not None:
            self.say(f"ledger: charged ${row.amount} to line 1 for run {run_id}")

    def standard(self, run_id: str) -> int:
        plan = self._plan(run_id, "standard")
        if plan is None:
            return EXIT_OK
        plan.directory.mkdir(parents=True, exist_ok=True)
        before = store.saved_replies(plan.directory)
        try:
            summary = backends.run_anthropic_standard(plan.client, plan.calls, plan.ctx)
        finally:
            # Recorded whatever stopped the run, Ctrl-C included: a reply that was saved was billed.
            self._charge_new_replies(plan, run_id, before)
        self.say(
            f"standard {run_id}: sent {summary.sent}, skipped {summary.skipped}, "
            f"no reply {summary.no_reply}"
        )
        return EXIT_OK

    def batch_submit(self, run_id: str) -> int:
        plan = self._plan(run_id, "batch")
        if plan is None:
            return EXIT_OK
        plan.directory.mkdir(parents=True, exist_ok=True)
        record = backends.batch_submit(plan.client, plan.calls, plan.ctx)
        if record is not None:
            self.say(
                f"batch-submit {run_id}: {record.batch_id}; "
                f"collect it with `batch-collect --run {run_id}`"
            )
        return EXIT_OK

    def _charge_collected_batches(
        self, directory: Path, run_id: str, prices: pricing.PriceFile
    ) -> None:
        """Charge every collected Batch of this run that the ledger does not yet name, once each, from
        every one of its succeeded replies (the ones an interrupted collect wrote included).

        Looking at every collected Batch, not only the one this command collected, also catches a Batch
        whose collect finished writing and then died before the charge was appended. The first unreadable
        usage is raised after every Batch has been charged.
        """
        problems: list[spend.UnreadableUsage] = []
        for path in sorted(directory.glob("batch-*.collected.json")):
            collected = load(CollectedRecord, path.read_bytes())
            records: list[ReplyRecord] = [
                store.read_reply(directory, request_id) for request_id in collected.succeeded
            ]
            try:
                row = spend.record_charge(
                    ledger_path=self.ledger_path,
                    today=self.today(),
                    records=records,
                    prices=prices,
                    run_id=run_id,
                    batch_id=collected.batch_id,
                )
            except spend.UnreadableUsage as error:
                problems.append(error)
                continue
            if row is not None:
                self.say(f"ledger: charged ${row.amount} to line 1 for batch {collected.batch_id}")
        if problems:
            raise problems[0]

    def batch_collect(self, run_id: str) -> int:
        spend.refuse_key_in_environment(self.environ)
        settings = self._settings()
        prices = pricing.load_prices(self.prices_path, today=self.today())
        directory = self._directory(run_id)
        ctx = self._context(directory, settings)
        calls = self._skeleton_calls(settings)
        backends.check_calls(calls, ctx)
        if not directory.is_dir():
            self.say(f"no run folder for {run_id}: nothing to collect")
            return EXIT_OK
        spend.refuse_rows_after_today(ledger.read_rows(self.ledger_path), self.today())
        client = self._client()
        try:
            backends.batch_collect(client, calls, ctx)
        finally:
            self._charge_collected_batches(directory, run_id, prices)
        return EXIT_OK

    def official(self) -> int:
        gate.check_official()
        return EXIT_OK  # not reached in Phase 1: the gate always raises


# --- the command that existed before step 7 ------------------------------------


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


# --- what each kind of stop says -----------------------------------------------


def _also(error: BaseException) -> str:
    """The error this one replaced inside a ``finally`` (a charge that could not be read, after a stop)."""
    context = error.__context__
    return f"\nIt was raised while handling: {type(context).__name__}: {context}" if context else ""


def exit_code_for(error: BaseException, err: Callable[[str], None]) -> int | None:
    """Print what this error means and return its exit code, or None if it is not one of ours (a bug:
    let it traceback). Three kinds of stop are kept apart, and none of them prints a traceback.
    """
    if isinstance(error, KeyboardInterrupt):
        err(
            "INTERRUPTED. Every reply saved so far was kept (a paid command also recorded what they "
            "cost in the ledger; a local run is free). Run the same command again to resume."
        )
        return EXIT_INTERRUPTED
    if isinstance(error, spend.ChargeNotRecorded):  # before every "nothing was sent": something was
        err(f"A PERSON MUST LOOK: THE CHARGE IS NOT IN THE LEDGER. {error}{_also(error)}")
        return EXIT_FAILED
    if isinstance(error, backends.RunStopped):
        err(
            f"STOPPED, and it can be resumed: {error}\n"
            "Run it again to resume: nothing saved is sent twice."
        )
        return EXIT_ERROR
    if isinstance(
        error, NotAnAnswer | store.RunSetupChanged | store.RequestChanged | backends.OllamaChanged
    ):
        err(f"THIS RUN CANNOT BE RESUMED: {error}\nStart a new run ID.")
        return EXIT_FAILED
    if isinstance(error, backends.RequestRejected):
        err(
            f"REFUSED BY THE API: {error}\nNo reply was recorded for the refused request. Replies "
            "saved before it were kept (and charged, by a paid command; a local run is free)."
        )
        return EXIT_FAILED
    if isinstance(
        error,
        rb.Refused
        | spend.SpendRefused
        | gate.GateClosed
        | pricing.PriceError
        | backends.CountFailed
        | backends.OpenBatch
        | backends.ModelsCheckFailed
        | store.AlreadyWritten
        | ledger.LedgerError
        | SetupError,
    ):
        err(f"REFUSED: {error}\nNothing was sent.{_also(error)}")
        return EXIT_FAILED
    if isinstance(error, spend.UnreadableUsage | backends.BatchError):
        err(f"A PERSON MUST LOOK: {error}{_also(error)}")
        return EXIT_FAILED
    return None


def _err(line: str) -> None:
    print(line, file=sys.stderr)


def main(argv: Sequence[str] | None = None, runner: Runner | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m nightingale_coxcomb.run",
        description="The runner. The paid commands are run in his own terminal, never through Claude Code.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    measure = commands.add_parser(
        "measure-ollama",
        help="Measure how the local Ollama treats an over-long prompt and a repeated one (free)",
    )
    measure.add_argument("--out", type=Path, default=MEASUREMENT_OUT, help="where the numbers go")
    commands.add_parser("pick-pair", help="Draw the skeleton's pair into the settings (free)")
    local = commands.add_parser("local", help="The local backend over the skeleton's pair (free)")
    local.add_argument(
        "--run", required=True, help="the run ID: a folder under benchmark/runs/dev/"
    )
    local.add_argument("--pairs", type=int, default=None, help="N seeded pairs (the resume test)")
    commands.add_parser(
        "models-check", help="models.retrieve for the three Claude IDs (needs the key)"
    )
    for name, text in (
        ("standard", "Haiku 5.5 through the standard API (PAID)"),
        ("batch-submit", "Haiku 5.5 by Batch: submit (PAID)"),
        ("batch-collect", "Collect the Batch and record its charge (needs the key)"),
    ):
        commands.add_parser(name, help=text).add_argument("--run", required=True, help="the run ID")
    commands.add_parser("official", help="Always refused in this phase, with the reason")
    args, extra = parser.parse_known_args(argv)
    try:
        if args.command == "official":  # refused first: nothing is read, asked for or built
            return (runner or Runner()).official()
        if extra:
            parser.error(f"unrecognized arguments: {' '.join(extra)}")
        if args.command == "measure-ollama":
            return measure_ollama_command(args.out)
        runner = runner or Runner()
        if args.command == "pick-pair":
            return runner.pick_pair()
        if args.command == "local":
            return runner.local(args.run, args.pairs)
        if args.command == "models-check":
            return runner.models_check()
        if args.command == "standard":
            return runner.standard(args.run)
        if args.command == "batch-submit":
            return runner.batch_submit(args.run)
        if args.command == "batch-collect":
            return runner.batch_collect(args.run)
        parser.error(f"unknown command {args.command!r}")
    except (Exception, KeyboardInterrupt) as error:
        code = exit_code_for(error, _err)
        if code is None:
            raise
        return code


if __name__ == "__main__":
    sys.exit(main())
