"""``demo/finder/trials/``: each listed trial's rules, cut into the lines its page shows (§4, §6).

One file for each trial the finder has a page for, made by the locked splitter from the snapshot, with no
model. What else a page shows (title, ages, places) the site reads from the snapshot itself.

**``lines`` is null when the rules can't be shown as two lists:** a rule is on neither list, or a line that
opens a group is (NCT07148050, whose "2. Treatment eligibility" would otherwise be shown as a reason to be
turned away). A rule on the wrong list means its opposite, so such a trial is shown whole.

**Every heading is a line of the file, whether a rule names it or not.** The splitter keeps one heading a
level, so of two in a row ("For Groups 4 and 5:", then "Patients must meet all of the following") the rules
name only the second. A page that showed only named headings would lose whom the rules are for.

**A group of rules ends where the other list begins.** In five trials the record's indentation runs on past
"Exclusion Criteria:", and the splitter puts the exclusions under the last inclusion rule. The lists are
right, so only that link is dropped.

``criteria_sha256`` ties a file to the text it was cut from; the site refuses one that is not of its snapshot.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

from nightingale_coxcomb.demo import splitter
from nightingale_coxcomb.demo.hard_rules import plain
from nightingale_coxcomb.demo.roles import heading_positions_of
from nightingale_coxcomb.finder import FINDER_DIR, FinderError, rules
from nightingale_coxcomb.finder.cancers import Cancers
from nightingale_coxcomb.finder.snapshot import Snapshot

TRIALS = FINDER_DIR / "trials"
SCHEMA_VERSION = 1

_LINES = (splitter.RULE, splitter.LEAD_IN)
_LISTS = (splitter.INCLUSION, splitter.EXCLUSION)
# A rule that says there is none: "None.", "N/A", "There are no exclusion criteria on this study".
_NONE = re.compile(
    r" (?:none(?: specified)?|n ?a|there are no (?:specific )?(?:in|ex)clusion criteria"
    r"(?: (?:on|for|in) th(?:e|is) study)?) "
)
# Three trials write their signs twice escaped, so that "\\&lt;" is left as "&lt;".
_SIGNS = (("&lt;", "<"), ("&gt;", ">"), ("&amp;", "&"))


class TrialsError(FinderError):
    """A trial has no rules to show, or a line of it is malformed."""


def criteria_of(study: dict[str, Any], nct_id: str) -> str:
    module = study["protocolSection"].get("eligibilityModule")
    text = module.get("eligibilityCriteria") if isinstance(module, dict) else None
    if not isinstance(text, str) or not text.strip():
        raise TrialsError(f"{nct_id}: the record has no eligibility criteria")
    return text


def says_none(text: str) -> bool:
    return _NONE.fullmatch(plain(text)) is not None


def _signs(text: str) -> str:
    for written, sign in _SIGNS:
        text = text.replace(written, sign)
    return text


def lines_of(criteria: str, nct_id: str) -> list[dict[str, Any]] | None:
    """Every unit of the trial's rules in its order, or None when they are not in two lists."""
    found = splitter.split(criteria)
    own = [unit for unit in found.units if unit.kind in _LINES]
    if (
        not splitter.placeable(found)
        or not any(unit.kind == splitter.RULE for unit in own)
        or any(unit.section not in _LISTS for unit in own)
    ):
        return None
    units = [{"position": u.position, "kind": u.kind, "text": u.text} for u in found.units]
    on = {unit.position: unit.section for unit in found.units}
    lines = []
    for index, unit in enumerate(found.units):
        if not re.search(r"[^\W_]", unit.text):
            continue  # NCT05106296 has a line that is only a period
        where = f"{nct_id} position {unit.position}"
        line: dict[str, Any] = {
            "position": unit.position,
            "kind": unit.kind,
            "list": unit.section,
            "headings": list(heading_positions_of(units, index, list(unit.headings), where)),
            "lead_ins": [above for above in unit.lead_ins if on[above] == unit.section],
            "text": _signs(unit.text),
        }
        if unit.kind == splitter.RULE and says_none(unit.text):
            line["says_none"] = True
        lines.append(line)
    return lines


def trial_bytes(nct_id: str, date: str, criteria: str) -> bytes:
    """One line of the file for each line of the trial, so that a change can be read."""
    lines = lines_of(criteria, nct_id)
    head = {
        "schema_version": SCHEMA_VERSION,
        "nct_id": nct_id,
        "snapshot_date": date,
        "splitter_version": splitter.SPLITTER_VERSION,
        "criteria_sha256": hashlib.sha256(criteria.encode("utf-8")).hexdigest(),
    }
    rows = [f"  {json.dumps(key)}: {json.dumps(value)}" for key, value in head.items()]
    if lines is None:
        rows.append('  "lines": null')
    else:
        own = ",\n".join(f"    {json.dumps(line, ensure_ascii=False)}" for line in lines)
        rows.append(f'  "lines": [\n{own}\n  ]')
    return ("{\n" + ",\n".join(rows) + "\n}\n").encode("utf-8")


def build(found: Snapshot, listed: Cancers) -> dict[str, bytes]:
    """Every file of ``trials/``, by name."""
    return {
        f"{nct_id}.json": trial_bytes(nct_id, found.date, criteria_of(study, nct_id))
        for nct_id, study in found.studies.items()
        if rules.has_a_page(rules.read(study), listed)
    }


def differing(built: dict[str, bytes], folder: Path = TRIALS) -> list[str]:
    """The names that are missing, changed or not of this build."""
    there = {path.name for path in folder.iterdir()} if folder.is_dir() else set()
    changed = {
        name for name in built if name in there and (folder / name).read_bytes() != built[name]
    }
    return sorted(changed | (there ^ set(built)))


def write(built: dict[str, bytes], folder: Path = TRIALS) -> None:
    """Replaces the folder's files. A trial that has left the finder leaves it too."""
    folder.mkdir(parents=True, exist_ok=True)
    for path in folder.glob("NCT*.json"):
        if path.name not in built:
            path.unlink()
    for name, body in built.items():
        (folder / name).write_bytes(body)
