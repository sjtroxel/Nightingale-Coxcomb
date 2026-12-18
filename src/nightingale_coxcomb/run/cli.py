"""The runner's command line: ``uv run python -m nightingale_coxcomb.run <command>``.

| Command | Paid | What it does |
|---|---|---|
| ``measure-ollama [--settings ... --proof-call ID]`` | no | Step 6's measurements; the proof call (§10.3) |
| ``pick-pair`` | no | Draws the skeleton's pair (seeded), writes it to the settings (step 8 runs it) |
| ``pick-bakeoff`` | no | Draws the bake-off's 21 calls (seeded); writes ``bakeoff.toml`` once |
| ``pick-pilot`` | no | Draws the pilot's 5 calls (seeded); writes ``pilot.toml`` once (Phase 2.5) |
| ``local --run ID [--pairs N]`` | no | The local backend over the skeleton's pair, or N seeded pairs |
| ``local --run ID --settings PATH --calls bakeoff`` | no | The bake-off's calls, with per-run overrides |
| ``local --calls arm5-training [--from K] [--first N] [--parallel P]`` | no | An arm-5 ordering |
| ``bakeoff-summary --runs ID ... [--compare LIB EXPORTED]`` | no | Reads saved bake-off runs; sends nothing |
| ``models-check`` | no (needs the key) | ``models.retrieve`` for the three Claude IDs, to evidence |
| ``count-tokens`` | no (needs the key) | The free count of every test call per Claude model (§11) |
| ``standard --run ID`` | yes | Haiku 5.5, standard API |
| ``batch-submit --run ID`` | yes | Haiku 5.5 by Batch: submit |
| ``batch-collect --run ID`` | no (needs the key) | Collect the Batch, and append its charge |
| ``pilot-submit --arm A --effort E`` | yes | One pilot Batch (run ``pilot-A-E``), in the pilot's order only |
| ``pilot-collect --arm A --effort E`` | no (needs the key) | Collect that Batch, and append its charge |
| ``pilot-summary [--write]`` | no | The three rules over the six runs; ``--write`` saves the JSON once |
| ``pilot-summary --write-settings`` | no | ``eval-v1.toml``, once, from the summary and the export record |
| ``lock [--write]`` | no | Every frozen hash; ``--write`` writes ``lock.json`` once (Phase 2.5 §9) |
| ``lock-check`` | no | The frozen files against ``lock.json``; passes before a lock exists (CI) |
| ``official --arm A --dry-run`` | no | The gate, the 210 test calls built and checked; sends nothing |
| ``official --arm A`` | - | Refused: the official send path is Phase 3's |
| ``reveal-teacher`` / ``reveal-fine`` | no | Phase 4 Part 2's two scorings, each once (free; no key) |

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
import time
import tomllib
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date
from functools import partial
from getpass import getpass as _hidden_input
from pathlib import Path
from typing import Any

from nightingale_coxcomb import assemble, ledger
from nightingale_coxcomb.arm5 import addendum as arm5_addendum
from nightingale_coxcomb.arm5 import draws as arm5_draws
from nightingale_coxcomb.instrument import memorization
from nightingale_coxcomb.instrument import request_builder as rb
from nightingale_coxcomb.instrument.request_body import anthropic_body, ollama_body
from nightingale_coxcomb.instrument.sentences import NumberedNote, load_splitter, number_trec_note
from nightingale_coxcomb.run import (
    backends,
    bakeoff,
    gate,
    lock_scoring,
    pilot,
    probe,
    record_checks,
    spend,
    store,
    truncation,
)
from nightingale_coxcomb.run import count_tokens as counting
from nightingale_coxcomb.run import eval_settings as official_settings
from nightingale_coxcomb.run import lock as locking
from nightingale_coxcomb.run import official as official_runs
from nightingale_coxcomb.run import prices as pricing
from nightingale_coxcomb.run.records import (
    SETTINGS,
    AnthropicSettings,
    Backend,
    BatchPrices,
    BatchRecord,
    CollectedRecord,
    GitState,
    NotAnAnswer,
    OllamaSettings,
    PilotSettings,
    ReplyRecord,
    Settings,
    git_state,
    load,
    load_settings,
    manifest_inputs,
    utc_now,
)

EXIT_OK = 0
EXIT_FAILED = 1
EXIT_ERROR = 2
EXIT_INTERRUPTED = 130

MEASUREMENT_OUT = Path("scratch/ollama-measure.json")
# The three Claude arms (docs/phases/phase-2-test-set-and-local-model.md, the Models API check).
CLAUDE_MODEL_IDS = ("claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5")
PAIR_SEED = 20261207  # the skeleton's draw (IMPLEMENTATION doc §9, `pick-pair`)
BAKEOFF_SETTINGS = Path("benchmark/settings/bakeoff.toml")
# The test set's largest criterion count (IMPLEMENTATION doc §9 and its 2026-12-09 patches): no bake-off call
# has more. A literal, so no run/ module names the test set's folder (tests/test_architecture.py, without
# exception); tests/test_cli_bakeoff.py checks it equals the test set's record, so it cannot go stale.
TEST_SET_LARGEST = 29
# `local --calls`: the bake-off's list, or a committed ordering of Phase 4 (arm5/draws.py).
ORDERINGS = {
    "arm5-training": arm5_draws.ORDER_TRAINING,
    "arm5-validation": arm5_draws.ORDER_VALIDATION,
}
CALL_LISTS = ("bakeoff", *ORDERINGS)
# Phase 4 Part 2 (IMPLEMENTATION doc §5.6 item 6, DoD 3): the teacher's sample is answered only after the
# teacher-beats-base rule has been applied and holds. These two run IDs are the sample's (§4).
SAMPLE_RUNS = ("arm5-teacher-training", "arm5-teacher-validation")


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


def _slice(ids: Sequence[str], first: int | None, start: int | None) -> Sequence[str]:
    """``--from start`` (1-based) then ``--first first``: the IDs a command sends."""
    if start is not None:
        if not 1 <= start <= len(ids):
            raise SetupError(f"--from must be between 1 and {len(ids)}, not {start}")
        ids = ids[start - 1 :]
    if first is not None:
        if not 1 <= first <= len(ids):
            raise SetupError(f"--first must be between 1 and {len(ids)}, not {first}")
        ids = ids[:first]
    return ids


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
class _Target:
    """What a paid command sends and under which settings, when it is not the skeleton's pair: the pilot's
    5 calls at one arm and level. ``settings`` is the pilot file's with ``[anthropic]`` replaced and validated
    again, so ``run.json``'s pin and every reply's provenance carry what was sent."""

    settings: Settings
    calls: list[rb.MatchingCall]
    command: str  # the command's own name, for the printout's label
    collect: str  # the command that collects this run's Batch, named when one is still open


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
    # None: the path ``eval-v1.toml``'s ``[inputs] models_check`` names, so the two cannot disagree.
    models_check_out: Path | None = None
    root: Path = Path()  # the checkout the lock, the gate and the official dry run read
    pair_index: Callable[[], list[Pair]] = trec_pair_index
    build_calls: Callable[[Sequence[Pair]], list[rb.MatchingCall]] = build_calls_for
    all_calls: Callable[[], list[rb.MatchingCall]] = all_trec_calls
    bakeoff_path: Path = BAKEOFF_SETTINGS
    pilot_path: Path = pilot.PILOT_SETTINGS
    pilot_summary_out: Path = pilot.SUMMARY_JSON
    eval_settings_out: Path = official_settings.EVAL_SETTINGS
    export_record: Path = official_settings.EXPORT_RECORD
    local_proof: Path = official_settings.LOCAL_PROOF
    test_set_largest: int = TEST_SET_LARGEST
    trec_ids: Callable[[], frozenset[str]] = rb.load_trec_patient_ids
    git: Callable[[], GitState] = git_state
    inputs: Callable[[], Mapping[str, str]] = manifest_inputs
    # `count-tokens` (Phase 2 step 6, §11): the one command that reads the test set's file, and its output.
    test_set_path: Path = counting.TEST_SET_PATH
    token_counts_out: Path = counting.COUNTS_PATH
    sleep: Callable[[float], None] = time.sleep
    # Phase 3: where the official runs live, read relative to ``root`` (a test points both at tmp_path).
    official_base: Path = official_runs.OFFICIAL_RUNS
    evidence: Path = Path("docs/phases/evidence/phase-3")
    evidence_part2: Path = Path(
        "docs/phases/evidence/phase-4"
    )  # the Part 2 reveals' tables and summaries
    utc: Callable[[], str] = utc_now
    clock: Callable[[], float] = time.monotonic

    # --- shared pieces ---

    def _settings(self, path: Path | None = None) -> Settings:
        path = path or self.settings_path
        try:
            return load_settings(path)
        except (OSError, ValueError) as error:  # pydantic's ValidationError is a ValueError
            raise SetupError(f"cannot read the settings {path}: {error}") from error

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
        calls = self.build_calls([(pair.patient_id, pair.nct_id)])
        return [call for call in calls if pair.kind is None or call.kind == pair.kind]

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

    def pick_bakeoff(self) -> int:
        """Draw the bake-off's 21 calls and write ``benchmark/settings/bakeoff.toml``, once (§9)."""
        if self.bakeoff_path.exists():  # first, before anything is read
            raise SetupError(
                f"{self.bakeoff_path} already exists: the bake-off's calls are drawn once and never "
                "redrawn. Nothing was read and nothing was written"
            )
        settings = self._settings()
        largest = self.test_set_largest
        calls = self.all_calls()
        draw = bakeoff.draw_bakeoff(calls, test_set_largest=largest)
        text = bakeoff.render_toml(draw, settings, self.today())
        try:  # the file must read as settings before it is written: a bad draw fails here, not on disk
            Settings.model_validate(tomllib.loads(text))
        except ValueError as error:
            raise SetupError(f"the drawn settings do not validate: {error}") from error
        try:
            with self.bakeoff_path.open("x", encoding="utf-8") as handle:
                handle.write(text)
        except FileExistsError:
            raise SetupError(
                f"{self.bakeoff_path} appeared while drawing: nothing was written"
            ) from None
        self.say(
            f"pick-bakeoff: wrote {self.bakeoff_path}; no call has more criteria than the test set's "
            f"largest ({largest}), and the fixed call is the TREC call with the most at or below it"
        )
        self.say(f"  patients drawn, in order: {', '.join(draw.patients)}")
        for position, request_id in enumerate(draw.calls, start=1):
            note = "  (the fixed call)" if request_id == draw.fixed_call else ""
            count = draw.criteria[request_id]
            self.say(
                f"  {position:2d}. {request_id}: {count} {'criterion' if count == 1 else 'criteria'}{note}"
            )
        return EXIT_OK

    def _bakeoff_calls(
        self, settings: Settings, first: int | None, start: int | None = None
    ) -> list[rb.MatchingCall]:
        """The bake-off's calls, built by the existing builder and put in the file's order."""
        chosen = settings.bakeoff
        if chosen is None:
            raise SetupError(
                f"{self.settings_path} has no [bakeoff]: `--calls bakeoff` needs the settings that "
                "`pick-bakeoff` wrote (--settings benchmark/settings/bakeoff.toml)"
            )
        return self._calls_for_ids(_slice(chosen.calls, first, start), "bake-off")

    def _ordered_calls(
        self, name: str, first: int | None, start: int | None
    ) -> list[rb.MatchingCall]:
        """A committed arm-5 ordering's calls (Phase 4 Part 1 IMPLEMENTATION doc §5), in its order."""
        try:
            ids = arm5_draws.read_ordering(self.root / ORDERINGS[name])
        except arm5_draws.DrawError as error:
            raise SetupError(str(error)) from error
        return self._calls_for_ids(_slice(ids, first, start), name)

    def _calls_for_ids(self, ids: Sequence[str], what: str) -> list[rb.MatchingCall]:
        pairs: dict[Pair, None] = {}  # in first-seen order
        for request_id in ids:
            patient, nct, _ = request_id.split("__")
            pairs[(patient, nct)] = None
        built = {call.request_id: call for call in self.build_calls(list(pairs))}
        missing = [request_id for request_id in ids if request_id not in built]
        if missing:
            raise SetupError(f"the builder did not make these {what} calls: {missing[:5]}")
        return [built[request_id] for request_id in ids]

    def pick_pilot(self) -> int:
        """Draw the pilot's 5 calls and write ``benchmark/settings/pilot.toml``, once (§5.1, D1)."""
        if self.pilot_path.exists():  # first, before anything is read
            raise SetupError(
                f"{self.pilot_path} already exists: the pilot's calls are drawn once and never "
                "redrawn. Nothing was read and nothing was written"
            )
        settings = self._settings()
        largest = self.test_set_largest
        draw = pilot.draw_pilot(self.all_calls(), test_set_largest=largest)
        text = pilot.render_toml(draw, settings, self.today())
        try:  # the file must read as settings before it is written: a bad draw fails here, not on disk
            Settings.model_validate(tomllib.loads(text))
        except ValueError as error:
            raise SetupError(f"the drawn settings do not validate: {error}") from error
        try:
            with self.pilot_path.open("x", encoding="utf-8") as handle:
                handle.write(text)
        except FileExistsError:
            raise SetupError(
                f"{self.pilot_path} appeared while drawing: nothing was written"
            ) from None
        self.say(
            f"pick-pilot: wrote {self.pilot_path}; the fixed call is the TREC call with the most criteria "
            f"at or below the test set's largest ({largest}), and the 4 drawn calls have 1 to {largest}"
        )
        for position, request_id in enumerate(draw.calls, start=1):
            note = "  (the fixed call)" if request_id == draw.fixed_call else ""
            count = draw.criteria[request_id]
            self.say(
                f"  {position}. {request_id}: {count} {'criterion' if count == 1 else 'criteria'}{note}"
            )
        return EXIT_OK

    def local(
        self,
        run_id: str,
        pairs: int | None,
        *,
        settings: Path | None = None,
        calls: str | None = None,
        first: int | None = None,
        model: str | None = None,
        think: bool = False,
        num_predict: int | None = None,
        presence_penalty: float | None = None,
        start: int | None = None,
        parallel: int | None = None,
    ) -> int:
        """The local backend. With no new argument it is what it was: the skeleton's pair, or ``pairs`` seeded
        pairs, under ``skeleton.toml``. ``settings`` names another file; ``calls="bakeoff"`` takes that file's
        ``[bakeoff]`` calls in its order (``first`` keeps the first N). ``model``, ``think``, ``num_predict``
        and ``presence_penalty`` override the file **before** the context is built, so ``run.json``'s pin and
        every reply's provenance carry the values actually sent.

        Phase 4 Part 1 (IMPLEMENTATION doc §7): ``calls`` may also name a committed arm-5 ordering; ``start``
        (``--from``) begins at the K-th call (1-based) and ``first`` then keeps N of them; ``parallel``
        (``--parallel``) sends with that many workers by ``run_ollama_parallel``, which also records each
        invocation's wall clock. Without it the sequential ``run_ollama`` runs, as before. A host that is not
        this machine is refused before any call is built.
        """
        if run_id in SAMPLE_RUNS:  # first, before anything is read or sent
            self._refuse_unless_teacher_rule_holds(f"local --run {run_id}")
        if calls is not None and calls not in CALL_LISTS:
            raise SetupError(
                f"--calls takes `bakeoff`, `arm5-training` or `arm5-validation`, not {calls!r}"
            )
        if calls is not None and pairs is not None:
            raise SetupError("--pairs and --calls cannot be combined")
        if first is not None and calls is None:
            raise SetupError("--first keeps the first N of --calls bakeoff; it needs --calls")
        if start is not None and calls is None:
            raise SetupError("--from starts at the K-th of --calls; it needs --calls")
        if parallel is not None and parallel < 1:
            raise SetupError(f"--parallel must be at least 1, not {parallel}")
        loaded = self._settings(settings)
        loaded = self._overridden(loaded, model, think, num_predict, presence_penalty)
        backends.require_loopback(loaded.ollama.host)
        directory = self._directory(run_id)
        ctx = self._context(directory, loaded)
        if calls == "bakeoff":
            run_calls = self._bakeoff_calls(loaded, first, start)
        elif calls is not None:
            run_calls = self._ordered_calls(calls, first, start)
        elif pairs is None:
            run_calls = self._skeleton_calls(loaded)
        else:
            run_calls = self.build_calls(draw_pairs(self.pair_index(), pairs, PAIR_SEED))
        backends.check_calls(run_calls, ctx)
        directory.mkdir(parents=True, exist_ok=True)
        summary = (
            backends.run_ollama(self.http, run_calls, ctx)
            if parallel is None
            else backends.run_ollama_parallel(self.http, run_calls, ctx, parallel)
        )
        self.say(
            f"local {run_id}: sent {summary.sent}, skipped {summary.skipped} (already saved), "
            f"no reply {summary.no_reply}"
        )
        return EXIT_OK

    def _refuse_unless_teacher_rule_holds(self, command: str) -> None:
        """``OfficialError`` unless ``eval-v1-teacher.json`` exists, **is committed in ``HEAD`` unchanged**,
        and its ``comparisons.teacher_rule.holds`` is true (``planning/07`` §10.7: the rule is applied before
        the teacher answers a training call; the commit order shows it). Fails closed on every doubt."""
        name = assemble.TEACHER_RESULTS.as_posix()
        why: str | None = None
        try:
            committed = locking.head_bytes(self.root, name)
            if committed is None:
                why = f"{name} is not committed in HEAD"
            elif not (self.root / name).is_file() or (self.root / name).read_bytes() != committed:
                why = f"{name} on disk is not the one committed in HEAD"
            else:
                rule = json.loads(committed)["comparisons"]["teacher_rule"]
                if rule is None or rule["holds"] is not True:
                    why = "the rule does not hold in it"
        except (locking.LockError, OSError, ValueError, KeyError, TypeError):
            why = f"{name} cannot be read"
        if why is not None:
            raise official_runs.OfficialError(
                f"{command} is refused: the teacher-beats-base rule (planning/07 §10.7) must hold, from a "
                f"committed {name}, before the teacher answers the sample: {why}. Nothing was read or sent"
            )

    @staticmethod
    def _overridden(
        settings: Settings,
        model: str | None,
        think: bool,
        num_predict: int | None,
        presence_penalty: float | None,
    ) -> Settings:
        """The settings with the per-run overrides applied and **validated again** (a bad one is refused)."""
        changes: dict[str, object] = {}
        if model is not None:
            changes["model"] = model
        if think:
            changes["think"] = True
        if num_predict is not None:
            changes["num_predict"] = num_predict
        if presence_penalty is not None:
            changes["presence_penalty"] = presence_penalty
        if not changes:
            return settings
        try:
            ollama = OllamaSettings.model_validate({**settings.ollama.model_dump(), **changes})
        except ValueError as error:
            raise SetupError(f"the overrides are refused: {error}") from error
        return settings.model_copy(update={"ollama": ollama})

    def bakeoff_summary(self, run_ids: Sequence[str], compare: Sequence[str] | None) -> int:
        """Read saved bake-off runs and print one table row each; sends nothing, reads no test-set file."""
        readings = {
            run_id: bakeoff.read_run(self._directory(run_id), run_id)
            for run_id in dict.fromkeys([*run_ids, *(compare or ())])
        }
        for line in bakeoff.summary_table([readings[run_id] for run_id in run_ids]):
            self.say(line)
        if compare is not None:
            library, exported = compare
            for line in bakeoff.comparison_lines(
                bakeoff.compare(readings[library], readings[exported])
            ):
                self.say(line)
        return EXIT_OK

    def models_check(self) -> int:
        spend.refuse_key_in_environment(self.environ)
        out = self.models_check_out
        if out is None:  # read before the key is asked for
            settings = official_settings.load_eval_settings(self.root / locking.SETTINGS)
            out = self.root / settings.inputs.models_check
        client = self._client()
        found = backends.retrieve_models(client, CLAUDE_MODEL_IDS)
        record = {"checked_on": self.today().isoformat(), "models": found}
        text = json.dumps(record, indent=2, sort_keys=True) + "\n"
        out.parent.mkdir(parents=True, exist_ok=True)
        store.write_once(out, text.encode("utf-8"))
        for info in found:
            self.say(
                f"  {info['id']}: {info.get('display_name')}, {info.get('lifecycle')}, "
                f"max_input_tokens {info.get('max_input_tokens')}, max_tokens {info.get('max_tokens')}"
            )
        self.say(f"models-check: {len(found)} models read; the result is in {out}")
        return EXIT_OK

    def count_tokens(self) -> int:
        """The Claude arms' input-token counts of every test call and two TREC calls (§11). He runs it.

        The order: the key-variable refusal; the settings; the test set read (a refusal here is before the key
        is asked for); the TREC calls chosen; the saved counts read and checked against this setup; and, only
        if something is left to count, the key typed into ``getpass``. Free: ``count_tokens`` is not a send.
        """
        spend.refuse_key_in_environment(self.environ)
        s = self._settings().anthropic
        test_calls, test_sha256 = counting.read_test_calls(self.test_set_path)
        setup = counting.Setup(
            models=CLAUDE_MODEL_IDS,
            effort=s.effort,
            max_tokens=s.max_tokens,
            test_sha256=test_sha256,
            test_calls=tuple(test_calls),
            trec_calls=tuple(counting.choose_trec_calls(self.all_calls())),
        )
        saved_started, counts = counting.load_saved(self.token_counts_out, setup)
        started = saved_started or self.today().isoformat()
        todo = counting.pending(setup, counts)
        if not todo:
            self.say(
                f"count-tokens: nothing to count: all {setup.total} counts are saved in "
                f"{self.token_counts_out}"
            )
        else:
            self.say(
                f"count-tokens: {len(todo)} of {setup.total} counts to make, one at a time "
                f"({counting.PAUSE_SECONDS} s apart); free, and saved after each"
            )
            client = self._client()
            try:
                counting.count_pending(
                    client,
                    setup,
                    counts,
                    path=self.token_counts_out,
                    started=started,
                    sleep=self.sleep,
                )
            finally:
                done = sum(len(model_counts) for model_counts in counts.values())
                self.say(f"count-tokens: {done} of {setup.total} counts are saved")
        for line in counting.totals(setup, counts):
            self.say(line)
        return EXIT_OK

    # --- the paid commands ---

    def _plan(self, run_id: str, mode: pricing.Mode, target: _Target | None = None) -> _Plan | None:
        """Everything up to and including the typed ``yes``; None if every request already has a reply.

        With no ``target`` it is the skeleton's pair under the skeleton's settings; the pilot passes its own.
        """
        spend.refuse_key_in_environment(self.environ)
        settings = self._settings() if target is None else target.settings
        prices = pricing.load_prices(self.prices_path, today=self.today())
        directory = self._directory(run_id)
        ctx = self._context(directory, settings)
        calls = self._skeleton_calls(settings) if target is None else target.calls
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
            collect = target.collect if target else f"batch-collect --run {run_id}"
            raise backends.OpenBatch(backends.open_batch_message(open_ones[0], collect))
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
        command = (
            target.command
            if target is not None
            else "batch-submit"
            if mode == "batch"
            else "standard"
        )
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
            line=spend.LINE,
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
        record = backends.batch_submit(
            plan.client, plan.calls, plan.ctx, collect_command=f"batch-collect --run {run_id}"
        )
        if record is not None:
            self.say(
                f"batch-submit {run_id}: {record.batch_id}; "
                f"collect it with `batch-collect --run {run_id}`"
            )
        return EXIT_OK

    def _charge_collected_batches(
        self, directory: Path, run_id: str, prices: pricing.PriceFile, line: str = spend.LINE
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
            # Phase 3 (the second review's F1): a Batch that recorded its prices is charged at those.
            submitted = load(BatchRecord, (directory / f"batch-{collected.n}.json").read_bytes())
            charged_at = prices if submitted.prices is None else submitted.prices.as_price_file()
            try:
                row = spend.record_charge(
                    ledger_path=self.ledger_path,
                    today=self.today(),
                    records=records,
                    prices=charged_at,
                    run_id=run_id,
                    batch_id=collected.batch_id,
                    line=line,
                )
            except spend.UnreadableUsage as error:
                problems.append(error)
                continue
            if row is not None:
                self.say(
                    f"ledger: charged ${row.amount} to line {line} for batch {collected.batch_id}"
                )
        if problems:
            raise problems[0]

    def batch_collect(self, run_id: str) -> int:
        return self._collect(run_id, None)

    def _collect(self, run_id: str, target: _Target | None) -> int:
        """Collect a run's open Batch and charge every collected Batch the ledger does not name. With no
        ``target`` it is the skeleton's pair under the skeleton's settings; the pilot passes its own."""
        spend.refuse_key_in_environment(self.environ)
        settings = self._settings() if target is None else target.settings
        prices = pricing.load_prices(self.prices_path, today=self.today())
        directory = self._directory(run_id)
        ctx = self._context(directory, settings)
        calls = self._skeleton_calls(settings) if target is None else target.calls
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

    # --- the pilot (Phase 2.5, §5) ---

    def _pilot_file(self, path: Path | None) -> tuple[Settings, PilotSettings]:
        """``pilot.toml`` (or ``path``), read as settings; a file without its ``[pilot]`` is refused."""
        loaded = self._settings(path or self.pilot_path)
        if loaded.pilot is None:
            raise SetupError(
                f"{path or self.pilot_path} has no [pilot]: `pick-pilot` writes it (the pilot's calls)"
            )
        return loaded, loaded.pilot

    def _pilot_target(
        self, arm: str, effort: str, settings_path: Path | None, command: str
    ) -> tuple[str, _Target, PilotSettings]:
        """The run ID, and what the run sends: the pilot's 5 calls, in the file's order, under the file's
        settings with ``[anthropic]`` replaced by this arm's model, this level and the pilot's ``max_tokens``,
        and validated again **before** the context is built."""
        run_id = pilot.run_id_for(arm, effort)
        loaded, chosen = self._pilot_file(settings_path)
        try:
            anthropic = AnthropicSettings.model_validate(
                {"model": pilot.MODELS[arm], "effort": effort, "max_tokens": chosen.max_tokens}
            )
        except ValueError as error:
            raise SetupError(f"the pilot's settings for {run_id} are refused: {error}") from error
        settings = loaded.model_copy(update={"anthropic": anthropic})
        pairs: list[Pair] = []
        for request_id in chosen.calls:
            patient, nct, _ = request_id.split("__")
            if (patient, nct) not in pairs:
                pairs.append((patient, nct))
        built = {call.request_id: call for call in self.build_calls(pairs)}
        missing = [request_id for request_id in chosen.calls if request_id not in built]
        if missing:
            raise SetupError(f"the builder did not make these pilot calls: {missing}")
        calls = [built[request_id] for request_id in chosen.calls]
        collect = f"pilot-collect --arm {arm} --effort {effort}"
        return run_id, _Target(settings, calls, command, collect), chosen

    def pilot_submit(self, arm: str, effort: str, settings: Path | None = None) -> int:
        """One pilot Batch, and only when every run before it in the pilot's order is complete (D3).

        The order check runs **before the key is asked for**, after the key-variable refusal and the pilot's
        settings are read. Everything after it is what ``batch-submit`` does: the price file, the calls built
        and ``check_calls`` (TREC only), the free counts, the checks (line 1's worst case), the typed ``yes``.
        """
        spend.refuse_key_in_environment(self.environ)
        run_id, target, chosen = self._pilot_target(arm, effort, settings, "pilot-submit")
        rows = ledger.read_rows(self.ledger_path)
        pilot.refuse_out_of_order(self.runs_base, arm, effort, chosen.calls, rows)
        plan = self._plan(run_id, "batch", target)
        if plan is None:
            return EXIT_OK
        plan.directory.mkdir(parents=True, exist_ok=True)
        record = backends.batch_submit(
            plan.client, plan.calls, plan.ctx, collect_command=target.collect
        )
        if record is not None:
            self.say(
                f"pilot-submit {run_id}: {record.batch_id}; collect it with `{target.collect}`"
            )
        return EXIT_OK

    def pilot_collect(self, arm: str, effort: str, settings: Path | None = None) -> int:
        """Collect a pilot Batch and charge it to line 1: ``batch-collect`` over the run's own 5 calls."""
        spend.refuse_key_in_environment(self.environ)
        run_id, target, _ = self._pilot_target(arm, effort, settings, "pilot-collect")
        return self._collect(run_id, target)

    def pilot_write_settings(self, settings: Path | None = None) -> int:
        """Write ``eval-v1.toml`` once (§6.5) from the written pilot summary, the export record and Phase 2's
        proof. Free: no key, nothing sent. Refused before the summary is written, or if the file exists."""
        _, chosen = self._pilot_file(settings)
        if not self.pilot_summary_out.exists():
            raise official_settings.EvalSettingsError(
                f"{self.pilot_summary_out} does not exist: run `pilot-summary --write` first. Nothing was written"
            )
        if self.eval_settings_out.exists():
            raise store.AlreadyWritten(
                f"{self.eval_settings_out} already exists: the official settings are written once"
            )
        built = official_settings.build(
            json.loads(self.pilot_summary_out.read_text(encoding="utf-8")),
            self.export_record.read_text(encoding="utf-8"),
            json.loads(self.local_proof.read_text(encoding="utf-8")),
            pilot_seed=chosen.seed,
            pilot_summary=self.pilot_summary_out,
            local_proof=self.local_proof,
        )
        text = official_settings.render(built)
        official_settings.check_round_trip(built, text)
        self.eval_settings_out.parent.mkdir(parents=True, exist_ok=True)
        store.write_once(self.eval_settings_out, text.encode("utf-8"))
        self.say(f"pilot-summary: wrote {self.eval_settings_out}")
        for line in text.splitlines():
            self.say(line)
        return EXIT_OK

    def pilot_summary(self, write: bool, settings: Path | None = None) -> int:
        """Read the six run folders and apply the three rules (§6). Free: no key, nothing sent.

        Without ``write`` it only prints. With it, and only when all six runs are complete, it writes the
        JSON once and prints a short table for ``pilot-summary.md``.
        """
        _, chosen = self._pilot_file(settings)
        pilot_file = settings or self.pilot_path
        prices = pricing.load_prices(self.prices_path, today=self.today())
        rows = ledger.read_rows(self.ledger_path)
        runs = [
            pilot.read_run(self.runs_base, arm, effort, chosen.calls, rows, prices)
            for arm, effort in pilot.PILOT_ORDER
        ]
        counts = pilot.load_test_counts(self.token_counts_out)
        summary = pilot.summarize(
            runs,
            fixed_call=chosen.fixed_call,
            prices=prices,
            opus_counts=counts[pilot.MODELS["opus"]],
        )
        for line in pilot.lines(summary):
            self.say(line)
        if not write:
            return EXIT_OK
        if not summary.all_complete:
            late = [run.run_id for run in summary.runs if not run.complete]
            raise pilot.PilotError(
                f"--write is refused: {len(late)} of the six runs are not complete ({', '.join(late)}). "
                "Nothing was written"
            )
        if self.pilot_summary_out.exists():
            raise store.AlreadyWritten(
                f"{self.pilot_summary_out} already exists: the pilot's summary is written once"
            )
        self.pilot_summary_out.parent.mkdir(parents=True, exist_ok=True)
        store.write_once(
            self.pilot_summary_out,
            pilot.document_bytes(
                summary, pilot_sha256=pilot.sha256_of(pilot_file), calls=chosen.calls
            ),
        )
        self.say(f"pilot-summary: wrote {self.pilot_summary_out}")
        for line in pilot.markdown(summary):
            self.say(line)
        return EXIT_OK

    # --- the lock and the official dry run (Phase 2.5, §9 and §10) ---

    def _say_lock(self, lock: locking.LockFile) -> None:
        self.say(f"written_from_commit  {lock.written_from_commit}")
        for name, sha256 in sorted(lock.files.items()):
            self.say(f"  {sha256}  {name}")
        for set_name in locking.SET_NAMES:
            frozen: locking.FrozenSet = getattr(lock.sets, set_name)
            self.say(f"set {set_name}: {frozen.sha256} ({len(frozen.files)} files)")
            for name, sha256 in sorted(frozen.files.items()):
                self.say(f"  {sha256}  {name}")
        for label, part in (("claude", lock.claude), ("local", lock.local)):
            self.say(f"{label}: {json.dumps(part.model_dump(), sort_keys=True)}")
        self.say(f"record only, uv.lock: {lock.record_only.uv_lock_sha256}")

    def lock(self, write: bool) -> int:
        """Print what the lock would hold; with ``write``, write it once. Free: no key, nothing sent."""
        if write:
            self._say_lock(locking.write(self.root))
            self.say(f"lock: wrote {locking.LOCK}")
            return EXIT_OK
        self._say_lock(locking.compute(self.root))
        self.say("lock: nothing written")
        return EXIT_OK

    def lock_check(self) -> int:
        """The frozen files against the lock. Never looks at git, so CI can run it on any checkout."""
        if not (self.root / locking.LOCK).exists():
            self.say("lock-check: no lock yet; nothing to check")
            return EXIT_OK
        lock, _ = locking.load(self.root / locking.LOCK)
        found = locking.differences(self.root, lock)
        for line in found:
            self.say(f"lock-check: {line}")
        if found:
            self.say(f"lock-check FAILED: {len(found)} differences from {locking.LOCK}")
            return EXIT_FAILED
        count = len(lock.files) + len(lock.sets.prompt.files) + len(lock.sets.instrument.files)
        self.say(f"lock-check: {count} frozen files match {locking.LOCK}")
        # Phase 3 (D2): the scoring lock, once written, is checked the same way (its bytes against the tree;
        # whether it is committed is the gate's question, so `make check` passes between write and commit).
        scoring_path = lock_scoring.current(self.root)
        if scoring_path is not None:
            scoring = lock_scoring.load(self.root / scoring_path)
            found = lock_scoring.differences(self.root, scoring)
            for line in found:
                self.say(f"lock-check: {line}")
            if found:
                self.say(f"lock-check FAILED: {len(found)} differences from {scoring_path}")
                return EXIT_FAILED
            self.say(f"lock-check: {len(scoring.files)} scoring file(s) match {scoring_path}")
        return EXIT_OK

    def official(self, arm: str, dry_run: bool) -> int:
        """``--dry-run`` only: the gate, then the test calls read, built as the arm would send them and
        checked. **Nothing is sent, no key is asked for, no client is built and no file is written** (§10.2).
        """
        if not dry_run:  # first: nothing is read
            raise gate.GateClosed("the official send path is Phase 3's; nothing was read or sent")
        lock_sha256 = gate.check_official(
            arm, root=self.root, reader=partial(backends.read_identity, self.http)
        )
        calls = self._official_calls()
        settings = gate.request_settings(
            arm, official_settings.load_eval_settings(self.root / locking.SETTINGS), self.root
        )
        built: list[rb.MatchingCall] = []
        for call in calls:
            if isinstance(settings, OllamaSettings):
                ollama_body(
                    call,
                    model=settings.model,
                    num_ctx=settings.num_ctx,
                    num_predict=settings.num_predict,
                    seed=settings.seed,
                    top_k=settings.top_k,
                    top_p=settings.top_p,
                    presence_penalty=settings.presence_penalty,
                    think=settings.think,
                )
            else:
                anthropic_body(
                    call,
                    model=settings.model,
                    effort=settings.effort,
                    max_tokens=settings.max_tokens,
                )
            built.append(call)
        backends.check_official_calls(built, [call.request_id for call in calls])
        self.say(f"official {arm}: {json.dumps(settings.model_dump(), sort_keys=True)}")
        self.say(f"  lock sha256: {lock_sha256}")
        if (addendum_sha256 := gate.addendum_lock_sha256(arm, self.root)) is not None:
            self.say(f"  arm-5 stage lock sha256: {addendum_sha256}")
        self.say(f"  test calls built and checked: {len(built)}")
        self.say("dry run: nothing sent")
        return EXIT_OK

    # --- Phase 3: the official runs (IMPLEMENTATION doc §6-§11) ---

    def _official_calls(self) -> list[rb.MatchingCall]:
        """The 210 test calls, in the file's order, through the one reader of the test set's file; the bytes
        read must be the ones the lock names."""
        calls, test_sha256 = counting.read_test_calls(self.root / counting.TEST_SET_PATH)
        locked, _ = locking.load(self.root / locking.LOCK)
        if test_sha256 != locked.files[locking.TEST_SET]:
            raise gate.GateClosed(
                "official refused: the test set's bytes that were read are not the ones the lock names"
            )
        return calls

    def _rehearsal_calls(self) -> list[rb.MatchingCall]:
        """The rehearsal's calls: the pilot's 5 TREC calls, built by the existing builder, in file order."""
        _, chosen = self._pilot_file(None)
        pairs: list[Pair] = []
        for request_id in chosen.calls:
            patient, nct, _ = request_id.split("__")
            if (patient, nct) not in pairs:
                pairs.append((patient, nct))
        built = {call.request_id: call for call in self.build_calls(pairs)}
        missing = [request_id for request_id in chosen.calls if request_id not in built]
        if missing:
            raise SetupError(f"the builder did not make these rehearsal calls: {missing}")
        return [built[request_id] for request_id in chosen.calls]

    def _eval_settings(self) -> official_settings.EvalSettings:
        return official_settings.load_eval_settings(self.root / locking.SETTINGS)

    def _official_folder(self, spec: official_runs.RunSpec) -> Path:
        return (self.runs_base if spec.rehearsal else self.root / self.official_base) / spec.run_id

    def _official_context(
        self, spec: official_runs.RunSpec, calls: Sequence[rb.MatchingCall], lock_sha256: str
    ) -> backends.Context:
        """The run's context: both settings sections from the gate's ``request_settings``, the lock's hash,
        and the official guard (an official run) or the TREC guard (the rehearsal)."""
        settings = self._eval_settings()
        local_arm = spec.arm if spec.arm in gate.LOCAL_ARMS else "base"
        claude_arm = (
            "haiku" if spec.arm in gate.LOCAL_ARMS else spec.arm
        )  # Settings needs both sections
        anthropic = gate.request_settings(claude_arm, settings)
        local = gate.request_settings(local_arm, settings, self.root)
        assert isinstance(anthropic, AnthropicSettings) and isinstance(local, OllamaSettings)
        if spec.rehearsal:
            return backends.Context(
                directory=self._official_folder(spec),
                settings=Settings(anthropic=anthropic, ollama=local),
                trec_ids=self.trec_ids(),
                git=self.git(),
                inputs=self.inputs(),
                lock_sha256=lock_sha256,
                say=self.say,
            )
        locked, _ = locking.load(self.root / locking.LOCK)
        return backends.Context(
            directory=self._official_folder(spec),
            settings=Settings(anthropic=anthropic, ollama=local),
            trec_ids=frozenset(),
            git=self.git(),
            inputs={locking.TEST_SET: locked.files[locking.TEST_SET]},
            lock_sha256=lock_sha256,
            addendum_lock_sha256=gate.addendum_lock_sha256(spec.arm, self.root),
            official_ids=frozenset(call.request_id for call in calls),
            say=self.say,
        )

    def _official_open(
        self, spec: official_runs.RunSpec
    ) -> tuple[str, list[rb.MatchingCall], backends.Context]:
        """The gate for the run's arm, the scoring lock (official runs only), the run's calls, its context.
        Everything here is read before any key is asked for."""
        lock_sha256 = gate.check_official(
            spec.arm, root=self.root, reader=partial(backends.read_identity, self.http)
        )
        if spec.rehearsal:
            calls = self._rehearsal_calls()
            ready = not lock_scoring.check(self.root)
            self.say(
                f"rehearsal: the scoring lock is {'in place' if ready else 'not written yet'} "
                "(an official run requires it; the rehearsal does not)"
            )
        else:
            gate.check_scoring_lock(self.root)
            calls = self._official_calls()
            backends.check_official_calls(calls, [call.request_id for call in calls])
        ctx = self._official_context(spec, calls, lock_sha256)
        backends.check_calls(calls, ctx)
        return lock_sha256, calls, ctx

    def _order_inputs(
        self, spec: official_runs.RunSpec, ids: Sequence[str]
    ) -> tuple[
        tuple[tuple[str, int], ...], dict[tuple[str, int], tuple[str, ...]], dict[str, Path]
    ]:
        order = official_runs.REHEARSAL_ORDER if spec.rehearsal else official_runs.CLAUDE_ORDER
        ids_of = {
            (run_id, part): official_runs.part_ids(official_runs.SPECS[run_id], part, ids)
            for run_id, part in order
        }
        folder_of = {
            run_id: self._official_folder(official_runs.SPECS[run_id]) for run_id, _ in order
        }
        return order, ids_of, folder_of

    def official_submit(self, run_id: str, part: int | None) -> int:
        """One official (or rehearsal) Batch: the gate, the scoring lock, the order, then the spend checks."""
        spend.refuse_key_in_environment(self.environ)
        spec = official_runs.spec_for(run_id, "batch")
        part = official_runs.check_part(spec, part)
        _, calls, ctx = self._official_open(spec)
        ids = [call.request_id for call in calls]
        order, ids_of, folder_of = self._order_inputs(spec, ids)
        rows = ledger.read_rows(self.ledger_path)
        official_runs.refuse_out_of_order(
            run_id, part, order=order, ids_of=ids_of, folder_of=folder_of, rows=rows
        )
        prices = pricing.load_prices(self.prices_path, today=self.today())
        wanted = set(ids_of[(run_id, part)])
        part_calls = [call for call in calls if call.request_id in wanted]
        backends.precheck_resume(ctx, "anthropic-batch", part_calls)
        spend.refuse_rows_after_today(rows, self.today())
        directory = ctx.directory
        # The second review's F9, F10 and F3, all before the key.
        official_runs.refuse_without_todays_models_check(
            self.root / self.evidence, self.today(), CLAUDE_MODEL_IDS
        )
        official_runs.refuse_after_a_rejection(directory)
        official_runs.refuse_uncharged(directory, rows)
        done = store.saved_replies(directory) if directory.is_dir() else set()
        pending = [call for call in part_calls if call.request_id not in done]
        if not pending:
            self.say(
                f"nothing to send: every call of {run_id} part {part} has a record. Nothing spent"
            )
            return EXIT_OK
        if directory.is_dir() and (open_ones := backends.open_batches(directory)):
            raise backends.OpenBatch(
                backends.open_batch_message(open_ones[0], f"official-collect --run {run_id}")
            )
        settings = ctx.settings.anthropic
        line, projected = spend.LINE, None
        if not spec.rehearsal:
            per_call = official_runs.pilot_cost_per_call(
                self.root / self.pilot_summary_out, spec.arm, settings.effort
            )
            line, projected = spend.OFFICIAL_LINE, spend.projection(per_call, len(pending))
        client = self._client()
        counted = self._count_official(client, pending, settings)
        spend.authorize(
            counted=counted,
            model=settings.model,
            mode="batch",
            prices=prices,
            ledger_path=self.ledger_path,
            today=self.today(),
            ask=self.ask,
            say=self.say,
            label=f"official-submit run {run_id} part {part}",
            line=line,
            projected=projected,
        )
        directory.mkdir(parents=True, exist_ok=True)
        record = backends.batch_submit(
            client,
            part_calls,
            ctx,
            collect_command=f"official-collect --run {run_id}",
            prices=BatchPrices(
                model=settings.model,
                date_read=prices.date_read.isoformat(),
                source_url=prices.source_url,
                prices=prices.for_model(settings.model),
            ),
        )
        if record is not None:
            self.say(
                f"official-submit {run_id} part {part}: {record.batch_id}, {len(record.request_ids)} "
                f"requests, at commit {ctx.git.commit[:12]}. Collect it with "
                f"`official-collect --run {run_id}`; make no commit until it is collected"
            )
        return EXIT_OK

    def _count_official(
        self,
        client: backends.Client,
        pending: Sequence[rb.MatchingCall],
        settings: AnthropicSettings,
    ) -> list[spend.Counted]:
        """Every pending request's input, counted live by the free endpoint (smaller choice 4), one at a time,
        ``counting.PAUSE_SECONDS`` apart; a failed count (free) is tried again up to 3 times, after the
        backends' waits, then refused. The saved Phase 2 count for the same requests is printed beside."""
        self.say(
            f"counting {len(pending)} requests' input tokens (free; about {len(pending) // 2} s)"
        )
        counted: list[spend.Counted] = []
        for index, call in enumerate(pending):
            body = anthropic_body(
                call, model=settings.model, effort=settings.effort, max_tokens=settings.max_tokens
            )
            for attempt in range(backends.MAX_ATTEMPTS):
                try:
                    tokens = backends.count_input_tokens(client, body)
                    break
                except backends.CountFailed:
                    if attempt == backends.MAX_ATTEMPTS - 1:
                        raise
                    self.sleep(backends.BACKOFF_SECONDS[attempt])
            counted.append(spend.Counted(call.request_id, tokens, settings.max_tokens))
            if index + 1 < len(pending):
                self.sleep(counting.PAUSE_SECONDS)
        live = sum(c.input_tokens for c in counted)
        saved = self._saved_count(settings.model, [c.request_id for c in counted])
        note = "no saved count" if saved is None else f"the saved Phase 2 count is {saved:,}"
        self.say(f"counted {live:,} input tokens over {len(counted)} requests; {note}")
        return counted

    def _saved_count(self, model: str, ids: Sequence[str]) -> int | None:
        """The Phase 2 count of the same requests (``token-counts.json``), or None if it lacks any of them."""
        try:
            document = json.loads((self.root / self.token_counts_out).read_text(encoding="utf-8"))
            saved = document["models"][model]["counts"]
            return sum(int(saved[request_id]) for request_id in ids)
        except (OSError, ValueError, KeyError, TypeError):
            return None

    def official_collect(self, run_id: str) -> int:
        """Collect a run's open Batch: the gate again, HEAD unmoved since submit, then the charge."""
        spend.refuse_key_in_environment(self.environ)
        spec = official_runs.spec_for(run_id, "batch")
        _, calls, ctx = self._official_open(spec)
        directory = ctx.directory
        if not directory.is_dir():
            self.say(f"no run folder for {run_id}: nothing to collect")
            return EXIT_OK
        official_runs.refuse_moved_head(directory, ctx.git.commit)
        prices = pricing.load_prices(self.prices_path, today=self.today())
        spend.refuse_rows_after_today(ledger.read_rows(self.ledger_path), self.today())
        client = self._client()
        line = spend.LINE if spec.rehearsal else spend.OFFICIAL_LINE
        try:
            backends.batch_collect(client, calls, ctx)
        finally:
            self._charge_collected_batches(directory, run_id, prices, line)
        return EXIT_OK

    def official_local(self, run_id: str) -> int:
        """The base arm (or its rehearsal), the teacher or arm 5: the gate (Ollama's version and digest read
        live). The teacher is sent through ``run_ollama_parallel`` with the count stage 2 pins; every other
        run through ``run_ollama``, one call at a time."""
        spec = official_runs.spec_for(run_id, "local")
        _, calls, ctx = self._official_open(spec)
        ctx.directory.mkdir(parents=True, exist_ok=True)
        if spec.arm == "teacher":
            workers = arm5_addendum.load_stage2(self.root).teacher.parallel
            summary = backends.run_ollama_parallel(self.http, calls, ctx, workers)
        else:
            summary = backends.run_ollama(self.http, calls, ctx)
        self.say(
            f"official-local {run_id}: sent {summary.sent}, skipped {summary.skipped} (already saved), "
            f"no reply {summary.no_reply}"
        )
        return EXIT_OK

    def _notes(self, calls: Sequence[rb.MatchingCall]) -> dict[str, tuple[str, ...]]:
        users: dict[str, list[str]] = {}
        for call in calls:
            users.setdefault(call.patient_id, []).append(call.user)
        prompts = self.root / assemble.PROMPT_DIR
        return assemble.notes_from_prompts(
            users,
            (prompts / "user.txt").read_text(encoding="utf-8"),
            (prompts / "consent.txt").read_text(encoding="utf-8"),
        )

    def _probe_patients(
        self, spec: official_runs.RunSpec, notes: Mapping[str, tuple[str, ...]]
    ) -> tuple[str, ...]:
        """The official probe samples 10 of the 53 by the frozen rule; the rehearsal takes all its 5."""
        if spec.rehearsal:
            return tuple(sorted(notes))
        return memorization.probe_patients(sorted(notes))

    def official_probe(self, run_id: str) -> int:
        """The memorization probe (§8), after the base arm's run is complete."""
        spec = official_runs.spec_for(run_id, "probe")
        lock_sha256, calls, ctx = self._official_open(spec)
        base = official_runs.SPECS["rehearsal-base" if spec.rehearsal else "eval-v1-base"]
        base_folder = self._official_folder(base)
        have = store.saved_replies(base_folder) if base_folder.is_dir() else set()
        lacking = [call.request_id for call in calls if call.request_id not in have]
        if lacking:
            raise official_runs.OfficialError(
                f"{run_id} runs after {base.run_id} is complete, and {len(lacking)} of its calls have no "
                "record. Nothing was sent"
            )
        notes = self._notes(calls)
        patients = self._probe_patients(spec, notes)
        context = probe.ProbeContext(
            directory=ctx.directory,
            settings=ctx.settings.ollama,
            git=ctx.git,
            lock_sha256=lock_sha256,
            utc=self.utc,
            clock=self.clock,
            say=self.say,
        )
        summary = probe.run_probe(self.http, context, notes, patients)
        self.say(
            f"official-probe {run_id}: sent {summary.sent}, skipped {summary.skipped}, no reply "
            f"{summary.no_reply}; not probeable (by the frozen rule): {list(summary.unprobeable)}"
        )
        return EXIT_OK

    def official_status(self, run_id: str) -> int:
        """Counts only, never a label or a score. Free: no key, nothing sent, no gate."""
        spec = official_runs.SPECS.get(run_id)
        if spec is None:
            raise official_runs.OfficialError(f"{run_id!r} is not one of the fixed runs")
        folder = self._official_folder(spec)
        if spec.kind == "probe":
            replies = sorted(folder.glob("*.probe-reply.json")) if folder.is_dir() else []
            attempts = list(folder.glob("*.probe-attempt-*.json")) if folder.is_dir() else []
            self.say(f"{run_id}: {len(replies)} probe records; {len(attempts)} failed attempts")
            return EXIT_OK
        calls = self._rehearsal_calls() if spec.rehearsal else self._official_calls()
        for line in official_runs.status_lines(official_runs.status(folder, calls)):
            self.say(line)
        return EXIT_OK

    def lock_scoring(self, write: bool) -> int:
        """Print the scoring lock (D2); with ``write``, write the next one once."""
        if write:
            path, scoring = lock_scoring.write(self.root)
            self.say(f"lock-scoring: wrote {path}")
        else:
            scoring = lock_scoring.compute(self.root)
            path = None
        for name, digest in sorted(scoring.files.items()):
            self.say(f"  {digest}  {name}")
        self.say(f"  lock.json {scoring.lock_sha256}; from commit {scoring.written_from_commit}")
        if path is None:
            self.say("lock-scoring: nothing written")
        return EXIT_OK

    def _probeable(
        self, spec: official_runs.RunSpec, calls: Sequence[rb.MatchingCall]
    ) -> list[str]:
        notes = self._notes(calls)
        prompts, _ = probe.first_halves(notes, self._probe_patients(spec, notes))
        return list(prompts)

    def _record_checks_text(
        self,
        rehearsal: bool = False,
        part2: Sequence[official_runs.RunSpec] | None = None,
    ) -> tuple[str, list[str]]:
        """Run the checks, say each table line, and return (the table's text, the failed checks' names).
        ``part2`` is the Part 2 runs required; None takes each whose folder exists."""
        calls = self._rehearsal_calls() if rehearsal else self._official_calls()
        probe_spec = official_runs.SPECS["rehearsal-probe-2" if rehearsal else "eval-v1-probe"]
        settings = self._eval_settings()
        if part2 is None:
            part2 = (
                []
                if rehearsal
                else [spec for spec in official_runs.PART2 if self._official_folder(spec).is_dir()]
            )
        inputs = record_checks.default_inputs(
            self.root,
            lambda arm: gate.request_settings(arm, settings, self.root),
            [call.request_id for call in calls],
            self._probeable(probe_spec, calls),
            pricing.load_prices(self.prices_path, today=self.today()),
            rehearsal=rehearsal,
            part2=part2,
        )
        checks = record_checks.run_checks(inputs)
        text = "\n".join(record_checks.lines(checks)) + "\n"
        for line in text.splitlines():
            self.say(line)
        return text, [check.name for check in checks if not check.passed]

    def record_checks(self, write: bool, rehearsal: bool = False) -> int:
        """The record checks (§11): counts, IDs, hashes and dates; never a label or a score. ``rehearsal``
        reads the rehearsal's folders and only prints. The Part 2 runs (``official.PART2``) are checked too
        if their folders exist; ``--write`` still writes Phase 3's ``record-checks.md`` alone."""
        if rehearsal and write:
            raise official_runs.OfficialError(
                "--write is not taken with --rehearsal: record-checks.md is the official runs' evidence. "
                "Run without --write and paste the table into rehearsal.md"
            )
        text, failed = self._record_checks_text(rehearsal)
        if write:
            out = self.root / self.evidence / "record-checks.md"
            out.parent.mkdir(parents=True, exist_ok=True)
            store.write_once(out, ("# Phase 3: the record checks\n\n" + text).encode("utf-8"))
            self.say(f"record-checks: wrote {out}")
        if failed:
            self.say(f"record-checks FAILED: {', '.join(failed)}")
            return EXIT_FAILED
        self.say("record-checks: every check passed")
        return EXIT_OK

    def _assemble_paths(self) -> assemble.Paths:
        return assemble.Paths(
            **{
                name: self.root / value
                for name, value in vars(assemble.Paths()).items()
                if name != "instrument_dir"
            }
        )

    def reveal(self) -> int:
        """The scoring, once (§10.5): ``check_scoring``; **the record checks, every one passing** (the second
        review's F6); then the assembly writes both results files."""
        gate.check_scoring(root=self.root)
        if self.record_checks(write=False) != EXIT_OK:
            raise official_runs.OfficialError(
                "the reveal is refused: a record check failed (above). Nothing was scored"
            )
        paths = self._assemble_paths()
        assemble.run_write(paths)
        lines = summary_lines(json.loads(paths.results.read_text(encoding="utf-8")))
        out = self.root / self.evidence / "summary.md"
        out.parent.mkdir(parents=True, exist_ok=True)
        store.write_once(
            out, ("# Phase 3: the official results\n\n" + "\n".join(lines) + "\n").encode()
        )
        for line in lines:
            self.say(line)
        self.say(f"reveal: wrote {paths.results}, {paths.extras} and {out}")
        return EXIT_OK

    def _part2_reveal(
        self,
        command: str,
        required: Sequence[str],
        write: Callable[[assemble.Paths], int],
        names: tuple[str, str],
        summary: Callable[[Mapping[str, Any]], list[str]],
        results_of: Callable[[assemble.Paths], Path],
        title: str,
    ) -> int:
        """What ``reveal-teacher`` and ``reveal-fine`` share, after their own refusals: the record checks with
        ``required`` runs, every one passing; the assembly's pair; the table and the summary, each once, in
        ``evidence_part2``; the summary printed."""
        specs = [official_runs.SPECS[run_id] for run_id in required]
        text, failed = self._record_checks_text(part2=specs)
        if failed:
            raise official_runs.OfficialError(
                f"{command} is refused: a record check failed (above). Nothing was scored"
            )
        paths = self._assemble_paths()
        write(paths)
        lines = summary(json.loads(results_of(paths).read_text(encoding="utf-8")))
        folder = self.root / self.evidence_part2
        folder.mkdir(parents=True, exist_ok=True)
        table, summary_file = (folder / name for name in names)
        store.write_once(table, (f"# {title}: the record checks\n\n" + text).encode("utf-8"))
        store.write_once(
            summary_file, (f"# {title}: the summary\n\n" + "\n".join(lines) + "\n").encode("utf-8")
        )
        for line in lines:
            self.say(line)
        self.say(f"{command}: wrote {table} and {summary_file}")
        return EXIT_OK

    def reveal_teacher(self) -> int:
        """The teacher's score (``planning/07`` §10.6-§10.7), once, before arm 5 exists: the scoring gate,
        no ``eval-v1-fine`` folder, the record checks with ``eval-v1-teacher`` required, then the assembly.
        Prints the teacher's accuracy, teacher minus base, and whether the rule holds; nothing else."""
        gate.check_scoring(root=self.root)
        if self._official_folder(official_runs.SPECS[assemble.FINE_RUN]).exists():
            raise official_runs.OfficialError(
                "reveal-teacher is refused: eval-v1-fine has a folder, and the teacher's score comes "
                "before arm 5 is run. Nothing was scored"
            )
        return self._part2_reveal(
            "reveal-teacher",
            [assemble.TEACHER_RUN],
            assemble.run_write_teacher,
            ("record-checks-teacher.md", "summary-teacher.md"),
            teacher_summary_lines,
            lambda paths: paths.teacher_results,
            "Phase 4 Part 2, the teacher",
        )

    def reveal_fine(self) -> int:
        """Arm 5's score, once: the scoring gate, the teacher's rule holding in its committed file, the record
        checks with both Part 2 runs required, then the assembly. Prints P2 and the teacher beside it."""
        gate.check_scoring(root=self.root)
        self._refuse_unless_teacher_rule_holds("reveal-fine")
        return self._part2_reveal(
            "reveal-fine",
            [assemble.TEACHER_RUN, assemble.FINE_RUN],
            assemble.run_write_arm5,
            ("record-checks-arm5.md", "summary-arm5.md"),
            arm5_summary_lines,
            lambda paths: paths.arm5_results,
            "Phase 4 Part 2, arm 5",
        )


# --- the reveal's summary (§10.5): what he reads first ----------------------------

SUMMARY_ORDER = ("claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5", "open-base", "gpt-4")


def _pct(value: object) -> str:
    return "none" if not isinstance(value, int | float) else f"{100 * value:.1f}"


def summary_lines(results: Mapping[str, Any]) -> list[str]:
    """The summary table, read from the written results JSON: per arm, accuracy over N with its interval and
    count, the cut-off rate, cost per 1,000 judgments at the Batch price, and time; the floor; P1 and P3 with
    their wording. Markdown, for ``docs/phases/evidence/phase-3/summary.md``."""
    out = [
        f"N = {results['n']} judgments; the floor (constant per type) "
        f"{results['floor']['count']} of {results['floor']['of']} = {_pct(results['floor']['value'])}%",
        "",
        "| Arm | Accuracy over N (%) | 95% interval | Count | Cut off (%) | $ per 1,000 (Batch) | Time |",
        "|---|---|---|---|---|---|---|",
    ]
    for result_id in SUMMARY_ORDER:
        arm = results["results"].get(result_id)
        if arm is None:
            continue
        accuracy = arm["figures"]["accuracy"]
        band = accuracy["interval"]
        interval_text = "none" if band is None else f"{_pct(band['low'])} to {_pct(band['high'])}"
        cut = arm["figures"]["rates"]["cut off"]["value"]
        cost = "-" if arm["cost"] is None else arm["cost"]["batch"]["per_1000"]
        time = arm["time"]
        when = (
            "-"
            if time is None
            else f"{time['per_call_seconds']:.1f} s a call"
            if time["kind"] == "local"
            else ", ".join(f"{seconds:.0f} s" for seconds in time["batch_seconds"])
        )
        out.append(
            f"| {result_id} | {_pct(accuracy['value'])} | {interval_text} | "
            f"{accuracy['count']} of {accuracy['of']} | {_pct(cut)} | {cost} | {when} |"
        )
    out.append("")
    for primary in results["comparisons"]["primaries"]:
        result = primary["result"]
        if result is None:
            out.append(
                f"- **{primary['name']}** ({primary['a']} vs {primary['b']}): not run in this phase"
            )
            continue
        difference = result["comparison"]["difference"]
        band = difference["interval"]
        interval_text = "none" if band is None else f"{_pct(band['low'])} to {_pct(band['high'])}"
        out.append(
            f"- **{primary['name']}** ({primary['a']} minus {primary['b']}): "
            f"{_pct(difference['value'])} points, 98.3% interval {interval_text}: {result['wording']}"
        )
    return out


def _interval_text(band: Mapping[str, Any] | None) -> str:
    return "none" if band is None else f"{_pct(band['low'])} to {_pct(band['high'])}"


def _accuracy_text(name: str, results: Mapping[str, Any], result_id: str) -> str:
    accuracy = results["results"][result_id]["figures"]["accuracy"]
    return (
        f"{name} accuracy over N: {_pct(accuracy['value'])}% ({accuracy['count']} of {accuracy['of']}), "
        f"95% interval {_interval_text(accuracy['interval'])}"
    )


def teacher_summary_lines(results: Mapping[str, Any]) -> list[str]:
    """What ``reveal-teacher`` prints and writes, and nothing else: the teacher's accuracy over N with its 95%
    interval, teacher minus base with its 95% interval, and whether the rule holds (``planning/07`` §10.7).
    Never a label or a judgment, and no arm's figure but the base arm's, in the difference."""
    rule = results["comparisons"]["teacher_rule"]
    difference = rule["comparison"]["difference"]
    return [
        f"N = {results['n']} judgments",
        _accuracy_text("teacher", results, "teacher"),
        f"teacher minus base: {_pct(difference['value'])} points, "
        f"95% interval {_interval_text(difference['interval'])}",
        "the teacher-beats-base rule holds"
        if rule["holds"]
        else "the teacher-beats-base rule does not hold",
    ]


def arm5_summary_lines(results: Mapping[str, Any]) -> list[str]:
    """What ``reveal-fine`` prints and writes: P2 (arm 5 minus the base arm) at 98.3% with ``07`` §7.2's
    wording, the teacher's accuracy beside it, and the teacher against arm 5. Every other figure is in
    the file."""
    out = [f"N = {results['n']} judgments"]
    p2 = next(item for item in results["comparisons"]["primaries"] if item["name"] == "P2")
    result = p2["result"]
    if result is None:
        out.append("P2: not run")
    else:
        difference = result["comparison"]["difference"]
        out.append(
            f"P2 ({p2['a']} minus {p2['b']}): {_pct(difference['value'])} points, 98.3% interval "
            f"{_interval_text(difference['interval'])}: {result['wording']}"
        )
    out.append(_accuracy_text("teacher", results, "teacher"))
    pair = next(
        (
            item
            for item in results["comparisons"]["secondaries"]
            if (item["a"], item["b"]) == ("teacher", "open-fine-tuned")
        ),
        None,
    )
    if pair is None:
        out.append("teacher minus arm 5: not computed")
    else:
        difference = pair["difference"]
        out.append(
            f"teacher minus arm 5: {_pct(difference['value'])} points, "
            f"95% interval {_interval_text(difference['interval'])}"
        )
    return out


# --- the command that existed before step 7 ------------------------------------


def _guard_context(settings: Settings, trec_ids: frozenset[str]) -> backends.Context:
    """A ``Context`` for ``check_calls`` alone, which reads only ``trec_ids``: nothing is run or written."""
    return backends.Context(
        directory=Path(),
        settings=settings,
        trec_ids=trec_ids,
        git=GitState("0" * 40, False),
        inputs={},
    )


def measure_ollama_command(
    out: Path,
    *,
    settings_path: Path | None = None,
    model: str | None = None,
    num_predict: int | None = None,
    proof_call: str | None = None,
) -> int:
    """Phase 1's measurements, and (Phase 2 step 6, §10.3) the same on another settings file, model and reply
    cap, with an optional proof call. With no option it is what it was: the skeleton's settings, to ``out``.

    ``--proof-call`` must name a TREC 2021 call (``all_trec_calls`` is where it is looked up, and
    ``check_calls`` is run on it); anything else is refused before Ollama is asked anything. The overrides
    make a new validated ``OllamaSettings``, as ``local``'s do.
    """
    try:
        settings = load_settings(settings_path or SETTINGS)
    except (OSError, ValueError) as error:  # pydantic's ValidationError is a ValueError
        raise SetupError(
            f"cannot read the settings {settings_path or SETTINGS}: {error}"
        ) from error
    settings = Runner._overridden(settings, model, False, num_predict, None)
    backends.require_loopback(settings.ollama.host)
    try:
        calls = all_trec_calls()
        proof = None
        if proof_call is not None:
            by_id = {call.request_id: call for call in calls}
            if proof_call not in by_id:
                raise SetupError(
                    f"--proof-call {proof_call!r} is not a TREC 2021 call: nothing was sent"
                )
            proof = by_id[proof_call]
            # The TREC 2021 patient list itself, not the list of calls just built from it.
            backends.check_calls([proof], _guard_context(settings, rb.load_trec_patient_ids()))
        results = truncation.measure_ollama(
            backends.urllib_http, settings.ollama, calls, proof_call=proof
        )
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
        | bakeoff.BakeoffError
        | pilot.PilotError
        | official_settings.EvalSettingsError
        | locking.LockError
        | counting.CountTokensError
        | official_runs.OfficialError
        | lock_scoring.LockScoringError
        | probe.ProbeError
        | assemble.AssembleError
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
    measure.add_argument(
        "--settings", type=Path, default=None, help="a settings file (default: the skeleton's)"
    )
    measure.add_argument("--model", default=None, help="override the settings' model")
    measure.add_argument(
        "--num-predict", type=int, default=None, help="override the settings' num_predict"
    )
    measure.add_argument(
        "--proof-call",
        default=None,
        metavar="REQUEST_ID",
        help="after the measurements, send this one TREC 2021 call at the settings' num_ctx (§10.3)",
    )
    commands.add_parser("pick-pair", help="Draw the skeleton's pair into the settings (free)")
    commands.add_parser("pick-pilot", help="Draw the pilot's 5 calls into pilot.toml, once (free)")
    commands.add_parser(
        "pick-bakeoff", help="Draw the bake-off's 21 calls into bakeoff.toml, once (free)"
    )
    local = commands.add_parser("local", help="The local backend over the skeleton's pair (free)")
    local.add_argument(
        "--run", required=True, help="the run ID: a folder under benchmark/runs/dev/"
    )
    local.add_argument("--pairs", type=int, default=None, help="N seeded pairs (the resume test)")
    local.add_argument(
        "--settings", type=Path, default=None, help="a settings file (default: the skeleton's)"
    )
    local.add_argument(
        "--calls",
        default=None,
        help="`bakeoff` (the settings' [bakeoff]), `arm5-training` or `arm5-validation`",
    )
    local.add_argument(
        "--from",
        type=int,
        default=None,
        dest="start",
        help="start at the K-th of --calls (1-based)",
    )
    local.add_argument("--first", type=int, default=None, help="keep the first N of --calls")
    local.add_argument(
        "--parallel", type=int, default=None, help="send with P workers (and record the wall clock)"
    )
    local.add_argument("--model", default=None, help="override the settings' model for this run")
    local.add_argument(
        "--think", action="store_true", help="override the settings' think: on for this run"
    )
    local.add_argument(
        "--num-predict", type=int, default=None, help="override the settings' num_predict"
    )
    local.add_argument(
        "--presence-penalty",
        type=float,
        default=None,
        help="override the settings' presence_penalty",
    )
    summary = commands.add_parser(
        "bakeoff-summary", help="Read saved bake-off runs into a table; sends nothing (free)"
    )
    summary.add_argument("--runs", nargs="+", required=True, metavar="ID", help="the run IDs")
    summary.add_argument(
        "--compare",
        nargs=2,
        default=None,
        metavar=("LIBRARY_ID", "EXPORTED_ID"),
        help="the export's check (§8.1 step 5): two of the runs, compared",
    )
    models = commands.add_parser(
        "models-check", help="models.retrieve for the three Claude IDs (needs the key)"
    )
    models.add_argument(
        "--out",
        type=Path,
        default=None,
        help="where the record goes (default: the settings' [inputs])",
    )
    commands.add_parser(
        "count-tokens",
        help="The free token count of every test call per Claude model (his terminal; needs the key)",
    )
    for name, text in (
        ("standard", "Haiku 5.5 through the standard API (PAID)"),
        ("batch-submit", "Haiku 5.5 by Batch: submit (PAID)"),
        ("batch-collect", "Collect the Batch and record its charge (needs the key)"),
    ):
        commands.add_parser(name, help=text).add_argument("--run", required=True, help="the run ID")
    for name, text in (
        ("pilot-submit", "One pilot Batch: the next in the pilot's order only (PAID)"),
        ("pilot-collect", "Collect a pilot Batch and record its charge (needs the key)"),
    ):
        pilot_command = commands.add_parser(name, help=text)
        pilot_command.add_argument("--arm", required=True, choices=list(pilot.MODELS))
        pilot_command.add_argument("--effort", required=True, choices=list(pilot.EFFORTS))
        pilot_command.add_argument(
            "--settings", type=Path, default=None, help="default: benchmark/settings/pilot.toml"
        )
    pilot_read = commands.add_parser(
        "pilot-summary", help="Read the six pilot runs and apply the three rules (free)"
    )
    pilot_read.add_argument(
        "--write",
        action="store_true",
        help="with all six runs complete, write the summary JSON once (default: print only)",
    )
    pilot_read.add_argument(
        "--write-settings",
        action="store_true",
        help="write benchmark/settings/eval-v1.toml once, from the written summary (free)",
    )
    pilot_read.add_argument(
        "--settings", type=Path, default=None, help="default: benchmark/settings/pilot.toml"
    )
    lock_command = commands.add_parser(
        "lock", help="Every frozen file's hash, the commit and the model identities (free)"
    )
    lock_command.add_argument(
        "--write", action="store_true", help="write benchmark/lock.json, once (default: print only)"
    )
    commands.add_parser(
        "lock-check", help="The frozen files against the lock (free; in make check)"
    )
    for name, text in (
        ("official-submit", "One official Batch, in the fixed order (PAID; his terminal)"),
        ("official-collect", "Collect an official Batch and record its charge (needs the key)"),
    ):
        command = commands.add_parser(name, help=text)
        command.add_argument("--run", required=True, help="a run ID of the fixed set (§4)")
        if name == "official-submit":
            command.add_argument(
                "--part", type=int, default=None, help="1 or 2, for a run in parts"
            )
    for name, text in (
        (
            "official-local",
            "The base arm, the teacher or arm 5 (free; the gate reads Ollama live)",
        ),
        ("official-probe", "The memorization probe, after the base arm (free)"),
        ("official-status", "What a run folder holds, as counts; never a score (free)"),
    ):
        commands.add_parser(name, help=text).add_argument("--run", required=True)
    scoring = commands.add_parser("lock-scoring", help="The scoring lock (free)")
    scoring.add_argument("--write", action="store_true", help="write the next scoring lock, once")
    checks = commands.add_parser("record-checks", help="The record checks (free; never a score)")
    checks.add_argument("--write", action="store_true", help="write the evidence file, once")
    checks.add_argument(
        "--rehearsal", action="store_true", help="check the rehearsal's runs; print only"
    )
    commands.add_parser("reveal", help="Score the official runs, once (free)")
    commands.add_parser(
        "reveal-teacher",
        help="Score the teacher against the base arm and read the teacher-beats-base rule, once (free)",
    )
    commands.add_parser(
        "reveal-fine", help="Score arm 5, once, after the teacher's rule holds (free)"
    )
    official = commands.add_parser(
        "official", help="The official arms' dry run: the gate and the 210 calls; sends nothing"
    )
    official.add_argument("--arm", required=True, choices=list(gate.ARMS))
    official.add_argument(
        "--dry-run", action="store_true", help="the gate and the 210 calls; sends nothing"
    )
    args, extra = parser.parse_known_args(argv)
    try:
        if extra:
            parser.error(f"unrecognized arguments: {' '.join(extra)}")
        if args.command == "official":  # without --dry-run it is refused before anything is read
            return (runner or Runner()).official(args.arm, args.dry_run)
        if args.command == "measure-ollama":
            return measure_ollama_command(
                args.out,
                settings_path=args.settings,
                model=args.model,
                num_predict=args.num_predict,
                proof_call=args.proof_call,
            )
        runner = runner or Runner()
        if args.command == "lock":
            return runner.lock(args.write)
        if args.command == "lock-check":
            return runner.lock_check()
        if args.command == "pick-pair":
            return runner.pick_pair()
        if args.command == "pick-bakeoff":
            return runner.pick_bakeoff()
        if args.command == "pick-pilot":
            return runner.pick_pilot()
        if args.command == "pilot-submit":
            return runner.pilot_submit(args.arm, args.effort, args.settings)
        if args.command == "pilot-collect":
            return runner.pilot_collect(args.arm, args.effort, args.settings)
        if args.command == "pilot-summary":
            if args.write_settings:
                if args.write:
                    parser.error(
                        "--write and --write-settings are separate steps: run --write first"
                    )
                return runner.pilot_write_settings(args.settings)
            return runner.pilot_summary(args.write, args.settings)
        if args.command == "local":
            return runner.local(
                args.run,
                args.pairs,
                settings=args.settings,
                calls=args.calls,
                first=args.first,
                model=args.model,
                think=args.think,
                num_predict=args.num_predict,
                presence_penalty=args.presence_penalty,
                start=args.start,
                parallel=args.parallel,
            )
        if args.command == "bakeoff-summary":
            return runner.bakeoff_summary(args.runs, args.compare)
        if args.command == "models-check":
            if args.out is not None:
                runner.models_check_out = args.out
            return runner.models_check()
        if args.command == "official-submit":
            return runner.official_submit(args.run, args.part)
        if args.command == "official-collect":
            return runner.official_collect(args.run)
        if args.command == "official-local":
            return runner.official_local(args.run)
        if args.command == "official-probe":
            return runner.official_probe(args.run)
        if args.command == "official-status":
            return runner.official_status(args.run)
        if args.command == "lock-scoring":
            return runner.lock_scoring(args.write)
        if args.command == "record-checks":
            return runner.record_checks(args.write, args.rehearsal)
        if args.command == "reveal":
            return runner.reveal()
        if args.command == "reveal-teacher":
            return runner.reveal_teacher()
        if args.command == "reveal-fine":
            return runner.reveal_fine()
        if args.command == "count-tokens":
            return runner.count_tokens()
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
