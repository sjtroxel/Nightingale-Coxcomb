"""``requests_check`` passes on the real runs, and sees each way a saved request could differ.

Phase 6 Part B IMPLEMENTATION doc §8 item 1. The faults are made in a small copy: two runs' folders, one of
each backend, are copied and the other eight are linked, so that the copy takes no time and the real records
are never touched.
"""

from __future__ import annotations

import json
import shutil
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from nightingale_coxcomb import assemble, requests_check
from nightingale_coxcomb.instrument.request_body import body_sha256

ROOT = Path(__file__).resolve().parent.parent
HAIKU = "eval-v1-haiku"
FINE = "eval-v1-fine"


@pytest.fixture
def tree(tmp_path: Path) -> Path:
    for name in (requests_check.SETTINGS, assemble.TEST_SET):
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, tmp_path / name)
    official = tmp_path / assemble.OFFICIAL_RUNS
    official.mkdir(parents=True)
    for folder in sorted((ROOT / assemble.OFFICIAL_RUNS).iterdir()):
        if folder.name not in (HAIKU, FINE):
            (official / folder.name).symlink_to(folder)
            continue
        (official / folder.name).mkdir()
        for path in folder.glob(f"*{requests_check.SUFFIX}"):
            shutil.copyfile(path, official / folder.name / path.name)
    return tmp_path


def first(tree: Path, run: str) -> Path:
    return sorted((tree / assemble.OFFICIAL_RUNS / run).glob(f"*{requests_check.SUFFIX}"))[0]


def edit(path: Path, change: Callable[[dict[str, Any]], None], *, rehash: bool) -> None:
    record = json.loads(path.read_text(encoding="utf-8"))
    change(record)
    if rehash:
        record["body_sha256"] = body_sha256(record["body"])
    path.write_text(json.dumps(record), encoding="utf-8")


def test_all_2100_real_requests_are_the_ones_the_frozen_inputs_make(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert requests_check.run_check(ROOT) == requests_check.EXIT_OK
    assert "2100 requests of 10 official runs" in capsys.readouterr().out


def test_the_copy_passes_before_anything_is_changed(tree: Path) -> None:
    assert requests_check.run_check(tree) == requests_check.EXIT_OK


@pytest.mark.parametrize(
    ("run", "change"),
    [
        (HAIKU, lambda r: r["body"].update(max_tokens=6001)),
        (HAIKU, lambda r: r["body"].update(temperature=0)),
        (HAIKU, lambda r: r["body"].update(model="claude-sonnet-5-5")),
        (HAIKU, lambda r: r["body"].update(system=r["body"]["system"] + " ")),
        (FINE, lambda r: r["body"]["options"].update(seed=1)),
        (FINE, lambda r: r["body"].update(think=True)),
        (FINE, lambda r: r["body"]["messages"][1].update(content="another note")),
    ],
)
def test_a_request_that_was_not_the_frozen_one_fails_though_its_hash_is_its_own(
    tree: Path,
    capsys: pytest.CaptureFixture[str],
    run: str,
    change: Callable[[dict[str, Any]], None],
) -> None:
    path = first(tree, run)
    edit(path, change, rehash=True)
    assert requests_check.run_check(tree) == requests_check.EXIT_FAILED
    error = capsys.readouterr().err
    assert f"{run}: {path.name.removesuffix(requests_check.SUFFIX)} is not the request" in error
    assert "1 in all" in error


def test_a_wrong_hash_or_a_wrong_word_about_the_call_fails(
    tree: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    edit(first(tree, HAIKU), lambda r: r.update(body_sha256="0" * 64), rehash=False)
    edit(first(tree, FINE), lambda r: r.update(criterion_count=99), rehash=False)
    assert requests_check.run_check(tree) == requests_check.EXIT_FAILED
    error = capsys.readouterr().err
    assert "another request's hash" in error and "something else of its call" in error


def test_a_request_too_few_or_too_many_fails(
    tree: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    gone = first(tree, HAIKU)
    gone.rename(gone.with_name(f"sigir-1__NCT00000000__inc{requests_check.SUFFIX}"))
    assert requests_check.run_check(tree) == requests_check.EXIT_FAILED
    error = capsys.readouterr().err
    assert "no request for" in error and "a request for no test call" in error


def test_a_run_gone_or_a_run_it_does_not_know_fails(
    tree: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    official = tree / assemble.OFFICIAL_RUNS
    (official / FINE).rename(official / "eval-v1-another")
    assert requests_check.run_check(tree) == requests_check.EXIT_FAILED
    error = capsys.readouterr().err
    assert f"no folder for {FINE}" in error and "eval-v1-another is a run this check" in error
