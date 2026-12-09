"""The sentence numbering equals NIH's, on every TREC 2021 note (Phase 1 IMPLEMENTATION doc §4).

NIH's numbering is ``run_matching.py``'s loop at the pinned commit. Its lines are extracted with ``ast`` (the
script cannot be imported: it imports ``TrialGPT``, which builds an Azure client) and run with nltk's own
``sent_tokenize``, loading Punkt the way nltk does, from a data folder unpacked from the pinned zip. Ours
loads the same zip with ``zipfile``. Equal output on all 75 notes proves both the numbering and the loader.
"""

from __future__ import annotations

import ast
import json
import zipfile
from collections.abc import Callable, Iterator
from pathlib import Path

import nltk
import nltk.tokenize
import pytest

from nightingale_coxcomb import fetch
from nightingale_coxcomb.instrument import sentences
from nightingale_coxcomb.instrument.request_builder import load_prompt
from nightingale_coxcomb.testset import notes as real_notes
from tests import inputs


def nih_numbering_loop(run_matching: str) -> Callable[[str], str]:
    """``run_matching.py``'s numbering lines, from the split to the join, as a function."""
    loop = next(node for node in ast.walk(ast.parse(run_matching)) if isinstance(node, ast.For))
    body = loop.body
    first = next(i for i, stmt in enumerate(body) if "sent_tokenize" in ast.unparse(stmt))
    last = next(
        i for i, stmt in enumerate(body) if ast.unparse(stmt).startswith("patient = '\\n'.join(")
    )
    statements = body[first : last + 1]
    assert len(statements) == 4, [ast.unparse(s) for s in statements]
    code = compile(ast.Module(body=statements, type_ignores=[]), "run_matching.py", "exec")

    def number(note: str) -> str:
        namespace: dict[str, object] = {
            "patient": note,
            "sent_tokenize": nltk.tokenize.sent_tokenize,
        }
        exec(code, namespace)
        result = namespace["patient"]
        assert isinstance(result, str)
        return result

    return number


@pytest.fixture(scope="module")
def nltk_from_the_pinned_zip(tmp_path_factory: pytest.TempPathFactory) -> Iterator[None]:
    """nltk's own loader, pointed at the English model unpacked from the pinned zip, and nothing else."""
    inputs.require(sentences.PUNKT_ID)
    body, _ = fetch.read_verified(sentences.PUNKT_ID, inputs.MANIFEST, inputs.RAW)
    data = tmp_path_factory.mktemp("nltk_data")
    target = data / "tokenizers"
    target.mkdir()
    zip_path = data / "punkt_tab.zip"
    zip_path.write_bytes(body)
    with zipfile.ZipFile(zip_path) as archive:
        members = [m for m in archive.namelist() if m.startswith(sentences.LANGUAGE_DIR)]
        archive.extractall(target, members)
    saved = list(nltk.data.path)
    nltk.data.path[:] = [str(data)]
    nltk.tokenize._get_punkt_tokenizer.cache_clear()
    try:
        yield
    finally:
        nltk.data.path[:] = saved
        nltk.tokenize._get_punkt_tokenizer.cache_clear()


@pytest.mark.usefixtures("nltk_from_the_pinned_zip")
def test_the_numbering_equals_nihs_on_every_trec_2021_note() -> None:
    inputs.require("nih-run-matching", "trec2021-retrieved-trials")
    script, _ = fetch.read_verified("nih-run-matching", inputs.MANIFEST, inputs.RAW)
    nih = nih_numbering_loop(script.decode("utf-8"))
    trials, _ = fetch.read_verified("trec2021-retrieved-trials", inputs.MANIFEST, inputs.RAW)
    splitter = sentences.load_splitter(inputs.MANIFEST, inputs.RAW)
    consent = load_prompt(prompts=inputs.ROOT / "benchmark/prompts").consent

    notes = [(instance["patient_id"], instance["patient"]) for instance in json.loads(trials)]
    assert len(notes) == 75
    for patient_id, note in notes:
        ours = sentences.number_trec_note(patient_id, note, consent, splitter)
        assert ours.text == nih(note), patient_id
        assert ours.numbering == sentences.NUMBERING_NLTK
        assert ours.lines[-1].endswith(consent)


def test_a_zip_that_does_not_match_the_manifest_is_refused(tmp_path: Path) -> None:
    """The splitter never loads a model the manifest does not name."""
    inputs.require(sentences.PUNKT_ID)
    entries = {e.id: e for e in fetch.load_manifest(inputs.MANIFEST)}
    dest = tmp_path / entries[sentences.PUNKT_ID].dest
    dest.parent.mkdir(parents=True)
    body = (inputs.RAW / entries[sentences.PUNKT_ID].dest).read_bytes()
    dest.write_bytes(body[:-1] + bytes([body[-1] ^ 1]))
    with pytest.raises(fetch.CheckFailed, match="does not match"):
        sentences.load_splitter(inputs.MANIFEST, tmp_path)


def test_numbering_starts_at_zero_and_ends_with_consent() -> None:
    inputs.require(sentences.PUNKT_ID)
    splitter = sentences.load_splitter(inputs.MANIFEST, inputs.RAW)
    note = sentences.number_trec_note(
        "trec-20211", "A 45-year-old man. He has a cough.", "CONSENT.", splitter
    )
    assert note.lines == ("0. A 45-year-old man.", "1. He has a cough.", "2. CONSENT.")
    assert note.text == "0. A 45-year-old man.\n1. He has a cough.\n2. CONSENT."
    assert (
        splitter.sha256
        == {e.id: e for e in fetch.load_manifest(inputs.MANIFEST)}[sentences.PUNKT_ID].sha256
    )


def test_the_loop_extractor_reads_nihs_four_lines() -> None:
    """The extractor has teeth: it finds exactly NIH's split, append, number and join."""
    inputs.require("nih-run-matching")
    script, _ = fetch.read_verified("nih-run-matching", inputs.MANIFEST, inputs.RAW)
    tree = ast.parse(script.decode("utf-8"))
    loop = next(node for node in ast.walk(tree) if isinstance(node, ast.For))
    text = "\n".join(ast.unparse(s) for s in loop.body)
    assert "sents = sent_tokenize(patient)" in text
    assert "sents.append(" in text
    assert "sents = [f'{idx}. {sent}' for idx, sent in enumerate(sents)]" in text


# --- the label file's numbering: read, checked, never made (Phase 2 step 2) -----------------------------

CONSENT = "Zebra consent sentence."
GOOD_NOTE = f"0. A quokka coughs.\n1. It is tired.\n2. {CONSENT}"
# Nonsense words that appear in no error message's template: a message that holds one has quoted the note.
NOTE_WORDS = ("quokka", "coughs", "tired", "Zebra")


def test_a_good_label_file_note_round_trips() -> None:
    note = sentences.from_label_file("sigir-1", GOOD_NOTE, CONSENT)
    assert note.lines == ("0. A quokka coughs.", "1. It is tired.", f"2. {CONSENT}")
    assert note.text == GOOD_NOTE
    assert note.patient_id == "sigir-1"
    assert note.numbering == sentences.NUMBERING_LABEL_FILE == "label-file"


def test_a_note_of_only_the_consent_sentence_is_good() -> None:
    assert sentences.from_label_file("sigir-1", f"0. {CONSENT}", CONSENT).text == f"0. {CONSENT}"


def test_a_note_with_ten_or_more_sentences_numbers_in_decimal() -> None:
    lines = [f"{n}. s{n}" for n in range(11)] + [f"11. {CONSENT}"]
    note = sentences.from_label_file("sigir-1", "\n".join(lines), CONSENT)
    assert len(note.lines) == 12


BAD_NOTES = {
    "a gap": f"0. A quokka coughs.\n2. {CONSENT}",
    "a start at 1": f"1. A quokka coughs.\n2. {CONSENT}",
    "a leading zero": f"0. A quokka coughs.\n01. {CONSENT}",
    "a zero-padded start": f"00. A quokka coughs.\n1. {CONSENT}",
    "a line with no number": f"0. A quokka coughs.\nIt is tired.\n2. {CONSENT}",
    "no full stop": f"0 A quokka coughs.\n1. {CONSENT}",
    "no space after the full stop": f"0.A quokka coughs.\n1. {CONSENT}",
    "an empty sentence": f"0. A quokka coughs.\n1. \n2. {CONSENT}",
    "a sentence-less line": f"0. A quokka coughs.\n1.\n2. {CONSENT}",
    "a last line that is not the consent": "0. A quokka coughs.\n1. It is tired.",
    "a consent that differs by one character": f"0. A quokka coughs.\n1. {CONSENT[:-1]}",
    "a trailing newline": GOOD_NOTE + "\n",
    "a blank line between": f"0. A quokka coughs.\n\n1. {CONSENT}",
    "an empty note": "",
    "a non-decimal number": f"0. A quokka coughs.\n{chr(0x661)}. {CONSENT}",
}


@pytest.mark.parametrize("name", list(BAD_NOTES))
def test_a_note_the_label_file_does_not_number_so_is_refused_without_quoting_it(name: str) -> None:
    with pytest.raises(sentences.NumberingError, match=r"^patient sigir-7") as raised:
        sentences.from_label_file("sigir-7", BAD_NOTES[name], CONSENT)
    message = str(raised.value)
    assert not [word for word in NOTE_WORDS if word in message], "the error quotes the note"


def test_the_error_names_the_line_and_is_a_value_error() -> None:
    with pytest.raises(sentences.NumberingError, match="line 1:"):
        sentences.from_label_file("sigir-7", BAD_NOTES["a gap"], CONSENT)
    assert issubclass(sentences.NumberingError, ValueError)


def test_every_real_label_file_note_is_numbered_and_agrees_with_punkt() -> None:
    """53 of 53 notes pass; for the 52 that `queries.jsonl` has, the pinned Punkt gives the same lines.

    This records Phase 2 §6.3's Punkt agreement. It reads the test patients' notes and never prints one: a
    disagreement is reported by patient ID only.
    """
    inputs.require("hf-criterion-labels", "sigir-queries", "nltk-punkt-tab")
    consent = load_prompt(prompts=inputs.ROOT / "benchmark/prompts").consent
    notes = real_notes.load_notes(inputs.MANIFEST, inputs.RAW).by_patient
    assert len(notes) == 53
    numbered = {
        patient: sentences.from_label_file(patient, note, consent)
        for patient, note in notes.items()
    }
    assert all(n.numbering == sentences.NUMBERING_LABEL_FILE for n in numbered.values())

    queries, _ = fetch.read_verified("sigir-queries", inputs.MANIFEST, inputs.RAW)
    texts = {
        row["_id"]: row["text"]
        for row in (json.loads(line) for line in queries.decode("utf-8").splitlines() if line)
    }
    splitter = sentences.load_splitter(inputs.MANIFEST, inputs.RAW)
    shared = sorted(set(notes) & set(texts))
    disagree = [
        patient
        for patient in shared
        if sentences.number_trec_note(patient, texts[patient], consent, splitter).lines
        != numbered[patient].lines
    ]
    assert disagree == []
    assert len(shared) == 52
    assert len(set(notes) - set(texts)) == 1
