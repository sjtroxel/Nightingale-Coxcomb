"""A prediction: what one arm answered for one labeled judgment, as the scorer reads it.

``planning/07`` §6.1 counts every judgment as correct or as wrong of a kind, so the scorer needs one value per
judgment that says either "this label" or "this failure". That value is a ``Prediction``: the outcome (the
parser's own seven kinds, imported here so the two cannot drift), the label if and only if the outcome is
``ok``, and the evidence sentence IDs the arm cited, or ``None`` when it gave none that can be read.

**Alignment is not here** (Phase 1.5 IMPLEMENTATION doc §4.3, §17). Which call and criterion number belong to
which ``annotation_id`` is Phase 2's; ``from_answer`` takes the ID as given.

**What a bad sentence list costs.** Sentence IDs feed only the descriptive evidence figures (``planning/07``
§2.1, §6.3). An ``ok`` answer whose sentence element is not a list of non-negative integers becomes ``None``,
which counts as citing nothing there and changes no label, no score and no failure kind.

**Phase 2.5's lock freezes this file**, as part of ``instrument/``.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, get_args

from nightingale_coxcomb.instrument.parser import CriterionAnswer, Status

OUTCOMES: tuple[str, ...] = get_args(Status)


class PredictionError(Exception):
    """A prediction that breaks its own rules; raised at construction, never repaired."""


def is_sentence_ids(value: Any) -> bool:
    """True for a list of non-negative integers (a ``bool`` is not an integer here, and nor is ``1.0``)."""
    return isinstance(value, list) and all(type(item) is int and item >= 0 for item in value)


@dataclass(frozen=True)
class Prediction:
    """One arm's answer for one judgment.

    ``label`` is present if and only if ``outcome`` is ``ok``. A non-``ok`` outcome also has no sentences:
    the arm gave no answer there to cite for. ``sentences`` is a tuple of non-negative integers or ``None``.
    """

    annotation_id: int
    outcome: Status
    label: str | None
    sentences: tuple[int, ...] | None

    def __post_init__(self) -> None:
        where = f"annotation_id {self.annotation_id!r}"
        if type(self.annotation_id) is not int:
            raise PredictionError(f"{where}: the ID must be an integer")
        if self.outcome not in OUTCOMES:
            raise PredictionError(
                f"{where}: unknown outcome {self.outcome!r}; expected one of {OUTCOMES}"
            )
        if self.outcome == "ok":
            if not isinstance(self.label, str):
                raise PredictionError(f"{where}: an `ok` prediction must carry a label")
        else:
            if self.label is not None:
                raise PredictionError(
                    f"{where}: a `{self.outcome}` prediction must not carry a label"
                )
            if self.sentences is not None:
                raise PredictionError(
                    f"{where}: a `{self.outcome}` prediction must not carry sentence IDs"
                )
        if self.sentences is not None and not (
            isinstance(self.sentences, tuple) and is_sentence_ids(list(self.sentences))
        ):
            raise PredictionError(
                f"{where}: sentences must be a tuple of non-negative integers or None"
            )


def _sentences_of(raw: Any) -> tuple[int, ...] | None:
    """The sentence IDs in NIH's triple ``[reasoning, [sentence ids], label]``, or None if unreadable.

    The parser only files a criterion as ``ok`` when ``raw`` is a list of exactly three, so the second
    element exists for every answer it produces. This function does not rely on that: a hand-built answer
    whose ``raw`` is missing or short reads as None.
    """
    if not (isinstance(raw, list) and len(raw) >= 2):
        return None
    ids = raw[1]
    return tuple(ids) if is_sentence_ids(ids) else None


def from_answer(annotation_id: int, answer: CriterionAnswer) -> Prediction:
    """The prediction for one parsed criterion answer, for the judgment with this ID (taken as given)."""
    if answer.status != "ok":
        return Prediction(annotation_id, answer.status, None, None)
    return Prediction(annotation_id, "ok", answer.label, _sentences_of(answer.raw))
