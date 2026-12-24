"""The review sheets, the records, the report and the commands, over an invented build."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from nightingale_coxcomb.demo import (
    check,
    cli,
    reads,
    records,
    report,
    review,
    runfiles,
    splitter_score,
)
from nightingale_coxcomb.demo.inputs import load_inputs
from tests.demo.builders import ROOT
from tests.demo.run_fixtures import (
    DEV_TRIALS,
    SHOWN_TRIALS,
    Rig,
    a_rig,
    honest_answers,
    message,
)
from tests.demo.test_demo_run import _build_toml
from tests.fake_backends import errored, succeeded

NCT, OTHER = SHOWN_TRIALS


@pytest.fixture
def built(tmp_path: Path) -> Rig:
    """A collected rehearsal and build."""
    rig = a_rig(tmp_path)
    rig.round("reh", kind="rehearsal")
    rig.round("reh", "explanation")
    _build_toml(rig, "build-1", "reh")
    rig.round("build-1", kind="build")
    rig.round("build-1", "explanation")
    return rig


def evaluation(rig: Rig, run_id: str = "build-1") -> runfiles.Evaluation:
    return runfiles.evaluate(rig.demo_dir, run_id, rig.found)


def folder(rig: Rig) -> Path:
    return review.folder(rig.demo_dir, "build-1")


def model_read(reader: str, not_read: str = "[]") -> str:
    return (
        f'[[model_read]]\nreader = "{reader}"\ndate = "2026-12-23"\n'
        f'evidence = "made up"\nnot_read = {not_read}\n'
    )


def finding(
    position: int, fault: str = "explanation", outcome: str = "withhold", **changes: Any
) -> str:
    nct, by = changes.get("nct", NCT), changes.get("by", '["opus"]')
    return (
        f'[[finding]]\nnct_id = "{nct}"\nposition = {position}\nfault = "{fault}"\n'
        f'found_by = {by}\noutcome = "{outcome}"\nwhy = "Is this {{one}} right?"\n'
    )


BOTH = model_read("opus") + model_read("sol")


def write_reads(rig: Rig, body: str = BOTH) -> None:
    text = "schema_version = 1\n"
    text += "" if "[[model_read]]" in body else "model_read = []\n"
    text += "" if "[[finding]]" in body else "finding = []\n"
    folder(rig).mkdir(parents=True, exist_ok=True)
    (folder(rig) / reads.FILE).write_text(text + body)


def reading(rig: Rig) -> review.Reading:
    return review.load(rig.demo_dir, evaluation(rig))


def filled(text: str, answer: str = "yes", by: str = "sjtroxel", date: str = "2026-12-28") -> str:
    text = text.replace(review.FINE, review.FINE + answer)
    return text.replace("Read by: \n", f"Read by: {by}\n").replace("Date: \n", f"Date: {date}\n")


def read_all(rig: Rig, body: str = BOTH, answer: str = "yes") -> Path:
    """Both model reads in and every sheet written and answered; the random sheet's path."""
    write_reads(rig, body)
    for path in review.write_sheets(rig.demo_dir, evaluation(rig)):
        path.write_text(filled(path.read_text(), answer))
    return folder(rig) / review.RANDOM


def built_records(rig: Rig) -> dict[str, Any]:
    built = records.build_records(evaluation(rig), reading(rig))
    return {n: json.loads(b) for n, b in built.items()}


def lines_of(rig: Rig, nct: str = NCT) -> dict[int, dict[str, Any]]:
    return {x["position"]: x for x in built_records(rig)[nct]["lines"]}


# --- reads.toml ----------------------------------------------------------------------------------


def test_no_file_means_nothing_has_been_read(built: Rig) -> None:
    found = reading(built)
    assert found.models == reads.Reads() and not found.finished and not found.signed


def test_a_model_read_and_its_findings_are_read_back(built: Rig) -> None:
    write_reads(built, model_read("opus", f'[["{NCT}", 4]]') + finding(3))
    models = reading(built).models
    assert not models.both
    assert models.read_by((NCT, 3)) == ("Claude Opus 5.6",) and models.read_by((NCT, 4)) == ()
    assert models.with_outcome(reads.WITHHOLD) == ((NCT, 3),)


@pytest.mark.parametrize(
    ("body", "words"),
    [
        (model_read("sjtroxel"), "must be one of"),  # a person's read has no place here
        (model_read("opus") * 2, "listed twice"),
        (model_read("opus").replace("12-23", "13-40"), "not a date"),
        (model_read("opus").replace('"made up"', '" "'), "must be text"),
        (model_read("opus") + "extra = 1\n", "unknown"),
        (model_read("opus", f'[["{NCT}", 6]]'), "no explanation to read"),  # a note has none
        (model_read("opus", '["x"]'), "pairs"),
        (model_read("opus") + finding(3) * 2, "listed twice"),
        (model_read("opus") + finding(7), "no explanation to read"),
        (model_read("opus") + finding(3, fault="tone"), "must be one of"),
        (model_read("opus") + finding(3, outcome="rewrite"), "must be one of"),
        (model_read("opus") + finding(3, by='["sol"]'), "found_by"),  # sol has not read
        (model_read("opus") + finding(3, by="[]"), "found_by"),
        ("]", "not valid TOML"),
    ],
)
def test_a_wrong_reads_file_is_refused(built: Rig, body: str, words: str) -> None:
    write_reads(built, body)
    with pytest.raises(reads.ReadsError, match=words):
        reading(built)


def test_the_draw_is_five_a_story_and_skips_what_the_models_took_out(built: Rig) -> None:
    found = evaluation(built)
    assert len(reads.cards(found)) == 12
    first = reads.draw(found, reads.Reads())
    assert len(first) == 5 and first == reads.draw(found, reads.Reads())
    nct, position = first[0]
    write_reads(built, BOTH + finding(position, nct=nct))
    second = reads.draw(found, reading(built).models)
    assert len(second) == 5 and first[0] not in second and set(first[1:]) < set(second)


# --- the sheets ------------------------------------------------------------------------------


def test_no_sheet_until_both_models_have_read(built: Rig) -> None:
    write_reads(built, model_read("opus"))
    with pytest.raises(review.SheetError, match="both model reads"):
        review.write_sheets(built.demo_dir, evaluation(built))


def test_the_random_sheet_holds_the_drawn_cards_under_one_copy_of_the_story(built: Rig) -> None:
    write_reads(built)
    assert review.write_sheets(built.demo_dir, evaluation(built)) == [folder(built) / review.RANDOM]
    text = (folder(built) / review.RANDOM).read_text()
    drawn = reads.draw(evaluation(built), reading(built).models)
    heads = [x for x in text.splitlines() if x.startswith("### ")]
    assert heads == [f"### {n} position {p}" for n, p in drawn]
    assert text.count("0. Sam is nine.") == 1 and text.count(review.FINE) == 5
    assert text.endswith("Read by: \nDate: \n") and "UNCHECKED-REASON" not in text


def test_disputed_cards_get_their_own_sheet_and_say_why(built: Rig) -> None:
    write_reads(built, BOTH + finding(3, outcome="person"))
    review.write_sheets(built.demo_dir, evaluation(built))
    disputed = folder(built) / review.DISPUTED
    text = disputed.read_text()
    assert f"### {NCT} position 3" in text and "Is this {one} right?" in text
    assert f"### {NCT} position 3" not in (folder(built) / review.RANDOM).read_text()
    write_reads(built)  # settled another way: the blank sheet goes, a filled one would not
    review.write_sheets(built.demo_dir, evaluation(built))
    assert not disputed.exists()
    disputed.write_text(filled(text))
    with pytest.raises(review.SheetError, match="sends no card"):
        reading(built)
    with pytest.raises(review.SheetError, match="not replaced"):
        review.write_sheets(built.demo_dir, evaluation(built))


def test_a_card_removed_or_edited_is_refused_by_name(built: Rig) -> None:
    path = read_all(built)
    original = path.read_text()
    nct, position = reads.draw(evaluation(built), reading(built).models)[1]
    start = original.index(f"### {nct} position {position}\n")
    end = original.index("### NCT", start + 1)
    for text in (
        original[:start] + original[end:],
        original[:start] + original[start:].replace("What it means:", "It means:", 1),
    ):
        path.write_text(text)
        with pytest.raises(review.SheetError, match=f"{nct} position {position}"):
            reading(built)
    path.write_text(original + "extra\n")
    with pytest.raises(review.SheetError, match="missing or was changed"):
        reading(built)


@pytest.mark.parametrize(
    ("answer", "fine"),
    [
        ("yes", True),
        ("Yes.", True),
        ("fine", True),
        ("no", False),
        ("not sure", False),
        ("not fine", False),
        ("yes?", False),
    ],
)
def test_only_a_yes_is_a_yes(built: Rig, answer: str, fine: bool) -> None:
    read_all(built, answer=answer)
    state = reading(built).random
    assert state is not None and set(state.answers.values()) == {fine}


def test_signed_needs_a_name_a_real_date_and_every_answer(built: Rig) -> None:
    path = read_all(built)
    good = path.read_text()
    for text in (
        good.replace("Read by: sjtroxel", "Read by: "),
        good.replace("Date: 2026-12-28", "Date: "),
        good.replace(review.FINE + "yes", review.FINE, 1),
    ):
        path.write_text(text)
        assert not reading(built).signed and not reading(built).finished
        assert not any(x["shown"] or x["read_by"]["person"] for x in lines_of(built).values())
    for date in ("12/28", "2026-13-40", "today"):
        path.write_text(good.replace("2026-12-28", date))
        with pytest.raises(review.SheetError, match="Date"):
            reading(built)


@pytest.mark.parametrize("name", ["Claude Opus 5.6", "GPT-6.2 Sol", "an AI", "the model"])
def test_a_model_cannot_sign_as_a_person(built: Rig, name: str) -> None:
    path = read_all(built)
    path.write_text(path.read_text().replace("Read by: sjtroxel", f"Read by: {name}"))
    with pytest.raises(review.SheetError, match="not a person"):
        reading(built)


def test_what_an_editor_does_to_line_ends_is_not_an_edit(built: Rig) -> None:
    path = read_all(built)
    text = path.read_text()
    trimmed = "\n".join(line.rstrip() for line in text.split("\n"))
    for saved in (text.rstrip("\n"), text + "\n", trimmed, text.replace("\n", "\r\n")):
        path.write_bytes(saved.encode())
        assert reading(built).finished


def test_a_filled_sheet_is_not_overwritten_and_a_later_finding_cannot_change_its_cards(
    built: Rig,
) -> None:
    path = read_all(built)
    before = path.read_text()
    nct, position = reads.draw(evaluation(built), reading(built).models)[0]
    write_reads(built, BOTH + finding(position, nct=nct))
    with pytest.raises(review.SheetError, match="missing or was changed"):
        reading(built)
    with pytest.raises(review.SheetError, match="not replaced"):
        review.write_sheets(built.demo_dir, evaluation(built))
    assert path.read_text() == before


def test_a_stray_file_beside_the_reads_is_refused(built: Rig) -> None:
    write_reads(built)
    (folder(built) / "notes.md").write_text("x")
    with pytest.raises(review.SheetError, match="not a file of the reads"):
        reading(built)


# --- the records ------------------------------------------------------------------------------


def test_every_rule_and_lead_in_is_in_its_record_once(built: Rig) -> None:
    for record in built_records(built).values():
        assert [x["position"] for x in record["lines"]] == [2, 3, 4, 5, 6, 8, 9]
        assert record["schema_version"] == 1 and record["run_id"] == "build-1"


def test_nothing_is_shown_until_every_read_is_finished(built: Rig) -> None:
    def reasons() -> set[str]:
        found = lines_of(built).values()
        assert not any(x["shown"] or x["label_shown"] for x in found)
        return {x["not_shown_because"] for x in found}

    waiting = {records.BY_UNREAD, records.BY_ROLE}
    assert reasons() == waiting
    write_reads(built, model_read("opus"))
    assert reasons() == waiting
    write_reads(built)
    review.write_sheets(built.demo_dir, evaluation(built))
    assert reasons() == waiting
    read_all(built, BOTH + finding(3, outcome="person", nct=OTHER))
    after = lines_of(built)
    assert after[6]["not_shown_because"] == records.BY_ROLE
    assert all(x["shown"] and x["label_shown"] for p, x in after.items() if p != 6)
    (folder(built) / review.DISPUTED).unlink()  # one card still waits for a person
    assert reasons() == waiting


def test_a_card_a_model_did_not_read_is_not_shown(built: Rig) -> None:
    read_all(built, model_read("opus") + model_read("sol", f'[["{NCT}", 4]]'))
    after = lines_of(built)
    assert after[4]["not_shown_because"] == records.BY_UNREAD and after[3]["shown"]
    assert after[4]["read_by"]["models"] == ["Claude Opus 5.6"]


def test_a_wrong_label_takes_both_away_and_a_wrong_explanation_only_itself(built: Rig) -> None:
    read_all(built, BOTH + finding(3, fault="label") + finding(4))
    after = lines_of(built)
    assert after[3]["not_shown_because"] == records.BY_LABEL
    assert not after[3]["shown"] and not after[3]["label_shown"]
    assert after[4]["not_shown_because"] == records.BY_READER
    assert not after[4]["shown"] and after[4]["label_shown"]


def test_the_label_of_a_withheld_explanation_waits_for_the_reads_too(built: Rig) -> None:
    path = read_all(built, BOTH + finding(4))
    good = path.read_text()
    path.write_text(good.replace("Date: 2026-12-28", "Date: "))
    assert not lines_of(built)[4]["label_shown"]  # not finished
    path.write_text(good.replace(review.FINE + "yes", review.FINE + "no"))
    assert not lines_of(built)[4]["label_shown"]  # held
    path.write_text(good)
    assert lines_of(built)[4]["label_shown"]


def test_his_no_hides_the_card_and_a_second_no_hides_everything(built: Rig) -> None:
    path = read_all(built)
    first, second = reads.draw(evaluation(built), reading(built).models)[:2]
    parts = path.read_text().split(review.FINE + "yes")
    one = parts[0] + review.FINE + "no" + (review.FINE + "yes").join(parts[1:])
    path.write_text(one)
    card = lines_of(built, first[0])[first[1]]
    assert card["not_shown_because"] == records.BY_PERSON and not card["label_shown"]
    assert lines_of(built, second[0])[second[1]]["shown"] and not reading(built).held
    path.write_text(one.replace(review.FINE + "yes", review.FINE + "not sure", 1))
    assert reading(built).held
    everything = [x for r in built_records(built).values() for x in r["lines"]]
    assert not any(x["shown"] or x["label_shown"] for x in everything)
    assert records.BY_HOLD in {x["not_shown_because"] for x in everything}


def test_a_record_never_counts_a_models_read_as_a_persons(built: Rig) -> None:
    read_all(built)
    drawn = set(reads.draw(evaluation(built), reading(built).models))
    names = list(reads.MODELS.values())
    people = 0
    for nct, record in built_records(built).items():
        assert [x["name"] for x in record["reads"]["models"]] == names
        assert all(x["explanations"] == 6 for x in record["reads"]["models"])
        people += sum(x["explanations"] for x in record["reads"]["person"])
        assert {x["by"] for x in record["reads"]["person"]} <= {"sjtroxel"}
        for x in record["lines"]:
            assert x["read_by"]["person"] == ((nct, x["position"]) in drawn)
            assert x["read_by"]["models"] == ([] if x["position"] == 6 else names)
    assert people == len(drawn) == 5


def test_the_models_option_flag_is_not_in_a_record(built: Rig) -> None:
    assert all("option" not in (x["judgment"] or {}) for x in lines_of(built).values())
    assert lines_of(built)[9]["judgment"]["decided_by"] == "roles"


def test_no_label_but_not_said_stands_without_a_cited_sentence(built: Rig) -> None:
    for record in built_records(built).values():
        for x in record["lines"]:
            judged = x["judgment"]
            if judged and judged["label"] and not judged["sentences"]:
                assert judged["label"] == "The story doesn't say. Ask the care team."


def test_the_records_command_writes_them_and_counts_them(
    built: Rig, capsys: pytest.CaptureFixture[str]
) -> None:
    read_all(built, BOTH + finding(3))
    assert cli.main(["records"], demo_dir=built.demo_dir, runner=built.runner) == 0
    assert sorted(p.name for p in records.folder(built.demo_dir).iterdir()) == [
        f"{n}.json" for n in SHOWN_TRIALS
    ]
    out = capsys.readouterr().out
    assert "    11  shown" in out and f"     1  {records.BY_READER}" in out


# --- failures, the report and the commands ------------------------------------------------------


def test_a_failed_line_and_a_failed_explanation_are_recorded_not_shown(tmp_path: Path) -> None:
    rig = a_rig(tmp_path)
    rig.round("reh", kind="rehearsal")
    rig.round("reh", "explanation")
    _build_toml(rig, "build-1", "reh")
    bad_id = f"j-{NCT}-exc-1"
    bad = succeeded(bad_id, message("{}", "claude-sonnet-5-5"))
    rig.submit("build-1", kind="build")
    rig.collect("build-1", honest_answers(rig.found, {bad_id: bad}))
    rig.submit("build-1", "explanation")
    gone = f"e-{NCT}-3"
    worded = succeeded(gone, message("{}", "claude-sonnet-5-5"))
    rig.collect("build-1", honest_answers(rig.found, {gone: worded}))
    by_position = {x["position"]: x for x in built_records(rig)[NCT]["lines"]}
    assert by_position[8]["not_shown_because"] == records.BY_JUDGMENT
    assert by_position[8]["judgment"]["label"] is None
    assert by_position[3]["not_shown_because"] == records.BY_EXPLANATION
    cards = reads.cards(evaluation(rig))
    assert (NCT, 8) not in cards and (NCT, 3) not in cards and (NCT, 4) in cards
    read_all(rig)
    after = lines_of(rig)
    assert after[3]["read_by"] == {"models": [], "person": False} and not after[3]["label_shown"]


def test_a_run_with_requests_given_up_on_is_complete_and_records_the_no_reply(
    tmp_path: Path,
) -> None:
    rig = a_rig(tmp_path)
    first = f"j-{DEV_TRIALS[0]}-inc-1"
    for _ in range(4):
        rig.submit("dev-1")
        rig.collect("dev-1", honest_answers(rig.found, {first: errored(first, "overloaded_error")}))
    assert evaluation(rig, "dev-1").judgments_final


def test_the_report_leads_with_silent_lines_and_says_the_key_is_not_accuracy(
    tmp_path: Path,
) -> None:
    rig = a_rig(tmp_path)
    key = rig.demo_dir / "development"
    key.mkdir(parents=True)
    (key / "silence-key.json").write_text(
        json.dumps({"trials": {n: {"speaks": [{"position": 3}]} for n in DEV_TRIALS}})
    )
    rig.submit("dev-1", limit=1)
    rig.collect("dev-1")
    path = report.write_report(rig.demo_dir, evaluation(rig, "dev-1"))
    text = path.read_text()
    assert "not an accuracy figure" in text and "UNCHECKED-REASON" in text
    silent = text.split("## Counts by label")[0]
    assert f"{DEV_TRIALS[0]} position 2 " in silent and "position 3 " not in silent
    assert "Judgment requests with no final outcome" in text and "-exc-1" in text


def test_the_report_lists_explanations_with_grades(tmp_path: Path) -> None:
    rig = a_rig(tmp_path)
    (rig.demo_dir / "development").mkdir(parents=True)
    (rig.demo_dir / "development" / "silence-key.json").write_text('{"trials": {}}')
    rig.round("dev-1")
    rig.round("dev-1", "explanation")
    text = report.write_report(rig.demo_dir, evaluation(rig, "dev-1")).read_text()
    assert "## Explanations (prompt v1)" in text and "(grade " in text


def test_a_build_gets_no_report_and_an_incomplete_run_no_sheets(tmp_path: Path) -> None:
    rig = a_rig(tmp_path)
    rig.submit("dev-1", limit=1)
    rig.collect("dev-1")
    with pytest.raises(review.SheetError, match="final outcome"):
        review.write_sheets(rig.demo_dir, evaluation(rig, "dev-1"))
    with pytest.raises(records.RecordError, match="final outcome"):
        records.build_records(evaluation(rig, "dev-1"), review.Reading())


def test_a_refusal_is_one_line_on_stderr_and_exit_1(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    rig = a_rig(tmp_path)
    args = ["run-submit", "--run", "dev-1", "--stage", "judgment", "--kind", "development"]
    assert cli.main(args, demo_dir=rig.demo_dir, runner=rig.runner) == 1
    captured = capsys.readouterr()
    assert captured.err.count("\n") == 1 and captured.err.startswith("demo run-submit REFUSED:")
    assert cli.main([*args, "--judgment-prompt", "v1", "--dry-run"], runner=rig.runner) == 0
    assert cli.main(["run-collect", "--run", "nothing-here"], runner=rig.runner) == 1


# --- what demo-check says about runs and records ---------------------------------------------------


def test_demo_check_rebuilds_the_records_and_fails_on_any_difference(
    built: Rig, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(check, "load_inputs", lambda _demo, _splitter: built.found)
    splitter_file = built.demo_dir / "unused"

    def records_lines() -> list[check.Line]:
        return check._records(built.demo_dir, splitter_file)

    assert [x.text for x in records_lines()][1] == "records: not written yet"
    path = read_all(built)
    good = path.read_text()
    path.write_text(good.replace("What it means:", "It means:", 1))
    assert [x.ok for x in records_lines()] == [False]  # a sheet is checked before any record exists
    path.write_text(good.replace(review.FINE + "yes", review.FINE, 1))
    assert cli.main(["records"], demo_dir=built.demo_dir, runner=built.runner) == 0
    assert all(x.ok for x in records_lines())
    assert (
        "by Claude Opus 5.6, GPT-6.2 Sol; sheets signed by a person: 0" in records_lines()[0].text
    )
    record = records.folder(built.demo_dir) / f"{NCT}.json"
    body = record.read_bytes()
    record.write_bytes(body.replace(b'"shown": false', b'"shown": true', 1))
    assert not all(x.ok for x in records_lines())
    record.write_bytes(body)
    path.write_text(good)  # signed after the records were built
    assert not all(x.ok for x in records_lines())
    path.write_text("not a sheet")
    assert [x.ok for x in records_lines()] == [False]


def test_demo_check_says_not_written_yet_and_checks_each_run(tmp_path: Path) -> None:
    rig = a_rig(tmp_path)
    assert [x.text for x in check._runs(rig.demo_dir)] == ["runs: not written yet"]
    assert "not written yet" in check._roles(rig.demo_dir, tmp_path)[0].text
    assert "no build.toml" in check._records(rig.demo_dir, tmp_path)[0].text
    rig.round("dev-1")
    assert [x.ok for x in check._runs(rig.demo_dir)] == [True]
    reply_file = rig.folder("dev-1") / "judgment-1.replies.jsonl"
    reply_file.chmod(0o644)
    reply_file.write_text(reply_file.read_text().split("\n", 1)[1])
    assert [x.ok for x in check._runs(rig.demo_dir)] == [False]


def test_nothing_of_the_models_reason_reaches_an_explanation_request(built: Rig) -> None:
    sent = (built.folder("build-1") / "explanation-1.requests.json").read_text()
    assert "UNCHECKED-REASON" not in sent


# --- the committed trials, roles and stories, read in place --------------------------------------


def test_every_rule_and_lead_in_of_every_shown_split_file_is_in_its_record_once(
    tmp_path: Path,
) -> None:
    """The whole pipeline over the real inputs, with invented prompts and replies and a fake client."""
    demo = ROOT / "demo"
    found = load_inputs(demo, ROOT / splitter_score.SPLITTER_FILE)
    rows = (
        "2026-12-20,balance,anthropic,,15.00,Console,read",
        "2026-12-20,month_spend,anthropic,,1.00,Console,read",
    )
    rig = a_rig(tmp_path, found=found, rows=rows)
    rig.tokens = (100, 50)  # invented; only keeps the invented build under line 6's cap
    rig.round("reh", kind="rehearsal")
    rig.round("reh", "explanation")
    _build_toml(rig, "build-1", "reh")
    rig.round("build-1", kind="build")
    rig.round("build-1", "explanation")
    read_all(rig)
    state = reading(rig).random
    assert state is not None and len(state.answers) == 20  # five from each of the four stories
    built_all = built_records(rig)
    shown = sorted(n for n, t in found.trials.items() if t.use == "shown")
    assert sorted(built_all) == shown and len(shown) == 32
    for nct, record in built_all.items():
        split = json.loads((demo / "split" / f"{nct}.json").read_bytes())
        units = [u for u in split["units"] if u["kind"] in ("rule", "lead_in")]
        assert [(x["position"], x["text"]) for x in record["lines"]] == [
            (u["position"], u["text"]) for u in units
        ]
        for x in record["lines"]:
            assert x["shown"] or x["not_shown_because"] == records.BY_ROLE, (nct, x["position"])
