"""``reveal-teacher`` and ``reveal-fine`` (Phase 4 Part 2 IMPLEMENTATION doc §5.2, §10; step 2 prompt §5).

On ``tests/part2_tree.py``'s synthetic checkout. The assembly and the record checks are stubbed where a test
is about the commands' own order and refusals; ``tests/test_assemble_part2.py`` proves the assembly itself on
the real frozen inputs. Nothing asks for a key, and nothing is sent.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

import pytest

from nightingale_coxcomb import assemble
from nightingale_coxcomb.run import cli, official, record_checks, store
from nightingale_coxcomb.run.records import git_state
from tests import part2_tree
from tests.fake_backends import FakeOllama
from tests.lock_tree import commit_all, put

TEACHER_RUN, FINE_RUN = official.SPECS["eval-v1-teacher"], official.SPECS["eval-v1-fine"]
RESULTS = assemble.TEACHER_RESULTS.as_posix()
EVIDENCE = Path("docs/phases/evidence/phase-4")


def band(low: float, high: float) -> dict[str, Any]:
    return {"level": 0.95, "low": low, "high": high}


def teacher_results(holds: bool = True) -> dict[str, Any]:
    figure = {"count": 700, "of": 959, "value": 0.7299, "interval": band(0.70, 0.76), "left_out": 0}
    return {
        "n": 959,
        "results": {"teacher": {"figures": {"accuracy": figure}}},
        "comparisons": {
            "teacher_rule": {
                "holds": holds,
                "comparison": {
                    "a": "teacher",
                    "b": "open-base",
                    "difference": {"value": 0.0521, "interval": band(0.021, 0.083)},
                },
            }
        },
    }


def arm5_results() -> dict[str, Any]:
    results = teacher_results()
    results["comparisons"]["primaries"] = [
        {"name": "P1", "a": "open-base", "b": "claude-haiku-5-5", "result": None},
        {
            "name": "P2",
            "a": "open-fine-tuned",
            "b": "open-base",
            "result": {
                "wording": "distinguishable on this benchmark",
                "comparison": {
                    "difference": {"value": 0.081, "interval": {**band(0.03, 0.13), "level": 0.983}}
                },
            },
        },
    ]
    results["comparisons"]["secondaries"] = [
        {
            "a": "teacher",
            "b": "open-fine-tuned",
            "difference": {"value": -0.01, "interval": band(-0.05, 0.03)},
        },
    ]
    return results


class Rig:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.said: list[str] = []
        self.asked: list[str] = []
        self.runner = cli.Runner(
            root=root,
            getpass=self._ask,
            ask=self._ask,
            say=self.said.append,
            http=FakeOllama(),
            environ={},
            git=lambda: git_state(root),
        )
        self.required: list[Sequence[official.RunSpec]] = []

    def _ask(self, prompt: str) -> str:
        self.asked.append(prompt)
        return "yes"

    @property
    def screen(self) -> str:
        return "\n".join(self.said)


def stub_checks(monkeypatch: pytest.MonkeyPatch, rig: Rig, failed: list[str] | None = None) -> None:
    """The record checks reduced to what the reveal does with them: the runs it required, the verdict."""

    def text(
        self: cli.Runner, rehearsal: bool = False, part2: Sequence[official.RunSpec] | None = None
    ) -> tuple[str, list[str]]:
        rig.required.append(list(part2 or []))
        return "| Check | Passed | Found |\n|---|---|---|\n", list(failed or [])

    monkeypatch.setattr(cli.Runner, "_record_checks_text", text)


def stub_write(
    monkeypatch: pytest.MonkeyPatch,
    name: str,
    results: Callable[[], dict[str, Any]],
    pair: tuple[str, str],
) -> list[str]:
    """``assemble.run_write_*`` replaced by a writer of a made-up results file; records that it was called."""
    calls: list[str] = []

    def write(paths: assemble.Paths) -> int:
        calls.append(name)
        for field_name, body in zip(pair, (json.dumps(results()), "{}"), strict=True):
            target = getattr(paths, field_name)
            if target.exists():
                raise assemble.AssembleError(f"{target} already exists")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(body, encoding="utf-8")
        return assemble.EXIT_OK

    monkeypatch.setattr(assemble, name, write)
    return calls


@pytest.fixture
def root(tmp_path: Path) -> Path:
    return part2_tree.tree(tmp_path)


def commit_teacher_rule(root: Path, holds: bool) -> None:
    put(root, RESULTS, json.dumps(teacher_results(holds)) + "\n")
    commit_all(root, "the teacher's score")


# --- reveal-teacher ----------------------------------------------------------------------------------


def test_reveal_teacher_writes_the_pair_the_table_and_the_summary_once(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    rig = Rig(root)
    stub_checks(monkeypatch, rig)
    wrote = stub_write(
        monkeypatch, "run_write_teacher", teacher_results, ("teacher_results", "teacher_extras")
    )
    assert rig.runner.reveal_teacher() == cli.EXIT_OK
    assert wrote == ["run_write_teacher"] and rig.required == [[TEACHER_RUN]]
    assert (root / "benchmark/results/eval-v1-teacher.json").is_file()
    assert (
        (root / EVIDENCE / "record-checks-teacher.md")
        .read_text()
        .startswith("# Phase 4 Part 2, the teacher: the record checks")
    )
    summary = (root / EVIDENCE / "summary-teacher.md").read_text()
    assert rig.said[:4] == [
        "N = 959 judgments",
        "teacher accuracy over N: 73.0% (700 of 959), 95% interval 70.0 to 76.0",
        "teacher minus base: 5.2 points, 95% interval 2.1 to 8.3",
        "the teacher-beats-base rule holds",
    ]
    assert all(line in summary for line in rig.said[:4])
    assert rig.asked == []  # never a key
    with pytest.raises(assemble.AssembleError, match="already exists"):
        rig.runner.reveal_teacher()  # once


def test_reveal_teacher_says_when_the_rule_does_not_hold_and_nothing_more(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    rig = Rig(root)
    stub_checks(monkeypatch, rig)
    stub_write(
        monkeypatch,
        "run_write_teacher",
        lambda: teacher_results(False),
        ("teacher_results", "teacher_extras"),
    )
    rig.runner.reveal_teacher()
    assert rig.said[3] == "the teacher-beats-base rule does not hold"
    assert len(rig.said) == 5  # the four lines, then the "wrote ..." line


def test_reveal_teacher_is_refused_once_arm_5_has_a_folder(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    rig = Rig(root)
    stub_checks(monkeypatch, rig)
    wrote = stub_write(
        monkeypatch, "run_write_teacher", teacher_results, ("teacher_results", "teacher_extras")
    )
    (root / official.OFFICIAL_RUNS / "eval-v1-fine").mkdir(parents=True)
    with pytest.raises(official.OfficialError, match="the teacher's score comes before arm 5"):
        rig.runner.reveal_teacher()
    assert wrote == [] and rig.required == []


def test_reveal_teacher_is_refused_on_a_failed_record_check_and_scores_nothing(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    rig = Rig(root)
    stub_checks(monkeypatch, rig, failed=["Lock"])
    wrote = stub_write(
        monkeypatch, "run_write_teacher", teacher_results, ("teacher_results", "teacher_extras")
    )
    with pytest.raises(official.OfficialError, match="a record check failed"):
        rig.runner.reveal_teacher()
    assert wrote == [] and not (root / EVIDENCE / "summary-teacher.md").exists()


def test_reveal_teacher_is_refused_by_the_scoring_gate_first(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    put(root, part2_tree.ASSEMBLE, "x = 'changed'\n")
    commit_all(root, "C2")
    rig = Rig(root)
    stub_checks(monkeypatch, rig)
    with pytest.raises(Exception, match="the scoring assembly differs from its lock"):
        rig.runner.reveal_teacher()
    assert rig.required == []


# --- reveal-fine -------------------------------------------------------------------------------------


def test_reveal_fine_needs_the_teachers_rule_to_hold_in_a_committed_file(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    rig = Rig(root)
    stub_checks(monkeypatch, rig)
    wrote = stub_write(monkeypatch, "run_write_arm5", arm5_results, ("arm5_results", "arm5_extras"))
    with pytest.raises(official.OfficialError, match="is not committed in HEAD"):
        rig.runner.reveal_fine()
    commit_teacher_rule(root, holds=False)
    with pytest.raises(official.OfficialError, match="the rule does not hold in it"):
        rig.runner.reveal_fine()
    assert wrote == [] and rig.required == []


def test_reveal_fine_requires_both_runs_and_prints_p2_the_teacher_and_the_gap(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    commit_teacher_rule(root, holds=True)
    rig = Rig(root)
    stub_checks(monkeypatch, rig)
    stub_write(monkeypatch, "run_write_arm5", arm5_results, ("arm5_results", "arm5_extras"))
    assert rig.runner.reveal_fine() == cli.EXIT_OK
    assert rig.required == [[TEACHER_RUN, FINE_RUN]]
    assert rig.said[:4] == [
        "N = 959 judgments",
        "P2 (open-fine-tuned minus open-base): 8.1 points, 98.3% interval 3.0 to 13.0: "
        "distinguishable on this benchmark",
        "teacher accuracy over N: 73.0% (700 of 959), 95% interval 70.0 to 76.0",
        "teacher minus arm 5: -1.0 points, 95% interval -5.0 to 3.0",
    ]
    for name in ("record-checks-arm5.md", "summary-arm5.md"):
        assert (root / EVIDENCE / name).is_file()
    assert (root / "benchmark/results/eval-v1-arm5.json").is_file()


def test_reveal_fine_is_refused_on_a_failed_record_check(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    commit_teacher_rule(root, holds=True)
    rig = Rig(root)
    stub_checks(monkeypatch, rig, failed=["Complete"])
    wrote = stub_write(monkeypatch, "run_write_arm5", arm5_results, ("arm5_results", "arm5_extras"))
    with pytest.raises(official.OfficialError, match="a record check failed"):
        rig.runner.reveal_fine()
    assert wrote == []


# --- the commands, the parser and record-checks --------------------------------------------------------


def test_the_commands_exist_and_are_free(root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    rig = Rig(root)
    calls: list[str] = []

    def reveal_as(name: str) -> Callable[[cli.Runner], int]:
        def reveal(_self: cli.Runner) -> int:
            calls.append(name)
            return 0

        return reveal

    monkeypatch.setattr(cli.Runner, "reveal_teacher", reveal_as("t"))
    monkeypatch.setattr(cli.Runner, "reveal_fine", reveal_as("f"))
    assert cli.main(["reveal-teacher"], runner=rig.runner) == 0
    assert cli.main(["reveal-fine"], runner=rig.runner) == 0
    assert calls == ["t", "f"] and rig.asked == []
    with pytest.raises(SystemExit):
        cli.main(["reveal-teacher", "--write"], runner=rig.runner)


def test_plain_record_checks_takes_each_part_2_run_whose_folder_exists(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: list[list[official.RunSpec]] = []

    def inputs(*_args: Any, part2: Sequence[official.RunSpec] = (), **_kwargs: Any) -> object:
        seen.append(list(part2))
        raise official.OfficialError("stop here")

    monkeypatch.setattr(record_checks, "default_inputs", inputs)
    monkeypatch.setattr(cli.Runner, "_official_calls", lambda self: [])
    monkeypatch.setattr(cli.Runner, "_probeable", lambda self, spec, calls: [])
    rig = Rig(root)
    for folders, expected in (
        ([], []),
        (["eval-v1-fine"], [FINE_RUN]),
        (["eval-v1-teacher", "eval-v1-fine"], [TEACHER_RUN, FINE_RUN]),
    ):
        for name in folders:
            (root / official.OFFICIAL_RUNS / name).mkdir(parents=True, exist_ok=True)
        with pytest.raises(official.OfficialError, match="stop here"):
            rig.runner.record_checks(write=False)
        assert seen[-1] == expected


def test_record_checks_write_still_writes_phase_3s_file_alone(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    rig = Rig(root)
    stub_checks(monkeypatch, rig)
    out = root / "docs/phases/evidence/phase-3/record-checks.md"
    out.parent.mkdir(parents=True)
    store.write_once(out, b"written already\n")
    with pytest.raises(store.AlreadyWritten):
        rig.runner.record_checks(write=True)
    assert not (root / EVIDENCE / "record-checks-teacher.md").exists()
