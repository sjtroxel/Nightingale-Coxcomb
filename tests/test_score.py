"""``score write|check``, and the committed reference file read back as data.

Two kinds of test. The mode tests run ``main`` against the real label file and a temporary folder (the paths
are ``Paths`` parameters, so nothing here writes into the repo) and against the committed files. The
real-data tests read ``benchmark/results/reference-gpt4.json`` and assert every known answer as an integer
read from the JSON: NIH's saved GPT-4 answers through the whole analysis, on the 1,015 as published and on the
959 left after exclusions-v2 (Phase 2 step 3c). The checks of the instrument against fixed outside references
(the figures on the 1,013 that exclusions-v1 leaves) stay on v1, through ``real_build_v1()``: v1 is still on
disk, and those references have no v2 counterpart.

**These run in CI and never skip there** (``tests/inputs.py``: the label file is one of the inputs CI
fetches); locally a missing file fails them and names ``make fetch``. They read the eight columns only,
through the label reader: no note is decoded.

Mutation checks recorded in the Phase 1.5 IMPLEMENTATION doc §14a.
"""

from __future__ import annotations

import dataclasses
import functools
import hashlib
import json
import re
import shutil
from pathlib import Path
from typing import Any

import pytest

from nightingale_coxcomb import fetch, score
from nightingale_coxcomb.instrument.exclusions import load_exclusions
from nightingale_coxcomb.instrument.intervals import ALPHA_95
from nightingale_coxcomb.instrument.labels import LABELS_ID
from nightingale_coxcomb.score import (
    INSTRUMENT_DIR,
    Built,
    Paths,
    ScoreError,
    build,
    first_difference,
    instrument_hashes,
    main,
    revision_of,
)
from tests import inputs
from tests.label_fixtures import EXCLUSIONS_V1, EXCLUSIONS_V2
from tests.results_fixtures import ROOT, leaks
from tests.test_interval_tolerance import REFERENCE

COMMITTED_REFERENCE = ROOT / "benchmark" / "results" / "reference-gpt4.json"
COMMITTED_PAGE = ROOT / "web" / "src" / "data" / "page.json"
LABEL_REVISION = "1cfcafde94a1560a33b4addc1638664fe28fc059"

Json = dict[str, Any]


def real_paths(**replace: Path) -> Paths:
    """The real inputs by absolute path, and the committed files; anything in ``replace`` is swapped."""
    inputs.require(LABELS_ID)
    base = Paths(
        manifest=inputs.MANIFEST,
        raw=inputs.RAW,
        exclusions=EXCLUSIONS_V2,
        instrument_dir=INSTRUMENT_DIR,
        reference=COMMITTED_REFERENCE,
        page=COMMITTED_PAGE,
    )
    return dataclasses.replace(base, **replace)


@functools.cache
def real_build() -> Built:
    return build(real_paths())


@functools.cache
def real_build_v1() -> Json:
    """The reference file as the scorer builds it on exclusions-v1 (the 1,013), for the checks of the
    instrument against fixed outside references. Built in memory; nothing is written."""
    loaded = json.loads(build(real_paths(exclusions=EXCLUSIONS_V1)).reference)
    assert isinstance(loaded, dict)
    return loaded


@pytest.fixture
def fast_build(monkeypatch: pytest.MonkeyPatch) -> Built:
    """For the tests about comparing files: ``check`` and ``write`` are handed the bytes built once from the
    real inputs, instead of re-scoring for each. The tests that change an input do not use this."""
    built = real_build()
    monkeypatch.setattr(score, "build", lambda paths=None: built)
    return built


def reference() -> Json:
    loaded = json.loads(COMMITTED_REFERENCE.read_bytes())
    assert isinstance(loaded, dict)
    return loaded


def page() -> Json:
    loaded = json.loads(COMMITTED_PAGE.read_bytes())
    assert isinstance(loaded, dict)
    return loaded


def pair(block: Json) -> tuple[int, int]:
    """A figure's count and denominator, as the integers the JSON holds."""
    assert type(block["count"]) is int and type(block["of"]) is int
    return block["count"], block["of"]


# --- check ------------------------------------------------------------------------------------------


def test_check_passes_on_the_committed_files(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["check"], real_paths()) == 0
    out = capsys.readouterr().out.splitlines()
    assert len(out) == 3
    assert re.fullmatch(r"score-check: .*reference-gpt4\.json matches \([\d,]+ bytes\)", out[0]), (
        out[0]
    )
    assert re.fullmatch(r"score-check: .*page\.json matches \([\d,]+ bytes\)", out[1]), out[1]
    assert re.fullmatch(r"score-check: \d+\.\d\d s", out[2]), out[2]


def test_the_committed_files_are_byte_for_byte_what_the_scorer_builds() -> None:
    built = real_build()
    assert COMMITTED_REFERENCE.read_bytes() == built.reference
    assert COMMITTED_PAGE.read_bytes() == built.page


def test_one_changed_byte_fails_naming_the_file_and_the_line(
    fast_build: Built, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    ref, pg = tmp_path / "reference.json", tmp_path / "page.json"
    shutil.copy(COMMITTED_REFERENCE, ref)
    shutil.copy(COMMITTED_PAGE, pg)
    body = bytearray(ref.read_bytes())
    where = body.index(b"842")  # a count inside the file
    body[where : where + 3] = b"843"
    ref.write_bytes(bytes(body))
    expected_line = bytes(body[:where]).count(b"\n") + 1

    assert main(["check"], real_paths(reference=ref, page=pg)) == 1
    captured = capsys.readouterr()
    assert str(ref) in captured.err and "first at line" in captured.err
    assert f"line {expected_line}:" in captured.err
    assert "run `make score` and commit the result" in captured.err
    assert str(pg) not in captured.err  # the file that matches is not named as failing
    assert f"score-check: {pg} matches" in captured.out


def test_a_missing_committed_file_fails_and_says_to_run_make_score(
    fast_build: Built, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    gone = tmp_path / "not-there.json"
    assert main(["check"], real_paths(reference=gone)) == 1
    err = capsys.readouterr().err
    assert str(gone) in err and "cannot be read" in err
    assert "run `make score` and commit the result" in err
    assert not gone.exists()  # check never writes


def test_both_files_failing_are_both_named(
    fast_build: Built, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["check"], real_paths(reference=tmp_path / "a.json", page=tmp_path / "b.json")) == 1
    err = capsys.readouterr().err
    assert str(tmp_path / "a.json") in err and str(tmp_path / "b.json") in err


def test_a_file_that_is_only_a_prefix_or_lacks_its_final_newline_fails(
    fast_build: Built, tmp_path: Path
) -> None:
    ref, pg = tmp_path / "reference.json", tmp_path / "page.json"
    shutil.copy(COMMITTED_PAGE, pg)
    body = COMMITTED_REFERENCE.read_bytes()
    for damaged in (body[:-1], body[: len(body) // 2], body + b"\n", b""):
        ref.write_bytes(damaged)
        assert main(["check"], real_paths(reference=ref, page=pg)) == 1


def test_check_compares_bytes_not_parsed_json(fast_build: Built, tmp_path: Path) -> None:
    """The same JSON in other bytes (another indent, another key order) must still fail."""
    ref, pg = tmp_path / "reference.json", tmp_path / "page.json"
    shutil.copy(COMMITTED_PAGE, pg)
    parsed = json.loads(COMMITTED_REFERENCE.read_bytes())
    ref.write_text(json.dumps(parsed, indent=4, ensure_ascii=False) + "\n", encoding="utf-8")
    assert json.loads(ref.read_bytes()) == parsed
    assert main(["check"], real_paths(reference=ref, page=pg)) == 1
    ref.write_text(json.dumps(parsed, sort_keys=True, indent=2, ensure_ascii=True) + "\n")
    assert json.loads(ref.read_bytes()) == parsed
    assert main(["check"], real_paths(reference=ref, page=pg)) == 1


def test_a_stale_instrument_hash_fails_check(tmp_path: Path) -> None:
    """D3: an edit to any instrument file changes a hash, so the committed files go stale; `check` fails."""
    copy = tmp_path / "instrument"
    shutil.copytree(INSTRUMENT_DIR, copy, ignore=shutil.ignore_patterns("__pycache__"))
    with (copy / "scorer.py").open("a", encoding="utf-8") as handle:
        handle.write("# an edit\n")
    assert main(["check"], real_paths(instrument_dir=copy)) == 1


def test_first_difference_counts_lines_from_one() -> None:
    assert first_difference(b"a\nb\nc\n", b"a\nb\nX\n") == 3
    assert first_difference(b"a\nb\nc\n", b"X\nb\nc\n") == 1
    assert (
        first_difference(b"a\nb\nc\n", b"a\nb\nc") == 4
    )  # the final newline missing: the end differs
    assert first_difference(b"a\nb", b"a\nb\nc") == 3  # one ends early: the line it lacks
    assert first_difference(b"a\nb\nc", b"a\nb") == 3
    assert first_difference(b"a\nb\n", b"a\nb\nc\n") == 3  # an extra line after the last newline
    assert first_difference(b"", b"a") == 1


# --- write ------------------------------------------------------------------------------------------


def test_write_then_check_round_trips_in_a_temporary_folder(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    ref = tmp_path / "out" / "results" / "reference-gpt4.json"
    pg = tmp_path / "web" / "src" / "data" / "page.json"
    paths = real_paths(reference=ref, page=pg)
    assert not ref.parent.exists() and not pg.parent.exists()

    assert main(["write"], paths) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines == [
        f"score: wrote {ref} ({ref.stat().st_size:,} bytes)",
        f"score: wrote {pg} ({pg.stat().st_size:,} bytes)",
    ]
    assert ref.read_bytes() == COMMITTED_REFERENCE.read_bytes()
    assert pg.read_bytes() == COMMITTED_PAGE.read_bytes()

    assert main(["check"], paths) == 0
    assert capsys.readouterr().err == ""


def test_write_replaces_a_stale_file(fast_build: Built, tmp_path: Path) -> None:
    ref, pg = tmp_path / "reference.json", tmp_path / "page.json"
    ref.write_text("stale")
    pg.write_text("stale")
    paths = real_paths(reference=ref, page=pg)
    assert main(["check"], paths) == 1
    assert main(["write"], paths) == 0
    assert main(["check"], paths) == 0


# --- the usage error --------------------------------------------------------------------------------


@pytest.mark.parametrize("argv", [[], ["bogus"], ["write", "extra"], ["check", "--nope"], ["-x"]])
def test_anything_but_write_or_check_is_a_usage_error_with_exit_code_2(argv: list[str]) -> None:
    with pytest.raises(SystemExit) as caught:
        main(argv, real_paths())
    assert caught.value.code == 2


# --- the inputs --------------------------------------------------------------------------------------


def test_a_missing_label_file_fails_naming_make_fetch_and_never_skips(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    paths = real_paths(raw=tmp_path / "empty-raw")
    for mode in ("check", "write"):
        assert main([mode], paths) == 1
        err = capsys.readouterr().err
        assert f"score {mode} FAILED" in err and "make fetch" in err


def test_a_label_file_that_does_not_match_the_manifest_fails(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    entry = next(e for e in fetch.load_manifest(inputs.MANIFEST) if e.id == LABELS_ID)
    raw = tmp_path / "raw"
    target = raw / entry.dest
    target.parent.mkdir(parents=True)
    body = bytearray((inputs.RAW / entry.dest).read_bytes())
    body[len(body) // 2] ^= 0x01
    target.write_bytes(bytes(body))
    assert main(["check"], real_paths(raw=raw)) == 1
    assert "does not match the manifest" in capsys.readouterr().err


def test_an_exclusion_list_that_does_not_fit_the_labels_fails(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    bad = tmp_path / "exclusions.toml"
    bad.write_text(
        EXCLUSIONS_V1.read_text(encoding="utf-8").replace("sigir-201519", "sigir-000000", 1)
    )
    assert main(["check"], real_paths(exclusions=bad)) == 1
    assert "FAILED" in capsys.readouterr().err


# --- the revision ------------------------------------------------------------------------------------


def test_the_revision_is_the_40_hex_segment_after_resolve() -> None:
    url = f"https://huggingface.co/datasets/x/y/resolve/{LABEL_REVISION}/data/z.parquet"
    assert revision_of(url) == LABEL_REVISION


@pytest.mark.parametrize(
    "url",
    [
        "https://huggingface.co/datasets/x/y/resolve/main/data/z.parquet",
        "https://huggingface.co/datasets/x/y/data/z.parquet",
        f"https://huggingface.co/datasets/x/y/resolve/{LABEL_REVISION[:39]}/data/z.parquet",
        f"https://huggingface.co/datasets/x/y/resolve/{LABEL_REVISION.upper()}/data/z.parquet",
        f"https://huggingface.co/datasets/x/y/resolve/{LABEL_REVISION}0/data/z.parquet",
        f"https://h/resolve/{LABEL_REVISION}/a/resolve/{LABEL_REVISION}/b",
        "",
    ],
)
def test_a_url_without_one_revision_is_refused(url: str) -> None:
    with pytest.raises(ScoreError, match="no single /resolve/<40 hex>/ revision"):
        revision_of(url)


def test_the_manifests_label_url_carries_the_revision_the_files_record() -> None:
    entry = next(e for e in fetch.load_manifest(inputs.MANIFEST) if e.id == LABELS_ID)
    assert revision_of(entry.url) == LABEL_REVISION
    assert reference()["inputs"]["labels"]["revision"] == LABEL_REVISION
    assert page()["labels"]["revision"] == LABEL_REVISION


# --- the instrument hashes ----------------------------------------------------------------------------


def test_the_hash_set_equals_the_folders_listing_and_each_hash_is_the_files() -> None:
    listing = {f"instrument/{p.name}" for p in INSTRUMENT_DIR.iterdir() if p.name.endswith(".py")}
    hashes = instrument_hashes(INSTRUMENT_DIR)
    assert set(hashes) == listing
    assert {"instrument/__init__.py", "instrument/results.py", "instrument/scorer.py"} <= listing
    for key, digest in hashes.items():
        name = key.removeprefix("instrument/")
        assert digest == hashlib.sha256((INSTRUMENT_DIR / name).read_bytes()).hexdigest(), key
    assert list(hashes) == sorted(hashes)


def test_the_committed_files_hold_exactly_that_set_of_hashes() -> None:
    expected = instrument_hashes(INSTRUMENT_DIR)
    assert reference()["instrument"] == expected
    assert page()["instrument"] == expected


def test_a_new_instrument_file_cannot_be_left_out_and_only_direct_py_files_count(
    tmp_path: Path,
) -> None:
    folder = tmp_path / "instrument"
    folder.mkdir()
    (folder / "a.py").write_bytes(b"a")
    (folder / "notes.txt").write_bytes(b"not source")
    (folder / "__pycache__").mkdir()
    (folder / "__pycache__" / "a.cpython-313.pyc").write_bytes(b"cache")
    (folder / "sub").mkdir()
    (folder / "sub" / "deep.py").write_bytes(b"deep")
    assert set(instrument_hashes(folder)) == {"instrument/a.py"}
    (folder / "new.py").write_bytes(b"new")
    assert set(instrument_hashes(folder)) == {"instrument/a.py", "instrument/new.py"}
    empty = tmp_path / "empty"
    empty.mkdir()
    with pytest.raises(ScoreError, match="no instrument source files"):
        instrument_hashes(empty)


# --- the real data: GPT-4 through the whole analysis, read back from the committed file ----------------


def test_the_committed_reference_file_holds_the_known_answers_as_published_on_1015() -> None:
    published = reference()["as_published"]
    assert published["n"] == 1015
    figures = published["figures"]
    assert pair(figures["accuracy"]) == (886, 1015)
    assert pair(figures["inclusion"]) == (320, 356)
    assert pair(figures["exclusion"]) == (566, 659)
    assert published["published"] == {
        "accuracy": 0.873,
        "exclusion": 0.859,
        "inclusion": 0.899,
        "source": "planning/07 §1",
    }
    assert published["matches_published"] == {
        "accuracy": True,
        "exclusion": True,
        "inclusion": True,
    }
    assert pair(figures["ruling_out_recall"]) == (28, 33)
    assert pair(figures["ruling_out_precision"]) == (28, 42)
    assert figures["evidence"]["rows"] == 405
    assert pair(figures["evidence"]["precision"]) == (519, 519)
    assert pair(figures["evidence"]["recall"]) == (519, 627)


def test_the_committed_reference_file_holds_the_rescore_on_959() -> None:
    """The figures ``make score`` gave on exclusions-v2 (Phase 2 step 3c), read as integers from the file."""
    doc = reference()
    assert doc["n"] == 959
    assert list(doc["results"]) == ["gpt-4"]
    gpt4 = doc["results"]["gpt-4"]
    assert gpt4["role"] == "reference" and gpt4["gpt4_anchoring"] is True
    assert (gpt4["cost"], gpt4["time"], gpt4["one_time_costs"]) == (None, None, None)
    figures = gpt4["figures"]
    assert pair(figures["accuracy"]) == (842, 959)
    assert pair(figures["inclusion"]) == (293, 327)
    assert pair(figures["exclusion"]) == (549, 632)
    assert pair(figures["ruling_out_recall"]) == (27, 32)
    assert pair(figures["ruling_out_precision"]) == (27, 40)
    assert pair(figures["evidence"]["precision"]) == (481, 481)
    assert figures["evidence"]["rows"] == 377
    assert pair(figures["nei_recall"]) == (239, 274)
    assert pair(figures["rates"]["wrong label"]) == (117, 959)
    for failure in ("unparseable", "missing", "invalid label", "cut off", "refused", "no reply"):
        assert pair(figures["rates"][failure]) == (0, 959), failure


def test_the_rescore_on_1013_under_exclusions_v1_is_still_what_step_3_knew() -> None:
    """The 1,013's figures are fixed references for the instrument, so they are checked on v1, where they
    still exist (the committed files are on v2). Built in memory through ``score.build``; nothing is
    written."""
    doc = real_build_v1()
    assert doc["n"] == 1013
    figures = doc["results"]["gpt-4"]["figures"]
    assert pair(figures["accuracy"]) == (884, 1013)
    assert pair(figures["inclusion"]) == (320, 356)
    assert pair(figures["exclusion"]) == (564, 657)
    assert pair(figures["ruling_out_recall"]) == (28, 33)
    assert pair(figures["ruling_out_precision"]) == (28, 42)
    assert pair(figures["evidence"]["precision"]) == (519, 519)
    assert figures["evidence"]["rows"] == 405
    assert pair(figures["nei_recall"]) == (255, 293)
    assert pair(figures["rates"]["wrong label"]) == (129, 1013)
    for failure in ("unparseable", "missing", "invalid label", "cut off", "refused", "no reply"):
        assert pair(figures["rates"][failure]) == (0, 1013), failure
    assert pair(doc["floor"]) == (656, 1013)
    before = doc["comparisons"]["before_run"]
    assert (before["with_power"], before["line_only"]) == (0.055681, 0.041198)  # 5.6 and 4.1 points
    assert doc["inputs"]["exclusions"]["version"] == 1


def test_the_committed_floor_is_624_of_959() -> None:
    assert pair(reference()["floor"]) == (624, 959)


def test_the_excluded_list_is_exclusions_v2_and_the_files_record_its_hash() -> None:
    """The reference file lists exactly the entries of exclusions-v2, sorted by annotation ID, and records
    that file's version and SHA-256. Compared entry by entry; a mismatch names annotation IDs, never a
    reason."""
    listed = load_exclusions(EXCLUSIONS_V2)
    excluded = reference()["excluded"]
    assert [e["annotation_id"] for e in excluded] == sorted(e.annotation_id for e in listed.entries)
    wanted = {e.annotation_id: e for e in listed.entries}
    differing = [
        e["annotation_id"]
        for e in excluded
        if (e["patient_id"], e["trial_id"], e["reason"], e["source"])
        != (
            wanted[e["annotation_id"]].patient_id,
            wanted[e["annotation_id"]].trial_id,
            wanted[e["annotation_id"]].reason,
            wanted[e["annotation_id"]].source,
        )
    ]
    assert differing == []
    assert len(excluded) == len(listed.entries) == 56
    assert reference()["inputs"]["exclusions"] == {"sha256": listed.sha256, "version": 2}
    assert (
        listed.sha256 == hashlib.sha256(EXCLUSIONS_V2.read_bytes()).hexdigest()
    )  # the bytes that were parsed
    assert reference()["inputs"]["labels"]["id"] == LABELS_ID
    assert {(e["annotation_id"], e["patient_id"], e["trial_id"]) for e in excluded} >= {
        (883, "sigir-201519", "NCT02213809"),
        (886, "sigir-201519", "NCT00806091"),
    }  # v1's two rows are still in it


def test_the_accuracy_interval_on_1015_equals_step_3s_reference_to_six_places() -> None:
    low, high = REFERENCE[("1015", ALPHA_95)]
    block = reference()["as_published"]["figures"]["accuracy"]
    assert block["interval"] == {"high": round(high, 6), "level": 0.95, "low": round(low, 6)}
    assert (round(low, 6), round(high, 6)) == (0.834101, 0.906578)


def test_the_accuracy_interval_on_1013_under_v1_equals_step_3s_reference_to_six_places() -> None:
    """The outside reference for the 1,013 exists only for v1's list, so it is compared with the scorer's
    build on v1 (``real_build_v1``), not with the committed file, which is on v2."""
    low13, high13 = REFERENCE[("1013", ALPHA_95)]
    again = real_build_v1()["results"]["gpt-4"]["figures"]["accuracy"]["interval"]
    assert (again["low"], again["high"]) == (round(low13, 6), round(high13, 6))


def test_the_primaries_are_absent_with_their_missing_ids_named_on_real_data() -> None:
    comparisons = reference()["comparisons"]
    assert [(p["name"], p["result"], p["missing"]) for p in comparisons["primaries"]] == [
        ("P1", None, ["open-base", "claude-haiku-5-5"]),
        ("P2", None, ["open-fine-tuned", "open-base"]),
        ("P3", None, ["claude-opus-5-5", "claude-haiku-5-5"]),
    ]
    assert comparisons["secondaries"] == [] and comparisons["teacher_rule"] is None
    before = comparisons["before_run"]
    assert before["n"] == 959 == comparisons["n"]
    assert (before["with_power"], before["line_only"]) == (0.057228, 0.042342)  # 5.7 and 4.2 points
    assert reference()["memorization"] is None


def test_the_reference_file_keeps_its_top_level_keys() -> None:
    assert set(reference()) == {
        "schema",
        "inputs",
        "instrument",
        "n",
        "excluded",
        "redraws",
        "results",
        "floor",
        "comparisons",
        "memorization",
        "as_published",
    }
    assert reference()["schema"] == "nightingale-coxcomb/results/v1"
    assert reference()["redraws"] == {"count": 10000, "patients": 53, "seed": 20261202}


# --- the page ----------------------------------------------------------------------------------------


def test_the_page_file_has_its_keys_and_the_two_figures_equal_the_reference_files() -> None:
    doc = page()
    assert set(doc) == {
        "schema",
        "gpt4_all_judgments",
        "published_accuracy",
        "gpt4_after_exclusions",
        "labels",
        "instrument",
    }
    assert doc["schema"] == "nightingale-coxcomb/page/v1"
    assert pair(doc["gpt4_all_judgments"]) == (886, 1015)
    assert pair(doc["gpt4_after_exclusions"]) == (842, 959)
    assert doc["published_accuracy"] == 0.873
    ref = reference()
    assert doc["gpt4_all_judgments"] == ref["as_published"]["figures"]["accuracy"]
    assert doc["gpt4_after_exclusions"] == ref["results"]["gpt-4"]["figures"]["accuracy"]
    assert doc["labels"] == {
        "revision": LABEL_REVISION,
        "sha256": ref["inputs"]["labels"]["sha256"],
    }
    assert (
        doc["labels"]["sha256"]
        == "14c547184fac9b013cd17441fd028845b40150c76b022e58334f5494077e5234"
    )


# --- what the committed files must not carry -------------------------------------------------------------


def test_the_committed_files_carry_no_time_path_host_or_commit() -> None:
    sources = [entry["source"] for entry in reference()["excluded"]]
    # The exclusion list's own `source` names the day the project decided it; that is the project's text,
    # not a time the run took, so it is cut out before the scan (and the scan runs on every other byte).
    assert all(re.search(r"\d{4}-\d{2}-\d{2}", source) for source in sources)
    for path in (COMMITTED_REFERENCE, COMMITTED_PAGE):
        assert leaks(path.read_bytes(), allowed_hex40=(LABEL_REVISION,), exempt=sources) == [], (
            path.name
        )


def test_the_files_end_in_one_newline_and_have_no_trailing_whitespace() -> None:
    """What the end-of-file and trailing-whitespace hooks would otherwise rewrite."""
    for path in (COMMITTED_REFERENCE, COMMITTED_PAGE):
        body = path.read_bytes()
        assert body.endswith(b"}\n") and not body.endswith(b"\n\n"), path.name
        assert not re.search(rb"[ \t]+\n", body), path.name
        assert b"\r" not in body, path.name
