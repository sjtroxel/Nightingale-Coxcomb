"""The request builder is NIH's prompt, not a copy that drifted, and it refuses every non-TREC patient.

NIH's ``TrialGPT.py`` cannot be imported (it builds an Azure client at import), so its three prompt functions
are extracted with ``ast`` and run in an empty namespace. For every TREC 2021 pair, inclusion and exclusion,
the builder's system and user strings must equal theirs byte for byte: 30,874 comparisons, offline.
"""

from __future__ import annotations

import ast
from collections.abc import Callable, Iterator, Mapping
from pathlib import Path
from typing import Any

import pytest

from nightingale_coxcomb import fetch
from nightingale_coxcomb.instrument import request_builder as rb
from nightingale_coxcomb.instrument import sentences
from tests import inputs
from tests.testset_fixtures import made_up_trial

PROMPTS = inputs.ROOT / "benchmark/prompts"
# The hash of matching-v1, recorded 2026-12-07 when the files were written. The files are never edited in
# place, so this never changes; a new prompt is a new version with its own hash.
MATCHING_V1_SHA256 = "d5dcd977b8f3218ce3bfb340b30a184f77950616066aacde339cd699de103a59"

NihPrompt = Callable[[Mapping[str, Any], str, str], tuple[str, str]]


def nih_get_matching_prompt(source: str) -> NihPrompt:
    """NIH's ``parse_criteria``, ``print_trial`` and ``get_matching_prompt``, run from their own source."""
    wanted = {"parse_criteria", "print_trial", "get_matching_prompt"}
    functions: list[ast.stmt] = [
        node
        for node in ast.parse(source).body
        if isinstance(node, ast.FunctionDef) and node.name in wanted
    ]
    assert {f.name for f in functions if isinstance(f, ast.FunctionDef)} == wanted
    namespace: dict[str, Any] = {}
    exec(compile(ast.Module(body=functions, type_ignores=[]), "TrialGPT.py", "exec"), namespace)
    function = namespace["get_matching_prompt"]
    assert callable(function)
    return function  # type: ignore[no-any-return]


def prompt() -> rb.Prompt:
    return rb.load_prompt(prompts=PROMPTS)


# --- NIH's prompt, every TREC 2021 pair ---------------------------------------


def test_every_trec_2021_request_equals_nihs_prompt() -> None:
    inputs.require(
        "nih-trialgpt-prompt", "trec2021-queries", "trec2021-retrieved-trials", sentences.PUNKT_ID
    )
    source, _ = fetch.read_verified("nih-trialgpt-prompt", inputs.MANIFEST, inputs.RAW)
    nih = nih_get_matching_prompt(source.decode("utf-8"))
    the_prompt = prompt()
    trec_ids = rb.load_trec_patient_ids(inputs.MANIFEST, inputs.RAW)
    splitter = sentences.load_splitter(inputs.MANIFEST, inputs.RAW)
    pairs = rb.load_trec_pairs(inputs.MANIFEST, inputs.RAW)
    assert len(pairs) == 15_437

    notes: dict[str, sentences.NumberedNote] = {}
    ids: set[str] = set()
    compared = 0
    for pair in pairs:
        note = notes.get(pair.patient_id)
        if note is None:
            note = sentences.number_trec_note(
                pair.patient_id, pair.note, the_prompt.consent, splitter
            )
            notes[pair.patient_id] = note
        for kind in rb.KINDS:
            call = rb.build(
                patient_id=pair.patient_id,
                nct_id=pair.nct_id,
                trial=pair.trial,
                kind=kind,
                note=note,
                prompt=the_prompt,
                trec_ids=trec_ids,
            )
            system, user = nih(pair.trial, kind, note.text)
            assert call.system == system, call.request_id
            assert call.user == user, call.request_id
            assert rb.CUSTOM_ID.fullmatch(call.request_id)
            ids.add(call.request_id)
            compared += 1
    assert compared == 30_874
    assert len(ids) == compared, "request IDs are not unique"
    assert len(notes) == 75


def test_the_criterion_count_is_what_nih_numbered() -> None:
    criteria = (
        "Inclusion Criteria:\n\n  Age 18 or older\n\n  x\n\n  Signed consent form\n\n"
        "  Exclusion criteria: none listed\n\n  Pregnant"
    )
    text, count = rb.parse_criteria(criteria)
    assert text == "0. Age 18 or older\n1. Signed consent form\n2. Pregnant\n"
    assert count == 3
    assert rb.parse_criteria("") == ("", 0)


# --- the prompt files -----------------------------------------------------------


def test_the_prompt_hash_is_matching_v1s_and_stable() -> None:
    first, second = prompt(), prompt()
    assert first.sha256 == second.sha256 == MATCHING_V1_SHA256
    assert first.version == "matching-v1"


def test_the_prompt_hash_sees_bytes_move_between_files() -> None:
    assert rb.prompt_sha256([("a", b"xy"), ("b", b"z")]) != rb.prompt_sha256(
        [("a", b"x"), ("b", b"yz")]
    )


def _write_prompt(directory: Path, **override: bytes) -> None:
    directory.mkdir(parents=True)
    files = {
        "system-inclusion.txt": b"inc\n",
        "system-exclusion.txt": b"exc\n",
        "user.txt": b"P:{patient}\nT:{trial}\n",
        "consent.txt": b"consent.\n",
        **{name.replace("_", "-") + ".txt": body for name, body in override.items()},
    }
    for name, body in files.items():
        (directory / name).write_bytes(body)


def test_a_good_prompt_folder_loads(tmp_path: Path) -> None:
    _write_prompt(tmp_path / "v")
    loaded = rb.load_prompt("v", tmp_path)
    assert loaded.system == {"inclusion": "inc", "exclusion": "exc"}
    assert loaded.consent == "consent."


@pytest.mark.parametrize(
    ("override", "message"),
    [
        ({"consent": b"consent."}, "exactly one newline"),
        ({"consent": b"consent.\n\n"}, "exactly one newline"),
        ({"user": b"{trial} {patient}\n"}, "slots"),
        ({"user": b"{patient} {trial} {other}\n"}, "slots"),
        ({"user": b"{patient}\n"}, "slots"),
    ],
)
def test_a_malformed_prompt_folder_is_refused(
    tmp_path: Path, override: dict[str, bytes], message: str
) -> None:
    _write_prompt(tmp_path / "v", **override)
    with pytest.raises(rb.PromptError, match=message):
        rb.load_prompt("v", tmp_path)


# --- the guard -------------------------------------------------------------------


class Untouchable(Mapping[str, Any]):
    """A trial that fails the test if anything reads it."""

    def __getitem__(self, key: str) -> Any:
        raise AssertionError(f"the builder read the trial ({key!r}) before refusing")

    def __iter__(self) -> Iterator[str]:
        raise AssertionError("the builder read the trial before refusing")

    def __len__(self) -> int:
        raise AssertionError("the builder read the trial before refusing")


class UntouchableNote(sentences.NumberedNote):
    @property
    def text(self) -> str:
        raise AssertionError("the builder read the note before refusing")


@pytest.mark.parametrize(
    "patient_id", ["sigir-20141", "sigir-201519", "trec-20221", "", "TREC-20211"]
)
def test_a_patient_outside_trec_2021_is_refused_before_any_text_is_read(patient_id: str) -> None:
    with pytest.raises(rb.Refused, match="not a TREC 2021 patient"):
        rb.build(
            patient_id=patient_id,
            nct_id="NCT00000000",
            trial=Untouchable(),
            kind="inclusion",
            note=UntouchableNote(patient_id, (), "x"),
            prompt=prompt(),
            trec_ids=frozenset({"trec-20211", "trec-20212"}),
        )


def test_the_real_trec_ids_are_the_75_and_no_sigir() -> None:
    inputs.require("trec2021-queries")
    ids = rb.load_trec_patient_ids(inputs.MANIFEST, inputs.RAW)
    assert len(ids) == 75
    assert all(i.startswith("trec-2021") for i in ids)


def test_a_note_or_trial_for_another_pair_is_refused() -> None:
    trial = {"NCTID": "NCT00000001"}
    note = sentences.NumberedNote("trec-20212", ("0. x",), "x")
    common: dict[str, Any] = {
        "kind": "inclusion",
        "prompt": prompt(),
        "trec_ids": frozenset({"trec-20211"}),
    }
    with pytest.raises(ValueError, match="note"):
        rb.build(patient_id="trec-20211", nct_id="NCT00000001", trial=trial, note=note, **common)
    note = sentences.NumberedNote("trec-20211", ("0. x",), "x")
    with pytest.raises(ValueError, match="trial"):
        rb.build(patient_id="trec-20211", nct_id="NCT00000002", trial=trial, note=note, **common)


# --- request IDs -------------------------------------------------------------------


def test_request_ids_are_valid_custom_ids() -> None:
    assert rb.request_id("trec-20211", "NCT01234567", "inclusion") == "trec-20211__NCT01234567__inc"
    assert rb.request_id("trec-20211", "NCT01234567", "exclusion") == "trec-20211__NCT01234567__exc"
    with pytest.raises(ValueError, match="not a valid request ID"):
        rb.request_id("trec 20211", "NCT01234567", "inclusion")
    with pytest.raises(ValueError, match="not a valid request ID"):
        rb.request_id("x" * 60, "NCT01234567", "inclusion")


# --- build_test: the test-set builder's door, and no other (Phase 2 step 2) -----------------------------


def a_label_file_note(patient: str = "sigir-1") -> sentences.NumberedNote:
    consent = prompt().consent
    return sentences.from_label_file(patient, f"0. A quokka coughs.\n1. {consent}", consent)


def a_trial(nct_id: str = "NCT00000001") -> dict[str, Any]:
    return made_up_trial(nct_id, NCTID=nct_id)


class UntouchableLabelNote(sentences.NumberedNote):
    @property
    def text(self) -> str:
        raise AssertionError("build_test read the note before refusing")


def test_build_test_builds_a_call_for_a_test_patient() -> None:
    call = rb.build_test(
        patient_id="sigir-1",
        nct_id="NCT00000001",
        trial=a_trial(),
        kind="inclusion",
        note=a_label_file_note(),
        prompt=prompt(),
        test_ids=frozenset({"sigir-1", "sigir-2"}),
    )
    assert call.request_id == "sigir-1__NCT00000001__inc"
    assert call.numbering == sentences.NUMBERING_LABEL_FILE
    assert call.criterion_count == 2


@pytest.mark.parametrize(
    ("test_ids", "numbering", "message"),
    [
        (frozenset(), sentences.NUMBERING_LABEL_FILE, "non-empty set of sigir-"),
        (
            frozenset({"sigir-1", "trec-20211"}),
            sentences.NUMBERING_LABEL_FILE,
            "non-empty set of sigir-",
        ),
        (frozenset({"trec-20211"}), sentences.NUMBERING_LABEL_FILE, "non-empty set of sigir-"),
        (frozenset({"sigir-2"}), sentences.NUMBERING_LABEL_FILE, "not in the test set"),
        (frozenset({"sigir-1"}), sentences.NUMBERING_NLTK, "not 'label-file'"),
    ],
)
def test_build_test_refuses_before_any_text_is_read(
    test_ids: frozenset[str], numbering: str, message: str
) -> None:
    with pytest.raises(rb.Refused, match=message):
        rb.build_test(
            patient_id="sigir-1",
            nct_id="NCT00000001",
            trial=Untouchable(),
            kind="inclusion",
            note=UntouchableLabelNote("sigir-1", (), numbering),
            prompt=prompt(),
            test_ids=test_ids,
        )


def test_a_trec_patient_cannot_be_built_by_build_test_even_through_the_set() -> None:
    with pytest.raises(rb.Refused):
        rb.build_test(
            patient_id="trec-20211",
            nct_id="NCT00000001",
            trial=Untouchable(),
            kind="inclusion",
            note=UntouchableLabelNote("trec-20211", (), sentences.NUMBERING_LABEL_FILE),
            prompt=prompt(),
            test_ids=frozenset({"trec-20211"}),
        )


@pytest.mark.parametrize("kind", rb.KINDS)
def test_a_test_call_has_the_same_system_and_user_strings_as_build_for_the_same_text(
    kind: rb.Kind,
) -> None:
    the_prompt = prompt()
    lines = a_label_file_note().lines
    trec_note = sentences.NumberedNote("trec-20211", lines, sentences.NUMBERING_NLTK)
    trial = a_trial()
    from_build = rb.build(
        patient_id="trec-20211",
        nct_id="NCT00000001",
        trial=trial,
        kind=kind,
        note=trec_note,
        prompt=the_prompt,
        trec_ids=frozenset({"trec-20211"}),
    )
    from_build_test = rb.build_test(
        patient_id="sigir-1",
        nct_id="NCT00000001",
        trial=trial,
        kind=kind,
        note=a_label_file_note(),
        prompt=the_prompt,
        test_ids=frozenset({"sigir-1"}),
    )
    assert from_build_test.system == from_build.system
    assert from_build_test.user == from_build.user
    assert from_build_test.criterion_count == from_build.criterion_count


def test_both_public_builders_go_through_the_one_private_function(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen: list[str] = []
    real = rb._build

    def spy(**arguments: Any) -> rb.MatchingCall:
        seen.append(arguments["patient_id"])
        return real(**arguments)

    monkeypatch.setattr(rb, "_build", spy)
    rb.build(
        patient_id="trec-20211",
        nct_id="NCT00000001",
        trial=a_trial(),
        kind="inclusion",
        note=sentences.NumberedNote("trec-20211", ("0. x",), sentences.NUMBERING_NLTK),
        prompt=prompt(),
        trec_ids=frozenset({"trec-20211"}),
    )
    rb.build_test(
        patient_id="sigir-1",
        nct_id="NCT00000001",
        trial=a_trial(),
        kind="inclusion",
        note=a_label_file_note(),
        prompt=prompt(),
        test_ids=frozenset({"sigir-1"}),
    )
    assert seen == ["trec-20211", "sigir-1"]


def test_build_still_refuses_a_test_patient_even_with_a_label_file_note() -> None:
    with pytest.raises(rb.Refused, match="not a TREC 2021 patient"):
        rb.build(
            patient_id="sigir-1",
            nct_id="NCT00000001",
            trial=a_trial(),
            kind="inclusion",
            note=a_label_file_note(),
            prompt=prompt(),
            trec_ids=frozenset({"trec-20211"}),
        )
