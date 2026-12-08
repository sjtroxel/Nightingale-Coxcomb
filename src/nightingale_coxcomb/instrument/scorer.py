"""The scorer: one prediction per labeled judgment, each counted correct or wrong of a kind.

``planning/07`` §6.1, as code. For every judgment there is exactly one outcome:

- **correct**: the prediction is ``ok`` and its label is exactly the consensus (``planning/07`` §6.1 item 3);
- **wrong label**: the prediction is ``ok`` with a label that is not the consensus;
- **or wrong as its own failure kind**: ``unparseable``, ``missing``, ``invalid label``, ``cut off``,
  ``refused`` or ``no reply``, as the prediction's outcome says. Every failure counts as wrong.

**Exactly one prediction per judgment, or it refuses.** A judgment with no prediction, a prediction for an ID
that is not a judgment, and two predictions for one ID are each a ``ScoringError``: the pipeline must say "no
reply" out loud, because nothing missing is ever counted as a pass or quietly as a failure (§6.4 item 1). An
``ok`` label outside its judgment's own four is a ``ScoringError`` too: the parser files such a reply as
``invalid label``, so one reaching here is a bug upstream, and it is surfaced rather than counted.

**It builds no figure beyond a count.** Intervals, ruling-out recall and precision, evidence and confusion
matrices come later (Phase 1.5 steps 3 and 4); ``Summary`` only counts, so those can be built on it.

**Phase 2.5's lock freezes this file**, as part of ``instrument/``.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import Literal

from nightingale_coxcomb.instrument.labels import Judgment
from nightingale_coxcomb.instrument.parser import LABELS
from nightingale_coxcomb.instrument.predictions import Prediction
from nightingale_coxcomb.instrument.request_builder import Kind

Verdict = Literal[
    "correct",
    "wrong label",
    "unparseable",
    "missing",
    "invalid label",
    "cut off",
    "refused",
    "no reply",
]
VERDICTS: tuple[Verdict, ...] = (
    "correct",
    "wrong label",
    "unparseable",
    "missing",
    "invalid label",
    "cut off",
    "refused",
    "no reply",
)


class ScoringError(Exception):
    """The predictions do not fit the judgments. Names IDs only; nothing is scored."""


@dataclass(frozen=True)
class Scored:
    """One judgment, the prediction made for it, and how it counts."""

    judgment: Judgment
    prediction: Prediction
    verdict: Verdict


@dataclass(frozen=True)
class Summary:
    """Counts over some scored judgments: N, and how many fell in each kind (zeros included).

    Every judgment is in exactly one kind, so the counts add up to ``n``; construction refuses any other.
    """

    n: int
    counts: Mapping[Verdict, int]

    def __post_init__(self) -> None:
        if tuple(self.counts) != VERDICTS or sum(self.counts.values()) != self.n:
            raise ScoringError("a summary's counts must cover every kind once and add up to N")

    @property
    def correct(self) -> int:
        return self.counts["correct"]


def _ids(ids: Iterable[int]) -> list[int]:
    return sorted(ids)[:10]


def _verdict(judgment: Judgment, prediction: Prediction) -> Verdict:
    where = f"annotation_id {judgment.annotation_id}"
    if prediction.outcome != "ok":
        return prediction.outcome
    if prediction.label not in LABELS[judgment.kind]:
        raise ScoringError(f"{where}: an `ok` label outside the four of an {judgment.kind} rule")
    return "correct" if prediction.label == judgment.consensus else "wrong label"


def score(judgments: Iterable[Judgment], predictions: Iterable[Prediction]) -> tuple[Scored, ...]:
    """One result per judgment, in the judgments' order; ScoringError unless the two match one to one."""
    judged: dict[int, Judgment] = {}
    for judgment in judgments:
        if judgment.annotation_id in judged:
            raise ScoringError(f"annotation_id {judgment.annotation_id}: judged twice")
        judged[judgment.annotation_id] = judgment

    predicted: dict[int, Prediction] = {}
    twice: set[int] = set()
    for prediction in predictions:
        if prediction.annotation_id in predicted:
            twice.add(prediction.annotation_id)
        predicted[prediction.annotation_id] = prediction
    if twice:
        raise ScoringError(f"two predictions for one judgment, annotation_id {_ids(twice)}")
    extra = predicted.keys() - judged.keys()
    if extra:
        raise ScoringError(f"predictions for annotation_id {_ids(extra)}, which are not judgments")
    absent = judged.keys() - predicted.keys()
    if absent:
        raise ScoringError(
            f"no prediction for annotation_id {_ids(absent)}: the pipeline must supply `no reply` "
            "explicitly, never leave a judgment out"
        )
    return tuple(Scored(j, predicted[i], _verdict(j, predicted[i])) for i, j in judged.items())


def summarize(results: Iterable[Scored], kind: Kind | None = None) -> Summary:
    """Counts over the results, or over those whose rule is of this kind (``inclusion`` or ``exclusion``)."""
    counts: dict[Verdict, int] = dict.fromkeys(VERDICTS, 0)
    n = 0
    for result in results:
        if kind is not None and result.judgment.kind != kind:
            continue
        counts[result.verdict] += 1
        n += 1
    return Summary(n, MappingProxyType(counts))
