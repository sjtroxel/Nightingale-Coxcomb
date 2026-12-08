"""The figures for one arm: every per-arm number of ``planning/07`` §6.3, and the floor.

Phase 1.5 IMPLEMENTATION doc §6. **One entry point**, ``analyse(scored, redraws)``, from one ``score(...)``
result and the one shared ``Redraws``. Every proportion is an ``Interval`` at 95% (``intervals.interval``),
so it carries its count, its denominator, its estimate, its interval and its left-out count; a zero
denominator on the data is "none predicted" (estimate ``None``), never 0 or 1 (D6). Proportions stay
proportions (0.873, not 87.3): the results writer converts and rounds. **Phase 2.5's lock freezes this
file**, as part of ``instrument/``: these are the definitions every published figure is computed by.

**Every figure's counts key every patient of the re-draws.** ``intervals`` reads a patient missing from a
mapping as (0, 0), which is right for a figure some patients have no rows in (ruling-out precision) and
silent for one that dropped a patient by mistake. So ``figure_counts`` builds every figure's per-patient
counts over all of ``redraws.patient_ids`` with an explicit (0, 0) where a patient has none of that
figure's denominator. Accuracy over N reuses ``comparisons.accuracy_counts`` as it stands, and every other
figure goes through the one private builder ``_pooled``, so the keying rule lives in one place. ``analyse``
builds its intervals from exactly what ``figure_counts`` returns, and a test reads the same mapping.

**The figures** (each over the scored judgments ``N``):

- accuracy over N (the headline: every failure counts as wrong); on inclusion rules; on exclusion rules;
- accuracy among parsed answers only (over the judgments whose prediction's outcome is ``ok``);
- the rate of each kind other than ``correct`` (``wrong label`` and the six failure kinds), each over N; with
  ``correct`` these seven add up to N in counts, and ``analyse`` refuses a result in which they do not;
- the confusion matrix per rule kind, counts only: rows the consensus's four labels of that kind, columns the
  arm's four labels of that kind and then the six failure kinds, in one fixed order per kind;
- recall of "not enough information"; ruling-out recall and precision;
- evidence precision and recall, descriptive only (``07`` §2.1): over the judgments whose consensus cites at
  least one sentence, the arm's cited sentences and the consensus's as **sets**, pooled over sentences and
  summed per patient. Sentences cited on a judgment whose consensus cites none are outside both figures.

Jointly parsed accuracy is a pair's figure and lives in ``comparisons.py``.

**The floor** (``07`` §1): ``floor_predictions``, the constant-per-type script, is the instrument's own copy.

Standard library only (``tests/test_architecture.py``): no numpy.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from types import MappingProxyType
from typing import Final

from nightingale_coxcomb.instrument.comparisons import accuracy_counts
from nightingale_coxcomb.instrument.intervals import ALPHA_95, Interval, Redraws, interval
from nightingale_coxcomb.instrument.labels import Judgment
from nightingale_coxcomb.instrument.predictions import Prediction
from nightingale_coxcomb.instrument.request_builder import KINDS, Kind
from nightingale_coxcomb.instrument.scorer import VERDICTS, Scored, Verdict

NOT_ENOUGH_INFORMATION: Final = "not enough information"

# The four labels of each kind, in the one order every matrix is written in. A test pins each set to
# ``parser.LABELS[kind]``.
LABEL_ORDER: Final[Mapping[Kind, tuple[str, ...]]] = MappingProxyType(
    {
        "inclusion": ("included", "not included", NOT_ENOUGH_INFORMATION, "not applicable"),
        "exclusion": ("excluded", "not excluded", NOT_ENOUGH_INFORMATION, "not applicable"),
    }
)

# The label that rules a patient out, per rule kind (``07`` §6.3).
RULING_OUT: Final[Mapping[Kind, str]] = MappingProxyType(
    {"inclusion": "not included", "exclusion": "excluded"}
)

# The six failure kinds, in ``VERDICTS`` order: everything after ``correct`` and ``wrong label``.
FAILURE_KINDS: Final[tuple[Verdict, ...]] = VERDICTS[2:]
# The seven kinds that are not ``correct``, in ``VERDICTS`` order: the rates.
RATE_KINDS: Final[tuple[Verdict, ...]] = VERDICTS[1:]

# The figures whose counts are per patient, in the order ``figure_counts`` and ``analyse`` build them.
FIGURES: Final[tuple[str, ...]] = (
    "accuracy",
    "inclusion",
    "exclusion",
    "parsed_only",
    *(f"rate:{kind}" for kind in RATE_KINDS),
    "nei_recall",
    "ruling_out_recall",
    "ruling_out_precision",
    "evidence_precision",
    "evidence_recall",
)


class AnalysisError(Exception):
    """The results do not fit the analysis. Names patient IDs, annotation IDs and numbers, never text."""


# --- the shapes ------------------------------------------------------------------


@dataclass(frozen=True)
class ConfusionMatrix:
    """One rule kind's counts: consensus label (row) by the arm's label or failure kind (column).

    ``rows`` are the consensus's four labels of the kind, ``columns`` the arm's four labels of the kind and
    then the six failure kinds; ``cells[r][c]`` counts the judgments with that row and column. Counts only, so
    no interval. A row's sum is the number of judgments with that consensus; the whole is the kind's count.
    """

    kind: Kind
    rows: tuple[str, ...]
    columns: tuple[str, ...]
    cells: tuple[tuple[int, ...], ...]

    def __post_init__(self) -> None:
        if self.rows != LABEL_ORDER[self.kind] or self.columns != (
            *LABEL_ORDER[self.kind],
            *FAILURE_KINDS,
        ):
            raise AnalysisError(f"a {self.kind} matrix has the fixed rows and columns, in order")
        if len(self.cells) != len(self.rows) or any(
            len(row) != len(self.columns) or any(c < 0 for c in row) for row in self.cells
        ):
            raise AnalysisError(f"a {self.kind} matrix's cells do not fit its rows and columns")

    @property
    def total(self) -> int:
        return sum(map(sum, self.cells))


@dataclass(frozen=True)
class Evidence:
    """Evidence precision and recall, descriptive only (``07`` §2.1), pooled over sentences.

    ``rows`` is the number of judgments whose consensus cites at least one sentence (405 of GPT-4's 1,015).
    ``precision`` is the sentences shared with the consensus over the sentences the arm cited on those rows;
    ``recall`` the shared sentences over the consensus's. An arm that cited nothing on those rows has no
    precision ("none predicted"), as D6 says of any zero denominator.
    """

    rows: int
    precision: Interval
    recall: Interval


@dataclass(frozen=True)
class ArmFigures:
    """Every per-arm figure of ``07`` §6.3 for one scored arm.

    ``rates`` holds an interval for each kind other than ``correct``, in ``VERDICTS`` order, and
    ``confusion`` one matrix per rule kind, in ``KINDS`` order. Both are read-only mappings.
    """

    n: int
    accuracy: Interval
    inclusion: Interval
    exclusion: Interval
    parsed_only: Interval
    rates: Mapping[Verdict, Interval]
    confusion: Mapping[Kind, ConfusionMatrix]
    nei_recall: Interval
    ruling_out_recall: Interval
    ruling_out_precision: Interval
    evidence: Evidence

    def __post_init__(self) -> None:
        if tuple(self.rates) != RATE_KINDS:
            raise AnalysisError("the rates must cover every kind but `correct`, in order")
        if tuple(self.confusion) != KINDS:
            raise AnalysisError("the confusion matrices must cover each rule kind, in order")
        counted = self.accuracy.numerator + sum(r.numerator for r in self.rates.values())
        if counted != self.n or any(r.denominator != self.n for r in self.rates.values()):
            raise AnalysisError("`correct` and the seven rates must add up to N, each over N")


# --- the per-patient counts ------------------------------------------------------

Measure = Callable[[Scored], tuple[int, int]]


def _pooled(
    scored: Sequence[Scored], redraws: Redraws, measure: Measure
) -> dict[str, tuple[int, int]]:
    """``(numerator, denominator)`` per patient, every patient of ``redraws`` present as a key.

    ``measure`` says what one judgment adds to its patient's pair. A patient with none of the figure's
    denominator is an explicit (0, 0). A judgment whose patient is not among the re-draws is refused. The
    one place the keying rule lives, for every figure but accuracy over N.
    """
    known = set(redraws.patient_ids)
    strangers = sorted({s.judgment.patient_id for s in scored} - known)
    if strangers:
        raise AnalysisError(f"judgments for patients not among the re-draws: {strangers[:10]}")
    numerator = dict.fromkeys(redraws.patient_ids, 0)
    denominator = dict.fromkeys(redraws.patient_ids, 0)
    for s in scored:
        add_numerator, add_denominator = measure(s)
        numerator[s.judgment.patient_id] += add_numerator
        denominator[s.judgment.patient_id] += add_denominator
    return {patient: (numerator[patient], denominator[patient]) for patient in redraws.patient_ids}


def _is_ok_with(s: Scored, label: str) -> bool:
    return s.prediction.outcome == "ok" and s.prediction.label == label


def _share(in_denominator: bool, in_numerator: bool) -> tuple[int, int]:
    """(1 if in both, 1 if in the denominator): the numerator is only ever inside the denominator."""
    return int(in_denominator and in_numerator), int(in_denominator)


def _evidence(s: Scored, *, of: str) -> tuple[int, int]:
    """(shared sentences, the arm's cited) for precision, (shared, the consensus's) for recall.

    Sets, so a sentence cited twice is one piece of evidence. A judgment whose consensus cites nothing is
    outside both figures. A prediction with no sentences (``None``, as every non-``ok`` prediction is) cites
    none.
    """
    consensus = set(s.judgment.consensus_sentences)
    if not consensus:
        return 0, 0
    cited = set(s.prediction.sentences) if s.prediction.sentences is not None else set()
    shared = len(cited & consensus)
    return shared, len(cited) if of == "precision" else len(consensus)


def _kind_accuracy(kind: Kind) -> Measure:
    return lambda s: _share(s.judgment.kind == kind, s.verdict == "correct")


def _rate_of(verdict: Verdict) -> Measure:
    return lambda s: _share(True, s.verdict == verdict)


def figure_counts(
    scored: Sequence[Scored], redraws: Redraws
) -> dict[str, dict[str, tuple[int, int]]]:
    """Every figure's per-patient ``(numerator, denominator)``, by the names in ``FIGURES``.

    Each value has every patient of ``redraws`` as a key. ``analyse`` builds its intervals from exactly this.
    """
    figures: dict[str, dict[str, tuple[int, int]]] = {"accuracy": accuracy_counts(scored, redraws)}

    def add(name: str, measure: Measure) -> None:
        figures[name] = _pooled(scored, redraws, measure)

    for kind in KINDS:
        add(kind, _kind_accuracy(kind))
    add("parsed_only", lambda s: _share(s.prediction.outcome == "ok", s.verdict == "correct"))
    for verdict in RATE_KINDS:
        add(f"rate:{verdict}", _rate_of(verdict))
    add(
        "nei_recall",
        lambda s: _share(
            s.judgment.consensus == NOT_ENOUGH_INFORMATION, _is_ok_with(s, NOT_ENOUGH_INFORMATION)
        ),
    )
    add(
        "ruling_out_recall",
        lambda s: _share(
            s.judgment.consensus == RULING_OUT[s.judgment.kind],
            _is_ok_with(s, RULING_OUT[s.judgment.kind]),
        ),
    )
    add(
        "ruling_out_precision",
        lambda s: _share(
            _is_ok_with(s, RULING_OUT[s.judgment.kind]),
            s.judgment.consensus == RULING_OUT[s.judgment.kind],
        ),
    )
    add("evidence_precision", lambda s: _evidence(s, of="precision"))
    add("evidence_recall", lambda s: _evidence(s, of="recall"))
    return figures


# --- the confusion matrices ------------------------------------------------------


def _confusion(scored: Iterable[Scored], kind: Kind) -> ConfusionMatrix:
    rows = LABEL_ORDER[kind]
    columns = (*rows, *FAILURE_KINDS)
    cells = [[0] * len(columns) for _ in rows]
    for s in scored:
        if s.judgment.kind != kind:
            continue
        column = s.prediction.label if s.prediction.outcome == "ok" else s.prediction.outcome
        # The scorer refused an `ok` label outside the kind's four, so both lookups find their place.
        cells[rows.index(s.judgment.consensus)][columns.index(str(column))] += 1
    return ConfusionMatrix(kind, rows, columns, tuple(tuple(row) for row in cells))


# --- the entry point -------------------------------------------------------------


def analyse(scored: Sequence[Scored], redraws: Redraws) -> ArmFigures:
    """Every per-arm figure, from one ``score(...)`` result and the shared re-draws, each at 95%."""
    counts = figure_counts(scored, redraws)

    def interval_of(name: str) -> Interval:
        return interval(counts[name], redraws, ALPHA_95)

    return ArmFigures(
        n=len(scored),
        accuracy=interval_of("accuracy"),
        inclusion=interval_of("inclusion"),
        exclusion=interval_of("exclusion"),
        parsed_only=interval_of("parsed_only"),
        rates=MappingProxyType({kind: interval_of(f"rate:{kind}") for kind in RATE_KINDS}),
        confusion=MappingProxyType({kind: _confusion(scored, kind) for kind in KINDS}),
        nei_recall=interval_of("nei_recall"),
        ruling_out_recall=interval_of("ruling_out_recall"),
        ruling_out_precision=interval_of("ruling_out_precision"),
        evidence=Evidence(
            rows=sum(1 for s in scored if s.judgment.consensus_sentences),
            precision=interval_of("evidence_precision"),
            recall=interval_of("evidence_recall"),
        ),
    )


# --- the floor -------------------------------------------------------------------


def floor_predictions(judgments: Iterable[Judgment]) -> tuple[Prediction, ...]:
    """The constant-per-type script (``07`` §1): "not enough information" on every inclusion rule and
    "not excluded" on every exclusion rule, as ``ok`` predictions with no sentences.

    The instrument's own copy, frozen with it; the test fixture of the same name stays as it is, and a test
    holds the two equal.
    """
    return tuple(
        Prediction(
            j.annotation_id,
            "ok",
            NOT_ENOUGH_INFORMATION if j.kind == "inclusion" else "not excluded",
            None,
        )
        for j in judgments
    )


__all__ = [
    "FAILURE_KINDS",
    "FIGURES",
    "LABEL_ORDER",
    "NOT_ENOUGH_INFORMATION",
    "RATE_KINDS",
    "RULING_OUT",
    "AnalysisError",
    "ArmFigures",
    "ConfusionMatrix",
    "Evidence",
    "analyse",
    "figure_counts",
    "floor_predictions",
]
