"""The known answer, its halves, the score, the lock, and that the dev score opens no test study."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest

from nightingale_coxcomb.demo import DemoError, known_answer, splitter, splitter_score
from nightingale_coxcomb.instrument.request_builder import parse_criteria
from tests.demo.builders import make_demo, nct, real_settings, study, take_snapshot

SETTINGS = real_settings()

NIH_TEXT = (
    "inclusion criteria: \n\n Has a kite of \\[blue\\]\n\n Can draw\n\n\n ab \n\n"
    "Key Exclusion Criteria:\n\n Keeps a fish"
)


def block_for(number: int) -> str:
    return (
        f"Inclusion Criteria:\n\n* Has a kite of \\[blue\\] number {number}\n* Can draw well\n\n"
        f"Exclusion Criteria:\n\n* Keeps a fish of kind {number}"
    )


def with_block(number: int, block: str) -> dict[str, Any]:
    record = study(number)
    record["protocolSection"]["eligibilityModule"]["eligibilityCriteria"] = block
    return record


def nih(inclusion: str, exclusion: str) -> dict[str, Any]:
    return {
        "brief_title": "An invented study",
        "inclusion_criteria": inclusion,
        "exclusion_criteria": exclusion,
    }


def trial_file(records: dict[str, Any]) -> known_answer.TrialReader:
    body = json.dumps(records, indent=4).encode()
    return lambda: (body, "c" * 64)


def answered(tmp_path: Path, count: int = 6) -> Path:
    """A demo with a snapshot and a known answer over ``count`` studies of the ``nb`` story."""
    demo_dir = make_demo(tmp_path)
    numbers = range(10, 10 + count)
    take_snapshot(
        demo_dir / "snapshot",
        SETTINGS,
        {"nb": [with_block(n, block_for(n)) for n in numbers]},
    )
    reader = trial_file(
        {
            nct(n): nih(
                f"Inclusion Criteria\n\nHas a kite of [blue] number {n}\n\nCan draw well",
                f"Exclusion Criteria\n\nKeeps a fish of kind {n}",
            )
            for n in numbers
        }
    )
    known_answer.write(demo_dir, reader)
    return demo_dir


# --- NIH's rule, normalization and offsets -----------------------------------


@pytest.mark.parametrize(
    "text",
    [
        NIH_TEXT,
        "",
        "   ",
        "one paragraph only",
        "a\n\nbbbb\n\nccccc\n\nThe INCLUSION CRITERIA are\n\n  dddddd  ",
    ],
)
def test_the_paragraph_rule_is_nihs(text: str) -> None:
    assert len(known_answer.nih_paragraphs(text)) == parse_criteria(text)[1]


def test_normalization_keeps_each_characters_offset() -> None:
    source = "* **Has**   a \\[blue\\]\n\n\\-\n  2. kite <!-- --> here"
    found = known_answer.normalize(source)
    assert found.text == "Has a [blue] kite here"
    assert len(found.offsets) == len(found.text)
    for char, offset in zip(found.text, found.offsets, strict=True):
        assert source[offset] == char or (char == " " and source[offset].isspace())
    assert found.line_starts == {0, found.text.index("kite")}


def test_a_paragraph_is_found_at_a_line_start_first() -> None:
    block = known_answer.normalize("* a pregnancy test\n* Pregnancy\n* later Pregnancy")
    start = block.text.index("Pregnancy")
    assert known_answer.locate(block, "* Pregnancy") == (start, start + 9)
    after = known_answer.locate(block, "Pregnancy", start + 9)
    assert after is not None and after[0] > start
    # Nothing after the cursor: from the top again.
    assert known_answer.locate(block, "a pregnancy test", len(block.text)) == (0, 16)
    assert known_answer.locate(block, "a kite") is None
    assert known_answer.locate(block, "") is None


# --- the known answer and the halves -----------------------------------------


def test_a_study_is_kept_only_when_every_paragraph_is_found(tmp_path: Path) -> None:
    demo_dir = make_demo(tmp_path)
    take_snapshot(
        demo_dir / "snapshot",
        SETTINGS,
        {"nb": [with_block(n, block_for(n)) for n in (10, 11, 12, 13)]},
    )
    reader = trial_file(
        {
            nct(10): nih("Has a kite of [blue] number 10", "Keeps a fish of kind 10"),
            nct(11): nih("Has a kite of [blue] number 11\n\nA changed rule", ""),
            nct(12): nih("", ""),
            nct(99): nih("Not in the snapshot", ""),
        }
    )
    counts, size = known_answer.write(demo_dir, reader)
    assert counts == {"in_nih_file": 3, "kept": 1, "dropped": 2} and size > 0
    answer = known_answer.load(demo_dir)
    assert answer.paragraphs == {
        nct(10): (
            ("inclusion", "Has a kite of [blue] number 10"),
            ("exclusion", "Keeps a fish of kind 10"),
        )
    }
    first = known_answer.path(demo_dir).read_bytes()
    known_answer.write(demo_dir, reader)
    assert known_answer.path(demo_dir).read_bytes() == first


def test_a_missing_known_answer_is_refused(tmp_path: Path) -> None:
    with pytest.raises(DemoError, match="splitter-known-answer"):
        splitter_score.write_draw(make_demo(tmp_path), SETTINGS)


def test_the_draw_halves_by_seed_and_is_written_once(tmp_path: Path) -> None:
    demo_dir = answered(tmp_path, 7)
    assert splitter_score.write_draw(demo_dir, SETTINGS) == (3, 4)
    record = json.loads(splitter_score.draw_path(demo_dir).read_bytes())
    ids = [nct(n) for n in range(10, 17)]
    assert sorted(record["dev"] + record["test"]) == ids
    assert splitter_score.halves(SETTINGS.splitter_seed, ids) == (record["dev"], record["test"])
    assert splitter_score.halves(SETTINGS.splitter_seed + 1, ids) != (record["dev"], record["test"])
    with pytest.raises(Exception, match="write-once"):
        splitter_score.write_draw(demo_dir, SETTINGS)


def test_a_draw_that_is_not_the_seeds_is_refused(tmp_path: Path) -> None:
    demo_dir = answered(tmp_path)
    splitter_score.write_draw(demo_dir, SETTINGS)
    path = splitter_score.draw_path(demo_dir)
    record = json.loads(path.read_bytes())
    record["dev"], record["test"] = record["test"], record["dev"]
    path.chmod(0o644)
    path.write_text(json.dumps(record))
    with pytest.raises(DemoError, match="not the seed's draw"):
        splitter_score.write_dev(demo_dir, SETTINGS)


# --- the score ---------------------------------------------------------------


@pytest.mark.parametrize(
    ("count", "total", "low", "high"),
    [
        (5, 10, 0.236593, 0.763407),
        (0, 10, 0.0, 0.277533),
        (10, 10, 0.722467, 1.0),
        (81, 263, 0.255289, 0.366160),
    ],
)
def test_wilson_against_known_values(count: int, total: int, low: float, high: float) -> None:
    found = splitter_score.wilson(count, total)
    assert found == pytest.approx((low, high), abs=5e-5)


@pytest.mark.parametrize(("count", "total"), [(0, 0), (-1, 4), (5, 4)])
def test_wilson_refuses_nonsense(count: int, total: int) -> None:
    with pytest.raises(DemoError):
        splitter_score.wilson(count, total)


def test_scoring_on_a_hand_built_case() -> None:
    blocks = {
        # All agree; the lead-in with its rules is one of NIH's paragraphs.
        "NCT00000001": "Inclusion Criteria:\n\n* Counts:\n  * cells\n  * plates\n\n"
        "Exclusion Criteria:\n\n* Has a fish",
        # NIH puts "Has a dog" on the exclusion side; here it sits under inclusion. "Loose" is on no list.
        "NCT00000002": "Loose\n\nInclusion Criteria:\n\n* Has a dog and a red kite",
    }
    answer = known_answer.KnownAnswer(
        "2026-12-22",
        "a" * 64,
        {
            "NCT00000001": (
                ("inclusion", "Counts:\n * cells\n * plates"),
                ("inclusion", "cells"),
                ("exclusion", "Has a fish"),
            ),
            "NCT00000002": (("exclusion", "Has a dog"), ("inclusion", "Loose")),
        },
    )
    found = splitter_score.score_studies(answer, blocks, list(blocks))
    assert found["paragraphs"] == 5 and found["studies"] == 2
    assert found["agreement"]["count"] == 3 and found["agreement"]["share"] == 0.6
    low, high = splitter_score.wilson(3, 5)
    assert (found["agreement"]["wilson_low"], found["agreement"]["wilson_high"]) == (
        round(low, 6),
        round(high, 6),
    )
    assert found["disagreements_by_kind"] == {"wrong_section": 1, "unplaced": 1}
    assert found["trials_all_agree"] == {"count": 1, "of": 2, "share": 0.5}
    # Exact: the lead-in with its rules, "cells", "Has a fish" and "Loose"; "Has a dog" is part of a unit.
    assert found["boundary"] == {"count": 4, "of": 5, "share": 0.8}
    assert found["disagreements"] == [
        {
            "nct_id": "NCT00000002",
            "paragraph": 0,
            "nih_side": "exclusion",
            "unit_sections": ["inclusion"],
            "kind": "wrong_section",
        },
        {
            "nct_id": "NCT00000002",
            "paragraph": 1,
            "nih_side": "inclusion",
            "unit_sections": [None],
            "kind": "unplaced",
        },
    ]
    assert "dog" not in json.dumps(found)


def test_a_heading_nih_keeps_as_a_paragraph_agrees() -> None:
    # NIH skips only a paragraph naming the criteria, so "Stratum 1" and "Organs:" are in its list.
    text = "Stratum 1\n\nOrgans:\n\nHeart is fine"
    block = "Inclusion Criteria:\n\nStratum 1\n\nOrgans:\n\n* Heart is fine"
    assert [u.kind for u in splitter.split(block).units[1:3]] == ["heading", "heading"]
    answer = known_answer.KnownAnswer(
        "2026-12-22",
        "a" * 64,
        {nct(1): tuple(("inclusion", item) for item in known_answer.nih_paragraphs(text))},
    )
    found = splitter_score.score_studies(answer, {nct(1): block}, [nct(1)])
    assert found["agreement"]["count"] == found["boundary"]["count"] == 3
    assert found["disagreements"] == []


def test_the_dev_score_never_opens_a_test_study(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    demo_dir = answered(tmp_path, 8)
    splitter_score.write_draw(demo_dir, SETTINGS)
    drawn = json.loads(splitter_score.draw_path(demo_dir).read_bytes())
    seen: list[str] = []
    real_split, real_locate = splitter.split, known_answer.locate

    def spy_split(block: str) -> splitter.Split:
        seen.append(block)
        return real_split(block)

    def spy_locate(block: known_answer.Normalized, paragraph: str, after: int = 0) -> Any:
        seen.extend((block.text, paragraph))
        return real_locate(block, paragraph, after)

    monkeypatch.setattr(splitter, "split", spy_split)
    monkeypatch.setattr(known_answer, "locate", spy_locate)
    content = splitter_score.write_dev(demo_dir, SETTINGS)
    assert seen
    for nct_id in drawn["test"]:
        number = int(nct_id[3:])
        assert not [text for text in seen if f"kind {number}" in text or f"number {number}" in text]
        assert nct_id.encode() not in content
    record = json.loads(content)
    assert record["studies"] == len(drawn["dev"]) == 4 and record["agreement"]["share"] == 1.0
    assert splitter_score.write_dev(demo_dir, SETTINGS) == content  # rewritable, same bytes


# --- the lock and the one test scoring ---------------------------------------


def repository(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Path, Path]:
    """(the demo, the repository's root, its ``splitter.py``): a git repository holding committed copies of
    the splitter, the scoring code, the known answer and the draw."""
    demo_dir = answered(tmp_path)
    splitter_score.write_draw(demo_dir, SETTINGS)
    code = [splitter_score.SPLITTER_FILE, *splitter_score.YARDSTICK_FILES]
    copies = [Path(shutil.copy(file, tmp_path / file.name)) for file in code]
    monkeypatch.setattr(splitter_score, "YARDSTICK_FILES", tuple(copies[1:]))
    git(tmp_path, "init", "-q")
    git(tmp_path, "add", ".")
    git(
        tmp_path,
        *("-c", "user.name=t", "-c", "user.email=t@example.invalid"),
        *("commit", "-qm", "one"),
    )
    return demo_dir, tmp_path, copies[0]


def git(root: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)


def test_the_lock_names_only_committed_code(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    demo_dir, root, copy = repository(tmp_path, monkeypatch)
    assert splitter_score.lock_state(demo_dir, copy) == "none"
    parts = [
        copy,
        *splitter_score.YARDSTICK_FILES,
        known_answer.path(demo_dir),
        splitter_score.draw_path(demo_dir),
    ]
    assert len(parts) == 5
    for part in parts:
        committed = part.read_bytes()
        part.chmod(0o644)
        part.write_bytes(committed + b"\n")
        with pytest.raises(DemoError, match=f"{part.name} differs from HEAD"):
            splitter_score.write_lock(demo_dir, root, copy)
        part.write_bytes(committed)
    untracked = root / "other.py"
    untracked.write_bytes(b"x = 1\n")
    with pytest.raises(DemoError, match="committed"):
        splitter_score.write_lock(demo_dir, root, untracked)
    with pytest.raises(DemoError, match="not inside"):
        splitter_score.write_lock(demo_dir, root, splitter_score.SPLITTER_FILE)
    assert not splitter_score.lock_path(demo_dir).exists()
    path = splitter_score.write_lock(demo_dir, root, copy)
    record = json.loads(path.read_bytes())
    assert (
        record["splitter_version"] == splitter.SPLITTER_VERSION
        and len(record["written_from_commit"]) == 40
    )
    assert record["splitter_sha256"] == splitter_score.sha256_of(copy)
    assert sorted(record["yardstick"]) == [
        "draw.json",
        "known-answer.json",
        "known_answer.py",
        "splitter_score.py",
    ]
    assert splitter_score.lock_state(demo_dir, copy) == "matches"
    with pytest.raises(DemoError, match="never overwritten"):
        splitter_score.write_lock(demo_dir, root, copy)
    copy.write_bytes(copy.read_bytes() + b"# changed\n")
    assert splitter_score.lock_state(demo_dir, copy) == "differs"


def test_the_test_half_is_scored_once_and_only_under_the_lock(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    demo_dir, root, copy = repository(tmp_path, monkeypatch)
    with pytest.raises(DemoError, match="lock: none"):
        splitter_score.write_test(demo_dir, SETTINGS, copy)
    splitter_score.write_lock(demo_dir, root, copy)
    yardstick = splitter_score.YARDSTICK_FILES[0]
    for part, says in ((copy, "lock: differs"), (yardstick, "not the one the lock names")):
        committed = part.read_bytes()
        part.write_bytes(committed + b"# changed\n")
        with pytest.raises(DemoError, match=says):
            splitter_score.write_test(demo_dir, SETTINGS, copy)
        part.write_bytes(committed)
    assert not splitter_score.score_path(demo_dir, "test").exists()
    content = splitter_score.write_test(demo_dir, SETTINGS, copy)
    assert (
        splitter_score.score_path(demo_dir, "test").name
        == f"score-test-{splitter.SPLITTER_VERSION}.json"
    )
    assert json.loads(content)["half"] == "test"
    with pytest.raises(DemoError, match="scored once"):
        splitter_score.write_test(demo_dir, SETTINGS, copy)
