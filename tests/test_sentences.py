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
