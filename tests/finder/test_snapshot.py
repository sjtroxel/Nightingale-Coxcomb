"""``finder/snapshot.py`` and ``finder/live.py``, on an invented registry. No network and no real clock."""

from __future__ import annotations

import datetime
import json
import urllib.parse
from pathlib import Path
from typing import Any

import pytest

from nightingale_coxcomb.demo import ctgov
from nightingale_coxcomb.finder import live, snapshot
from nightingale_coxcomb.finder.cancers import Cancers, load_cancers
from tests.demo.builders import study

NOW = datetime.datetime(2026, 12, 28, 15, 0, tzinfo=datetime.UTC)
WHOLE = load_cancers()
LISTED = Cancers(
    groups=tuple(group for group in WHOLE.groups if group.id == "solid"),
    cancers=tuple(cancer for cancer in WHOLE.cancers if cancer.id in ("nb", "rb")),
)


def record(number: int, condition: str, **change: Any) -> dict[str, Any]:
    made = study(conditions=[condition], **change)
    made["protocolSection"]["identificationModule"]["nctId"] = f"NCT{number:08}"
    return made


class Registry:
    """Answers a search from ``answers``, and a request by number from every record it knows."""

    def __init__(self, answers: dict[str, list[dict[str, Any]]]) -> None:
        self.answers = answers
        self.stamps = ["2026-12-28T10:00:05"]
        self.asked: list[dict[str, str]] = []
        self.lose: str | None = None

    def __call__(self, url: str, timeout: float) -> ctgov.Response:
        if url == ctgov.VERSION_URL:
            stamp = self.stamps.pop(0) if len(self.stamps) > 1 else self.stamps[0]
            return self.reply({"apiVersion": "2", "dataTimestamp": stamp})
        asked = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(url).query))
        self.asked.append(asked)
        if "filter.ids" in asked:
            known = {ctgov.nct_id_of(s, "x"): s for rows in self.answers.values() for s in rows}
            wanted = [i for i in asked["filter.ids"].split(",") if i != self.lose]
            return self.reply({"studies": [known[nct_id] for nct_id in wanted]})
        rows = self.answers[asked["query.cond"]]
        if len(rows) > 1 and "pageToken" not in asked:  # two pages, when there is enough for two
            return self.reply({"studies": rows[:1], "nextPageToken": "next"})
        return self.reply({"studies": rows[1:] if "pageToken" in asked else rows})

    @staticmethod
    def reply(value: Any) -> ctgov.Response:
        return ctgov.Response(200, json.dumps(value).encode())


def registry() -> Registry:
    shared = record(1, "Neuroblastoma")
    return Registry(
        {
            "neuroblastoma": [shared, record(2, "Asthma")],
            "retinoblastoma": [record(3, "Retinoblastoma")],
            "solid tumor": [shared, record(4, "Solid Tumor")],
        }
    )


def take(root: Path, served: Registry) -> snapshot.Fetched:
    return snapshot.fetch(
        LISTED, root, opener=served, sleep=lambda _: None, clock=lambda: 0.0, now=lambda: NOW
    )


def test_each_trial_is_saved_once_and_every_search_says_what_it_returned(tmp_path: Path) -> None:
    served = registry()
    done = take(tmp_path, served)
    assert (done.searches, done.studies) == (3, 4)
    found = snapshot.load(done.folder)
    assert list(found.studies) == [f"NCT{n:08}" for n in (1, 2, 3, 4)]
    assert found.returned == {
        "cancer-nb": ("NCT00000001", "NCT00000002"),
        "cancer-rb": ("NCT00000003",),
        "group-solid": ("NCT00000001", "NCT00000004"),
    }
    assert found.data_timestamp == "2026-12-28T10:00:05"


def test_a_search_asks_for_numbers_only_and_never_for_an_age_or_a_state(tmp_path: Path) -> None:
    served = registry()
    take(tmp_path, served)
    searches = [asked for asked in served.asked if "query.cond" in asked]
    assert {asked["fields"] for asked in searches} == {"NCTId"}
    for asked in searches:
        assert asked["query.locn"] == "United States"
        assert asked["aggFilters"] == "ages:child"
        assert set(asked) <= {
            *("query.cond", "query.locn", "filter.overallStatus", "aggFilters"),
            *("fields", "pageSize", "countTotal", "pageToken"),
        }


def test_no_contact_detail_is_ever_asked_for() -> None:
    assert not [
        field for field in snapshot.PAGE_FIELDS if "Contact" in field or "Official" in field[8:]
    ]


def test_a_snapshot_is_never_taken_twice_in_a_day(tmp_path: Path) -> None:
    take(tmp_path, registry())
    with pytest.raises(ctgov.FetchError, match="never fetched again in place"):
        take(tmp_path, registry())


def test_a_search_with_no_trials_is_a_failure_not_an_answer(tmp_path: Path) -> None:
    served = registry()
    served.answers["retinoblastoma"] = []
    with pytest.raises(ctgov.FetchError, match="cancer-rb: the search returned no trial"):
        take(tmp_path, served)


def test_a_missing_trial_or_new_data_midway_leaves_an_incomplete_folder(tmp_path: Path) -> None:
    served = registry()
    served.lose = "NCT00000003"
    with pytest.raises(ctgov.FetchError, match="not exactly the trials"):
        take(tmp_path / "a", served)
    served = registry()
    served.stamps = ["2026-12-28T10:00:05", "2026-12-29T10:00:05"]
    with pytest.raises(ctgov.FetchError, match="refreshed its data"):
        take(tmp_path / "b", served)
    for root in (tmp_path / "a", tmp_path / "b"):
        with pytest.raises(snapshot.SnapshotError, match="no complete snapshot"):
            snapshot.latest(root)


def test_a_changed_file_is_refused(tmp_path: Path) -> None:
    folder = take(tmp_path, registry()).folder
    page = folder / "studies-1.json"
    page.chmod(0o644)
    page.write_bytes(page.read_bytes().replace(b"Neuroblastoma", b"Neuroblastomb"))
    with pytest.raises(ctgov.SnapshotError, match=r"studies-1\.json does not match"):
        snapshot.load(folder)


def test_live_says_what_is_new_what_is_gone_and_what_names_nothing(tmp_path: Path) -> None:
    before = snapshot.load(take(tmp_path, registry()).folder)
    served = registry()
    served.answers["neuroblastoma"] = [record(2, "Asthma"), record(5, "Neuroblastoma")]
    lines = live.report(LISTED, before, opener=served, sleep=lambda _: None, clock=lambda: 0.0)
    row = next(line for line in lines if line.startswith("nb "))
    assert row.split() == ["nb", "2", "1", "1", "+NCT00000005", "-NCT00000001"]
    assert next(line for line in lines if line.startswith("rb ")).split()[-1] == "none"
    assert any(line.startswith("  NCT00000002") and line.endswith("| Asthma") for line in lines)
    assert lines[-1] == "every cancer lists at least one trial"


def test_live_says_when_a_cancer_lists_nothing(tmp_path: Path) -> None:
    before = snapshot.load(take(tmp_path, registry()).folder)
    served = registry()
    served.answers["retinoblastoma"] = [record(6, "Asthma")]
    lines = live.report(LISTED, before, opener=served, sleep=lambda _: None, clock=lambda: 0.0)
    assert lines[-1] == "NO TRIAL IS LISTED FOR: rb"


def test_live_reads_every_trial_again_and_says_what_changed(tmp_path: Path) -> None:
    before = snapshot.load(take(tmp_path, registry()).folder)

    def again(served: Registry) -> list[str]:
        return live.reread(
            LISTED,
            before,
            ["NCT00000001", "NCT00000003", "NCT00000004"],
            ["NCT00000001"],
            opener=served,
            sleep=lambda _: None,
            clock=lambda: 0.0,
        )

    assert again(registry()) == [
        "group-solid: returned 2, was 2; none new or gone",
        "read again: 4 trials, 3 with a page here and 1 of those with plain words",
        "no answer for: 0, 0 with a page",
        "RULES CHANGED: 0, 0 with a page",
        "no longer recruiting: 0, 0 with a page",
        "another fact changed: 0, 0 with a page",
    ]

    served = registry()
    first = served.answers["neuroblastoma"][0]["protocolSection"]
    first["eligibilityModule"]["eligibilityCriteria"] += " "  # one space, as a trial's page has it
    third = served.answers["retinoblastoma"][0]["protocolSection"]
    third["statusModule"]["overallStatus"] = "COMPLETED"
    fourth = served.answers["solid tumor"][1]["protocolSection"]
    fourth["identificationModule"]["briefTitle"] = "Another title"
    served.lose = "NCT00000002"
    served.answers["solid tumor"].append(record(9, "Solid Tumor"))
    assert again(served) == [
        "group-solid: returned 3, was 2; +NCT00000009",
        "read again: 4 trials, 3 with a page here and 1 of those with plain words",
        "no answer for: 1, 0 with a page",
        "  NCT00000002",
        "RULES CHANGED: 1, 1 with a page",
        "  NCT00000001 (plain words)",
        "no longer recruiting: 1, 1 with a page",
        "  NCT00000003 (page)",
        "another fact changed: 1, 1 with a page",
        "  NCT00000004 (page)",
    ]


def test_live_ignores_a_new_date_alone(tmp_path: Path) -> None:
    before = snapshot.load(take(tmp_path, registry()).folder)
    served = registry()
    dated = served.answers["retinoblastoma"][0]["protocolSection"]["statusModule"]
    dated["lastUpdatePostDateStruct"] = {"date": "2027-01-02"}
    lines = live.reread(
        LISTED, before, [], [], opener=served, sleep=lambda _: None, clock=lambda: 0.0
    )
    assert "another fact changed: 0, 0 with a page" in lines
