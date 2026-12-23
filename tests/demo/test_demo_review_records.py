"""The review sheets, the records, the report and the commands, over an invented build."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from nightingale_coxcomb.demo import check, cli, records, report, review, runfiles, splitter_score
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

NCT = SHOWN_TRIALS[0]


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


def sheet(rig: Rig, nct: str = NCT) -> Path:
    return review.sheet_path(rig.demo_dir, "build-1", nct)


def signed(text: str, date: str = "2026-12-28") -> str:
    return text.replace("Read by: \n", "Read by: sjtroxel\n").replace("Date: \n", f"Date: {date}\n")


def built_records(rig: Rig) -> dict[str, Any]:
    found = evaluation(rig)
    sheets = review.states(rig.demo_dir, found)
    return {n: json.loads(b) for n, b in records.build_records(found, sheets).items()}


# --- the sheets ------------------------------------------------------------------------------


def test_a_sheet_has_the_story_once_and_a_card_a_line_in_order(built: Rig) -> None:
    review.write_sheets(built.demo_dir, evaluation(built))
    text = sheet(built).read_text()
    assert text.count("Sam takes one medicine.") == 1
    positions = [int(x.split()[-1]) for x in text.splitlines() if x.startswith("### Position")]
    assert positions == [2, 3, 4, 5, 6, 8, 9]
    assert "No explanation: its role (note) asks for none." in text
    assert text.count("- [ ] do not show") == 6
    assert text.endswith("Read by: \nDate: \n")


def test_a_card_removed_or_edited_is_refused_by_name(built: Rig) -> None:
    review.write_sheets(built.demo_dir, evaluation(built))
    original = sheet(built).read_text()
    start = original.index("### Position 4")
    end = original.index("### Position 5")
    sheet(built).write_text(original[:start] + original[end:])
    with pytest.raises(review.SheetError, match="position 4"):
        review.states(built.demo_dir, evaluation(built))
    sheet(built).write_text(original.replace("Pretend type B", "Pretend type Z"))
    with pytest.raises(review.SheetError, match="position 4"):
        review.states(built.demo_dir, evaluation(built))
    sheet(built).write_text(original + "extra\n")
    with pytest.raises(review.SheetError, match="position 9 is missing or was changed"):
        review.states(built.demo_dir, evaluation(built))


def test_what_he_fills_in_is_read_and_nothing_else(built: Rig) -> None:
    review.write_sheets(built.demo_dir, evaluation(built))
    text = sheet(built).read_text()
    marked = signed(text).replace("- [ ] do not show\nWhy: ", "- [?] do not show\nWhy: not sure", 1)
    sheet(built).write_text(marked.replace("Opus: ", "Opus: check this"))
    state = review.states(built.demo_dir, evaluation(built))[NCT]
    assert state.signed and state.marked == {2: "not sure"}
    sheet(built).write_text(text.replace("Why: ", "Why: odd", 1))
    with pytest.raises(review.SheetError, match="empty box"):
        review.states(built.demo_dir, evaluation(built))


def test_what_an_editor_does_to_line_ends_is_not_an_edit(built: Rig) -> None:
    review.write_sheets(built.demo_dir, evaluation(built))
    text = signed(sheet(built).read_text())
    trimmed = "\n".join(line.rstrip() for line in text.split("\n"))
    for saved in (text.rstrip("\n"), text + "\n", trimmed, text.replace("\n", "\r\n")):
        sheet(built).write_bytes(saved.encode())
        assert review.states(built.demo_dir, evaluation(built))[NCT].signed


def test_signed_needs_both_lines_and_a_real_date(built: Rig) -> None:
    review.write_sheets(built.demo_dir, evaluation(built))
    text = sheet(built).read_text()
    sheet(built).write_text(text.replace("Read by: \n", "Read by: sjtroxel\n"))
    assert not review.states(built.demo_dir, evaluation(built))[NCT].signed
    for date in ("12/28", "2026-13-40", "today"):
        sheet(built).write_text(signed(text, date))
        with pytest.raises(review.SheetError, match="Date"):
            review.states(built.demo_dir, evaluation(built))


def test_a_signed_sheet_is_not_overwritten_and_a_blank_one_may_be(built: Rig) -> None:
    review.write_sheets(built.demo_dir, evaluation(built))
    review.write_sheets(built.demo_dir, evaluation(built))  # blank and identical: fine
    path = sheet(built)
    path.write_text(signed(path.read_text()))
    with pytest.raises(review.SheetError, match="not replaced"):
        review.write_sheets(built.demo_dir, evaluation(built))
    assert "Read by: sjtroxel" in path.read_text()


# --- the records ------------------------------------------------------------------------------


def test_every_rule_and_lead_in_is_in_its_record_once(built: Rig) -> None:
    for record in built_records(built).values():
        assert [x["position"] for x in record["lines"]] == [2, 3, 4, 5, 6, 8, 9]
        assert record["schema_version"] == 1 and record["run_id"] == "build-1"


def test_nothing_is_shown_until_signed_and_a_marked_card_stays_hidden(built: Rig) -> None:
    before = built_records(built)[NCT]["lines"]
    assert not any(x["shown"] for x in before)
    assert {x["not_shown_because"] for x in before} == {records.BY_UNREAD, records.BY_ROLE}
    review.write_sheets(built.demo_dir, evaluation(built))
    text = signed(sheet(built).read_text()).replace("- [ ] do not show", "- [x] do not show", 1)
    sheet(built).write_text(text)
    after = {x["position"]: x for x in built_records(built)[NCT]["lines"]}
    assert after[2]["not_shown_because"] == records.BY_MARK and not after[2]["shown"]
    assert after[3]["shown"] and after[3]["read_by_person"]
    assert after[9]["shown"] and after[9]["judgment"]["decided_by"] == "roles"
    assert after[6]["not_shown_because"] == records.BY_ROLE
    assert all(
        x["not_shown_because"] in records.NOT_SHOWN for x in after.values() if not x["shown"]
    )


def test_no_label_but_not_said_stands_without_a_cited_sentence(built: Rig) -> None:
    for record in built_records(built).values():
        for x in record["lines"]:
            judged = x["judgment"]
            if judged and judged["label"] and not judged["sentences"]:
                assert judged["label"] == "The story doesn't say. Ask the care team."


def test_the_records_command_writes_them_and_demo_check_rebuilds_them(built: Rig) -> None:
    assert cli.main(["records"], demo_dir=built.demo_dir, runner=built.runner) == 0
    assert sorted(p.name for p in records.folder(built.demo_dir).iterdir()) == [
        f"{n}.json" for n in SHOWN_TRIALS
    ]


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
    review.write_sheets(rig.demo_dir, evaluation(rig))
    text = sheet(rig).read_text()
    assert "No explanation: its judgment failed a check" in text
    assert "No explanation: its explanation failed a check" in text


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
        records.build_records(evaluation(rig, "dev-1"), {})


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
    review.write_sheets(built.demo_dir, evaluation(built))
    good = sheet(built).read_text()
    sheet(built).write_text(good.replace("### Position 4", "### Position 7"))
    assert [x.ok for x in records_lines()] == [False]  # a sheet is checked before any record exists
    sheet(built).write_text(good)
    assert cli.main(["records"], demo_dir=built.demo_dir, runner=built.runner) == 0
    assert all(x.ok for x in records_lines()) and "2 pass the reader" in records_lines()[0].text
    path = records.folder(built.demo_dir) / f"{NCT}.json"
    body = path.read_bytes()
    path.write_bytes(body.replace(b'"shown": false', b'"shown": true', 1))
    assert not all(x.ok for x in records_lines())
    path.write_bytes(body)
    sheet(built).write_text(signed(sheet(built).read_text()))  # signed after the records were built
    assert not all(x.ok for x in records_lines())
    sheet(built).write_text("not a sheet")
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


def test_nothing_of_the_models_reason_reaches_an_explanation_request_or_a_sheet_card(
    built: Rig,
) -> None:
    sent = (built.folder("build-1") / "explanation-1.requests.json").read_text()
    assert "UNCHECKED-REASON" not in sent
    review.write_sheets(built.demo_dir, evaluation(built))
    assert "UNCHECKED-REASON" not in sheet(built).read_text()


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
    review.write_sheets(rig.demo_dir, evaluation(rig))
    for path in review.sheet_path(rig.demo_dir, "build-1", "x").parent.glob("*.md"):
        path.write_text(signed(path.read_text()))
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
