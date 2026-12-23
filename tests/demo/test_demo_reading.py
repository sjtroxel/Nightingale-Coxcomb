"""The reading-level counts. The syllable counts below were counted by hand."""

from __future__ import annotations

import math

import pytest

from nightingale_coxcomb.demo import reading

BY_HAND = """
cancer 2 tumor 2 the 1 child 1 doctor 2 medicine 3 chemotherapy 5 radiation 4 surgery 3 disease 2
treatment 2 study 2 trial 2 medulloblastoma 6 neuroblastoma 5 osteosarcoma 6 leukemia 4 lymphoblastic 4
relapse 2 recurrent 3 biopsy 3 marrow 2 transplant 2 infection 3 allergy 3 pregnant 2 pregnancy 3 blood 1
count 1 weeks 1 months 1 years 1 age 1 ages 2 placed 1 used 1 needed 2 wanted 2 tested 2 based 1 stopped 1
given 2 taken 2 before 2 after 2 care 1 team 1 story 2 says 1 doesn't 2 isn't 2 people 2 table 2 simple 2
antibody 4 immune 2 therapy 3 dose 1 doses 2 organ 2 liver 2 kidney 2 heart 1 lung 1 bone 1 patient 2
parent 2 area 3 idea 3 going 2 science 2 quiet 2 lion 2 times 1 tissue 2 allowed 2 called 1 little 2
severe 2 active 2 increase 2 bilirubin 4 creatinine 4 platelet 2 neutrophil 3 hemoglobin 4 metastatic 4
"""
WORDS = list(zip(BY_HAND.split()[::2], BY_HAND.split()[1::2], strict=True))


@pytest.mark.parametrize(("word", "count"), WORDS)
def test_syllables_as_counted_by_hand(word: str, count: str) -> None:
    assert reading.syllables(word) == int(count)


def test_numbers_and_hyphenated_words() -> None:
    assert reading.syllables("1.73") == 1
    assert reading.syllables("well-known") == 2
    assert reading.syllables("Sam's") == 1


def test_there_are_enough_words_counted_by_hand() -> None:
    assert len(WORDS) >= 60


@pytest.mark.parametrize(
    ("text", "count"),
    [
        ("Sam had surgery. Sam takes medicine.", 2),
        ("The dose is 1.73 m2 a day.", 1),
        ("The dose is 1.73 m2. 2 doses follow.", 1),
        ("The limit is 1.73 m2. Her doctor checks it.", 2),
        ("Ask Dr. Smith, e.g. about the U.S. study.", 1),
        ("Is it done? Yes! Ask them", 3),
        ("No end mark here", 1),
    ],
)
def test_where_a_sentence_ends(text: str, count: int) -> None:
    assert reading.counts(text).sentences == count


def test_the_formulas() -> None:
    text = "Sam had surgery. The doctor checked."
    found = reading.counts(text)
    assert (found.sentences, found.words, found.polysyllables) == (2, 6, 1)
    assert reading.flesch_kincaid(text) == pytest.approx(
        0.39 * 6 / 2 + 11.8 * found.syllables / 6 - 15.59
    )
    assert reading.smog([text]) == pytest.approx(1.0430 * math.sqrt(1 * 30 / 2) + 3.1291)


def test_smog_pools_its_texts() -> None:
    assert reading.smog(["Sam had surgery", "The doctor checked."]) == pytest.approx(
        reading.smog(["Sam had surgery. The doctor checked."])
    )


@pytest.mark.parametrize("text", ["", "   ", "..."])
def test_no_text_is_refused_not_zero(text: str) -> None:
    with pytest.raises(ValueError, match="no text"):
        reading.flesch_kincaid(text)
    with pytest.raises(ValueError, match="no text"):
        reading.smog([text])
