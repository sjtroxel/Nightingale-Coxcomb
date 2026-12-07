"""A patient note's numbered sentences, as NIH's pipeline numbers a TREC note.

``run_matching.py`` (NIH's, at the pinned commit) splits each note with nltk's ``sent_tokenize``, appends the
consent sentence, and numbers from 0 (``f"{idx}. {sent}"``), one sentence per line. This module does the same,
with one difference that changes no output: Punkt's English model is read from the pinned, checksummed
``punkt_tab.zip`` (``benchmark/inputs/manifest.toml``, id ``nltk-punkt-tab``) with Python's ``zipfile``, never
through nltk's data path. A model in the user's home folder, or one nltk's downloader fetched, can
therefore never be picked up. The four model files are decoded by nltk's own ``PunktDecoder``, exactly as
nltk's loader decodes them, and ``tests/test_sentences.py`` checks the output against ``run_matching.py``'s
own loop on every TREC 2021 note.

The request builder takes the numbered sentences as input and never numbers them itself (Phase 1 scope doc
amendment item 1): Phase 2 numbers the test notes as the label file does.
"""

from __future__ import annotations

import io
import zipfile
from dataclasses import dataclass
from pathlib import Path

from nltk.tabdata import PunktDecoder
from nltk.tokenize.punkt import PunktParameters, PunktSentenceTokenizer

from nightingale_coxcomb import fetch

PUNKT_ID = "nltk-punkt-tab"
LANGUAGE_DIR = "punkt_tab/english/"

# How a note's sentences were numbered; recorded with every request. Phase 2 adds the label file's.
NUMBERING_NLTK = "nltk-punkt-tab"


@dataclass(frozen=True)
class Splitter:
    """Punkt's English sentence splitter, and the SHA-256 of the zip its model came from."""

    tokenizer: PunktSentenceTokenizer
    sha256: str

    def split(self, text: str) -> list[str]:
        # sent_tokenize(text) is exactly PunktTokenizer("english").tokenize(text) (nltk 3.10.4).
        return [str(sentence) for sentence in self.tokenizer.tokenize(text)]


def load_splitter(manifest: Path = fetch.MANIFEST, raw: Path = fetch.RAW) -> Splitter:
    """Punkt's English model from the pinned zip, checked against the manifest on the bytes it reads."""
    body, entry = fetch.read_verified(PUNKT_ID, manifest, raw)
    decoder = PunktDecoder()
    params = PunktParameters()
    with zipfile.ZipFile(io.BytesIO(body)) as archive:

        def model_file(name: str) -> io.TextIOWrapper:
            return io.TextIOWrapper(archive.open(LANGUAGE_DIR + name), encoding="utf-8")

        # The order and the decoders are nltk's own load_punkt_params (nltk/tokenize/punkt.py, 3.10.4).
        with model_file("collocations.tab") as f:
            params.collocations = set(decoder.tab2tups(f))
        with model_file("sent_starters.txt") as f:
            params.sent_starters = decoder.txt2set(f)
        with model_file("abbrev_types.txt") as f:
            params.abbrev_types = decoder.txt2set(f)
        with model_file("ortho_context.tab") as f:
            params.ortho_context = decoder.tab2intdict(f)
    # As nltk's PunktTokenizer builds itself: a bare tokenizer, then the loaded parameters.
    tokenizer = PunktSentenceTokenizer()
    tokenizer._params = params
    return Splitter(tokenizer, entry.sha256)


@dataclass(frozen=True)
class NumberedNote:
    """A note's sentences, each led by its number (``"0. ..."``), and how they were numbered."""

    patient_id: str
    lines: tuple[str, ...]
    numbering: str

    @property
    def text(self) -> str:
        return "\n".join(self.lines)


def number_trec_note(patient_id: str, note: str, consent: str, splitter: Splitter) -> NumberedNote:
    """``run_matching.py``'s numbering: split, append the consent sentence, number from 0."""
    sentences = splitter.split(note)
    sentences.append(consent)
    return NumberedNote(
        patient_id,
        tuple(f"{index}. {sentence}" for index, sentence in enumerate(sentences)),
        NUMBERING_NLTK,
    )
