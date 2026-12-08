"""The results writer: the converter, one figure's shape, the two documents, the page, and the goldens.

``instrument/results.py`` is the shape every published figure is written in, so these tests pin it hard: a
**golden file** built from the made-up three-patient set with every path filled (``tests/golden/results-
constructed.json``) and a second with every optional block ``null`` and one primary absent (``results-
bare.json``), each compared byte for byte; the key set pinned at every depth; the converter's rules one by
one; byte-determinism, in a second interpreter with another ``PYTHONHASHSEED`` too; and a scan of everything
written for a time, a path, a host or a commit.

**Regenerating the goldens** is a deliberate, reviewed act, never automatic. After a deliberate change to the
writer, run::

    uv run --no-sync python -m tests.results_fixtures

and read the diff of both files before committing them. The inputs are constructed in
``tests/results_fixtures.py``; nothing here reads the label file or a note (``test_score.py`` reads the real
committed files).

Mutation checks recorded in the Phase 1.5 IMPLEMENTATION doc §14a.
"""

from __future__ import annotations

import dataclasses
import enum
import functools
import inspect
import json
import os
import subprocess
import sys
from collections import OrderedDict
from collections.abc import Mapping
from datetime import date
from decimal import Decimal, localcontext
from fractions import Fraction
from pathlib import Path
from types import MappingProxyType
from typing import Any

import pytest

from nightingale_coxcomb.instrument import results
from nightingale_coxcomb.instrument.analysis import ArmFigures, Evidence
from nightingale_coxcomb.instrument.comparisons import (
    GPT4,
    KNOWN_IDS,
    OPEN_BASE,
    OPEN_FINE_TUNED,
    TEACHER,
    Comparisons,
)
from nightingale_coxcomb.instrument.costs import ClaudeCost, Cost, OneTimeCost
from nightingale_coxcomb.instrument.exclusions import Applied
from nightingale_coxcomb.instrument.intervals import (
    ALPHA_95,
    ALPHA_PRIMARY,
    Interval,
    PairedInterval,
    interval,
    make_redraws,
)
from nightingale_coxcomb.instrument.results import (
    ArmResult,
    Identities,
    ResultsError,
    figure,
    page_bytes,
    paired_figure,
    reference_bytes,
    results_bytes,
    serialize,
)
from nightingale_coxcomb.score import first_difference
from tests import results_fixtures as fx
from tests.results_fixtures import ALL, BARE, GOLDEN_BARE, GOLDEN_FULL, ROOT
from tests.test_architecture import imports

Json = dict[str, Any]


def load(body: bytes) -> Json:
    loaded = json.loads(body)
    assert isinstance(loaded, dict)
    return loaded


@functools.cache
def _full_bytes() -> bytes:
    return fx.golden_full()


@functools.cache
def _bare_bytes() -> bytes:
    return fx.golden_bare()


def full_doc() -> Json:
    """The full golden's content as the writer builds it now, parsed afresh on every call (a test may change
    what it gets). The committed file is held to the same bytes by one test; every other test of content
    reads this, so each is sensitive to the writer on its own."""
    return load(_full_bytes())


def bare_doc() -> Json:
    return load(_bare_bytes())


def same_bytes(found: bytes, expected: bytes, name: str) -> None:
    """Assert byte equality, naming the first differing line instead of printing 60 KB."""
    assert found == expected, (
        f"{name} differs, first at line {first_difference(expected, found)}; if the change is deliberate, "
        "regenerate with `uv run --no-sync python -m tests.results_fixtures` and read the diff"
    )


# --- the converter ----------------------------------------------------------------------------------


def test_serialize_is_sorted_two_space_utf8_with_one_trailing_newline() -> None:
    body = serialize({"b": [1, 2], "a": {"z": None, "c": "caf\u00e9 \u2192"}})
    assert body == (
        b'{\n  "a": {\n    "c": "caf\xc3\xa9 \xe2\x86\x92",\n    "z": null\n  },\n'
        b'  "b": [\n    1,\n    2\n  ]\n}\n'
    )
    assert body.endswith(b"}\n") and not body.endswith(b"\n\n")
    assert not body.startswith(b"\xef\xbb\xbf")  # no byte-order mark


def test_keys_are_sorted_whatever_the_order_given() -> None:
    assert serialize({"b": 1, "a": 2, "c": {"y": 1, "x": 2}}) == serialize(
        {"c": {"x": 2, "y": 1}, "a": 2, "b": 1}
    )


def test_a_float_is_rounded_to_six_places() -> None:
    assert results.FLOAT_PLACES == 6
    assert serialize({"x": 0.8341014}) == b'{\n  "x": 0.834101\n}\n'
    assert serialize({"x": 2 / 3}) == b'{\n  "x": 0.666667\n}\n'
    assert serialize({"x": 0.9999996}) == b'{\n  "x": 1.0\n}\n'
    assert serialize({"x": 0.1 + 0.2}) == b'{\n  "x": 0.3\n}\n'


def test_negative_zero_is_written_as_zero() -> None:
    """A tiny negative rounds to -0.0, which json writes as "-0.0": the sign of a zero is never a byte."""
    assert round(-1e-9, 6) == 0 and str(round(-1e-9, 6)) == "-0.0"  # the case, built on this Python
    assert serialize({"a": -0.0, "b": -1e-9, "c": 1e-9}) == (
        b'{\n  "a": 0.0,\n  "b": 0.0,\n  "c": 0.0\n}\n'
    )
    difference = PairedInterval(1, 1, 1, 1, -1e-10, ALPHA_95, -1e-10, 1e-10, 0)
    written = serialize(paired_figure(difference))
    assert b"-0.0" not in written
    assert load(written)["value"] == 0.0
    assert load(written)["interval"] == {"high": 0.0, "level": 0.95, "low": 0.0}


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), -float("inf")])
def test_a_non_finite_number_is_refused_naming_the_key_path(bad: float) -> None:
    with pytest.raises(
        ResultsError, match=r"\$\.results\.gpt-4\.figures\[1\]: not a finite number"
    ):
        serialize({"results": {"gpt-4": {"figures": [1.0, bad]}}})


def test_a_bool_stays_a_bool_and_is_never_an_int() -> None:
    assert serialize({"f": False, "i": 1, "t": True, "z": 0}) == (
        b'{\n  "f": false,\n  "i": 1,\n  "t": true,\n  "z": 0\n}\n'
    )


def test_none_is_null_a_tuple_is_a_list_and_a_read_only_mapping_is_a_dict() -> None:
    assert serialize(MappingProxyType({"n": None, "t": (1, (2, 3))})) == serialize(
        {"n": None, "t": [1, [2, 3]]}
    )


class Color(enum.IntEnum):
    RED = 1


@dataclasses.dataclass
class Plain:
    x: int = 1


@pytest.mark.parametrize(
    ("bad", "name"),
    [
        ({1, 2}, "set"),
        (frozenset({1}), "frozenset"),
        (Fraction(1, 2), "Fraction"),
        (date(2026, 12, 8), "date"),
        (Path("x"), "PosixPath"),
        (b"bytes", "bytes"),
        (1 + 2j, "complex"),
        (Color.RED, "Color"),
        (Plain(), "Plain"),
        (OrderedDict(a=1), "OrderedDict"),
        (object(), "object"),
    ],
)
def test_a_value_of_a_type_the_converter_does_not_know_is_refused_by_name(
    bad: object, name: str
) -> None:
    with pytest.raises(
        ResultsError, match=rf"\$\.where\[0\]: a value of type {name} cannot be written"
    ):
        serialize({"where": [bad]})


def test_a_key_that_is_not_a_string_and_a_string_that_is_not_unicode_are_refused() -> None:
    with pytest.raises(ResultsError, match=r"\$\.a: a key of type int, not a string"):
        serialize({"a": {1: "x"}})
    with pytest.raises(ResultsError, match=r"\$\.a\.b: a string that is not valid Unicode"):
        serialize({"a": {"b": "\ud800"}})


def test_a_decimal_is_a_string_never_a_number() -> None:
    assert serialize({"d": Decimal("0.00012345678905")}) == b'{\n  "d": "0.00012345678905"\n}\n'
    assert serialize({"d": Decimal("5E-6")}) == b'{\n  "d": "0.000005"\n}\n'  # no exponent
    assert serialize({"d": Decimal("-0")}) == b'{\n  "d": "0"\n}\n'
    for bad in (Decimal("NaN"), Decimal("Infinity")):
        with pytest.raises(ResultsError, match=r"\$\.d: not a finite amount"):
            serialize({"d": bad})


# --- the cost and time blocks -----------------------------------------------------------------------


def cost_block(total: str, per_judgment: str, per_1000: str) -> Json:
    """The ``cost.batch`` block written for these three amounts (the standard block is the same)."""
    cost = Cost(Decimal(total), Decimal(per_judgment), Decimal(per_1000), 3, 18)
    base = fx.constructed((GPT4,))
    arm = ArmResult(base.results[GPT4].figures, cost=ClaudeCost(batch=cost, standard=cost))
    body = results_bytes(
        base.identities, base.applied, base.redraws, {GPT4: arm}, base.floor, base.comparisons
    )
    written = load(body)["results"][GPT4]["cost"]
    assert written["batch"] == written["standard"]
    block: Json = written["batch"]
    return block


def test_a_cost_is_written_as_strings_the_total_exact_and_the_rest_to_ten_places() -> None:
    block = cost_block("1.50", "0.0001058333333333", "0.1058333333333333")
    assert block == {
        "calls": 3,
        "n": 18,
        "per_1000": "0.1058333333",
        "per_judgment": "0.0001058333",
        "total": "1.5",
    }
    assert results.DECIMAL_PLACES == 10
    assert all(isinstance(block[key], str) for key in ("total", "per_judgment", "per_1000"))


def test_per_judgment_rounds_half_to_even_not_half_up() -> None:
    """...25 stays ...2 (half-up would give ...3); ...15 goes to ...2; ...35 to ...4: round-half-even."""
    for value, expected in (
        ("0.00000000025", "0.0000000002"),
        ("0.00000000015", "0.0000000002"),
        ("0.00000000035", "0.0000000004"),
        ("0.00000000045", "0.0000000004"),
    ):
        assert cost_block("1", value, value)["per_judgment"] == expected


def test_a_cost_of_forty_two_digits_is_exact_whatever_the_ambient_context() -> None:
    big = "123456789012345678901234567890.123456789012"
    block = cost_block(big, big, big)
    assert block["total"] == big
    assert block["per_judgment"] == "123456789012345678901234567890.1234567890"
    base = fx.constructed((GPT4,))
    cost = Cost(Decimal(big), Decimal("0.0000123456789012345"), Decimal(big), 2, 18)
    arm = ArmResult(base.results[GPT4].figures, cost=ClaudeCost(cost, cost))

    def written() -> bytes:
        return results_bytes(
            base.identities, base.applied, base.redraws, {GPT4: arm}, base.floor, base.comparisons
        )

    normal = written()
    with localcontext() as ambient:
        ambient.prec = 5
        assert written() == normal


def test_a_cost_that_cannot_be_quantized_or_is_not_finite_is_refused_naming_the_field() -> None:
    base = fx.constructed((GPT4,))
    figures = base.results[GPT4].figures
    for bad in (Decimal("NaN"), Decimal("Infinity")):
        cost = Cost(Decimal(1), bad, Decimal(1), 3, 18)
        arm = ArmResult(figures, cost=ClaudeCost(cost, cost))
        with pytest.raises(ResultsError, match=r"results\.gpt-4\.cost\.batch\.per_judgment"):
            results_bytes(
                base.identities,
                base.applied,
                base.redraws,
                {GPT4: arm},
                base.floor,
                base.comparisons,
            )
    huge = (
        Decimal(10) ** 60
    )  # 61 digits: more than the 50 the context holds once 10 places are added
    cost = Cost(Decimal(1), huge, Decimal(1), 3, 18)
    arm = ArmResult(figures, cost=ClaudeCost(cost, cost))
    with pytest.raises(ResultsError, match=r"results\.gpt-4\.cost\.batch\.per_judgment"):
        results_bytes(
            base.identities, base.applied, base.redraws, {GPT4: arm}, base.floor, base.comparisons
        )


def test_a_local_time_and_a_batch_time_are_written_and_nothing_per_call_for_a_batch() -> None:
    doc = load(fx.golden_full())["results"]
    assert doc[OPEN_BASE]["time"] == {
        "calls": 4,
        "device": "made-up laptop",
        "kind": "local",
        "load_seconds": 4.0,
        "n": 18,
        "per_call_seconds": 1.875,
        "per_judgment_seconds": 0.416667,
        "total_seconds": 7.5,
    }
    sonnet = doc["claude-sonnet-5-5"]["time"]
    assert sonnet == {"batch_seconds": [3600.0, 1800.5], "kind": "batch"}


def test_one_time_costs_are_labelled_amounts_and_a_total_and_never_divided() -> None:
    block = load(fx.golden_full())["results"][OPEN_FINE_TUNED]["one_time_costs"]
    assert block == {
        "items": [
            {"label": "made-up teacher answers", "usd": "2.4"},
            {"label": "made-up training run", "usd": "1.1"},
        ],
        "total_usd": "3.5",
    }


def test_a_result_with_a_cost_or_time_of_the_wrong_type_is_refused() -> None:
    figures = fx.constructed((GPT4,)).results[GPT4].figures
    one_cost = Cost(Decimal(1), Decimal(1), Decimal(1), 1, 1)
    with pytest.raises(ResultsError, match="cost must be a ClaudeCost"):
        ArmResult(figures, cost=one_cost)  # type: ignore[arg-type]
    with pytest.raises(ResultsError, match="time must be a LocalTime or a BatchTime"):
        ArmResult(figures, time=1.5)  # type: ignore[arg-type]
    with pytest.raises(ResultsError, match="one-time costs must be OneTimeCosts"):
        ArmResult(figures, one_time_costs=[OneTimeCost("x", Decimal(1))])  # type: ignore[arg-type]
    with pytest.raises(ResultsError, match="figures must be an ArmFigures"):
        ArmResult("figures")  # type: ignore[arg-type]


# --- one figure --------------------------------------------------------------------------------------


def test_a_figure_with_an_estimate_and_an_interval_has_its_five_keys() -> None:
    written = figure(Interval(886, 1015, 0.8729064039, ALPHA_95, 0.8341014, 0.9065778, 0))
    assert written == {
        "count": 886,
        "of": 1015,
        "value": 0.8729064039,
        "interval": {"level": 1 - ALPHA_95, "low": 0.8341014, "high": 0.9065778},
        "left_out": 0,
    }
    assert load(serialize(written)) == {
        "count": 886,
        "interval": {"high": 0.906578, "level": 0.95, "low": 0.834101},
        "left_out": 0,
        "of": 1015,
        "value": 0.872906,
    }


def test_a_figure_with_nothing_predicted_has_a_null_value_and_a_null_interval_and_its_left_out_count() -> (
    None
):
    written = load(serialize(figure(Interval(0, 0, None, ALPHA_95, None, None, 10_000))))
    assert written == {"count": 0, "interval": None, "left_out": 10_000, "of": 0, "value": None}


def test_a_figure_with_more_than_500_redraws_left_out_writes_its_value_and_no_interval() -> None:
    """From the real interval code: one patient holds every denominator, so ~30% of re-draws are empty."""
    redraws = fx.constructed((GPT4,)).redraws
    thin = interval({"p1": (0, 0), "p2": (0, 0), "p3": (1, 2)}, redraws, ALPHA_95)
    assert thin.left_out > 500 and thin.estimate == 0.5 and thin.low is None
    written = load(serialize(figure(thin)))
    assert written["value"] == 0.5
    assert written["interval"] is None
    assert written["left_out"] == thin.left_out
    assert (written["count"], written["of"]) == (1, 2)


def test_an_interval_with_one_end_and_not_the_other_is_refused() -> None:
    with pytest.raises(ResultsError, match="one end and not the other"):
        figure(Interval(1, 2, 0.5, ALPHA_95, 0.1, None, 0))


def test_the_primaries_level_is_written_as_98_3() -> None:
    written = load(serialize(figure(Interval(1, 2, 0.5, ALPHA_PRIMARY, 0.1, 0.9, 0))))
    assert written["interval"]["level"] == 0.983333


def test_a_paired_figure_carries_both_arms_counts_by_the_shapes_own_names() -> None:
    written = paired_figure(PairedInterval(3, 4, 2, 4, 0.25, ALPHA_PRIMARY, -0.1, 0.5, 7))
    assert set(written) == {
        "numerator_a",
        "denominator_a",
        "numerator_b",
        "denominator_b",
        "value",
        "interval",
        "left_out",
    }
    assert (written["numerator_a"], written["denominator_a"]) == (3, 4)
    assert (written["numerator_b"], written["denominator_b"]) == (2, 4)
    assert written["left_out"] == 7
    empty = paired_figure(PairedInterval(0, 0, 1, 2, None, ALPHA_95, None, None, 10_000))
    assert empty["value"] is None and empty["interval"] is None


# --- the two goldens ---------------------------------------------------------------------------------


def test_the_full_golden_matches_byte_for_byte() -> None:
    same_bytes(fx.golden_full(), GOLDEN_FULL.read_bytes(), "tests/golden/results-constructed.json")


def test_the_bare_golden_matches_byte_for_byte() -> None:
    same_bytes(fx.golden_bare(), GOLDEN_BARE.read_bytes(), "tests/golden/results-bare.json")


def test_the_full_golden_has_every_path_filled() -> None:
    doc = full_doc()
    assert set(doc["results"]) == set(ALL) == set(KNOWN_IDS)
    assert doc["n"] == 18
    assert [(p["name"], p["missing"]) for p in doc["comparisons"]["primaries"]] == [
        ("P1", []),
        ("P2", []),
        ("P3", []),
    ]
    wordings = {p["result"]["wording"] for p in doc["comparisons"]["primaries"]}
    assert wordings == {
        "distinguishable on this benchmark",
        "not distinguishable on this benchmark",
    }
    assert len(doc["comparisons"]["secondaries"]) == 13
    assert doc["comparisons"]["teacher_rule"]["holds"] is True
    filled = {rid: arm for rid, arm in doc["results"].items() if arm["cost"] is not None}
    assert set(filled) == {"claude-opus-5-5", "claude-sonnet-5-5", "claude-haiku-5-5"}
    assert {rid for rid, arm in doc["results"].items() if arm["time"] is not None} == {
        "claude-sonnet-5-5",
        OPEN_BASE,
        OPEN_FINE_TUNED,
    }
    assert [rid for rid, arm in doc["results"].items() if arm["one_time_costs"]] == [
        OPEN_FINE_TUNED
    ]
    memo = doc["memorization"]
    # Longest runs 12 and 10 reach ten words; 9 does not; the fourth sampled note, p00, was not probed.
    assert (memo["probed"], memo["matched"], memo["not_probed"]) == (9, 2, ["p00"])
    unprobed = next(entry for entry in memo["entries"] if not entry["probed"])
    assert unprobed == {"longest_run": None, "matches": None, "patient_id": "p00", "probed": False}


def test_the_bare_golden_has_every_optional_block_null_and_one_primary_absent_and_named() -> None:
    doc = bare_doc()
    for rid, arm in doc["results"].items():
        assert (arm["cost"], arm["time"], arm["one_time_costs"]) == (None, None, None), rid
    assert doc["memorization"] is None
    assert doc["comparisons"]["teacher_rule"] is None
    by_name = {p["name"]: p for p in doc["comparisons"]["primaries"]}
    assert by_name["P2"]["result"] is None
    assert by_name["P2"]["missing"] == [OPEN_FINE_TUNED]
    assert by_name["P1"]["result"] is not None and by_name["P1"]["missing"] == []
    assert by_name["P3"]["result"] is not None and by_name["P3"]["missing"] == []


def test_an_absent_primary_always_names_what_is_missing_and_a_computed_one_never_does() -> None:
    for doc in (full_doc(), bare_doc()):
        for primary in doc["comparisons"]["primaries"]:
            assert (primary["result"] is None) == bool(primary["missing"]), primary["name"]


def test_every_figure_is_rounded_and_every_amount_a_string() -> None:
    def walk(value: object, path: str) -> None:
        if isinstance(value, float):
            assert round(value, 6) == value, path
        elif isinstance(value, dict):
            for key, item in value.items():
                walk(item, f"{path}.{key}")
        elif isinstance(value, list):
            for index, item in enumerate(value):
                walk(item, f"{path}[{index}]")

    for doc in (full_doc(), bare_doc()):
        walk(doc, "$")
        for arm in doc["results"].values():
            for block in (arm["cost"] or {}).values():
                assert all(
                    isinstance(block[key], str) for key in ("total", "per_judgment", "per_1000")
                )
    assert b"-0.0" not in fx.golden_full() + fx.golden_bare()


def test_gpt4_is_the_only_result_with_the_anchoring_caveat_and_the_references_are_marked() -> None:
    results_doc = full_doc()["results"]
    assert {rid for rid, arm in results_doc.items() if arm["gpt4_anchoring"]} == {GPT4}
    assert {rid for rid, arm in results_doc.items() if arm["role"] == "reference"} == {
        GPT4,
        TEACHER,
    }
    assert {rid for rid, arm in results_doc.items() if arm["role"] == "arm"} == set(ALL) - {
        GPT4,
        TEACHER,
    }
    comparisons = full_doc()["comparisons"]
    every = [*comparisons["secondaries"], comparisons["teacher_rule"]["comparison"]]
    every += [p["result"]["comparison"] for p in comparisons["primaries"]]
    for comparison in every:
        assert comparison["gpt4_anchoring"] == (GPT4 in (comparison["a"], comparison["b"]))


def test_every_field_of_the_shapes_handed_in_is_written() -> None:
    doc = full_doc()
    arm_fields = {field.name for field in dataclasses.fields(ArmFigures)}
    for rid, arm in doc["results"].items():
        assert set(arm["figures"]) == arm_fields, rid
    assert {field.name for field in dataclasses.fields(Evidence)} == set(
        doc["results"][GPT4]["figures"]["evidence"]
    )
    assert {field.name for field in dataclasses.fields(Comparisons)} == set(doc["comparisons"])
    assert set(doc["results"][GPT4]) == {
        "role",
        "gpt4_anchoring",
        "figures",
        "cost",
        "time",
        "one_time_costs",
    }


def test_the_excluded_judgments_are_listed_sorted_by_annotation_id_with_the_lists_own_text() -> (
    None
):
    doc = full_doc()
    # The made-up list names 19 first and 18 second: the file must not follow the list's order.
    assert [e["annotation_id"] for e in doc["excluded"]] == [18, 19]
    assert doc["excluded"][0] == {
        "annotation_id": 18,
        "patient_id": "p3",
        "reason": "a made-up reason",
        "source": "made-up source A",
        "trial_id": "NCT90000018",
    }
    assert doc["inputs"]["exclusions"]["version"] == 3


# --- the key set, pinned at every depth ---------------------------------------------------------------

FIGURE_KEYS = {"count", "interval", "left_out", "of", "value"}
INTERVAL_KEYS = {"high", "level", "low"}
PAIRED_KEYS = {
    "denominator_a",
    "denominator_b",
    "interval",
    "left_out",
    "numerator_a",
    "numerator_b",
    "value",
}


def _interval_ok(block: object) -> bool:
    return block is None or (isinstance(block, dict) and set(block) == INTERVAL_KEYS)


def shape(value: object, prefix: tuple[str, ...] = ()) -> set[str]:
    """Every leaf path of a document. A dict with exactly a figure's keys (its interval null or exactly
    ``INTERVAL_KEYS``) collapses to ``<path> = figure``, one with a paired figure's to ``= paired``; a
    result ID and an instrument file name are written ``<id>`` and ``<file>``. A figure that lost or gained
    a key does not collapse, so its keys show up and the test fails."""
    here = " > ".join(prefix)
    if isinstance(value, dict):
        if set(value) == FIGURE_KEYS and _interval_ok(value["interval"]):
            return {f"{here} = figure"}
        if set(value) == PAIRED_KEYS and _interval_ok(value["interval"]):
            return {f"{here} = paired"}
        if not value:
            return {f"{here} = {{}}"}
        found: set[str] = set()
        for key, item in value.items():
            if prefix[:1] == ("results",) and len(prefix) == 1:
                key = "<id>"
            if prefix[:1] == ("instrument",) and len(prefix) == 1:
                key = "<file>"
            found |= shape(item, (*prefix, key))
        return found
    if isinstance(value, list):
        if not value:
            return {f"{here} = []"}
        found = set()
        for item in value:
            found |= shape(item, (*prefix, "[]"))
        return found
    return {here}


RESULTS_SHAPE = """
comparisons > before_run > alpha
comparisons > before_run > d
comparisons > before_run > k
comparisons > before_run > line_only
comparisons > before_run > n
comparisons > before_run > power
comparisons > before_run > with_power
comparisons > n
comparisons > primaries > [] > a
comparisons > primaries > [] > b
comparisons > primaries > [] > missing = []
comparisons > primaries > [] > name
comparisons > primaries > [] > result > comparison > a
comparisons > primaries > [] > result > comparison > b
comparisons > primaries > [] > result > comparison > difference = paired
comparisons > primaries > [] > result > comparison > gpt4_anchoring
comparisons > primaries > [] > result > detectable > d
comparisons > primaries > [] > result > detectable > k
comparisons > primaries > [] > result > detectable > line_only
comparisons > primaries > [] > result > detectable > with_power
comparisons > primaries > [] > result > jointly_parsed > a = figure
comparisons > primaries > [] > result > jointly_parsed > b = figure
comparisons > primaries > [] > result > jointly_parsed > n
comparisons > primaries > [] > result > wording
comparisons > secondaries > [] > a
comparisons > secondaries > [] > b
comparisons > secondaries > [] > difference = paired
comparisons > secondaries > [] > gpt4_anchoring
comparisons > teacher_rule > comparison > a
comparisons > teacher_rule > comparison > b
comparisons > teacher_rule > comparison > difference = paired
comparisons > teacher_rule > comparison > gpt4_anchoring
comparisons > teacher_rule > holds
excluded > [] > annotation_id
excluded > [] > patient_id
excluded > [] > reason
excluded > [] > source
excluded > [] > trial_id
floor = figure
inputs > exclusions > sha256
inputs > exclusions > version
inputs > labels > id
inputs > labels > revision
inputs > labels > sha256
instrument > <file>
memorization > entries > [] > longest_run
memorization > entries > [] > matches
memorization > entries > [] > patient_id
memorization > entries > [] > probed
memorization > matched
memorization > not_probed > []
memorization > probed
n
redraws > count
redraws > patients
redraws > seed
results > <id> > cost
results > <id> > cost > batch > calls
results > <id> > cost > batch > n
results > <id> > cost > batch > per_1000
results > <id> > cost > batch > per_judgment
results > <id> > cost > batch > total
results > <id> > cost > standard > calls
results > <id> > cost > standard > n
results > <id> > cost > standard > per_1000
results > <id> > cost > standard > per_judgment
results > <id> > cost > standard > total
results > <id> > figures > accuracy = figure
results > <id> > figures > confusion > exclusion > cells > [] > []
results > <id> > figures > confusion > exclusion > columns > []
results > <id> > figures > confusion > exclusion > rows > []
results > <id> > figures > confusion > inclusion > cells > [] > []
results > <id> > figures > confusion > inclusion > columns > []
results > <id> > figures > confusion > inclusion > rows > []
results > <id> > figures > evidence > precision = figure
results > <id> > figures > evidence > recall = figure
results > <id> > figures > evidence > rows
results > <id> > figures > exclusion = figure
results > <id> > figures > inclusion = figure
results > <id> > figures > n
results > <id> > figures > nei_recall = figure
results > <id> > figures > parsed_only = figure
results > <id> > figures > rates > cut off = figure
results > <id> > figures > rates > invalid label = figure
results > <id> > figures > rates > missing = figure
results > <id> > figures > rates > no reply = figure
results > <id> > figures > rates > refused = figure
results > <id> > figures > rates > unparseable = figure
results > <id> > figures > rates > wrong label = figure
results > <id> > figures > ruling_out_precision = figure
results > <id> > figures > ruling_out_recall = figure
results > <id> > gpt4_anchoring
results > <id> > one_time_costs
results > <id> > one_time_costs > items > [] > label
results > <id> > one_time_costs > items > [] > usd
results > <id> > one_time_costs > total_usd
results > <id> > role
results > <id> > time
results > <id> > time > batch_seconds > []
results > <id> > time > calls
results > <id> > time > device
results > <id> > time > kind
results > <id> > time > load_seconds
results > <id> > time > n
results > <id> > time > per_call_seconds
results > <id> > time > per_judgment_seconds
results > <id> > time > total_seconds
schema
""".strip().splitlines()


def test_the_results_key_set_is_pinned_at_every_depth() -> None:
    found = shape(full_doc())
    assert sorted(found) == sorted(RESULTS_SHAPE)
    assert len(RESULTS_SHAPE) == len(set(RESULTS_SHAPE))


def test_the_three_key_sets_a_figure_is_collapsed_by_are_what_figure_writes() -> None:
    written = load(serialize(figure(Interval(1, 2, 0.5, ALPHA_95, 0.1, 0.9, 0))))
    assert set(written) == FIGURE_KEYS and set(written["interval"]) == INTERVAL_KEYS
    assert set(paired_figure(PairedInterval(1, 2, 1, 2, 0.0, ALPHA_95, 0.0, 0.0, 0))) == PAIRED_KEYS


def test_a_key_renamed_or_dropped_at_any_depth_would_fail_the_pin() -> None:
    doc = full_doc()
    ends = doc["results"][GPT4]["figures"]["accuracy"]["interval"]
    ends["lo"] = ends.pop("low")
    assert sorted(shape(doc)) != sorted(RESULTS_SHAPE)
    doc = full_doc()
    del doc["comparisons"]["before_run"]["power"]
    assert sorted(shape(doc)) != sorted(RESULTS_SHAPE)


def test_the_bare_golden_differs_from_the_full_only_by_what_is_absent() -> None:
    bare = shape(bare_doc())
    assert bare - set(RESULTS_SHAPE) == {
        "comparisons > primaries > [] > missing > []",
        "comparisons > primaries > [] > result",
        "comparisons > teacher_rule",
        "memorization",
    }


# --- the reference file's extra and the page -----------------------------------------------------------


def test_only_the_reference_file_can_carry_as_published() -> None:
    assert "as_published" not in inspect.signature(results_bytes).parameters
    assert "as_published" in inspect.signature(reference_bytes).parameters
    base = fx.constructed((GPT4,))
    plain = load(
        results_bytes(
            base.identities, base.applied, base.redraws, base.results, base.floor, base.comparisons
        )
    )
    assert "as_published" not in plain
    assert "as_published" not in full_doc()
    assert "as_published" not in bare_doc()


def test_the_reference_file_holds_gpt4_alone_and_as_published_on_every_judgment() -> None:
    doc = load(fx.reference_constructed())
    assert set(doc["results"]) == {GPT4}
    assert doc["n"] == 18
    published = doc["as_published"]
    assert published["n"] == 20  # all of the label file's judgments, the two excluded ones included
    assert set(published) == {"n", "figures", "published", "matches_published"}
    assert published["published"] == {
        "accuracy": 0.873,
        "exclusion": 0.859,
        "inclusion": 0.899,
        "source": "planning/07 §1",
    }
    assert set(published["matches_published"]) == {"accuracy", "exclusion", "inclusion"}
    assert all(isinstance(flag, bool) for flag in published["matches_published"].values())
    assert set(published["figures"]) == set(doc["results"][GPT4]["figures"])
    # The reference's comparisons are `compare({"gpt-4": ...})`: three primaries absent, their IDs named.
    assert [(p["name"], p["result"]) for p in doc["comparisons"]["primaries"]] == [
        ("P1", None),
        ("P2", None),
        ("P3", None),
    ]
    assert [p["missing"] for p in doc["comparisons"]["primaries"]] == [
        [OPEN_BASE, "claude-haiku-5-5"],
        [OPEN_FINE_TUNED, OPEN_BASE],
        ["claude-opus-5-5", "claude-haiku-5-5"],
    ]
    assert doc["comparisons"]["secondaries"] == [] and doc["comparisons"]["teacher_rule"] is None


def test_as_published_built_on_the_scored_judgments_is_refused() -> None:
    base = fx.constructed((GPT4,))
    with pytest.raises(ResultsError, match="all 20 judgments, no exclusion applied; got 18"):
        reference_bytes(
            base.identities,
            base.applied,
            base.redraws,
            base.results,
            base.floor,
            base.comparisons,
            as_published=base.results[GPT4].figures,
        )


def test_the_reference_file_refuses_anything_but_gpt4() -> None:
    base = fx.constructed((GPT4, fx.OPUS))
    with pytest.raises(ResultsError, match="holds 'gpt-4' and nothing else"):
        reference_bytes(
            base.identities,
            base.applied,
            base.redraws,
            base.results,
            base.floor,
            base.comparisons,
            as_published=base.gpt4_all,
        )


def test_the_page_has_its_keys_and_its_two_gpt4_figures_equal_the_results_files() -> None:
    page = load(fx.page_constructed())
    assert set(page) == {
        "schema",
        "gpt4_all_judgments",
        "published_accuracy",
        "gpt4_after_exclusions",
        "labels",
        "instrument",
    }
    assert page["schema"] == "nightingale-coxcomb/page/v1"
    assert set(page["labels"]) == {"revision", "sha256"}
    assert set(page["gpt4_all_judgments"]) == FIGURE_KEYS == set(page["gpt4_after_exclusions"])
    assert set(page["instrument"]) == set(fx.INSTRUMENT)
    reference = load(fx.reference_constructed())
    assert page["gpt4_all_judgments"] == reference["as_published"]["figures"]["accuracy"]
    assert page["gpt4_after_exclusions"] == reference["results"][GPT4]["figures"]["accuracy"]
    assert page["labels"] == {"revision": fx.REVISION, "sha256": fx.LABELS_SHA}


def test_the_published_value_is_a_constant_with_its_source_named() -> None:
    assert results.PUBLISHED_GPT4_ACCURACY == 0.873
    assert results.PUBLISHED_SOURCE == "planning/07 §1"
    assert load(fx.page_constructed())["published_accuracy"] == 0.873
    # Written down, never computed: the constant is a literal, the same in a file built from any figures.
    other = load(fx.reference_constructed())["as_published"]["published"]
    assert other["accuracy"] == 0.873 and other["source"] == "planning/07 §1"


def test_the_page_refuses_figures_over_the_wrong_judgments() -> None:
    base = fx.constructed((GPT4,))
    scored = base.results[GPT4].figures
    with pytest.raises(ResultsError, match="needs GPT-4 on 20 judgments and on 18"):
        page_bytes(base.identities, base.applied, scored, scored)
    with pytest.raises(ResultsError, match="needs GPT-4 on 20 judgments and on 18"):
        page_bytes(base.identities, base.applied, base.gpt4_all, base.gpt4_all)


# --- inputs that do not fit --------------------------------------------------------------------------


def _write(base: fx.Constructed, **replace: Any) -> bytes:
    pieces: dict[str, Any] = {
        "identities": base.identities,
        "applied": base.applied,
        "redraws": base.redraws,
        "results": base.results,
        "floor": base.floor,
        "comparisons": base.comparisons,
    }
    pieces.update(replace)
    return results_bytes(**pieces)


def test_results_over_other_judgments_than_the_scored_ones_are_refused() -> None:
    base = fx.constructed(BARE)
    short = fx.constructed((GPT4,))
    with pytest.raises(ResultsError, match="the comparisons name"):
        _write(base, comparisons=short.comparisons)
    wide = dataclasses.replace(base.applied, kept=base.applied.kept[:-1])
    with pytest.raises(ResultsError, match="figures over 18 judgments, not the 17 scored"):
        _write(base, applied=wide)


def test_a_floor_over_the_wrong_number_of_judgments_is_refused() -> None:
    base = fx.constructed(BARE)
    wrong = Interval(1, 20, 0.05, ALPHA_95, 0.0, 0.1, 0)
    with pytest.raises(ResultsError, match="the floor is over 20 judgments, not the 18 scored"):
        _write(base, floor=wrong)


def test_comparisons_over_other_results_than_the_ones_handed_in_are_refused() -> None:
    every = fx.constructed(ALL)
    fewer = fx.constructed(BARE)
    with pytest.raises(
        ResultsError, match=r"P2: the comparisons name \[\] as missing, the results lack"
    ):
        _write(fewer, comparisons=every.comparisons)
    with pytest.raises(ResultsError, match=r"P2: the comparisons name \['open-fine-tuned'\]"):
        _write(every, comparisons=fewer.comparisons)
    without_rule = dataclasses.replace(every.comparisons, teacher_rule=None)
    with pytest.raises(ResultsError, match="the teacher rule is present exactly when"):
        _write(every, comparisons=without_rule)
    third = fx.constructed((fx.OPUS, fx.HAIKU, GPT4))
    only_two = {rid: arm for rid, arm in third.results.items() if rid != fx.OPUS}
    with pytest.raises(ResultsError, match="the comparisons name"):
        _write(third, results=only_two)


def test_comparisons_whose_counts_are_not_the_results_figures_are_refused() -> None:
    """The same IDs are not enough: a comparison built from another scoring is refused by its counts.

    Added at Opus's step 4b review, 2026-12-08: the presence checks above let through comparisons built from a
    different scoring of the same arms at the same N.
    """
    base = fx.constructed(BARE)
    opus, sonnet, gpt4 = (base.results[rid].figures.accuracy for rid in (fx.OPUS, fx.SONNET, GPT4))
    assert (opus.numerator, gpt4.numerator) != (sonnet.numerator, sonnet.numerator)
    as_sonnet = ArmResult(base.results[fx.SONNET].figures)
    with pytest.raises(
        ResultsError,
        match=r"P3: claude-opus-5-5 is 18 of 18 in the comparison, but its accuracy is 16 of 18",
    ):
        _write(base, results={**base.results, fx.OPUS: as_sonnet})
    # GPT-4 sits in the secondaries only, so the secondaries are checked too.
    with pytest.raises(
        ResultsError, match=r"secondary claude-opus-5-5 against gpt-4: gpt-4 is 14 of"
    ):
        _write(base, results={**base.results, GPT4: as_sonnet})


def test_redraws_over_other_patients_than_the_scored_judgments_are_refused() -> None:
    """Added at Opus's step 4b review, 2026-12-08: every interval must be drawn over the scored patients."""
    base = fx.constructed(BARE)
    with pytest.raises(ResultsError, match=r"over 4 patients, .* over 3: not scored \['p4'\]"):
        _write(base, redraws=make_redraws(("p1", "p2", "p3", "p4")))
    with pytest.raises(
        ResultsError, match=r"over 2 patients, .* over 3: not scored \[\], not re-drawn \['p3'\]"
    ):
        _write(base, redraws=make_redraws(("p1", "p2")))


def test_an_unknown_result_id_and_no_results_are_refused() -> None:
    base = fx.constructed((GPT4,))
    with pytest.raises(ResultsError, match=r"unknown result IDs \['gpt-5'\]"):
        _write(base, results={"gpt-5": base.results[GPT4]})
    with pytest.raises(ResultsError, match="no results to write"):
        _write(base, results={})


def test_a_result_that_is_not_an_arm_result_is_refused() -> None:
    base = fx.constructed((GPT4,))
    with pytest.raises(ResultsError, match="gpt-4: not an ArmResult"):
        _write(base, results={GPT4: base.results[GPT4].figures})


def test_a_memorization_result_of_the_wrong_type_is_refused() -> None:
    base = fx.constructed((GPT4,))
    with pytest.raises(ResultsError, match="must be a ProbeSummary"):
        _write(base, memorization={"probed": 10})


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("labels_id", "", "label file's ID"),
        ("labels_revision", "abc", "revision must be 40 lowercase hex"),
        ("labels_revision", "AB" * 20, "revision must be 40 lowercase hex"),
        ("labels_sha256", "cd" * 31, "SHA-256 must be 64 lowercase hex"),
        ("instrument", {}, "non-empty mapping"),
        ("instrument", {"analysis.py": "0" * 64}, "not `instrument/<name>.py`"),
        ("instrument", {"instrument/a/b.py": "0" * 64}, "not `instrument/<name>.py`"),
        ("instrument", {"instrument/a.py": "xyz"}, "instrument/a.py: the SHA-256"),
    ],
)
def test_identities_refuse_what_is_not_a_hash_or_a_file_name(
    field: str, value: object, message: str
) -> None:
    good: dict[str, Any] = {
        "labels_id": "labels",
        "labels_revision": fx.REVISION,
        "labels_sha256": fx.LABELS_SHA,
        "instrument": fx.INSTRUMENT,
    }
    good[field] = value
    with pytest.raises(ResultsError, match=message):
        Identities(**good)


def test_identities_keep_a_sorted_read_only_copy_of_the_instrument_hashes() -> None:
    mine = {"instrument/b.py": "1" * 64, "instrument/a.py": "2" * 64}
    identities = Identities("labels", fx.REVISION, fx.LABELS_SHA, mine)
    mine["instrument/c.py"] = "3" * 64
    assert list(identities.instrument) == ["instrument/a.py", "instrument/b.py"]
    assert isinstance(identities.instrument, Mapping)
    with pytest.raises(TypeError):
        identities.instrument["instrument/d.py"] = "4" * 64  # type: ignore[index]


# --- byte-determinism ---------------------------------------------------------------------------------


def test_the_same_inputs_written_twice_give_identical_bytes() -> None:
    """Each build starts from nothing: the cache is cleared, so the scoring and the analysis run again."""
    for build in (fx.golden_full, fx.golden_bare, fx.reference_constructed, fx.page_constructed):
        fx.constructed.cache_clear()
        first = build()
        fx.constructed.cache_clear()
        assert build() == first, build.__name__


@pytest.mark.parametrize("seed", ["0", "12345"])
def test_another_hash_seed_in_another_interpreter_gives_identical_bytes(seed: str) -> None:
    """Set and dict order must not leak: the same bytes from a fresh process with a different hash seed."""
    done = subprocess.run(
        [sys.executable, "-m", "tests.results_fixtures", "--stdout", "full"],
        cwd=ROOT,
        env={**os.environ, "PYTHONHASHSEED": seed},
        capture_output=True,
        check=False,
    )
    assert done.returncode == 0, done.stderr[-400:]
    same_bytes(done.stdout, fx.golden_full(), f"the bytes built under PYTHONHASHSEED={seed}")


def test_the_same_figures_in_another_order_of_dict_construction_give_identical_bytes() -> None:
    base = fx.constructed(ALL)
    forward = _write(base)
    reversed_results = dict(reversed(list(base.results.items())))
    assert _write(base, results=reversed_results) == forward


# --- no time, path, host or commit -------------------------------------------------------------------


def test_the_written_files_carry_no_time_path_host_or_commit() -> None:
    for name, body in (
        ("full golden", fx.golden_full()),
        ("bare golden", fx.golden_bare()),
        ("reference", fx.reference_constructed()),
        ("page", fx.page_constructed()),
    ):
        assert fx.leaks(body, allowed_hex40=(fx.REVISION,)) == [], name


def test_the_scan_has_teeth() -> None:
    year = date.today().year
    for needle in (
        "/home/someone/repo",
        str(ROOT),
        "C:\\\\Users\\\\x",
        f"{year}-03-04",
        "2031-01-02T10:11:12Z",
        "10:11:12",
        "0123456789abcdef0123456789abcdef01234567",
        "commit",
    ):
        found = fx.leaks(serialize({"x": needle}))
        assert found, needle
    assert fx.leaks(serialize({"revision": fx.REVISION}), allowed_hex40=(fx.REVISION,)) == []
    assert fx.leaks(serialize({"revision": fx.REVISION}))  # not allowed: found
    assert fx.leaks(serialize({"timestamp": "x"})) and fx.leaks(serialize({"host": "x"}))


# --- the writer is pure ------------------------------------------------------------------------------


def test_results_py_imports_nothing_that_reads_a_file_a_clock_or_a_host() -> None:
    forbidden = {
        "pathlib",
        "os",
        "io",
        "shutil",
        "tempfile",
        "glob",
        "subprocess",
        "socket",
        "getpass",
        "platform",
        "time",
        "datetime",
        "random",
        "uuid",
        "urllib",
    }
    source = inspect.getsource(results)
    imported = {module.split(".")[0] for _, module in imports(source)}
    assert not imported & forbidden, sorted(imported & forbidden)
    for call in ("open(", ".read_text(", ".read_bytes(", ".write_text(", ".write_bytes("):
        assert call not in source, call


def test_the_applied_type_is_what_the_writer_reads_the_exclusions_from() -> None:
    assert {field.name for field in dataclasses.fields(Applied)} == {
        "kept",
        "excluded",
        "version",
        "sha256",
    }
