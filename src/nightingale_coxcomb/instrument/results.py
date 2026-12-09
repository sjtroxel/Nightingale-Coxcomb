"""The results JSON and the page's data: the one shape every published figure is written in.

Phase 1.5 IMPLEMENTATION doc §11. **A pure function from the shapes steps 2 to 4a built, plus the identities
``score.py`` hands it, to ``bytes``.** It reads no file, knows no path, takes no time and calls nothing that
does: every file read, every hash and every write is ``score.py``'s. **Phase 2.5's lock freezes this file**,
as part of ``instrument/``, and Phase 6's re-scoring check builds on its byte comparison, so a change to how
a figure is written is a change to what every published figure looks like.

**Serialization, one function for both files** (``serialize``): ``json.dumps(value, sort_keys=True, indent=2,
ensure_ascii=False, allow_nan=False)``, one trailing newline, UTF-8. Before it, one converter walks the value
and settles everything ``json`` would leave to chance:

- every float is rounded to six places (``FLOAT_PLACES``), and **``-0.0`` is written ``0.0``**, so the sign of
  a zero that rounding made (an arm's difference against itself, or a tiny negative) never changes a byte;
- NaN and infinity are refused, naming the key path; a ``bool`` stays a ``bool`` and is never read as an int;
- ``None`` is ``null``; a tuple is a list; a read-only mapping (``MappingProxyType``) is a dict;
- **a ``Decimal`` is a string**, never a float: a cost's ``total`` and a one-time amount as their exact value
  (trailing zeros dropped), ``per_judgment`` and ``per_1000`` quantized to ``DECIMAL_PLACES`` (10) places,
  ``ROUND_HALF_EVEN``, under this module's own 50-digit context, never the ambient one;
- anything else (a set, a dataclass, a date, a path) is refused by its type name, never ``str()``-ed.

**No time, no path, no host, no commit, no username** is written anywhere (D3: a committed file cannot hold
its own commit). What ties a number to the code is the SHA-256 of every instrument source file, handed in.

**Schema v1, results** (``SCHEMA_RESULTS``). Top-level keys, exactly: ``schema``, ``inputs`` (``labels``:
``id``, ``revision``, ``sha256``; ``exclusions``: ``version``, ``sha256``), ``instrument`` (file name to
SHA-256), ``n``, ``excluded`` (each ``annotation_id``, ``patient_id``, ``trial_id``, ``reason``, ``source``,
sorted by ``annotation_id``), ``redraws`` (``seed``, ``count``, ``patients``), ``results``, ``floor``,
``comparisons`` and ``memorization``. Each entry of ``results`` is keyed by result ID and holds ``role``
(``"arm"``, or ``"reference"`` for GPT-4 and the teacher), ``gpt4_anchoring`` (true exactly for GPT-4:
``07`` §2.1's caveat travels with the figure), ``figures`` (every ``ArmFigures`` field, by its own name), and
``cost``, ``time`` and ``one_time_costs``, each ``null`` when not handed in. **The reference file** adds one
top-level key, ``as_published``, which only ``reference_bytes`` can write.

**One figure** (``figure``) is ``{"count", "of", "value", "interval", "left_out"}``: ``count`` and ``of`` the
pooled integers, ``value`` the estimate (``null`` for "none predicted", D6), ``interval`` ``{"level", "low",
"high"}`` or ``null`` when there is no interval (no estimate, or more than 500 re-draws left out: then only
the count is published, D6), ``level`` as ``1 - alpha``. **A paired figure** (``paired_figure``) carries both
arms' counts by the shape's own field names (``numerator_a``, ``denominator_a``, ``numerator_b``,
``denominator_b``), then the difference's ``value``, ``interval`` and ``left_out`` in the same pattern. A
confusion matrix is ``{"rows", "columns", "cells"}`` in the fixed order.

**Schema v1, the page** (``SCHEMA_PAGE``, ``page_bytes``): the page's figures only: GPT-4's accuracy on every
judgment (``gpt4_all_judgments``), the published 0.873 beside it (``published_accuracy``, a constant, never
computed), the re-score after the exclusions (``gpt4_after_exclusions``), the label file's revision and
SHA-256 (``labels``) and the instrument hashes (``instrument``).

Every check fails closed with a ``ResultsError`` that names IDs, keys, paths and numbers, never a note's or a
criterion's text.

Standard library only (``tests/test_architecture.py``): no numpy.
"""

from __future__ import annotations

import json
import math
import re
from collections.abc import Mapping
from dataclasses import dataclass
from decimal import ROUND_HALF_EVEN, Context, Decimal, InvalidOperation
from types import MappingProxyType
from typing import Final

from nightingale_coxcomb.instrument.analysis import ArmFigures, ConfusionMatrix
from nightingale_coxcomb.instrument.comparisons import (
    GPT4,
    KNOWN_IDS,
    OPEN_BASE,
    TEACHER,
    BeforeRun,
    Comparison,
    Comparisons,
    JointlyParsed,
    MeasuredDetectable,
    Primary,
    PrimaryResult,
    TeacherRule,
)
from nightingale_coxcomb.instrument.costs import (
    BatchTime,
    ClaudeCost,
    Cost,
    LocalTime,
    OneTimeCosts,
)
from nightingale_coxcomb.instrument.exclusions import Applied
from nightingale_coxcomb.instrument.intervals import Interval, PairedInterval, Redraws
from nightingale_coxcomb.instrument.memorization import ProbeSummary

SCHEMA_RESULTS: Final = "nightingale-coxcomb/results/v1"
SCHEMA_PAGE: Final = "nightingale-coxcomb/page/v1"

FLOAT_PLACES: Final = 6
DECIMAL_PLACES: Final = 10

# NIH's published GPT-4 figures, written down from ``planning/07`` §1 and never computed: the paper's three
# numbers, so the reference file can say whether a re-score reproduces them. The page shows only the first.
PUBLISHED_SOURCE: Final = "planning/07 §1"
PUBLISHED_GPT4_ACCURACY: Final = 0.873
PUBLISHED_GPT4_INCLUSION: Final = 0.899
PUBLISHED_GPT4_EXCLUSION: Final = 0.859
PUBLISHED_PLACES: Final = 3

# One fixed context for every Decimal operation here, the same 50 digits as ``costs.py``; the ambient context
# (which a caller may have changed, and whose default 28 digits is too few to quantize a 50-digit cost) is
# never used.
_CONTEXT: Final = Context(prec=50)
_QUANTUM: Final = Decimal(1).scaleb(-DECIMAL_PLACES)

_HEX40: Final = re.compile(r"[0-9a-f]{40}")
_HEX64: Final = re.compile(r"[0-9a-f]{64}")
_INSTRUMENT_FILE: Final = re.compile(r"instrument/[A-Za-z0-9_]+\.py")

# Results that are measured against the answer key but are not arms (``07`` §2.1, §10.6).
_REFERENCES: Final = (GPT4, TEACHER)


class ResultsError(Exception):
    """A value that cannot be written, or inputs that do not fit. Names paths, IDs and numbers, never text."""


# --- the converter and the one serializer ------------------------------------------


def _float(value: float, path: str) -> float:
    if not math.isfinite(value):
        raise ResultsError(f"{path}: not a finite number")
    rounded = round(value, FLOAT_PLACES)
    # round() keeps the sign of a zero it made: round(-1e-9, 6) is -0.0, which json writes as "-0.0".
    return 0.0 if rounded == 0 else rounded


def _decimal(value: Decimal, path: str) -> str:
    if not value.is_finite():
        raise ResultsError(f"{path}: not a finite amount")
    if value.is_zero():
        value = value.copy_abs()  # "-0" is never written
    return format(value, "f")  # plain digits, never an exponent


def _convert(value: object, path: str) -> object:
    """The value as plain JSON types, floats rounded, or ``ResultsError`` naming ``path``."""
    if value is None or type(value) is bool or type(value) is int:
        return value
    if type(value) is float:
        return _float(value, path)
    if type(value) is str:
        try:
            value.encode("utf-8")
        except UnicodeEncodeError as error:
            raise ResultsError(f"{path}: a string that is not valid Unicode") from error
        return value
    if type(value) is Decimal:
        return _decimal(value, path)
    if type(value) is dict or type(value) is MappingProxyType:
        converted: dict[str, object] = {}
        for key, item in value.items():
            if type(key) is not str:
                raise ResultsError(f"{path}: a key of type {type(key).__name__}, not a string")
            converted[key] = _convert(item, f"{path}.{key}")
        return converted
    if type(value) is list or type(value) is tuple:
        return [_convert(item, f"{path}[{index}]") for index, item in enumerate(value)]
    raise ResultsError(f"{path}: a value of type {type(value).__name__} cannot be written")


def serialize(value: object) -> bytes:
    """The value as the project's one JSON form: sorted keys, 2-space indent, UTF-8, one final newline."""
    text = json.dumps(
        _convert(value, "$"), sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False
    )
    return (text + "\n").encode("utf-8")


# --- the shapes handed in ----------------------------------------------------------


@dataclass(frozen=True)
class Identities:
    """What ties a published number to its inputs and its code, as ``score.py`` read it.

    ``labels_revision`` is the 40-hex Hugging Face revision the label file is pinned at, ``labels_sha256`` the
    SHA-256 of the bytes that were parsed, ``instrument`` the SHA-256 of every ``.py`` file directly in
    ``instrument/``, keyed ``instrument/<name>.py`` (D3). The exclusion list's own version and SHA-256 come
    from the ``Applied`` it produced, so they cannot disagree with it.
    """

    labels_id: str
    labels_revision: str
    labels_sha256: str
    instrument: Mapping[str, str]

    def __post_init__(self) -> None:
        if not isinstance(self.labels_id, str) or not self.labels_id:
            raise ResultsError("the label file's ID must be a non-empty string")
        if not (isinstance(self.labels_revision, str) and _HEX40.fullmatch(self.labels_revision)):
            raise ResultsError("the label file's revision must be 40 lowercase hex characters")
        if not (isinstance(self.labels_sha256, str) and _HEX64.fullmatch(self.labels_sha256)):
            raise ResultsError("the label file's SHA-256 must be 64 lowercase hex characters")
        if not isinstance(self.instrument, Mapping) or not self.instrument:
            raise ResultsError("the instrument hashes must be a non-empty mapping")
        for name, digest in self.instrument.items():
            if not (isinstance(name, str) and _INSTRUMENT_FILE.fullmatch(name)):
                raise ResultsError(
                    f"an instrument hash is keyed {name!r}, not `instrument/<name>.py`"
                )
            if not (isinstance(digest, str) and _HEX64.fullmatch(digest)):
                raise ResultsError(f"{name}: the SHA-256 must be 64 lowercase hex characters")
        # A read-only copy in sorted order, so what the caller later does to its own mapping changes nothing.
        object.__setattr__(
            self, "instrument", MappingProxyType(dict(sorted(self.instrument.items())))
        )


@dataclass(frozen=True)
class ArmResult:
    """One result's figures, and the cost and time blocks that were measured for it (each optional)."""

    figures: ArmFigures
    cost: ClaudeCost | None = None
    time: LocalTime | BatchTime | None = None
    one_time_costs: OneTimeCosts | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.figures, ArmFigures):
            raise ResultsError("a result's figures must be an ArmFigures")
        if self.cost is not None and not isinstance(self.cost, ClaudeCost):
            raise ResultsError("a result's cost must be a ClaudeCost, or None")
        if self.time is not None and not isinstance(self.time, LocalTime | BatchTime):
            raise ResultsError("a result's time must be a LocalTime or a BatchTime, or None")
        if self.one_time_costs is not None and not isinstance(self.one_time_costs, OneTimeCosts):
            raise ResultsError("a result's one-time costs must be OneTimeCosts, or None")


# --- one figure --------------------------------------------------------------------


def _interval_block(
    alpha: float, low: float | None, high: float | None
) -> dict[str, object] | None:
    if low is None and high is None:
        return None
    if low is None or high is None:
        raise ResultsError("an interval with one end and not the other")
    return {"level": 1 - alpha, "low": low, "high": high}


def figure(value: Interval) -> dict[str, object]:
    """One proportion as ``{"count", "of", "value", "interval", "left_out"}``.

    ``value`` is ``None`` when nothing was predicted (D6); ``interval`` is ``None`` when there is no
    estimate or too many re-draws were left out. ``left_out`` is always written.
    """
    return {
        "count": value.numerator,
        "of": value.denominator,
        "value": value.estimate,
        "interval": _interval_block(value.alpha, value.low, value.high),
        "left_out": value.left_out,
    }


def paired_figure(value: PairedInterval) -> dict[str, object]:
    """A paired difference a minus b: both arms' counts, then ``value``, ``interval`` and ``left_out``."""
    return {
        "numerator_a": value.numerator_a,
        "denominator_a": value.denominator_a,
        "numerator_b": value.numerator_b,
        "denominator_b": value.denominator_b,
        "value": value.estimate,
        "interval": _interval_block(value.alpha, value.low, value.high),
        "left_out": value.left_out,
    }


def _confusion(matrix: ConfusionMatrix) -> dict[str, object]:
    return {
        "rows": list(matrix.rows),
        "columns": list(matrix.columns),
        "cells": [list(row) for row in matrix.cells],
    }


def _arm_figures(figures: ArmFigures) -> dict[str, object]:
    return {
        "n": figures.n,
        "accuracy": figure(figures.accuracy),
        "inclusion": figure(figures.inclusion),
        "exclusion": figure(figures.exclusion),
        "parsed_only": figure(figures.parsed_only),
        "rates": {verdict: figure(rate) for verdict, rate in figures.rates.items()},
        "confusion": {kind: _confusion(matrix) for kind, matrix in figures.confusion.items()},
        "nei_recall": figure(figures.nei_recall),
        "ruling_out_recall": figure(figures.ruling_out_recall),
        "ruling_out_precision": figure(figures.ruling_out_precision),
        "evidence": {
            "rows": figures.evidence.rows,
            "precision": figure(figures.evidence.precision),
            "recall": figure(figures.evidence.recall),
        },
    }


# --- cost and time -----------------------------------------------------------------


def _exact(value: Decimal, where: str) -> Decimal:
    """The exact amount with trailing zeros dropped, so equal amounts are written alike."""
    if not isinstance(value, Decimal) or not value.is_finite():
        raise ResultsError(f"{where}: not a finite amount")
    return value.normalize(_CONTEXT)


def _quantized(value: Decimal, where: str) -> Decimal:
    if not isinstance(value, Decimal) or not value.is_finite():
        raise ResultsError(f"{where}: not a finite amount")
    try:
        return value.quantize(_QUANTUM, rounding=ROUND_HALF_EVEN, context=_CONTEXT)
    except InvalidOperation as error:
        raise ResultsError(f"{where}: cannot be written to {DECIMAL_PLACES} places") from error


def _cost(cost: Cost, where: str) -> dict[str, object]:
    return {
        "total": _exact(cost.total, f"{where}.total"),
        "per_judgment": _quantized(cost.per_judgment, f"{where}.per_judgment"),
        "per_1000": _quantized(cost.per_1000, f"{where}.per_1000"),
        "calls": cost.calls,
        "n": cost.n,
    }


def _time(time: LocalTime | BatchTime) -> dict[str, object]:
    if isinstance(time, LocalTime):
        return {
            "kind": "local",
            "device": time.device,
            "total_seconds": time.total_seconds,
            "per_call_seconds": time.per_call_seconds,
            "per_judgment_seconds": time.per_judgment_seconds,
            "load_seconds": time.load_seconds,
            "calls": time.calls,
            "n": time.n,
        }
    return {"kind": "batch", "batch_seconds": list(time.batch_seconds)}


def _one_time(costs: OneTimeCosts, where: str) -> dict[str, object]:
    return {
        "items": [
            {"label": item.label, "usd": _exact(item.usd, f"{where}.items[{index}].usd")}
            for index, item in enumerate(costs.items)
        ],
        "total_usd": _exact(costs.total_usd, f"{where}.total_usd"),
    }


def _arm(result_id: str, arm: ArmResult) -> dict[str, object]:
    where = f"results.{result_id}"
    return {
        "role": "reference" if result_id in _REFERENCES else "arm",
        "gpt4_anchoring": result_id == GPT4,
        "figures": _arm_figures(arm.figures),
        "cost": None
        if arm.cost is None
        else {
            "batch": _cost(arm.cost.batch, f"{where}.cost.batch"),
            "standard": _cost(arm.cost.standard, f"{where}.cost.standard"),
        },
        "time": None if arm.time is None else _time(arm.time),
        "one_time_costs": None
        if arm.one_time_costs is None
        else _one_time(arm.one_time_costs, f"{where}.one_time_costs"),
    }


# --- the comparisons ---------------------------------------------------------------


def _comparison(comparison: Comparison) -> dict[str, object]:
    return {
        "a": comparison.a,
        "b": comparison.b,
        "gpt4_anchoring": comparison.gpt4_anchoring,
        "difference": paired_figure(comparison.difference),
    }


def _jointly_parsed(joint: JointlyParsed) -> dict[str, object]:
    return {"n": joint.n, "a": figure(joint.a), "b": figure(joint.b)}


def _detectable(measured: MeasuredDetectable) -> dict[str, object]:
    return {
        "d": measured.d,
        "k": measured.k,
        "with_power": measured.with_power,
        "line_only": measured.line_only,
    }


def _primary_result(result: PrimaryResult) -> dict[str, object]:
    return {
        "comparison": _comparison(result.comparison),
        "wording": result.wording,
        "jointly_parsed": _jointly_parsed(result.jointly_parsed),
        "detectable": _detectable(result.detectable),
    }


def _primary(primary: Primary) -> dict[str, object]:
    return {
        "name": primary.name,
        "a": primary.a,
        "b": primary.b,
        "missing": list(primary.missing),
        "result": None if primary.result is None else _primary_result(primary.result),
    }


def _teacher_rule(rule: TeacherRule) -> dict[str, object]:
    return {"comparison": _comparison(rule.comparison), "holds": rule.holds}


def _before_run(before: BeforeRun) -> dict[str, object]:
    return {
        "n": before.n,
        "d": before.d,
        "k": before.k,
        "alpha": before.alpha,
        "power": before.power,
        "with_power": before.with_power,
        "line_only": before.line_only,
    }


def _comparisons(comparisons: Comparisons) -> dict[str, object]:
    return {
        "n": comparisons.n,
        "primaries": [_primary(primary) for primary in comparisons.primaries],
        "secondaries": [_comparison(comparison) for comparison in comparisons.secondaries],
        "teacher_rule": None
        if comparisons.teacher_rule is None
        else _teacher_rule(comparisons.teacher_rule),
        "before_run": _before_run(comparisons.before_run),
    }


def _memorization(summary: ProbeSummary) -> dict[str, object]:
    return {
        "probed": summary.probed,
        "matched": summary.matched,
        "not_probed": list(summary.not_probed),
        "entries": [
            {
                "patient_id": entry.patient_id,
                "probed": entry.result is not None,
                "longest_run": None if entry.result is None else entry.result.longest_run,
                "matches": None if entry.result is None else entry.result.matches,
            }
            for entry in summary.entries
        ],
    }


# --- the two documents -------------------------------------------------------------


def _check_fits(
    applied: Applied,
    redraws: Redraws,
    results: Mapping[str, ArmResult],
    floor: Interval,
    comparisons: Comparisons,
) -> int:
    """Every handed-in piece must be over the same judgments and agree with the others; returns N."""
    n = len(applied.kept)
    if not results:
        raise ResultsError("no results to write")
    unknown = sorted(str(rid) for rid in results if rid not in KNOWN_IDS)
    if unknown:
        raise ResultsError(f"unknown result IDs {unknown}; the known IDs are {list(KNOWN_IDS)}")
    for rid, arm in results.items():
        if not isinstance(arm, ArmResult):
            raise ResultsError(f"{rid}: not an ArmResult")
        if arm.figures.n != n:
            raise ResultsError(f"{rid}: figures over {arm.figures.n} judgments, not the {n} scored")
    if floor.denominator != n:
        raise ResultsError(f"the floor is over {floor.denominator} judgments, not the {n} scored")
    if comparisons.n != n:
        raise ResultsError(
            f"the comparisons are over {comparisons.n} judgments, not the {n} scored"
        )
    if not isinstance(redraws, Redraws):
        raise ResultsError("the re-draws must be a Redraws")
    for primary in comparisons.primaries:
        missing = tuple(rid for rid in (primary.a, primary.b) if rid not in results)
        if primary.missing != missing:
            raise ResultsError(
                f"{primary.name}: the comparisons name {list(primary.missing)} as missing, "
                f"the results lack {list(missing)}"
            )
    held = {rid for comparison in comparisons.secondaries for rid in (comparison.a, comparison.b)}
    absent = sorted(held - set(results))
    if absent:
        raise ResultsError(f"secondary comparisons name results that are not handed in: {absent}")
    rule_possible = TEACHER in results and OPEN_BASE in results
    if (comparisons.teacher_rule is not None) != rule_possible:
        raise ResultsError(
            "the teacher rule is present exactly when the teacher and the base arm are"
        )
    # The figures and the comparisons must come from the same scoring, not merely name the same results: each
    # comparison's pooled counts are its two results' accuracy counts (``compare`` builds both from
    # ``accuracy_counts``), and every interval was drawn over the kept judgments' patients.
    patients = {judgment.patient_id for judgment in applied.kept}
    if set(redraws.patient_ids) != patients:
        extra = sorted(set(redraws.patient_ids) - patients)
        lacking = sorted(patients - set(redraws.patient_ids))
        raise ResultsError(
            f"the re-draws are over {len(redraws.patient_ids)} patients, the scored judgments over "
            f"{len(patients)}: not scored {extra[:10]}, not re-drawn {lacking[:10]}"
        )
    for label, comparison in _every_comparison(comparisons):
        difference = comparison.difference
        for rid, count, of in (
            (comparison.a, difference.numerator_a, difference.denominator_a),
            (comparison.b, difference.numerator_b, difference.denominator_b),
        ):
            accuracy = results[rid].figures.accuracy
            if (count, of) != (accuracy.numerator, accuracy.denominator):
                raise ResultsError(
                    f"{label}: {rid} is {count} of {of} in the comparison, but its accuracy is "
                    f"{accuracy.numerator} of {accuracy.denominator}: not built from the same results"
                )
    return n


def _every_comparison(comparisons: Comparisons) -> list[tuple[str, Comparison]]:
    """Every comparison written, each with a label for an error: the primaries computed, the secondaries,
    the teacher rule's."""
    found = [
        (primary.name, primary.result.comparison)
        for primary in comparisons.primaries
        if primary.result is not None
    ]
    found += [(f"secondary {c.a} against {c.b}", c) for c in comparisons.secondaries]
    if comparisons.teacher_rule is not None:
        found.append(("the teacher rule", comparisons.teacher_rule.comparison))
    return found


def _document(
    identities: Identities,
    applied: Applied,
    redraws: Redraws,
    results: Mapping[str, ArmResult],
    floor: Interval,
    comparisons: Comparisons,
    memorization: ProbeSummary | None,
) -> dict[str, object]:
    n = _check_fits(applied, redraws, results, floor, comparisons)
    if memorization is not None and not isinstance(memorization, ProbeSummary):
        raise ResultsError("the memorization result must be a ProbeSummary, or None")
    excluded = sorted(applied.excluded, key=lambda item: item.judgment.annotation_id)
    return {
        "schema": SCHEMA_RESULTS,
        "inputs": {
            "labels": {
                "id": identities.labels_id,
                "revision": identities.labels_revision,
                "sha256": identities.labels_sha256,
            },
            "exclusions": {"version": applied.version, "sha256": applied.sha256},
        },
        "instrument": dict(identities.instrument),
        "n": n,
        "excluded": [
            {
                "annotation_id": item.judgment.annotation_id,
                "patient_id": item.judgment.patient_id,
                "trial_id": item.judgment.trial_id,
                "reason": item.reason,
                "source": item.source,
            }
            for item in excluded
        ],
        "redraws": {
            "seed": redraws.seed,
            "count": redraws.count,
            "patients": len(redraws.patient_ids),
        },
        "results": {rid: _arm(rid, results[rid]) for rid in KNOWN_IDS if rid in results},
        "floor": figure(floor),
        "comparisons": _comparisons(comparisons),
        "memorization": None if memorization is None else _memorization(memorization),
    }


def results_bytes(
    identities: Identities,
    applied: Applied,
    redraws: Redraws,
    results: Mapping[str, ArmResult],
    floor: Interval,
    comparisons: Comparisons,
    memorization: ProbeSummary | None = None,
) -> bytes:
    """The results JSON for the scored judgments: schema v1, byte-deterministic.

    ``results`` is keyed by result ID (``comparisons.KNOWN_IDS``) and every entry must be over the
    ``applied.kept`` judgments; ``comparisons`` must have been built from the same results. **This function
    has no way to write ``as_published``**: only ``reference_bytes`` does, so a real arm's results never carry
    a figure computed on the judgments the exclusion list took out.
    """
    return serialize(
        _document(identities, applied, redraws, results, floor, comparisons, memorization)
    )


def _matches(estimate: float | None, published: float) -> bool:
    return estimate is not None and round(estimate, PUBLISHED_PLACES) == published


def _as_published(figures: ArmFigures, applied: Applied) -> dict[str, object]:
    """GPT-4 on every judgment, no exclusion applied, beside NIH's paper (``07`` §1)."""
    every = len(applied.kept) + len(applied.excluded)
    if figures.n != every:
        raise ResultsError(
            f"as_published is GPT-4 on all {every} judgments, no exclusion applied; got {figures.n}"
        )
    return {
        "n": figures.n,
        "figures": _arm_figures(figures),
        "published": {
            "source": PUBLISHED_SOURCE,
            "accuracy": PUBLISHED_GPT4_ACCURACY,
            "inclusion": PUBLISHED_GPT4_INCLUSION,
            "exclusion": PUBLISHED_GPT4_EXCLUSION,
        },
        "matches_published": {
            "accuracy": _matches(figures.accuracy.estimate, PUBLISHED_GPT4_ACCURACY),
            "inclusion": _matches(figures.inclusion.estimate, PUBLISHED_GPT4_INCLUSION),
            "exclusion": _matches(figures.exclusion.estimate, PUBLISHED_GPT4_EXCLUSION),
        },
    }


def reference_bytes(
    identities: Identities,
    applied: Applied,
    redraws: Redraws,
    results: Mapping[str, ArmResult],
    floor: Interval,
    comparisons: Comparisons,
    *,
    as_published: ArmFigures,
) -> bytes:
    """The reference file: schema v1 with only GPT-4 in ``results``, plus ``as_published``.

    ``as_published`` is GPT-4's figures on **all** the label file's judgments, the excluded ones
    included, the comparison with NIH's paper; it must be over exactly ``len(kept) + len(excluded)``
    judgments, so a figure built on the scored judgments alone cannot be written as the published one.
    """
    if set(results) != {GPT4}:
        raise ResultsError(
            f"the reference file holds {GPT4!r} and nothing else, got {sorted(results)}"
        )
    document = _document(identities, applied, redraws, results, floor, comparisons, None)
    document["as_published"] = _as_published(as_published, applied)
    return serialize(document)


def page_bytes(
    identities: Identities,
    applied: Applied,
    as_published: ArmFigures,
    rescored: ArmFigures,
) -> bytes:
    """The page's data: schema ``nightingale-coxcomb/page/v1``, the page's figures and nothing else.

    ``as_published`` is GPT-4 on every judgment and ``rescored`` GPT-4 on the scored ones; each page figure is
    the same ``figure`` the reference file holds, so the two files cannot disagree.
    """
    every = len(applied.kept) + len(applied.excluded)
    if as_published.n != every or rescored.n != len(applied.kept):
        raise ResultsError(
            f"the page needs GPT-4 on {every} judgments and on {len(applied.kept)}, "
            f"got {as_published.n} and {rescored.n}"
        )
    return serialize(
        {
            "schema": SCHEMA_PAGE,
            "gpt4_all_judgments": figure(as_published.accuracy),
            "published_accuracy": PUBLISHED_GPT4_ACCURACY,
            "gpt4_after_exclusions": figure(rescored.accuracy),
            "labels": {
                "revision": identities.labels_revision,
                "sha256": identities.labels_sha256,
            },
            "instrument": dict(identities.instrument),
        }
    )


__all__ = [
    "DECIMAL_PLACES",
    "FLOAT_PLACES",
    "PUBLISHED_GPT4_ACCURACY",
    "PUBLISHED_GPT4_EXCLUSION",
    "PUBLISHED_GPT4_INCLUSION",
    "PUBLISHED_SOURCE",
    "SCHEMA_PAGE",
    "SCHEMA_RESULTS",
    "ArmResult",
    "Identities",
    "ResultsError",
    "figure",
    "page_bytes",
    "paired_figure",
    "reference_bytes",
    "results_bytes",
    "serialize",
]
