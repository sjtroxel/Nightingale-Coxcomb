"""The review sheets, the records, the report and the commands, over an invented build."""

from __future__ import annotations

import dataclasses
import json
from collections import Counter
from pathlib import Path
from typing import Any

import pytest

from nightingale_coxcomb.demo import (
    builds,
    check,
    cli,
    figures,
    reads,
    records,
    report,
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


def model_read(reader: str, not_read: str = "[]") -> str:
    return (
        f'[[model_read]]\nreader = "{reader}"\ndate = "2026-12-23"\n'
        f'evidence = "made up"\nnot_read = {not_read}\n'
    )


def tie_break(read: str = "[]", reader: str = "gemini") -> str:
    return (
        f'[tie_break]\nreader = "{reader}"\ndate = "2026-12-24"\n'
        f'evidence = "made up"\nread = {read}\n'
    )


def finding(position: int, fault: str = "explanation", **changes: Any) -> str:
    nct, by = changes.get("nct", NCT), changes.get("by", '["opus"]')
    return (
        f'[[finding]]\nnct_id = "{nct}"\nposition = {position}\nfault = "{fault}"\n'
        f'found_by = {by}\nwhy = "Made up."\n'
    )


BOTH = model_read("opus") + model_read("sol")
ALL_READ = BOTH + tie_break()


def write_reads(rig: Rig, body: str = ALL_READ) -> None:
    text = "schema_version = 1\n"
    text += "" if "[[model_read]]" in body else "model_read = []\n"
    text += "" if "[tie_break]" in body else "tie_break = {}\n"
    text += "" if "[[finding]]" in body else "finding = []\n"
    reads.folder(rig.demo_dir, "build-1").mkdir(parents=True, exist_ok=True)
    reads.path_of(rig.demo_dir, "build-1").write_text(text + body)


def reading(rig: Rig) -> reads.Reads:
    return reads.load(rig.demo_dir, evaluation(rig))


def built_records(rig: Rig) -> dict[str, Any]:
    built = records.build_records(evaluation(rig), reading(rig))
    return {n: json.loads(b) for n, b in built.items()}


def lines_of(rig: Rig, nct: str = NCT) -> dict[int, dict[str, Any]]:
    return {x["position"]: x for x in built_records(rig)[nct]["lines"]}


# --- reads.toml ----------------------------------------------------------------------------------


def test_no_file_means_nothing_has_been_read(built: Rig) -> None:
    assert reading(built) == reads.Reads() and not reading(built).finished


def test_a_model_read_and_its_findings_are_read_back(built: Rig) -> None:
    write_reads(built, model_read("opus", f'[["{NCT}", 4]]') + finding(3))
    found = reading(built)
    assert found.read_by((NCT, 3)) == ("Claude Opus 5.6",) and found.read_by((NCT, 4)) == ()
    assert set(found.findings) == {(NCT, 3)} and not found.finished


def test_the_reads_are_finished_only_with_all_three(built: Rig) -> None:
    write_reads(built, BOTH)
    assert not reading(built).finished
    write_reads(built, model_read("opus") + tie_break())
    assert not reading(built).finished
    write_reads(built)
    assert reading(built).finished


def test_the_third_model_is_named_only_on_the_cards_it_was_asked_about(built: Rig) -> None:
    write_reads(built, BOTH + tie_break(f'[["{NCT}", 4]]') + finding(4, by='["sol", "gemini"]'))
    assert reading(built).read_by((NCT, 4)) == tuple(reads.NAMES.values())
    assert reading(built).read_by((NCT, 3)) == tuple(reads.MODELS.values())


@pytest.mark.parametrize(
    ("body", "words"),
    [
        (model_read("sjtroxel"), "must be one of"),  # only the listed models
        (model_read("gemini"), "must be one of"),  # it did not read every card
        (model_read("opus") * 2, "listed twice"),
        (model_read("opus").replace("12-23", "13-40"), "not a date"),
        (model_read("opus").replace('"made up"', '" "'), "must be text"),
        (model_read("opus") + "extra = 1\n", "unknown"),
        (model_read("opus", f'[["{NCT}", 6]]'), "no explanation to read"),  # a note has none
        (model_read("opus", '["x"]'), "pairs"),
        (model_read("opus") + finding(3) * 2, "listed twice"),
        (model_read("opus") + finding(7), "no explanation to read"),
        (model_read("opus") + finding(3, fault="tone"), "must be one of"),
        (model_read("opus") + finding(3, by='["sol"]'), "found_by"),  # sol has not read
        (model_read("opus") + finding(3, by='["gemini"]'), "found_by"),
        (model_read("opus") + finding(3, by="[]"), "found_by"),
        (BOTH + tie_break(reader="sol"), "must be one of"),
        (BOTH + tie_break(f'[["{NCT}", 4], ["{NCT}", 4]]'), "twice"),
        (BOTH + tie_break(f'[["{NCT}", 7]]'), "no explanation to read"),
        (BOTH + tie_break().replace("12-24", "12-99"), "not a date"),
        (BOTH + tie_break() + finding(3, by='["gemini"]'), "not asked about"),
        ("]", "not valid TOML"),
    ],
)
def test_a_wrong_reads_file_is_refused(built: Rig, body: str, words: str) -> None:
    write_reads(built, body)
    with pytest.raises(reads.ReadsError, match=words):
        reading(built)


def test_a_stray_file_beside_the_reads_is_refused(built: Rig) -> None:
    write_reads(built)
    (reads.folder(built.demo_dir, "build-1") / "notes.md").write_text("x")
    with pytest.raises(reads.ReadsError, match="not a file of the reads"):
        reading(built)


# --- the records ------------------------------------------------------------------------------


def test_a_later_release_still_reads_a_run_and_builds_the_same_records(
    built: Rig, monkeypatch: pytest.MonkeyPatch
) -> None:
    write_reads(built)
    before = built_records(built)
    monkeypatch.setattr(runfiles, "PACKAGE_VERSION", "99.0.0")
    assert built_records(built) == before


def test_every_rule_and_lead_in_is_in_its_record_once(built: Rig) -> None:
    for record in built_records(built).values():
        assert [x["position"] for x in record["lines"]] == [2, 3, 4, 5, 6, 8, 9]
        assert record["schema_version"] == 1 and record["run_id"] == "build-1"


def test_nothing_is_shown_until_every_read_is_finished(built: Rig) -> None:
    waiting = {records.BY_UNREAD, records.BY_ROLE}
    for body in (None, model_read("opus"), BOTH):
        if body is not None:
            write_reads(built, body)
        found = lines_of(built).values()
        assert not any(x["shown"] or x["label_shown"] for x in found)
        assert {x["not_shown_because"] for x in found} == waiting
    write_reads(built, BOTH + finding(4))  # the label of a withheld explanation waits too
    assert not lines_of(built)[4]["label_shown"]
    write_reads(built)
    after = lines_of(built)
    assert after[6]["not_shown_because"] == records.BY_ROLE
    assert all(x["shown"] and x["label_shown"] for p, x in after.items() if p != 6)


def test_a_card_a_model_did_not_read_is_not_shown(built: Rig) -> None:
    skipped = f'[["{NCT}", 4]]'
    write_reads(built, model_read("opus") + model_read("sol", skipped) + tie_break(skipped))
    after = lines_of(built)
    assert after[4]["not_shown_because"] == records.BY_UNREAD and after[3]["shown"]
    assert after[4]["read_by"] == ["Claude Opus 5.6", "Gemini 4 Hydrogen"]  # two, not the right two


def test_a_wrong_label_takes_both_away_and_a_wrong_explanation_only_itself(built: Rig) -> None:
    write_reads(built, ALL_READ + finding(3, fault="label") + finding(4))
    after = lines_of(built)
    assert after[3]["not_shown_because"] == records.BY_LABEL
    assert not after[3]["shown"] and not after[3]["label_shown"]
    assert after[4]["not_shown_because"] == records.BY_READER
    assert not after[4]["shown"] and after[4]["label_shown"]


def test_a_record_names_each_model_with_its_count_and_says_no_person_read(built: Rig) -> None:
    write_reads(built, BOTH + tie_break(f'[["{NCT}", 4]]'))
    every = built_records(built)
    for nct, third in ((NCT, 1), (OTHER, 0)):
        read = every[nct]["reads"]
        assert read["person_read"] == 0 and read["explanations"] == 6
        assert [(x["name"], x["explanations"]) for x in read["models"]] == [
            ("Claude Opus 5.6", 6),
            ("GPT-6.2 Sol", 6),
            ("Gemini 4 Hydrogen", third),
        ]
        assert [x["date"] for x in read["models"]] == ["2026-12-23", "2026-12-23", "2026-12-24"]
    assert lines_of(built)[6]["read_by"] == []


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
    write_reads(built, ALL_READ + finding(3))
    assert cli.main(["records"], demo_dir=built.demo_dir, runner=built.runner) == 0
    assert sorted(p.name for p in records.folder(built.demo_dir).iterdir()) == [
        f"{n}.json" for n in SHOWN_TRIALS
    ]
    out = capsys.readouterr().out
    assert "    11  shown" in out and f"     1  {records.BY_READER}" in out


# --- the published figures ---------------------------------------------------------------------


def figures_of(rig: Rig) -> dict[str, Any]:
    found, known = evaluation(rig), reading(rig)
    return figures.figures([builds.Part(found, known)], records.build_records(found, known))


def test_the_figures_count_what_the_records_show(built: Rig) -> None:
    write_reads(built, BOTH + tie_break(f'[["{NCT}", 4]]') + finding(3, fault="label") + finding(4))
    data = figures_of(built)
    lines = [x for r in built_records(built).values() for x in r["lines"]]
    assert data["lines"]["all"] == len(lines) == 14
    assert data["explanations"]["shown"] == {"count": 10, "of": 12, "share": 0.833333}
    assert data["reads"] == {
        "models": {"Claude Opus 5.6": 12, "GPT-6.2 Sol": 12, "Gemini 4 Hydrogen": 1},
        "explanations_shown_that_a_person_read": 0,
        "withheld": {records.BY_LABEL: 1, records.BY_READER: 1},
    }
    labels = Counter(x["judgment"]["label"] for x in lines if x["label_shown"])
    counted: Counter[str] = Counter()
    for story in data["stories"].values():
        counted.update(story["labels_shown"])
    assert +counted == labels and labels.total() == 11  # a wrong explanation leaves its label
    assert data["reading_level"]["flesch_kincaid_by_explanation"]["count"] == 10


def test_a_line_that_never_came_back_is_not_a_quote_that_failed(tmp_path: Path) -> None:
    rig = a_rig(tmp_path)
    first = f"j-{DEV_TRIALS[0]}-inc-1"
    for _ in range(4):
        rig.submit("dev-1")
        rig.collect("dev-1", honest_answers(rig.found, {first: errored(first, "overloaded_error")}))
    if not evaluation(rig, "dev-1").complete:
        rig.round("dev-1", "explanation")
    found = evaluation(rig, "dev-1")
    part = builds.Part(found, reads.Reads())
    data = figures.figures([part], records.build_records(found, reads.Reads()))
    judged = data["judgments"]
    assert judged["passed_every_check"]["count"] < judged["passed_every_check"]["of"]
    assert judged["quote_matches"]["share"] == 1.0
    assert judged["quote_matches"]["of"] == judged["passed_every_check"]["count"]
    assert data["explanations"]["shown"]["count"] == 0


def test_the_tables_say_no_person_read_and_never_call_a_figure_an_accuracy(built: Rig) -> None:
    write_reads(built)
    text = figures.tables(figures_of(built))
    assert "| **Explanations shown that a person read** | **0 of 12** |" in text
    assert "None of\nthese is an accuracy" in text and text.endswith("|\n")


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
    write_reads(rig)
    after = lines_of(rig)
    assert after[3]["read_by"] == [] and not after[3]["label_shown"] and after[4]["shown"]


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


def test_a_build_gets_no_report_and_an_incomplete_run_no_records(tmp_path: Path) -> None:
    rig = a_rig(tmp_path)
    rig.submit("dev-1", limit=1)
    rig.collect("dev-1")
    with pytest.raises(records.RecordError, match="final outcome"):
        records.build_records(evaluation(rig, "dev-1"), reads.Reads())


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
    write_reads(built, BOTH)
    assert cli.main(["records"], demo_dir=built.demo_dir, runner=built.runner) == 0
    assert all(x.ok for x in records_lines())
    assert records_lines()[0].text == (
        "reads of build-1: not finished; by Claude Opus 5.6, GPT-6.2 Sol; by no person"
    )
    record = records.folder(built.demo_dir) / f"{NCT}.json"
    body = record.read_bytes()
    record.write_bytes(body.replace(b'"shown": false', b'"shown": true', 1))
    assert not all(x.ok for x in records_lines())
    record.write_bytes(body)
    counted = built.demo_dir / figures.FILE
    kept = counted.read_bytes()
    counted.write_bytes(kept.replace(b'"count": 0', b'"count": 9', 1))
    assert [x.ok for x in records_lines()].count(False) == 1
    counted.write_bytes(kept)
    write_reads(built)  # the third read came in after the records were built
    assert "finished; by Claude Opus 5.6, GPT-6.2 Sol, Gemini 4 Hydrogen" in records_lines()[0].text
    assert not all(x.ok for x in records_lines())
    reads.path_of(built.demo_dir, "build-1").write_text("]")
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
    found = dataclasses.replace(found, carried=frozenset())  # one build of all 32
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
    write_reads(rig)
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
