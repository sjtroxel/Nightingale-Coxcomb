"""A demo run's folder, read and checked, and what its saved replies come to (Part B doc §10.1).

``demo/runs/<run-id>/`` holds, everything written once:

- ``run.json``: the kind, model, settings, trials and the hashes of what was read;
- ``explanations.json``: the explanation prompt, pinned at its stage's first send;
- per Batch, ``<stage>-<n>.requests.json`` (the bodies, before the send), ``.batch.json`` (the Batch's ID),
  ``.replies.jsonl`` (as returned) and ``.collected.json`` (what became of each request).

This module only reads, through ``batchfiles.py``; ``run.py`` writes and spends. A file that is missing,
extra or malformed is refused, never read as "nothing there".
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from nightingale_coxcomb import __version__ as PACKAGE_VERSION
from nightingale_coxcomb.demo import explanations, judgments, requests, roles
from nightingale_coxcomb.demo.batchfiles import (
    SCHEMA_VERSION,
    STAGE_FILE,
    Stage,
    exactly,
    folder_of,
    load,
    read_stage,
    stage_state,
    verify_sent,
)
from nightingale_coxcomb.demo.batchfiles import RunError as RunError
from nightingale_coxcomb.demo.inputs import Inputs

DEVELOPMENT = "development"
REHEARSAL = "rehearsal"
BUILD = "build"
REHEARSAL_TRIALS = ("NCT02013336", "NCT07087002")

RUN_KEYS = (
    "schema_version",
    "run_id",
    "kind",
    "model",
    "effort",
    "max_tokens",
    "judgment_prompt",
    "trials",
    "roles_sha256",
    "stories",
    "splits",
    "package_version",
    "git_commit",
    "git_clean",
    "date",
)
# A later command rebuilds run.json and refuses any difference but these.
# The version is history, like the commit: what was sent is compared byte for byte (``verify_sent``), so a run
# made by an earlier release still reads (found 2026-12-23, when 0.5.0 could not read ``build-1``).
MAY_DIFFER = ("git_commit", "git_clean", "date", "package_version")


@dataclass(frozen=True)
class Kind:
    name: str
    model: str
    line: str  # the ledger's line


KINDS: Mapping[str, Kind] = {
    DEVELOPMENT: Kind(DEVELOPMENT, "claude-haiku-5-5", "5"),
    REHEARSAL: Kind(REHEARSAL, "claude-sonnet-5-5", "6"),
    BUILD: Kind(BUILD, "claude-sonnet-5-5", "6"),
}


def run_folder(demo_dir: Path, run_id: str) -> Path:
    return folder_of(demo_dir / "runs", run_id)


def to_build(inputs: Inputs) -> tuple[str, ...]:
    """The shown trials, less those an earlier draw's build explained."""
    shown = {n for n, t in inputs.trials.items() if t.use == roles.SHOWN}
    return tuple(sorted(shown - inputs.carried))


def check_trials(kind: str, trials: Sequence[str], inputs: Inputs) -> tuple[str, ...]:
    """The kind's trials, in order. A development run takes development trials only; no flag changes that."""
    listed = tuple(sorted(trials))
    if len(set(listed)) != len(listed):
        raise RunError("a trial is named twice")
    development = sorted(n for n, t in inputs.trials.items() if t.use == roles.DEVELOPMENT)
    shown = to_build(inputs)
    if kind == DEVELOPMENT:
        other = sorted(set(listed) - set(development))
        if other or not listed:
            raise RunError(
                f"a development run takes development trials only; {other[0] if other else 'none'} "
                "is not one"
            )
    elif kind == REHEARSAL:
        if listed != REHEARSAL_TRIALS:
            raise RunError(f"a rehearsal takes exactly {', '.join(REHEARSAL_TRIALS)}")
    elif kind == BUILD:
        if listed != shown:
            raise RunError(
                f"a build takes exactly the {len(shown)} shown trials that no earlier build explained"
            )
    else:
        raise RunError(f"no run kind {kind!r}")
    return listed


def default_trials(kind: str, inputs: Inputs) -> tuple[str, ...]:
    if kind == REHEARSAL:
        return REHEARSAL_TRIALS
    if kind == BUILD:
        return to_build(inputs)
    return tuple(sorted(n for n, t in inputs.trials.items() if t.use == roles.DEVELOPMENT))


def run_record(
    *,
    run_id: str,
    kind: str,
    effort: str,
    max_tokens: Mapping[str, int],
    judgment_prompt: requests.Prompt,
    trials: Sequence[str],
    inputs: Inputs,
    git_commit: str,
    git_clean: bool,
    date: str,
) -> dict[str, Any]:
    named = check_trials(kind, trials, inputs)
    for stage in requests.STAGES:
        value = max_tokens.get(stage)
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
            raise RunError(f"max_tokens for the {stage} stage must be a positive whole number")
    if effort not in requests.EFFORTS:
        raise RunError(f"effort must be one of {requests.EFFORTS}, not {effort!r}")
    stories = sorted({inputs.trials[n].story_id for n in named})
    return {
        "schema_version": SCHEMA_VERSION,
        "run_id": run_id,
        "kind": kind,
        "model": KINDS[kind].model,
        "effort": effort,
        "max_tokens": {stage: max_tokens[stage] for stage in requests.STAGES},
        "judgment_prompt": {
            "version": judgment_prompt.version,
            "sha256": judgment_prompt.sha256,
        },
        "trials": list(named),
        "roles_sha256": inputs.roles.sha256,
        "stories": {story: inputs.stories[story].sha256 for story in stories},
        "splits": {n: inputs.trials[n].split_sha256 for n in named},
        "package_version": PACKAGE_VERSION,
        "git_commit": git_commit,
        "git_clean": git_clean,
        "date": date,
    }


def differences(saved: Mapping[str, Any], built: Mapping[str, Any]) -> list[str]:
    return [key for key in RUN_KEYS if key not in MAY_DIFFER and saved[key] != built[key]]


# --- reading files ----------------------------------------------------------------------


def load_run(folder: Path) -> dict[str, Any]:
    path = folder / "run.json"
    if not path.is_file():
        raise RunError(f"{folder}: there is no run.json, so no run here")
    record = exactly(load(path), RUN_KEYS, str(path))
    kind = record["kind"]
    if kind not in KINDS or record["model"] != KINDS[kind].model:
        raise RunError(f"{path}: `kind` and `model` are not one of the three runs")
    if record["run_id"] != folder.name or record["schema_version"] != SCHEMA_VERSION:
        raise RunError(f"{path}: `run_id` or `schema_version` is wrong")
    prompt = record["judgment_prompt"]
    exactly(prompt, ("version", "sha256"), f"{path}: judgment_prompt")
    exactly(record["max_tokens"], requests.STAGES, f"{path}: max_tokens")
    if not isinstance(record["trials"], list):
        raise RunError(f"{path}: `trials` is not a list")
    return record


def load_explanation_pin(folder: Path) -> dict[str, str] | None:
    path = folder / "explanations.json"
    if not path.exists():
        return None
    record = exactly(load(path), ("schema_version", "prompt"), str(path))
    pin = exactly(record["prompt"], ("version", "sha256"), f"{path}: prompt")
    return {"version": str(pin["version"]), "sha256": str(pin["sha256"])}


def check_folder(folder: Path) -> None:
    """Every file parses, bodies match their hashes and replies match the Batch's IDs; nothing extra."""
    for path in sorted(folder.iterdir()):
        found = STAGE_FILE.fullmatch(path.name)
        ours = found is not None and found[1] in requests.STAGES
        if path.name not in ("run.json", "explanations.json") and not ours:
            raise RunError(f"{path}: not a file of a run")
    load_run(folder)
    load_explanation_pin(folder)
    for stage in requests.STAGES:
        read_stage(folder, stage)


# --- the calls, and what the replies come to --------------------------------------------


def prompt_of(demo_dir: Path, stage: str, pin: Mapping[str, str]) -> requests.Prompt:
    prompt = requests.load_prompt(demo_dir, stage, pin["version"])
    if prompt.sha256 != pin["sha256"]:
        raise RunError(f"prompt {stage}-{pin['version']} has changed since the run pinned it")
    return prompt


def judgment_calls(
    run: Mapping[str, Any], inputs: Inputs, prompt: requests.Prompt
) -> list[requests.Call]:
    built: list[requests.Call] = []
    for nct_id in run["trials"]:
        trial, info = inputs.trials[nct_id], inputs.info[nct_id]
        built += requests.judgment_calls(
            trial=trial,
            title=info.title,
            conditions=info.conditions,
            sentences=inputs.stories[trial.story_id].sentences,
            prompt=prompt,
            model=run["model"],
            effort=run["effort"],
            max_tokens=run["max_tokens"][requests.JUDGMENT],
        )
    return built


def sources_of(trial: roles.Trial, line: roles.Line, story: Sequence[str]) -> list[str]:
    """What an explanation was given: its numbers may come from these."""
    return [line.text, *requests.above(trial, line), *story]


def explanation_calls(
    run: Mapping[str, Any],
    inputs: Inputs,
    results: Mapping[str, Mapping[int, judgments.Judged]],
    prompt: requests.Prompt,
) -> list[requests.Call]:
    """One call for each line whose judgment passed, in the trial's order."""
    built: list[requests.Call] = []
    for nct_id in run["trials"]:
        trial = inputs.trials[nct_id]
        sentences = inputs.stories[trial.story_id].sentences
        for line in trial.lines:
            result = results[nct_id].get(line.position)
            if result is None or not result.passed:
                continue
            assert result.label is not None  # a passed line has one
            built.append(
                requests.explanation_call(
                    trial=trial,
                    line=line,
                    label=result.label,
                    cited=[sentences[i] for i in result.sentences],
                    timing=result.timing,
                    option=result.option,
                    story=sentences,
                    prompt=prompt,
                    model=run["model"],
                    effort=run["effort"],
                    max_tokens=run["max_tokens"][requests.EXPLANATION],
                    # Only a build sends enough of these for caching to pay (Part B doc §10.5).
                    cache=run["kind"] == BUILD,
                )
            )
    return built


@dataclass
class Evaluation:
    """A run's saved replies, checked. A request with no final outcome yet is in ``pending``."""

    run: Mapping[str, Any]
    inputs: Inputs
    judgment_calls: list[requests.Call]
    judgment_stage: Stage
    results: dict[str, dict[int, judgments.Judged]]
    whole: list[tuple[requests.Call, judgments.CallResult]]
    explanation_pin: Mapping[str, str] | None
    explanation_calls: list[requests.Call]
    explanation_stage: Stage
    explained: dict[str, dict[int, explanations.Explained]]

    @property
    def judgments_final(self) -> bool:
        return all(self.judgment_stage.final(c.request_id) for c in self.judgment_calls)

    @property
    def complete(self) -> bool:
        return (
            self.judgments_final
            and (self.explanation_pin is not None or not self.explanation_calls)
            and all(self.explanation_stage.final(c.request_id) for c in self.explanation_calls)
        )


def evaluate(demo_dir: Path, run_id: str, inputs: Inputs) -> Evaluation:
    """Read a run, check it against these inputs, and check every reply it has."""
    folder = run_folder(demo_dir, run_id)
    run = load_run(folder)
    prompt = prompt_of(demo_dir, requests.JUDGMENT, run["judgment_prompt"])
    built = run_record(
        run_id=run_id,
        kind=run["kind"],
        effort=run["effort"],
        max_tokens=run["max_tokens"],
        judgment_prompt=prompt,
        trials=run["trials"],
        inputs=inputs,
        git_commit=run["git_commit"],
        git_clean=run["git_clean"],
        date=run["date"],
    )
    if changed := differences(run, built):
        raise RunError(f"run {run_id}: these no longer match what run.json pins: {changed}")
    calls = judgment_calls(run, inputs, prompt)
    state = stage_state(folder, requests.JUDGMENT)
    verify_sent(state, calls)

    results: dict[str, dict[int, judgments.Judged]] = {}
    whole: list[tuple[requests.Call, judgments.CallResult]] = []
    for nct_id in run["trials"]:
        trial = inputs.trials[nct_id]
        final = [c for c in calls if c.nct_id == nct_id and state.final(c.request_id)]
        length = len(inputs.stories[trial.story_id].sentences)
        replies = {c.request_id: state.replies.get(c.request_id) for c in final}
        found, checked = judgments.trial_results(trial, final, replies, length)
        results[nct_id] = found
        whole += list(zip(final, checked, strict=True))

    pin = load_explanation_pin(folder)
    explanation_state = stage_state(folder, requests.EXPLANATION)
    built_explanations: list[requests.Call] = []
    explained: dict[str, dict[int, explanations.Explained]] = {n: {} for n in run["trials"]}
    if all(state.final(c.request_id) for c in calls) and pin is not None:
        explanation_prompt = prompt_of(demo_dir, requests.EXPLANATION, pin)
        built_explanations = explanation_calls(run, inputs, results, explanation_prompt)
        verify_sent(explanation_state, built_explanations)
        for call in built_explanations:
            if not explanation_state.final(call.request_id):
                continue
            trial = inputs.trials[call.nct_id]
            line = trial.line(call.positions[0])
            sentences = inputs.stories[trial.story_id].sentences
            result = results[call.nct_id][line.position]
            assert result.label is not None
            explained[call.nct_id][line.position] = explanations.check_explanation(
                position=line.position,
                reply=explanation_state.replies.get(call.request_id),
                model=run["model"],
                label=result.label,
                timing=result.timing,
                sources=sources_of(trial, line, sentences),
            )
    elif explanation_state.batches:
        raise RunError(f"run {run_id}: has explanations without every judgment or their prompt")
    elif all(state.final(c.request_id) for c in calls):
        # No explanation stage yet: which lines would be explained is known, its prompt is not.
        built_explanations = [
            requests.Call(
                f"e-{n}-{p}",
                requests.EXPLANATION,
                n,
                str(inputs.trials[n].line(p).section),
                (p,),
                {},
            )
            for n in run["trials"]
            for p, result in sorted(results[n].items())
            if result.passed
        ]
    return Evaluation(
        run,
        inputs,
        calls,
        state,
        results,
        whole,
        pin,
        built_explanations,
        explanation_state,
        explained,
    )
