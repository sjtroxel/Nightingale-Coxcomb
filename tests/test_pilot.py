"""The pilot (Phase 2.5 step 1): the draw, the order, the reading of the replies and the three rules, in code.

Nothing here sends a request, asks a real terminal for a key, draws the real pilot or touches the real
ledger, settings or ``benchmark/runs/``. Run folders are built in ``tmp_path`` from made-up replies, and the
CLI runs through the fake ``Rig`` of ``tests/test_cli.py``. The one test that reads the pinned TREC inputs
asserts the fixed call only (never the draw), and is skipped in CI as the other TREC-input tests are.
"""

from __future__ import annotations

import hashlib
import json
import tomllib
from collections.abc import Iterator, Sequence
from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from nightingale_coxcomb import ledger
from nightingale_coxcomb.instrument.request_body import anthropic_body, body_sha256
from nightingale_coxcomb.instrument.request_builder import MatchingCall, Refused
from nightingale_coxcomb.run import backends, bakeoff, cli, pilot, spend, store
from nightingale_coxcomb.run import prices as pricing
from nightingale_coxcomb.run.records import (
    PILOT_MAX_TOKENS,
    AnthropicSettings,
    BatchRecord,
    CollectedRecord,
    PilotSettings,
    ReplyRecord,
    RequestRecord,
    RunRecord,
    Settings,
    dump,
    load,
    load_settings,
)
from tests import caps, inputs, old_prices
from tests.bakeoff_fixtures import full_reply, world
from tests.fake_backends import succeeded
from tests.runs import HEX, TREC_ID, a_call, anthropic_message, provenance
from tests.test_cli import TODAY, Rig, make_rig, run_main, settings_without_the_pair

ROOT = Path(__file__).resolve().parents[1]
PRICES = pricing.load_prices(old_prices.PATH, today=date(2026, 12, 10))
GUARDED = ("benchmark/settings", "benchmark/runs", "docs/phases/evidence")

# The five pilot calls of the fake world: four inclusion calls and the fixed call (29 criteria), last.
CRITERIA = (1, 2, 3, 4, 29)
CALL_IDS = (
    *(f"{TREC_ID}__NCT0000000{n}__inc" for n in range(1, 5)),
    f"{TREC_ID}__NCT00000005__exc",
)
FIXED = CALL_IDS[-1]
OPUS = pilot.MODELS["opus"]


@pytest.fixture(autouse=True)
def the_caps_these_phases_had(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ledger, "CAPS", caps.WHILE_OPEN)


@pytest.fixture(autouse=True)
def the_real_files_are_untouched() -> Iterator[None]:
    """No test here may write the real ledger, settings, runs or evidence."""

    def snapshot() -> list[tuple[str, int]]:
        found = [
            (str(path), path.stat().st_size)
            for folder in GUARDED
            for path in (ROOT / folder).rglob("*")
            if path.is_file()
        ]
        found.append((str(ROOT / ledger.LEDGER), (ROOT / ledger.LEDGER).stat().st_size))
        return sorted(found)

    before = snapshot()
    yield
    assert snapshot() == before


# --- the constants, each checked against its source -----------------------------------------------


def test_the_test_set_constants_equal_the_test_sets_record() -> None:
    record = tomllib.loads((ROOT / "benchmark/testset/testset-v1.toml").read_text(encoding="utf-8"))
    assert pilot.TEST_CALLS == record["calls"]["count"] == 210
    assert pilot.TEST_CRITERIA == record["calls"]["criteria_shown"] == 1094
    assert cli.TEST_SET_LARGEST == record["calls"]["largest_criterion_count"] == 29


def test_the_input_tokens_per_arm_equal_the_saved_counts_of_all_three_models() -> None:
    document = json.loads((ROOT / pilot.COUNTS_PATH).read_text(encoding="utf-8"))
    trec = set(document["trec_calls"].values())
    for model in pilot.MODELS.values():
        counts = document["models"][model]["counts"]
        test = [count for request_id, count in counts.items() if request_id not in trec]
        assert len(test) == pilot.TEST_CALLS
        assert sum(test) == document["models"][model]["summary"]["sum"] == pilot.TEST_INPUT_TOKENS
    assert Path("docs/phases/evidence/phase-2/token-counts.json") == pilot.COUNTS_PATH


def test_the_other_constants_equal_their_sources() -> None:
    # The cap the pilot chose under. It was lowered on 2026-12-23, after line 2 was spent, and the pilot's
    # record must not move with it.
    assert Decimal("13.00") == pilot.LINE_2_CAP > ledger.CAPS["2"]
    assert PILOT_MAX_TOKENS == 7500
    assert Decimal("1.5") == pilot.HEADROOM and pilot.ROUND_TO == 500
    assert pilot.PILOT_SEED == 20261210
    assert [model for _, model in sorted(pilot.MODELS.items())] == sorted(cli.CLAUDE_MODEL_IDS)
    assert pilot.PILOT_ORDER == (
        ("haiku", "medium"),
        ("haiku", "high"),
        ("sonnet", "medium"),
        ("sonnet", "high"),
        ("opus", "medium"),
        ("opus", "high"),
    )


def test_load_test_counts_leaves_out_the_two_trec_counts_and_has_210_a_model() -> None:
    counts = pilot.load_test_counts(ROOT / pilot.COUNTS_PATH)
    assert set(counts) == set(pilot.MODELS.values())
    assert all(len(found) == 210 and sum(found) == 305851 for found in counts.values())


def test_load_test_counts_fails_closed_when_the_file_does_not_hold_the_literals(
    tmp_path: Path,
) -> None:
    document = json.loads((ROOT / pilot.COUNTS_PATH).read_text(encoding="utf-8"))
    counts = document["models"][OPUS]["counts"]
    first = next(request_id for request_id in sorted(counts) if request_id.startswith("sigir-"))
    counts[first] += 1
    path = tmp_path / "counts.json"
    path.write_text(json.dumps(document), encoding="utf-8")
    with pytest.raises(pilot.PilotError, match=r"the constants of run/pilot\.py are stale"):
        pilot.load_test_counts(path)
    document["complete"] = False
    path.write_text(json.dumps(document), encoding="utf-8")
    with pytest.raises(pilot.PilotError, match="complete"):
        pilot.load_test_counts(path)
    with pytest.raises(pilot.PilotError, match="cannot read"):
        pilot.load_test_counts(tmp_path / "nowhere.json")


def test_no_run_file_names_the_test_sets_folder_but_count_tokens() -> None:
    text = (ROOT / "src/nightingale_coxcomb/run/pilot.py").read_text(encoding="utf-8")
    assert "benchmark/testset" not in text


# --- the fixed call on the real calls (never the draw) --------------------------------------------


def test_the_fixed_call_on_the_real_trec_calls_is_the_29_criterion_call() -> None:
    """Skipped in CI (the TREC inputs are not fetched). Asserts the fixed call only: the pilot's draw is not
    computed here, so it is first seen when ``pick-pilot`` writes it."""
    inputs.require("trec2021-queries", "trec2021-retrieved-trials", "nltk-punkt-tab")
    calls = cli.all_trec_calls()
    fixed = bakeoff.fixed_call(calls, cli.TEST_SET_LARGEST)
    assert fixed.request_id == "trec-202111__NCT00625846__exc"
    assert fixed.criterion_count == 29


# --- the draw -------------------------------------------------------------------------------------


def test_the_draw_is_deterministic_and_has_five_distinct_calls_with_the_fixed_one_last() -> None:
    calls = world()
    first = pilot.draw_pilot(calls, test_set_largest=29)
    again = pilot.draw_pilot(list(reversed(calls)), test_set_largest=29)
    assert first == again  # the pool is sorted, so the input's order does not matter
    assert len(first.calls) == 5 == len(set(first.calls))
    assert first.calls[-1] == first.fixed_call
    assert first.seed == 20261210 == pilot.PILOT_SEED
    other = pilot.draw_pilot(calls, test_set_largest=29, seed=20261211)
    assert other.calls[:-1] != first.calls[:-1]


def test_the_draw_never_takes_a_zero_criterion_call_or_one_over_the_largest_or_the_fixed_call() -> (
    None
):
    counts = {
        "trec-202103__NCT00030002__exc": 29,  # the fixed call (ties go to the lowest ID)
        "trec-202105__NCT00050001__exc": 29,
        "trec-202102__NCT00020003__inc": 141,
    }
    zero = [call.request_id for call in world() if call.request_id.startswith("trec-202101__")]
    counts.update(dict.fromkeys(zero, 0))
    calls = world(counts=counts)
    draw = pilot.draw_pilot(calls, test_set_largest=29)
    assert draw.fixed_call == "trec-202103__NCT00030002__exc"
    seeded = draw.calls[:-1]
    assert draw.fixed_call not in seeded
    assert all(0 < draw.criteria[request_id] <= 29 for request_id in draw.calls)
    pool = {call.request_id for call in pilot.pilot_pool(calls, 29)}
    assert set(seeded) <= pool and draw.fixed_call not in pool
    assert not pool & set(zero) and "trec-202102__NCT00020003__inc" not in pool


def test_the_draw_uses_the_position_loop_not_random_sample() -> None:
    """The same positions ``bakeoff._positions`` draws over the sorted pool with ``Random(20261210)``."""
    import random

    calls = world()
    pool = pilot.pilot_pool(calls, 29)
    rng = random.Random(20261210)
    positions = bakeoff._positions(rng, len(pool), 4)
    draw = pilot.draw_pilot(calls, test_set_largest=29)
    assert draw.calls[:-1] == tuple(pool[position].request_id for position in positions)


def test_a_pool_too_small_to_draw_four_from_is_an_error_not_a_short_draw() -> None:
    few = world(
        patients=1, trials_per_patient=2
    )  # 4 calls, one of them the fixed call: a pool of 3
    with pytest.raises(bakeoff.BakeoffError, match="asked for 4 distinct draws from 3"):
        pilot.draw_pilot(few, test_set_largest=29)


def a_picking_rig(tmp_path: Path) -> Rig:
    rig = make_rig(tmp_path, pair=None)
    counts = {
        "trec-202103__NCT00030002__exc": 29,
        "trec-202102__NCT00020003__inc": 141,
        "trec-202101__NCT00010001__inc": 0,
    }
    rig.runner.all_calls = lambda: world(trials_per_patient=4, counts=counts)
    rig.runner.pilot_path = tmp_path / "settings" / "pilot.toml"
    rig.runner.pilot_path.parent.mkdir()
    return rig


def test_pick_pilot_writes_a_file_that_validates_round_trips_and_prints_ids_and_counts(
    tmp_path: Path,
) -> None:
    rig = a_picking_rig(tmp_path)
    assert rig.runner.pick_pilot() == cli.EXIT_OK
    path = rig.runner.pilot_path
    text = path.read_text(encoding="utf-8")
    settings = load_settings(path)
    assert settings.pilot is not None
    draw = pilot.draw_pilot(rig.runner.all_calls(), test_set_largest=29)
    assert settings.pilot.calls == draw.calls and settings.pilot.fixed_call == draw.fixed_call
    assert text == pilot.render_toml(draw, load_settings(rig.settings), TODAY)
    assert (settings.pilot.seed, settings.pilot.max_tokens, settings.pilot.test_set_largest) == (
        20261210,
        7500,
        29,
    )
    assert (settings.anthropic.model, settings.anthropic.effort, settings.anthropic.max_tokens) == (
        "claude-haiku-5-5",
        "medium",
        7500,
    )
    assert settings.ollama == load_settings(rig.settings).ollama  # copied from the skeleton's
    assert text.startswith("# Drawn by `pick-pilot` on 2026-12-08")
    assert "never redrawn" in text and "20261210" in text
    for request_id in draw.calls:  # each call carries its criterion count as a comment
        count = draw.criteria[request_id]
        noun = "criterion" if count == 1 else "criteria"
        assert f'"{request_id}",  # {count} {noun}' in text
    printed = "\n".join(rig.said)
    assert all(
        f"{request_id}: {draw.criteria[request_id]} " in printed for request_id in draw.calls
    )
    assert "(the fixed call)" in printed
    assert len([line for line in rig.said if "__NCT" in line and line.startswith("  ")]) == 5
    assert Settings.model_validate(tomllib.loads(text)) == settings  # round trip


def test_pick_pilot_refuses_when_the_file_exists_before_anything_is_read(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    rig = a_picking_rig(tmp_path)
    rig.runner.pilot_path.write_text("# his\n", encoding="utf-8")
    rig.settings.unlink()  # a read of the skeleton's settings would fail differently

    def forbidden() -> list[MatchingCall]:
        raise AssertionError("the draw's inputs were read before the existence check")

    rig.runner.all_calls = forbidden
    assert run_main(rig, "pick-pilot") == cli.EXIT_FAILED
    err = capsys.readouterr().err
    assert "already exists" in err and "never redrawn" in err and "Nothing was sent" in err
    assert rig.runner.pilot_path.read_text(encoding="utf-8") == "# his\n"


def test_pick_pilot_a_second_call_refuses_and_leaves_the_first_alone(tmp_path: Path) -> None:
    rig = a_picking_rig(tmp_path)
    rig.runner.pick_pilot()
    first = rig.runner.pilot_path.read_bytes()
    with pytest.raises(cli.SetupError, match="already exists"):
        rig.runner.pick_pilot()
    assert rig.runner.pilot_path.read_bytes() == first


def test_pick_pilot_never_writes_a_file_that_does_not_validate(tmp_path: Path) -> None:
    rig = a_picking_rig(tmp_path)
    rig.runner.all_calls = lambda: world(patients=1, trials_per_patient=2)  # a pool of 3
    with pytest.raises(bakeoff.BakeoffError):
        rig.runner.pick_pilot()
    assert not rig.runner.pilot_path.exists()


# --- the [pilot] settings -------------------------------------------------------------------------


def pilot_fields(**changes: Any) -> dict[str, Any]:
    return {
        "seed": 20261210,
        "fixed_call": FIXED,
        "test_set_largest": 29,
        "max_tokens": 7500,
        "calls": CALL_IDS,
        **changes,
    }


def test_the_pilot_settings_are_five_distinct_trec_calls_with_the_fixed_call_last() -> None:
    chosen = PilotSettings.model_validate(pilot_fields())
    assert chosen.calls == CALL_IDS
    bad: list[dict[str, Any]] = [
        pilot_fields(calls=CALL_IDS[:4]),  # four
        pilot_fields(calls=(*CALL_IDS, "trec-20211__NCT00000006__inc")),  # six
        pilot_fields(calls=(*CALL_IDS[:4], CALL_IDS[0])),  # a duplicate
        pilot_fields(calls=(CALL_IDS[4], *CALL_IDS[:4])),  # the fixed call first
        pilot_fields(calls=(*CALL_IDS[:4], "sigir-201410__NCT02097186__exc"), fixed_call="sigir-x"),
        pilot_fields(max_tokens=8000),
        pilot_fields(test_set_largest=0),
        pilot_fields(extra="no"),  # unknown keys are refused
    ]
    for fields in bad:
        with pytest.raises(ValidationError):
            PilotSettings.model_validate(fields)


# --- prices ---------------------------------------------------------------------------------------


def test_sonnet_and_opus_are_priced_at_the_batch_prices_of_2026_12_10() -> None:
    assert PRICES.rates("claude-sonnet-5-5", "batch").input == Decimal("1")
    assert PRICES.rates("claude-sonnet-5-5", "batch").output == Decimal("5")
    assert PRICES.rates("claude-opus-5-5", "batch").input == Decimal("2")
    assert PRICES.rates("claude-opus-5-5", "batch").output == Decimal("10")


# --- the Batch's own times ------------------------------------------------------------------------


def test_every_committed_collected_record_still_loads_without_the_new_fields() -> None:
    """Records collected before the Batch times existed (Phase 1's) load with both as None; every later one
    (the pilot's, the rehearsal's, the official runs') carries both."""
    found = sorted((ROOT / "benchmark/runs").rglob("batch-*.collected.json"))
    older = [path for path in found if path.parent.name == "skeleton-batch"]
    assert older  # Phase 1's skeleton Batch, at least
    for path in found:
        record = load(CollectedRecord, path.read_bytes())
        if path in older:
            assert record.batch_created_utc is None and record.batch_ended_utc is None
        else:
            assert record.batch_created_utc is not None and record.batch_ended_utc is not None
        assert dump(record) != b""


def test_a_collected_record_refuses_a_time_that_is_not_a_utc_second() -> None:
    fields: dict[str, Any] = {
        "n": 1,
        "batch_id": "msgbatch_1",
        "collected_utc": "2026-12-10T14:10:00Z",
        "succeeded": (),
        "resubmit": (),
        "no_reply": (),
        "rejected": (),
        "canceled": (),
    }
    assert CollectedRecord(**fields).batch_ended_utc is None
    with pytest.raises(ValidationError, match="batch_ended_utc"):
        CollectedRecord(**fields, batch_ended_utc="yesterday")
    CollectedRecord(**fields, batch_created_utc="2026-12-10T14:00:05Z")


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (datetime(2026, 12, 10, 14, 7, 35, 999999, tzinfo=UTC), "2026-12-10T14:07:35Z"),
        (datetime(2026, 12, 10, 14, 7, 35), "2026-12-10T14:07:35Z"),  # naive is read as UTC
        ("2026-12-10T14:07:35Z", "2026-12-10T14:07:35Z"),
        ("2026-12-10T08:07:35-06:00", "2026-12-10T14:07:35Z"),
        (None, None),
        ("not a time", None),
        (12345, None),
    ],
)
def test_the_batch_time_is_read_to_utc_seconds_or_not_recorded(
    value: Any, expected: str | None
) -> None:
    assert backends._batch_time(value) == expected


# --- building the fake runs the rules read --------------------------------------------------------


def fake_reading(
    arm: str,
    index: int,
    thinking: int,
    *,
    visible: int | None = None,
    cut: bool = False,
    problem: str | None = None,
) -> pilot.ReplyReading:
    criteria = CRITERIA[index]
    visible = criteria * 10 if visible is None else visible
    if cut:
        visible = 7500 - thinking
    output = thinking + visible
    model = pilot.MODELS[arm]
    cost = pricing.cost(PRICES.rates(model, "batch"), 1000, output)
    ok = problem is None
    return pilot.ReplyReading(
        request_id=CALL_IDS[index],
        criteria=criteria,
        outcome="reply" if ok else "no reply",
        problem=problem,
        input_tokens=1000 if ok else None,
        output_tokens=output if ok else None,
        thinking_tokens=thinking if ok else None,
        visible_tokens=visible if ok else None,
        stop_reason=("max_tokens" if cut else "end_turn") if ok else None,
        cut_off=cut,
        parse_outcome=("cut off" if cut else "ok") if ok else None,
        statuses=(("cut off" if cut else "ok"),) * criteria if ok else (),
        cost=cost if ok else None,
    )


def fake_run(
    arm: str,
    effort: str,
    thinking: Sequence[int] = (0, 0, 0, 0, 0),
    *,
    cuts: Sequence[int] = (),
    visible: dict[int, int] | None = None,
    complete: bool = True,
    problem_at: int | None = None,
) -> pilot.RunReading:
    visible = visible or {}
    replies = tuple(
        fake_reading(
            arm,
            index,
            thinking[index],
            visible=visible.get(index),
            cut=index in cuts,
            problem="a 'no reply' record" if index == problem_at else None,
        )
        for index in range(5)
    )
    problems = tuple(f"{r.request_id}: {r.problem}" for r in replies if r.problem)
    return pilot.RunReading(
        arm=arm,
        effort=effort,
        run_id=pilot.run_id_for(arm, effort),
        complete=complete,
        incomplete=None if complete else "it has no run folder: nothing was submitted",
        problems=problems,
        replies=replies,
        batch_ids=("msgbatch_x",),
        turnaround_seconds=(450,),
    )


def six_runs(
    *,
    high: dict[str, dict[str, Any]] | None = None,
    medium: dict[str, dict[str, Any]] | None = None,
) -> list[pilot.RunReading]:
    """The six runs in the pilot's order. ``high`` and ``medium`` map an arm to ``fake_run``'s keywords."""
    given = {"high": high or {}, "medium": medium or {}}
    return [
        fake_run(arm, effort, **given[effort].get(arm, {})) for arm, effort in pilot.PILOT_ORDER
    ]


OPUS_COUNTS = [1000, 2000]


def summarize(
    runs: Sequence[pilot.RunReading], counts: Sequence[int] = OPUS_COUNTS
) -> pilot.Summary:
    return pilot.summarize(runs, fixed_call=FIXED, prices=PRICES, opus_counts=counts)


# hand-computed: every arm thinks 0 tokens and writes 10 visible tokens a criterion (39 criteria in 5 calls):
#   1.5 x (305,851 x (0.05 + 1 + 2) + 1,094 x 10 x (0.25 + 5 + 10)) / 1e6
BASELINE = Decimal("1.649520825")


# --- Rule 1: the effort level ---------------------------------------------------------------------


def test_the_projection_scales_input_exactly_thinking_per_call_and_visible_per_criterion() -> None:
    summary = summarize(six_runs())
    high = next(level for level in summary.levels if level.effort == "high")
    assert high.projection == BASELINE
    haiku = next(a for a in summary.arms if (a.arm, a.effort) == ("haiku", "high"))
    assert haiku.visible_per_criterion == Decimal(10) and haiku.mean_thinking == Decimal(0)
    assert haiku.term == Decimal("1.5") * (
        Decimal(305851) * Decimal("0.05") + Decimal(1094) * 10 * Decimal("0.25")
    ) / Decimal(1_000_000)


def test_thinking_is_a_mean_per_call_and_visible_is_pooled_over_criteria() -> None:
    runs = six_runs(high={"haiku": {"thinking": (10, 20, 30, 40, 50), "visible": {0: 100, 4: 290}}})
    haiku = next(a for a in summarize(runs).arms if (a.arm, a.effort) == ("haiku", "high"))
    assert haiku.mean_thinking == Decimal(30)
    # visible: 100 + 20 + 30 + 40 + 290 = 480 over 39 criteria, pooled (not a mean of per-call ratios)
    assert haiku.visible_per_criterion == Decimal(480) / Decimal(39)
    assert haiku.total_thinking == 150 and haiku.total_visible == 480
    # the unscaled figure uses the pilot's own mean cost per call: printed, never the rule's
    level = next(lv for lv in summarize(runs).levels if lv.effort == "high")
    assert level.unscaled is not None and level.projection is not None
    assert level.unscaled != level.projection


def test_a_projection_of_exactly_the_cap_passes_and_a_hair_over_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    projection = next(lv for lv in summarize(six_runs()).levels if lv.effort == "high").projection
    assert projection == BASELINE
    monkeypatch.setattr(pilot, "LINE_2_CAP", BASELINE)
    assert summarize(six_runs()).chosen == "high"  # equal passes
    # a hair under: both levels fail (medium has the same figures here), so neither is chosen
    monkeypatch.setattr(pilot, "LINE_2_CAP", BASELINE - Decimal("0.000000001"))
    assert summarize(six_runs()).chosen is None


def test_the_unscaled_figure_is_printed_for_the_record_and_never_used(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Put the cap between the two figures: only the scaled projection decides."""
    runs = six_runs(high={arm: {"thinking": (5, 5, 5, 5, 5)} for arm in pilot.MODELS})
    level = next(lv for lv in summarize(runs).levels if lv.effort == "high")
    assert level.projection is not None and level.unscaled is not None
    assert level.projection != level.unscaled
    between = (level.projection + level.unscaled) / 2
    monkeypatch.setattr(pilot, "LINE_2_CAP", between)
    again = next(lv for lv in summarize(runs).levels if lv.effort == "high")
    assert again.passes == (level.projection <= between)
    assert again.passes != (
        level.unscaled <= between
    )  # the unscaled figure would have decided it the other way


def test_exactly_one_cut_off_passes_and_two_fail() -> None:
    one = six_runs(high={"sonnet": {"cuts": (0,)}})
    assert summarize(one).chosen == "high"
    spread = six_runs(high={"haiku": {"cuts": (0,)}, "opus": {"cuts": (3,)}})
    summary = summarize(spread)
    high = next(level for level in summary.levels if level.effort == "high")
    assert high.cut_offs == 2 and not high.passes
    assert "2 of 15 replies are cut off (at most 1 may be)" in high.reasons[0]
    assert summary.chosen == "medium"


def test_high_failing_picks_medium_and_both_failing_picks_none() -> None:
    heavy = {arm: {"thinking": (6000,) * 5} for arm in pilot.MODELS}  # projection far over $13
    only_high_heavy = summarize(six_runs(high=heavy))
    assert only_high_heavy.chosen == "medium"
    high = next(level for level in only_high_heavy.levels if level.effort == "high")
    assert high.projection is not None and high.projection > Decimal("13.00")
    assert "line 2's projection" in high.reasons[0]
    both = summarize(six_runs(high=heavy, medium=heavy))
    assert both.chosen is None and both.max_tokens is None and both.extra is None
    assert any("neither level passes" in line for line in pilot.lines(both))
    assert any("planning/03 §4.2" in line for line in pilot.lines(both))


def test_high_is_chosen_when_both_pass_and_low_is_never_a_choice() -> None:
    summary = summarize(six_runs())
    assert summary.chosen == "high"
    assert [level.effort for level in summary.levels] == ["high", "medium"]
    assert "low" not in pilot.EFFORTS


def test_a_level_with_a_reply_that_is_not_assessable_is_not_chosen_and_goes_to_him() -> None:
    runs = six_runs(high={"opus": {"problem_at": 2}})
    summary = summarize(runs)
    high = next(level for level in summary.levels if level.effort == "high")
    assert not high.assessable and not high.passes and high.projection is None
    medium = next(level for level in summary.levels if level.effort == "medium")
    assert medium.passes  # medium would pass, and still is not chosen: the rule stops at high
    assert summary.chosen is None and summary.max_tokens is None and summary.extra is None
    assert any("high is not assessable" in reason for reason in summary.needs_him)
    printed = pilot.lines(summary)
    assert any("high is not assessable, so the rule stops there" in line for line in printed)
    assert not any("neither level passes" in line for line in printed)
    assert any(line.startswith("FOR HIM:") for line in printed)


def test_high_failing_and_medium_not_assessable_chooses_nothing() -> None:
    heavy = {arm: {"thinking": (6000,) * 5} for arm in pilot.MODELS}  # high fails on its projection
    summary = summarize(six_runs(high=heavy, medium={"haiku": {"problem_at": 0}}))
    high = next(level for level in summary.levels if level.effort == "high")
    assert high.assessable and not high.passes
    assert summary.chosen is None
    assert any(
        "medium is not assessable, so the rule stops there" in line for line in pilot.lines(summary)
    )


def test_a_run_that_is_not_complete_makes_its_level_not_assessable() -> None:
    summary = summarize(six_runs(medium={"sonnet": {"complete": False}}))
    medium = next(level for level in summary.levels if level.effort == "medium")
    assert not medium.assessable and summary.chosen == "high"
    assert not summary.all_complete


# --- Rule 2: max_tokens ---------------------------------------------------------------------------


def test_max_tokens_rounds_up_to_the_next_500_from_1_5_times_the_larger_figure() -> None:
    # T = 3000 (a call other than the fixed one), V29 = 1001 (the fixed call, thinking 100): T + V29 = 4001;
    # every output is smaller, so 1.5 x 4001 = 6001.5 -> 6500
    runs = six_runs(
        high={
            "sonnet": {"thinking": (3000, 0, 0, 0, 100), "visible": {4: 1001}},
        }
    )
    result = summarize(runs).max_tokens
    assert result is not None
    assert (result.thinking_largest, result.visible_largest_29, result.output_largest) == (
        3000,
        1001,
        3010,
    )
    assert result.unrounded == Decimal("6001.5") and result.max_tokens == 6500


def test_a_cut_off_reply_raises_l_so_it_still_counts() -> None:
    # a reply that ran to 7,500 (cut off, visible part unknown): L = 7500 wins, 1.5 x 7500 = 11250 -> 11500
    runs = six_runs(high={"haiku": {"thinking": (40, 0, 0, 0, 0), "cuts": (0,)}})
    summary = summarize(runs)
    assert summary.chosen == "high"  # one cut-off is allowed
    result = summary.max_tokens
    assert result is not None and result.output_largest == 7500
    assert result.unrounded == Decimal("11250") and result.max_tokens == 11500


@pytest.mark.parametrize(
    ("amount", "rounded"),
    [("0", 0), ("1", 500), ("499.9", 500), ("500", 500), ("500.01", 1000), ("6001.5", 6500)],
)
def test_round_up_is_decimal_and_goes_to_the_next_multiple_of_500(
    amount: str, rounded: int
) -> None:
    assert pilot.round_up(Decimal(amount)) == rounded


def test_max_tokens_uses_the_chosen_levels_replies_only() -> None:
    # medium thinks a great deal, high does not: high is chosen, so medium's thinking never enters Rule 2
    runs = six_runs(medium={"opus": {"thinking": (2000,) * 5}})
    result = summarize(runs).max_tokens
    assert result is not None and result.thinking_largest == 0


def test_the_opus_batchs_worst_case_is_printed_with_max_tokens() -> None:
    runs = six_runs(high={"sonnet": {"thinking": (3000, 0, 0, 0, 100), "visible": {4: 1001}}})
    result = summarize(runs, [1000, 2000]).max_tokens
    assert result is not None and result.max_tokens == 6500
    # (padded 1000 + padded 2000) x $2 / 1e6 + 2 calls x 6,500 x $10 / 1e6
    assert spend.padded_input(1000) == 1150 and spend.padded_input(2000) == 2200
    assert result.opus_worst_case == Decimal("0.1367")
    assert any("true worst case at 6500: $0.14" in line for line in pilot.lines(summarize(runs)))


def test_the_opus_worst_case_on_the_real_counts_agrees_with_the_docs_figure() -> None:
    """IMPLEMENTATION doc finding 9: about $0.68 of input plus $0.0021 a token of max_tokens."""
    counts = pilot.load_test_counts(ROOT / pilot.COUNTS_PATH)[OPUS]
    rates = PRICES.rates(OPUS, "batch")
    at_6000 = pilot.opus_worst_case(counts, 6000, rates)
    assert Decimal("13.2") < at_6000 < Decimal("13.4")  # the doc: $13.28
    at_8000 = pilot.opus_worst_case(counts, 8000, rates)
    assert Decimal("17.4") < at_8000 < Decimal("17.6")  # the doc: $17.48
    assert at_8000 - at_6000 == Decimal(210) * 2000 * Decimal(10) / Decimal(1_000_000)


# --- Rule 3: the extra Haiku runs -----------------------------------------------------------------


def test_the_extra_runs_are_four_then_one_then_none(monkeypatch: pytest.MonkeyPatch) -> None:
    base = summarize(six_runs())
    haiku = next(a for a in base.arms if (a.arm, a.effort) == ("haiku", "high"))
    assert haiku.term is not None
    one = haiku.term
    cases = [
        (BASELINE + 4 * one, 4),  # exactly four fit: equal passes
        (BASELINE + 4 * one - Decimal("0.000000001"), 1),
        (BASELINE + one, 1),  # exactly one fits
        (BASELINE + one - Decimal("0.000000001"), 0),
        (BASELINE, 0),
    ]
    for cap, count in cases:
        monkeypatch.setattr(pilot, "LINE_2_CAP", cap)
        summary = summarize(six_runs())
        assert summary.chosen == "high"
        assert summary.extra is not None
        assert summary.extra.count == count, cap
        assert summary.extra.one == one and summary.extra.room == cap - BASELINE


def test_the_extra_runs_function_on_its_own() -> None:
    assert pilot.extra_runs(Decimal("5"), Decimal("1")).count == 4
    assert pilot.extra_runs(Decimal("9"), Decimal("1")).count == 4  # room 4.00, four at 1.00 each
    assert pilot.extra_runs(Decimal("9.5"), Decimal("1")).count == 1
    assert pilot.extra_runs(Decimal("12"), Decimal("1")).count == 1
    assert pilot.extra_runs(Decimal("12.5"), Decimal("1")).count == 0


def test_the_summary_must_be_given_the_six_runs_in_the_pilots_order() -> None:
    runs = six_runs()
    with pytest.raises(pilot.PilotError, match="in the pilot's order"):
        summarize(list(reversed(runs)))


# --- reading real-shaped saved replies ------------------------------------------------------------


def pilot_message(
    model: str,
    *,
    text: str = "{}",
    thinking: Any = 0,
    output: int = 100,
    stop: str = "end_turn",
    details: bool = True,
) -> dict[str, Any]:
    message = anthropic_message(text, stop)
    usage: dict[str, Any] = {"input_tokens": 1000, "output_tokens": output}
    if details:
        usage["output_tokens_details"] = {"thinking_tokens": thinking}
    return {**message, "model": model, "usage": usage}


def pilot_calls(count: int = 5) -> list[MatchingCall]:
    calls = []
    for index, request_id in enumerate(CALL_IDS[:count]):
        kind = "exclusion" if request_id.endswith("__exc") else "inclusion"
        nct = request_id.split("__")[1]
        calls.append(replace(a_call(nct, kind), criterion_count=CRITERIA[index]))
    return calls


def request_for(call: MatchingCall, model: str, effort: str) -> RequestRecord:
    body = anthropic_body(call, model=model, effort=effort, max_tokens=7500)
    return RequestRecord(
        request_id=call.request_id,
        patient_id=call.patient_id,
        nct_id=call.nct_id,
        kind=call.kind,
        criterion_count=call.criterion_count,
        backend="anthropic-batch",
        body=body,
        body_sha256=body_sha256(body),
    )


def reply_for(call: MatchingCall, model: str, message: dict[str, Any], batch: str) -> ReplyRecord:
    base = provenance("anthropic-batch", requested_model=model, answering_model=model)
    assert base.anthropic is not None
    part = base.anthropic.model_copy(update={"batch_id": batch})
    return ReplyRecord(
        request_id=call.request_id,
        outcome="reply",
        reply=message,
        provenance=base.model_copy(update={"anthropic": part}),
    )


def no_reply_for(call: MatchingCall, model: str, batch: str) -> ReplyRecord:
    base = provenance("anthropic-batch", requested_model=model, answering_model=None)
    assert base.anthropic is not None
    part = base.anthropic.model_copy(update={"batch_id": batch})
    return ReplyRecord(
        request_id=call.request_id,
        outcome="no reply",
        reply=None,
        provenance=base.model_copy(update={"anthropic": part}),
    )


def good_text(call: MatchingCall) -> str:
    label = "not excluded" if call.kind == "exclusion" else "included"
    return full_reply(call.criterion_count, label)


def write_pilot_run(
    runs_base: Path,
    ledger_path: Path,
    arm: str,
    effort: str,
    *,
    collect: bool = True,
    replies: int = 5,
    charge: bool = True,
    thinking: Sequence[Any] = (0, 0, 0, 0, 0),
    outputs: Sequence[int] | None = None,
    stops: Sequence[str] = ("end_turn",) * 5,
    no_reply_at: int | None = None,
    details: bool = True,
    texts: Sequence[str] | None = None,
    pin: tuple[str, str, int] | None = None,
) -> Path:
    """A pilot run's folder as ``pilot-submit`` and ``pilot-collect`` leave it, in ``runs_base``."""
    run_id = pilot.run_id_for(arm, effort)
    model = pilot.MODELS[arm]
    batch = f"msgbatch_{run_id}"
    directory = runs_base / run_id
    directory.mkdir(parents=True)
    calls = pilot_calls()
    model_p, effort_p, max_p = pin or (model, effort, 7500)
    store.write_once(
        directory / "run.json",
        dump(
            RunRecord(
                backend="anthropic-batch",
                settings=AnthropicSettings.model_validate(
                    {"model": model_p, "effort": effort_p, "max_tokens": max_p}
                ),
                prompt_version="matching-v1",
                prompt_sha256="0" * 64,
                inputs={"trec2021-queries": HEX},
                created_utc="2026-12-10T14:00:00Z",
            )
        ),
    )
    store.write_once(
        directory / "batch-1.json",
        dump(
            BatchRecord(
                n=1,
                batch_id=batch,
                request_ids=tuple(call.request_id for call in calls),
                created_utc="2026-12-10T14:00:05Z",
            )
        ),
    )
    outputs = outputs or [thinking_value(t) + CRITERIA[i] * 10 for i, t in enumerate(thinking)]
    for index, call in enumerate(calls):
        store.save_request(directory, request_for(call, model, effort))
        if index >= replies:
            continue
        if index == no_reply_at:
            store.save_reply(directory, no_reply_for(call, model, batch))
            continue
        message = pilot_message(
            model,
            text=texts[index] if texts else good_text(call),
            thinking=thinking[index],
            output=outputs[index],
            stop=stops[index],
            details=details,
        )
        store.save_reply(directory, reply_for(call, model, message, batch))
    if collect:
        store.write_once(
            directory / "batch-1.collected.json",
            dump(
                CollectedRecord(
                    n=1,
                    batch_id=batch,
                    collected_utc="2026-12-10T14:10:00Z",
                    succeeded=tuple(c.request_id for c in calls[:replies]),
                    resubmit=(),
                    no_reply=(),
                    rejected=(),
                    canceled=(),
                    batch_created_utc="2026-12-10T14:00:05Z",
                    batch_ended_utc="2026-12-10T14:07:35Z",
                )
            ),
        )
    if charge:
        ledger.append_charge(
            ledger_path,
            day=TODAY,
            provider="anthropic",
            line="1",
            amount=Decimal("0.01"),
            source="runner, billed usage",
            note=f"run {run_id}; 5 billed replies, 5000 input and 500 output tokens; batch {batch}",
        )
    return directory


def thinking_value(value: Any) -> int:
    return value if isinstance(value, int) and not isinstance(value, bool) else 0


def test_a_saved_reply_is_read_for_its_tokens_its_stop_its_parse_and_its_cost(
    tmp_path: Path,
) -> None:
    rig = make_rig(tmp_path)
    write_pilot_run(
        rig.runner.runs_base,
        rig.ledger_file,
        "sonnet",
        "high",
        thinking=(300, 0, 5, 0, 1200),
        outputs=[360, 40, 60, 80, 1490],
        stops=("end_turn", "end_turn", "end_turn", "end_turn", "max_tokens"),
    )
    prices = pricing.load_prices(rig.runner.prices_path, today=TODAY)
    directory = rig.runner.runs_base / "pilot-sonnet-high"
    first = pilot.read_reply(directory, CALL_IDS[0], prices)
    assert (first.input_tokens, first.output_tokens, first.thinking_tokens) == (1000, 360, 300)
    assert first.visible_tokens == 60 and first.criteria == 1 and first.cut_off is False
    assert first.parse_outcome == "ok" and first.parsed_in_full and first.statuses == ("ok",)
    # $1 in and $5 out a million tokens: (1000 x 1 + 360 x 5) / 1e6, unrounded
    assert first.cost == Decimal("0.0028")
    last = pilot.read_reply(directory, FIXED, prices)
    assert last.cut_off is True and last.stop_reason == "max_tokens"
    assert last.parse_outcome == "cut off" and last.failure_kinds == ("cut off",)
    assert not last.parsed_in_full and last.visible_tokens == 290


def test_thinking_absent_makes_the_reply_not_assessable_and_zero_is_a_real_number(
    tmp_path: Path,
) -> None:
    rig = make_rig(tmp_path)
    base = tmp_path / "runs"
    prices = pricing.load_prices(rig.runner.prices_path, today=TODAY)
    write_pilot_run(
        base, rig.ledger_file, "haiku", "medium", details=False
    )  # no usage detail at all
    absent = pilot.read_reply(base / "pilot-haiku-medium", CALL_IDS[0], prices)
    assert (
        not absent.assessable and absent.thinking_tokens is None and absent.visible_tokens is None
    )
    assert absent.problem is not None and "thinking_tokens" in absent.problem
    # a whole number zero is real: Haiku at medium sometimes thinks 0 tokens
    write_pilot_run(base, rig.ledger_file, "opus", "medium", thinking=(0, 0, 0, 0, 0))
    zero = pilot.read_reply(base / "pilot-opus-medium", CALL_IDS[0], prices)
    assert zero.assessable and zero.thinking_tokens == 0


@pytest.mark.parametrize("bad", [1.5, True, -3, None, "12"])
def test_every_kind_of_unreadable_thinking_count_is_a_problem(tmp_path: Path, bad: Any) -> None:
    rig = make_rig(tmp_path)
    prices = pricing.load_prices(rig.runner.prices_path, today=TODAY)
    write_pilot_run(
        rig.runner.runs_base, rig.ledger_file, "haiku", "medium", thinking=(bad, 0, 0, 0, 0)
    )
    reading = pilot.read_reply(rig.runner.runs_base / "pilot-haiku-medium", CALL_IDS[0], prices)
    assert reading.problem is not None and reading.thinking_tokens is None


def test_thinking_larger_than_the_output_is_a_problem_not_a_negative_visible(
    tmp_path: Path,
) -> None:
    rig = make_rig(tmp_path)
    prices = pricing.load_prices(rig.runner.prices_path, today=TODAY)
    write_pilot_run(
        rig.runner.runs_base,
        rig.ledger_file,
        "haiku",
        "medium",
        thinking=(500, 0, 0, 0, 0),
        outputs=[100, 30, 40, 50, 300],
    )
    reading = pilot.read_reply(rig.runner.runs_base / "pilot-haiku-medium", CALL_IDS[0], prices)
    assert reading.problem is not None and "exceed" in reading.problem


def test_a_no_reply_record_is_reported_and_makes_the_run_not_assessable(tmp_path: Path) -> None:
    rig = make_rig(tmp_path)
    prices = pricing.load_prices(rig.runner.prices_path, today=TODAY)
    write_pilot_run(rig.runner.runs_base, rig.ledger_file, "haiku", "medium", no_reply_at=2)
    run = pilot.read_run(
        rig.runner.runs_base, "haiku", "medium", CALL_IDS, ledger.read_rows(rig.ledger_file), prices
    )
    assert run.complete and not run.assessable  # complete: an answer or a "no reply" for every call
    assert any("a 'no reply' record" in problem for problem in run.problems)
    assert run.replies[2].outcome == "no reply"


def test_the_failure_kinds_of_a_call_are_named(tmp_path: Path) -> None:
    rig = make_rig(tmp_path)
    prices = pricing.load_prices(rig.runner.prices_path, today=TODAY)
    texts = [
        "no object at all",  # unparseable
        '{"0": ["r", [0], "wrong label"], "1": ["r", [0], "included"]}',  # invalid label
        '{"0": ["r", [0], "included"]}',  # criteria 1 and 2 missing
        full_reply(4, "included"),  # parsed in full
        full_reply(29, "not excluded"),  # parsed in full
    ]
    write_pilot_run(rig.runner.runs_base, rig.ledger_file, "haiku", "high", texts=texts)
    run = pilot.read_run(
        rig.runner.runs_base, "haiku", "high", CALL_IDS, ledger.read_rows(rig.ledger_file), prices
    )
    kinds = [reading.failure_kinds for reading in run.replies]
    assert kinds == [("unparseable",), ("invalid label",), ("missing",), (), ()]
    assert [reading.parsed_in_full for reading in run.replies] == [False, False, False, True, True]
    arm = pilot.arm_level(run, Decimal("0.05"), Decimal("0.25"))
    assert arm.parsed_in_full == 2 and dict(arm.failures) == {
        "unparseable": 1,
        "invalid label": 1,
        "missing": 1,
    }


def test_a_run_pinned_to_other_settings_is_not_assessable(tmp_path: Path) -> None:
    rig = make_rig(tmp_path)
    prices = pricing.load_prices(rig.runner.prices_path, today=TODAY)
    write_pilot_run(
        rig.runner.runs_base,
        rig.ledger_file,
        "haiku",
        "medium",
        pin=("claude-haiku-5-5", "high", 7500),
    )
    run = pilot.read_run(
        rig.runner.runs_base, "haiku", "medium", CALL_IDS, ledger.read_rows(rig.ledger_file), prices
    )
    assert not run.assessable and any("run.json pins" in problem for problem in run.problems)


def test_a_batch_turnaround_is_read_from_the_two_times_or_not_recorded(tmp_path: Path) -> None:
    rig = make_rig(tmp_path)
    prices = pricing.load_prices(rig.runner.prices_path, today=TODAY)
    write_pilot_run(rig.runner.runs_base, rig.ledger_file, "haiku", "medium")
    rows = ledger.read_rows(rig.ledger_file)
    run = pilot.read_run(rig.runner.runs_base, "haiku", "medium", CALL_IDS, rows, prices)
    assert run.turnaround_seconds == (450,)  # 14:00:05 to 14:07:35
    assert pilot._seconds_between(None, "2026-12-10T14:07:35Z") is None
    assert pilot._seconds_between("2026-12-10T14:00:05Z", None) is None
    assert pilot.lines(summarize(six_runs()))[2].endswith("turnaround 450 s")
    noted = fake_run("haiku", "medium")
    unrecorded = replace(noted, turnaround_seconds=(None,))
    assert pilot._turnaround(unrecorded) == "not recorded"
    assert pilot._turnaround(replace(noted, turnaround_seconds=())) == "not recorded"


# --- is a run complete? the order -----------------------------------------------------------------


def complete_before(rig: Rig, count: int) -> None:
    for arm, effort in pilot.PILOT_ORDER[:count]:
        write_pilot_run(rig.runner.runs_base, rig.ledger_file, arm, effort)


def a_pilot_rig(tmp_path: Path) -> Rig:
    rig = make_rig(tmp_path, pair=None)
    chosen = ",\n".join(f'  "{request_id}"' for request_id in CALL_IDS)
    rig.runner.pilot_path = tmp_path / "pilot.toml"
    rig.runner.pilot_path.write_text(
        settings_without_the_pair()
        + "\n[pilot]\nseed = 20261210\n"
        + f'fixed_call = "{FIXED}"\ntest_set_largest = 29\nmax_tokens = 7500\n'
        + f"calls = [\n{chosen},\n]\n",
        encoding="utf-8",
    )
    rig.runner.pilot_summary_out = tmp_path / "evidence" / "pilot-summary.json"
    rig.runner.token_counts_out = ROOT / pilot.COUNTS_PATH  # the committed counts, whatever the cwd
    return rig


def test_a_complete_run_has_a_collected_batch_five_replies_and_a_ledger_charge(
    tmp_path: Path,
) -> None:
    rig = make_rig(tmp_path)
    write_pilot_run(rig.runner.runs_base, rig.ledger_file, "haiku", "medium")
    directory = rig.runner.runs_base / "pilot-haiku-medium"
    rows = ledger.read_rows(rig.ledger_file)
    assert pilot.incomplete_reason(directory, CALL_IDS, rows) is None


@pytest.mark.parametrize(
    ("changes", "lacks"),
    [
        ({"collect": False}, "not collected"),
        ({"replies": 4}, "1 of its 5 calls have no reply record"),
        ({"charge": False}, "not named in a ledger charge row"),
    ],
)
def test_a_run_lacking_a_collect_a_reply_or_a_charge_is_not_complete(
    tmp_path: Path, changes: dict[str, Any], lacks: str
) -> None:
    rig = make_rig(tmp_path)
    write_pilot_run(rig.runner.runs_base, rig.ledger_file, "haiku", "medium", **changes)
    reason = pilot.incomplete_reason(
        rig.runner.runs_base / "pilot-haiku-medium", CALL_IDS, ledger.read_rows(rig.ledger_file)
    )
    assert reason is not None and lacks in reason


def test_a_missing_folder_is_not_complete(tmp_path: Path) -> None:
    rig = make_rig(tmp_path)
    reason = pilot.incomplete_reason(
        tmp_path / "nowhere", CALL_IDS, ledger.read_rows(rig.ledger_file)
    )
    assert reason is not None and "no run folder" in reason


def test_a_collected_batch_named_only_by_another_batchs_charge_is_uncharged(tmp_path: Path) -> None:
    """A charge row that names a different Batch ID does not count: the match is on the Batch's own ID."""
    rig = make_rig(tmp_path)
    write_pilot_run(rig.runner.runs_base, rig.ledger_file, "haiku", "medium", charge=False)
    ledger.append_charge(
        rig.ledger_file,
        day=TODAY,
        provider="anthropic",
        line="1",
        amount=Decimal("0.01"),
        source="runner, billed usage",
        note="run other; batch msgbatch_pilot-haiku-medium2",
    )
    reason = pilot.incomplete_reason(
        rig.runner.runs_base / "pilot-haiku-medium", CALL_IDS, ledger.read_rows(rig.ledger_file)
    )
    assert reason is not None and "ledger charge row" in reason


@pytest.mark.parametrize("position", range(1, 6))
@pytest.mark.parametrize("lacking", ["collect", "reply", "charge"])
def test_each_run_is_refused_when_the_run_before_it_lacks_a_collect_a_reply_or_a_charge(
    tmp_path: Path, position: int, lacking: str
) -> None:
    rig = a_pilot_rig(tmp_path)
    complete_before(rig, position - 1)
    changes: dict[str, dict[str, Any]] = {
        "collect": {"collect": False},
        "reply": {"replies": 3},
        "charge": {"charge": False},
    }
    previous_arm, previous_effort = pilot.PILOT_ORDER[position - 1]
    write_pilot_run(
        rig.runner.runs_base, rig.ledger_file, previous_arm, previous_effort, **changes[lacking]
    )
    arm, effort = pilot.PILOT_ORDER[position]
    with pytest.raises(pilot.PilotError) as caught:
        rig.runner.pilot_submit(arm, effort)
    message = str(caught.value)
    assert pilot.run_id_for(previous_arm, previous_effort) in message
    assert pilot.run_id_for(arm, effort) in message and "cheapest first" in message
    assert "Nothing was sent" in message
    assert rig.events == []  # before the key: no getpass, no client, no count, no yes
    assert (
        rig.client.batches.created == []
        and not (rig.runner.runs_base / pilot.run_id_for(arm, effort)).exists()
    )


def test_the_refusal_names_the_first_run_that_is_not_complete(tmp_path: Path) -> None:
    rig = a_pilot_rig(tmp_path)  # nothing has been run: haiku-medium is the first lacking
    with pytest.raises(
        pilot.PilotError, match=r"pilot-haiku-medium is not complete: it has no run folder"
    ):
        rig.runner.pilot_submit("opus", "high")
    assert rig.events == []


@pytest.mark.parametrize("position", range(0, 6))
def test_each_run_is_accepted_when_every_run_before_it_is_complete(
    tmp_path: Path, position: int
) -> None:
    rig = a_pilot_rig(tmp_path)
    complete_before(rig, position)
    arm, effort = pilot.PILOT_ORDER[position]
    assert rig.runner.pilot_submit(arm, effort) == cli.EXIT_OK
    assert rig.events[0] == "getpass"  # it got as far as asking for the key
    (created,) = rig.client.batches.created
    assert sorted(item["custom_id"] for item in created) == sorted(CALL_IDS)
    assert any(f"pilot-collect --arm {arm} --effort {effort}" in line for line in rig.said)


def test_a_run_that_is_itself_complete_says_nothing_to_send_and_asks_for_no_key(
    tmp_path: Path,
) -> None:
    rig = a_pilot_rig(tmp_path)
    complete_before(rig, 1)
    assert rig.runner.pilot_submit("haiku", "medium") == cli.EXIT_OK
    assert any("nothing to send" in line for line in rig.said)
    assert rig.events == [] and rig.client.batches.created == []


def test_the_order_check_runs_after_the_key_variable_refusal_and_before_the_key(
    tmp_path: Path,
) -> None:
    rig = a_pilot_rig(tmp_path)
    rig.runner.environ = {"ANTHROPIC_API_KEY": ""}
    with pytest.raises(spend.SpendRefused, match="ANTHROPIC_API_KEY"):
        rig.runner.pilot_submit("sonnet", "medium")
    assert rig.events == []


def test_pilot_submit_refuses_a_file_without_a_pilot_section_and_a_bad_arm(tmp_path: Path) -> None:
    rig = make_rig(tmp_path, pair=None)
    with pytest.raises(cli.SetupError, match=r"has no \[pilot\]"):
        rig.runner.pilot_submit("haiku", "medium", rig.settings)
    with pytest.raises(pilot.PilotError, match="--arm is one of"):
        pilot.run_id_for("gemini", "medium")
    with pytest.raises(pilot.PilotError, match="--effort is one of"):
        pilot.run_id_for("haiku", "low")
    assert rig.events == []


# --- pilot-submit and pilot-collect against fakes -------------------------------------------------


def test_a_second_pilot_submit_names_pilot_collect_and_asks_for_no_key(tmp_path: Path) -> None:
    rig = a_pilot_rig(tmp_path)
    assert rig.runner.pilot_submit("haiku", "medium") == cli.EXIT_OK
    events = list(rig.events)
    with pytest.raises(backends.OpenBatch) as caught:
        rig.runner.pilot_submit("haiku", "medium")
    assert "run pilot-collect --arm haiku --effort medium first" in str(caught.value)
    assert "batch-collect" not in str(caught.value)
    assert rig.events == events and len(rig.client.batches.created) == 1


@pytest.mark.parametrize(("arm", "effort"), pilot.PILOT_ORDER)
def test_the_pinned_settings_and_the_request_carry_the_arms_model_the_level_and_7500(
    tmp_path: Path, arm: str, effort: str
) -> None:
    rig = a_pilot_rig(tmp_path / arm / effort)
    complete_before(rig, pilot.PILOT_ORDER.index((arm, effort)))
    rig.runner.pilot_submit(arm, effort)
    directory = rig.run_dir(pilot.run_id_for(arm, effort))
    pinned = load(RunRecord, (directory / "run.json").read_bytes())
    assert pinned.backend == "anthropic-batch"
    assert isinstance(pinned.settings, AnthropicSettings)
    assert (pinned.settings.model, pinned.settings.effort, pinned.settings.max_tokens) == (
        pilot.MODELS[arm],
        effort,
        7500,
    )
    (created,) = rig.client.batches.created
    for item in created:
        params = item["params"]
        assert params["model"] == pilot.MODELS[arm] and params["max_tokens"] == 7500
        assert params["output_config"] == {"effort": effort}
    # the five calls, in the file's order, are the Batch's requests
    assert [item["custom_id"] for item in created] == list(CALL_IDS)
    assert len(list(directory.glob("*.request.json"))) == 5


def test_a_pilot_call_that_is_not_a_trec_2021_patients_is_refused_before_the_key(
    tmp_path: Path,
) -> None:
    rig = a_pilot_rig(tmp_path)
    rig.runner.trec_ids = lambda: frozenset({"trec-99999"})  # the fake calls' patient is not one
    with pytest.raises(Refused, match="not a TREC 2021 patient"):
        rig.runner.pilot_submit("haiku", "medium")
    assert rig.events == [] and rig.client.batches.created == []


def collect_all(rig: Rig, arm: str, effort: str, **message: Any) -> None:
    model = pilot.MODELS[arm]
    rig.client.batches.status = "ended"
    rig.client.batches.result_items = [
        succeeded(request_id, pilot_message(model, thinking=0, output=50, **message))
        for request_id in reversed(CALL_IDS)  # any order
    ]
    rig.runner.pilot_collect(arm, effort)


@pytest.mark.parametrize(
    ("arm", "effort"), [("haiku", "medium"), ("sonnet", "high"), ("opus", "medium")]
)
def test_pilot_collect_saves_the_replies_the_batch_times_and_charges_line_1(
    tmp_path: Path, arm: str, effort: str
) -> None:
    rig = a_pilot_rig(tmp_path / arm)
    complete_before(rig, pilot.PILOT_ORDER.index((arm, effort)))
    before = len(rig.charges())
    rig.runner.pilot_submit(arm, effort)
    collect_all(rig, arm, effort)
    run_id = pilot.run_id_for(arm, effort)
    directory = rig.run_dir(run_id)
    assert sorted(store.saved_replies(directory)) == sorted(CALL_IDS)
    collected = load(CollectedRecord, (directory / "batch-1.collected.json").read_bytes())
    assert collected.batch_created_utc == "2026-12-10T14:00:05Z"
    assert collected.batch_ended_utc == "2026-12-10T14:07:35Z"
    charges = rig.charges()
    assert len(charges) == before + 1
    charge = charges[-1]
    assert (
        charge.line == "1" and f"run {run_id}" in charge.note and "batch msgbatch_1" in charge.note
    )
    assert "5 billed replies" in charge.note
    # the charge is at the Batch price of this arm's model: 5 x (1,000 in, 50 out)
    rates = PRICES.rates(pilot.MODELS[arm], "batch")
    assert charge.amount == pricing.round_up_to_cent(5 * pricing.cost(rates, 1000, 50))
    assert rig.events[-1] != "create"  # collecting sends nothing paid


def test_a_collected_pilot_batch_is_complete_for_the_next_runs_order_check(tmp_path: Path) -> None:
    rig = a_pilot_rig(tmp_path)
    rig.runner.pilot_submit("haiku", "medium")
    collect_all(rig, "haiku", "medium")
    rows = ledger.read_rows(rig.ledger_file)
    assert pilot.incomplete_reason(rig.run_dir("pilot-haiku-medium"), CALL_IDS, rows) is None
    pilot.refuse_out_of_order(rig.runner.runs_base, "haiku", "high", CALL_IDS, rows)  # no error


def test_pilot_collect_charges_a_collected_batch_once(tmp_path: Path) -> None:
    rig = a_pilot_rig(tmp_path)
    rig.runner.pilot_submit("haiku", "medium")
    collect_all(rig, "haiku", "medium")
    rig.runner.pilot_collect("haiku", "medium")  # nothing open: nothing to collect
    assert len(rig.charges()) == 1


def test_a_batch_not_yet_ended_writes_nothing(tmp_path: Path) -> None:
    rig = a_pilot_rig(tmp_path)
    rig.runner.pilot_submit("haiku", "medium")
    assert rig.runner.pilot_collect("haiku", "medium") == cli.EXIT_OK
    assert store.saved_replies(rig.run_dir("pilot-haiku-medium")) == set()
    assert list(rig.run_dir("pilot-haiku-medium").glob("*.collected.json")) == []


def test_line_1_is_checked_by_the_worst_case_for_a_pilot_batch(tmp_path: Path) -> None:
    """Opus at 7,500 tokens: 5 x ((1,000 x 1.05 + 100) x $2 + 7,500 x $10) / 1e6 = $0.3865."""
    rig = a_pilot_rig(tmp_path)
    complete_before(rig, 4)  # haiku x2, sonnet x2 are done (their charges are $0.01 each)
    rig.runner.pilot_submit("opus", "medium")
    worst = [line for line in rig.said if line.startswith("Worst case")]
    assert worst and "$0.3865" in worst[0]
    assert any("Line 1's check is the true worst case" in line for line in rig.said)
    assert not any("Expected cost" in line for line in rig.said)


def test_a_pilot_batch_over_line_1s_room_is_refused_before_the_yes(tmp_path: Path) -> None:
    rig = a_pilot_rig(tmp_path)
    complete_before(rig, 4)
    ledger.append_charge(
        rig.ledger_file,
        day=TODAY,
        provider="anthropic",
        line="1",
        amount=Decimal("1.00"),
        source="runner",
        note="earlier pilot batches ran near their caps",
    )  # line 1's room is now $0.21, under Opus's $0.3863 worst case
    with pytest.raises(spend.SpendRefused, match="over line 1's room"):
        rig.runner.pilot_submit("opus", "medium")
    assert rig.client.batches.created == []
    assert not any(event.startswith("ask:Type yes") for event in rig.events)


# --- pilot-summary --------------------------------------------------------------------------------


def write_six(rig: Rig, **changes: dict[str, Any]) -> None:
    for arm, effort in pilot.PILOT_ORDER:
        write_pilot_run(
            rig.runner.runs_base,
            rig.ledger_file,
            arm,
            effort,
            thinking=(100,) * 5,
            **changes.get(pilot.run_id_for(arm, effort), {}),
        )


def test_pilot_summary_without_write_only_prints_and_asks_for_no_key(tmp_path: Path) -> None:
    rig = a_pilot_rig(tmp_path)
    complete_before(rig, 2)
    assert rig.runner.pilot_summary(write=False) == cli.EXIT_OK
    printed = "\n".join(rig.said)
    assert (
        "pilot-haiku-medium: 5 replies" in printed
        and "pilot-opus-high: 0 replies; NOT ASSESSABLE" in printed
    )
    assert "chosen: none" in printed and not rig.runner.pilot_summary_out.exists()
    assert rig.events == []  # no getpass, no client, no count
    assert rig.client.sent == [] and rig.client.batches.created == []


def test_pilot_summary_prints_counts_tokens_costs_and_ids_never_a_reply_or_a_prompt(
    tmp_path: Path,
) -> None:
    rig = a_pilot_rig(tmp_path)
    write_six(rig)
    rig.runner.pilot_summary(write=False)
    printed = "\n".join(rig.said)
    assert "SYSTEM" not in printed and "USER" not in printed and "a reason" not in printed
    assert "Rule 1" in printed and "Rule 2" in printed and "Rule 3" in printed
    assert "chosen: high" in printed and "turnaround 450 s" in printed
    for needed in (
        "cut off",
        "parsed in full",
        "mean thinking",
        "visible per criterion",
        "mean cost per call",
    ):
        assert needed in printed


def test_write_is_refused_until_all_six_runs_are_complete_and_writes_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    rig = a_pilot_rig(tmp_path)
    complete_before(rig, 5)
    assert (
        run_main(rig, "pilot-summary", "--write", "--settings", str(rig.runner.pilot_path))
        == cli.EXIT_FAILED
    )
    err = capsys.readouterr().err
    assert "--write is refused" in err and "pilot-opus-high" in err and "Nothing was written" in err
    assert not rig.runner.pilot_summary_out.exists()


def test_write_makes_the_json_once_with_every_figure_and_the_pilot_files_hash(
    tmp_path: Path,
) -> None:
    rig = a_pilot_rig(tmp_path)
    write_six(rig)
    assert rig.runner.pilot_summary(write=True) == cli.EXIT_OK
    out = rig.runner.pilot_summary_out
    text = out.read_text(encoding="utf-8")
    document = json.loads(text)
    assert text == json.dumps(document, sort_keys=True, indent=2) + "\n"  # sorted keys
    assert (
        document["pilot_toml_sha256"]
        == hashlib.sha256(rig.runner.pilot_path.read_bytes()).hexdigest()
    )
    assert document["calls"] == list(CALL_IDS)
    assert [run["run_id"] for run in document["runs"]] == [
        pilot.run_id_for(arm, effort) for arm, effort in pilot.PILOT_ORDER
    ]
    assert document["runs"][0]["batch_ids"] == ["msgbatch_pilot-haiku-medium"]
    assert all(len(run["replies"]) == 5 for run in document["runs"])
    first = document["runs"][0]["replies"][0]
    assert (
        first["thinking_tokens"] == 100
        and first["visible_tokens"] == 10
        and first["cost"] is not None
    )
    assert isinstance(first["cost"], str)  # Decimals are strings
    assert document["rule_1"]["chosen"] == "high"
    # T = 100, V29 = 290, L = 100 + 290 = 390: 1.5 x 390 = 585 -> 1000
    assert document["rule_2"]["max_tokens"] == 1000
    assert (
        document["rule_2"]["thinking_largest_T"],
        document["rule_2"]["visible_largest_29_V29"],
    ) == (100, 290)
    assert document["rule_3"]["extra_haiku_runs"] == 4
    assert document["constants"]["test_input_tokens"] == 305851
    printed = "\n".join(rig.said)
    assert "| run | replies | cut off |" in printed and "pilot-summary: wrote" in printed
    assert out.stat().st_mode & 0o222 == 0  # written through store.write_once: read-only


def test_write_is_refused_when_the_file_exists_and_leaves_it_alone(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    rig = a_pilot_rig(tmp_path)
    write_six(rig)
    rig.runner.pilot_summary(write=True)
    first = rig.runner.pilot_summary_out.read_bytes()
    assert (
        run_main(rig, "pilot-summary", "--write", "--settings", str(rig.runner.pilot_path))
        == cli.EXIT_FAILED
    )
    assert "already exists" in capsys.readouterr().err
    assert rig.runner.pilot_summary_out.read_bytes() == first


def test_a_summary_with_an_unassessable_level_still_writes_when_all_six_are_complete(
    tmp_path: Path,
) -> None:
    """Complete is not assessable: a 'no reply' is a complete run, and the JSON says it goes to him."""
    rig = a_pilot_rig(tmp_path)
    write_six(rig, **{"pilot-opus-high": {"no_reply_at": 1}})
    assert rig.runner.pilot_summary(write=True) == cli.EXIT_OK
    document = json.loads(rig.runner.pilot_summary_out.read_text(encoding="utf-8"))
    assert document["rule_1"]["chosen"] is None and document["rule_1"]["needs_him"]
    assert document["rule_2"] is None and document["rule_3"] is None


def test_a_file_without_a_pilot_section_is_refused_by_the_summary_too(tmp_path: Path) -> None:
    rig = make_rig(tmp_path, pair=None)
    with pytest.raises(cli.SetupError, match=r"has no \[pilot\]"):
        rig.runner.pilot_summary(write=False, settings=rig.settings)


# --- exit codes -----------------------------------------------------------------------------------


def test_a_pilot_refusal_exits_1_says_refused_and_nothing_was_sent(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    rig = a_pilot_rig(tmp_path)
    code = run_main(
        rig,
        "pilot-submit",
        "--arm",
        "sonnet",
        "--effort",
        "high",
        "--settings",
        str(rig.runner.pilot_path),
    )
    err = capsys.readouterr().err
    assert code == cli.EXIT_FAILED
    assert err.startswith("REFUSED:") and "Nothing was sent." in err and "Traceback" not in err
    assert rig.events == []


def test_the_skeletons_commands_are_still_there_and_the_parser_takes_the_new_ones(
    tmp_path: Path,
) -> None:
    rig = make_rig(tmp_path)
    assert run_main(rig, "batch-submit", "--run", "r1") == cli.EXIT_OK
    assert rig.client.batches.created and rig.events[0] == "getpass"
    with pytest.raises(SystemExit):
        cli.main(["pilot-submit", "--arm", "gemini", "--effort", "high"], runner=rig.runner)
    with pytest.raises(SystemExit):
        cli.main(["pilot-submit", "--arm", "haiku", "--effort", "low"], runner=rig.runner)
    with pytest.raises(SystemExit):
        cli.main(["pilot-submit", "--arm", "haiku"], runner=rig.runner)
