"""The fetch and the reader, over a fake API: no network and no real sleep."""

from __future__ import annotations

import datetime
import hashlib
import json
import stat
import urllib.error
import urllib.request
from email.message import Message
from pathlib import Path
from typing import Any

import pytest

from nightingale_coxcomb.demo import ctgov
from nightingale_coxcomb.run import store
from tests.demo.builders import (
    START,
    VERSION,
    FakeApi,
    FakeClock,
    api_for,
    nct,
    page,
    real_settings,
    study,
    take_snapshot,
)

SETTINGS = real_settings()
BASE = "https://clinicaltrials.gov/api/v2/studies?query.cond="
TAIL = "&filter.overallStatus=RECRUITING&pageSize=1000&countTotal=true"


def test_each_storys_url_is_exactly_this() -> None:
    assert [ctgov.search_url(story.query_cond) for story in SETTINGS.stories] == [
        f"{BASE}acute%20lymphoblastic%20leukemia{TAIL}",
        f"{BASE}medulloblastoma{TAIL}",
        f"{BASE}neuroblastoma{TAIL}",
        f"{BASE}osteosarcoma{TAIL}",
    ]
    assert ctgov.search_url("a b", "x/y+z=") == f"{BASE}a%20b{TAIL}&pageToken=x%2Fy%2Bz%3D"
    assert ctgov.VERSION_URL == "https://clinicaltrials.gov/api/v2/version"


def test_the_user_agent_names_the_project_and_nobody() -> None:
    assert ctgov.USER_AGENT == (
        "nightingale-coxcomb-demo (+https://github.com/sjtroxel/Nightingale-Coxcomb)"
    )
    assert "@" not in ctgov.USER_AGENT


def test_the_real_opener_sends_the_user_agent_and_returns_an_error_status(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """``urllib`` is faked: nothing leaves the machine."""
    sent: list[urllib.request.Request] = []

    def busy(request: urllib.request.Request, timeout: float) -> Any:
        sent.append(request)
        raise urllib.error.HTTPError(request.full_url, 429, "busy", Message(), None)

    monkeypatch.setattr(urllib.request, "urlopen", busy)
    assert ctgov.urlopen(ctgov.VERSION_URL, 5.0) == ctgov.Response(429, b"")
    assert sent[0].full_url == ctgov.VERSION_URL
    assert sent[0].get_header("User-agent") == ctgov.USER_AGENT


def _fetch(root: Path, api: FakeApi, clock: FakeClock) -> ctgov.Fetched:
    return ctgov.fetch_snapshot(
        SETTINGS, root, opener=api, sleep=clock.sleep, clock=clock.clock, now=lambda: START
    )


def _two_pages(clock: FakeClock) -> FakeApi:
    """The first story in two pages; the others in one."""
    api = api_for(SETTINGS, clock)
    first = ctgov.search_url(SETTINGS.stories[0].query_cond)
    api.queues[first] = []
    api.answer(first, page([study(11), study(12)], total=3, token="next/1"))
    api.answer(ctgov.search_url(SETTINGS.stories[0].query_cond, "next/1"), page([study(13)]))
    return api


def test_two_pages_are_followed_saved_as_served_and_read_back(tmp_path: Path) -> None:
    clock = FakeClock()
    api = _two_pages(clock)
    fetched = _fetch(tmp_path, api, clock)
    folder = tmp_path / "2026-12-22"
    assert fetched.folder == folder
    assert fetched.studies == {"all": 3, "medullo": 1, "nb": 1, "osteo": 1}
    assert [url for url, _, _ in api.calls] == [
        ctgov.search_url("acute lymphoblastic leukemia"),
        ctgov.search_url("acute lymphoblastic leukemia", "next/1"),
        ctgov.search_url("medulloblastoma"),
        ctgov.search_url("neuroblastoma"),
        ctgov.search_url("osteosarcoma"),
        ctgov.VERSION_URL,
    ]
    assert (folder / "all-1.json").read_bytes() == page(
        [study(11), study(12)], total=3, token="next/1"
    )
    assert (folder / "all-2.json").read_bytes() == page([study(13)])
    assert (folder / "version.json").read_bytes() == VERSION
    assert json.loads((folder / "all-2.meta.json").read_bytes()) == {
        "url": ctgov.search_url("acute lymphoblastic leukemia", "next/1"),
        "utc_time": "2026-12-22T15:00:00Z",
        "http_status": 200,
    }
    snapshot = ctgov.load_snapshot(folder)
    assert (snapshot.date, snapshot.api_version, snapshot.data_timestamp) == (
        "2026-12-22",
        "2.0.5",
        "2026-12-21T10:00:05",
    )
    assert [ctgov.nct_id_of(s, "x") for s in snapshot.studies["all"]] == [nct(11), nct(12), nct(13)]
    assert snapshot.first_urls["nb"] == ctgov.search_url("neuroblastoma")


def test_every_file_is_read_only_and_the_sums_are_correct_and_written_last(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    written: list[str] = []
    real = store.write_once

    def recording(path: Path, data: bytes) -> None:
        written.append(path.name)
        real(path, data)

    monkeypatch.setattr(store, "write_once", recording)
    folder = take_snapshot(tmp_path, SETTINGS)
    assert written[-1] == "SHA256SUMS" and written.count("SHA256SUMS") == 1
    names = sorted(path.name for path in folder.iterdir())
    assert sorted(written) == names and len(names) == 11
    for path in folder.iterdir():
        assert stat.S_IMODE(path.stat().st_mode) == 0o444, path.name
    lines = (folder / "SHA256SUMS").read_text().splitlines()
    assert lines == [
        f"{hashlib.sha256((folder / name).read_bytes()).hexdigest()}  {name}"
        for name in names
        if name != "SHA256SUMS"
    ]


def test_at_least_a_second_passes_between_one_request_and_the_next(tmp_path: Path) -> None:
    clock = FakeClock(request_seconds=0.25)
    api = _two_pages(clock)
    _fetch(tmp_path, api, clock)
    gaps = [start - api.calls[i][2] for i, (_, start, _) in enumerate(api.calls[1:])]
    assert len(gaps) == 5 and all(gap >= 1.0 - 1e-9 for gap in gaps)
    assert clock.sleeps == pytest.approx([1.0] * 5)


def test_a_429_waits_ten_seconds_and_retries(tmp_path: Path) -> None:
    clock = FakeClock()
    api = api_for(SETTINGS, clock)
    url = ctgov.search_url("medulloblastoma")
    api.queues[url].insert(0, ctgov.Response(429, b""))
    _fetch(tmp_path, api, clock)
    assert 10.0 in clock.sleeps and 30.0 not in clock.sleeps
    assert [u for u, _, _ in api.calls].count(url) == 2


def test_two_429s_then_success(tmp_path: Path) -> None:
    clock = FakeClock()
    api = api_for(SETTINGS, clock)
    url = ctgov.search_url("medulloblastoma")
    api.queues[url][:0] = [ctgov.Response(429, b""), ctgov.Response(429, b"")]
    _fetch(tmp_path, api, clock)
    assert [s for s in clock.sleeps if s > 1] == [10.0, 30.0]


def test_three_429s_stop(tmp_path: Path) -> None:
    clock = FakeClock()
    api = api_for(SETTINGS, clock)
    url = ctgov.search_url("acute lymphoblastic leukemia")
    api.queues[url] = [ctgov.Response(429, b"")] * 3
    with pytest.raises(ctgov.FetchError, match="HTTP 429"):
        _fetch(tmp_path, api, clock)
    assert len(api.calls) == 3
    assert not (tmp_path / "2026-12-22").exists(), "nothing was answered, so nothing is left"


@pytest.mark.parametrize(
    "failure", [ctgov.Response(500, b""), ctgov.Response(404, b""), OSError("down")]
)
def test_any_other_failure_stops_and_leaves_no_sums(
    tmp_path: Path, failure: ctgov.Response | Exception
) -> None:
    clock = FakeClock()
    api = api_for(SETTINGS, clock)
    api.queues[ctgov.search_url("neuroblastoma")] = [failure]
    with pytest.raises(ctgov.FetchError):
        _fetch(tmp_path, api, clock)
    folder = tmp_path / "2026-12-22"
    assert (folder / "all-1.json").exists() and not (folder / "nb-1.json").exists()
    assert not (folder / "SHA256SUMS").exists()
    with pytest.raises(ctgov.SnapshotError, match="incomplete"):
        ctgov.load_snapshot(folder)
    assert ctgov.latest_snapshot(tmp_path) is None


@pytest.mark.parametrize(
    ("body", "says"),
    [
        (page([study(1)], total=2), "`totalCount` is 2 but 1"),
        (page([study(1)]), "`totalCount` is missing"),
        (page([study(1), study(1)], total=2), "twice"),
        (b'{"totalCount": 0}', "`studies` is missing"),
        (b'{"totalCount": 1, "studies": [{}]}', "nctId"),
        (b'{"totalCount": 1, "studies": [{"protocolSection": {"identificationModule": '
         b'{"nctId": "NCT1"}}}]}', "not NCT and 8 digits"),
        (b"[]", "not a JSON object"),
        (b"<html>", "not JSON"),
        (b'{"totalCount": 0, "studies": [], "nextPageToken": 5}', "nextPageToken"),
    ],
)  # fmt: skip
def test_a_bad_page_refuses_and_writes_nothing_more(tmp_path: Path, body: bytes, says: str) -> None:
    clock = FakeClock()
    api = api_for(SETTINGS, clock)
    api.queues[ctgov.search_url("acute lymphoblastic leukemia")] = [ctgov.Response(200, body)]
    with pytest.raises(ctgov.SnapshotError, match=says):
        _fetch(tmp_path, api, clock)
    folder = tmp_path / "2026-12-22"
    assert sorted(p.name for p in folder.iterdir()) == ["all-1.json", "all-1.meta.json"]


def test_a_repeated_nct_across_pages_refuses(tmp_path: Path) -> None:
    clock = FakeClock()
    api = _two_pages(clock)
    second = ctgov.search_url("acute lymphoblastic leukemia", "next/1")
    api.queues[second] = [ctgov.Response(200, page([study(12)]))]
    with pytest.raises(ctgov.SnapshotError, match=f"{nct(12)} is in this story's results twice"):
        _fetch(tmp_path, api, clock)


def test_a_bad_version_refuses_before_the_sums(tmp_path: Path) -> None:
    clock = FakeClock()
    api = api_for(SETTINGS, clock)
    api.queues[ctgov.VERSION_URL] = [ctgov.Response(200, b'{"apiVersion": "2.0.5"}')]
    with pytest.raises(ctgov.SnapshotError, match="dataTimestamp"):
        _fetch(tmp_path, api, clock)
    assert not (tmp_path / "2026-12-22" / "SHA256SUMS").exists()


@pytest.mark.parametrize("complete", [True, False])
def test_an_existing_dated_folder_is_refused_before_any_request(
    tmp_path: Path, complete: bool
) -> None:
    if complete:
        take_snapshot(tmp_path, SETTINGS)
    else:
        (tmp_path / "2026-12-22").mkdir()
    clock = FakeClock()
    api = FakeApi(clock)
    with pytest.raises(ctgov.FetchError, match="never fetched again"):
        _fetch(tmp_path, api, clock)
    assert api.calls == []


def test_the_folder_is_named_for_the_utc_date_the_run_starts(tmp_path: Path) -> None:
    late = datetime.datetime(2026, 12, 31, 23, 59, tzinfo=datetime.UTC)
    assert take_snapshot(tmp_path, SETTINGS, when=late).name == "2026-12-31"


# --- the reader --------------------------------------------------------------


def _unlock(folder: Path) -> None:
    for path in folder.iterdir():
        path.chmod(0o644)


def test_a_changed_missing_or_extra_file_is_refused(tmp_path: Path) -> None:
    folder = take_snapshot(tmp_path, SETTINGS)
    _unlock(folder)
    original = (folder / "nb-1.json").read_bytes()

    (folder / "nb-1.json").write_bytes(original + b" ")
    with pytest.raises(ctgov.SnapshotError, match=r"nb-1\.json does not match"):
        ctgov.load_snapshot(folder)
    (folder / "nb-1.json").unlink()
    with pytest.raises(ctgov.SnapshotError, match="listed in SHA256SUMS and missing"):
        ctgov.load_snapshot(folder)
    (folder / "nb-1.json").write_bytes(original)
    ctgov.load_snapshot(folder)
    (folder / "extra.json").write_bytes(b"{}")
    with pytest.raises(ctgov.SnapshotError, match=r"extra\.json is not listed"):
        ctgov.load_snapshot(folder)
    (folder / "extra.json").unlink()
    (folder / "sub").mkdir()
    with pytest.raises(ctgov.SnapshotError, match="not a plain file"):
        ctgov.load_snapshot(folder)


@pytest.mark.parametrize("sums", [b"", b"abc  nb-1.json\n", b"not a line\n", None])
def test_a_bad_or_absent_sums_file_is_refused(tmp_path: Path, sums: bytes | None) -> None:
    folder = take_snapshot(tmp_path, SETTINGS)
    _unlock(folder)
    (folder / "SHA256SUMS").unlink()
    if sums is not None:
        (folder / "SHA256SUMS").write_bytes(sums)
    with pytest.raises(ctgov.SnapshotError):
        ctgov.load_snapshot(folder)


def _resum(folder: Path) -> None:
    names = sorted(p.name for p in folder.iterdir() if p.name != "SHA256SUMS")
    (folder / "SHA256SUMS").write_text(
        "".join(f"{hashlib.sha256((folder / n).read_bytes()).hexdigest()}  {n}\n" for n in names)
    )


@pytest.mark.parametrize(
    ("change", "says"),
    [
        (lambda f: (f / "nb-1.meta.json").unlink(), "has no nb-1.meta.json"),
        (lambda f: (f / "version.json").unlink(), "has no version.json"),
        (lambda f: (f / "notes.txt").write_bytes(b"x"), "not a snapshot file"),
        (lambda f: (f / "nb-1.json").rename(f / "nb-2.json"), "not a snapshot file|missing a page"),
        (lambda f: (f / "nb-1.json").write_bytes(page([study(1)], total=1, token="t")), "tokens"),
        (lambda f: (f / "nb-1.json").write_bytes(page([study(1)], total=4)), "totalCount"),
        (lambda f: (f / "nb-1.meta.json").write_bytes(b'{"url": "u"}'), "malformed"),
    ],
)
def test_the_reader_checks_the_shape_even_when_the_hashes_agree(
    tmp_path: Path, change: object, says: str
) -> None:
    folder = take_snapshot(tmp_path, SETTINGS)
    _unlock(folder)
    change(folder)  # type: ignore[operator]
    _resum(folder)
    with pytest.raises(ctgov.SnapshotError, match=says):
        ctgov.load_snapshot(folder)


def test_latest_snapshot_is_the_newest_complete_dated_folder(tmp_path: Path) -> None:
    assert ctgov.latest_snapshot(tmp_path / "none") is None
    for day in (1, 3):
        take_snapshot(tmp_path, SETTINGS, when=datetime.datetime(2027, 1, day, tzinfo=datetime.UTC))
    (tmp_path / "2027-01-09").mkdir()  # incomplete
    (tmp_path / "zz").mkdir()
    latest = ctgov.latest_snapshot(tmp_path)
    assert latest is not None and latest.name == "2027-01-03"
    with pytest.raises(ctgov.SnapshotError, match="named for its date"):
        ctgov.load_snapshot(tmp_path / "zz")
