"""The ClinicalTrials.gov snapshot: the one fetch, and the one reader (Part A IMPLEMENTATION doc §8).

**The fetch** asks for each story's recruiting studies, page by page, then for ``/version``. Every response is
saved as served, write-once, before it is parsed, beside the request that made it; ``SHA256SUMS`` is written
last, so a folder without it is incomplete. A dated folder is never fetched into twice. The rate is at most
one request a second, with two back-offs on HTTP 429 (``docs/DATA-LICENSES.md``).

**The reader** (``load_snapshot``) is the only way any other code reads a snapshot: it verifies every file
against ``SHA256SUMS`` and parses the very bytes it verified.

The network, the sleep and the clocks are arguments, so no test uses any of them.

The trial finder's snapshot (``finder/snapshot.py``, Phase 6.5) uses the client and the checks here.
"""

from __future__ import annotations

import datetime
import hashlib
import http.client
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from nightingale_coxcomb.demo import DEMO_DIR, DemoError, to_json_bytes
from nightingale_coxcomb.demo.settings import Settings
from nightingale_coxcomb.run import store

SNAPSHOTS = DEMO_DIR / "snapshot"
API = "https://clinicaltrials.gov/api/v2"
USER_AGENT = "nightingale-coxcomb-demo (+https://github.com/sjtroxel/Nightingale-Coxcomb)"
PAGE_SIZE = 1000
MIN_GAP_SECONDS = 1.0
BACKOFF_SECONDS = (10.0, 30.0)  # the waits after the first and second HTTP 429
TIMEOUT_SECONDS = 120.0

SUMS = "SHA256SUMS"
VERSION = "version.json"
VERSION_META = "version.meta.json"

DATED = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
NCT_ID = re.compile(r"NCT[0-9]{8}")
_PAGE = re.compile(r"([a-z]+)-([1-9][0-9]*)\.json")
_SUM_LINE = re.compile(r"([0-9a-f]{64})  ([a-z0-9][a-z0-9.-]*)")


class FetchError(DemoError):
    """The fetch stopped. Nothing more is written."""


class SnapshotError(DemoError):
    """A snapshot is incomplete, changed or malformed."""


@dataclass(frozen=True)
class Response:
    status: int
    body: bytes


# Takes (url, timeout in seconds). A network failure raises OSError or http.client.HTTPException.
Opener = Callable[[str, float], Response]


def urlopen(url: str, timeout: float) -> Response:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return Response(response.status, response.read())
    except urllib.error.HTTPError as error:
        return Response(error.code, b"")


def utc_now() -> datetime.datetime:
    return datetime.datetime.now(datetime.UTC)


def search_url(query_cond: str, page_token: str | None = None) -> str:
    """One page of the recruiting studies for a condition. The parameters' order is fixed."""
    params = [
        ("query.cond", query_cond),
        ("filter.overallStatus", "RECRUITING"),
        ("pageSize", str(PAGE_SIZE)),
        ("countTotal", "true"),
    ]
    if page_token is not None:
        params.append(("pageToken", page_token))
    return f"{API}/studies?{urllib.parse.urlencode(params, quote_via=urllib.parse.quote)}"


VERSION_URL = f"{API}/version"


# --- the checks the fetch and the reader share -------------------------------


def json_object(body: bytes, where: str) -> dict[str, Any]:
    try:
        value = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise SnapshotError(f"{where}: not JSON") from error
    if not isinstance(value, dict):
        raise SnapshotError(f"{where}: not a JSON object")
    return value


def nct_id_of(study: Any, where: str) -> str:
    try:
        nct_id = study["protocolSection"]["identificationModule"]["nctId"]
    except (KeyError, TypeError) as error:
        raise SnapshotError(
            f"{where}: a study has no `protocolSection.identificationModule.nctId`"
        ) from error
    if not isinstance(nct_id, str) or not NCT_ID.fullmatch(nct_id):
        raise SnapshotError(f"{where}: a study's `nctId` is not NCT and 8 digits")
    return nct_id


class _Collected:
    """One story's studies, page by page: no repeated NCT ID, and as many as the first page counted."""

    def __init__(self, story_id: str) -> None:
        self.story_id = story_id
        self.studies: list[dict[str, Any]] = []
        self.pages = 0
        self._total: int | None = None
        self._seen: set[str] = set()

    def add(self, body: bytes) -> str | None:
        """Take a page's body. Returns the next page's token, or None after the last page."""
        self.pages += 1
        where = f"{self.story_id} page {self.pages}"
        page = json_object(body, where)
        if self.pages == 1:
            total = page.get("totalCount")
            if isinstance(total, bool) or not isinstance(total, int) or total < 0:
                raise SnapshotError(f"{where}: `totalCount` is missing or not a count")
            self._total = total
        studies = page.get("studies")
        if not isinstance(studies, list):
            raise SnapshotError(f"{where}: `studies` is missing or not a list")
        for study in studies:
            nct_id = nct_id_of(study, where)
            if nct_id in self._seen:
                raise SnapshotError(f"{where}: {nct_id} is in this story's results twice")
            self._seen.add(nct_id)
            self.studies.append(study)
        if "nextPageToken" not in page:
            return None
        token = page["nextPageToken"]
        if not isinstance(token, str) or not token:
            raise SnapshotError(f"{where}: `nextPageToken` is not a non-empty string")
        return token

    def finish(self) -> None:
        if self._total != len(self.studies):
            raise SnapshotError(
                f"{self.story_id}: `totalCount` is {self._total} but {len(self.studies)} studies "
                f"were collected"
            )


def version_fields(body: bytes) -> tuple[str, str]:
    version = json_object(body, VERSION)
    values = []
    for key in ("apiVersion", "dataTimestamp"):
        value = version.get(key)
        if not isinstance(value, str) or not value:
            raise SnapshotError(f"{VERSION}: `{key}` is missing or not a string")
        values.append(value)
    return values[0], values[1]


# --- the fetch ---------------------------------------------------------------


@dataclass
class Client:
    """One request at a time, at least ``MIN_GAP_SECONDS`` after the last one ended."""

    opener: Opener
    sleep: Callable[[float], None]
    clock: Callable[[], float]
    ended: float | None = None

    def _once(self, url: str) -> Response:
        if self.ended is not None:
            wait = MIN_GAP_SECONDS - (self.clock() - self.ended)
            if wait > 0:
                self.sleep(wait)
        try:
            return self.opener(url, TIMEOUT_SECONDS)
        except (OSError, http.client.HTTPException) as error:
            raise FetchError(f"the request failed ({type(error).__name__}): {url}") from error
        finally:
            self.ended = self.clock()

    def get(self, url: str) -> Response:
        """A 200 response, after at most two back-offs on 429. Anything else stops the run."""
        response = self._once(url)
        for wait in BACKOFF_SECONDS:
            if response.status != 429:
                break
            self.sleep(wait)
            response = self._once(url)
        if response.status != 200:
            raise FetchError(f"HTTP {response.status}: {url}")
        return response


@dataclass(frozen=True)
class Fetched:
    folder: Path
    studies: dict[str, int]  # per story, in id order
    data_timestamp: str


def fetch_snapshot(
    settings: Settings,
    root: Path = SNAPSHOTS,
    *,
    opener: Opener = urlopen,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
    now: Callable[[], datetime.datetime] = utc_now,
) -> Fetched:
    """Fetch every story's recruiting studies into ``<root>/<today, UTC>/``, write-once."""
    folder = root / now().strftime("%Y-%m-%d")
    if folder.exists():
        raise FetchError(f"{folder} exists: a snapshot is never fetched again in place")
    client = Client(opener, sleep, clock)
    made = False

    def save(name: str, url: str, response: Response) -> None:
        # The folder is made at the first response, so a run that reaches nothing leaves nothing.
        nonlocal made
        if not made:
            folder.mkdir(parents=True, exist_ok=False)
            made = True
        store.write_once(folder / name, response.body)
        meta = {
            "url": url,
            "utc_time": now().strftime("%Y-%m-%dT%H:%M:%SZ"),
            "http_status": response.status,
        }
        store.write_once(folder / name.replace(".json", ".meta.json"), to_json_bytes(meta))

    counts: dict[str, int] = {}
    for story in settings.stories:
        collected = _Collected(story.id)
        token: str | None = None
        seen_tokens: set[str] = set()
        while True:
            url = search_url(story.query_cond, token)
            response = client.get(url)
            save(f"{story.id}-{collected.pages + 1}.json", url, response)
            token = collected.add(response.body)
            if token is None:
                break
            if token in seen_tokens:
                raise FetchError(f"{story.id}: the API repeated a page token")
            seen_tokens.add(token)
        collected.finish()
        counts[story.id] = len(collected.studies)

    response = client.get(VERSION_URL)
    save(VERSION, VERSION_URL, response)
    _, data_timestamp = version_fields(response.body)

    sums = "".join(
        f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.name}\n"
        for path in sorted(folder.iterdir(), key=lambda path: path.name)
    )
    store.write_once(folder / SUMS, sums.encode("utf-8"))
    return Fetched(folder, counts, data_timestamp)


# --- the reader --------------------------------------------------------------


@dataclass(frozen=True)
class Snapshot:
    date: str  # the folder's name
    api_version: str
    data_timestamp: str
    studies: dict[str, tuple[dict[str, Any], ...]]  # per story, in page order
    first_urls: dict[str, str]  # the URL of each story's first page


def verified_bodies(folder: Path) -> dict[str, bytes]:
    """Every file of the folder, checked against ``SHA256SUMS``: none missing, extra or changed."""
    try:
        listed = (folder / SUMS).read_bytes().decode("ascii")
    except FileNotFoundError as error:
        raise SnapshotError(f"{folder} has no {SUMS}: the snapshot is incomplete") from error
    except (OSError, UnicodeDecodeError) as error:
        raise SnapshotError(f"{folder}/{SUMS} cannot be read") from error
    if not listed.endswith("\n"):
        raise SnapshotError(f"{folder}/{SUMS} does not end with a newline")
    wanted: dict[str, str] = {}
    for number, line in enumerate(listed[:-1].split("\n"), start=1):
        found = _SUM_LINE.fullmatch(line)
        if found is None or found.group(2) == SUMS or found.group(2) in wanted:
            raise SnapshotError(f"{folder}/{SUMS}: line {number} is malformed or repeated")
        wanted[found.group(2)] = found.group(1)
    present = set()
    for path in folder.iterdir():
        if path.is_symlink() or not path.is_file():
            raise SnapshotError(f"{path} is not a plain file")
        present.add(path.name)
    present.discard(SUMS)
    if missing := sorted(set(wanted) - present):
        raise SnapshotError(f"{folder}: {missing[0]} is listed in {SUMS} and missing")
    if extra := sorted(present - set(wanted)):
        raise SnapshotError(f"{folder}: {extra[0]} is not listed in {SUMS}")
    bodies = {}
    for name in sorted(wanted):
        body = (folder / name).read_bytes()
        if hashlib.sha256(body).hexdigest() != wanted[name]:
            raise SnapshotError(f"{folder}: {name} does not match {SUMS}")
        bodies[name] = body
    return bodies


def _meta_url(bodies: dict[str, bytes], name: str) -> str:
    meta_name = name.replace(".json", ".meta.json")
    if meta_name not in bodies:
        raise SnapshotError(f"{name} has no {meta_name}")
    meta = json_object(bodies[meta_name], meta_name)
    url, utc_time, status = (meta.get(key) for key in ("url", "utc_time", "http_status"))
    if not isinstance(url, str) or not isinstance(utc_time, str) or status != 200:
        raise SnapshotError(
            f"{meta_name}: `url`, `utc_time` or `http_status` is missing or malformed"
        )
    return url


def load_snapshot(folder: Path) -> Snapshot:
    if not DATED.fullmatch(folder.name):
        raise SnapshotError(f"{folder}: a snapshot's folder is named for its date")
    bodies = verified_bodies(folder)
    if VERSION not in bodies:
        raise SnapshotError(f"{folder} has no {VERSION}")
    _meta_url(bodies, VERSION)
    api_version, data_timestamp = version_fields(bodies[VERSION])
    pages: dict[str, dict[int, str]] = {}
    expected = {VERSION, VERSION_META}
    for name in bodies:
        if found := _PAGE.fullmatch(name):
            pages.setdefault(found.group(1), {})[int(found.group(2))] = name
            expected |= {name, name.replace(".json", ".meta.json")}
    if unknown := sorted(set(bodies) - expected):
        raise SnapshotError(f"{folder}: {unknown[0]} is not a snapshot file")
    studies: dict[str, tuple[dict[str, Any], ...]] = {}
    first_urls: dict[str, str] = {}
    for story_id in sorted(pages):
        numbered = pages[story_id]
        if sorted(numbered) != list(range(1, len(numbered) + 1)):
            raise SnapshotError(f"{folder}: {story_id} is missing a page")
        collected = _Collected(story_id)
        for number in range(1, len(numbered) + 1):
            url = _meta_url(bodies, numbered[number])
            if number == 1:
                first_urls[story_id] = url
            token = collected.add(bodies[numbered[number]])
            if (token is None) != (number == len(numbered)):
                raise SnapshotError(f"{folder}: {story_id}'s pages do not follow their tokens")
        collected.finish()
        studies[story_id] = tuple(collected.studies)
    return Snapshot(folder.name, api_version, data_timestamp, studies, first_urls)


def latest_snapshot(root: Path = SNAPSHOTS) -> Path | None:
    """The newest dated folder that is complete (has ``SHA256SUMS``), or None."""
    if not root.is_dir():
        return None
    complete = [
        path
        for path in root.iterdir()
        if DATED.fullmatch(path.name) and path.is_dir() and (path / SUMS).is_file()
    ]
    return max(complete, key=lambda path: path.name, default=None)
