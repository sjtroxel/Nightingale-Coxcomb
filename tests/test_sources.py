"""The SIGIR trials loader: one record per NCT ID, every (patient, trial) pair, refusing differing records.

Made-up files for the logic; the real file (8.6 MB, one of the two inputs CI fetches) for the counts at the
end. No patient text is stored by the loader, and no error quotes a trial's.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import pytest

from nightingale_coxcomb.testset import sources
from nightingale_coxcomb.testset.sources import (
    SigirFileError,
    load_sigir_trials,
    parse_sigir_trials,
)
from tests import inputs
from tests.testset_fixtures import (
    PATIENT_TEXT,
    TRIAL_TEXT,
    made_up_trial,
    sigir_bytes,
    write_world,
)


def trial(nct_id: str, **extra: Any) -> dict[str, Any]:
    return {"NCTID": nct_id, **made_up_trial(nct_id, **extra)}


def parse(lists: dict[str, list[dict[str, Any]]]) -> sources.SigirTrials:
    return parse_sigir_trials(sigir_bytes(lists), "0" * 64)


def refusal(body: bytes) -> str:
    with pytest.raises(SigirFileError) as caught:
        parse_sigir_trials(body, "0" * 64)
    for text in (TRIAL_TEXT, PATIENT_TEXT):
        assert text not in str(caught.value)
    return str(caught.value)


def test_records_and_pairs_come_from_every_patients_list() -> None:
    result = parse(
        {
            "sigir-1": [trial("NCT00000001"), trial("NCT00000002")],
            "sigir-2": [trial("NCT00000002"), trial("NCT00000003")],
        }
    )
    assert sorted(result.records) == ["NCT00000001", "NCT00000002", "NCT00000003"]
    assert result.pairs == {
        ("sigir-1", "NCT00000001"),
        ("sigir-1", "NCT00000002"),
        ("sigir-2", "NCT00000002"),
        ("sigir-2", "NCT00000003"),
    }
    assert result.records["NCT00000002"] == trial("NCT00000002")


def test_all_three_lists_of_a_patient_count() -> None:
    body = json.dumps(
        [
            {
                "patient_id": "sigir-1",
                "patient": PATIENT_TEXT,
                "0": [trial("NCT00000001")],
                "1": [trial("NCT00000002")],
                "2": [trial("NCT00000003")],
            }
        ]
    ).encode()
    assert {nct for _, nct in parse_sigir_trials(body, "0" * 64).pairs} == {
        "NCT00000001",
        "NCT00000002",
        "NCT00000003",
    }


def test_a_list_that_is_absent_counts_as_empty() -> None:
    body = json.dumps([{"patient_id": "sigir-1", "2": [trial("NCT00000001")]}]).encode()
    assert parse_sigir_trials(body, "0" * 64).pairs == {("sigir-1", "NCT00000001")}


def test_a_trial_that_differs_between_two_patients_lists_is_refused_by_id() -> None:
    body = sigir_bytes(
        {"sigir-1": [trial("NCT00000001")], "sigir-2": [trial("NCT00000001", enrollment="21")]}
    )
    message = refusal(body)
    assert "NCT00000001" in message
    assert "sigir-1" in message
    assert "sigir-2" in message


def test_the_same_record_with_its_keys_in_another_order_is_not_a_difference() -> None:
    reordered = dict(reversed(list(trial("NCT00000001").items())))
    result = parse({"sigir-1": [trial("NCT00000001")], "sigir-2": [reordered]})
    assert list(result.records) == ["NCT00000001"]


def test_no_patient_text_is_kept() -> None:
    result = parse({"sigir-1": [trial("NCT00000001")]})
    assert PATIENT_TEXT not in repr(result)


def test_the_hash_given_is_the_hash_returned() -> None:
    body = sigir_bytes({"sigir-1": [trial("NCT00000001")]})
    assert (
        parse_sigir_trials(body, hashlib.sha256(body).hexdigest()).sha256
        == hashlib.sha256(body).hexdigest()
    )


@pytest.mark.parametrize(
    ("body", "message"),
    [
        (b"not json", "not valid JSON"),
        (b"{}", "non-empty list"),
        (b"[]", "non-empty list"),
        (b"[1]", "entry 0 is not an object"),
        (b'[{"patient":"x"}]', "`patient_id`"),
        (b'[{"patient_id":""}]', "`patient_id`"),
        (b'[{"patient_id":"p","2":{}}]', "list `2`: not a list"),
        (b'[{"patient_id":"p","2":[1]}]', "a trial is not an object"),
        (b'[{"patient_id":"p","2":[{"brief_title":"x"}]}]', "has no `NCTID`"),
        (b'[{"patient_id":"p","2":[{"NCTID":5}]}]', "has no `NCTID`"),
        (b'[{"patient_id":"p","2":[]}]', "lists no trial"),
    ],
)
def test_a_malformed_file_is_refused_by_what_is_wrong(body: bytes, message: str) -> None:
    assert message in refusal(body)


def test_load_goes_through_the_verified_read(tmp_path: Path) -> None:
    from tests.label_fixtures import good_rows

    body = sigir_bytes({"sigir-1": [trial("NCT00000001")]})
    world = write_world(tmp_path, good_rows(), body, None)
    result = load_sigir_trials(world.manifest, world.raw)
    assert result.sha256 == hashlib.sha256(body).hexdigest()
    target = world.raw / "nih-github/dataset/sigir/retrieved_trials.json"
    target.write_bytes(body + b" ")
    from nightingale_coxcomb import fetch

    with pytest.raises(fetch.CheckFailed, match="does not match the manifest"):
        load_sigir_trials(world.manifest, world.raw)


def test_the_real_sigir_file_has_2991_trials_and_none_differs_between_lists() -> None:
    """Counts only (measured 2026-12-09). ``load_sigir_trials`` refuses a file where a record differs between
    two patients' lists, so loading it at all is the "0 differ" check."""
    inputs.require(sources.SIGIR_TRIALS_ID)
    result = load_sigir_trials(inputs.MANIFEST, inputs.RAW)
    assert len(result.records) == 2991
    assert len(result.pairs) == 3141
    assert all(nct in result.records for _, nct in result.pairs)
