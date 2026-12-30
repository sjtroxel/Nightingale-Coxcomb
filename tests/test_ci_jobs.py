"""CI runs ``make check`` as four jobs at once: together they are all of it, and nothing falls between them.

*Added 2026-12-30,* when one job after another had come to nine minutes. ``make -n`` prints what a target
would run and runs none of it, so these compare the commands themselves.
"""

from __future__ import annotations

import re
import shlex

from tests.make_targets import ROOT, commands

WORKFLOW = ROOT / ".github" / "workflows" / "ci.yml"


def jobs() -> list[str]:
    return re.findall(r"^\s+- \{ target: ([a-z0-9-]+),", WORKFLOW.read_text("utf-8"), re.MULTILINE)


def is_pytest(command: str) -> bool:
    return " pytest" in command


def test_the_workflow_runs_the_four_jobs_and_whatever_target_a_job_names() -> None:
    assert sorted(jobs()) == ["check-rest", "check-tests-1", "check-tests-2", "check-web"]
    text = WORKFLOW.read_text(encoding="utf-8")
    assert "run: make ${{ matrix.target }}" in text and "fail-fast: false" in text


def test_the_four_jobs_run_every_command_of_make_check_once() -> None:
    whole = [one for one in commands("check") if not is_pytest(one)]
    parts = [one for job in jobs() for one in commands(job) if not is_pytest(one)]
    assert sorted(whole) == sorted(parts)
    assert len(whole) > 15 and any("npm --prefix web run check" in one for one in whole)


def test_the_two_test_jobs_split_the_suite_with_nothing_left_out() -> None:
    (whole,) = [one for one in commands("check") if is_pytest(one)]
    (first,) = commands("check-tests-1")
    (second,) = commands("check-tests-2")
    named = [word for word in shlex.split(first) if word.startswith("tests/")]
    left_out = [
        word.removeprefix("--ignore=")
        for word in shlex.split(second)
        if word.startswith("--ignore=")
    ]
    # The first runs these files, and the second every file but these.
    assert named == left_out and len(set(named)) == len(named) >= 5
    assert all((ROOT / path).is_file() for path in named)
    # Otherwise both are the whole suite's command.
    assert shlex.split(first)[: -len(named)] == shlex.split(second)[: -len(named)]
    assert shlex.split(whole) == shlex.split(second)[: -len(named)]


def test_what_a_job_needs_is_set_up_for_it() -> None:
    text = WORKFLOW.read_text(encoding="utf-8")
    given = {
        target: (inputs == "true", site == "true")
        for target, inputs, site in re.findall(
            r"- \{ target: ([a-z0-9-]+), inputs: (true|false), site: (true|false) \}", text
        )
    }
    # The Python checks read the two fetched inputs; the site's need Node and a browser.
    assert given == {
        "check-tests-1": (True, False),
        "check-tests-2": (True, False),
        "check-rest": (True, False),
        "check-web": (False, True),
    }
    assert text.count("if: matrix.inputs") == 2 and text.count("if: matrix.site") == 3
