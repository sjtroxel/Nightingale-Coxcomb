"""``finder live``: every search on the list, run now, set against the snapshot (§12 item 8). Network; not in
CI.

It writes nothing. A person reads it: whether each search still answers, what is new or gone, and which
trials a search returned that name nothing we look for, which is how a new way to write a cancer's name
would show itself.
"""

from __future__ import annotations

import time
from collections.abc import Callable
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
