"""The package's two version numbers agree: ``pyproject.toml`` and ``__init__.py`` (IMPLEMENTATION doc §3)."""

from __future__ import annotations

import tomllib
from pathlib import Path

import nightingale_coxcomb

ROOT = Path(__file__).resolve().parents[1]


def test_package_version_matches_pyproject() -> None:
    declared = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"][
        "version"
    ]
    assert nightingale_coxcomb.__version__ == declared
