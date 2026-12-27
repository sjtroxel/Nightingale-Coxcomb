from __future__ import annotations

import datetime
import json
from pathlib import Path

import pytest

from nightingale_coxcomb.demo import ctgov, selection
from tests.demo.builders import make_demo, nct, real_settings, study, take_snapshot

SETTINGS = real_settings()
NB_STUDIES = [
    study(9),
    study(2, minimum="30 Years", conditions=["Glioma"]),
    study(5, locations=[("Canada", "RECRUITING")]),
    study(7, minimum="30 Years"),
]


def test_the_files_their_counts_and_their_order(tmp_path: Path) -> None:
    demo_dir = make_demo(tmp_path)
    take_snapshot(demo_dir / "snapshot", SETTINGS, {"nb": NB_STUDIES})
    counts = selection.write(SETTINGS, demo_dir)
    assert (counts["nb"].fetched, counts["nb"].passed) == (4, 1)
    assert sorted(p.name for p in (demo_dir / "selection").iterdir()) == [
        "all.json", "medullo.json", "nb.json", "osteo.json"
    ]  # fmt: skip
    record = json.loads((demo_dir / "selection" / "nb.json").read_bytes())
    assert record["schema_version"] == 1 and record["story_id"] == "nb"
    assert record["snapshot_date"] == "2026-12-22" and record["rules_applied"] == [1, 2, 3]
    assert record["counts"] == {
        "fetched": 4,
        "passed": 1,
        "set_aside": 3,
        "set_aside_by_rule": {"1": 2, "2": 1, "3": 1},
    }
    assert [s["nct_id"] for s in record["studies"]] == [nct(2), nct(5), nct(7), nct(9)]
    assert record["studies"][-1] == {
        "nct_id": nct(9),
        "brief_title": "An invented study",
        "passed": True,
        "reasons": [],
        "us_sites": [
            {"facility": "Invented Hospital 1", "city": "Somewhere", "state": "Nowhere",
             "status": "RECRUITING"}
        ],
    }  # fmt: skip
    assert [r["rule"] for r in record["studies"][0]["reasons"]] == [1, 2]


def test_the_same_snapshot_gives_the_same_bytes(tmp_path: Path) -> None:
    demo_dir = make_demo(tmp_path)
    folder = take_snapshot(demo_dir / "snapshot", SETTINGS, {"nb": NB_STUDIES})
    snapshot = ctgov.load_snapshot(folder)
    first = selection.build(SETTINGS, snapshot)
    again = selection.build(SETTINGS, ctgov.load_snapshot(folder))
    assert {k: v for k, (v, _) in first.items()} == {k: v for k, (v, _) in again.items()}
    body = first["nb"][0]
    assert body.endswith(b"}\n") and b'\n  "counts"' in body
    selection.write(SETTINGS, demo_dir)
    selection.write(SETTINGS, demo_dir)  # derived: may be rewritten
    assert (demo_dir / "selection" / "nb.json").read_bytes() == body


def test_it_reads_the_latest_complete_snapshot(tmp_path: Path) -> None:
    demo_dir = make_demo(tmp_path)
    take_snapshot(demo_dir / "snapshot", SETTINGS, {"nb": NB_STUDIES})
    later = datetime.datetime(2027, 1, 2, tzinfo=datetime.UTC)
    take_snapshot(demo_dir / "snapshot", SETTINGS, when=later)
    (demo_dir / "snapshot" / "2027-02-01").mkdir()
    assert selection.write(SETTINGS, demo_dir)["nb"].fetched == 1


def test_no_complete_snapshot_is_refused(tmp_path: Path) -> None:
    demo_dir = make_demo(tmp_path)
    with pytest.raises(selection.SelectionError, match="no complete snapshot"):
        selection.write(SETTINGS, demo_dir)
    assert not (demo_dir / "selection").exists()


def test_a_snapshot_of_other_stories_or_another_query_is_refused(tmp_path: Path) -> None:
    folder = take_snapshot(tmp_path, SETTINGS)
    snapshot = ctgov.load_snapshot(folder)
    studies = dict(snapshot.studies)
    del studies["nb"]
    short = ctgov.Snapshot("2026-12-22", "2", "t", studies, snapshot.first_urls)
    with pytest.raises(selection.SelectionError, match="holds the stories"):
        selection.build(SETTINGS, short)
    urls = {**snapshot.first_urls, "nb": ctgov.search_url("neuroblastoma, relapsed")}
    other = ctgov.Snapshot("2026-12-22", "2", "t", snapshot.studies, urls)
    with pytest.raises(selection.SelectionError, match="story nb: the snapshot's request"):
        selection.build(SETTINGS, other)
