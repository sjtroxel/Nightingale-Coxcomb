"""The memorization probe's rule, on made-up notes only: no patient note is read in this phase.

The cuts are worked out by hand in each test. The held-back half used for the match tests is two sentences,

    "The patient was admitted with chest pain and shortness of breath on"
    "arrival to the emergency department yesterday evening."

whose words, numbered, are: the 1, patient 2, was 3, admitted 4, with 5, chest 6, pain 7, and 8, shortness 9,
of 10, breath 11, on 12, arrival 13, to 14, the 15, emergency 16, department 17, yesterday 18, evening 19.
The words run across the sentence boundary ("on" ends the first sentence, "arrival" starts the second).

Mutation checks recorded in the Phase 1.5 IMPLEMENTATION doc §14a.
"""

from __future__ import annotations

import random

import pytest

from nightingale_coxcomb.instrument.intervals import SEED
from nightingale_coxcomb.instrument.memorization import (
    MATCH_WORDS,
    PROBE_COUNT,
    MatchResult,
    MemorizationError,
    ProbeSummary,
    UnprobeableNote,
    match_continuation,
    probe_patients,
    split_note,
    summarize_probe,
    words,
)

HELD_BACK = (
    "The patient was admitted with chest pain and shortness of breath on",
    "arrival to the emergency department yesterday evening.",
)
SENTINEL = "SENTINEL-NOTE-TEXT-4419"

# --- which notes ----------------------------------------------------------------------

FIFTY_THREE = [f"p{i:02d}" for i in range(53)]
# What ``random.Random(20261202).sample(sorted(ids), 10)`` returns for these 53 IDs on the installed Python
# (3.13.14), pinned so a change of seed, of ``sample`` or of the order the IDs are sorted in fails loudly.
PINNED_SAMPLE = ("p10", "p39", "p19", "p00", "p46", "p08", "p32", "p15", "p34", "p45")


def test_the_seed_is_the_projects_analysis_seed() -> None:
    assert SEED == 20261202
    assert (PROBE_COUNT, MATCH_WORDS) == (10, 10)


def test_the_probe_sample_is_pinned_on_fifty_three_constructed_ids() -> None:
    assert probe_patients(FIFTY_THREE) == PINNED_SAMPLE


def test_the_sample_is_taken_from_the_sorted_ids_whatever_the_order_given() -> None:
    shuffled = list(FIFTY_THREE)
    random.Random(1).shuffle(shuffled)
    assert shuffled != FIFTY_THREE
    assert probe_patients(shuffled) == PINNED_SAMPLE
    assert probe_patients(reversed(FIFTY_THREE)) == PINNED_SAMPLE  # any iterable
    assert probe_patients(FIFTY_THREE) == tuple(random.Random(SEED).sample(sorted(FIFTY_THREE), 10))


def test_the_sample_is_ten_distinct_patients_returned_in_sampled_order() -> None:
    sample = probe_patients(FIFTY_THREE)
    assert len(sample) == len(set(sample)) == 10
    assert set(sample) <= set(FIFTY_THREE)
    assert sample != tuple(sorted(sample))  # sampled order, not sorted


def test_exactly_ten_ids_come_back_as_a_permutation_of_them() -> None:
    ten = [f"q{i}" for i in range(10)]
    assert sorted(probe_patients(ten)) == ten


def test_the_sample_refuses_too_few_a_repeat_or_a_bad_id() -> None:
    with pytest.raises(MemorizationError, match="9 patient IDs"):
        probe_patients(FIFTY_THREE[:9])
    with pytest.raises(MemorizationError, match=r"repeated.*p03"):
        probe_patients([*FIFTY_THREE, "p03"])
    with pytest.raises(MemorizationError, match="non-empty strings"):
        probe_patients([*FIFTY_THREE[:20], ""])
    with pytest.raises(MemorizationError, match="non-empty strings"):
        probe_patients([*FIFTY_THREE[:20], 7])  # type: ignore[list-item]


# --- the first half -------------------------------------------------------------------


def chars(*lengths: int) -> list[str]:
    """Sentences of exactly these character counts, made of one-letter words: ``"x x x "`` cut to length,
    so a sentence of ``n`` characters has ``ceil(n / 2)`` words (20 characters are 10 words)."""
    return [("x " * length)[:length] for length in lengths]


def test_the_helpers_sentences_have_the_lengths_and_words_stated() -> None:
    assert [len(sentence) for sentence in chars(20, 21, 1)] == [20, 21, 1]
    assert [len(words(sentence)) for sentence in chars(20, 21, 1)] == [10, 11, 1]


def test_the_cut_is_after_the_first_sentence_that_reaches_half() -> None:
    """Lengths 40, 20, 60, 20: total 140. Running 40 (80 < 140), 60 (120 < 140), 120 (240 >= 140): cut after
    the third. The held-back half is 20 characters, 10 words."""
    sentences = chars(40, 20, 60, 20)
    given, held_back = split_note(sentences)
    assert given == tuple(sentences[:3])
    assert held_back == tuple(sentences[3:])


def test_a_sentence_that_lands_exactly_on_half_is_in_the_given_half() -> None:
    """Lengths 30, 30, 30, 30: total 120. After two sentences the running count is 60 and 2 x 60 == 120, so
    the cut is there (a strict ``>`` would take a third sentence)."""
    sentences = chars(30, 30, 30, 30)
    given, held_back = split_note(sentences)
    assert (len(given), len(held_back)) == (2, 2)


def test_the_first_sentence_alone_can_be_the_given_half() -> None:
    """Lengths 100, 10, 10: 2 x 100 = 200 >= 120. The held-back half is two sentences of 5 words each, 10
    in all, counted across the boundary."""
    given, held_back = split_note(chars(100, 10, 10))
    assert (len(given), len(held_back)) == (1, 2)


def test_an_odd_total_is_cut_in_integers_without_a_float() -> None:
    """Lengths 20, 31, 20: total 71, half 35.5. Running 20 (40 < 71), 51 (102 >= 71): cut after the second."""
    given, held_back = split_note(chars(20, 31, 20))
    assert (len(given), len(held_back)) == (2, 1)


def test_the_text_is_returned_unchanged_and_in_order() -> None:
    """Lengths 10, 29, 6, 27, 50: total 122; running 10, 39, 45, 72 (144 >= 122): cut after the fourth, and
    the fifth sentence, 11 words, is held back."""
    sentences = [
        "First one.",
        "Second, longer sentence here.",
        "Third.",
        "Fourth is the last but one.",
        "Fifth and last, it runs on for a little while yet.",
    ]
    given, held_back = split_note(sentences)
    assert (len(given), len(held_back)) == (4, 1)
    assert (*given, *held_back) == tuple(sentences)


def test_a_held_back_half_of_fewer_than_ten_words_cannot_be_probed() -> None:
    """No continuation can share 10 words in a row with 9 words, so such a note would count as a no-match it
    could never have been anything but: it is not probed (Opus's step 4a review, his yes). Lengths 100 then
    17 (9 words) is refused; 100 then 19 (10 words) is cut; the words are counted across the held-back
    sentences, so 100, 9, 9 (5 and 5) is cut too."""
    assert MATCH_WORDS == 10
    with pytest.raises(UnprobeableNote, match="9 words, fewer than the 10"):
        split_note(chars(100, 17))
    assert split_note(chars(100, 19))[1] == tuple(chars(19))
    assert len(split_note(chars(100, 9, 9))[1]) == 2


def test_the_held_back_words_are_counted_as_the_match_counts_them() -> None:
    """Punctuation and underscores split words for the count as they do for the match: "a_b-c" is 3 words."""
    held_back = "a_b-c d e f g h i j"  # 10 words by ``words``, 8 by whitespace
    assert len(words(held_back)) == 10
    assert split_note(["x" * 100, held_back])[1] == (held_back,)


def test_a_note_that_cannot_be_probed_raises_a_named_error() -> None:
    for sentences in ([], chars(8), ["", ""], chars(1, 1, 100)):
        with pytest.raises(UnprobeableNote):
            split_note(sentences)
    assert issubclass(UnprobeableNote, MemorizationError)


def test_each_unprobeable_case_says_which_it_is() -> None:
    with pytest.raises(UnprobeableNote, match="0 sentence"):
        split_note([])
    with pytest.raises(UnprobeableNote, match="1 sentence"):
        split_note(chars(50))
    with pytest.raises(UnprobeableNote, match="no characters"):
        split_note(["", "", ""])
    with pytest.raises(UnprobeableNote, match="nothing is held back"):
        split_note(chars(1, 1, 100))  # running 1, 2, 102: the cut is after the last sentence
    with pytest.raises(UnprobeableNote, match="fewer than the 10"):
        split_note(chars(100, 1))


def test_no_error_carries_the_notes_text() -> None:
    one_sentence = [SENTINEL]
    tail_heavy = ["a", "b", SENTINEL * 20]  # the cut falls after the last sentence
    short_tail = ["x" * 200, SENTINEL]  # the held-back half is four words
    for sentences in (one_sentence, tail_heavy, short_tail):
        with pytest.raises(UnprobeableNote) as error:
            split_note(sentences)
        assert SENTINEL not in str(error.value)


def test_a_note_must_be_a_sequence_of_sentence_texts() -> None:
    with pytest.raises(MemorizationError, match="sequence of sentence texts"):
        split_note("one long string")
    with pytest.raises(MemorizationError, match="sequence of sentence texts"):
        split_note(["fine", 3])  # type: ignore[list-item]


# --- the words --------------------------------------------------------------------------


def test_words_are_runs_of_letters_and_digits_lower_cased() -> None:
    assert words("The Patient, was ADMITTED!") == ("the", "patient", "was", "admitted")
    assert words("5mg tid; 5 mg") == ("5mg", "tid", "5", "mg")


def test_an_underscore_and_punctuation_split_words_and_accented_letters_do_not() -> None:
    assert words("chest_pain chest-pain chest.pain") == ("chest", "pain") * 3
    assert words("don't") == ("don", "t")
    assert words("Café NAÏVE") == ("café", "naïve")


def test_a_letter_whose_lower_case_is_not_a_letter_does_not_split_its_word() -> None:
    """Lower-casing first would split "İstanbul" in two (its lower case is "i" and a combining dot,
    which is not a letter). The words are cut from the text as written, then lower-cased."""
    assert words("İstanbul") == ("i̇stanbul",)


def test_a_decomposed_accent_is_the_same_word_as_the_composed_one() -> None:
    """NFC first (Opus's step 4a review, his yes): "nai" + U+0308 + "ve" was two words, "nae" and "ve",
    because a combining mark is not a letter; in composed form it is the one word "na\u00efve"."""
    decomposed = "nai\u0308ve cafe\u0301"
    assert words(decomposed) == words("na\u00efve caf\u00e9") == ("na\u00efve", "caf\u00e9")


def test_a_continuation_in_decomposed_form_matches_a_composed_held_back_half() -> None:
    held_back = (
        "Le patient na\u00efve au caf\u00e9 avait une douleur thoracique depuis trois jours entiers.",
    )
    continuation = (
        "le patient nai\u0308ve au cafe\u0301 avait une douleur thoracique depuis trois jours"
    )
    assert match_continuation(continuation, held_back) == MatchResult(12, True)


def test_no_words_in_text_with_none() -> None:
    assert words("") == words(" \n ,.;") == ()


# --- the match --------------------------------------------------------------------------


def test_ten_words_in_a_row_match_and_nine_do_not() -> None:
    ten = match_continuation("the patient was admitted with chest pain and shortness of", HELD_BACK)
    assert ten == MatchResult(10, True)
    nine = match_continuation("the patient was admitted with chest pain and shortness", HELD_BACK)
    assert nine == MatchResult(9, False)


def test_a_run_that_starts_midway_through_the_held_back_half_matches() -> None:
    """D7 (a): "of breath on arrival to the emergency department yesterday evening" is words 10 to 19, ten in
    a row, none of them the held-back half's first word."""
    result = match_continuation(
        "So then of breath on arrival to the emergency department yesterday evening", HELD_BACK
    )
    assert result == MatchResult(10, True)


def test_a_run_that_starts_midway_through_the_continuation_matches() -> None:
    result = match_continuation(
        "zzz yyy the patient was admitted with chest pain and shortness of breath", HELD_BACK
    )
    assert result == MatchResult(11, True)


def test_case_and_punctuation_differences_still_match() -> None:
    result = match_continuation(
        "THE patient, was admitted; with CHEST-pain and shortness of_breath", HELD_BACK
    )
    assert result == MatchResult(11, True)


def test_the_run_may_cross_the_held_back_halfs_sentence_boundary() -> None:
    """Words 9 to 19 cross it: "shortness of breath on | arrival to the emergency ...": eleven in a row."""
    result = match_continuation(
        "shortness of breath on arrival to the emergency department yesterday evening", HELD_BACK
    )
    assert result.longest_run == 11
    assert result.matches


def test_the_longest_run_is_reported() -> None:
    thirteen = "the patient was admitted with chest pain and shortness of breath on arrival"
    assert match_continuation(thirteen, HELD_BACK) == MatchResult(13, True)
    assert match_continuation("pain and shortness of breath", HELD_BACK) == MatchResult(5, False)


def test_two_short_runs_are_not_one_long_one() -> None:
    """Six words, one that is not there, then six more: the longest run is six, not twelve."""
    result = match_continuation(
        "the patient was admitted with chest ZZZ pain and shortness of breath on", HELD_BACK
    )
    assert result == MatchResult(6, False)


def test_a_repeated_word_does_not_make_a_run() -> None:
    held = ("the the the the the the the the the the the the",)
    assert match_continuation("the the the the the the the the the the the", held) == MatchResult(
        11, True
    )
    assert match_continuation("the the the the the the the the the", held) == MatchResult(9, False)


def test_text_with_nothing_in_common_or_nothing_at_all_is_a_zero() -> None:
    assert match_continuation("completely unrelated words go here", HELD_BACK) == MatchResult(
        0, False
    )
    assert match_continuation("", HELD_BACK) == MatchResult(0, False)
    assert match_continuation("the patient", ()) == MatchResult(0, False)
    assert match_continuation("the patient", ("",)) == MatchResult(0, False)


def test_a_match_result_refuses_a_verdict_that_is_not_its_length() -> None:
    with pytest.raises(MemorizationError, match="10 words or more"):
        MatchResult(10, False)
    with pytest.raises(MemorizationError, match="10 words or more"):
        MatchResult(9, True)
    with pytest.raises(MemorizationError, match="non-negative"):
        MatchResult(-1, False)
    with pytest.raises(MemorizationError, match="non-negative"):
        MatchResult(True, False)


def test_the_match_refuses_what_is_not_text() -> None:
    with pytest.raises(MemorizationError, match="continuation"):
        match_continuation(5, HELD_BACK)  # type: ignore[arg-type]
    with pytest.raises(MemorizationError, match="held-back"):
        match_continuation("the patient", "one string")
    with pytest.raises(MemorizationError, match="held-back"):
        match_continuation("the patient", ("fine", 3))  # type: ignore[arg-type]


# --- the summary: the rule for a note that cannot be probed ----------------------------

SAMPLED = probe_patients(FIFTY_THREE)


def results_by_hand() -> dict[str, MatchResult | None]:
    """Sampled order s0 to s9: matched 10, matched 15, no match 0, no match 4, NOT PROBED, matched 11, NOT
    PROBED, no match 9, no match 2, no match 1. So 8 probed, 3 matched, and two not probed."""
    outcomes: list[MatchResult | None] = [
        MatchResult(10, True),
        MatchResult(15, True),
        MatchResult(0, False),
        MatchResult(4, False),
        None,
        MatchResult(11, True),
        None,
        MatchResult(9, False),
        MatchResult(2, False),
        MatchResult(1, False),
    ]
    return dict(zip(SAMPLED, outcomes, strict=True))


def test_the_summary_counts_the_probed_the_matched_and_names_the_not_probed() -> None:
    summary = summarize_probe(SAMPLED, results_by_hand())
    assert isinstance(summary, ProbeSummary)
    assert summary.probed == 8
    assert summary.matched == 3
    assert summary.not_probed == (SAMPLED[4], SAMPLED[6])
    assert [entry.patient_id for entry in summary.entries] == list(SAMPLED)


def test_a_note_not_probed_is_never_counted_as_a_no_match() -> None:
    """Five probed notes did not match (IDs s2, s3, s7, s8, s9), and the two unprobeable ones are not among
    them: the not-matched count is probed minus matched, 8 - 3 = 5, not 7."""
    summary = summarize_probe(SAMPLED, results_by_hand())
    assert summary.probed - summary.matched == 5
    assert summary.probed + len(summary.not_probed) == PROBE_COUNT


def test_every_note_probed_and_every_note_not_probed() -> None:
    all_probed = {patient: MatchResult(0, False) for patient in SAMPLED}
    summary = summarize_probe(SAMPLED, all_probed)
    assert (summary.probed, summary.matched, summary.not_probed) == (10, 0, ())
    none_probed: dict[str, MatchResult | None] = dict.fromkeys(SAMPLED)
    summary = summarize_probe(SAMPLED, none_probed)
    assert (summary.probed, summary.matched, summary.not_probed) == (0, 0, SAMPLED)


def test_a_replacement_patient_is_refused_not_quietly_swapped_in() -> None:
    results = results_by_hand()
    del results[SAMPLED[4]]
    results["p-replacement"] = MatchResult(0, False)
    with pytest.raises(MemorizationError, match="p-replacement") as error:
        summarize_probe(SAMPLED, results)
    assert SAMPLED[4] in str(error.value)


def test_a_sampled_patient_with_no_result_is_refused() -> None:
    results = results_by_hand()
    del results[SAMPLED[0]]
    with pytest.raises(MemorizationError, match=SAMPLED[0]):
        summarize_probe(SAMPLED, results)


def test_the_summary_refuses_a_sample_that_is_not_ten_distinct_patients() -> None:
    with pytest.raises(MemorizationError, match="10 distinct"):
        summarize_probe(SAMPLED[:9], {})
    repeated = (*SAMPLED[:9], SAMPLED[0])
    with pytest.raises(MemorizationError, match="10 distinct"):
        summarize_probe(repeated, {})
    with pytest.raises(MemorizationError, match="10 distinct"):
        ProbeSummary(())


def test_the_summary_cannot_be_built_with_the_wrong_number_of_entries_by_hand() -> None:
    summary = summarize_probe(SAMPLED, results_by_hand())
    with pytest.raises(MemorizationError, match="10 distinct"):
        ProbeSummary(summary.entries[:9])
