"""The finder's dated copy of ClinicalTrials.gov, and its one reader (§4, §5.4).

**The fetch** runs each cancer's search and each wider group's, as a reader's browser does for a child,
asking only for the trials' numbers. Then it asks once for each trial found, 200 at a time, with the fields
the pages and the rules need. So a trial that nine searches return is saved once. Every response is saved as
served, write-once, before it is parsed, beside the request that made it; ``SHA256SUMS`` is written last. It
uses ``demo/ctgov.py``'s client: at most one request a second.

**The reader** (``load``) verifies every file against ``SHA256SUMS`` and parses the very bytes it verified.
"""

from __future__ import annotations

import datetime
import hashlib
import re
import time
import urllib.parse
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from nightingale_coxcomb.demo import ctgov, to_json_bytes
from nightingale_coxcomb.finder import FINDER_DIR, FinderError
from nightingale_coxcomb.finder.cancers import Cancers
from nightingale_coxcomb.run import store

SNAPSHOTS = FINDER_DIR / "snapshot"
IDS_A_REQUEST = 200

# What the rules read, in ``web/src/site/finder/ask.ts`` too, and then what a trial's page shows.
RULE_FIELDS = (
    *("NCTId", "BriefTitle", "OfficialTitle", "Condition", "Keyword", "MinimumAge", "MaximumAge"),
    *("StudyType", "DesignPrimaryPurpose", "LocationFacility", "LocationCity", "LocationState"),
    *("LocationCountry", "LocationStatus"),
)
PAGE_FIELDS = (*RULE_FIELDS, "EligibilityCriteria", "OverallStatus", "LastUpdatePostDate")

_SEARCH = re.compile(r"(cancer|group)-([a-z]+(?:-[a-z]+)*)-([1-9][0-9]*)\.json")
_STUDIES = re.compile(r"studies-([1-9][0-9]*)\.json")


class SnapshotError(FinderError):
    """The snapshot is incomplete, changed or malformed."""


def search_params(search: str, *, child: bool = True) -> list[tuple[str, str]]:
    """What a reader's browser asks for (§5.4): never an age or a state."""
    params = [
        ("query.cond", search),
        ("query.locn", "United States"),
        ("filter.overallStatus", "RECRUITING"),
    ]
    return [*params, ("aggFilters", "ages:child")] if child else params


def studies_url(
    params: list[tuple[str, str]], fields: tuple[str, ...], token: str | None = None
) -> str:
    asked = [
        *params,
        ("fields", ",".join(fields)),
        ("pageSize", str(ctgov.PAGE_SIZE)),
        ("countTotal", "true"),
    ]
    if token is not None:
        asked.append(("pageToken", token))
    return f"{ctgov.API}/studies?{urllib.parse.urlencode(asked, quote_via=urllib.parse.quote)}"


def _page(body: bytes, where: str) -> tuple[list[dict[str, Any]], str | None]:
    page = ctgov.json_object(body, where)
    studies = page.get("studies")
    if not isinstance(studies, list):
        raise SnapshotError(f"{where}: `studies` is missing or not a list")
    token = page.get("nextPageToken")
    if token is not None and (not isinstance(token, str) or not token):
        raise SnapshotError(f"{where}: `nextPageToken` is not a non-empty string")
    return studies, token


def run_search(
    client: ctgov.Client,
    params: list[tuple[str, str]],
    fields: tuple[str, ...],
    where: str,
    keep: Callable[[int, str, ctgov.Response], None] = lambda number, url, response: None,
) -> list[dict[str, Any]]:
    """Every page of a search. ``keep`` is handed each response before it is parsed."""
    found: list[dict[str, Any]] = []
    tokens: set[str] = set()
    token: str | None = None
    number = 0
    while True:
        number += 1
        url = studies_url(params, fields, token)
        response = client.get(url)
        keep(number, url, response)
        studies, token = _page(response.body, f"{where} page {number}")
        found += studies
        if token is None:
            break
        if token in tokens:
            raise ctgov.FetchError(f"{where}: the API repeated a page token")
        tokens.add(token)
    if not found:
        # The API answers a filter it does not know with zero trials and no error (§3 item 4).
        raise ctgov.FetchError(f"{where}: the search returned no trial, which is never an answer")
    return found


@dataclass(frozen=True)
class Fetched:
    folder: Path
    searches: int
    studies: int
    data_timestamp: str


def fetch(
    listed: Cancers,
    root: Path = SNAPSHOTS,
    *,
    opener: ctgov.Opener = ctgov.urlopen,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
    now: Callable[[], datetime.datetime] = ctgov.utc_now,
) -> Fetched:
    folder = root / now().strftime("%Y-%m-%d")
    if folder.exists():
        raise ctgov.FetchError(f"{folder} exists: a snapshot is never fetched again in place")
    client = ctgov.Client(opener, sleep, clock)

    def save(name: str, url: str, response: ctgov.Response) -> None:
        folder.mkdir(parents=True, exist_ok=True)
        store.write_once(folder / f"{name}.json", response.body)
        meta = {
            "url": url,
            "utc_time": now().strftime("%Y-%m-%dT%H:%M:%SZ"),
            "http_status": response.status,
        }
        store.write_once(folder / f"{name}.meta.json", to_json_bytes(meta))

    # The data's date first and last: the registry is refreshed once a day, and one copy is of one day.
    before = client.get(ctgov.VERSION_URL)
    save("version", ctgov.VERSION_URL, before)
    _, stamp = ctgov.version_fields(before.body)

    searches = [(f"cancer-{cancer.id}", cancer.search) for cancer in listed.cancers]
    searches += [(f"group-{group.id}", group.wide_search) for group in listed.groups]
    ids: set[str] = set()
    for name, search in searches:
        found = run_search(
            client,
            search_params(search),
            ("NCTId",),
            name,
            lambda number, url, response, name=name: save(f"{name}-{number}", url, response),  # type: ignore[misc]
        )
        ids |= {ctgov.nct_id_of(study, name) for study in found}

    ordered = sorted(ids)
    for number, start in enumerate(range(0, len(ordered), IDS_A_REQUEST), start=1):
        wanted = ordered[start : start + IDS_A_REQUEST]
        url = studies_url([("filter.ids", ",".join(wanted))], PAGE_FIELDS)
        response = client.get(url)
        save(f"studies-{number}", url, response)
        studies, token = _page(response.body, f"studies-{number}")
        if token is not None or sorted(ctgov.nct_id_of(s, "studies") for s in studies) != wanted:
            raise ctgov.FetchError(f"studies-{number}: not exactly the trials that were asked for")

    after = client.get(ctgov.VERSION_URL)
    if ctgov.version_fields(after.body)[1] != stamp:
        raise ctgov.FetchError(
            "ClinicalTrials.gov refreshed its data during the fetch: run it again"
        )
    sums = "".join(
        f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.name}\n"
        for path in sorted(folder.iterdir(), key=lambda path: path.name)
    )
    store.write_once(folder / ctgov.SUMS, sums.encode("utf-8"))
    return Fetched(folder, len(searches), len(ids), stamp)


@dataclass(frozen=True)
class Snapshot:
    date: str
    data_timestamp: str
    returned: dict[
        str, tuple[str, ...]
    ]  # "cancer-all" or "group-brain": the trials its search returned
    studies: dict[str, dict[str, Any]]  # by number, in order


def load(folder: Path) -> Snapshot:
    bodies = ctgov.verified_bodies(folder)
    if ctgov.VERSION not in bodies:
        raise SnapshotError(f"{folder} has no {ctgov.VERSION}")
    _, stamp = ctgov.version_fields(bodies[ctgov.VERSION])
    returned: dict[str, set[str]] = {}
    studies: dict[str, dict[str, Any]] = {}
    for name in sorted(bodies):
        if name == ctgov.VERSION or name.endswith(".meta.json"):
            continue
        rows, _ = _page(bodies[name], name)
        ids = [ctgov.nct_id_of(row, name) for row in rows]
        if found := _SEARCH.fullmatch(name):
            returned.setdefault(f"{found.group(1)}-{found.group(2)}", set()).update(ids)
        elif _STUDIES.fullmatch(name):
            studies.update(zip(ids, rows, strict=True))
        else:
            raise SnapshotError(f"{folder}: {name} is not a snapshot file")
    asked = set().union(*returned.values()) if returned else set()
    if asked != set(studies):
        raise SnapshotError(f"{folder}: the searches and the trials saved are not the same trials")
    return Snapshot(
        date=folder.name,
        data_timestamp=stamp,
        returned={name: tuple(sorted(ids)) for name, ids in sorted(returned.items())},
        studies={nct_id: studies[nct_id] for nct_id in sorted(studies)},
    )


def latest(root: Path = SNAPSHOTS) -> Path:
    found = ctgov.latest_snapshot(root)
    if found is None:
        raise SnapshotError(f"{root} has no complete snapshot")
    return found
