"""``finder live``: every search on the list, run now, and every trial read again, set against the snapshot
(§12 item 8, and §8's last line). Network; not in CI.

It writes nothing. A person reads it: whether each search still answers, what is new or gone, and which
trials a search returned that name nothing we look for, which is how a new way to write a cancer's name
would show itself. Then which trials' rules, status or other facts are no longer what their page shows.
"""

from __future__ import annotations

import time
from collections.abc import Callable, Collection
from typing import Any

from nightingale_coxcomb.demo import ctgov
from nightingale_coxcomb.finder import rules, snapshot
from nightingale_coxcomb.finder.cancers import Cancer, Cancers


def _listed(studies: list[dict[str, Any]], cancer: Cancer) -> set[str]:
    found = [rules.read(study) for study in studies]
    return {
        study.nct_id
        for study in found
        if study.sites and not rules.adults_only(study) and rules.names(study, cancer)
    }


def report(
    listed: Cancers,
    before: snapshot.Snapshot,
    *,
    opener: ctgov.Opener = ctgov.urlopen,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
) -> list[str]:
    client = ctgov.Client(opener, sleep, clock)
    _, stamp = ctgov.version_fields(client.get(ctgov.VERSION_URL).body)
    lines = [f"data processed {stamp}; compared with the snapshot of {before.date}"]
    lines.append(f"{'cancer':12}{'returned':>9}{'listed':>8}{'was':>6}  new, gone")
    unnamed: dict[str, str] = {}
    empty = []
    for cancer in listed.cancers:
        found = snapshot.run_search(
            client,
            snapshot.search_params(cancer.search),
            snapshot.RULE_FIELDS,
            f"cancer-{cancer.id}",
        )
        now = _listed(found, cancer)
        ids = before.returned.get(f"cancer-{cancer.id}", ())
        was = _listed([before.studies[nct_id] for nct_id in ids], cancer)
        changes = [f"+{nct_id}" for nct_id in sorted(now - was)]
        changes += [f"-{nct_id}" for nct_id in sorted(was - now)]
        lines.append(
            f"{cancer.id:12}{len(found):9}{len(now):8}{len(was):6}  {' '.join(changes) or 'none'}"
        )
        if not now:
            empty.append(cancer.id)
        for study in map(rules.read, found):
            said = rules.said_of(study, listed)
            if study.sites and not (said["named"] or said["wide"]):
                unnamed[study.nct_id] = f"{study.titles[0]} | {'; '.join(study.conditions[:6])}"
    lines.append(
        f"returned by a search, naming no cancer and no wider group we look for: {len(unnamed)}"
    )
    lines += [f"  {nct_id} {words}" for nct_id, words in sorted(unnamed.items())]
    lines.append(
        f"NO TRIAL IS LISTED FOR: {', '.join(empty)}"
        if empty
        else "every cancer lists at least one trial"
    )
    return lines


def _facts(study: dict[str, Any]) -> tuple[Any, Any, dict[str, Any]]:
    """A trial's rules, its status, and the rest of what we hold of it but the date of its last update."""
    parts = {name: dict(part) for name, part in study["protocolSection"].items()}
    rules_text = parts.get("eligibilityModule", {}).pop("eligibilityCriteria", None)
    status = parts.get("statusModule", {}).pop("overallStatus", None)
    parts.get("statusModule", {}).pop("lastUpdatePostDateStruct", None)
    return rules_text, status, parts


def reread(
    listed: Cancers,
    before: snapshot.Snapshot,
    paged: Collection[str],
    explained: Collection[str],
    *,
    opener: ctgov.Opener = ctgov.urlopen,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
) -> list[str]:
    """Every trial of the snapshot as it is now. Rules are compared as its page does it: to the character."""
    client = ctgov.Client(opener, sleep, clock)
    lines = []
    for group in listed.groups:
        name = f"group-{group.id}"
        found = snapshot.run_search(
            client, snapshot.search_params(group.wide_search), ("NCTId",), name
        )
        now = {ctgov.nct_id_of(study, name) for study in found}
        was = set(before.returned.get(name, ()))
        changes = [f"+{nct_id}" for nct_id in sorted(now - was)]
        changes += [f"-{nct_id}" for nct_id in sorted(was - now)]
        lines.append(
            f"{name}: returned {len(now)}, was {len(was)}; {' '.join(changes) or 'none new or gone'}"
        )

    ids = sorted(before.studies)
    today: dict[str, dict[str, Any]] = {}
    for start in range(0, len(ids), snapshot.IDS_A_REQUEST):
        wanted = ids[start : start + snapshot.IDS_A_REQUEST]
        where = f"trials {start + 1} to {start + len(wanted)}"
        url = snapshot.studies_url([("filter.ids", ",".join(wanted))], snapshot.PAGE_FIELDS)
        page = ctgov.json_object(client.get(url).body, where)
        if page.get("nextPageToken") is not None or not isinstance(page.get("studies"), list):
            raise ctgov.FetchError(f"{where}: not one whole page of trials")
        today |= {ctgov.nct_id_of(study, where): study for study in page["studies"]}

    changed: dict[str, list[str]] = {
        "no answer for": [],
        "RULES CHANGED": [],
        "no longer recruiting": [],
        "another fact changed": [],
    }
    for nct_id in ids:
        if nct_id not in today:
            changed["no answer for"].append(nct_id)
            continue
        old, new = _facts(before.studies[nct_id]), _facts(today[nct_id])
        if new[0] != old[0]:
            changed["RULES CHANGED"].append(nct_id)
        if new[1] != "RECRUITING":
            changed["no longer recruiting"].append(nct_id)
        if new[2] != old[2]:
            changed["another fact changed"].append(nct_id)
    with_page, with_words = set(paged), set(explained)
    lines.append(
        f"read again: {len(ids)} trials, {len(with_page & set(ids))} with a page here and "
        f"{len(with_words & set(ids))} of those with plain words"
    )
    for what, which in changed.items():
        pages = len(with_page & set(which))
        lines.append(f"{what}: {len(which)}, {pages} with a page")
        lines += [
            f"  {nct_id}{' (plain words)' if nct_id in with_words else ' (page)' if nct_id in with_page else ''}"
            for nct_id in which
        ]
    return lines
