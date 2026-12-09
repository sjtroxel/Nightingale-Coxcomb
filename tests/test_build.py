"""The test-set builder and its check (Phase 2 step 2).

Made-up inputs for the logic and the command; the real files only for the counts the build must reproduce
(Opus measured them on 2026-12-09), which run in CI too (the label file and the SIGIR file are fetched there).
**No test asserts or prints a real note, criterion or trial text**: the real-file tests compare counts, IDs
and hashes, and a failure names IDs, never a line.
"""

from __future__ import annotations

import copy
import functools
import hashlib
import json
import re
import tomllib
from pathlib import Path
from typing import Any

import pytest

from nightingale_coxcomb.instrument import request_builder as rb
from nightingale_coxcomb.instrument import sentences
from nightingale_coxcomb.instrument.request_body import canonical_bytes
from nightingale_coxcomb.run import backends
from nightingale_coxcomb.run.backends import run_anthropic_standard
from nightingale_coxcomb.testset import build, extract, sources
from nightingale_coxcomb.testset import criteria as criteria_reader
from nightingale_coxcomb.testset.__main__ import main
from nightingale_coxcomb.testset.extract import Extract, ExtractedTrial, write_extract
from nightingale_coxcomb.testset.trial_info import index, read_trial
from tests import inputs
from tests.fake_backends import FakeAnthropic, as_client, context
from tests.label_fixtures import parquet_bytes
from tests.testset_fixtures import (
    NEVER_PRINTED,
    TRIAL_TEXT,
    fixture_row,
    made_up_trial,
    sigir_bytes,
    trial_info_bytes,
    write_world,
)

PROMPTS = inputs.ROOT / "benchmark/prompts"
COMMITTED = inputs.ROOT / "benchmark/testset"
EXTRACT = inputs.ROOT / extract.EXTRACT_PATH
NOTE_WORD = "quokka"


def the_prompt() -> rb.Prompt:
    return rb.load_prompt(prompts=PROMPTS)


def a_note(word: str = NOTE_WORD) -> str:
    return f"0. A {word} coughs.\n1. {the_prompt().consent}"


# --- a made-up world --------------------------------------------------------------------------------------
#
# sigir-1 / NCT00000001: in sigir-1's own list.          sigir-2 / NCT00000001: in sigir-1's list only.
# sigir-2 / NCT00000003: in sigir-2's own list (its exclusion text numbers no criterion).
# sigir-2 / NCT00000009: in no SIGIR list at all: it is in the extract.
# Every pair is judged on both kinds.

IN_LISTS = {
    "sigir-1": ["NCT00000001"],
    "sigir-2": ["NCT00000003"],
}
PAIRS = [
    ("sigir-1", "NCT00000001"),
    ("sigir-2", "NCT00000001"),
    ("sigir-2", "NCT00000003"),
    ("sigir-2", "NCT00000009"),
]


def trial_records() -> dict[str, dict[str, Any]]:
    return {
        "NCT00000001": made_up_trial("NCT00000001"),
        "NCT00000003": made_up_trial("NCT00000003", exclusion_criteria="Exclusion Criteria:"),
        "NCT00000009": made_up_trial("NCT00000009"),
    }


def label_rows(
    pairs: list[tuple[str, str]] | None = None, skip: tuple[str, str, str] | None = None
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for patient, trial in pairs or PAIRS:
        for kind in rb.KINDS:
            if skip == (patient, trial, kind):
                continue
            rows.append(
                fixture_row(
                    len(rows) + 1, patient, trial, kind, note=a_note(f"{NOTE_WORD}-{patient}")
                )
            )
    return rows


def made_up_inputs(
    tmp_path: Path, rows: list[dict[str, Any]] | None = None, notes: dict[str, str] | None = None
) -> build.Inputs:
    the_rows = rows if rows is not None else label_rows()
    table = criteria_reader.parse_criteria(parquet_bytes(tmp_path / "criteria.parquet", the_rows))
    records = trial_records()
    sigir = sources.parse_sigir_trials(
        sigir_bytes(
            {
                patient: [{"NCTID": nct, **records[nct]} for nct in trials]
                for patient, trials in IN_LISTS.items()
            }
        ),
        "5" * 64,
    )
    ours = Extract(
        1,
        "nih-trial-info",
        "6" * 64,
        (ExtractedTrial("NCT00000009", 10, 20, "7" * 64, records["NCT00000009"]),),
    )
    return build.Inputs(
        notes=notes
        if notes is not None
        else {p: a_note(f"{NOTE_WORD}-{p}") for p in ("sigir-1", "sigir-2")},
        criteria=table,
        sigir=sigir,
        extract=ours,
        prompt=the_prompt(),
        label_file_sha256=table.sha256,
        extract_sha256="8" * 64,
    )


@pytest.fixture
def made_up(tmp_path: Path) -> build.Inputs:
    return made_up_inputs(tmp_path)


# --- the three sources and the NCTID copy -----------------------------------------------------------------


def test_each_calls_trial_comes_from_the_first_source_that_has_it(made_up: build.Inputs) -> None:
    sources_by_id = {item.call.request_id: item.trial_source for item in build.build_calls(made_up)}
    assert sources_by_id["sigir-1__NCT00000001__inc"] == "sigir-retrieved-trials"
    assert sources_by_id["sigir-2__NCT00000003__exc"] == "sigir-retrieved-trials"
    assert (
        sources_by_id["sigir-2__NCT00000001__inc"]
        == "sigir-retrieved-trials (another patient's list)"
    )
    assert sources_by_id["sigir-2__NCT00000009__inc"] == "trial-info"
    assert sources_by_id["sigir-2__NCT00000009__exc"] == "trial-info"
    assert build.TRIAL_SOURCES == (
        "sigir-retrieved-trials",
        "sigir-retrieved-trials (another patient's list)",
        "trial-info",
    )


def test_a_trial_from_the_extract_gets_its_nctid_on_a_copy_and_the_extract_is_unchanged(
    made_up: build.Inputs,
) -> None:
    before = copy.deepcopy(made_up.extract.trials[0].record)
    calls = build.build_calls(made_up)
    assert "NCTID" not in made_up.extract.trials[0].record
    assert made_up.extract.trials[0].record == before
    added = {item.call.nct_id for item in calls if item.nctid_added}
    assert added == {"NCT00000009"}
    assert not any(item.nctid_added for item in calls if item.call.nct_id != "NCT00000009")


def test_resolve_trial_copies_and_leaves_the_input_record_alone() -> None:
    record = made_up_trial("NCT00000009")
    empty = sources.SigirTrials({}, frozenset(), "0" * 64)
    trial, source, added = build.resolve_trial(
        "sigir-2", "NCT00000009", empty, {"NCT00000009": record}
    )
    assert (source, added) == ("trial-info", True)
    assert trial["NCTID"] == "NCT00000009" and trial is not record
    assert "NCTID" not in record


def test_an_extract_record_that_already_has_an_nctid_is_refused() -> None:
    empty = sources.SigirTrials({}, frozenset(), "0" * 64)
    record = made_up_trial("NCT00000009", NCTID="NCT00000009")
    with pytest.raises(build.BuilderError, match="NCT00000009"):
        build.resolve_trial("sigir-2", "NCT00000009", empty, {"NCT00000009": record})


def test_a_pair_with_no_trial_anywhere_is_refused_naming_the_pair(tmp_path: Path) -> None:
    rows = label_rows([*PAIRS, ("sigir-1", "NCT00000077")])
    with pytest.raises(build.BuilderError, match="pair sigir-1 / NCT00000077") as raised:
        build.build_calls(made_up_inputs(tmp_path, rows))
    assert TRIAL_TEXT not in str(raised.value)


def test_a_labeled_pair_whose_patient_has_no_note_is_refused(tmp_path: Path) -> None:
    notes = {"sigir-1": a_note("quokka-1")}
    with pytest.raises(build.BuilderError, match="patient sigir-2: a labeled pair has no note"):
        build.build_calls(made_up_inputs(tmp_path, notes=notes))


def test_the_notes_are_numbered_by_the_label_file_with_the_prompts_consent(
    tmp_path: Path,
) -> None:
    bad = {"sigir-1": a_note("quokka-1"), "sigir-2": "0. A quokka coughs.\n1. not the consent"}
    with pytest.raises(sentences.NumberingError, match="patient sigir-2"):
        build.build_calls(made_up_inputs(tmp_path, notes=bad))


# --- the checks before writing ----------------------------------------------------------------------------


def test_a_labeled_judgment_with_no_call_is_refused_naming_its_request_id(
    made_up: build.Inputs,
) -> None:
    built = build.build_calls(made_up)
    without = [item for item in built if item.call.request_id != "sigir-1__NCT00000001__exc"]
    with pytest.raises(build.BuilderError, match=r"no call.*sigir-1__NCT00000001__exc"):
        build.check_calls(without, made_up.criteria)


def test_a_call_with_no_labeled_row_is_refused_naming_its_request_id(tmp_path: Path) -> None:
    rows = label_rows(skip=("sigir-2", "NCT00000003", "exclusion"))
    with pytest.raises(build.BuilderError, match=r"no labeled row.*sigir-2__NCT00000003__exc"):
        build.build_calls(made_up_inputs(tmp_path, rows))


def test_a_repeated_request_id_is_refused(made_up: build.Inputs) -> None:
    built = build.build_calls(made_up)
    repeated = built[0].call.request_id
    with pytest.raises(build.BuilderError, match=rf"not unique.*{repeated}"):
        build.check_calls([*built, built[0]], made_up.criteria)


def test_the_builder_holds_no_count() -> None:
    """The counts are recorded in the TOML and pinned by the real-file tests, never written in build.py."""
    text = (inputs.ROOT / "src/nightingale_coxcomb/testset/build.py").read_text(encoding="utf-8")
    assert not re.findall(r"(?<![0-9,.])(?:210|202|1,?094|29)(?![0-9])", text)


# --- the two files ----------------------------------------------------------------------------------------


def test_the_jsonl_has_exactly_the_keys_sorted_by_request_id_in_canonical_bytes(
    made_up: build.Inputs,
) -> None:
    body = build.build_files(made_up).jsonl
    assert body.endswith(b"\n") and not body.endswith(b"\n\n")
    lines = body.split(b"\n")[:-1]
    records = [json.loads(line) for line in lines]
    assert len(records) == 8
    assert all(sorted(r) == sorted(build.RECORD_KEYS) for r in records)
    assert all(set(r) == set(build.RECORD_KEYS) for r in records)
    ids = [r["request_id"] for r in records]
    assert ids == sorted(ids) and len(set(ids)) == len(ids)
    assert all(canonical_bytes(r) == line for r, line in zip(records, lines, strict=True))
    assert build.RECORD_KEYS == (
        "request_id",
        "patient_id",
        "nct_id",
        "kind",
        "system",
        "user",
        "criterion_count",
        "prompt_version",
        "prompt_sha256",
        "numbering",
        "trial_source",
    )


def test_a_line_is_the_call_the_request_builder_makes(made_up: build.Inputs) -> None:
    by_id = {
        r["request_id"]: r
        for r in (json.loads(line) for line in build.build_files(made_up).jsonl.splitlines())
    }
    line = by_id["sigir-1__NCT00000001__inc"]
    note = sentences.from_label_file("sigir-1", made_up.notes["sigir-1"], the_prompt().consent)
    call = rb.build_test(
        patient_id="sigir-1",
        nct_id="NCT00000001",
        trial={"NCTID": "NCT00000001", **trial_records()["NCT00000001"]},
        kind="inclusion",
        note=note,
        prompt=the_prompt(),
        test_ids=frozenset({"sigir-1", "sigir-2"}),
    )
    assert (line["system"], line["user"], line["criterion_count"]) == (
        call.system,
        call.user,
        call.criterion_count,
    )
    assert line["numbering"] == "label-file"
    assert line["prompt_sha256"] == the_prompt().sha256 and line["prompt_version"] == "matching-v1"


def test_the_toml_reads_back_and_records_the_inputs_the_counts_and_the_jsonls_hash(
    made_up: build.Inputs,
) -> None:
    built = build.build_files(made_up)
    document = tomllib.loads(built.toml.decode("utf-8"))
    assert (document["version"], document["builder_version"]) == (1, build.BUILDER_VERSION)
    assert document["inputs"] == {
        "label_file_sha256": made_up.label_file_sha256,
        "sigir_trials_sha256": "5" * 64,
        "trial_extract_sha256": "8" * 64,
        "prompt_version": "matching-v1",
        "prompt_sha256": the_prompt().sha256,
    }
    calls = document["calls"]
    assert calls["count"] == 8
    assert calls["by_trial_source"] == {
        "sigir-retrieved-trials": 4,
        "sigir-retrieved-trials (another patient's list)": 2,
        "trial-info": 2,
    }
    # Inclusion: 2 criteria on each of 4 calls; exclusion: 1 on each of 3 calls and none on NCT00000003's.
    assert calls["criteria_shown"] == 4 * 2 + 3 * 1
    assert calls["zero_criteria"] == ["sigir-2__NCT00000003__exc"]
    assert calls["nctid_added"] == ["NCT00000009"]
    assert calls["largest_criterion_count"] == 2
    assert calls["largest_criterion_request_ids"] == [
        "sigir-1__NCT00000001__inc",
        "sigir-2__NCT00000001__inc",
        "sigir-2__NCT00000003__inc",
        "sigir-2__NCT00000009__inc",
    ]
    assert document["file"] == {
        "name": "testset-v1.jsonl",
        "bytes": len(built.jsonl),
        "lines": 8,
        "sha256": hashlib.sha256(built.jsonl).hexdigest(),
    }


def test_the_build_is_deterministic(made_up: build.Inputs) -> None:
    assert build.build_files(made_up).jsonl == build.build_files(made_up).jsonl
    assert build.build_files(made_up).toml == build.build_files(made_up).toml


# --- write once, and the check ----------------------------------------------------------------------------


def test_write_makes_both_files_and_the_check_passes_on_them(
    made_up: build.Inputs, tmp_path: Path
) -> None:
    out = tmp_path / "out"
    written = build.write(made_up, out)
    assert (out / "testset-v1.jsonl").read_bytes() == written.jsonl
    assert (out / "testset-v1.toml").read_bytes() == written.toml
    assert build.check(made_up, out).jsonl == written.jsonl


@pytest.mark.parametrize("existing", ["testset-v1.jsonl", "testset-v1.toml", "both"])
def test_write_refuses_if_either_file_exists_and_writes_nothing(
    made_up: build.Inputs, tmp_path: Path, existing: str
) -> None:
    names = ["testset-v1.jsonl", "testset-v1.toml"] if existing == "both" else [existing]
    for name in names:
        (tmp_path / name).write_bytes(b"keep me")
    with pytest.raises(build.NotRunnable, match="write-once"):
        build.write(made_up, tmp_path)
    assert {p.name for p in tmp_path.iterdir() if p.name.startswith("testset")} == set(names)
    assert all((tmp_path / name).read_bytes() == b"keep me" for name in names)


def test_the_check_names_the_file_and_the_first_differing_line_never_the_line(
    made_up: build.Inputs, tmp_path: Path
) -> None:
    build.write(made_up, tmp_path)
    path = tmp_path / "testset-v1.jsonl"
    lines = path.read_bytes().split(b"\n")
    lines[2] = lines[2].replace(b"coughs", b"coughz")
    path.write_bytes(b"\n".join(lines))
    with pytest.raises(build.Mismatch, match=r"testset-v1\.jsonl.*first at line 3$") as raised:
        build.check(made_up, tmp_path)
    assert NOTE_WORD not in str(raised.value) and "coughs" not in str(raised.value)


def test_a_one_byte_change_in_the_toml_is_named(made_up: build.Inputs, tmp_path: Path) -> None:
    build.write(made_up, tmp_path)
    path = tmp_path / "testset-v1.toml"
    path.write_bytes(path.read_bytes().replace(b"count = 8", b"count = 9"))
    with pytest.raises(build.Mismatch, match=r"testset-v1\.toml.*first at line \d+$"):
        build.check(made_up, tmp_path)


def test_a_file_with_a_missing_or_extra_line_is_a_difference(
    made_up: build.Inputs, tmp_path: Path
) -> None:
    build.write(made_up, tmp_path)
    path = tmp_path / "testset-v1.jsonl"
    full = path.read_bytes()
    path.write_bytes(full + b"\n")
    with pytest.raises(build.Mismatch, match="first at line 10"):
        build.check(made_up, tmp_path)
    path.write_bytes(b"\n".join(full.split(b"\n")[:-2]) + b"\n")
    with pytest.raises(build.Mismatch, match="first at line 8"):
        build.check(made_up, tmp_path)


def test_a_missing_file_is_an_error_not_a_pass(made_up: build.Inputs, tmp_path: Path) -> None:
    with pytest.raises(build.NotRunnable, match=r"testset-v1\.jsonl"):
        build.check(made_up, tmp_path)
    build.write(made_up, tmp_path / "x")
    (tmp_path / "x" / "testset-v1.toml").unlink()
    with pytest.raises(build.NotRunnable, match=r"testset-v1\.toml"):
        build.check(made_up, tmp_path / "x")


# --- a test call is not a TREC call: the runner still refuses it -----------------------------------------


def test_a_test_call_handed_to_the_runners_guard_is_refused(
    made_up: build.Inputs, tmp_path: Path
) -> None:
    call = build.build_calls(made_up)[0].call
    assert call.patient_id.startswith("sigir-")
    with pytest.raises(rb.Refused, match="sigir-1"):
        backends.check_calls([call], context(tmp_path / "unused"))
    run = tmp_path / "run"
    run.mkdir()
    fake = FakeAnthropic()
    with pytest.raises(rb.Refused, match="sigir-1"):
        run_anthropic_standard(as_client(fake), [call], context(run))
    assert fake.sent == [] and list(run.iterdir()) == []


# --- the command, end to end, on a made-up world ----------------------------------------------------------


def command_world(tmp_path: Path) -> tuple[Any, list[str]]:
    records = trial_records()
    trial_info = trial_info_bytes({"NCT00000009": records["NCT00000009"]})
    sigir = sigir_bytes(
        {p: [{"NCTID": n, **records[n]} for n in trials] for p, trials in IN_LISTS.items()}
    )
    world = write_world(tmp_path, label_rows(), sigir, trial_info)
    # The label rows' notes are what the label file would hold: each patient's own, numbered.
    found = index(trial_info)
    write_extract(
        world.extract,
        hashlib.sha256(trial_info).hexdigest(),
        [read_trial(trial_info, found, "NCT00000009")],
    )
    out = tmp_path / "out"
    flags = [
        "--manifest",
        str(world.manifest),
        "--raw",
        str(world.raw),
        "--extract",
        str(world.extract),
        "--out",
        str(out),
    ]
    return world, flags


def test_the_command_builds_checks_and_refuses_to_overwrite(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(inputs.ROOT)
    _, flags = command_world(tmp_path)
    assert main(["check", *flags]) == 2  # nothing built yet: could not run
    assert main(["build", *flags]) == 0
    assert main(["build", *flags]) == 2  # write-once
    assert main(["check", *flags]) == 0
    seen = capsys.readouterr()
    for text in (seen.out, seen.err):
        assert not [marker for marker in NEVER_PRINTED if marker in text]
        assert NOTE_WORD not in text
    assert "8 calls" in seen.out and "trial-info 2" in seen.out
    jsonl = tmp_path / "out" / "testset-v1.jsonl"
    jsonl.write_bytes(jsonl.read_bytes().replace(b"coughs", b"coughz", 1))
    assert main(["check", *flags]) == 1
    assert "first at line" in capsys.readouterr().err


def test_the_command_refuses_an_extract_from_another_trial_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(inputs.ROOT)
    world, flags = command_world(tmp_path)
    document = json.loads(world.extract.read_text(encoding="utf-8"))
    document["source_sha256"] = "9" * 64
    world.extract.write_text(json.dumps(document), encoding="utf-8")
    assert main(["build", *flags]) == 1
    assert "manifest's hash" in capsys.readouterr().err


def test_with_trial_info_is_for_check_only() -> None:
    with pytest.raises(SystemExit):
        main(["build", "--with-trial-info"])


# --- the real files: the counts the build must reproduce --------------------------------------------------

REAL_COUNT = 210
REAL_BY_SOURCE = {
    "sigir-retrieved-trials": 202,
    "sigir-retrieved-trials (another patient's list)": 2,
    "trial-info": 6,
}
REAL_CRITERIA_SHOWN = 1_094
REAL_LARGEST = 29
REAL_ZERO_CRITERIA = ["sigir-201519__NCT00806091__exc", "sigir-201519__NCT02213809__exc"]
REAL_NCTID_ADDED = ["NCT00373048", "NCT00497471", "NCT01139632"]
LARGE_FILE_HOOK_BYTES = 1024 * 1024  # `check-added-large-files --maxkb=1024`


@functools.cache
def real_built() -> build.Built:
    inputs.require("hf-criterion-labels", "sigir-retrieved-trials")
    return build.build_files(build.load_inputs(inputs.MANIFEST, inputs.RAW, EXTRACT, PROMPTS))


def real_document() -> dict[str, Any]:
    return tomllib.loads(real_built().toml.decode("utf-8"))


def test_the_real_build_has_the_counts_opus_measured() -> None:
    calls = real_document()["calls"]
    assert calls["count"] == REAL_COUNT
    assert calls["by_trial_source"] == REAL_BY_SOURCE
    assert calls["criteria_shown"] == REAL_CRITERIA_SHOWN
    assert calls["largest_criterion_count"] == REAL_LARGEST
    assert calls["zero_criteria"] == REAL_ZERO_CRITERIA
    assert calls["nctid_added"] == REAL_NCTID_ADDED


def test_every_real_judgment_has_a_call_and_every_call_a_judgment() -> None:
    inputs.require("hf-criterion-labels", "sigir-retrieved-trials")
    table = criteria_reader.load_criteria(inputs.MANIFEST, inputs.RAW)
    labeled = {(r.patient_id, r.trial_id, r.kind) for r in table.rows}
    made = {(i.call.patient_id, i.call.nct_id, i.call.kind) for i in real_built().calls}
    assert len(labeled) == len(made) == REAL_COUNT
    assert labeled == made


def test_every_real_call_is_a_label_file_test_call_with_matching_v1() -> None:
    built = real_built()
    assert {i.call.numbering for i in built.calls} == {"label-file"}
    assert {i.call.prompt_sha256 for i in built.calls} == {the_prompt().sha256}
    assert all(i.call.patient_id.startswith("sigir-") for i in built.calls)
    assert [i.call.request_id for i in built.calls] == sorted(
        i.call.request_id for i in built.calls
    )


def test_the_real_jsonl_fits_under_the_large_file_hook() -> None:
    assert len(real_built().jsonl) < LARGE_FILE_HOOK_BYTES


def test_the_committed_test_set_equals_the_real_build() -> None:
    built = real_built()
    assert (COMMITTED / "testset-v1.jsonl").read_bytes() == built.jsonl
    assert (COMMITTED / "testset-v1.toml").read_bytes() == built.toml
    document = tomllib.loads((COMMITTED / "testset-v1.toml").read_text(encoding="utf-8"))
    assert document["file"]["sha256"] == hashlib.sha256(built.jsonl).hexdigest()
