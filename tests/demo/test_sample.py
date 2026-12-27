"""Rule 4, the seeded sample, the split files, the summary, ``demo check`` over them, and the commands."""

from __future__ import annotations

import dataclasses
import hashlib
import json
import shutil
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from nightingale_coxcomb import wording
from nightingale_coxcomb.demo import (
    check,
    cli,
    hard_rules,
    known_answer,
    sample,
    selection,
    splitter,
    splitter_score,
)
from tests.demo.builders import (
    CANCERS,
    ROOT,
    make_demo,
    nct,
    real_settings,
    study,
    take_snapshot,
)
from tests.demo.test_splitter_score import block_for, nih, trial_file, with_block

VERSION = splitter.SPLITTER_VERSION

SETTINGS = real_settings()
NOT_PLACEABLE_BLOCK = "* A rule under no list"


def studies() -> dict[str, list[dict[str, Any]]]:
    """``nb``: 11 studies that pass, one the splitter cannot place, one with no criteria."""
    found = {}
    for index, story in enumerate(SETTINGS.stories):
        one = study(100 + index, conditions=(CANCERS[story.id],))
        found[story.id] = [one]
    nb = [with_block(n, block_for(n)) for n in range(10, 21)]
    unplaced = with_block(30, NOT_PLACEABLE_BLOCK)
    bare = study(31)
    del bare["protocolSection"]["eligibilityModule"]["eligibilityCriteria"]
    found["nb"] = [*nb, unplaced, bare]
    return found


def lock(demo_dir: Path) -> None:
    """A lock over the real splitter, written directly (``write_lock``'s checks are tested apart)."""
    path = splitter_score.lock_path(demo_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "schema_version": 1,
        "splitter_version": splitter.SPLITTER_VERSION,
        "splitter_sha256": splitter_score.sha256_of(splitter_score.SPLITTER_FILE),
        "yardstick": splitter_score.yardstick(demo_dir),
        "written_from_commit": "0" * 40,
    }
    path.write_text(json.dumps(record))


def built(tmp_path: Path) -> Path:
    """A demo with everything step 4b writes."""
    demo_dir = make_demo(tmp_path)
    take_snapshot(demo_dir / "snapshot", SETTINGS, studies())
    reader = trial_file(
        {
            nct(n): nih(f"Has a kite of [blue] number {n}", f"Keeps a fish of kind {n}")
            for n in range(10, 16)
        }
    )
    known_answer.write(demo_dir, reader)
    splitter_score.write_draw(demo_dir, SETTINGS)
    splitter_score.write_dev(demo_dir, SETTINGS)
    lock(demo_dir)
    splitter_score.write_test(demo_dir, SETTINGS)
    selection.write(SETTINGS, demo_dir, locked=True)
    sample.write_sample(demo_dir, SETTINGS)
    sample.write_split(demo_dir, SETTINGS)
    sample.write_summary(demo_dir, SETTINGS)
    return demo_dir


def read(path: Path) -> Any:
    return json.loads(path.read_bytes())


def failures(demo_dir: Path) -> list[str]:
    return [line.text for line in check.run(demo_dir) if not line.ok]


# --- rule 4 ------------------------------------------------------------------


def test_rule_4_applies_only_when_locked(tmp_path: Path) -> None:
    demo_dir = make_demo(tmp_path)
    take_snapshot(demo_dir / "snapshot", SETTINGS, studies())
    selection.write(SETTINGS, demo_dir)
    open_record = read(demo_dir / "selection" / "nb.json")
    assert open_record["rules_applied"] == [1, 2, 3]
    assert open_record["counts"]["passed"] == 13
    selection.write(SETTINGS, demo_dir, locked=True)
    record = read(demo_dir / "selection" / "nb.json")
    assert record["rules_applied"] == [1, 2, 3, 4]
    assert record["counts"] == {
        "fetched": 13,
        "passed": 11,
        "set_aside": 2,
        "set_aside_by_rule": {"1": 0, "2": 0, "3": 0, "4": 2},
    }
    reasons = {s["nct_id"]: s["reasons"] for s in record["studies"] if not s["passed"]}
    words = (
        "its rules aren't separated into the trial's own inclusion and exclusion lists, "
        "so this site can't read it rule by rule"
    )
    assert reasons == {
        nct(30): [{"rule": 4, "words": words}],
        nct(31): [{"rule": 4, "words": words}],
    }


def test_the_sites_words_pass_the_word_check() -> None:
    # A page says "clinical trial" before any bare "trial", so each text is checked after such a line.
    opening = wording.Entry(text="A clinical trial.", voice="own", where="page")
    for text in (hard_rules.NOT_PLACEABLE, sample.SELECTION_WORDS):
        report = wording.check([opening, wording.Entry(text=text, voice="own", where="demo")])
        assert not report.violations, report.violations


def test_a_block_that_is_all_headings_fails_rule_4() -> None:
    record = with_block(1, "Inclusion Criteria:")
    assert hard_rules.placeable_rule(record, SETTINGS.stories[0], SETTINGS) is not None


# --- the sample --------------------------------------------------------------


def test_the_sample_is_the_eight_lowest_draws_in_nct_order(tmp_path: Path) -> None:
    demo_dir = built(tmp_path)
    record = read(demo_dir / "sample" / "nb.json")
    passed = [nct(n) for n in range(10, 21)]
    values = {
        item: hashlib.sha256(f"{SETTINGS.sample_seed}:nb:{item}".encode()).hexdigest()
        for item in passed
    }
    assert [s["nct_id"] for s in record["studies"]] == passed
    assert {s["nct_id"]: s["draw_value"] for s in record["studies"]} == values
    assert record["sampled"] == sorted(sorted(passed, key=values.__getitem__)[:8])
    assert record["counts"] == {"passed": 11, "sampled": 8}
    assert [s["nct_id"] for s in record["studies"] if s["sampled"]] == record["sampled"]
    fewer = read(demo_dir / "sample" / "all.json")
    assert fewer["counts"] == {"passed": 1, "sampled": 1} and fewer["sampled"] == [nct(100)]


def first_draw(demo_dir: Path, nb: list[str]) -> None:
    folder = demo_dir / sample.FIRST_DRAW / "sample"
    folder.mkdir(parents=True)
    for story in SETTINGS.stories:
        sampled = nb if story.id == "nb" else []
        (folder / f"{story.id}.json").write_text(json.dumps({"sampled": sampled}))


def test_a_corrected_draw_keeps_what_still_passes_and_fills_the_rest_in_draw_order(
    tmp_path: Path,
) -> None:
    demo_dir = built(tmp_path)
    before = read(demo_dir / "sample" / "nb.json")
    values = {s["nct_id"]: s["draw_value"] for s in before["studies"]}
    last = max(values, key=values.__getitem__)  # it would never be drawn by its own value
    assert last not in before["sampled"]
    first_draw(demo_dir, [last, nct(30), nct(99)])  # 30 fails rule 4; 99 is not there any more
    sample.write_sample(demo_dir, SETTINGS)
    record = read(demo_dir / "sample" / "nb.json")
    others = sorted(set(values) - {last}, key=values.__getitem__)[:7]
    assert record["sampled"] == sorted([last, *others])
    assert record["first_draw"] == {
        "kept": [last],
        "left_out": [nct(30), nct(99)],
        "added": sorted(others),
    }


def test_a_development_trial_is_never_drawn(tmp_path: Path) -> None:
    demo_dir = built(tmp_path)
    selected = (demo_dir / "selection" / "nb.json").read_bytes()
    plain = json.loads(sample.story_sample(SETTINGS, "nb", selected))
    passed_over = plain["sampled"][0]
    stories = tuple(
        dataclasses.replace(s, development=(passed_over,)) if s.id == "nb" else s
        for s in SETTINGS.stories
    )
    changed = dataclasses.replace(SETTINGS, stories=stories)
    record = json.loads(sample.story_sample(changed, "nb", selected))
    assert passed_over not in record["sampled"] and len(record["sampled"]) == 8
    assert record["development"] == [passed_over]
    with pytest.raises(sample.SampleError, match="development trial was in the first draw"):
        sample.story_sample(changed, "nb", selected, [passed_over])


def test_the_sample_needs_all_four_rules(tmp_path: Path) -> None:
    demo_dir = make_demo(tmp_path)
    take_snapshot(demo_dir / "snapshot", SETTINGS, studies())
    selection.write(SETTINGS, demo_dir)
    with pytest.raises(sample.SampleError, match="all four rules"):
        sample.write_sample(demo_dir, SETTINGS)
    assert not (demo_dir / "sample").exists()


def test_split_files_and_summary(tmp_path: Path) -> None:
    demo_dir = built(tmp_path)
    sampled = {
        nct_id
        for story in SETTINGS.stories
        for nct_id in read(demo_dir / "sample" / f"{story.id}.json")["sampled"]
    }
    assert {path.stem for path in (demo_dir / "split").iterdir()} == sampled
    one = read(demo_dir / "split" / f"{nct(100)}.json")
    assert (
        one["snapshot_date"] == "2026-12-22"
        and one["splitter_version"] == splitter.SPLITTER_VERSION
    )
    assert [u["kind"] for u in one["units"]] == ["section_heading", "rule"]
    assert set(one["units"][1]) == {
        "kind",
        "position",
        "section",
        "headings",
        "lead_ins",
        "start",
        "end",
        "text_as_served",
        "text",
    }
    summary = read(demo_dir / "summary.json")
    assert summary["seeds"] == {"sample": 20261221, "splitter": 20261222}
    assert summary["stories"]["nb"]["fetched"] == 13 and summary["stories"]["nb"]["sampled"] == 8
    assert summary["stories"]["nb"]["set_aside_by_rule"]["4"] == 2
    assert summary["splitter"]["test_half"]["agreement"]["share"] == 1.0
    assert summary["splitter"]["dev_half"]["studies"] == 3
    assert summary["splitter"]["failures_over_snapshot"]["unplaced_rule"] == 1
    assert summary["snapshot"]["api_version"] == "2.0.5"

    before = {p: p.read_bytes() for p in demo_dir.rglob("*.json") if "snapshot" not in p.parts}
    (demo_dir / "split" / f"{nct(99)}.json").write_bytes(b"{}")  # a stale file is removed
    sample.write_sample(demo_dir, SETTINGS)
    sample.write_split(demo_dir, SETTINGS)
    sample.write_summary(demo_dir, SETTINGS)
    after = {p: p.read_bytes() for p in demo_dir.rglob("*.json") if "snapshot" not in p.parts}
    assert after == before


# --- demo check --------------------------------------------------------------


def test_a_whole_demo_passes_the_check(tmp_path: Path) -> None:
    lines = check.run(built(tmp_path))
    assert all(line.ok for line in lines), [line for line in lines if not line.ok]
    said = "\n".join(line.text for line in lines)
    for name in (
        "splitter/score-dev.json: equals",
        f"splitter/score-test-{VERSION}.json: equals",
        "sample/nb.json: equals",
        f"split/{nct(100)}.json: equals",
        "summary.json: equals",
    ):
        assert name in said


def test_the_check_says_what_is_not_there_yet(tmp_path: Path) -> None:
    said = [line.text for line in check.run(make_demo(tmp_path))]
    assert "splitter lock: none yet, rule 4 is not applied" in said
    assert "splitter: no known answer yet" in said
    assert "sample, split files and summary: not written yet" in said


def _edit(path: Path) -> None:
    path.chmod(0o644)
    path.write_bytes(path.read_bytes().replace(b"1", b"2", 1) + b" ")


@pytest.mark.parametrize(
    ("break_it", "says"),
    [
        (lambda d: _edit(d / "splitter" / "score-dev.json"), "score-dev.json: differs"),
        (lambda d: _edit(d / "splitter" / f"score-test-{VERSION}.json"), f"score-test-{VERSION}.json: differs"),
        (lambda d: (d / "splitter" / f"lock-{VERSION}.json").unlink(), "without a matching lock"),
        (lambda d: (d / "splitter" / f"lock-{VERSION}.json").write_text('{"schema_version": 1}'),
         "does not name splitter.py"),
        (lambda d: (d / "splitter" / f"lock-{VERSION}.json").write_text("x"), "does not read"),
        (lambda d: (d / "splitter" / "notes.txt").write_text("x"), "not a splitter file"),
        (lambda d: (d / "splitter" / "known-answer.json").unlink(), "without a known answer"),
        (lambda d: (d / "splitter" / "known-answer.json").write_text("{}"), "does not read"),
        (lambda d: (d / "splitter" / "draw.json").unlink(), "draw.json is missing"),
        (lambda d: _edit(d / "sample" / "nb.json"), "sample/nb.json: differs"),
        (lambda d: (d / "sample" / "nb.json").unlink(), "sample/nb.json: missing"),
        (lambda d: (d / "sample" / "zz.json").write_text("{}"), "sample/zz.json: not in"),
        (lambda d: _edit(d / "split" / f"{nct(100)}.json"), "differs"),
        (lambda d: (d / "split" / f"{nct(100)}.json").unlink(), "missing"),
        (lambda d: (d / "split" / f"{nct(99)}.json").write_text("{}"), "not in the rebuild"),
        (lambda d: shutil.rmtree(d / "sample"), "without its snapshot, lock or sample"),
        (lambda d: _edit(d / "summary.json"), "summary.json: differs"),
    ],
)  # fmt: skip
def test_each_failure(tmp_path: Path, break_it: Callable[[Path], object], says: str) -> None:
    demo_dir = built(tmp_path)
    break_it(demo_dir)
    found = "\n".join(failures(demo_dir))
    assert says in found, found


def test_the_repository_still_passes() -> None:
    assert failures(ROOT / "demo") == []


# --- the commands ------------------------------------------------------------


def test_the_commands(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    demo_dir = make_demo(tmp_path)
    take_snapshot(demo_dir / "snapshot", SETTINGS, studies())
    root = tmp_path
    copy = root / "splitter.py"
    shutil.copy(splitter_score.SPLITTER_FILE, copy)
    reader = trial_file(
        {nct(n): nih(f"number {n}", f"Keeps a fish of kind {n}") for n in range(10, 16)}
    )

    def run(*argv: str) -> tuple[int, str, str]:
        code = cli.main(
            list(argv), demo_dir=demo_dir, trial_reader=reader, root=root, splitter_file=copy
        )
        out = capsys.readouterr()
        return code, out.out, out.err

    code, out, _ = run("splitter-known-answer")
    assert code == 0 and "6 studies kept, 0 dropped of 6" in out
    assert run("splitter-known-answer", "--check")[0] == 0
    assert run("splitter-draw")[0] == 0
    code, out, _ = run("splitter-score", "--dev")
    assert code == 0 and "dev half: 6 of 6" in out
    code, _, err = run("splitter-score", "--test")
    assert code == 1 and "lock: none" in err and "Traceback" not in err
    code, _, err = run("splitter-lock")  # not a git repository
    assert code == 1 and "git" in err
    code, out, _ = run("select")
    assert code == 0 and "rules 1-3" in out
    assert run("sample")[0] == 1
    lock(demo_dir)
    code, out, _ = run("select")
    assert code == 0 and "rules 1-4" in out and "nb 11 of 13" in out
    assert run("splitter-score", "--test")[0] == 0
    for command in ("sample", "split", "summary"):
        assert run(command)[0] == 0
    assert run("check")[0] == 0
    copy.write_bytes(copy.read_bytes() + b"# changed\n")
    code, _, err = run("select")
    assert code == 0 and "rule 4 NOT applied" in err
    assert run("check")[0] == 1
    known_answer.path(demo_dir).write_bytes(b"{}")
    assert run("splitter-known-answer", "--check")[0] == 1


@pytest.mark.parametrize("argv", [["splitter-score"], ["splitter-score", "--dev", "--test"]])
def test_the_score_command_needs_exactly_one_half(argv: list[str]) -> None:
    with pytest.raises(SystemExit) as stop:
        cli.main(argv)
    assert stop.value.code == 2


def _as_v1(demo_dir: Path) -> None:
    """Leave a first version's lock and score beside the current ones."""
    folder = demo_dir / "splitter"
    for name in ("lock", "score-test"):
        record = json.loads((folder / f"{name}-{splitter.SPLITTER_VERSION}.json").read_text())
        record |= {"splitter_version": "v1", "splitter_sha256": "a" * 64}
        (folder / f"{name}-v1.json").write_text(json.dumps(record))


def test_an_earlier_versions_score_stays_and_is_published(tmp_path: Path) -> None:
    demo_dir = built(tmp_path)
    _as_v1(demo_dir)
    sample.write_summary(demo_dir, SETTINGS)
    published = json.loads((demo_dir / "summary.json").read_text())["splitter"]
    assert list(published["earlier_test_halves"]) == ["v1"]
    assert published["earlier_test_halves"]["v1"] == published["test_half"]
    assert all(line.ok for line in check.run(demo_dir))


@pytest.mark.parametrize("key", ["splitter_sha256", "known_answer_sha256", "splitter_version"])
def test_an_earlier_score_that_is_not_its_locks_fails(tmp_path: Path, key: str) -> None:
    demo_dir = built(tmp_path)
    _as_v1(demo_dir)
    path = demo_dir / "splitter" / "score-test-v1.json"
    path.write_text(json.dumps(json.loads(path.read_text()) | {key: "b"}))
    assert any("not its lock's score" in line.text for line in check.run(demo_dir) if not line.ok)
    (demo_dir / "splitter" / "lock-v1.json").unlink()
    assert any("with its lock" in line.text for line in check.run(demo_dir) if not line.ok)
