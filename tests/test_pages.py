"""The check over the built pages' words (Phase 6 Part A IMPLEMENTATION doc §10, checks 4 and 5)."""

from __future__ import annotations

from pathlib import Path

import pytest

from nightingale_coxcomb import pages


def page(body: str, title: str = "A page", description: str = "A clinical trial.") -> str:
    return (
        f"<!DOCTYPE html><html><head><title>{title}</title>"
        f'<meta name="description" content="{description}"><meta name="robots" content="noindex">'
        f'<script src="/a.js"></script></head><body>{body}</body></html>'
    )


def faults(body: str, **head: str) -> list[str]:
    return pages.check_page(page(body, **head), "p")


def test_words_are_read_in_order_and_quotations_are_told_apart() -> None:
    words = pages.read_page(
        page(
            '<h1 data-quoted="">A trial&#x27;s <b>title</b></h1><p>Own <a href="/">words</a> here.</p>'
            "<p>Listed under <q>theirs</q> and mine</p><blockquote><p>Theirs<br>too</p></blockquote>"
            '<nav aria-label="On this page"><svg><title>no</title></svg></nav>last'
        )
    )
    assert words.head == ["A page", "A clinical trial."]
    assert words.body == [
        ("A trial's title", False),
        ("Own words here.", True),
        ("Listed under", True),
        ("theirs", False),
        ("and mine", True),
        ("Theirs", False),
        ("too", False),
        ("On this page", True),
        ("last", True),
    ]


@pytest.mark.parametrize(
    "body",
    [
        "<p>She is eligible.</p>",
        "<p>She is <b>elig</b>ible.</p>",
        '<nav aria-label="Trials that match"></nav>',
        "<p>One arm of it.</p>",
        "<details><summary>Hope</summary></details>",
    ],
)
def test_a_never_word_is_found_wherever_the_site_says_it(body: str) -> None:
    assert any("never word" in fault for fault in faults(body))


def test_a_never_word_is_free_in_a_quotation_only() -> None:
    assert faults("<blockquote><p>Eligible</p></blockquote><p>of <q>an arm</q></p>") == []
    assert faults('<ul data-quoted=""><li><strong>City of Hope</strong></li></ul>') == []
    assert len(faults('<p data-quoted="">Eligible</p><p>Eligible</p>')) == 1


def test_the_first_trial_is_a_clinical_trial_in_the_page_and_in_a_shared_link() -> None:
    assert faults("<p>A clinical trial, then a trial.</p>") == []
    assert len(faults("<p>A trial.</p>")) == 1
    assert len(faults("<p>Words.</p>", description="A trial.")) == 1
    # The quoted title is not the first mention, and does not make the next one free.
    assert len(faults('<h1 data-quoted="">A clinical trial</h1><p>A trial.</p>')) == 1


@pytest.mark.parametrize(
    "body",
    [
        "<p>May stand in the way: 12</p>",
        "<p>12 rules may stand in the way</p>",
        "<summary>40 rules that don\u2019t seem to apply to Sam\u2019s story</summary>",
        "<p>Most of the rules don't seem to stand in the way.</p>",
        "<p>Three of these cards say the story doesn't say.</p>",
        "<dl><dt>May stand in the way</dt><dd>12</dd></dl>",
        "<table><tr><td>(7)</td><td>Doesn\u2019t seem to apply to this story</td></tr></table>",
        "<p>The story doesn\u2019t say. Ask the care team. (3 of 20)</p>",
    ],
)
def test_a_tally_is_found(body: str) -> None:
    assert any("a number beside" in fault for fault in faults(body))


@pytest.mark.parametrize(
    "body",
    [
        "<h3>Rule 14</h3><p>May stand in the way</p>",
        "<p>Rules 3 to 13 are in the closed section below.</p>",
        "<p>The story doesn't say if that was 4 weeks ago.</p>",
        "<p>Sam is nine. This rule doesn't seem to apply to Sam.</p>",
        "<summary>Rules that don\u2019t seem to apply to Sam\u2019s story</summary>",
    ],
)
def test_a_rules_number_and_a_plain_sentence_are_not_a_tally(body: str) -> None:
    assert [fault for fault in faults(body) if "a number beside" in fault] == []


def test_the_command_prints_places_and_never_words(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "a").mkdir()
    (tmp_path / "a" / "index.html").write_text(page("<p>SECRETWORDS are eligible</p>"))
    assert pages.main(["check", str(tmp_path)]) == 1
    printed = capsys.readouterr()
    assert "a/index.html, block 1" in printed.err
    assert "SECRETWORDS" not in printed.err + printed.out
    (tmp_path / "a" / "index.html").write_text(page("<p>Fine words</p>"))
    assert pages.main(["check", str(tmp_path)]) == 0


def test_an_empty_folder_fails_rather_than_passes(tmp_path: Path) -> None:
    assert pages.main(["check", str(tmp_path)]) == 1


METHODS = (
    "<title>How it was tested</title><body><p>An arm is one setup.</p><p>We excluded 56.</p>"
    "<p>May stand in the way was right 27 times in 68.</p></body>"
)
MAY_SAY = {
    "arm": "defined here",
    "excluded": "the plain word",
    pages.TALLY: "how often it was right",
}


def test_a_page_may_say_what_its_own_exceptions_name_and_no_other_page_may() -> None:
    words = pages.read_page(METHODS)
    assert pages.check_words(words, "methods/index.html", MAY_SAY) == []
    refused = pages.check_words(words, "help/index.html")
    assert len(refused) == 3
    assert any('"arm"' in one for one in refused) and any(pages.TALLY in one for one in refused)


def test_an_exception_covers_its_own_word_only_and_never_a_title() -> None:
    only_arm = {"arm": "defined here"}
    assert len(pages.check_words(pages.read_page(METHODS), "m", only_arm)) == 2
    titled = pages.read_page("<title>Each arm</title><body><p>An arm.</p></body>")
    assert pages.check_words(titled, "m", only_arm) == [
        'm, title or description 1: never word "arm"'
    ]


def test_an_exception_nobody_needs_any_more_fails() -> None:
    words = pages.read_page("<title>x</title><body><p>Nothing to allow.</p></body>")
    assert len(pages.check_words(words, "m", MAY_SAY)) == 3


def test_the_real_exceptions_are_for_the_methods_pages_alone_and_each_has_a_reason() -> None:
    assert set(pages.EXCEPTIONS) <= {"methods/index.html", "methods/site/index.html"}
    for allowed in pages.EXCEPTIONS.values():
        assert allowed and all(reason.strip() for reason in allowed.values())
