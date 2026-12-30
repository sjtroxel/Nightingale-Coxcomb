"""The alignment review: the rules, the sample, the sheet and its read-back (Phase 2 step 3a).

Made-up inputs for the logic, the sheet and the commands; the real files only for the counts Opus measured on
2026-12-09, which run in CI too (the label file and the SIGIR file are fetched there). The made-up texts are
free to print; **no test asserts on or prints a real criterion, trial or sheet text**: a real-file
assertion is over counts, annotation IDs and line numbers, computed first, so a failure names those and
never a line.
"""

from __future__ import annotations

import functools
import hashlib
import json
import re
import tomllib
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pytest

from nightingale_coxcomb.instrument import alignment as applier
from nightingale_coxcomb.instrument import request_builder as rb
from nightingale_coxcomb.instrument.exclusions import (
    Exclusion,
    ExclusionError,
    ExclusionList,
    parse_exclusions,
)
from nightingale_coxcomb.testset import align, build, extract, sources
from nightingale_coxcomb.testset import criteria as criteria_reader
from nightingale_coxcomb.testset.__main__ import main
from nightingale_coxcomb.testset.extract import Extract, write_extract
from nightingale_coxcomb.testset.trial_info import index, read_trial
from tests import inputs
from tests.label_fixtures import parquet_bytes
from tests.make_targets import commands
from tests.test_architecture import imports
from tests.testset_fixtures import (
    fixture_row,
    made_up_trial,
    sigir_bytes,
    trial_info_bytes,
    write_world,
)

PROMPTS = inputs.ROOT / "benchmark/prompts"
EXTRACT = inputs.ROOT / extract.EXTRACT_PATH
V1 = inputs.ROOT / align.EXCLUSIONS_V1
MAP = inputs.ROOT / align.MAP_PATH
V2 = inputs.ROOT / align.EXCLUSIONS_V2
SHEET = inputs.ROOT / align.SHEET_PATH
SIZE = 2  # the made-up world's sample

# --- a made-up trial with a criterion for every rule ----------------------------------------------
#
# Each text below is made up, so a failure may print it. The numbers are the position in ITEMS.

P = "lorem ipsum dolor sit amet consectetur adipiscing elit sed do eiusmod"
Q = "A unique rule: the participant must have a (documented) history of widgets_gadgets & *gizmos*"
S = "A duplicated rule: the participant must not take any of the listed medicines in the last week"
T = "T-rule: needs kidney function tests within 14 days AND needs liver function tests within 14 days"
U = "U-rule: has a fragment about bones in the history AND another fragment about teeth in the history"
V7 = "V7-rule: the common clause appears in two criteria for this trial, followed by more text here"
V8 = (
    "V8-rule: the common clause appears in two criteria for this trial, and a different ending here"
)
W = "W-rule: a whole numbered criterion that a longer judgment text will contain, in full"
X = "X-rule: the first thirty characters are shared, but then this criterion goes on its own way"
Z = "Z-rule: a criterion whose judged text is only a variant of it, so the full text differs"
Y = "Y-rule: this text sits only in a heading block that numbers no criterion at all"

ITEMS = [P + " alpha", P + " beta", Q, S, S, T, U, V7, V8, W, X, Z]
INCLUSION = "Inclusion Criteria:\n\n" + "\n\n".join(ITEMS) + "\n\nInclusion criteria: " + Y
RID_INC = "sigir-1__NCT00000001__inc"
RID_EXC = "sigir-1__NCT00000001__exc"

# (annotation ID, the judged text), all on sigir-1 / NCT00000001 / inclusion.
ROWS: list[tuple[int, str | None]] = [
    (1, Q),  # A at 2
    (
        2,
        Z[:60] + " x, and then a different ending that is not in the criterion",
    ),  # A at 11, flagged
    (3, S),  # C: the first of two judgments on the identical 3 and 4
    (4, S),  # C: the second
    (5, P + " beta"),  # D at 1
    (6, P + " gamma"),  # F: several share the prefix, none equals it
    (7, "kidney function tests within 14 days"),  # B at 5
    (8, U),  # A at 6, taken by E
    (9, "fragment about bones in the history"),  # B at 6, taken by E
    (10, "the common clause appears in two criteria for this trial"),  # F: inside several
    (11, "A longer judgment: " + W),  # F: contains a whole numbered criterion
    (
        12,
        X[:30] + " cters differ here, and this judgment text goes on well past the sixty mark",
    ),  # F
    (13, Y),  # F: in the raw text, in no numbered criterion
    (14, "completely unrelated text that appears nowhere in the trial at all, none of it"),  # F
    (15, None),  # v1
]


def write_v1(tmp_path: Path, entries: list[tuple[int, str, str]] | None = None) -> Path:
    path = tmp_path / "exclusions-v1.toml"
    blocks = ["version = 1"]
    for annotation_id, patient, trial in entries or [(15, "sigir-1", "NCT00000001")]:
        blocks.append(
            f"[[exclude]]\nannotation_id = {annotation_id}\npatient_id = {patient!r}\n"
            f'trial_id = {trial!r}\nreason = "made up"\nsource = "made up"'
        )
    path.write_text("\n\n".join(blocks) + "\n", encoding="utf-8")
    return path


def made_up_inputs(
    tmp_path: Path,
    rows: Sequence[tuple[int, str | None] | tuple[int, str | None, rb.Kind]] | None = None,
    inclusion: str = INCLUSION,
    exclusion: str | None = None,
) -> build.Inputs:
    table = criteria_reader.parse_criteria(
        parquet_bytes(
            tmp_path / "criteria.parquet",
            [
                fixture_row(
                    row[0],
                    "sigir-1",
                    "NCT00000001",
                    "inclusion" if len(row) == 2 else row[2],
                    criterion_text=row[1],
                )
                for row in (rows if rows is not None else ROWS)
            ],
        )
    )
    extra = {} if exclusion is None else {"exclusion_criteria": exclusion}
    record = made_up_trial("NCT00000001", inclusion_criteria=inclusion, **extra)
    return build.Inputs(
        notes={},
        criteria=table,
        sigir=sources.parse_sigir_trials(
            sigir_bytes({"sigir-1": [{"NCTID": "NCT00000001", **record}]}), "5" * 64
        ),
        extract=Extract(1, "nih-trial-info", "6" * 64, ()),
        prompt=rb.load_prompt(prompts=PROMPTS),
        label_file_sha256=table.sha256,
        extract_sha256="8" * 64,
    )


@pytest.fixture
def world(tmp_path: Path) -> align.Alignment:
    return align.align(made_up_inputs(tmp_path), align.load_v1(write_v1(tmp_path)))


def by_id(alignment: align.Alignment) -> dict[int, align.Row]:
    return {row.annotation_id: row for row in alignment.rows}


# --- the numbered criteria ------------------------------------------------------------------------


def test_the_numbered_criteria_are_the_ones_parse_criteria_numbers() -> None:
    shown, count = rb.parse_criteria(INCLUSION)
    items = align.numbered_criteria(INCLUSION)
    assert items == tuple(ITEMS)
    assert "".join(f"{i}. {c}\n" for i, c in enumerate(items)) == shown and len(items) == count
    # A heading block and a block under 5 characters are not numbered.
    assert align.numbered_criteria("Inclusion criteria:\n\nabcd\n\n  five5  \n\nlast one") == (
        "five5",
        "last one",
    )


def test_a_numbering_that_parse_criteria_would_not_make_is_refused_naming_the_request(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    original = rb.parse_criteria
    monkeypatch.setattr(
        rb, "parse_criteria", lambda raw: (original(raw)[0] + "x", original(raw)[1])
    )
    with pytest.raises(align.AlignError, match=RID_INC):
        align.align(made_up_inputs(tmp_path), align.load_v1(write_v1(tmp_path)))
    monkeypatch.setattr(rb, "parse_criteria", lambda raw: (original(raw)[0], original(raw)[1] + 1))
    with pytest.raises(align.AlignError, match=RID_INC):
        align.checked_criteria(INCLUSION, RID_INC)


# --- each rule and its placement ------------------------------------------------------------------


def test_each_rule_places_its_rows(world: align.Alignment) -> None:
    rows = by_id(world)
    placed = {i: (r.rule, r.first_rule, r.proposal) for i, r in rows.items()}
    assert placed == {
        1: ("A", None, ("match", 2)),
        2: ("A", None, ("match", 11)),
        3: ("C", None, ("match", 3)),
        4: ("C", None, ("match", 4)),
        5: ("D", None, ("match", 1)),
        6: ("F", None, ("exclude",)),
        7: ("B", None, ("match", 5)),
        8: ("E", "A", ("exclude",)),
        9: ("E", "B", ("exclude",)),
        10: ("F", None, ("exclude",)),
        11: ("F", None, ("exclude",)),
        12: ("F", None, ("exclude",)),
        13: ("F", None, ("exclude",)),
        14: ("F", None, ("exclude",)),
        15: ("v1", None, ("exclude",)),
    }
    assert [r.annotation_id for r in world.rows] == sorted(rows)
    assert {r.request_id for r in world.rows} == {RID_INC}
    assert (rows[1].patient_id, rows[1].trial_id, rows[1].kind) == (
        "sigir-1",
        "NCT00000001",
        "inclusion",
    )
    assert {rid: len(items) for rid, items in world.criteria.items()} == {
        RID_INC: len(ITEMS),
        RID_EXC: 1,
    }
    assert [rows[i].number for i in (1, 2, 5, 7, 8, 9, 6, 15)] == [2, 11, 1, 5, 6, 6, None, None]


def test_each_f_row_gives_the_first_reason_that_applies(world: align.Alignment) -> None:
    rows = by_id(world)
    assert rows[10].reason.startswith(align.F_INSIDE_SEVERAL) and "7, 8" in rows[10].reason
    assert rows[11].reason.startswith(align.F_CONTAINS_WHOLE) and "9" in rows[11].reason
    assert rows[12].reason.startswith(align.F_SHORT_PREFIX) and "10" in rows[12].reason
    assert rows[13].reason == align.F_RAW_ONLY
    assert rows[14].reason == align.F_NOT_FOUND
    assert rows[6].reason.startswith(align.F_SHARED_PREFIX) and "none equals it" in rows[6].reason
    # Every reason is a sentence of IDs and numbers: none holds a word of any text.
    for row in world.rows:
        assert not any(word in row.reason for word in ("kidney", "bones", "widgets", "lorem"))


def test_several_criteria_equal_to_the_text_but_not_all_alike_is_f() -> None:
    items = [P + " a", P + " a", P + " b"]
    verdict = align._verdict(P + " a", items, "\n\n".join(items))
    assert (verdict.rule, verdict.number) == ("F", None)
    assert "more than one equals it" in verdict.reason


def test_the_reasons_of_a_b_a_c_and_a_d_row_say_where_and_why(world: align.Alignment) -> None:
    rows = by_id(world)
    assert rows[7].reason == "the criterion text lies inside numbered criterion 5 only"
    assert rows[1].reason == "its first 60 characters equal numbered criterion 2 only"
    assert (
        "numbered criteria 3, 4 are identical" in rows[3].reason and "criterion 3" in rows[3].reason
    )
    assert "judgment 2 of 2" in rows[4].reason and rows[4].reason.endswith("criterion 4")
    assert "criteria 0, 1" in rows[5].reason and "only criterion 1 equals" in rows[5].reason
    assert rows[8].reason == "numbered criterion 6 would carry 2 judgments: 8, 9"
    assert rows[8].reason == rows[9].reason


def test_c_takes_the_hits_in_annotation_id_order(tmp_path: Path) -> None:
    # The same two judgments, listed in the opposite order, still take 3 then 4 by annotation ID.
    rows: list[tuple[int, str | None]] = [(40, S), (30, S), (15, None)]
    alignment = align.align(made_up_inputs(tmp_path, rows), align.load_v1(write_v1(tmp_path)))
    assert [(r.annotation_id, r.proposal) for r in alignment.rows if r.rule == "C"] == [
        (30, ("match", 3)),
        (40, ("match", 4)),
    ]


def test_a_set_with_more_judgments_than_duplicates_is_refused_naming_the_request(
    tmp_path: Path,
) -> None:
    rows = [*ROWS, (16, S)]
    with pytest.raises(align.AlignError, match=rf"{RID_INC}: 3 judgments on a set of 2"):
        align.align(made_up_inputs(tmp_path, rows), align.load_v1(write_v1(tmp_path)))


def test_e_takes_every_row_on_an_overloaded_criterion_and_keeps_the_first_rule(
    world: align.Alignment,
) -> None:
    rows = by_id(world)
    assert [(r.rule, r.first_rule, r.number) for r in (rows[8], rows[9])] == [
        ("E", "A", 6),
        ("E", "B", 6),
    ]
    assert rows[8].origin == "A" and rows[9].origin == "B" and rows[1].origin == "A"
    summary = align.summarize(world, SIZE)
    assert (summary.e_criteria, summary.e_judgments) == (1, 2)
    assert dict(summary.e_by_origin) == {"A": 1, "B": 1}
    assert dict(summary.by_origin) == {"A": 3, "B": 2, "C": 2, "D": 1, "F": 6, "v1": 1}
    assert dict(summary.by_rule) == {"A": 2, "B": 1, "C": 2, "D": 1, "E": 2, "F": 6, "v1": 1}
    assert (summary.placed, summary.kept) == (8, 6)


def test_a_text_the_rules_cannot_read_is_refused_naming_the_annotation(tmp_path: Path) -> None:
    for text in (None, ""):
        rows: list[tuple[int, str | None]] = [(1, Q), (2, text), (15, None)]
        with pytest.raises(align.AlignError, match="annotation 2: no criterion text"):
            align.align(made_up_inputs(tmp_path, rows), align.load_v1(write_v1(tmp_path)))


# --- exclusions-v1 --------------------------------------------------------------------------------


def test_v1s_ids_are_listed_not_categorized(world: align.Alignment) -> None:
    v1 = by_id(world)[15]
    assert (v1.rule, v1.first_rule, v1.number, v1.proposal) == ("v1", None, None, ("exclude",))
    assert [r.annotation_id for r in world.rows if r.rule == "v1"] == [15]


def test_a_v1_entry_that_does_not_fit_its_row_is_refused(tmp_path: Path) -> None:
    for entries in (
        [(15, "sigir-9", "NCT00000001")],
        [(15, "sigir-1", "NCT00000009")],
        [(999, "sigir-1", "NCT00000001")],
    ):
        with pytest.raises(align.AlignError, match=r"exclusions-v1.*annotation (15|999)"):
            align.align(made_up_inputs(tmp_path), align.load_v1(write_v1(tmp_path, entries)))


def test_the_real_v1_file_reads_and_names_883_and_886() -> None:
    assert [e.annotation_id for e in align.load_v1(V1).entries] == [883, 886]


# --- the sample -----------------------------------------------------------------------------------


def test_the_sample_is_drawn_from_the_seed_and_shown_sorted() -> None:
    assert align.SAMPLE_SEED == 20261202
    assert align.draw_sample(list(range(100, 200)), 5) == (101, 121, 139, 178, 193)
    assert align.draw_sample(list(range(100, 200)), 10) == (
        101,
        116,
        121,
        130,
        138,
        139,
        164,
        169,
        178,
        193,
    )
    # The pool is sorted first, so its order on the way in changes nothing.
    assert align.draw_sample(list(range(199, 99, -1)), 5) == (101, 121, 139, 178, 193)
    with pytest.raises(align.AlignError, match="a sample of 5 cannot be drawn from a pool of 4"):
        align.draw_sample([1, 2, 3, 4], 5)


def test_the_sample_never_holds_an_e_row_and_flags_a_row_whose_full_text_differs(
    world: align.Alignment,
) -> None:
    sample = align.sample_ids(world, SIZE)
    assert sample == (1, 2)
    assert 8 not in sample  # E took it, though its first rule was A
    # The pool is A's rows that E left: two. Row 8 was an A row first, and a third draw must not find it.
    with pytest.raises(align.AlignError, match="a sample of 3 cannot be drawn from a pool of 2"):
        align.sample_ids(world, 3)
    rows = by_id(world)
    assert [i for i in sample if align.differs(world, rows[i])] == [2]
    assert align.summarize(world, SIZE).flagged == 1
    assert align.read_ids(world) == (3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14)


# --- escaping -------------------------------------------------------------------------------------

SPEC_CHARACTERS = "\\`*_{}[]<>()#+-.!|~"


def test_every_character_that_matters_is_escaped_and_the_round_trip_is_exact() -> None:
    for char in SPEC_CHARACTERS:
        assert align.escape(char) == "\\" + char
    samples = [
        SPEC_CHARACTERS,
        "a\\*b\\\\c\\",
        "\\\\\\",
        "x \\` y \\\\` z",
        "&amp; <b>bold</b> [a](http://x.y/z) ![i](u) # h > q | t ~~s~~ 1. 2) - + * _",
        "plain words, no punctuation but these: ; / ? @ ^ $ % \" ' = , :",
        "",
        "non-ASCII: ≥ 18 years — “quoted” é",
    ]
    for text in samples:
        assert align.unescape(align.escape(text)) == text
    assert align.escape("a*b_c") == "a\\*b\\_c"


def test_a_text_the_sheet_cannot_show_faithfully_is_refused() -> None:
    for text in ("two\nlines", "a\ttab", " leading", "trailing ", "cr\rhere"):
        with pytest.raises(align.AlignError, match="where"):
            align._one_line(text, "where")


# --- the sheet ------------------------------------------------------------------------------------


def render(world: align.Alignment) -> str:
    return align.render_sheet(world, SIZE)


def test_the_sheet_has_no_trailing_whitespace_and_one_final_newline(world: align.Alignment) -> None:
    text = render(world)
    assert text.endswith("\n") and not text.endswith("\n\n")
    assert [n for n, line in enumerate(text.split("\n")[:-1], 1) if line != line.rstrip()] == []
    assert "\n\n\n" not in text
    assert render(world) == text  # the same inputs, the same bytes


def test_every_row_for_his_read_and_every_sampled_row_has_exactly_one_answer_line(
    world: align.Alignment,
) -> None:
    text = render(world)
    answers = [
        int(m.group(1)) for line in text.split("\n") if (m := re.fullmatch(r"answer (\d+):", line))
    ]
    assert sorted(answers) == sorted([*align.read_ids(world), *align.sample_ids(world, SIZE)])
    assert len(answers) == len(set(answers)) == align.summarize(world, SIZE).answer_lines
    # v1's two are listed, with no answer line; the three forms are shown, none on a line of its own.
    assert 15 not in answers
    assert "- `answer 1234: agree`" in text
    assert "- `answer 1234: match 7: your reason`" in text
    assert "- `answer 1234: exclude: your reason`" in text
    assert [line for line in text.split("\n") if line.startswith("answer ")] == [
        f"answer {i}:" for i in answers
    ]


def test_the_sections_come_in_the_order_e_f_b_c_d_sample_rest_v1(world: align.Alignment) -> None:
    headings = [line for line in render(world).split("\n") if line.startswith("## ")]
    assert [h.split(":")[0].split(" (")[0] for h in headings] == [
        "## How to answer",
        "## E",
        "## F",
        "## B",
        "## C",
        "## D",
        "## The sample of A",
        "## The rest of A, flagged by code",
        "## Already excluded by exclusions-v1",
    ]


def test_texts_are_shown_escaped_as_blockquote_lines_and_numbers_are_the_models(
    world: align.Alignment,
) -> None:
    text = render(world)
    assert "> " + align.escape(Q) in text  # row 1's text, in the sample
    assert "widgets\\_gadgets \\& \\*gizmos\\*" in text
    # The call's numbered criteria, once per group, with the proposed one marked after its number.
    assert f"> 5 **[proposed]**: {align.escape(T)}" in text
    assert f"> 4: {align.escape(S)}" in text
    assert text.count("**[proposed]**") == 1 + 2 + 1  # B's row 7, C's two, D's row 5
    assert text.count("; flag: full text differs") == 1  # only row 2, in the sample
    assert "(part of criterion 5)" in text
    # E: its criterion once, then each judgment on it.
    assert f"### `{RID_INC}`, numbered criterion 6" in text
    assert text.count("Annotation 8\n") == 1 and text.count("Annotation 9\n") == 1
    assert "first placed by rule A" in text and "first placed by rule B" in text


def test_the_sheet_is_written_once_and_a_second_write_changes_nothing(
    world: align.Alignment, tmp_path: Path
) -> None:
    path = tmp_path / "evidence" / "phase-2" / "alignment-review.md"
    body = align.write_sheet(world, path, SIZE)
    assert path.read_bytes() == body == render(world).encode("utf-8")
    path.write_bytes(body + b"he was here")
    with pytest.raises(align.SheetExists, match="write-once"):
        align.write_sheet(world, path, SIZE)
    assert path.read_bytes() == body + b"he was here"


# --- reading it back ------------------------------------------------------------------------------


def fill(text: str, answers: dict[int, str]) -> str:
    lines = text.split("\n")
    for number, line in enumerate(lines):
        found = align.ANSWER_LINE.fullmatch(line)
        if found and int(found.group(1)) in answers:
            lines[number] = f"answer {found.group(1)}: {answers[int(found.group(1))]}"
    return "\n".join(lines)


def read(world: align.Alignment, text: str) -> dict[int, align.Answer]:
    return align.read_sheet(text, world, SIZE)


def test_a_blank_sheet_reads_back_blank(world: align.Alignment) -> None:
    answers = read(world, render(world))
    assert sorted(answers) == [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14]
    assert {a.kind for a in answers.values()} == {"blank"}
    lines = align.status_lines(answers, world, SIZE)
    assert lines[0] == "his read: 12 answer lines; 12 blank, 0 agree, 0 match, 0 exclude"
    assert lines[1] == "the sample: 2 answer lines; 2 blank, 0 agree, 0 match, 0 exclude"
    assert lines[2] == "the rest of A: 0 answer lines; 0 blank, 0 agree, 0 match, 0 exclude"
    assert lines[3] == "a sampled row answered other than agree: no"
    assert lines[4] == "kept on the answers so far (a blank row at its proposal): 6"
    assert lines[5] == "collisions: none"


def test_each_answer_form_is_read(world: align.Alignment) -> None:
    text = fill(
        render(world),
        {
            1: "agree",
            3: "match 7: it is the seventh, not the third",
            4: "exclude: a reason: with a colon",
            5: "   agree   ",
            6: "match 0: x",
        },
    )
    answers = read(world, text)
    assert answers[1] == align.Answer("agree")
    assert answers[3] == align.Answer("match", 7, "it is the seventh, not the third")
    assert answers[4] == align.Answer("exclude", None, "a reason: with a colon")
    assert answers[5] == align.Answer("agree")
    assert answers[6] == align.Answer("match", 0, "x")
    assert answers[2].kind == "blank" and answers[14].kind == "blank"
    lines = align.status_lines(answers, world, SIZE)
    assert lines[0] == "his read: 12 answer lines; 8 blank, 1 agree, 2 match, 1 exclude"
    assert lines[1] == "the sample: 2 answer lines; 1 blank, 1 agree, 0 match, 0 exclude"
    assert lines[3] == "a sampled row answered other than agree: no"
    # A sampled row answered other than agree is the §7.3 trigger, and is counted, not read out.
    other = read(world, fill(render(world), {2: "exclude: SECRET-REASON"}))
    shown = align.status_lines(other, world, SIZE)
    assert (
        shown[3] == "a sampled row answered other than agree: YES (1): all of A is checked (§7.3)"
    )
    assert not any("SECRET" in line for line in shown)


@pytest.mark.parametrize(
    "answer",
    [
        "match 5:",
        "match 5: ",
        "match: reason",
        "match 99: SECRET-REASON",
        "match 12: SECRET-REASON",
        "match -1: SECRET-REASON",
        "match 3.5: SECRET-REASON",
        "match 03: SECRET-REASON",
        "exclude:",
        "exclude SECRET-REASON",
        "exclude : SECRET-REASON",
        "agree SECRET-REASON",
        "agree: SECRET-REASON",
        "yes SECRET-REASON",
        "SECRET-REASON",
    ],
)
def test_a_malformed_answer_is_refused_naming_the_annotation_and_the_line_never_his_text(
    world: align.Alignment, answer: str
) -> None:
    text = fill(render(world), {7: answer})
    line = text.split("\n").index(f"answer 7: {answer}") + 1
    with pytest.raises(align.AnswerError, match=rf"annotation 7, line {line}:") as raised:
        read(world, text)
    assert "SECRET" not in str(raised.value)


def test_a_duplicate_or_unknown_id_is_refused(world: align.Alignment) -> None:
    text = render(world)
    twice = text.replace("answer 9:", "answer 7:")
    with pytest.raises(align.AnswerError, match=r"lines \d+ and \d+ both answer annotation 7"):
        read(world, twice)
    with pytest.raises(align.AnswerError, match=r"line \d+: annotation 9999 is not in the sheet"):
        read(world, text.replace("answer 9:", "answer 9999:"))
    # v1's and a placed A row outside the sample have no answer line either.
    with pytest.raises(align.AnswerError, match="annotation 15 is not in the sheet"):
        read(world, text.replace("answer 9:", "answer 15:"))


def test_a_change_outside_an_answer_line_is_refused_with_its_line_number_only(
    world: align.Alignment,
) -> None:
    text = render(world)
    lines = text.split("\n")
    target = next(n for n, line in enumerate(lines) if "kidney" in line)
    changed = [*lines]
    changed[target] = changed[target].replace("kidney", "kidnez")
    with pytest.raises(align.SheetChanged, match=rf"first at line {target + 1}$") as raised:
        read(world, "\n".join(changed))
    assert "kidney" not in str(raised.value) and "kidnez" not in str(raised.value)
    header = next(n for n, line in enumerate(lines) if line.startswith("This is the label-blind"))
    changed = [*lines]
    changed[header] += "."
    with pytest.raises(align.SheetChanged, match=rf"first at line {header + 1}$"):
        read(world, "\n".join(changed))
    # An answer line removed, an extra line, a trailing newline more or less, a CR: each is a change.
    first_answer = lines.index("answer 1:")
    with pytest.raises(align.SheetChanged, match=rf"first at line {first_answer + 1}$"):
        read(world, "\n".join(lines[:first_answer] + lines[first_answer + 1 :]))
    with pytest.raises(align.SheetChanged, match="first at line"):
        read(world, text + "\n")
    with pytest.raises(align.SheetChanged, match="first at line"):
        read(world, text[:-1])
    with pytest.raises(align.SheetChanged, match="first at line"):
        read(world, text.replace("\n", "\r\n"))
    with pytest.raises(align.SheetChanged, match="first at line"):
        read(world, text.replace("answer 7:", "answers 7:"))


def test_a_changed_answer_id_format_is_a_change(world: align.Alignment) -> None:
    with pytest.raises(align.SheetChanged, match="first at line"):
        read(world, render(world).replace("answer 7:", "answer 07:"))


def test_a_missing_sheet_is_its_own_refusal(world: align.Alignment, tmp_path: Path) -> None:
    with pytest.raises(align.SheetMissing, match="make align-sheet"):
        align.read_sheet_file(world, tmp_path / "none.md", SIZE)
    path = tmp_path / "sheet.md"
    path.write_bytes(b"\xff\xfe not text")
    with pytest.raises(align.SheetChanged, match="UTF-8"):
        align.read_sheet_file(world, path, SIZE)


# --- the commands, end to end, on a made-up world -------------------------------------------------

RULE_TEXT = "the participant must have item number {n:03d} documented"
BIG = 105  # criteria in the command world's trial: more than the sample's size


def command_world(tmp_path: Path) -> tuple[list[str], Path]:
    """A made-up label file, SIGIR file and extract with BIG unique criteria: enough A rows for the sample."""
    criteria = [f"Rule {n:03d} of the made-up trial: {RULE_TEXT.format(n=n)}" for n in range(BIG)]
    record = made_up_trial(
        "NCT00000001", inclusion_criteria="Inclusion criteria:\n\n" + "\n\n".join(criteria)
    )
    rows = [
        fixture_row(n + 1, "sigir-1", "NCT00000001", "inclusion", criterion_text=text)
        for n, text in enumerate(criteria)
    ]
    rows.append(
        fixture_row(
            BIG + 1,
            "sigir-1",
            "NCT00000001",
            "inclusion",
            criterion_text="ZEBRA text that is nowhere in the trial",
        )
    )
    rows.append(fixture_row(BIG + 2, "sigir-1", "NCT00000001", "inclusion", criterion_text=None))
    trial_info = trial_info_bytes({"NCT00000009": made_up_trial("NCT00000009")})
    sigir = sigir_bytes({"sigir-1": [{"NCTID": "NCT00000001", **record}]})
    made = write_world(tmp_path, rows, sigir, trial_info)
    write_extract(
        made.extract,
        hashlib.sha256(trial_info).hexdigest(),
        [read_trial(trial_info, index(trial_info), "NCT00000009")],
    )
    v1 = write_v1(tmp_path, [(BIG + 2, "sigir-1", "NCT00000001")])
    sheet = tmp_path / "out" / "alignment-review.md"
    flags = [
        "--manifest",
        str(made.manifest),
        "--raw",
        str(made.raw),
        "--extract",
        str(made.extract),
        "--sheet",
        str(sheet),
        "--exclusions",
        str(v1),
    ]
    return flags, sheet


def test_the_commands_write_the_sheet_once_read_it_back_and_print_no_text(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(inputs.ROOT)
    flags, sheet = command_world(tmp_path)
    assert main(["align-status", *flags]) == 2  # no sheet yet: could not run
    assert main(["align-sheet", *flags]) == 0
    written = sheet.read_bytes()
    assert main(["align-sheet", *flags]) == 2  # write-once
    assert sheet.read_bytes() == written
    assert main(["align-status", *flags]) == 0
    seen = capsys.readouterr()
    assert "his read: 1 answer lines; 1 blank" in seen.out
    assert "the sample: 100 answer lines; 100 blank" in seen.out
    assert "the rest of A: 0 answer lines" in seen.out
    assert "kept on the answers so far (a blank row at its proposal): 105" in seen.out
    assert "collisions: none" in seen.out
    assert "answer lines 101" in seen.out and "sha256" in seen.out
    assert str(len(written)) in seen.out.replace(",", "")
    assert hashlib.sha256(written).hexdigest() in seen.out

    # He fills in: a reason is read, counted, never printed; a sampled row not `agree` is the trigger.
    text = sheet.read_text(encoding="utf-8")
    sampled = sorted(int(m.group(1)) for m in re.finditer(r"^### Annotation (\d+)$", text, re.M))
    assert len(sampled) == 100
    sheet.write_text(
        fill(
            text,
            {
                sampled[0]: "agree",
                sampled[1]: "exclude: SECRET-REASON",
                BIG + 1: "exclude: SECRET-TOO",
            },
        ),
        encoding="utf-8",
    )
    assert main(["align-status", *flags]) == 0
    seen = capsys.readouterr()
    assert "his read: 1 answer lines; 0 blank, 0 agree, 0 match, 1 exclude" in seen.out
    assert "the sample: 100 answer lines; 98 blank, 1 agree, 0 match, 1 exclude" in seen.out
    assert "YES (1)" in seen.out
    assert "kept on the answers so far (a blank row at its proposal): 104" in seen.out

    # A collision: the made-up F row matched onto the criterion a sampled row he agreed with already holds.
    # Exit 1, after the IDs are printed; never a reason, never a text.
    held = sampled[0] - 1  # the made-up row N is on criterion N - 1
    sheet.write_text(
        fill(text, {sampled[0]: "agree", BIG + 1: f"match {held}: SECRET-TOO"}), encoding="utf-8"
    )
    assert main(["align-status", *flags]) == 1
    seen = capsys.readouterr()
    assert f"criterion {held}: {sampled[0]}, {BIG + 1}" in seen.out
    assert "collisions: 1" in seen.out and "collisions: none" not in seen.out
    for stream in (seen.out, seen.err):
        assert "SECRET" not in stream and "ZEBRA" not in stream and "item number" not in stream

    # Any change outside an answer line: exit 1, a line number, never the line. A bad answer: exit 1.
    sheet.write_text(
        sheet.read_text(encoding="utf-8").replace("Rule 007", "Rule 0O7", 1), encoding="utf-8"
    )
    assert main(["align-status", *flags]) == 1
    sheet.write_text(fill(text, {sampled[0]: "SECRET-WORDS"}), encoding="utf-8")
    assert main(["align-status", *flags]) == 1
    seen = capsys.readouterr()
    assert "first at line" in seen.err and f"annotation {sampled[0]}, line" in seen.err
    for stream in (seen.out, seen.err):
        assert "SECRET" not in stream and "ZEBRA" not in stream
        assert "item number" not in stream and "made-up trial" not in stream


def test_the_commands_print_no_text_of_any_kind(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(inputs.ROOT)
    flags, _ = command_world(tmp_path)
    assert main(["align-sheet", *flags]) == 0
    assert main(["align-status", *flags]) == 0
    seen = capsys.readouterr()
    for stream in (seen.out, seen.err):
        assert (
            "ZEBRA" not in stream and "item number" not in stream and "made-up trial" not in stream
        )
    assert "by the rule that first placed each: A 105, B 0, C 0, D 0, F 1, v1 1" in seen.out
    assert "kept 105" in seen.out and "placed 105" in seen.out
    assert "rule E: 0 numbered criteria carry 0 judgments" in seen.out


# --- the rest of A: §7.3's check of all of A, code first -------------------------------------------
#
# A second made-up world, built to put every flag on a row: one A row whose text is a heading plus two whole
# criteria (the shape of the real row 307), one that is a variant of its criterion, two that share their first
# 60 characters with the other kind's criterion, a variant taken by E, and plain A rows.

HEAD = "Heading of a group of rules, which stands as a criterion of its own in the list"
SUB1 = "Sub-item one: the participant has a documented diagnosis made within the last year"
SUB2 = "Sub-item two: the participant is at least eighteen years old on the day of consent"
VAR = "Variant rule: the participant must be able to swallow tablets whole without any difficulty"
PLAIN1 = "Plain rule one: the participant has had no other treatment for this disease before"
PLAIN2 = "Plain rule two: the participant has a stable address and a means of travel to the site"
BUSY = "Busy rule: the participant takes part in no other study at the same time as this one"
OPEN = "Shared opening of two criteria, one inclusion and one exclusion, that agree here"
INC_SHARED = OPEN + " and then end as the inclusion criterion"
EXC_SHARED = OPEN + " and then end as the exclusion criterion"
INC_ITEMS = [HEAD, SUB1, SUB2, VAR, PLAIN1, PLAIN2, BUSY, INC_SHARED]
EXC_OWN = HEAD[:60] + " but is an exclusion rule that goes its own way after that"
EXC_PLAIN = "Another exclusion rule that nothing else in this made-up world resembles at all"
EXC_ITEMS = [EXC_OWN, EXC_SHARED, EXC_PLAIN]
REST_INC = "Inclusion criteria:\n\n" + "\n\n".join(INC_ITEMS)
REST_EXC = "Exclusion criteria:\n\n" + "\n\n".join(EXC_ITEMS)
RID_INC_R = "sigir-1__NCT00000001__inc"
RID_EXC_R = "sigir-1__NCT00000001__exc"

# (annotation ID, text, kind)
REST_ROWS: list[tuple[int, str | None, rb.Kind]] = [
    (
        20,
        f"{HEAD} {SUB1} {SUB2}",
        "inclusion",
    ),  # A at 0: differs, shares with exc 0, contains 1 and 2
    (
        21,
        VAR[:60] + " and, in other words, a different ending that is not in the list",
        "inclusion",
    ),
    (22, PLAIN1, "inclusion"),  # A at 4
    (23, PLAIN2, "inclusion"),  # A at 5
    (25, INC_SHARED, "inclusion"),  # A at 7; shares its first 60 with exclusion criterion 1
    (26, EXC_SHARED, "exclusion"),  # A at 1; shares its first 60 with inclusion criterion 7
    (27, EXC_PLAIN, "exclusion"),  # A at 2
    (
        30,
        BUSY[:60] + " and then a longer ending the criterion does not have, so it differs",
        "inclusion",
    ),
    (31, BUSY, "inclusion"),  # 30 and 31 are both A at 6: E takes both
    (15, None, "inclusion"),  # v1: no text, already excluded
]
REST_CANDIDATES = {20, 21, 25, 26}  # outside E and outside the sample, code flags these


@pytest.fixture
def rest_world(tmp_path: Path) -> align.Alignment:
    inputs_ = made_up_inputs(tmp_path, REST_ROWS, REST_INC, REST_EXC)
    return align.align(inputs_, align.load_v1(write_v1(tmp_path)))


def test_the_rest_world_is_placed_as_built(rest_world: align.Alignment) -> None:
    placed = {i: (r.rule, r.first_rule, r.proposal) for i, r in by_id(rest_world).items()}
    assert placed == {
        20: ("A", None, ("match", 0)),
        21: ("A", None, ("match", 3)),
        22: ("A", None, ("match", 4)),
        23: ("A", None, ("match", 5)),
        25: ("A", None, ("match", 7)),
        26: ("A", None, ("match", 1)),
        27: ("A", None, ("match", 2)),
        30: ("E", "A", ("exclude",)),
        31: ("E", "A", ("exclude",)),
        15: ("v1", None, ("exclude",)),
    }


def test_each_flag_and_their_order(rest_world: align.Alignment) -> None:
    rows = by_id(rest_world)
    assert align.row_flags(rest_world, rows[20]) == [
        "full text differs",
        "shares its first 60 characters with exclusion criterion 0",
        "also contains numbered criteria 1, 2",
    ]
    assert align.row_flags(rest_world, rows[21]) == ["full text differs"]
    assert align.row_flags(rest_world, rows[25]) == [
        "shares its first 60 characters with exclusion criterion 1"
    ]
    assert align.row_flags(rest_world, rows[26]) == [
        "shares its first 60 characters with inclusion criterion 7"
    ]
    assert align.row_flags(rest_world, rows[22]) == [] == align.row_flags(rest_world, rows[27])
    # The sample's view leaves the shared-prefix flag out and keeps the other two, in order.
    assert align.row_flags(rest_world, rows[20], shared_prefix=False) == [
        "full text differs",
        "also contains numbered criteria 1, 2",
    ]
    # A row that equals its criterion is flagged `also contains` by nothing: only a differing row is.
    assert align.contained_criteria(rest_world, rows[22]) == ()
    assert align.shared_prefix_hits(rest_world, rows[20]) == (0,)
    assert align.shared_prefix_hits(rest_world, rows[22]) == ()


def test_the_rest_takes_both_kinds_of_flag_and_never_a_sampled_row_or_an_e_row(
    rest_world: align.Alignment,
) -> None:
    pool = [r.annotation_id for r in rest_world.rows if r.rule == "A"]
    assert pool == [20, 21, 22, 23, 25, 26, 27]  # 30 and 31 were A first, and E took them
    for size in range(0, len(pool) + 1):
        sampled = set(align.sample_ids(rest_world, size))
        rest = align.rest_ids(rest_world, size)
        assert rest == tuple(sorted(REST_CANDIDATES - sampled))
        assert not set(rest) & sampled and not set(rest) & {30, 31}
    assert align.rest_ids(rest_world, 0) == (20, 21, 25, 26)
    assert align.rest_ids(rest_world, len(pool)) == ()
    # Row 30's full text differs from its criterion, but E has it: not in the rest.
    assert align.differs(rest_world, by_id(rest_world)[30])


def test_the_summary_counts_the_rest_and_each_flag(rest_world: align.Alignment) -> None:
    summary = align.summarize(rest_world, 0)
    assert summary.rest == (20, 21, 25, 26)
    assert dict(summary.rest_flags) == {
        "full text differs": 2,
        "shares": 3,
        "also contains numbered criteria": 1,
    }
    assert summary.answer_lines == summary.read_rows + 0 + 4
    assert align.summarize(rest_world, 7).sample_contains == 1
    assert align.summarize(rest_world, 7).rest == ()


def test_the_sample_section_shows_the_also_contains_flag_and_the_rest_section_the_rest(
    rest_world: align.Alignment,
) -> None:
    everything = align.render_sheet(rest_world, 7)
    assert (
        f"- call `{RID_INC_R}`, matched to numbered criterion 0; flag: full text differs; "
        "flag: also contains numbered criteria 1, 2"
    ) in everything
    assert "shares its first 60" not in everything.split("## The rest of A")[0]
    assert "## The rest of A, flagged by code (0 rows)" in everything
    text = align.render_sheet(rest_world, 0)
    assert "## The rest of A, flagged by code (4 rows)" in text
    section = text.split("## The rest of A, flagged by code")[1].split("## Already excluded")[0]
    assert f"### `{RID_INC_R}`" in section and f"### `{RID_EXC_R}`" in section
    assert section.index(RID_EXC_R) < section.index(RID_INC_R)  # grouped by request ID, sorted
    for annotation_id in (20, 21, 25, 26):
        assert section.count(f"#### Annotation {annotation_id}\n") == 1
        assert section.count(f"answer {annotation_id}:\n") == 1
    assert (
        "- flags: full text differs; shares its first 60 characters with exclusion criterion 0; "
        "also contains numbered criteria 1, 2"
    ) in section
    assert "- rule A; proposal: match 0" in section and "**[proposed]**" in section
    # The criteria of the call are listed in full, the matched ones marked.
    assert f"> 0 **[proposed]**: {align.escape(HEAD)}" in section
    assert f"> 1: {align.escape(SUB1)}" in section
    # The sheet states rules and proposals, never a verdict.
    assert "found wrong" not in text and "was wrong" not in text
    assert "refused by `make align-status`" in text


def test_the_rest_sections_answer_lines_are_read_back_and_parsed(
    rest_world: align.Alignment,
) -> None:
    text = align.render_sheet(rest_world, 0)
    ids = sorted(int(m.group(1)) for m in re.finditer(r"^answer (\d+):$", text, re.M))
    assert ids == sorted([*align.read_ids(rest_world), 20, 21, 25, 26])
    filled = fill(text, {20: "agree", 21: "match 4: because", 25: "exclude: a reason", 30: "agree"})
    answers = align.read_sheet(filled, rest_world, 0)
    assert answers[20] == align.Answer("agree")
    assert answers[21] == align.Answer("match", 4, "because")
    assert answers[25] == align.Answer("exclude", None, "a reason")
    assert answers[26].kind == "blank" and answers[30].kind == "agree"
    lines = align.status_lines(answers, rest_world, 0)
    assert lines[2] == "the rest of A: 4 answer lines; 1 blank, 1 agree, 1 match, 1 exclude"
    # A row outside the read, the sample and the rest has no answer line.
    with pytest.raises(align.AnswerError, match="annotation 22 is not in the sheet"):
        align.read_sheet(text.replace("answer 20:", "answer 22:"), rest_world, 0)
    # A match outside the call's criteria is refused: row 26 is in the exclusion call, which has 3.
    with pytest.raises(align.AnswerError, match="annotation 26, line"):
        align.read_sheet(fill(text, {26: "match 3: x"}), rest_world, 0)


def test_projected_takes_each_answer_form_and_keeps_an_e_row_excluded_on_agree(
    rest_world: align.Alignment,
) -> None:
    base = align.projected(rest_world, {})
    assert sorted(base) == [20, 21, 22, 23, 25, 26, 27, 30, 31]  # every row but v1's (none here)
    assert base[21] == ("match", 3) and base[30] == ("exclude",)
    answers = {
        20: align.Answer("agree"),
        21: align.Answer("match", 4, "r"),
        22: align.Answer("exclude", None, "r"),
        23: align.Answer("blank"),
        30: align.Answer("agree"),  # an E row answered agree stays excluded
        31: align.Answer("match", 6, "r"),  # an E row answered match becomes a match
    }
    now = align.projected(rest_world, answers)
    assert now[20] == ("match", 0)
    assert now[21] == ("match", 4)
    assert now[22] == ("exclude",)
    assert now[23] == ("match", 5)
    assert now[30] == ("exclude",)
    assert now[31] == ("match", 6)
    assert now[25] == base[25] and now[27] == base[27]


def test_projected_leaves_out_a_v1_row(world: align.Alignment) -> None:
    assert 15 not in align.projected(world, {}) and len(align.projected(world, {})) == 14


def test_collisions_find_two_rows_matched_onto_one_criterion_and_none_on_the_unanswered_world(
    rest_world: align.Alignment, world: align.Alignment
) -> None:
    assert align.collisions(rest_world, {}) == []
    assert align.collisions(world, {}) == []
    # 21 moved onto criterion 4 meets 22, which stays there.
    answers = {21: align.Answer("match", 4, "r")}
    assert align.collisions(rest_world, answers) == [(RID_INC_R, 4, (21, 22))]
    # Both E rows matched onto the same criterion collide; one matched alone does not.
    both = {30: align.Answer("match", 6, "r"), 31: align.Answer("match", 6, "r")}
    assert align.collisions(rest_world, both) == [(RID_INC_R, 6, (30, 31))]
    assert align.collisions(rest_world, {30: align.Answer("match", 6, "r")}) == []
    # Excluding one of two removes the collision; the same number in the other call is another criterion.
    cleared = {**answers, 22: align.Answer("exclude", None, "r")}
    assert align.collisions(rest_world, cleared) == []
    other_call = {
        26: align.Answer("match", 0, "r")
    }  # exclusion call's criterion 0: nobody holds it
    assert align.collisions(rest_world, other_call) == []
    lines = align.status_lines(
        align.read_sheet(
            fill(align.render_sheet(rest_world, 0), {21: "match 4: SECRET-REASON"}), rest_world, 0
        ),
        rest_world,
        0,
    )
    assert lines[-2:] == ["collisions: 1", f"  {RID_INC_R} criterion 4: 21, 22"]
    assert not any("SECRET" in line for line in lines)


# --- structure ------------------------------------------------------------------------------------


def test_align_is_not_a_pyarrow_importer_and_the_run_path_never_imports_it() -> None:
    source = (inputs.ROOT / "src/nightingale_coxcomb/testset/align.py").read_text(encoding="utf-8")
    assert "pyarrow" not in {name.split(".")[0] for _, name in imports(source)}
    # `run/` and `instrument/` importing testset/ at all is refused by tests/test_architecture.py.


def test_the_module_holds_no_count() -> None:
    """The counts are computed, and pinned by the real-file tests below, never written in align.py."""
    text = (inputs.ROOT / "src/nightingale_coxcomb/testset/align.py").read_text(encoding="utf-8")
    assert not re.findall(
        r"(?<![0-9,.])(?:927|969|922|1,?001|1,?015|1,?013|191|91|63|32)(?![0-9])", text
    )


def test_the_four_make_targets_exist_with_help_lines_and_only_align_check_is_in_check() -> None:
    """*Changed 2026-12-09 (Phase 2 step 3c):* ``align-map`` and ``align-check`` join the two targets of
    step 3a, and ``align-check`` goes into ``make check``; the sheet's status and the writers do not."""
    makefile = (inputs.ROOT / "Makefile").read_text(encoding="utf-8")
    phony = next(line for line in makefile.split("\n") if line.startswith(".PHONY"))
    for target in ("align-sheet", "align-status", "align-map", "align-check"):
        assert target in phony.split()
        assert re.search(rf"^{target}: .*## .+", makefile, re.M)
        assert f"@$(PY).testset {target}" in makefile
    # *Changed 2026-12-30:* asked of ``make``: ``check`` names its parts in lists that CI's jobs share.
    run = [line.split()[-1] for line in commands("check") if ".testset " in line]
    assert "align-check" in run
    assert not {"align-sheet", "align-status", "align-map"} & set(run)


# --- the real files: the counts Opus measured -----------------------------------------------------


@functools.cache
def real() -> align.Alignment:
    inputs.require("hf-criterion-labels", "sigir-retrieved-trials")
    return align.align(
        build.load_inputs(inputs.MANIFEST, inputs.RAW, EXTRACT, PROMPTS), align.load_v1(V1)
    )


@functools.cache
def real_sheet() -> str:
    return align.render_sheet(real())


def count_by(rows: Any, key: Any) -> dict[str, int]:
    counts: dict[str, int] = {}
    for row in rows:
        counts[key(row)] = counts.get(key(row), 0) + 1
    return dict(sorted(counts.items()))


def test_the_real_rules_place_the_rows_as_opus_measured() -> None:
    assert count_by(real().rows, lambda r: r.origin) == {
        "A": 927,
        "B": 63,
        "C": 8,
        "D": 3,
        "F": 12,
        "v1": 2,
    }
    assert count_by(real().rows, lambda r: r.rule) == {
        "A": 922,
        "B": 36,
        "C": 8,
        "D": 3,
        "E": 32,
        "F": 12,
        "v1": 2,
    }
    assert [r.annotation_id for r in real().rows if r.rule == "v1"] == [883, 886]


def test_the_real_f_rows_have_the_reasons_opus_counted() -> None:
    phrases = (
        align.F_INSIDE_SEVERAL,
        align.F_CONTAINS_WHOLE,
        align.F_SHORT_PREFIX,
        align.F_RAW_ONLY,
        align.F_NOT_FOUND,
        align.F_SHARED_PREFIX,
    )
    counts = count_by(
        (r for r in real().rows if r.rule == "F"),
        lambda r: next(p for p in phrases if r.reason.startswith(p)),
    )
    assert counts == {
        align.F_CONTAINS_WHOLE: 4,
        align.F_NOT_FOUND: 6,
        align.F_RAW_ONLY: 1,
        align.F_SHORT_PREFIX: 1,
    }


def test_the_real_c_rows_are_eight_sets_of_one_judgment() -> None:
    sets = [r.reason for r in real().rows if r.origin == "C"]
    assert len(sets) == 8
    assert all("judgment 1 of 1" in reason for reason in sets)
    assert len({(r.request_id, r.reason) for r in real().rows if r.origin == "C"}) == 8


def test_the_real_e_criteria_are_twelve_carrying_thirty_two_judgments() -> None:
    e_rows = [r for r in real().rows if r.rule == "E"]
    assert len({(r.request_id, r.number) for r in e_rows}) == 12
    assert len(e_rows) == 32
    assert count_by(e_rows, lambda r: r.origin) == {"A": 5, "B": 27}
    assert all(r.proposal == ("exclude",) and r.first_rule == r.origin for r in e_rows)


def test_the_extract_trials_rows_are_twenty_seven_a_and_one_f() -> None:
    extracted = {trial.nct_id for trial in extract.read_extract(EXTRACT).trials}
    on_extract = [r for r in real().rows if r.trial_id in extracted]
    assert count_by(on_extract, lambda r: r.origin) == {"A": 27, "F": 1}


def test_the_real_counts_kept_read_pool_sample() -> None:
    summary = align.summarize(real())
    assert (summary.total, summary.placed, summary.kept) == (1015, 1001, 969)
    assert (summary.read_rows, summary.pool, len(summary.sample), len(summary.rest)) == (
        91,
        922,
        100,
        30,
    )
    assert summary.answer_lines == 221
    assert (
        summary.flagged == 4
    )  # counted by this build; the sample's flag is code's pre-check (§7.3)
    assert (
        len(real().criteria) == 210
    )  # every call's numbering was cross-checked with parse_criteria
    sample_rows = {
        r.annotation_id: r for r in real().rows if r.annotation_id in set(summary.sample)
    }
    assert len(sample_rows) == 100 and {r.rule for r in sample_rows.values()} == {"A"}
    assert list(summary.sample) == sorted(summary.sample)


def test_every_real_judgment_is_in_exactly_one_of_kept_e_f_and_v1() -> None:
    label_ids = sorted(
        row.annotation_id for row in criteria_reader.load_criteria(inputs.MANIFEST, inputs.RAW).rows
    )
    kept = [r.annotation_id for r in real().rows if r.proposal[0] == "match"]
    e_ids = [r.annotation_id for r in real().rows if r.rule == "E"]
    f_ids = [r.annotation_id for r in real().rows if r.rule == "F"]
    v1_ids = [r.annotation_id for r in real().rows if r.rule == "v1"]
    parts = [*kept, *e_ids, *f_ids, *v1_ids]
    assert sorted(parts) == label_ids
    assert len(parts) == len(set(parts)) == 1015
    assert all(real().rows[n].annotation_id == label_ids[n] for n in range(len(label_ids)))


def test_every_real_number_is_inside_its_calls_criteria_and_no_two_kept_rows_share_one() -> None:
    placed = [r for r in real().rows if r.proposal[0] == "match"]
    outside = [
        r.annotation_id
        for r in placed
        if r.number is None or r.number >= len(real().criteria[r.request_id])
    ]
    assert outside == []
    keys = [(r.request_id, r.number) for r in placed]
    assert len(keys) == len(set(keys))


def test_every_real_text_survives_the_escape_round_trip_and_fits_the_layout() -> None:
    texts = [t for t in real().texts.values() if t is not None]
    assert len(texts) == 1014
    assert sum(1 for t in texts if align.unescape(align.escape(t)) == t) == len(texts)
    hazards = [
        i
        for i, t in real().texts.items()
        if t is not None and (t != t.strip() or any(c in t for c in "\n\r\t`"))
    ]
    assert hazards == []
    criteria_with_newline = [
        rid for rid, items in real().criteria.items() if any("\n" in item for item in items)
    ]
    assert criteria_with_newline == []


def test_the_real_sheet_is_clean_and_reads_back_blank() -> None:
    text = real_sheet()
    ends_once = text.endswith("\n") and not text.endswith("\n\n")
    trailing = [n for n, line in enumerate(text.split("\n")[:-1], 1) if line != line.rstrip()]
    answer_ids = [int(m.group(1)) for m in re.finditer(r"^answer (\d+):$", text, re.M)]
    assert ends_once and trailing == []
    assert len(answer_ids) == len(set(answer_ids)) == 221
    answers = align.read_sheet(text, real())
    assert sorted(answers) == sorted(answer_ids)
    assert {a.kind for a in answers.values()} == {"blank"}
    assert len(text.encode("utf-8")) < 1024 * 1024  # under the large-file hook


# The rest of A, as Opus measured it on 2026-12-09 ~2:05 PM (annotation IDs only; no test prints a text).
REAL_REST = (
    139, 168, 169, 243, 383, 509, 510, 628, 664, 666, 667, 668, 670, 678, 687, 732, 767, 768, 769,
    771, 773, 776, 779, 780, 781, 782, 830, 977, 992, 999,
)  # fmt: skip
REAL_CONTAINING = (243, 307, 383, 509, 510, 628, 687, 732, 830, 992, 999)


def test_the_real_rest_of_a_is_the_thirty_rows_opus_measured() -> None:
    rows = {r.annotation_id: r for r in real().rows}
    a_rows = [r for r in real().rows if r.rule == "A"]
    sampled = set(align.sample_ids(real()))
    assert align.rest_ids(real()) == REAL_REST
    assert not set(REAL_REST) & sampled
    differing = [r.annotation_id for r in a_rows if align.differs(real(), r)]
    assert len(differing) == 34 and len(sampled & set(differing)) == 4
    assert sorted(set(differing) - sampled) == list(
        REAL_REST
    )  # none is in the rest only by its prefix
    assert [r.annotation_id for r in a_rows if align.shared_prefix_hits(real(), r)] == []
    containing = sorted(
        r.annotation_id
        for r in a_rows
        if any(f.startswith(align.FLAG_CONTAINS) for f in align.row_flags(real(), r))
    )
    assert containing == list(REAL_CONTAINING)
    assert len(set(REAL_CONTAINING) & set(REAL_REST)) == 10 and 307 in sampled
    assert {rows[i].rule for i in REAL_REST} == {"A"}
    summary = align.summarize(real())
    assert dict(summary.rest_flags) == {
        "full text differs": 30,
        "shares": 0,
        "also contains numbered criteria": 10,
    }
    assert summary.sample_contains == 1


def test_on_the_unanswered_real_sheet_nothing_collides_and_kept_is_969() -> None:
    answers = align.read_sheet(real_sheet(), real())
    assert len(answers) == 221
    assert align.collisions(real(), answers) == []
    lines = align.status_lines(answers, real())
    assert lines[-2] == "kept on the answers so far (a blank row at its proposal): 969"
    assert lines[-1] == "collisions: none"
    assert lines[2] == "the rest of A: 30 answer lines; 30 blank, 0 agree, 0 match, 0 exclude"


# --- step 3c: the map and the second exclusion list, on the made-up world ----------------------------------
#
# The made-up world's rows (ROWS above): 1 A@2, 2 A@11, 3 C@3, 4 C@4, 5 D@1, 6 F, 7 B@5, 8 and 9 E on
# criterion 6, 10-14 F, 15 v1. Its sample is SIZE rows (both A rows), so its answer lines are 1 to 14.

ALL_ANSWER_IDS = list(range(1, 15))
ANSWERS_THAT_DIFFER = {
    1: "match 7: moved it",  # an A row answered `match`: rule review, his number
    6: "match 0: by eye",  # an F row found by eye
    8: "match 6: put back",  # an E row answered `match`
    11: "exclude: his own reason",  # an F row answered `exclude` (his reason, not rule F's)
}


def answered(
    world: align.Alignment, different: dict[int, str] | None = None
) -> dict[int, align.Answer]:
    chosen = dict.fromkeys(ALL_ANSWER_IDS, "agree")
    chosen.update(different or {})
    return read(world, fill(render(world), chosen))


def made_up_v1(tmp_path: Path) -> ExclusionList:
    return align.load_v1(write_v1(tmp_path))


def test_the_map_has_a_line_for_each_rule_and_each_answer_form(
    world: align.Alignment, tmp_path: Path
) -> None:
    files = align.build_files(world, answered(world, ANSWERS_THAT_DIFFER), made_up_v1(tmp_path))
    rows = by_id(world)
    assert [
        (r["annotation_id"], r["criterion_number"], r["rule"], r["note"]) for r in files.records
    ] == [
        (1, 7, "review", "moved it"),
        (2, 11, "A", None),
        (3, 3, "C", rows[3].reason),
        (4, 4, "C", rows[4].reason),
        (5, 1, "D", rows[5].reason),
        (6, 0, "review", "by eye"),
        (7, 5, "B", "part of criterion 5"),
        (8, 6, "review", "put back"),
    ]
    assert all(
        (r["patient_id"], r["trial_id"], r["kind"], r["request_id"])
        == ("sigir-1", "NCT00000001", "inclusion", RID_INC)
        for r in files.records
    )


def test_the_maps_bytes_are_canonical_json_one_line_each_with_a_final_newline(
    world: align.Alignment, tmp_path: Path
) -> None:
    from nightingale_coxcomb.instrument.request_body import canonical_bytes

    files = align.build_files(world, answered(world, ANSWERS_THAT_DIFFER), made_up_v1(tmp_path))
    assert files.map_body.endswith(b"\n") and not files.map_body.endswith(b"\n\n")
    lines = files.map_body.split(b"\n")[:-1]
    assert len(lines) == len(files.records) == 8
    # The one serializer testset/build.py uses (sorted keys, no spaces), so the keys sit in sorted order.
    assert lines == [canonical_bytes(record) for record in files.records]
    assert all(list(json.loads(line)) == sorted(applier.MAP_KEYS) for line in lines)
    parsed = applier.parse_map(files.map_body)
    assert [line.annotation_id for line in parsed.lines] == [1, 2, 3, 4, 5, 6, 7, 8]
    assert parsed.sha256 == hashlib.sha256(files.map_body).hexdigest()


def test_the_second_exclusion_list_has_v1s_rows_first_then_every_exclusion_by_annotation_id(
    world: align.Alignment, tmp_path: Path
) -> None:
    files = align.build_files(world, answered(world, ANSWERS_THAT_DIFFER), made_up_v1(tmp_path))
    parsed = parse_exclusions(files.exclusions_body)
    rows = by_id(world)
    assert parsed.version == 2
    assert [(e.annotation_id, e.reason, e.source) for e in parsed.entries] == [
        (15, "made up", "made up"),  # v1's row, as v1 has it
        (
            9,
            f"rule E: numbered criterion 6 of {RID_INC} would carry 2 judgments (8, 9); "
            "one answer cannot be scored as several",
            align.SOURCE_E,
        ),
        (10, f"rule F: {rows[10].reason}", align.SOURCE_F),
        (11, "his own reason", align.SOURCE_REVIEW),
        (12, f"rule F: {rows[12].reason}", align.SOURCE_F),
        (13, f"rule F: {rows[13].reason}", align.SOURCE_F),
        (14, f"rule F: {rows[14].reason}", align.SOURCE_F),
    ]
    assert [item.origin for item in files.entries] == ["v1", "E", "F", "review", "F", "F", "F"]
    assert all(e.patient_id == "sigir-1" and e.trial_id == "NCT00000001" for e in parsed.entries)
    # Every judgment is in the map or the list, once (15 rows: 8 + 7).
    mapped = {r["annotation_id"] for r in files.records}
    listed = {e.annotation_id for e in parsed.entries}
    assert mapped | listed == set(range(1, 16)) and not mapped & listed


def test_the_three_sources_are_the_ones_the_prompt_names() -> None:
    assert (
        align.SOURCE_E
        == "Phase 2 IMPLEMENTATION doc §7.1, rule E (D1); the review sheet, 2026-12-09"
    )
    assert align.SOURCE_F == "Phase 2 IMPLEMENTATION doc §7.1, rule F; the review sheet, 2026-12-09"
    assert align.SOURCE_REVIEW == (
        "the review sheet, 2026-12-09: filled by Claude (Opus 5.5) label-blind, decided by him "
        "(Phase 2 IMPLEMENTATION doc §14a, step 3b)"
    )


def test_an_e_row_answered_agree_is_excluded_and_the_all_agree_world_keeps_its_proposals(
    world: align.Alignment, tmp_path: Path
) -> None:
    files = align.build_files(world, answered(world), made_up_v1(tmp_path))
    assert [r["annotation_id"] for r in files.records] == [1, 2, 3, 4, 5, 7]
    assert [r["rule"] for r in files.records] == ["A", "A", "C", "C", "D", "B"]
    assert {item.entry.annotation_id for item in files.entries if item.origin == "E"} == {8, 9}


def test_883_is_corrected_to_say_null_and_886_is_as_v1_has_it(tmp_path: Path) -> None:
    rows: list[tuple[int, str | None]] = [(1, Q), (883, None), (886, "none")]
    v1 = write_v1(tmp_path, [(883, "sigir-1", "NCT00000001"), (886, "sigir-1", "NCT00000001")])
    alignment = align.align(made_up_inputs(tmp_path, rows), align.load_v1(v1))
    answers = align.read_sheet(align.render_sheet(alignment, 1), alignment, 1)
    files = align.build_files(
        alignment, {i: align.Answer("agree") for i in answers}, align.load_v1(v1)
    )
    first, second = parse_exclusions(files.exclusions_body).entries
    assert (first.annotation_id, second.annotation_id) == (883, 886)
    assert first.reason == (
        "the criterion text is missing (null in the label file): not a rule a model can judge"
    )
    assert second.reason == "made up"
    assert (first.source, second.source) == ("made up", "made up")  # v1's sources, kept


# --- the refusals, before anything is written ---------------------------------------------------------------


def test_a_blank_answer_line_is_refused_naming_the_annotations(
    world: align.Alignment, tmp_path: Path
) -> None:
    blank = read(world, render(world))
    with pytest.raises(
        align.AlignError, match=r"14 answer lines are blank, first annotations 1, 2, 3, 4, 5"
    ):
        align.build_files(world, blank, made_up_v1(tmp_path))
    partly = answered(world)
    partly[7] = align.Answer("blank")
    with pytest.raises(align.AlignError, match=r"1 answer lines are blank, first annotations 7"):
        align.build_files(world, partly, made_up_v1(tmp_path))


def test_a_collision_is_refused_naming_the_call_the_criterion_and_the_annotations(
    world: align.Alignment, tmp_path: Path
) -> None:
    answers = answered(world, {6: "match 2: x"})  # row 1 is on criterion 2 already
    with pytest.raises(align.AlignError, match=rf"{RID_INC} criterion 2: 1, 6"):
        align.build_files(world, answers, made_up_v1(tmp_path))


def test_a_v1_that_is_not_the_alignments_v1_rows_is_refused(
    world: align.Alignment, tmp_path: Path
) -> None:
    other = align.load_v1(write_v1(tmp_path, [(14, "sigir-1", "NCT00000001")]))
    with pytest.raises(
        align.AlignError, match="does not name exactly the rows the alignment holds"
    ):
        align.build_files(world, answered(world), other)


def test_a_row_projected_to_neither_a_match_nor_an_exclusion_is_refused(
    world: align.Alignment, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    answers = answered(world)
    real_projection = align.projected(world, answers)
    monkeypatch.setattr(align, "projected", lambda *_: {**real_projection, 3: ("keep",)})
    with pytest.raises(
        align.AlignError, match="annotation 3: projected to neither match nor exclude"
    ):
        align.build_files(world, answers, made_up_v1(tmp_path))


def test_a_match_or_exclude_answer_without_a_reason_is_refused(
    world: align.Alignment, tmp_path: Path
) -> None:
    for bad in (align.Answer("match", 7, None), align.Answer("match", 7, "")):
        answers = {**answered(world), 1: bad}
        with pytest.raises(
            align.AlignError, match="annotation 1: a `match` answer without a reason"
        ):
            align.build_files(world, answers, made_up_v1(tmp_path))
    for bad in (align.Answer("exclude", None, None), align.Answer("exclude", None, "")):
        answers = {**answered(world), 10: bad}
        with pytest.raises(
            align.AlignError, match="annotation 10: an `exclude` answer without a reason"
        ):
            align.build_files(world, answers, made_up_v1(tmp_path))


# --- the escaper ------------------------------------------------------------------------------------------


def test_the_escaper_escapes_backslash_quote_and_every_control_character() -> None:
    text = 'a "quoted" \\ back\tslash\nline\x00\x01\x1f\x7f\x85 and é, § and 日本'
    quoted = align.toml_string(text, "x")
    assert quoted.startswith('"') and quoted.endswith('"')
    assert '\\"' in quoted and "\\\\" in quoted
    for char in "\t\n\x00\x01\x1f\x7f\x85":
        assert char not in quoted  # every control character is spelled \uXXXX
    assert "\\u0009" in quoted and "\\u000A" in quoted and "\\u0000" in quoted
    assert "\\u007F" in quoted and "\\u0085" in quoted
    assert "é" in quoted and "§" in quoted and "日本" in quoted  # nothing else is escaped
    assert tomllib.loads(f"s = {quoted}")["s"] == text


@pytest.mark.parametrize("text", ["", "\ud800", "ok \udfff ok"])
def test_the_escaper_refuses_what_it_cannot_show(text: str) -> None:
    with pytest.raises(align.AlignError):
        align.toml_string(text, "annotation 1")


def test_a_reason_with_every_hard_character_round_trips_through_the_exclusion_reader(
    world: align.Alignment, tmp_path: Path
) -> None:
    hard = 'quote " backslash \\ tab \t control \x01 é'
    files = align.build_files(
        world, answered(world, {11: f"exclude: {hard}"}), made_up_v1(tmp_path)
    )
    entry = next(
        e for e in parse_exclusions(files.exclusions_body).entries if e.annotation_id == 11
    )
    assert entry.reason == hard


def test_a_reason_the_escaper_cannot_show_is_refused_before_anything_is_written(
    world: align.Alignment, tmp_path: Path
) -> None:
    answers = {**answered(world), 11: align.Answer("exclude", None, "lone \ud800 surrogate")}
    with pytest.raises(align.AlignError, match="annotation 11, reason: a lone surrogate"):
        align.build_files(world, answers, made_up_v1(tmp_path))


def test_the_round_trip_check_refuses_bytes_that_do_not_read_back_to_what_was_intended(
    world: align.Alignment, tmp_path: Path
) -> None:
    files = align.build_files(world, answered(world, ANSWERS_THAT_DIFFER), made_up_v1(tmp_path))
    align.check_round_trips(files.records, files.entries, files.map_body, files.exclusions_body)
    changed_entries = (
        align.V2Entry(
            Exclusion(15, "sigir-1", "NCT00000001", "a different reason", "made up"), "v1"
        ),
        *files.entries[1:],
    )
    with pytest.raises(align.AlignError, match="entries intended"):
        align.check_round_trips(
            files.records, changed_entries, files.map_body, files.exclusions_body
        )
    with pytest.raises(align.AlignError, match="lines intended"):
        align.check_round_trips(
            files.records[:-1], files.entries, files.map_body, files.exclusions_body
        )
    with pytest.raises(align.AlignError, match="does not read back"):
        align.check_round_trips(files.records, files.entries, files.map_body, b"version = 2\n")
    with pytest.raises(align.AlignError, match="does not read back"):
        align.check_round_trips(files.records, files.entries, b"not json\n", files.exclusions_body)
    assert isinstance(ExclusionError("x"), Exception)  # the reader's own error is what is caught


# --- writing once and checking -----------------------------------------------------------------------------


def test_the_files_are_written_once_and_a_second_write_changes_nothing(
    world: align.Alignment, tmp_path: Path
) -> None:
    files = align.build_files(world, answered(world), made_up_v1(tmp_path))
    out_map, out_v2 = tmp_path / "out" / "map.jsonl", tmp_path / "out" / "v2.toml"
    align.write_map_files(files, out_map, out_v2)
    assert out_map.read_bytes() == files.map_body and out_v2.read_bytes() == files.exclusions_body
    with pytest.raises(align.MapExists):
        align.write_map_files(files, out_map, out_v2)
    # Either one alone is enough to refuse, and nothing is written.
    out_map.unlink()
    with pytest.raises(align.MapExists, match=r"v2\.toml"):
        align.write_map_files(files, out_map, out_v2)
    assert not out_map.exists()
    out_v2.unlink()
    out_map.write_bytes(b"his")
    with pytest.raises(align.MapExists, match=r"map\.jsonl"):
        align.write_map_files(files, out_map, out_v2)
    assert out_map.read_bytes() == b"his" and not out_v2.exists()


def test_check_map_files_names_the_file_and_the_first_differing_line_never_the_line(
    world: align.Alignment, tmp_path: Path
) -> None:
    files = align.build_files(world, answered(world), made_up_v1(tmp_path))
    out_map, out_v2 = tmp_path / "map.jsonl", tmp_path / "v2.toml"
    align.write_map_files(files, out_map, out_v2)
    align.check_map_files(files, out_map, out_v2)
    body = bytearray(out_map.read_bytes())
    third = body.index(b"\n", body.index(b"\n") + 1) + 6  # inside line 3
    body[third] ^= 0x01
    out_map.write_bytes(bytes(body))
    with pytest.raises(align.MapDiffers, match=r"map\.jsonl: differs .* first at line 3$"):
        align.check_map_files(files, out_map, out_v2)
    out_map.write_bytes(files.map_body)
    text = bytearray(out_v2.read_bytes())
    spot = len(text) - 10
    text[spot] ^= 0x01
    out_v2.write_bytes(bytes(text))
    line = bytes(text[:spot]).count(b"\n") + 1
    with pytest.raises(align.MapDiffers, match=rf"v2\.toml: differs .* first at line {line}$"):
        align.check_map_files(files, out_map, out_v2)
    out_v2.unlink()
    with pytest.raises(align.MapMissing, match="cannot be read"):
        align.check_map_files(files, out_map, out_v2)


def test_a_missing_file_is_reported_before_a_difference(
    world: align.Alignment, tmp_path: Path
) -> None:
    files = align.build_files(world, answered(world), made_up_v1(tmp_path))
    out_map, out_v2 = tmp_path / "map.jsonl", tmp_path / "v2.toml"
    out_map.write_bytes(b"something else\n")
    with pytest.raises(align.MapMissing):
        align.check_map_files(files, out_map, out_v2)


def test_the_summary_counts_by_rule_by_kind_calls_and_source(
    world: align.Alignment, tmp_path: Path
) -> None:
    files = align.build_files(world, answered(world, ANSWERS_THAT_DIFFER), made_up_v1(tmp_path))
    assert align.map_summary_lines(files, world) == [
        "8 map lines, by rule: A 1, B 1, C 2, D 1, review 3",
        "by kind: inclusion 8, exclusion 0; on 1 of 2 calls",
        "7 exclusion entries, by source: v1 1, E 1, F 4, review 1",
    ]


# --- the commands, end to end ----------------------------------------------------------------------------


def answered_command_world(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> tuple[list[str], Path, Path, Path]:
    """The command world with every answer line filled in `agree`, and the two output paths."""
    monkeypatch.chdir(inputs.ROOT)
    flags, sheet = command_world(tmp_path)
    out_map, out_v2 = (
        tmp_path / "out" / "alignment-v1.jsonl",
        tmp_path / "out" / "exclusions-v2.toml",
    )
    flags += ["--map", str(out_map), "--exclusions-v2", str(out_v2)]
    assert main(["align-sheet", *flags]) == 0
    text = sheet.read_text(encoding="utf-8")
    ids = [int(i) for i in re.findall(r"^answer (\d+):$", text, re.M)]
    sheet.write_text(fill(text, dict.fromkeys(ids, "agree")), encoding="utf-8")
    return flags, sheet, out_map, out_v2


def test_align_map_refuses_a_blank_sheet_and_writes_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(inputs.ROOT)
    flags, _ = command_world(tmp_path)
    out_map, out_v2 = tmp_path / "out" / "map.jsonl", tmp_path / "out" / "v2.toml"
    flags += ["--map", str(out_map), "--exclusions-v2", str(out_v2)]
    assert main(["align-map", *flags]) == 2  # no sheet yet: could not run
    assert main(["align-sheet", *flags]) == 0
    capsys.readouterr()
    assert main(["align-map", *flags]) == 1  # a sheet nobody has answered
    err = capsys.readouterr().err
    assert "align-map FAILED" in err and "101 answer lines are blank" in err
    assert not out_map.exists() and not out_v2.exists()


def test_align_map_writes_once_prints_counts_only_and_refuses_before_reading_any_input(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    flags, _, out_map, out_v2 = answered_command_world(tmp_path, monkeypatch)
    capsys.readouterr()
    assert main(["align-map", *flags]) == 0
    seen = capsys.readouterr()
    assert "align-map: 105 map lines, by rule: A 105, B 0, C 0, D 0, review 0" in seen.out
    assert "by kind: inclusion 105, exclusion 0; on 1 of 2 calls" in seen.out
    assert "2 exclusion entries, by source: v1 1, E 0, F 1, review 0" in seen.out
    for path in (out_map, out_v2):
        body = path.read_bytes()
        assert f"{path}: {len(body):,} bytes, sha256 {hashlib.sha256(body).hexdigest()}" in seen.out
    for stream in (seen.out, seen.err):
        assert (
            "ZEBRA" not in stream and "item number" not in stream and "made-up trial" not in stream
        )

    # Write-once: a second run refuses, and the refusal is made before any input is read (a manifest that
    # is not there would be a different message).
    before = (out_map.read_bytes(), out_v2.read_bytes())
    broken = list(flags)
    broken[broken.index("--manifest") + 1] = str(tmp_path / "no-manifest.toml")
    assert main(["align-map", *broken]) == 2
    assert "write-once" in capsys.readouterr().err
    out_v2.unlink()  # either file alone is enough
    assert main(["align-map", *broken]) == 2
    assert "write-once" in capsys.readouterr().err and not out_v2.exists()
    out_v2.write_bytes(before[1])
    out_map.unlink()
    assert main(["align-map", *broken]) == 2
    assert not out_map.exists() and out_v2.read_bytes() == before[1]


def test_align_check_passes_then_fails_on_a_one_byte_change_to_either_file_and_says_two_when_missing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    flags, _, out_map, out_v2 = answered_command_world(tmp_path, monkeypatch)
    assert main(["align-check", *flags]) == 2  # nothing written yet: missing
    assert main(["align-map", *flags]) == 0
    capsys.readouterr()
    assert main(["align-check", *flags]) == 0
    seen = capsys.readouterr()
    assert "align-check: 105 map lines" in seen.out and "equal the rebuild from" in seen.out
    for path in (out_map, out_v2):
        original = path.read_bytes()
        changed = bytearray(original)
        spot = len(changed) // 2
        changed[spot] ^= 0x01
        path.write_bytes(bytes(changed))
        assert main(["align-check", *flags]) == 1
        err = capsys.readouterr().err
        line = bytes(changed[:spot]).count(b"\n") + 1
        assert f"{path}: differs" in err and f"first at line {line}" in err
        assert "ZEBRA" not in err and "item number" not in err
        path.write_bytes(original)
        assert main(["align-check", *flags]) == 0
        capsys.readouterr()
    out_v2.unlink()
    assert main(["align-check", *flags]) == 2
    assert "cannot be read" in capsys.readouterr().err


# --- the real files: the counts Opus measured on the answered sheet ---------------------------------------


@functools.cache
def real_files() -> align.MapFiles:
    """Both files as the committed sheet and the rules make them (the sheet is committed with the map)."""
    answers = align.read_sheet_file(real(), SHEET)
    return align.build_files(real(), answers, align.load_v1(V1))


def test_the_real_map_has_959_lines_by_rule_and_kind_on_201_calls() -> None:
    records = real_files().records
    assert len(records) == 959
    assert count_by(records, lambda r: r["rule"]) == {
        "A": 910,
        "B": 35,
        "C": 8,
        "D": 3,
        "review": 3,
    }
    assert count_by(records, lambda r: r["kind"]) == {"exclusion": 632, "inclusion": 327}
    assert len({r["request_id"] for r in records}) == 201
    ids = [r["annotation_id"] for r in records]
    assert ids == sorted(ids) and len(ids) == len(set(ids))
    assert [r["annotation_id"] for r in records if r["rule"] == "review"] == [299, 744, 873]
    # Every note is null exactly where the rule is A.
    assert all((r["note"] is None) == (r["rule"] == "A") for r in records)
    keys = [(r["request_id"], r["criterion_number"]) for r in records]
    assert len(keys) == len(set(keys))


def test_the_real_second_exclusion_list_has_56_entries_by_source() -> None:
    entries = real_files().entries
    assert len(entries) == 56
    assert count_by(entries, lambda e: e.origin) == {"E": 32, "F": 9, "review": 13, "v1": 2}
    ids = [e.entry.annotation_id for e in entries]
    assert ids[:2] == [883, 886] and ids[2:] == sorted(ids[2:]) and len(ids) == len(set(ids))
    review = [e.entry.annotation_id for e in entries if e.origin == "review"]
    assert review == [99, 243, 307, 383, 509, 510, 628, 678, 687, 732, 830, 992, 999]
    matched = {299, 744, 873}  # F rows he matched by eye: not in the list
    assert not matched & set(ids)
    assert all(e.entry.source == align.SOURCE_REVIEW for e in entries if e.origin == "review")
    assert all(e.entry.source == align.SOURCE_E for e in entries if e.origin == "E")
    assert all(e.entry.source == align.SOURCE_F for e in entries if e.origin == "F")


def test_the_real_second_list_keeps_v1s_rows_with_883s_reason_corrected() -> None:
    first = align.load_v1(V1)
    mine = parse_exclusions(real_files().exclusions_body)
    assert mine.version == 2
    assert [e.annotation_id for e in first.entries] == [883, 886]
    changed, unchanged = mine.entries[0], mine.entries[1]
    assert changed.reason == (
        "the criterion text is missing (null in the label file): not a rule a model can judge"
    )
    assert changed.reason != first.entries[0].reason
    assert replace_reason(first.entries[0], changed.reason) == changed
    assert unchanged == first.entries[1]


def replace_reason(entry: Exclusion, reason: str) -> Exclusion:
    return Exclusion(entry.annotation_id, entry.patient_id, entry.trial_id, reason, entry.source)


def test_the_committed_map_and_second_list_equal_what_align_check_builds() -> None:
    """The same comparison ``make align-check`` makes, in the test run too, by IDs of the files' own sizes."""
    files = real_files()
    assert MAP.read_bytes() == files.map_body
    assert V2.read_bytes() == files.exclusions_body
    assert applier.load_map(MAP).sha256 == hashlib.sha256(files.map_body).hexdigest()
    assert len(MAP.read_bytes()) < 1024 * 1024 and len(V2.read_bytes()) < 1024 * 1024


def test_the_real_sheet_is_the_answered_one_and_nothing_in_it_is_blank() -> None:
    answers = align.read_sheet_file(real(), SHEET)
    assert len(answers) == 221
    assert {a.kind for a in answers.values()} == {"agree", "match", "exclude"}
    assert count_by(answers.values(), lambda a: a.kind) == {"agree": 205, "exclude": 13, "match": 3}
    assert align.collisions(real(), answers) == []
    assert align.status_lines(answers, real())[-2].endswith(": 959")
