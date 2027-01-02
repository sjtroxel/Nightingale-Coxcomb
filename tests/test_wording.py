"""The word check (Phase 1.5 IMPLEMENTATION doc §12.4): every term, every inflection chosen, what is
not caught, the first-mention rule, ``allow``, the copy file's reader, the real ``web/src/copy.json``,
and the command.

The inflection choices are the module docstring's; each one is a test here, so a change to a pattern
shows as a failing test naming the form. Mutation checks are recorded in the IMPLEMENTATION doc §14a.
"""

from __future__ import annotations

import json
import re
from itertools import takewhile
from pathlib import Path
from typing import Any

import pytest

from nightingale_coxcomb import wording
from nightingale_coxcomb.wording import (
    TERMS,
    TRIAL,
    Allow,
    CopyFileError,
    Entry,
    WordingError,
    check,
    draft_keys,
    main,
    read_copy,
    read_copy_pages,
)

ROOT = Path(__file__).resolve().parents[1]
REAL_COPY = ROOT / "web" / "src" / "copy.json"
LICENSES = ROOT / "docs" / "DATA-LICENSES.md"


def own(text: str, where: str = "e", *allow: Allow) -> Entry:
    return Entry(text=text, voice="own", where=where, allow=tuple(allow))


def quoted(text: str, where: str = "q") -> Entry:
    return Entry(text=text, voice="quoted", where=where)


def terms_found(*entries: Entry) -> list[str]:
    return [violation.term for violation in check(entries).violations]


# --- every term, and every form chosen ------------------------------------------------------------

# (term, the forms of it that are caught, each in a sentence that is otherwise harmless)
CAUGHT: dict[str, list[str]] = {
    "eligible": [
        "She is eligible.",
        "Ineligible for this.",
        "Check eligibility first.",
        "The ineligibility was clear.",
        "ELIGIBLE",
    ],
    "qualifies": ["It qualifies.", "They qualify.", "He qualified.", "Not qualifying."],
    "can join": [
        "A child can join.",
        "You cannot join.",
        "She can't join.",
        "She can" + chr(0x2019) + "t join.",
        "They could join.",
        "He couldn't join.",
        "You are able to join.",
        "She is unable to join.",
        "A family can then join.",
        "A child can be joined.",
        "A child can not join.",
        # added 2026-12-08 at Opus's review: these passed before
        "Your child may join.",
        "She might join.",
        "He will join.",
        "They would join.",
        "A child should join.",
        "She won't join.",
        "He shouldn" + chr(0x2019) + "t join.",
    ],
    "can enroll": [
        "A child can enroll.",
        "She can enrol.",
        "You cannot enroll.",
        "He can be enrolled.",
        "A family can easily enroll.",
        "They could be enrolled.",
        "She is unable to enrol.",
        "Your child might enroll.",
        "She may be enrolled.",
        "They wouldn't enroll.",
    ],
    "disqualified": [
        "Disqualified.",
        "It disqualifies.",
        "He disqualifies himself.",
        "A disqualifying rule.",
        "The disqualification.",
    ],
    "ruled out": [
        "It is ruled out.",
        "That rules out the study.",
        "Rule out.",
        "ruling out",
        "a rule-out",
        "Ruling-out recall",
    ],
    "excluded": ["She is excluded.", "It excludes her.", "To exclude.", "Excluding this."],
    "match": [
        "It matches your child.",
        "It will match.",
        "A match.",
        "They matched.",
        "Matching patients.",
        "It matches you with studies.",
    ],
    "finds trials for you": [
        "It finds clinical trials for you.",
        "It finds clinical trials for your child.",
        "We found studies for you.",
        "Finding a clinical trial for you.",
    ],
    "cure": [
        "A cure.",
        "It cures.",
        "Cured.",
        "Curing it.",
        "A curable one.",
        "A curative aim.",
        "An incurable one.",
        "Incurably.",
        "Curably.",
    ],
    "breakthrough": ["A breakthrough.", "Breakthroughs.", "A break-through.", "A break through."],
    "promising": [
        "Promising.",
        "A promise.",
        "It promises.",
        "We promised.",
        "A promising result.",
    ],
    "hope": [
        "Hope.",
        "We hope.",
        "She hoped.",
        "Hoping for it.",
        "A hopeful sign.",
        "Hopefully.",
        "Hopefulness.",
        "A hopeless case.",
        "Hopelessly.",
        "Hopelessness.",
    ],
    "fight": ["A fight.", "She fights.", "Fighting it.", "A fighter.", "Fighters.", "He fought."],
    "battle": ["A battle.", "Battles.", "He battled.", "Battling it."],
    "warrior": ["A warrior.", "Warriors."],
    "beat": ["Beat it.", "It beats.", "Beaten.", "Beating it."],
    "AI doctor": [
        "An AI doctor.",
        "AI doctors.",
        "An AI-doctor.",
        "An A.I. doctor.",
        "ai   doctor",
    ],
    "as accurate as a doctor": [
        "As accurate as a doctor.",
        "It is as accurate as an expert.",
        "As good as your doctor.",
        "As reliable as physicians.",
        "As precise as a clinician.",
        "As accurate as humans.",
        "As right as any doctor.",
        "As accurate as doctors.",
        "More accurate than doctors.",
        "Less reliable than a physician.",
        "More precise than the clinicians.",
        "Better than a doctor.",
        "Worse than your doctor.",
        "It outperforms physicians.",
        "It outperformed the experts.",
    ],
    "validated": ["Validated.", "It validates.", "To validate.", "Validating it.", "A validation."],
    "arm": ["An arm.", "Five arms.", "ARM"],
}

# Words that contain a term and are not it: the patterns have word boundaries.
NOT_CAUGHT = [
    "A heartbeat.",
    "An armchair.",
    "The alarm.",
    "A firearm.",
    "A firefighter.",
    "Matchless.",
    "A mismatch.",
    "A rematch.",
    "Secure.",
    "An accurate figure.",
    "Invalid.",
    "Its validity.",
    "The exclusion criteria.",
    "An exclusion rule.",
    "One qualification.",
    "Unqualified.",
    "Hop.",
    "Hopping.",
    "Procure.",
    "Securely.",
    "It will help.",
    "More accurate than chance.",
    "Better than the floor.",
]


def test_every_term_has_forms_listed_here() -> None:
    assert {term.name for term in TERMS} == set(CAUGHT)


@pytest.mark.parametrize(
    ("term", "text"), [(term, text) for term, forms in CAUGHT.items() for text in forms]
)
def test_each_form_chosen_is_caught_under_its_term(term: str, text: str) -> None:
    assert terms_found(own(text)) == [term], text


@pytest.mark.parametrize("text", NOT_CAUGHT)
def test_a_word_that_merely_contains_a_term_is_not_caught(text: str) -> None:
    assert terms_found(own(text)) == [], text


def test_a_term_is_reported_once_per_entry_however_often_it_occurs() -> None:
    assert terms_found(own("Eligible, eligible and eligibility.")) == ["eligible"]


def test_several_terms_in_one_entry_are_all_reported_in_the_columns_order() -> None:
    assert terms_found(own("A cure, a battle and eligibility.")) == ["eligible", "cure", "battle"]


def test_each_entry_is_reported_with_its_own_where() -> None:
    report = check([own("Eligible.", "a/one"), own("Fine.", "a/two"), own("A cure.", "a/three")])
    assert [(v.where, v.term) for v in report.violations] == [
        ("a/one", "eligible"),
        ("a/three", "cure"),
    ]


def test_clean_text_has_no_violation_and_no_allowance() -> None:
    report = check(
        [own("Information to discuss with the care team."), quoted("Anything eligible.")]
    )
    assert report.violations == ()
    assert report.allowances == ()


# --- voice ----------------------------------------------------------------------------------------


def test_quoted_text_is_skipped() -> None:
    assert (
        terms_found(quoted("Matching patients to clinical trials: eligible, a cure, a battle."))
        == []
    )


def test_the_same_words_in_the_own_voice_are_caught() -> None:
    assert terms_found(own("Matching patients to clinical trials")) == ["match"]


def test_a_voice_that_is_neither_is_refused_naming_the_entry() -> None:
    with pytest.raises(WordingError, match=r"x/y: voice must be"):
        check([Entry(text="Fine.", voice="his", where="x/y")])


# --- "trial" at its first mention -----------------------------------------------------------------


@pytest.mark.parametrize(
    "text",
    [
        "A trial.",
        "Trials.",
        "The trial's rules.",
        "A trial-level view.",
        "A pre-trial view.",
        "TRIAL",
        "an open clinic trial",
        "In a clinical, trial setting.",
    ],
)
def test_a_first_mention_that_is_not_preceded_by_clinical_is_caught(text: str) -> None:
    assert terms_found(own(text)) == [TRIAL], text


@pytest.mark.parametrize(
    "text",
    [
        "A clinical trial.",
        "Clinical trials.",
        "A CLINICAL TRIAL.",
        "A clinical  trial.",
        "A clinical\ntrial.",
        "A clinical-trial design.",
        "A clinical trial-level view.",
        "A clinical trial, then a trial, then trials.",
        "A study.",
    ],
)
def test_a_first_mention_that_is_clinical_or_no_mention_is_free(text: str) -> None:
    assert terms_found(own(text)) == [], text


@pytest.mark.parametrize(
    "text", ["Made with TrialGPT.", "At ClinicalTrials.gov.", "At clinicaltrials.gov/study."]
)
def test_a_name_that_holds_the_word_is_not_a_mention(text: str) -> None:
    assert terms_found(own(text)) == []
    # ...so it does not use up the first mention either: a later bare "trial" is still the first mention.
    assert terms_found(own(text), own("The trial.")) == [TRIAL]


def test_only_the_first_mention_is_checked_and_later_ones_are_free() -> None:
    assert terms_found(own("A clinical trial."), own("The trial."), own("Trials.")) == []


def test_the_first_mention_is_found_across_entries_in_the_order_given() -> None:
    assert terms_found(own("The trial.", "a"), own("A clinical trial.", "b")) == [TRIAL]
    report = check([own("The trial.", "a"), own("A clinical trial.", "b")])
    assert [v.where for v in report.violations] == ["a"]


def test_the_command_checks_the_first_mention_page_by_page(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # Added 2026-12-08 at Opus's review: the command ran every page as one, so the second page's bare
    # "trial" was not its first mention and passed.
    text = json.dumps(
        {
            "pages": {
                "a": {"entries": [entry(text="A clinical trial.")]},
                "b": {"entries": [entry(text="The trial.")]},
            }
        }
    )
    path = tmp_path / "copy.json"
    path.write_text(text, encoding="utf-8")
    assert main(["check", str(path)]) == 1
    assert 'b/one: "trial" at its first mention' in capsys.readouterr().err


def test_the_reader_by_page_keeps_each_pages_entries_apart() -> None:
    text = json.dumps({"pages": {"a": {"entries": [entry()]}, "b": {"entries": [entry()]}}})
    pages = read_copy_pages(text)
    assert list(pages) == ["a", "b"]
    assert [e.where for e in pages["b"]] == ["b/one"]


def test_quoted_text_is_not_the_first_mention() -> None:
    assert (
        terms_found(quoted("Matching patients to clinical trials."), own("A clinical trial.")) == []
    )
    # a quoted bare "trial" neither fails the rule nor uses up the first mention:
    assert terms_found(quoted("A trial."), own("The trial.")) == [TRIAL]


def test_the_first_mention_is_not_carried_over_from_a_clean_entry_without_one() -> None:
    assert terms_found(own("No such word."), own("A trial.")) == [TRIAL]


def test_an_entry_can_allow_its_own_first_mention() -> None:
    entry = own("The trial.", "a", Allow("trial", "a proper name"))
    report = check([entry, own("The trial.", "b")])
    assert report.violations == ()
    assert [(a.where, a.term, a.used) for a in report.allowances] == [("a", "trial", True)]


# --- allow ----------------------------------------------------------------------------------------


def test_an_allowance_is_honoured_for_its_term_in_its_entry_only() -> None:
    allowed = own("City of Hope.", "a", Allow("hope", "a place's name"))
    plain = own("City of Hope.", "b")
    report = check([allowed, plain])
    assert [(v.where, v.term) for v in report.violations] == [("b", "hope")]


def test_an_allowance_covers_only_the_term_it_names() -> None:
    entry = own("City of Hope, eligible.", "a", Allow("hope", "a place's name"))
    assert [v.term for v in check([entry]).violations] == ["eligible"]


def test_an_allowance_is_printed_whether_or_not_it_was_needed() -> None:
    needed = own("City of Hope.", "a", Allow("hope", "a place's name"))
    stale = own("Nothing here.", "b", Allow("cure", "left over"))
    report = check([needed, stale])
    assert [(a.where, a.term, a.reason, a.used) for a in report.allowances] == [
        ("a", "hope", "a place's name", True),
        ("b", "cure", "left over", False),
    ]
    assert report.allowances[0].message() == 'allowed: a: "hope": a place\'s name'
    assert report.allowances[1].message() == (
        'allowed: b: "cure": left over (nothing in the entry needed it)'
    )


def test_an_allowance_matches_its_term_in_any_case() -> None:
    assert check([own("A cure.", "a", Allow("CURE", "a name"))]).violations == ()


def test_an_allowance_naming_no_term_is_refused() -> None:
    with pytest.raises(WordingError, match=r'a: allow names no term: "heal"'):
        check([own("Fine.", "a", Allow("heal", "typo"))])


def test_a_quoted_entrys_allowances_are_still_listed() -> None:
    entry = Entry("Anything.", "quoted", "q", (Allow("cure", "quoted anyway"),))
    assert [a.where for a in check([entry]).allowances] == ["q"]


# --- messages -------------------------------------------------------------------------------------


def test_a_message_names_the_where_and_the_term_and_never_the_text() -> None:
    text = "Maya's mother wrote SURROUNDINGWORDS and the child is eligible for it."
    (violation,) = check([own(text, "story-1/p2")]).violations
    assert violation.message() == 'story-1/p2: never word "eligible"'
    assert "SURROUNDINGWORDS" not in violation.message()
    assert "Maya" not in violation.message()


def test_the_first_mention_message_names_the_where_and_the_rule_and_never_the_text() -> None:
    (violation,) = check([own("SURROUNDINGWORDS about a trial.", "a/b")]).violations
    assert violation.message() == 'a/b: "trial" at its first mention must be "clinical trial"'


# --- the copy file's reader -----------------------------------------------------------------------


def entry(**over: Any) -> dict[str, Any]:
    return {"key": "one", "voice": "own", "text": "Some words.", **over}


def doc(*entries: dict[str, Any]) -> str:
    return json.dumps({"pages": {"skeleton": {"entries": list(entries)}}})


def test_the_reader_reads_entries_in_order_with_their_where_voice_and_allowances() -> None:
    entries = read_copy(
        doc(
            entry(),
            entry(key="two", text="{a} and {b}", slots=["a", "b"]),
            entry(key="three", voice="quoted", source="somewhere", text="Quoted."),
            entry(key="four", allow=[{"term": "hope", "reason": "a name"}]),
        )
    )
    assert [(e.where, e.voice) for e in entries] == [
        ("skeleton/one", "own"),
        ("skeleton/two", "own"),
        ("skeleton/three", "quoted"),
        ("skeleton/four", "own"),
    ]
    assert entries[3].allow == (Allow("hope", "a name"),)


def test_the_reader_reads_every_page_in_the_files_order() -> None:
    text = json.dumps({"pages": {"a": {"entries": [entry()]}, "b": {"entries": [entry()]}}})
    assert [e.where for e in read_copy(text)] == ["a/one", "b/one"]


# The same refusals as web/src/copy.test.ts, with the same wording.
READER_REFUSALS: list[tuple[str, str, str]] = [
    ("a file that is not an object", "[]", "the file must be an object"),
    ("an unknown top-level key", '{"pages": {}, "extra": 1}', 'the file: unknown key "extra"'),
    ("no pages", '{"pages": {}}', '"pages" must name at least one page'),
    (
        "a page that is not an object",
        '{"pages": {"skeleton": []}}',
        'page "skeleton": must be an object',
    ),
    (
        "an unknown page key",
        json.dumps({"pages": {"skeleton": {"entries": [entry()], "extra": 1}}}),
        'page "skeleton": unknown key "extra"',
    ),
    (
        "a page with no entries",
        '{"pages": {"skeleton": {"entries": []}}}',
        'page "skeleton": "entries"',
    ),
    ("an entry that is not an object", doc("text"), "entry #1: must be an object"),  # type: ignore[arg-type]
    ("an entry with no key", doc({"voice": "own", "text": "x"}), 'entry #1: "key" must be'),
    ("an unknown entry key", doc(entry(extra=1)), 'entry "one": unknown key "extra"'),
    ("a missing voice", doc({"key": "one", "text": "x"}), 'entry "one": "voice" must be'),
    ("a voice that is neither", doc(entry(voice="his")), 'entry "one": "voice" must be'),
    ("a missing text", doc({"key": "one", "voice": "own"}), 'entry "one": "text" must be a string'),
    ("a text that is not a string", doc(entry(text=3)), 'entry "one": "text" must be a string'),
    ("a duplicate key", doc(entry(), entry()), 'entry "one": duplicate key'),
    (
        "a quoted entry with no source",
        doc(entry(voice="quoted")),
        'entry "one": a quoted entry needs a "source"',
    ),
    ("an empty source", doc(entry(source=" ")), 'entry "one": "source" must be a non-empty string'),
    (
        "a slot in the text that is not declared",
        doc(entry(text="{a}")),
        'entry "one": the text uses {a}, which "slots" does not declare',
    ),
    (
        "a declared slot that is not in the text",
        doc(entry(slots=["a"])),
        'entry "one": "slots" declares {a}, which the text does not use',
    ),
    (
        "a slot named twice",
        doc(entry(text="{a}", slots=["a", "a"])),
        'entry "one": "slots" names a slot twice',
    ),
    ("slots that are not a list", doc(entry(slots="a")), 'entry "one": "slots" must be a list'),
    (
        "an allow that is not a list",
        doc(entry(allow="hope")),
        'entry "one": "allow" must be a list',
    ),
    ("an allow item with no reason", doc(entry(allow=[{"term": "hope"}])), 'allow #1: "reason"'),
    ("an allow item with no term", doc(entry(allow=[{"reason": "x"}])), 'allow #1: "term"'),
    (
        "an unknown key in an allow item",
        doc(entry(allow=[{"term": "hope", "reason": "x", "more": 1}])),
        'allow #1: unknown key "more"',
    ),
    ("JSON that is not JSON", "{not json", "not valid JSON"),
]


@pytest.mark.parametrize(
    ("name", "text", "message"), READER_REFUSALS, ids=[r[0] for r in READER_REFUSALS]
)
def test_the_reader_refuses_what_copy_ts_refuses(name: str, text: str, message: str) -> None:
    with pytest.raises(CopyFileError, match=re.escape(message)):
        read_copy(text)


def test_a_reader_refusal_never_carries_an_entrys_text() -> None:
    with pytest.raises(CopyFileError) as error:
        read_copy(doc(entry(text="SURROUNDINGWORDS {undeclared}")))
    assert "SURROUNDINGWORDS" not in str(error.value)


def test_the_reader_takes_draft_true_and_names_the_drafts_by_page() -> None:
    text = json.dumps(
        {
            "pages": {
                "a": {"entries": [entry(), entry(key="two", draft=True)]},
                "b": {"entries": [entry(draft=True)]},
            }
        }
    )
    assert len(read_copy(text)) == 3
    assert draft_keys(text) == ["a/two", "b/one"]


@pytest.mark.parametrize("value", [False, "true", 1, None])
def test_the_reader_refuses_a_draft_that_is_not_true(value: object) -> None:
    with pytest.raises(CopyFileError, match='"draft" must be true'):
        read_copy(doc(entry(draft=value)))


# --- the real copy file ---------------------------------------------------------------------------


def real_entries() -> list[Entry]:
    return read_copy(REAL_COPY.read_text(encoding="utf-8"))


def test_the_real_copy_file_has_no_never_word_in_its_placeholders_or_labels() -> None:
    entries = real_entries()
    assert any(e.voice == "own" for e in entries)
    report = check(entries)
    assert [v.message() for v in report.violations] == []


def test_seven_entries_of_the_real_copy_file_are_quoted_and_every_other_one_is_checked() -> None:
    entries = real_entries()
    quoted = [e.where for e in entries if e.voice == "quoted"]
    assert quoted == [
        "site/source-disclaimer",
        "methods/citation",
        "methods/cited-sigir-1",
        "methods/cited-sigir-2",
        "methods/cited-sigir-3",
        "methods/cited-trec",
        "site-methods/asked-linking",
    ]
    # the citation holds "Matching patients to clinical trials", which the check would catch in the own voice
    citation = next(e for e in entries if e.where == "methods/citation")
    assert terms_found(Entry(citation.text, "own", "x")) == ["match"]


def test_the_citation_is_the_one_in_data_licenses_word_for_word() -> None:
    lines = LICENSES.read_text(encoding="utf-8").splitlines()
    start = lines.index("**TrialGPT**, asked by both `LICENSE` files and by NCBI's README:")
    block: list[str] = []
    for line in lines[start + 2 :]:
        if not line.startswith(">"):
            break
        block.append(line[1:].strip())
    expected = " ".join(block).replace("*", "")  # the markdown italics are formatting, not text
    citation = next(e for e in real_entries() if e.where == "methods/citation")
    assert citation.text == expected
    assert expected.startswith("Qiao Jin, ")
    assert expected.endswith("Nature Communications 15, 9074 (2024).")


def test_the_patients_papers_are_the_ones_in_data_licenses_word_for_word() -> None:
    joined = " ".join(
        line[1:].strip()
        for line in LICENSES.read_text(encoding="utf-8").splitlines()
        if line.startswith(">")
    ).replace("*", "")
    cited = [e.text for e in real_entries() if e.where.startswith("methods/cited-")]
    assert len(cited) == 4
    for text in cited:
        assert text in joined


def test_the_request_not_to_copy_is_the_one_in_data_licenses_word_for_word() -> None:
    joined = " ".join(
        line[1:].strip()
        for line in LICENSES.read_text(encoding="utf-8").splitlines()
        if line.startswith(">")
    )
    asked = next(e.text for e in real_entries() if e.where == "site-methods/asked-linking")
    assert asked.startswith("please do not make static copies") and asked in joined


def test_the_disclaimer_is_the_one_in_data_licenses_word_for_word() -> None:
    lines = LICENSES.read_text(encoding="utf-8").splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith("**Disclaimer** ("))
    first = next(i for i in range(start, len(lines)) if lines[i].startswith(">"))
    block = [line[1:].strip() for line in takewhile(lambda x: x.startswith(">"), lines[first:])]
    disclaimer = next(e for e in real_entries() if e.where == "site/source-disclaimer")
    assert disclaimer.text == " ".join(block)
    assert disclaimer.text.startswith("The U.S. government does not review")


# --- the command ----------------------------------------------------------------------------------


def write(path: Path, *entries: dict[str, Any]) -> Path:
    path.write_text(doc(*entries), encoding="utf-8")
    return path


def test_the_command_passes_on_a_clean_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = write(
        tmp_path / "copy.json", entry(), entry(key="q", voice="quoted", source="s", text="A cure.")
    )
    assert main(["check", str(path)]) == 0
    out = capsys.readouterr()
    assert "2 entries (1 own voice, 1 quoted)" in out.out
    assert out.err == ""


def test_the_command_defaults_to_the_real_copy_file(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(ROOT)
    assert main(["check"]) == 0
    assert "web/src/copy.json" in capsys.readouterr().out


def test_the_command_fails_on_a_never_word_naming_the_where_and_term_only(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = write(tmp_path / "copy.json", entry(text="SURROUNDINGWORDS, eligible."))
    assert main(["check", str(path)]) == 1
    out = capsys.readouterr()
    assert 'wording-check FAILED: skeleton/one: never word "eligible"' in out.err
    assert "SURROUNDINGWORDS" not in out.out + out.err


def test_the_command_prints_every_allowance_on_every_run(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = write(
        tmp_path / "copy.json",
        entry(text="City of Hope.", allow=[{"term": "hope", "reason": "a place's name"}]),
        entry(key="two", text="Fine.", allow=[{"term": "cure", "reason": "left over"}]),
    )
    for _ in range(2):
        assert main(["check", str(path)]) == 0
        out = capsys.readouterr().out
        assert 'allowed: skeleton/one: "hope": a place\'s name' in out
        assert 'allowed: skeleton/two: "cure": left over (nothing in the entry needed it)' in out


def test_the_command_fails_on_the_first_mention_rule(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = write(tmp_path / "copy.json", entry(text="About a trial."))
    assert main(["check", str(path)]) == 1
    assert 'skeleton/one: "trial" at its first mention' in capsys.readouterr().err


@pytest.mark.parametrize("content", ["{not json", "[]", '{"pages": {}}'])
def test_the_command_fails_on_a_malformed_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], content: str
) -> None:
    path = tmp_path / "copy.json"
    path.write_text(content, encoding="utf-8")
    assert main(["check", str(path)]) == 1
    assert "wording-check FAILED" in capsys.readouterr().err


def test_the_command_fails_on_a_missing_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["check", str(tmp_path / "nope.json")]) == 1
    assert "cannot be read" in capsys.readouterr().err


def test_the_command_fails_on_a_file_that_is_not_utf8(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "copy.json"
    path.write_bytes(b"\xff\xfe{}")
    assert main(["check", str(path)]) == 1
    assert "not UTF-8" in capsys.readouterr().err


def test_the_command_fails_on_an_allowance_naming_no_term(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = write(tmp_path / "copy.json", entry(allow=[{"term": "heal", "reason": "typo"}]))
    assert main(["check", str(path)]) == 1
    assert 'allow names no term: "heal"' in capsys.readouterr().err


@pytest.mark.parametrize("argv", [[], ["verify"], ["check", "a", "b"], ["--nope"]])
def test_a_usage_error_exits_2(argv: list[str], capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as stop:
        main(argv)
    assert stop.value.code == 2
    assert "usage" in capsys.readouterr().err


def test_the_module_runs_as_a_command() -> None:
    import subprocess
    import sys

    done = subprocess.run(
        [sys.executable, "-m", "nightingale_coxcomb.wording", "check"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 0, done.stderr
    assert "no never word" in done.stdout


def test_the_terms_cover_the_column_of_the_doc() -> None:
    # 06 §4.1's never column, as 12.4 lists it: 21 terms. The first-mention rule is the 22nd rule, not a term.
    assert len(TERMS) == 21
    assert wording.TRIAL not in {t.name for t in TERMS}
