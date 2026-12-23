"""Everything a run reads that it did not write: the roles and lines, the stories, and each trial's title.

One load, every check, before anything is built or spent. Not standard library only: the stories are checked
by ``stories.check_record``, which reads Punkt's names through ``instrument/sentences.py``.
"""

from __future__ import annotations

import hashlib
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from nightingale_coxcomb.demo import DemoError, ctgov, splitter_score, stories
from nightingale_coxcomb.demo.roles import Roles, Trial, load_trials


class InputsError(DemoError):
    """An input is missing or malformed. Names a story or trial and a field, never text."""


@dataclass(frozen=True)
class Story:
    id: str
    version: str
    sentences: tuple[str, ...]
    sha256: str  # of the frozen record's bytes


@dataclass(frozen=True)
class Info:
    title: str
    conditions: tuple[str, ...]


@dataclass(frozen=True)
class Inputs:
    roles: Roles
    trials: Mapping[str, Trial]
    stories: Mapping[str, Story]
    info: Mapping[str, Info]

    def story_of(self, nct_id: str) -> Story:
        return self.stories[self.trials[nct_id].story_id]


def _story(demo_dir: Path, story_id: str) -> Story:
    record = stories.check_record(demo_dir, story_id, stories.VERSION)
    body = stories.record_path(demo_dir, story_id).read_bytes()
    return Story(
        story_id,
        stories.VERSION,
        tuple(record["sentences"]),
        hashlib.sha256(body).hexdigest(),
    )


def _info(study: Mapping[str, Any], nct_id: str) -> Info:
    protocol = study.get("protocolSection")
    if not isinstance(protocol, Mapping):
        raise InputsError(f"{nct_id}: the snapshot has no `protocolSection`")
    identification = protocol.get("identificationModule")
    title = identification.get("briefTitle") if isinstance(identification, Mapping) else None
    if not isinstance(title, str) or not title.strip():
        raise InputsError(f"{nct_id}: the snapshot has no `briefTitle`")
    module = protocol.get("conditionsModule")
    conditions = module.get("conditions") if isinstance(module, Mapping) else None
    if (
        not isinstance(conditions, list)
        or not conditions
        or not all(isinstance(c, str) and c.strip() for c in conditions)
    ):
        raise InputsError(f"{nct_id}: the snapshot has no `conditions`")
    return Info(title, tuple(conditions))


def load_inputs(demo_dir: Path, splitter_file: Path = splitter_score.SPLITTER_FILE) -> Inputs:
    found_roles, trials = load_trials(demo_dir, splitter_file)
    snapshot = ctgov.load_snapshot(demo_dir / "snapshot" / found_roles.snapshot_date)
    studies: dict[str, Info] = {}
    for story_id in sorted(snapshot.studies):
        for study in snapshot.studies[story_id]:
            nct_id = ctgov.nct_id_of(study, "title")
            if nct_id in trials and nct_id not in studies:
                studies[nct_id] = _info(study, nct_id)
    missing = sorted(set(trials) - set(studies))
    if missing:
        raise InputsError(f"{missing[0]}: is not in the snapshot")
    ids = sorted({trial.story_id for trial in trials.values()})
    return Inputs(found_roles, trials, {i: _story(demo_dir, i) for i in ids}, studies)
