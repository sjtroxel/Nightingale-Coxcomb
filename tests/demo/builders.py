"""Invented records, a fake ClinicalTrials.gov and a fake splitter for the demo's tests.

Every record here is made up: the shapes follow the API's, and no text is copied from a real trial. No test
uses the network, Punkt or a real sleep.
"""

from __future__ import annotations

import datetime
import json
import re
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from nightingale_coxcomb.demo import ctgov
from nightingale_coxcomb.demo.settings import Settings, load_settings

ROOT = Path(__file__).resolve().parents[2]
SETTINGS_FILE = ROOT / "demo" / "settings.toml"
START = datetime.datetime(2026, 12, 22, 15, 0, 0, tzinfo=datetime.UTC)
US = "United States"

CANCERS = {
    "all": "Acute Lymphoblastic Leukemia",
    "medullo": "Medulloblastoma",
    "nb": "Neuroblastoma",
    "osteo": "Osteosarcoma",
}


def real_settings() -> Settings:
    return load_settings(SETTINGS_FILE)


def nct(number: int) -> str:
    return f"NCT{number:08d}"


def study(
    number: int = 1,
    *,
    title: str = "An invented study",
    minimum: str | None = None,
    maximum: str | None = None,
    official: str | None = None,
    conditions: Sequence[str] = ("Neuroblastoma",),
    keywords: Sequence[str] = (),
    locations: Sequence[tuple[str, str | None]] = ((US, "RECRUITING"),),
    with_contacts: bool = False,
) -> dict[str, Any]:
    eligibility: dict[str, Any] = {
        "eligibilityCriteria": "Inclusion Criteria:\n\n* An invented rule"
    }
    if minimum is not None:
        eligibility["minimumAge"] = minimum
    if maximum is not None:
        eligibility["maximumAge"] = maximum
    sites = []
    for index, (country, status) in enumerate(locations, start=1):
        site: dict[str, Any] = {
            "facility": f"Invented Hospital {index}",
            "city": "Somewhere",
            "state": "Nowhere",
            "country": country,
        }
        if status is not None:
            site["status"] = status
        if with_contacts:
            site["zip"] = "00000"
            site["contacts"] = [{"name": "SECRET-SITE-NAME", "phone": "555-0100"}]
        sites.append(site)
    contacts: dict[str, Any] = {"locations": sites}
    if with_contacts:
        contacts["centralContacts"] = [
            {"name": "SECRET-CENTRAL", "email": "secret@example.invalid"}
        ]
        contacts["overallOfficials"] = [{"name": "SECRET-OFFICIAL"}]
    record: dict[str, Any] = {
        "protocolSection": {
            "identificationModule": {"nctId": nct(number), "briefTitle": title},
            "statusModule": {"overallStatus": "RECRUITING"},
            "eligibilityModule": eligibility,
            "contactsLocationsModule": contacts,
            "conditionsModule": {"conditions": list(conditions), "keywords": list(keywords)},
        },
        # NLM's index, which the condition rule read until 2026-12-27. It must change nothing.
        "derivedSection": {
            "conditionBrowseModule": {"meshes": [{"id": "D000001", "term": "Misfiled"}]}
        },
    }
    if official is not None:
        record["protocolSection"]["identificationModule"]["officialTitle"] = official
    return record


def page(
    studies: Sequence[dict[str, Any]], *, total: int | None = None, token: str | None = None
) -> bytes:
    """A page as the API shapes it. Odd spacing on purpose: the fetch must save the bytes as served."""
    body: dict[str, Any] = {"studies": list(studies)}
    if total is not None:
        body["totalCount"] = total
    if token is not None:
        body["nextPageToken"] = token
    return json.dumps(body, separators=(",", " : ")).encode()


VERSION = b'{"apiVersion":"2.0.5","dataTimestamp":"2026-12-21T10:00:05"}'


class FakeClock:
    """Time that moves only when something sleeps, or a request takes ``request_seconds``."""

    def __init__(self, request_seconds: float = 0.25) -> None:
        self.time = 100.0
        self.request_seconds = request_seconds
        self.sleeps: list[float] = []

    def clock(self) -> float:
        return self.time

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.time += seconds


class FakeApi:
    """An opener: each URL answers its queued responses in order. Records when each request ran."""

    def __init__(self, clock: FakeClock) -> None:
        self.clock = clock
        self.queues: dict[str, list[ctgov.Response | Exception]] = {}
        self.calls: list[tuple[str, float, float]] = []

    def answer(self, url: str, *responses: ctgov.Response | Exception | bytes) -> None:
        self.queues.setdefault(url, []).extend(
            ctgov.Response(200, item) if isinstance(item, bytes) else item for item in responses
        )

    def __call__(self, url: str, timeout: float) -> ctgov.Response:
        started = self.clock.time
        self.clock.time += self.clock.request_seconds
        self.calls.append((url, started, self.clock.time))
        queue = self.queues.get(url)
        assert queue, f"an unexpected request: {url}"
        item = queue.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


def api_for(
    settings: Settings, clock: FakeClock, studies: dict[str, list[dict[str, Any]]] | None = None
) -> FakeApi:
    """A one-page answer for every story, and the version."""
    api = FakeApi(clock)
    for number, story in enumerate(settings.stories, start=1):
        given = (studies or {}).get(
            story.id, [study(number, conditions=(CANCERS.get(story.id, "Neuroblastoma"),))]
        )
        api.answer(ctgov.search_url(story.query_cond), page(given, total=len(given)))
    api.answer(ctgov.VERSION_URL, VERSION)
    return api


def take_snapshot(
    root: Path,
    settings: Settings,
    studies: dict[str, list[dict[str, Any]]] | None = None,
    *,
    when: datetime.datetime = START,
) -> Path:
    clock = FakeClock()
    fetched = ctgov.fetch_snapshot(
        settings,
        root,
        opener=api_for(settings, clock, studies),
        sleep=clock.sleep,
        clock=clock.clock,
        now=lambda: when,
    )
    return fetched.folder


class FakeSplitter:
    """Cuts after a full stop, question or exclamation mark followed by a space."""

    sha256 = "f" * 64

    def split(self, text: str) -> list[str]:
        return re.split(r"(?<=[.?!]) ", text)


STORY_TEXT = "Pip is five and we live in the Midwest. Pip likes drawing. We have a small dog."


def write_story(
    demo_dir: Path, story_id: str, text: str = STORY_TEXT, *, raw: bytes | None = None
) -> Path:
    folder = demo_dir / "stories" / story_id
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "story-v1.txt"
    path.write_bytes(raw if raw is not None else (text + "\n").encode())
    return path


def make_demo(tmp_path: Path) -> Path:
    """A demo folder with the real settings and four invented stories."""
    demo_dir = tmp_path / "demo"
    demo_dir.mkdir()
    (demo_dir / "settings.toml").write_bytes(SETTINGS_FILE.read_bytes())
    for story in real_settings().stories:
        write_story(demo_dir, story.id)
    return demo_dir
