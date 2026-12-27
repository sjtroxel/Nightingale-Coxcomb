"""The corrected draw and its two builds (Phase 6.5 IMPLEMENTATION doc, D6): what was carried over is the
same, what was left out is on no page, and the second build can pay for nothing but the trials that are new.
"""

from __future__ import annotations

import dataclasses
import json
import shutil
from pathlib import Path
from typing import Any

import pytest

from nightingale_coxcomb.demo import (
    build,
    builds,
    figures,
    hard_rules,
    inputs,
    reads,
    records,
    roles,
    run,
    runfiles,
    sample,
    splitter_score,
)
from tests.demo.builders import ROOT, real_settings
from tests.demo.run_fixtures import SHOWN_TRIALS, Rig, a_rig, trial
from tests.demo.run_fixtures import inputs as invented
from tests.demo.test_demo_run import _build_toml

DEMO = ROOT / "demo"
SPLITTER = ROOT / splitter_score.SPLITTER_FILE
STORIES = ("all", "medullo", "nb", "osteo")
KEPT, NEW = SHOWN_TRIALS


def _json(path: Path) -> Any:
    return json.loads(path.read_bytes())


# --- the committed draws ---------------------------------------------------------------


def test_every_trial_that_left_fails_the_rule_and_every_one_that_stayed_passes() -> None:
    settings = real_settings()
    for story in STORIES:
        selected = {s["nct_id"]: s for s in _json(DEMO / "selection" / f"{story}.json")["studies"]}
        first = _json(DEMO / sample.FIRST_DRAW / "sample" / f"{story}.json")["sampled"]
        now = _json(DEMO / "sample" / f"{story}.json")
        draw = now["first_draw"]
        assert sorted([*draw["kept"], *draw["left_out"]]) == first, story
        assert sorted([*draw["kept"], *draw["added"]]) == now["sampled"], story
        assert all(selected[n]["passed"] for n in now["sampled"]), story
        for nct_id in draw["left_out"]:
            assert [r["rule"] for r in selected[nct_id]["reasons"]] == [2], nct_id
        assert not set(now["sampled"]) & set(settings.story(story).development), story


def test_what_changed_is_seven_trials_of_two_stories() -> None:
    draws = {s: _json(DEMO / "sample" / f"{s}.json")["first_draw"] for s in STORIES}
    assert {s: (len(d["kept"]), len(d["added"])) for s, d in draws.items()} == {
        "all": (5, 3),
        "medullo": (8, 0),
        "nb": (8, 0),
        "osteo": (4, 4),
    }


def test_the_carried_trials_are_the_same_in_both_draws_and_the_rest_are_to_build() -> None:
    now = inputs.load_inputs(DEMO, SPLITTER)
    first = inputs.load_inputs(DEMO, SPLITTER, first=True)
    assert len(now.carried) == 25 and not first.carried
    assert all(now.trials[n] == first.trials[n] for n in now.carried)
    assert len(runfiles.to_build(now)) == 7 and len(runfiles.to_build(first)) == 32
    pinned = build.of_run(DEMO, "build-2")
    assert sorted(pinned.splits) == list(runfiles.to_build(now))
    assert pinned.prompts == build.of_run(DEMO, "build-1").prompts


def test_a_carried_trial_read_another_way_is_refused(tmp_path: Path) -> None:
    demo = tmp_path / "demo"
    shutil.copytree(DEMO, demo, ignore=shutil.ignore_patterns("runs", "records", "review"))
    body = _json(demo / "roles.json")
    entry = next(t for n, t in body["trials"].items() if n == "NCT07357519")
    entry["lines"] = [x for x in entry["lines"] if x["role"] != "unclear"]
    (demo / "roles.json").write_text(json.dumps(body), encoding="utf-8")
    with pytest.raises(inputs.InputsError, match="NCT07357519: is not the same in both draws"):
        inputs.load_inputs(demo, SPLITTER)


def test_the_first_build_still_verifies_on_the_draw_it_was_made_on() -> None:
    pinned = build.load(DEMO)
    found = runfiles.evaluate(
        DEMO, pinned.run_id, inputs.inputs_of(DEMO, SPLITTER, pinned.roles_sha256)
    )
    build.check_run(pinned, found.run, found.explanation_pin)
    assert found.complete and sum(len(x) for x in found.explained.values()) == 863


def test_the_sites_names_of_a_cancer_are_written_as_the_rule_reads_them() -> None:
    for story in real_settings().stories:
        for name in story.names:
            assert hard_rules.plain(name) == f" {name} "


# --- two invented builds -----------------------------------------------------------------


def _second_toml(rig: Rig) -> None:
    text = (rig.demo_dir / "build.toml").read_text(encoding="utf-8")
    old, new = rig.found.trials[KEPT], rig.found.trials[NEW]
    text = text.replace('run_id = "build-1"', 'run_id = "build-2"', 1)
    text = text.replace('rehearsal_run_id = "reh"', 'rehearsal_run_id = "build-1"')
    text = text.replace(f'{KEPT} = "{old.split_sha256}"\n', "")
    assert new.nct_id in text
    (rig.demo_dir / "build-2.toml").write_text(text, encoding="utf-8")


@pytest.fixture
def two(tmp_path: Path) -> Rig:
    """A first build of one trial, then a corrected draw that kept it and brought in another."""
    listed = [t for t in invented().trials.values() if t.nct_id != NEW]
    rig = a_rig(tmp_path, found=invented(*listed))
    rig.round("reh", kind="rehearsal")
    rig.round("reh", "explanation")
    _build_toml(rig, "build-1", "reh")
    rig.round("build-1", kind="build")
    rig.round("build-1", "explanation")
    rig.found = dataclasses.replace(
        invented(*listed, trial(NEW, roles.SHOWN)), carried=frozenset({KEPT})
    )
    first = (rig.demo_dir / "build.toml").read_text(encoding="utf-8")
    _build_toml(rig, "build-1", "reh")
    _second_toml(rig)
    (rig.demo_dir / "build.toml").write_text(first, encoding="utf-8")
    return rig


def test_a_second_build_takes_only_the_new_trials_and_projects_from_the_first(two: Rig) -> None:
    two.said.clear()
    two.submit("build-2", kind="build")
    said = "\n".join(two.said)
    assert "over 1 trial(s)" in said and "Projection" in said
    two.collect("build-2")
    two.round("build-2", "explanation")
    sent = _json(two.folder("build-2") / "run.json")
    assert sent["trials"] == [NEW]


def test_a_second_build_of_a_carried_trial_is_refused(two: Rig) -> None:
    with pytest.raises(run.RunError, match="no earlier build explained"):
        two.submit("build-2", kind="build", trials=[KEPT, NEW])


def test_a_trial_the_draw_left_out_is_in_no_record_and_no_figure(two: Rig) -> None:
    found = runfiles.evaluate(two.demo_dir, "build-1", dataclasses.replace(
        two.found,
        trials={n: t for n, t in two.found.trials.items() if n != NEW},
        carried=frozenset(),
    ))  # fmt: skip
    part = builds.Part(found, reads.Reads())
    assert sorted(records.build_all([part], frozenset({KEPT}))) == [KEPT]
    assert records.build_all([part], frozenset({NEW})) == {}
    counted = figures.figures([part], records.build_all([part], frozenset({KEPT})))
    assert counted["run_ids"] == ["build-1"] and counted["stories"]["medullo"]["trials"] == 1
    with pytest.raises(records.RecordError, match="two builds explain it"):
        records.build_all([part, part], frozenset({KEPT}))


def test_a_run_no_build_file_names_is_refused(two: Rig) -> None:
    with pytest.raises(build.BuildError, match="names run 'build-1' or 'build-2', not 'build-3'"):
        build.of_run(two.demo_dir, "build-3")
