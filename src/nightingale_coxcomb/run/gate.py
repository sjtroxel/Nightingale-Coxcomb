"""The official gate: closed. An official run needs a lock, and no lock exists (Phase 1 IMPLEMENTATION doc
§9).

Phase 2.5 writes the lock (``planning/07`` §14: a committed file of the frozen files' hashes) and opens this
gate by teaching it to verify one. Until then ``official`` refuses **everything**, with the reason, before
anything else happens: no settings are read, no key is asked for, no client or backend is built.

**This module is built to check a lock file of hashes, not a tag's name** (Phase 1 scope amendment, item 3),
but verifying a lock is Phase 2.5's work, so a lock file that exists is refused too: the gate cannot yet
tell a good one from a forged or stale one, and a gate that cannot tell does not open.

The other half of the gate, a test patient refused before any client, key prompt or backend is built, is
``backends.check_calls`` (every call must be a TREC 2021 patient's), which every paid and local command runs
right after it builds its calls and before it asks for a key.
"""

from __future__ import annotations

from pathlib import Path

LOCK = Path("benchmark/lock.json")  # where Phase 2.5 will put it; nothing writes it in Phase 1
NO_LOCK = "no lock: `eval-v1` is not tagged (Phase 2.5)"


class GateClosed(Exception):
    """The official gate refused. Nothing was read, asked for or sent."""


def check_official(lock: Path = LOCK) -> None:
    """Always raises ``GateClosed``: with ``NO_LOCK`` when there is no lock file, and, if there is one,
    because Phase 1 has no way to verify its hashes against the frozen files.
    """
    if not lock.exists():
        raise GateClosed(NO_LOCK)
    raise GateClosed(
        f"a file exists at {lock}, but Phase 1 cannot verify a lock against the frozen files, so the "
        "gate stays closed (Phase 2.5 builds that check)"
    )
