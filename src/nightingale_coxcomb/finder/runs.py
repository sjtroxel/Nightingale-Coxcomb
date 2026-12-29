"""A run of the plain words: its folder, and what its saved replies come to (§9.6).

``demo/finder/runs/<run-id>/`` holds, everything written once: ``run.json`` (the kind, the trials, and how the
writer was asked); ``read.json`` (how the reader was, pinned at its first send); and each Batch's files, which
``demo/batchfiles.py`` reads. This module only reads. ``run.py`` writes and spends.

**What a run may name.** A development run takes Phase 5's eight development trials and no others, and no flag
changes that: the 32 trials beside the stories are kept unseen for the rehearsal (§9.4). The build takes the
trials that ``build.py`` names. Which trials are Phase 5's, and what kind of line each of theirs is, comes
from ``demo/roles.json``, the one file read outside ``demo/finder/``.
"""

from __future__ import annotations

import json
import tomllib
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from nightingale_coxcomb import __version__ as PACKAGE_VERSION
from nightingale_coxcomb.demo import DEMO_DIR, batchfiles, roles, splitter
from nightingale_coxcomb.demo.batchfiles import RunError, exactly, load
from nightingale_coxcomb.demo.requests import Call, Prompt
from nightingale_coxcomb.finder import lock, plain, rehearsal, snapshot
from nightingale_coxcomb.finder.plain import GAPS, READ, WRITE, Setting, Trial
from nightingale_coxcomb.instrument.request_body import body_sha256

SCHEMA_VERSION = 1
LEDGER_LINE = "8"  # planning/03 §4
DEVELOPMENT = "development"
REHEARSAL = "rehearsal"  # the 32 trials beside the stories, once, under the lock (§9.4)
BUILD = "build"  # what the pages show: the trials of ``build.py``, under a lock whose rehearsal met the bar
# A spent rehearsal's words, read again with other prompts. It is practice and can meet no bar.
PRACTICE = "practice"
RUN_KINDS = (DEVELOPMENT, REHEARSAL, PRACTICE, BUILD)
MODELS: Mapping[str, str] = {
    WRITE: "claude-haiku-5-5",
    GAPS: "claude-haiku-5-5",
    READ: "claude-sonnet-5-6",
}
PIN_FILES: Mapping[str, str] = {stage: f"{stage}.json" for stage in plain.READERS}

RUN_KEYS = (
    "schema_version",
    "run_id",
    "kind",
    "trials",
    "snapshot_date",
    "writer",
    "package_version",
    "git_commit",
    "git_clean",
    "date",
)
SETTING_KEYS = ("model", "effort", "max_tokens", "prompt")
# The later rehearsals' trials, and what kind each of their lines is. The last one's are still to be tried.
KINDS = ("kinds-2.json", "kinds-3.json", "kinds-4.json", "kinds-5.json")
WORDS_FROM = "words-from.json"  # the run whose written words this one reads again
TAKEN = "taken.json"  # a build's: the rehearsal that passed, and the runs whose work is not paid for again
TAKEN_KEYS = ("schema_version", "passed", "read_in", "written_in")
EXTRA_FILES = ("run.json", *PIN_FILES.values(), WORDS_FROM, TAKEN, lock.NAME, rehearsal.PLANTED)
MAY_DIFFER = ("package_version", "git_commit", "git_clean", "date")

# Phase 5's roles, as the kinds of ``plain.py``.
_KIND_OF = {roles.REQUIREMENT: plain.RULE}


@dataclass(frozen=True)
class Known:
    """Phase 5's reading of its own trials: which are for development, and each line's kind."""

    development: tuple[str, ...]
    listed: Mapping[str, Mapping[int, str]]  # only the lines that differ from the default
    fresh: tuple[str, ...] = ()  # the newest rehearsal's, drawn by seed (``KINDS``)
    spent: tuple[str, ...] = ()  # an earlier drawn rehearsal's

    @property
    def beside_stories(self) -> tuple[str, ...]:
        return tuple(
            sorted(set(self.listed) - set(self.development) - set(self.fresh) - set(self.spent))
        )

    @property
    def to_rehearse(self) -> tuple[str, ...]:
        """The trials set aside for the next one: the newest drawn, or at first those beside the stories."""
        return self.fresh or self.beside_stories

    def kind(self, nct_id: str, line: plain.Line) -> str:
        role = self.listed[nct_id].get(line.position)
        if role is not None:
            return _KIND_OF.get(role, role)
        return "introduction" if line.kind == splitter.LEAD_IN else plain.RULE


def load_known(path: Path, kinds: Sequence[Path] = ()) -> Known:
    """``path`` is Phase 5's file; ``kinds`` the later rehearsals', oldest first. A missing one is
    passed over."""
    try:
        trials = json.loads(path.read_bytes())["trials"]
        development = tuple(
            sorted(n for n, trial in trials.items() if trial["use"] == roles.DEVELOPMENT)
        )
        fresh: dict[str, Any] = {}
        spent: list[str] = []
        for path in kinds:
            if not path.is_file():
                continue
            spent += fresh
            fresh = json.loads(path.read_bytes())["trials"]
            if both := sorted(set(fresh) & set(trials)):
                raise RunError(f"{path}: {both[0]} was read before")
            trials = trials | fresh
        listed = {
            n: {line["position"]: line["role"] for line in trial["lines"]}
            for n, trial in trials.items()
        }
        return Known(development, listed, tuple(sorted(fresh)), tuple(sorted(spent)))
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        raise RunError(f"{path}: cannot be read ({type(error).__name__})") from error


@dataclass(frozen=True)
class Inputs:
    snapshot_date: str
    trials: Mapping[str, Trial]
    known: Known


def load_inputs(finder_dir: Path, nct_ids: Sequence[str], demo_dir: Path = DEMO_DIR) -> Inputs:
    """The named trials, from the newest snapshot and the files cut from it."""
    found = snapshot.load(snapshot.latest(finder_dir / "snapshot"))
    missing = sorted(set(nct_ids) - set(found.studies))
    if missing:
        raise RunError(f"{missing[0]} is not in the finder's snapshot")
    return Inputs(
        found.date,
        {n: plain.load_trial(finder_dir / "trials", found.studies[n], n) for n in nct_ids},
        load_known(demo_dir / "roles.json", [finder_dir / name for name in KINDS]),
    )


def check_trials(kind: str, nct_ids: Sequence[str], known: Known) -> tuple[str, ...]:
    if kind not in (DEVELOPMENT, REHEARSAL):
        raise RunError(f"a new run needs --kind, {DEVELOPMENT} or {REHEARSAL}")
    listed = tuple(sorted(nct_ids))
    if not listed or len(set(listed)) != len(listed):
        raise RunError("a run needs at least one trial, and each only once")
    if kind == REHEARSAL:
        if listed != known.to_rehearse:
            raise RunError(
                f"a rehearsal takes exactly the {len(known.to_rehearse)} trials set aside for it"
            )
        return listed
    if other := sorted(set(listed) - set(known.development)):
        raise RunError(f"a development run takes development trials only; {other[0]} is not one")
    return listed


def setting_record(setting: Setting, prompt: Prompt) -> dict[str, Any]:
    return {
        "model": setting.model,
        "effort": setting.effort,
        "max_tokens": setting.max_tokens,
        "prompt": {"version": prompt.version, "sha256": prompt.sha256},
        **({"cache": True} if setting.cache else {}),
    }


def run_record(
    *,
    run_id: str,
    kind: str,
    inputs: Inputs,
    writer: Mapping[str, Any],
    git_commit: str,
    git_clean: bool,
    date: str,
) -> dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION,
        "run_id": run_id,
        "kind": kind,
        "trials": {n: trial.sha256 for n, trial in sorted(inputs.trials.items())},
        "snapshot_date": inputs.snapshot_date,
        "writer": dict(writer),
        "package_version": PACKAGE_VERSION,
        "git_commit": git_commit,
        "git_clean": git_clean,
        "date": date,
    }


def differences(saved: Mapping[str, Any], built: Mapping[str, Any]) -> list[str]:
    return [key for key in RUN_KEYS if key not in MAY_DIFFER and saved[key] != built[key]]


def _setting(value: Any, stage: str, where: str) -> dict[str, Any]:
    caches = isinstance(value, dict) and value.get("cache") is True
    found = exactly(value, (*SETTING_KEYS, "cache") if caches else SETTING_KEYS, where)
    exactly(found["prompt"], ("version", "sha256"), f"{where}: prompt")
    if found["model"] != MODELS[stage]:
        raise RunError(f"{where}: `model` is not the {stage} stage's")
    return found


def load_run(folder: Path) -> dict[str, Any]:
    path = folder / "run.json"
    if not path.is_file():
        raise RunError(f"{folder}: there is no run.json, so no run here")
    record = exactly(load(path), RUN_KEYS, str(path))
    if (
        record["schema_version"] != SCHEMA_VERSION
        or record["run_id"] != folder.name
        or record["kind"] not in RUN_KINDS
        or not isinstance(record["trials"], dict)
    ):
        raise RunError(f"{path}: a field is wrong")
    _setting(record["writer"], WRITE, f"{path}: writer")
    return record


def load_reader(folder: Path, stage: str) -> dict[str, Any] | None:
    path = folder / PIN_FILES[stage]
    if not path.exists():
        return None
    record = exactly(load(path), ("schema_version", "reader"), str(path))
    return _setting(record["reader"], stage, f"{path}: reader")


def check_folder(folder: Path) -> None:
    """Every file parses, bodies match their hashes and replies match the Batch's IDs; nothing extra."""
    for path in sorted(folder.iterdir()):
        found = batchfiles.STAGE_FILE.fullmatch(path.name)
        ours = found is not None and found[1] in plain.STAGES
        if path.name not in EXTRA_FILES and not ours:
            raise RunError(f"{path}: not a file of a run")
    load_run(folder)
    for stage in plain.READERS:
        load_reader(folder, stage)
    for stage in plain.STAGES:
        batchfiles.read_stage(folder, stage)
    if (load_run(folder)["kind"] == BUILD) != (load_taken(folder) is not None):
        raise RunError(f"{folder}: a build has a {TAKEN}, and no other run does")
    if (source := words_from(folder)) is not None:
        for name, body in written_files(folder.parent / source).items():
            if not (folder / name).is_file() or (folder / name).read_bytes() != body:
                raise RunError(f"{folder}: its {name} is not {source}'s")


def words_from(folder: Path) -> str | None:
    path = folder / WORDS_FROM
    if not path.exists():
        return None
    return str(exactly(load(path), ("schema_version", "run"), str(path))["run"])


def load_taken(folder: Path) -> dict[str, Any] | None:
    path = folder / TAKEN
    return exactly(load(path), TAKEN_KEYS, str(path)) if path.exists() else None


def taken_record(finder_dir: Path, passed: str, calls: Sequence[Call]) -> dict[str, Any]:
    """What a build takes from earlier runs, pinned at its first send."""
    holding = [
        path.parent.name
        for path in sorted((finder_dir / "runs").glob("*/run.json"))
        if answers(finder_dir, [path.parent.name], calls)
    ]
    return {
        "schema_version": SCHEMA_VERSION,
        "passed": passed,
        "read_in": same_runs(finder_dir, passed),
        "written_in": holding,
    }


def answers(
    finder_dir: Path, names: Sequence[str], calls: Sequence[Call]
) -> dict[str, Mapping[str, Any]]:
    """The writer's saved replies in these runs to the very requests these calls are, byte for byte.

    The first run named wins. What the reply says plays no part, so a poor one is not quietly asked again."""
    wanted = {call.request_id: body_sha256(call.body) for call in calls}
    found: dict[str, Mapping[str, Any]] = {}
    for name in names:
        state = stage_of(finder_dir / "runs" / name, WRITE)
        for batch in state.batches:
            for request_id, entry in batch.requests.items():
                if wanted.get(request_id) == entry["sha256"] and request_id in state.replies:
                    found.setdefault(request_id, state.replies[request_id])
    return found


def stage_of(folder: Path, stage: str) -> batchfiles.Stage:
    return batchfiles.stage_state(folder, stage)


def written_files(folder: Path) -> dict[str, bytes]:
    """The writer's Batches, as they were saved."""
    return {path.name: path.read_bytes() for path in sorted(folder.glob(f"{WRITE}-*"))}


def pinned(prompts: Path, stage: str, record: Mapping[str, Any]) -> tuple[Prompt, Setting]:
    prompt = plain.load_prompt(prompts, stage, record["prompt"]["version"])
    if prompt.sha256 != record["prompt"]["sha256"]:
        raise RunError(f"prompt {prompt.version} has changed since the run pinned it")
    return prompt, Setting(
        record["model"], record["effort"], record["max_tokens"], record.get("cache", False)
    )


def write_calls(inputs: Inputs, prompt: Prompt, setting: Setting) -> list[Call]:
    return [
        call
        for trial in inputs.trials.values()
        for call in plain.write_calls(trial, prompt, setting)
    ]


def generation_of(folder: Path, writer: Prompt) -> int:
    """Which of ``plain.py``'s checks a run's words are held to."""
    named = None
    if (path := folder / lock.NAME).is_file():
        named = tomllib.loads(path.read_text(encoding="utf-8")).get("checks_generation")
    return int(writer.version.rpartition("-v")[2]) if named is None else int(named)


def same_runs(finder_dir: Path, run_id: str) -> list[str]:
    """This rehearsal, and any other whose lock names the same prompts, models and settings. Only checks in
    code may differ, and those are run again over the saved words. One that was never read does not count."""

    def stages(folder: Path) -> dict[str, Any]:
        named = tomllib.loads((folder / lock.NAME).read_text(encoding="utf-8"))
        return {stage: named.get(stage) for stage in plain.STAGES}

    own = stages(finder_dir / "runs" / run_id)
    return [
        path.parent.name
        for path in sorted((finder_dir / "runs").glob(f"*/{lock.NAME}"))
        if load_run(path.parent)["kind"] == REHEARSAL
        and stages(path.parent) == own
        and all((path.parent / name).is_file() for name in PIN_FILES.values())
    ]


def same_words(finder_dir: Path, run_id: str) -> frozenset[str]:
    """The trials whose words were written and read exactly as this rehearsal's were (``same_runs``)."""
    return frozenset(
        nct_id
        for name in same_runs(finder_dir, run_id)
        for nct_id in load_run(finder_dir / "runs" / name)["trials"]
    )


def built(finder_dir: Path) -> frozenset[str]:
    """The trials of every build so far. One that stopped partway is finished by its own name."""
    return frozenset(
        nct_id
        for path in sorted((finder_dir / "runs").glob("*/run.json"))
        if (run := load_run(path.parent))["kind"] == BUILD
        for nct_id in run["trials"]
    )


@dataclass
class Evaluation:
    """A run's saved replies, checked. A trial is in ``written`` once all of its lists have an outcome."""

    run: Mapping[str, Any]
    inputs: Inputs
    write_calls: list[Call]
    write_stage: batchfiles.Stage
    whole: dict[str, plain.WriteResult] = field(default_factory=dict)  # by request ID
    written: dict[str, dict[int, plain.Written]] = field(default_factory=dict)
    gaps_reader: Mapping[str, Any] | None = None
    gaps_calls: list[Call] = field(default_factory=list)
    gaps_stage: batchfiles.Stage = field(default_factory=lambda: batchfiles.Stage([]))
    gaps: dict[str, dict[int, plain.Gap]] = field(default_factory=dict)
    reader: Mapping[str, Any] | None = None
    read_calls: list[Call] = field(default_factory=list)
    read_stage: batchfiles.Stage = field(default_factory=lambda: batchfiles.Stage([]))
    read: dict[str, plain.ReadResult] = field(default_factory=dict)
    plants: list[rehearsal.Plant] = field(default_factory=list)

    def stage(self, name: str) -> batchfiles.Stage:
        return {WRITE: self.write_stage, GAPS: self.gaps_stage, READ: self.read_stage}[name]

    def shown(self, nct_id: str, position: int) -> bool:
        """Its words passed the code, the trial was read, and no reader found anything serious.

        The second reader counts from its first Batch on: a run made before there was one had none."""
        words = self.written.get(nct_id, {}).get(position)
        read = self.read.get(nct_id)
        return (
            words is not None
            and words.shown_to_reader
            and (nct_id, position) not in {plant.key for plant in self.plants}
            and not self.missing(nct_id, position)
            and not self.kept_back(nct_id, position)
            and not self.gap_withholds(nct_id, position)
            and read is not None
            and read.failure is None
            and not read.serious(position)
        )

    def missing(self, nct_id: str, position: int) -> tuple[str, ...]:
        """What code finds gone from the words the readers were sent, planted mistakes included."""
        sent = rehearsal.plant(self.written, self.plants)
        line = next(x for x in self.inputs.trials[nct_id].lines if x.position == position)
        return plain.missing(line, sent[nct_id][position])

    def kept_back(self, nct_id: str, position: int) -> bool:
        """Whether code finds that the line is one nobody can explain: its list turns it round, or it only
        names a topic."""
        trial = self.inputs.trials[nct_id]
        line = next(x for x in trial.lines if x.position == position)
        return plain.kept_back(trial, line, self.written[nct_id][position])

    def gap_withholds(self, nct_id: str, position: int) -> bool:
        if self.gaps_reader is None:
            return False
        gap = self.gaps.get(nct_id, {}).get(position)
        return gap is None or gap.withholds

    def reader_calls(self, stage: str, prompt: Prompt, setting: Setting) -> list[Call]:
        return (
            self.build_gaps_calls(prompt, setting)
            if stage == GAPS
            else self.build_read_calls(prompt, setting)
        )

    def build_gaps_calls(self, prompt: Prompt, setting: Setting) -> list[Call]:
        sent = rehearsal.plant(self.written, self.plants)
        return [
            call
            for n in self.inputs.trials
            if n in sent
            for call in plain.gaps_calls(self.inputs.trials[n], sent[n], prompt, setting)
        ]

    def build_read_calls(self, prompt: Prompt, setting: Setting) -> list[Call]:
        """One call for each trial that is written, in the run's order."""
        sent = rehearsal.plant(self.written, self.plants)
        built = (
            plain.read_call(self.inputs.trials[n], sent[n], prompt, setting)
            for n in self.inputs.trials
            if n in sent
        )
        return [call for call in built if call is not None]


def evaluate(finder_dir: Path, folder: Path, inputs: Inputs) -> Evaluation:
    """Read a run, check it against these inputs, and check every reply it has."""
    run = load_run(folder)
    built = run_record(
        run_id=run["run_id"],
        kind=run["kind"],
        inputs=inputs,
        writer=run["writer"],
        git_commit=run["git_commit"],
        git_clean=run["git_clean"],
        date=run["date"],
    )
    if changed := differences(run, built):
        raise RunError(f"run {run['run_id']}: these no longer match what run.json pins: {changed}")
    prompts = finder_dir / "prompts"
    prompt, setting = pinned(prompts, WRITE, run["writer"])
    calls = write_calls(inputs, prompt, setting)
    state = batchfiles.stage_state(folder, WRITE)
    batchfiles.verify_sent(state, calls)
    if run["kind"] == BUILD:
        taken = load_taken(folder)
        if taken is None:
            raise RunError(f"{folder}: a build with no {TAKEN}")
        for request_id, reply in answers(finder_dir, taken["written_in"], calls).items():
            state.replies.setdefault(request_id, reply)
    found = Evaluation(run, inputs, calls, state)
    generation = generation_of(folder, prompt)
    for nct_id, trial in inputs.trials.items():
        own = [call for call in calls if call.nct_id == nct_id]
        lines: dict[int, plain.Written] = {}
        for call in own:
            if state.final(call.request_id):
                result = plain.check_written(
                    trial, call, state.replies.get(call.request_id), setting.model, generation
                )
                found.whole[call.request_id] = result
                lines |= result.lines
        if own and all(state.final(call.request_id) for call in own):
            found.written[nct_id] = lines

    if (planted := folder / rehearsal.PLANTED).exists():
        found.plants = rehearsal.load_planted(planted, run["run_id"], run["kind"] == REHEARSAL)
    _read_gaps(found, prompts, folder)
    found.reader = load_reader(folder, READ)
    found.read_stage = batchfiles.stage_state(folder, READ)
    if found.reader is None:
        if found.read_stage.batches:
            raise RunError(f"run {run['run_id']}: has a read Batch and no read.json")
        return found
    prompt, setting = pinned(prompts, READ, found.reader)
    found.read_calls = found.build_read_calls(prompt, setting)
    batchfiles.verify_sent(found.read_stage, found.read_calls)
    for call in found.read_calls:
        if found.read_stage.final(call.request_id):
            found.read[call.nct_id] = plain.check_read(
                call,
                found.read_stage.replies.get(call.request_id),
                setting.model,
                prompt.version,
            )
    return found


def _read_gaps(found: Evaluation, prompts: Path, folder: Path) -> None:
    """The second reader's Batches, checked as the first reader's are."""
    found.gaps_reader = load_reader(folder, GAPS)
    found.gaps_stage = batchfiles.stage_state(folder, GAPS)
    if found.gaps_reader is None:
        if found.gaps_stage.batches:
            raise RunError(f"run {found.run['run_id']}: has a gaps Batch and no gaps.json")
        return
    prompt, setting = pinned(prompts, GAPS, found.gaps_reader)
    found.gaps_calls = found.build_gaps_calls(prompt, setting)
    batchfiles.verify_sent(found.gaps_stage, found.gaps_calls)
    for call in found.gaps_calls:
        if found.gaps_stage.final(call.request_id):
            reply = found.gaps_stage.replies.get(call.request_id)
            lines = plain.check_gaps(call, reply, setting.model)
            found.gaps.setdefault(call.nct_id, {}).update(lines)
