"""The trials the SIGIR file lacks: which, the extract that holds them, and the command that makes it.

Made-up files for the logic and the command (no test reads NIH's 1.17 GB file; CI has no copy of it). The
committed extract is checked for its shape and its source hash, which CI can do without the big file; the
slices themselves are proven against the real file by ``python -m nightingale_coxcomb.testset check-trials``.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import pytest

from nightingale_coxcomb import fetch
from nightingale_coxcomb.testset import criteria, extract, sources
from nightingale_coxcomb.testset.__main__ import main
from nightingale_coxcomb.testset.extract import (
    Extract,
    ExtractError,
    check_extract,
    missing_pairs,
    read_extract,
    write_extract,
)
from nightingale_coxcomb.testset.sources import SigirTrials
from nightingale_coxcomb.testset.trial_info import TrialSlice, index, read_trial
from tests import inputs
from tests.testset_fixtures import (
    NEVER_PRINTED,
    TRIAL_TEXT,
    fixture_row,
    made_up_trial,
    sigir_bytes,
    trial_info_bytes,
    write_world,
)


def sigir(lists: dict[str, list[str]]) -> SigirTrials:
    body = sigir_bytes(
        {
            patient: [{"NCTID": nct, **made_up_trial(nct)} for nct in trials]
            for patient, trials in lists.items()
        }
    )
    return sources.parse_sigir_trials(body, "0" * 64)


# --- which pairs and trials are missing --------------------------------------


def test_a_pair_missing_from_its_patients_list_is_found_and_a_trial_in_another_list_is_not_absent() -> (
    None
):
    listed = sigir({"p1": ["NCT00000001"], "p2": ["NCT00000002"]})
    found = missing_pairs(
        [("p1", "NCT00000001"), ("p1", "NCT00000002"), ("p2", "NCT00000003")], listed
    )
    assert found.pairs == (("p1", "NCT00000002"), ("p2", "NCT00000003"))
    assert found.absent_trials == ("NCT00000003",)


def test_both_results_are_sorted_and_distinct_whatever_the_order_given() -> None:
    listed = sigir({"p1": ["NCT00000001"]})
    pairs = [
        ("p2", "NCT00000009"),
        ("p1", "NCT00000008"),
        ("p2", "NCT00000009"),
        ("p1", "NCT00000008"),
    ]
    found = missing_pairs(pairs, listed)
    assert found.pairs == (("p1", "NCT00000008"), ("p2", "NCT00000009"))
    assert found.absent_trials == ("NCT00000008", "NCT00000009")


def test_nothing_is_missing_when_every_pair_is_listed() -> None:
    listed = sigir({"p1": ["NCT00000001"], "p2": ["NCT00000002"]})
    found = missing_pairs([("p1", "NCT00000001"), ("p2", "NCT00000002")], listed)
    assert (found.pairs, found.absent_trials) == ((), ())


def test_the_real_files_miss_exactly_four_pairs_and_three_trials() -> None:
    """Measured 2026-12-09 by Opus and again by this reader. IDs only."""
    inputs.require(criteria.LABELS_ID, sources.SIGIR_TRIALS_ID)
    labels = criteria.load_criteria(inputs.MANIFEST, inputs.RAW)
    found = missing_pairs(labels.pairs(), sources.load_sigir_trials(inputs.MANIFEST, inputs.RAW))
    assert found.pairs == (
        ("sigir-201426", "NCT00373048"),
        ("sigir-201426", "NCT00497471"),
        ("sigir-20145", "NCT01935141"),
        ("sigir-20153", "NCT01139632"),
    )
    assert found.absent_trials == ("NCT00373048", "NCT00497471", "NCT01139632")


# --- writing and checking the extract ---------------------------------------------


def trial_file() -> tuple[bytes, dict[str, dict[str, Any]]]:
    trials = {f"NCT{n:08d}": made_up_trial(f"NCT{n:08d}", n=n) for n in (3, 5, 8, 13)}
    return trial_info_bytes(trials), trials


def slices_of(body: bytes, ids: list[str]) -> list[TrialSlice]:
    found = index(body)
    return [read_trial(body, found, nct) for nct in ids]


def test_the_extract_is_written_sorted_in_the_exact_form_and_the_records_are_unchanged(
    tmp_path: Path,
) -> None:
    body, trials = trial_file()
    sha = hashlib.sha256(body).hexdigest()
    target = tmp_path / "testset" / "trials-v1.json"
    write_extract(target, sha, slices_of(body, ["NCT00000013", "NCT00000003"]))
    text = target.read_text(encoding="utf-8")
    assert text.endswith("}\n")
    assert not text.endswith("\n\n")
    document = json.loads(text)
    assert list(document) == ["source_id", "source_sha256", "trials", "version"]  # sorted keys
    assert document["version"] == 1
    assert document["source_id"] == "nih-trial-info"
    assert document["source_sha256"] == sha
    assert [t["nct_id"] for t in document["trials"]] == ["NCT00000003", "NCT00000013"]
    assert [t["record"] for t in document["trials"]] == [
        trials["NCT00000003"],
        trials["NCT00000013"],
    ]
    assert all("NCTID" not in t["record"] for t in document["trials"])
    assert text == json.dumps(document, sort_keys=True, indent=2, ensure_ascii=False) + "\n"


def test_non_ascii_text_is_written_as_utf_8_not_escaped(tmp_path: Path) -> None:
    trials = {"NCT00000001": made_up_trial("NCT00000001", brief_summary="café — µg")}
    body = trial_info_bytes(trials)
    body = json.dumps(trials, indent=4, ensure_ascii=False).encode("utf-8")
    target = tmp_path / "x.json"
    write_extract(target, hashlib.sha256(body).hexdigest(), slices_of(body, ["NCT00000001"]))
    assert "café — µg".encode() in target.read_bytes()
    assert b"\\u00e9" not in target.read_bytes()


def test_the_extract_refuses_to_overwrite(tmp_path: Path) -> None:
    body, _ = trial_file()
    target = tmp_path / "trials-v1.json"
    target.write_text("keep me\n", encoding="utf-8")
    with pytest.raises(ExtractError, match="write-once"):
        write_extract(target, "0" * 64, slices_of(body, ["NCT00000003"]))
    assert target.read_text(encoding="utf-8") == "keep me\n"


def test_an_empty_extract_and_a_repeated_id_are_refused(tmp_path: Path) -> None:
    body, _ = trial_file()
    with pytest.raises(ExtractError, match="at least one"):
        write_extract(tmp_path / "a.json", "0" * 64, [])
    with pytest.raises(ExtractError, match="twice"):
        write_extract(
            tmp_path / "b.json", "0" * 64, slices_of(body, ["NCT00000003", "NCT00000003"])
        )
    assert list(tmp_path.iterdir()) == []


def make_extract(tmp_path: Path, ids: list[str]) -> tuple[Path, bytes, Any, str]:
    body, _ = trial_file()
    sha = hashlib.sha256(body).hexdigest()
    target = tmp_path / "trials-v1.json"
    write_extract(target, sha, slices_of(body, ids))
    return target, body, index(body), sha


def test_a_good_extract_passes_its_check(tmp_path: Path) -> None:
    target, body, found, sha = make_extract(tmp_path, ["NCT00000003", "NCT00000013"])
    checked = check_extract(target, body, found, sha)
    assert isinstance(checked, Extract)
    assert [t.nct_id for t in checked.trials] == ["NCT00000003", "NCT00000013"]


def mutate(path: Path, change: Any) -> None:
    document = json.loads(path.read_text(encoding="utf-8"))
    change(document)
    path.write_text(
        json.dumps(document, sort_keys=True, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (
            lambda d: d["trials"][0].update(offset=d["trials"][0]["offset"] + 1),
            "do not hash|differs",
        ),
        (
            lambda d: d["trials"][0].update(length=d["trials"][0]["length"] - 1),
            "do not hash|differs",
        ),
        (lambda d: d["trials"][0].update(length=10**9), "runs past"),
        (lambda d: d["trials"][0].update(sha256="0" * 64), "do not hash"),
        (lambda d: d["trials"][0]["record"].update(brief_title="changed"), "record differs"),
        (lambda d: d["trials"][0]["record"].update(extra="added"), "record differs"),
        (lambda d: d["trials"][0]["record"].pop("brief_title"), "record differs"),
        (lambda d: d.update(source_sha256="1" * 64), "source_sha256"),
    ],
    ids=[
        "offset",
        "length",
        "past-end",
        "sha256",
        "title",
        "added-key",
        "removed-key",
        "source-hash",
    ],
)
def test_an_extract_that_differs_from_the_file_fails_its_check(
    tmp_path: Path, change: Any, message: str
) -> None:
    target, body, found, sha = make_extract(tmp_path, ["NCT00000003", "NCT00000013"])
    mutate(target, change)
    with pytest.raises(ExtractError, match=message):
        check_extract(target, body, found, sha)


def test_an_extract_checked_against_another_files_hash_fails(tmp_path: Path) -> None:
    target, body, found, _ = make_extract(tmp_path, ["NCT00000003"])
    with pytest.raises(ExtractError, match="source_sha256"):
        check_extract(target, body, found, "f" * 64)


def test_an_extract_checked_against_a_changed_file_fails(tmp_path: Path) -> None:
    target, body, _, sha = make_extract(tmp_path, ["NCT00000003"])
    changed = body.replace(b'"n": 3', b'"n": 4')
    with pytest.raises(ExtractError, match=r"record differs|do not hash"):
        check_extract(target, changed, index(changed), sha)


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda d: d.update(version=2), "version"),
        (lambda d: d.update(source_id="elsewhere"), "source_id"),
        (lambda d: d.update(source_sha256="abc"), "source_sha256"),
        (lambda d: d.update(trials=[]), "non-empty list"),
        (lambda d: d.update(extra=1), "top level"),
        (lambda d: d["trials"][0].update(nct_id="NCT1"), "nct_id"),
        (lambda d: d["trials"][0].update(offset=-1), "offset"),
        (lambda d: d["trials"][0].update(length=True), "length"),
        (lambda d: d["trials"][0].update(sha256="XYZ"), "sha256"),
        (lambda d: d["trials"][0].update(record=[]), "record"),
        (lambda d: d["trials"][0].update(extra=1), "nct_id, offset, length, sha256 and record"),
        (lambda d: d["trials"].reverse(), "sorted"),
        (lambda d: d["trials"].append(d["trials"][0]), "sorted"),
    ],
    ids=[
        "version",
        "source-id",
        "source-sha",
        "no-trials",
        "extra-top",
        "nct-id",
        "negative-offset",
        "bool-length",
        "bad-sha",
        "record-list",
        "extra-trial-key",
        "unsorted",
        "repeated",
    ],
)
def test_a_malformed_extract_is_refused_when_read(
    tmp_path: Path, change: Any, message: str
) -> None:
    target, *_ = make_extract(tmp_path, ["NCT00000003", "NCT00000013"])
    mutate(target, change)
    with pytest.raises(ExtractError, match=message):
        read_extract(target)


def test_an_unreadable_extract_is_a_named_error(tmp_path: Path) -> None:
    with pytest.raises(ExtractError, match="cannot be read"):
        read_extract(tmp_path / "not-there.json")
    (tmp_path / "bad.json").write_text("{not json", encoding="utf-8")
    with pytest.raises(ExtractError, match="cannot be read"):
        read_extract(tmp_path / "bad.json")


# --- the committed extract (CI-safe: no 1.17 GB file needed) --------------------------------


def test_the_committed_extract_is_well_formed_and_names_the_manifests_trial_file() -> None:
    target = inputs.ROOT / extract.EXTRACT_PATH
    committed = read_extract(target)
    manifest = {entry.id: entry for entry in fetch.load_manifest(inputs.MANIFEST)}
    assert committed.source_sha256 == manifest["nih-trial-info"].sha256
    assert [trial.nct_id for trial in committed.trials] == [
        "NCT00373048",
        "NCT00497471",
        "NCT01139632",
    ]
    assert all(len(trial.sha256) == 64 for trial in committed.trials)
    assert all(trial.length > 0 and trial.offset > 0 for trial in committed.trials)
    assert all("NCTID" not in trial.record for trial in committed.trials)


# --- the command, on a small made-up world -----------------------------------------------------

LABEL_ROWS = [
    fixture_row(1, "sigir-1", "NCT00000001", "inclusion"),  # listed in sigir-1's list
    fixture_row(
        2, "sigir-1", "NCT00000002", "inclusion"
    ),  # in sigir-2's list only: a pair missing, not a trial
    fixture_row(3, "sigir-2", "NCT00000002", "inclusion"),
    fixture_row(4, "sigir-2", "NCT00000013", "exclusion"),  # in no list: absent from the whole file
    fixture_row(5, "sigir-2", "NCT00000013", "inclusion"),
]
WORLD_SIGIR = {"sigir-1": ["NCT00000001"], "sigir-2": ["NCT00000002"]}


def world(
    tmp_path: Path, trial_info: bytes | None, rows: list[dict[str, Any]] | None = None
) -> Any:
    body = sigir_bytes(
        {
            patient: [{"NCTID": nct, **made_up_trial(nct)} for nct in trials]
            for patient, trials in WORLD_SIGIR.items()
        }
    )
    return write_world(tmp_path, rows or LABEL_ROWS, body, trial_info)


def run(w: Any, mode: str) -> int:
    return main(
        [mode, "--manifest", str(w.manifest), "--raw", str(w.raw), "--extract", str(w.extract)]
    )


def trial_info_with(*ids: str) -> bytes:
    return trial_info_bytes({nct: made_up_trial(nct) for nct in ids})


def test_the_command_extracts_the_absent_trial_then_checks_it(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    w = world(tmp_path, trial_info_with("NCT00000001", "NCT00000013", "NCT00000099"))
    assert run(w, "extract-trials") == fetch.EXIT_OK
    out = capsys.readouterr().out
    assert "5 label pairs" not in out  # pairs, not rows: four distinct
    assert "4 label pairs; 2 with no record in their patient's SIGIR list; 1 trials absent" in out
    assert "pair sigir-1 / NCT00000002" in out
    assert "pair sigir-2 / NCT00000013" in out
    assert "NCT00000013  offset" in out
    committed = read_extract(w.extract)
    assert [trial.nct_id for trial in committed.trials] == ["NCT00000013"]
    assert committed.trials[0].record == made_up_trial("NCT00000013")
    assert run(w, "check-trials") == fetch.EXIT_OK
    out = capsys.readouterr().out
    assert "every slice, hash and record equals the file's" in out
    assert not any(text in out for text in NEVER_PRINTED)


def test_the_command_never_prints_a_note_a_criterion_or_a_trial(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    w = world(tmp_path, trial_info_with("NCT00000013"))
    run(w, "extract-trials")
    run(w, "check-trials")
    run(w, "extract-trials")  # the refusal to overwrite
    captured = capsys.readouterr()
    for text in NEVER_PRINTED:
        assert text not in captured.out + captured.err


def test_a_second_extract_is_refused_before_the_big_file_is_read_and_changes_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    w = world(tmp_path, trial_info_with("NCT00000013"))
    assert run(w, "extract-trials") == fetch.EXIT_OK
    first = w.extract.read_bytes()
    (w.raw / "nih-ftp/trial_info.json").unlink()  # were it read, the error would be a missing file
    capsys.readouterr()
    assert run(w, "extract-trials") == fetch.EXIT_ERROR
    assert "write-once" in capsys.readouterr().err
    assert w.extract.read_bytes() == first


def test_a_missing_trial_file_is_named_with_the_command_that_fetches_it(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    w = world(tmp_path, None)
    assert run(w, "extract-trials") == fetch.EXIT_ERROR
    assert "fetch --only nih-trial-info" in capsys.readouterr().err
    assert not w.extract.exists()
    assert run(w, "check-trials") == fetch.EXIT_ERROR
    assert "fetch --only nih-trial-info" in capsys.readouterr().err


def test_a_trial_file_that_does_not_match_the_manifest_is_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    w = world(tmp_path, trial_info_with("NCT00000013"))
    (w.raw / "nih-ftp/trial_info.json").write_bytes(trial_info_with("NCT00000014"))
    assert run(w, "extract-trials") == fetch.EXIT_ERROR
    assert "does not match the manifest" in capsys.readouterr().err
    assert not w.extract.exists()


def test_an_absent_trial_that_trial_info_lacks_fails_and_writes_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    w = world(tmp_path, trial_info_with("NCT00000001"))
    assert run(w, "extract-trials") == fetch.EXIT_MISMATCH
    assert "NCT00000013 is not a top-level key" in capsys.readouterr().err
    assert not w.extract.exists()


def test_when_nothing_is_absent_there_is_nothing_to_extract(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    rows = [fixture_row(1, "sigir-1", "NCT00000001"), fixture_row(2, "sigir-2", "NCT00000002")]
    w = world(tmp_path, trial_info_with("NCT00000001"), rows)
    assert run(w, "extract-trials") == fetch.EXIT_MISMATCH
    assert "nothing to extract" in capsys.readouterr().err
    assert not w.extract.exists()


def test_check_fails_on_an_extract_that_no_longer_matches(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    w = world(tmp_path, trial_info_with("NCT00000013"))
    assert run(w, "extract-trials") == fetch.EXIT_OK
    mutate(w.extract, lambda d: d["trials"][0]["record"].update(brief_title="changed"))
    capsys.readouterr()
    assert run(w, "check-trials") == fetch.EXIT_MISMATCH
    err = capsys.readouterr().err
    assert "check-trials FAILED" in err
    assert "NCT00000013" in err
    assert "changed" not in err


def test_check_with_no_extract_fails_by_name(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    w = world(tmp_path, trial_info_with("NCT00000013"))
    assert run(w, "check-trials") == fetch.EXIT_MISMATCH
    assert "cannot be read" in capsys.readouterr().err


def test_the_trial_texts_marker_is_really_in_the_made_up_file(tmp_path: Path) -> None:
    """Without this, the 'never printed' tests would pass on a file that held no text to print."""
    w = world(tmp_path, trial_info_with("NCT00000013"))
    assert TRIAL_TEXT.encode() in (w.raw / "nih-ftp/trial_info.json").read_bytes()
