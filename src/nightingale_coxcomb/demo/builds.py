"""The site's builds, read together (Phase 6.5 IMPLEMENTATION doc, D6).

The first build explained the 32 trials of the first draw. The corrected draw kept 25 of them, and a second
build explains the 7 it brought in. Each run is checked against the draw it was made on; a page takes a trial
from the one build that explained it.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from nightingale_coxcomb.demo import build, reads, roles, runfiles
from nightingale_coxcomb.demo.inputs import Inputs, inputs_of, load_inputs


@dataclass(frozen=True)
class Part:
    """A complete build, and what the models that read it found."""

    found: runfiles.Evaluation
    read: reads.Reads


@dataclass
class Builds:
    shown: frozenset[str]  # the trials the site shows now
    parts: list[Part] = field(default_factory=list)
    waiting: list[str] = field(default_factory=list)  # builds not run, or not complete, and why


def load(
    demo_dir: Path,
    splitter_file: Path,
    load_now: Callable[[Path, Path], Inputs] = load_inputs,
) -> Builds:
    """Every build named in ``demo/``, the first one first. ``DemoError`` if one does not verify."""
    now = load_now(demo_dir, splitter_file)
    shown = frozenset(n for n, trial in now.trials.items() if trial.use == roles.SHOWN)
    result = Builds(shown)
    for pinned in build.load_all(demo_dir):
        if not (runfiles.run_folder(demo_dir, pinned.run_id) / "run.json").exists():
            result.waiting.append(f"{pinned.run_id} has not run")
            continue
        inputs = inputs_of(demo_dir, splitter_file, pinned.roles_sha256, lambda _d, _s: now)
        found = runfiles.evaluate(demo_dir, pinned.run_id, inputs)
        build.check_run(pinned, found.run, found.explanation_pin)
        if not found.complete:
            result.waiting.append(f"{pinned.run_id} is not complete")
            continue
        result.parts.append(Part(found, reads.load(demo_dir, found)))
    return result
