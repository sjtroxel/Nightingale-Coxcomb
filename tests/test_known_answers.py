"""The scorer against NIH's own published numbers, on the real pinned label file.

``planning/07`` §1 records that GPT-4 (version 0613, temperature 0) matches the physicians' consensus on
886 of 1,015 judgments = 0.873, on 0.899 of the 356 inclusion rules and 0.859 of the 659 exclusion rules.
These tests re-score NIH's saved GPT-4 answers from the label file and assert each count as an integer; the
paper's rounded figures are asserted as the rounding of those counts. They also run ``planning/07`` §6.4
items 1-3 on the real 1,013 judgments; ``test_scorer.py`` runs the same constructions on a made-up set.

**These run in CI and never skip there** (``tests/inputs.py``: the label file is one of the inputs CI
fetches); locally a missing file fails them and names ``make fetch``. They read the eight columns only,
through the label reader: no note is decoded (``test_labels.py`` proves it on a fixture, and the recording
test below on the real file).

Mutation check recorded in the Phase 1.5 IMPLEMENTATION doc §14a: the exclusion list not applied fails
``test_gpt4_after_the_two_exclusions_is_884_of_1013`` and ``test_the_two_exclusions_apply_cleanly``.
"""

from __future__ import annotations

from collections import Counter
from typing import Any

import pyarrow.parquet as pq
import pytest

from nightingale_coxcomb.instrument import labels
from nightingale_coxcomb.instrument.exclusions import apply, load_exclusions
from nightingale_coxcomb.instrument.labels import Judgment
from nightingale_coxcomb.instrument.predictions import Prediction
from nightingale_coxcomb.instrument.scorer import VERDICTS, Scored, ScoringError, score, summarize
from tests import inputs
from tests.label_fixtures import EXCLUSIONS_V1, FAILURES, Failure, real_labels


def kept_judgments_and_predictions() -> tuple[tuple[Judgment, ...], list[Prediction]]:
    """The 1,013 judgments after exclusions-v1, and GPT-4's saved answers for exactly those."""
    data = real_labels()
    applied = apply(data.judgments, load_exclusions(EXCLUSIONS_V1))
    kept_ids = {j.annotation_id for j in applied.kept}
    return applied.kept, [p for p in data.gpt4 if p.annotation_id in kept_ids]


def scored_1013(predictions: list[Prediction]) -> tuple[Scored, ...]:
    kept, _ = kept_judgments_and_predictions()
    return score(kept, predictions)


# --- the shape of the file -----------------------------------------------------


def test_the_label_file_has_the_shape_planning_07_measured() -> None:
    data = real_labels()
    kinds = Counter(j.kind for j in data.judgments)
    assert len(data.judgments) == len(data.gpt4) == 1015
    assert kinds == {"inclusion": 356, "exclusion": 659}
    assert len({j.patient_id for j in data.judgments}) == 53
    assert [p.annotation_id for p in data.gpt4] == [j.annotation_id for j in data.judgments]


def test_the_two_exclusions_apply_cleanly() -> None:
    data = real_labels()
    applied = apply(data.judgments, load_exclusions(EXCLUSIONS_V1))
    assert len(applied.kept) == 1013
    assert [x.judgment.annotation_id for x in applied.excluded] == [883, 886]
    assert applied.version == 1


def test_the_reader_asks_for_the_eight_columns_of_the_real_file_and_no_more() -> None:
    inputs.require(labels.LABELS_ID)
    calls: list[dict[str, Any]] = []
    seen: list[list[str]] = []

    def recording(source: Any, **kwargs: Any) -> Any:
        calls.append(kwargs)
        table = pq.read_table(source, **kwargs)
        seen.append(list(table.column_names))
        return table

    labels.load_labels(inputs.MANIFEST, inputs.RAW, read_table=recording)
    assert calls == [{"columns": list(labels.COLUMNS)}]
    assert seen == [list(labels.COLUMNS)]


# --- NIH's published figures, re-scored -----------------------------------------


def test_gpt4_on_all_1015_is_886_and_0_873() -> None:
    data = real_labels()
    summary = summarize(score(data.judgments, data.gpt4))
    assert (summary.correct, summary.n) == (886, 1015)
    assert round(summary.correct / summary.n, 3) == 0.873


def test_gpt4_on_inclusion_rules_is_320_of_356_and_0_899() -> None:
    data = real_labels()
    summary = summarize(score(data.judgments, data.gpt4), "inclusion")
    assert (summary.correct, summary.n) == (320, 356)
    assert round(summary.correct / summary.n, 3) == 0.899


def test_gpt4_on_exclusion_rules_is_566_of_659_and_0_859() -> None:
    data = real_labels()
    summary = summarize(score(data.judgments, data.gpt4), "exclusion")
    assert (summary.correct, summary.n) == (566, 659)
    assert round(summary.correct / summary.n, 3) == 0.859


def test_gpt4_after_the_two_exclusions_is_884_of_1013() -> None:
    _, gpt4 = kept_judgments_and_predictions()
    summary = summarize(scored_1013(gpt4))
    assert (summary.correct, summary.n) == (884, 1013)
    assert summary.counts["wrong label"] == 129


# --- 07 §6.4 items 1-3 on the real 1,013 ----------------------------------------


def test_item_1_an_arm_that_answers_nothing_scores_zero_of_1013() -> None:
    kept, _ = kept_judgments_and_predictions()
    outcomes: tuple[Failure, ...] = ("unparseable", "no reply")
    for outcome in outcomes:
        predictions = [Prediction(j.annotation_id, outcome, None, None) for j in kept]
        summary = summarize(score(kept, predictions))
        assert (summary.correct, summary.n) == (0, 1013)
        assert summary.counts[outcome] == 1013
        assert sum(summary.counts.values()) == 1013


def test_item_1_a_mix_of_all_six_failure_kinds_scores_zero_and_each_judgment_is_in_one_kind() -> (
    None
):
    kept, _ = kept_judgments_and_predictions()
    predictions = [
        Prediction(j.annotation_id, FAILURES[i % 6], None, None) for i, j in enumerate(kept)
    ]
    results = score(kept, predictions)
    summary = summarize(results)
    assert summary.correct == 0
    assert summary.counts["wrong label"] == 0
    assert sum(summary.counts.values()) == summary.n == 1013
    for position, kind in enumerate(FAILURES):
        assert summary.counts[kind] == len(range(position, 1013, 6))
    assert all(result.verdict in FAILURES for result in results)
    assert set(summary.counts) == set(VERDICTS)


def test_item_2_the_constant_per_type_script_scores_exactly_656() -> None:
    kept, _ = kept_judgments_and_predictions()
    predictions = [
        Prediction(
            j.annotation_id,
            "ok",
            "not enough information" if j.kind == "inclusion" else "not excluded",
            None,
        )
        for j in kept
    ]
    summary = summarize(score(kept, predictions))
    assert (summary.correct, summary.n) == (656, 1013)


def test_item_3_copying_the_consensus_scores_1013_of_1013() -> None:
    kept, _ = kept_judgments_and_predictions()
    predictions = [Prediction(j.annotation_id, "ok", j.consensus, None) for j in kept]
    summary = summarize(score(kept, predictions))
    assert (summary.correct, summary.n) == (1013, 1013)


def test_item_3_copying_gpt4s_saved_labels_scores_884_of_1013() -> None:
    kept, gpt4 = kept_judgments_and_predictions()
    copied = [Prediction(p.annotation_id, "ok", p.label, None) for p in gpt4]
    summary = summarize(score(kept, copied))
    assert (summary.correct, summary.n) == (884, 1013)


def test_scoring_the_1015_predictions_against_the_1013_judgments_is_refused() -> None:
    """A stale prediction set (for judgments the exclusion list took out) is an error, not a quiet drop."""
    kept, _ = kept_judgments_and_predictions()
    with pytest.raises(ScoringError, match="which are not judgments"):
        score(kept, real_labels().gpt4)
