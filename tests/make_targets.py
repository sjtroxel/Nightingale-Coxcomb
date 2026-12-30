"""What a ``make`` target would run, asked of ``make`` itself and not read off the Makefile's text."""

from __future__ import annotations

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def commands(*targets: str) -> list[str]:
    """What these targets would run, a command each. ``-n`` runs none of it; ``CI`` is set, as on GitHub."""
    done = subprocess.run(
        ["make", "--no-print-directory", "-n", "CI=true", *targets],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    return done.stdout.replace("\\\n", " ").splitlines()
