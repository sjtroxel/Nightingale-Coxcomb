"""How long a reader would wait: a run asked one request at a time, as the site asks (§10.2, row 8).

A Batch says nothing about speed. Each answer is saved with its seconds as it comes, in ``runs/<run>/timed/``,
one file each. The bar itself is measured in step 6, on the real function; this is a look before the lock,
from his laptop, on development cases.
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from nightingale_coxcomb.demo import to_json_bytes
from nightingale_coxcomb.demo.batchfiles import RunError
from nightingale_coxcomb.run import store
from nightingale_coxcomb.situation.runs import Asked

TIMEOUT = 60.0  # seconds; the site gives up sooner, and this is to see by how much
SLOW = 20.0  # row 8: 19 in 20 within this...
NEVER = 40.0  # ...and none over this
FOLDER = "timed"


def save(
    folder: Path,
    request_id: str,
    seconds: float,
    message: Mapping[str, Any] | None,
    error: str | None,
) -> None:
    """An answer, once. A failure is saved beside it under a number, and the request may be asked again."""
    place = folder / FOLDER
    place.mkdir(exist_ok=True)
    name = request_id
    if message is None:
        name += f".failed-{1 + len(list(place.glob(f'{request_id}.failed-*.json')))}"
    record = {"id": request_id, "seconds": seconds, "error": error, "message": message}
    store.write_once(place / f"{name}.json", to_json_bytes(record))


def load(folder: Path, asked: Asked) -> dict[str, dict[str, Any]]:
    """Request ID -> its saved answer, in the order they were to be asked."""
    known = {call.request_id for call in asked.calls}
    found = {}
    for path in sorted((folder / FOLDER).glob("*.json")):
        record = json.loads(path.read_bytes())
        if record["id"] not in known:
            raise RunError(f"{path}: is no request of this run")
        if record["message"] is not None:
            found[record["id"]] = record
    return {
        call.request_id: found[call.request_id] for call in asked.calls if call.request_id in found
    }


def holds(seconds: list[float]) -> bool:
    """Row 8's bar: 19 in 20 within ``SLOW`` seconds, and none over ``NEVER``."""
    slow = sum(one > SLOW for one in seconds)
    return bool(seconds) and slow * 20 <= len(seconds) and max(seconds) <= NEVER


def failures(folder: Path) -> list[tuple[str, float, str]]:
    """Every time no answer came: which request, after how long, and why. They count against the wait too."""
    records = [
        json.loads(path.read_bytes()) for path in sorted((folder / FOLDER).glob("*.failed-*.json"))
    ]
    return [(record["id"], record["seconds"], record["error"]) for record in records]


def summary(
    done: Mapping[str, Mapping[str, Any]], failed: Sequence[tuple[str, float, str]] = ()
) -> list[str]:
    seconds = sorted(record["seconds"] for record in done.values())
    if not seconds:
        return ["no answer yet"]
    out = {name: record["message"]["usage"]["output_tokens"] for name, record in done.items()}
    speed = sum(out.values()) / max(sum(seconds), 0.01)
    met = holds([*seconds, *(waited for _, waited, _ in failed)])
    return [
        *(
            f"{name}: {record['seconds']:.1f} s, {out[name]:,} tokens out"
            for name, record in sorted(done.items(), key=lambda item: item[1]["seconds"])
        ),
        *(f"{name}: no answer after {waited:.1f} s ({why})" for name, waited, why in failed),
        f"{len(seconds)} answers: {seconds[len(seconds) // 2]:.1f} s in the middle, {seconds[-1]:.1f} s the "
        f"longest, {sum(one > SLOW for one in seconds)} over {SLOW:.0f} s; {speed:.0f} tokens a second",
        f"row 8's bar (19 in 20 within {SLOW:.0f} s, none over {NEVER:.0f}): "
        f"{'met' if met else 'MISSED'}, on these cases and this connection",
    ]
