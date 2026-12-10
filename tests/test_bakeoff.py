"""The bake-off's draw and the reading of its saved runs (Phase 2 IMPLEMENTATION doc §9, §8.1 step 5).

Offline: the draw runs over a made-up TREC world, and the summary over fake run folders in ``tmp_path``. The
real-file tests at the end read the committed ``bakeoff.toml`` and, for the one that rebuilds the draw from
the pinned TREC inputs, skip in CI by name (the inputs are not fetched there) and fail locally if an input is
missing. Nothing here sends a request.
"""

from __future__ import annotations

import random
import re
import tomllib
from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest

from nightingale_coxcomb.instrument.request_builder import MatchingCall
from nightingale_coxcomb.run import bakeoff, cli
from nightingale_coxcomb.run.records import RunRecord, Settings, dump, load_settings
from tests import inputs
from tests.bakeoff_fixtures import (
    GOOD_LABEL,
    NOT_JSON,
    OTHER_LABEL,
    Saved,
    full_reply,
    started,
    world,
    write_run,
)
from tests.runs import HEX, SETTINGS, a_call

ROOT = Path(__file__).resolve().parents[1]
BAKEOFF_TOML = ROOT / "benchmark/settings/bakeoff.toml"
SKELETON_TOML = ROOT / "benchmark/settings/skeleton.toml"
TESTSET_RECORD = ROOT / "benchmark/testset/testset-v1.toml"
FIXED = "trec-202111__NCT00625846__exc"

# --- the draw, over a made-up world ---------------------------------------------------------------


def by_id(calls: list[MatchingCall]) -> dict[str, MatchingCall]:
    return {call.request_id: call for call in calls}


def a_world_with_edges() -> list[MatchingCall]:
    """8 patients x 4 trials x both kinds = 64 calls of 4 criteria each, but: two calls tie for the most
    criteria at or below 29 (the lower request ID must win), one call is over 29 (never the fixed call), and a
    few calls have no criteria (never drawn)."""
    counts = {
        "trec-202103__NCT00030002__exc": 29,
        "trec-202105__NCT00050001__exc": 29,  # ties with the one above; the lower ID wins
        "trec-202102__NCT00020003__inc": 141,  # over the test set's largest
        "trec-202101__NCT00010001__inc": 0,
        "trec-202101__NCT00010002__exc": 0,
        "trec-202104__NCT00040001__exc": 0,
        "trec-202106__NCT00060003__inc": 0,
    }
    return world(trials_per_patient=4, counts=counts)


def test_the_fixed_call_is_the_one_with_the_most_criteria_at_or_below_the_largest() -> None:
    calls = a_world_with_edges()
    fixed = bakeoff.fixed_call(calls, 29)
    assert fixed.request_id == "trec-202103__NCT00030002__exc" and fixed.criterion_count == 29
    # The call over the limit is passed over, however large it is.
    assert max(call.criterion_count for call in calls) == 141
    # A smaller limit moves it: 4 criteria is then the most, shared by many, and the lowest ID wins.
    low = bakeoff.fixed_call(calls, 4)
    assert low.criterion_count == 4
    assert low.request_id == min(call.request_id for call in calls if call.criterion_count == 4)
    with pytest.raises(bakeoff.BakeoffError, match="no call has"):
        bakeoff.fixed_call([replace(a_call(), criterion_count=5)], 3)


def independent_draw(calls: list[MatchingCall], largest: int, seed: int) -> list[str]:
    """The rule of IMPLEMENTATION doc §9, written again here without the module's helpers."""
    eligible = [c for c in calls if c.criterion_count <= largest]
    top = max(c.criterion_count for c in eligible)
    fixed = sorted(c.request_id for c in eligible if c.criterion_count == top)[0]
    patients = sorted({c.patient_id for c in calls})
    rng = random.Random(seed)
    picked: list[int] = []
    while len(picked) < 4:
        position = rng.randrange(len(patients))
        if position not in picked:
            picked.append(position)
    out: list[str] = []
    for position in picked:
        pool = sorted(
            c.request_id
            for c in calls
            if c.patient_id == patients[position]
            and c.request_id != fixed
            and 0 < c.criterion_count <= largest
        )
        assert len(pool) >= 5, (
            "the made-up world must leave every drawn patient five calls to draw from"
        )
        chosen: list[int] = []
        while len(chosen) < 5:
            at = rng.randrange(len(pool))
            if at not in chosen:
                chosen.append(at)
        out += [pool[at] for at in chosen]
    return [*out, fixed]


def test_the_draw_is_exactly_the_rule_written_out_again() -> None:
    calls = a_world_with_edges()
    draw = bakeoff.draw_bakeoff(calls, test_set_largest=29)
    assert list(draw.calls) == independent_draw(calls, 29, bakeoff.BAKEOFF_SEED)
    assert draw.seed == 20261209 == bakeoff.BAKEOFF_SEED
    assert len(draw.calls) == 21 and len(set(draw.calls)) == 21
    assert draw.calls[-1] == draw.fixed_call == "trec-202103__NCT00030002__exc"


def test_the_draw_is_pinned_so_a_change_of_algorithm_fails_loudly() -> None:
    """The positions of ``random.Random(20261209)`` over this world, taken from the independent rule above
    (the module and the rule agree) and written out: 4 patients, 5 calls for each, then the fixed call."""
    draw = bakeoff.draw_bakeoff(a_world_with_edges(), test_set_largest=29)
    assert draw.patients == ("trec-202105", "trec-202106", "trec-202107", "trec-202101")
    assert draw.calls == (
        "trec-202105__NCT00050002__inc",
        "trec-202105__NCT00050002__exc",
        "trec-202105__NCT00050003__exc",
        "trec-202105__NCT00050004__exc",
        "trec-202105__NCT00050001__exc",
        "trec-202106__NCT00060002__exc",
        "trec-202106__NCT00060004__exc",
        "trec-202106__NCT00060003__exc",
        "trec-202106__NCT00060002__inc",
        "trec-202106__NCT00060004__inc",
        "trec-202107__NCT00070003__exc",
        "trec-202107__NCT00070004__exc",
        "trec-202107__NCT00070002__inc",
        "trec-202107__NCT00070002__exc",
        "trec-202107__NCT00070004__inc",
        "trec-202101__NCT00010004__exc",
        "trec-202101__NCT00010001__exc",
        "trec-202101__NCT00010002__inc",
        "trec-202101__NCT00010003__inc",
        "trec-202101__NCT00010003__exc",
        "trec-202103__NCT00030002__exc",
    )


def test_the_draw_never_takes_a_zero_criterion_call_or_the_fixed_call_or_one_twice() -> None:
    calls = a_world_with_edges()
    index = by_id(calls)
    over = "trec-202102__NCT00020003__inc"  # 141 criteria, over the test set's largest
    assert index[over].criterion_count == 141
    over_drawn = 0
    for seed in range(40):  # many seeds, so the exclusions are exercised, not lucky
        draw = bakeoff.draw_bakeoff(calls, test_set_largest=29, seed=seed)
        seeded = draw.calls[:-1]
        assert len(seeded) == 20 and len(set(draw.calls)) == 21
        assert draw.fixed_call not in seeded
        assert all(index[request_id].criterion_count > 0 for request_id in draw.calls)
        # patched 2026-12-09 (his): no seeded call has more criteria than the test set's largest
        assert all(index[request_id].criterion_count <= 29 for request_id in draw.calls)
        assert over not in draw.calls
        over_drawn += "trec-202102" in draw.patients
        assert len({index[r].patient_id for r in seeded}) == 4
        # 5 per drawn patient, in draw order, each patient's five together
        assert [index[r].patient_id for r in seeded] == [
            patient for patient in draw.patients for _ in range(5)
        ]
        # a patient's calls are distinct positions of that patient's sorted IDs (both kinds are in the pool)
        for patient in draw.patients:
            kinds = {index[r].kind for r in seeded if index[r].patient_id == patient}
            assert kinds <= {"inclusion", "exclusion"}
    assert over_drawn > 0, (
        "the over-29 call's patient was never drawn: the exclusion was not exercised"
    )


def test_the_fixed_calls_own_patient_can_be_drawn_and_its_call_is_still_left_out() -> None:
    """With exactly 4 patients all 4 are drawn, the fixed call's patient included."""
    calls = world(patients=4, counts={"trec-202102__NCT00020001__inc": 29})
    draw = bakeoff.draw_bakeoff(calls, test_set_largest=29)
    assert "trec-202102" in draw.patients
    assert draw.fixed_call == "trec-202102__NCT00020001__inc"
    assert draw.fixed_call not in draw.calls[:-1]
    assert sorted(draw.patients) == ["trec-202101", "trec-202102", "trec-202103", "trec-202104"]


def test_the_order_has_the_fixed_call_last_and_a_patient_without_five_calls_is_refused() -> None:
    draw = bakeoff.draw_bakeoff(a_world_with_edges(), test_set_largest=29)
    assert draw.calls[-1] == draw.fixed_call
    sparse = world(patients=4, trials_per_patient=1)  # 2 calls per patient
    with pytest.raises(bakeoff.BakeoffError, match="fewer than 5"):
        bakeoff.draw_bakeoff(sparse, test_set_largest=29)
    with pytest.raises(bakeoff.BakeoffError, match="distinct draws"):
        bakeoff.draw_bakeoff(world(patients=3), test_set_largest=29)


def test_the_criteria_of_the_draw_are_the_calls_own_counts() -> None:
    calls = a_world_with_edges()
    index = by_id(calls)
    draw = bakeoff.draw_bakeoff(calls, test_set_largest=29)
    assert dict(draw.criteria) == {r: index[r].criterion_count for r in draw.calls}


# --- the file the draw renders --------------------------------------------------------------------


def test_the_rendered_file_loads_as_settings_and_says_what_it_is() -> None:
    draw = bakeoff.draw_bakeoff(a_world_with_edges(), test_set_largest=29)
    text = bakeoff.render_toml(draw, SETTINGS, date(2026, 12, 9))
    settings = Settings.model_validate(tomllib.loads(text))
    assert settings.bakeoff is not None
    assert settings.bakeoff.calls == draw.calls and settings.bakeoff.fixed_call == draw.fixed_call
    assert (settings.bakeoff.seed, settings.bakeoff.test_set_largest) == (20261209, 29)
    o = settings.ollama
    assert (o.model, o.num_ctx, o.num_predict, o.seed) == ("qwen3.5:4b", 16384, 4096, 20261209)
    assert (o.top_k, o.top_p, o.presence_penalty, o.think) == (20, 0.95, 0, False)
    assert settings.anthropic == SETTINGS.anthropic and o.host == SETTINGS.ollama.host
    first = text.splitlines()[0]
    assert first.startswith("# Drawn by `pick-bakeoff` on 2026-12-09")
    assert "never redrawn" in text and "§9" in text
    assert "never reads it" in text  # the [anthropic] comment
    assert len(re.findall(r'^  "trec-[^"]+",  # \d+ criteri(on|a)$', text, re.M)) == 21, (
        "each call carries its criterion count as a comment"
    )
    assert text == bakeoff.render_toml(draw, SETTINGS, date(2026, 12, 9)), "deterministic"


# --- reading a run: every column ------------------------------------------------------------------


def a_run(tmp_path: Path, run_id: str = "a", **kwargs: object) -> bakeoff.RunReading:
    """Three calls of 2, 4 and 5 criteria (the 4 and 5 given), saved in a fake run folder and read back."""
    calls = [
        replace(a_call("NCT00000001"), criterion_count=2),
        replace(a_call("NCT00000002"), criterion_count=4),
        replace(a_call("NCT00000003", "exclusion"), criterion_count=5),
    ]
    saved = kwargs.pop("saved", None) or [
        Saved(
            calls[0],
            full_reply(2),
            seconds=10.0,
            load_seconds=7.0,
            eval_count=20,
            started=started(1),
        ),
        Saved(
            calls[1],
            full_reply(4),
            seconds=2.0,
            load_seconds=5.0,
            eval_count=16,
            started=started(2),
        ),
        Saved(
            calls[2], NOT_JSON, seconds=4.0, load_seconds=0.0, eval_count=100, started=started(3)
        ),
    ]
    write_run(tmp_path, run_id, saved)  # type: ignore[arg-type]
    return bakeoff.read_run(tmp_path / run_id, run_id)


def test_every_column_of_a_runs_row(tmp_path: Path) -> None:
    f = bakeoff.figures(a_run(tmp_path))
    assert (f.model, f.digests) == (
        "qwen3.5:4b",
        ("dddddddddddd",),
    )  # the digest's first 12 characters
    assert (f.think, f.presence_penalty, f.num_ctx, f.num_predict) == (False, 0, 16384, 4096)
    assert f.calls == 3 and f.parsed_in_full == 2
    # criteria by status: 2 + 4 ok, 5 unparseable (the third call has no object)
    assert dict(f.by_status) == {"ok": 6, "unparseable": 5}
    # seconds: the first call's 7 s of load taken out (10 -> 3); the others as saved
    assert (f.median_seconds, f.largest_seconds) == (3.0, 4.0)
    assert f.seconds_per_criterion == pytest.approx((3.0 + 2.0 + 4.0) / (2 + 4 + 5))
    # visible reply tokens per criterion: 20/2, 16/4, 100/5 = 10, 4, 20
    assert f.median_tokens_per_criterion == 10.0
    assert (f.largest_tokens_per_criterion, f.largest_tokens_call) == (
        20.0,
        "trec-20211__NCT00000003__exc",
    )
    assert f.fits_fully and f.smallest_gpu_share == 1.0 and f.gpu_read_calls == 3


def test_the_rendered_row_and_table_carry_every_column_and_no_text(tmp_path: Path) -> None:
    lines = bakeoff.summary_table([a_run(tmp_path)])
    assert len(lines) == 3 and lines[0] == bakeoff.HEADER
    cells = [cell.strip() for cell in lines[2].strip("|").split(" | ")]
    assert len(cells) == lines[0].count("|") - 1 == 13
    assert cells[0] == "a" and cells[1] == "qwen3.5:4b (dddddddddddd)"
    assert cells[2:6] == ["off", "0", "16384", "4096"]
    assert cells[6:8] == ["3", "2 of 3"]
    assert cells[8] == "ok 6; unparseable 5"
    assert cells[9] == "3.0 (4.0)" and cells[10] == "0.82"
    assert cells[11] == "10.0 (20.0, trec-20211__NCT00000003__exc)"
    assert cells[12] == "smallest 100.0%, fits fully"
    joined = "\n".join(lines)
    assert "a reason" not in joined and NOT_JSON not in joined  # never a reply's text


def test_the_load_time_is_taken_out_of_the_first_call_only(tmp_path: Path) -> None:
    """The second call also reports a load (5 s) and keeps its seconds whole; so does the third."""
    f = bakeoff.figures(a_run(tmp_path))
    assert f.largest_seconds == 4.0, "the third call's 4 s, whole"
    assert f.median_seconds == 3.0, "3 (first, 10 - 7), 2 (second, whole despite its 5 s load), 4"
    # and a first call whose load is not given is taken whole
    again = a_run(
        tmp_path,
        "b",
        saved=[
            Saved(
                a_call("NCT00000001"),
                full_reply(2),
                seconds=10.0,
                load_seconds=None,
                started=started(1),
            ),
        ],
    )
    assert bakeoff.figures(again).median_seconds == 10.0


def test_the_first_call_is_the_first_started_not_the_first_by_name(tmp_path: Path) -> None:
    late = replace(a_call("NCT00000001"), criterion_count=2)  # sorts first by name
    early = replace(a_call("NCT00000009"), criterion_count=2)  # started first
    reading = a_run(
        tmp_path,
        saved=[
            Saved(late, full_reply(2), seconds=6.0, load_seconds=0.0, started=started(2)),
            Saved(early, full_reply(2), seconds=9.0, load_seconds=8.0, started=started(1)),
        ],
    )
    assert reading.calls[0].request_id == early.request_id
    assert bakeoff.figures(reading).median_seconds == 3.5  # (9 - 8) and 6


def test_fits_fully_only_if_every_call_is_a_full_share(tmp_path: Path) -> None:
    c1, c2 = (replace(a_call(f"NCT0000000{n}"), criterion_count=2) for n in (1, 2))
    full = a_run(
        tmp_path,
        "full",
        saved=[
            Saved(c1, full_reply(2), started=started(1)),
            Saved(c2, full_reply(2), started=started(2)),
        ],
    )
    assert bakeoff.figures(full).fits_fully
    partial = a_run(
        tmp_path,
        "partial",
        saved=[
            Saved(c1, full_reply(2), started=started(1)),
            Saved(c2, full_reply(2), size_vram_bytes=3_000_000_000, started=started(2)),
        ],
    )
    g = bakeoff.figures(partial)
    assert not g.fits_fully and g.smallest_gpu_share == 0.75
    assert "smallest 75.0%" in bakeoff.row(g) and "fits fully" not in bakeoff.row(g)
    unread = a_run(
        tmp_path,
        "unread",
        saved=[
            Saved(c1, full_reply(2), started=started(1)),
            Saved(c2, full_reply(2), size_bytes=None, size_vram_bytes=None, started=started(2)),
        ],
    )
    h = bakeoff.figures(unread)
    assert not h.fits_fully, "never 'fits fully' while a call has no reading"
    assert h.gpu_read_calls == 1 and "read for 1 of 2 calls" in bakeoff.row(h)
    none = a_run(
        tmp_path,
        "none",
        saved=[Saved(c1, full_reply(2), size_bytes=None, size_vram_bytes=None, started=started(1))],
    )
    assert bakeoff.figures(none).smallest_gpu_share is None and "not read" in bakeoff.row(
        bakeoff.figures(none)
    )


def test_a_thinking_run_says_its_eval_count_includes_the_thinking(tmp_path: Path) -> None:
    thinking = SETTINGS.ollama.model_copy(update={"think": True, "num_predict": 8192})
    write_run(
        tmp_path,
        "think",
        [Saved(replace(a_call(), criterion_count=2), full_reply(2), started=started(1))],
        settings=thinking,
    )
    f = bakeoff.figures(bakeoff.read_run(tmp_path / "think", "think"))
    assert f.think is True and f.num_predict == 8192
    row = bakeoff.row(f)
    assert "| on |" in row and "eval_count includes the thinking" in row
    assert "eval_count includes" not in bakeoff.row(bakeoff.figures(a_run(tmp_path)))


def test_every_failure_kind_the_parser_has_is_counted_by_status(tmp_path: Path) -> None:
    def call(n: int, count: int, kind: str = "inclusion") -> MatchingCall:
        return replace(a_call(f"NCT0000000{n}", kind), criterion_count=count)

    reading = a_run(
        tmp_path,
        saved=[
            Saved(call(1, 3), full_reply(3), started=started(1)),
            Saved(
                call(2, 2), '{"0": ["r", [0], "included"]}', started=started(2)
            ),  # criterion 1 missing
            Saved(
                call(3, 1), '{"0": ["r", [0], "excluded"]}', started=started(3)
            ),  # the other kind's label
            Saved(call(4, 2), NOT_JSON, started=started(4)),
            Saved(call(5, 2), full_reply(2), done_reason="length", started=started(5)),  # cut off
            Saved(call(6, 3), "", seconds=None, no_reply=True, started=started(6)),
        ],
    )
    assert dict(bakeoff.figures(reading).by_status) == {
        "ok": 3 + 1,
        "missing": 1,
        "invalid label": 1,
        "unparseable": 2,
        "cut off": 2,
        "no reply": 3,
    }
    assert bakeoff.figures(reading).parsed_in_full == 1
    assert bakeoff.figures(reading).calls == 6
    assert set(bakeoff.figures(reading).by_status) <= set(bakeoff.STATUSES)


def test_a_window_filled_reply_is_a_status_of_its_own_not_a_crash(tmp_path: Path) -> None:
    """A saved reply that is not an answer (its own counts reached ``num_ctx``) is counted, never parsed."""
    only = replace(a_call(), criterion_count=2)
    # the fixture's prompt_eval_count is 100; 100 + 16300 >= num_ctx 16384
    reading = a_run(
        tmp_path, "w", saved=[Saved(only, full_reply(2), eval_count=16300, started=started(1))]
    )
    f = bakeoff.figures(reading)
    assert dict(f.by_status) == {"not an answer": 2} and f.parsed_in_full == 0
    assert not reading.calls[0].answered


def test_a_run_with_no_pin_or_no_reply_or_another_backend_is_refused(tmp_path: Path) -> None:
    (tmp_path / "empty").mkdir()
    with pytest.raises(bakeoff.BakeoffError, match=r"no run\.json"):
        bakeoff.read_run(tmp_path / "empty", "empty")
    write_run(tmp_path, "norep", [])
    with pytest.raises(bakeoff.BakeoffError, match="no saved reply"):
        bakeoff.read_run(tmp_path / "norep", "norep")
    (tmp_path / "claude").mkdir()
    pin = RunRecord(
        backend="anthropic-standard",
        settings=SETTINGS.anthropic,
        prompt_version="matching-v1",
        prompt_sha256="0" * 64,
        inputs={"trec2021-queries": HEX},
        created_utc="2026-12-09T18:00:00Z",
    )
    (tmp_path / "claude" / "run.json").write_bytes(dump(pin))
    with pytest.raises(bakeoff.BakeoffError, match="bake-off reads Ollama runs"):
        bakeoff.read_run(tmp_path / "claude", "claude")


# --- --compare (§8.1 step 5) ----------------------------------------------------------------------


def five_calls() -> list[MatchingCall]:
    return [replace(a_call(f"NCT0000000{n}"), criterion_count=2) for n in range(1, 6)]


def a_pair(
    tmp_path: Path, exported_full: int, *, library_full: int = 5
) -> tuple[bakeoff.RunReading, bakeoff.RunReading]:
    """A library run with ``library_full`` of 5 calls parsed in full, and an exported run with
    ``exported_full``, the first calls full and the rest not."""
    calls = five_calls()
    lib_settings = SETTINGS.ollama
    exp_settings = SETTINGS.ollama.model_copy(update={"model": "nc-qwen3.5-4b-base:latest"})

    def saved(full: int, label: str = GOOD_LABEL) -> list[Saved]:
        return [
            Saved(c, full_reply(2, label) if i < full else NOT_JSON, started=started(i + 1))
            for i, c in enumerate(calls)
        ]

    write_run(tmp_path, "lib", saved(library_full), settings=lib_settings)
    write_run(tmp_path, "exp", saved(exported_full), settings=exp_settings)
    return bakeoff.read_run(tmp_path / "lib", "lib"), bakeoff.read_run(tmp_path / "exp", "exp")


def test_compare_passes_at_one_below_and_fails_at_two_below(tmp_path: Path) -> None:
    same = bakeoff.compare(*a_pair(tmp_path / "s", 5))
    assert (same.library_full, same.exported_full, same.passes) == (5, 5, True)
    one = bakeoff.compare(*a_pair(tmp_path / "o", 4))
    assert (one.library_full, one.exported_full, one.passes) == (5, 4, True)
    two = bakeoff.compare(*a_pair(tmp_path / "t", 3))
    assert (two.library_full, two.exported_full, two.passes) == (5, 3, False)
    above = bakeoff.compare(*a_pair(tmp_path / "a", 5, library_full=3))
    assert above.passes, "an exported run that does better passes"
    assert same.common_calls == 5
    assert "DOES NOT PASS" in "\n".join(bakeoff.comparison_lines(two))
    passing = "\n".join(bakeoff.comparison_lines(one))
    assert "PASSES" in passing and "DOES NOT PASS" not in passing


def test_compare_is_over_the_calls_both_answered_and_counts_label_agreement(tmp_path: Path) -> None:
    calls = five_calls()
    exp_settings = SETTINGS.ollama.model_copy(update={"model": "nc-export:latest"})
    lib = [
        Saved(calls[0], full_reply(2), started=started(1)),
        Saved(calls[1], full_reply(2), started=started(2)),
        Saved(
            calls[2], "", seconds=None, no_reply=True, started=started(3)
        ),  # the library never answered it
        Saved(calls[3], full_reply(2), started=started(4)),
        Saved(calls[4], full_reply(2), started=started(5)),
    ]
    exp = [
        Saved(calls[0], full_reply(2), started=started(1)),  # same labels
        Saved(calls[1], full_reply(2, OTHER_LABEL), started=started(2)),  # different labels
        Saved(calls[2], full_reply(2), started=started(3)),  # answered, but the library did not
        Saved(calls[3], '{"0": ["r", [0], "included"]}', started=started(4)),  # criterion 1 missing
        Saved(calls[4], full_reply(2), started=started(5)),
    ]
    write_run(tmp_path, "lib", lib)
    write_run(tmp_path, "exp", exp, settings=exp_settings)
    result = bakeoff.compare(
        bakeoff.read_run(tmp_path / "lib", "lib"), bakeoff.read_run(tmp_path / "exp", "exp")
    )
    assert result.common_calls == 4, "the call the library did not answer is left out"
    assert (result.library_full, result.exported_full) == (4, 3)
    # criteria both parsed ok: calls 0 and 4 (2 each), call 1 (2), call 3 (criterion 0 only) = 7
    assert (result.both_ok_criteria, result.same_label) == (7, 5)  # call 1's two labels differ


def test_compare_refuses_runs_that_did_not_use_the_same_calls(tmp_path: Path) -> None:
    lib, exp = a_pair(tmp_path, 5)
    short = bakeoff.RunReading(exp.run_id, exp.run, exp.calls[:-1])
    with pytest.raises(bakeoff.BakeoffError, match="did not use the same calls"):
        bakeoff.compare(lib, short)


def test_compare_refuses_runs_whose_options_differ_beyond_the_model(tmp_path: Path) -> None:
    calls = five_calls()
    other = SETTINGS.ollama.model_copy(
        update={"model": "nc-export:latest", "presence_penalty": 1.5}
    )
    write_run(
        tmp_path, "lib", [Saved(c, full_reply(2), started=started(i)) for i, c in enumerate(calls)]
    )
    write_run(
        tmp_path,
        "exp",
        [Saved(c, full_reply(2), started=started(i)) for i, c in enumerate(calls)],
        settings=other,
    )
    with pytest.raises(bakeoff.BakeoffError, match="more than the model: presence_penalty"):
        bakeoff.compare(
            bakeoff.read_run(tmp_path / "lib", "lib"), bakeoff.read_run(tmp_path / "exp", "exp")
        )


def test_compare_refuses_requests_that_differ_beyond_the_model_even_with_equal_pins(
    tmp_path: Path,
) -> None:
    calls = five_calls()
    exp_settings = SETTINGS.ollama.model_copy(update={"model": "nc-export:latest"})
    write_run(
        tmp_path, "lib", [Saved(c, full_reply(2), started=started(i)) for i, c in enumerate(calls)]
    )
    write_run(
        tmp_path,
        "exp",
        [Saved(c, full_reply(2), started=started(i)) for i, c in enumerate(calls)],
        settings=exp_settings,
        body_changes={"top_k": 99},
    )
    with pytest.raises(bakeoff.BakeoffError, match="requests differ in more than the model"):
        bakeoff.compare(
            bakeoff.read_run(tmp_path / "lib", "lib"), bakeoff.read_run(tmp_path / "exp", "exp")
        )


def test_compare_lines_name_the_rule_and_make_no_score_of_agreement(tmp_path: Path) -> None:
    result = bakeoff.compare(*a_pair(tmp_path, 4))
    text = "\n".join(bakeoff.comparison_lines(result))
    assert "no more than one below" in text and "not a score" in text
    assert re.search(r"\d+ of \d+ the same label", text)


# --- the committed bake-off settings --------------------------------------------------------------


def test_the_committed_bakeoff_file_is_the_one_the_rule_describes() -> None:
    text = BAKEOFF_TOML.read_text(encoding="utf-8")
    assert text.startswith("# Drawn by `pick-bakeoff` on 2026-12-09")
    settings = load_settings(BAKEOFF_TOML)
    assert settings.bakeoff is not None
    assert settings.bakeoff.fixed_call == FIXED
    record = tomllib.loads(TESTSET_RECORD.read_text(encoding="utf-8"))
    assert settings.bakeoff.test_set_largest == record["calls"]["largest_criterion_count"] == 29


def test_the_committed_bakeoff_file_equals_what_the_draw_makes_now() -> None:
    """Real-file test: rebuilds the draw from the pinned TREC inputs (skipped in CI, which does not fetch
    them; it fails locally if an input is missing). The date is the one the file's own first line records."""
    inputs.require("trec2021-queries", "trec2021-retrieved-trials", "nltk-punkt-tab")
    committed = BAKEOFF_TOML.read_text(encoding="utf-8")
    drawn_on = re.match(r"# Drawn by `pick-bakeoff` on (\d{4}-\d{2}-\d{2})", committed)
    assert drawn_on is not None
    calls = cli.all_trec_calls()
    record = tomllib.loads(TESTSET_RECORD.read_text(encoding="utf-8"))
    largest = record["calls"]["largest_criterion_count"]
    draw = bakeoff.draw_bakeoff(calls, test_set_largest=largest)
    skeleton = load_settings(SKELETON_TOML)
    assert committed == bakeoff.render_toml(draw, skeleton, date.fromisoformat(drawn_on.group(1)))
    # and the fixed call, as Opus measured it
    assert draw.fixed_call == FIXED and draw.criteria[FIXED] == 29
    index = by_id(calls)
    assert index[FIXED].criterion_count == 29
    assert all(0 < index[r].criterion_count <= 29 for r in draw.calls)
    assert len(calls) == 30874 and sum(1 for c in calls if c.criterion_count == 0) == 1278
