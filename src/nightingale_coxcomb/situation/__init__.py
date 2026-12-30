"""The box where a family writes its own situation: the measurement (Phase 6.6 IMPLEMENTATION doc §10).

The function itself is TypeScript (``web/src/situation/``). That code also builds the requests that are
measured and checks the replies, so that what is measured is what runs. What is here sends those requests as
they stand, saves what came back, charges it to line 9, and counts it against the keys.

Every situation is made up. Nobody's real words are ever test data (``CLAUDE.md``, rule zero).
"""

from __future__ import annotations

from pathlib import Path

from nightingale_coxcomb.demo import DemoError

SITUATION_DIR = Path("demo/situation")


class SituationError(DemoError):
    """The test's material, or a command on it, is refused."""
