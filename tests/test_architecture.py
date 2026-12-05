"""Architecture tests: rules about the code's shape that a convention alone would not keep.

Phase 0's code is standard library only (IMPLEMENTATION doc §3), as Horizon Compact's guard was: the key
check must run before any dependency is installed or trusted, and a dependency update must not be able to
break it silently. Phase 1 brings the first runtime dependencies; this test then narrows to the modules that
must stay standard library only, by a dated change to this file, never by deleting it.
"""

from __future__ import annotations

import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "src" / "nightingale_coxcomb"
ALLOWED = set(sys.stdlib_module_names) | {"__future__", "nightingale_coxcomb"}


def non_stdlib_imports(source: str) -> list[tuple[int, str]]:
    """(line, module) for each absolute import whose top-level module is outside the standard library."""
    offenders: list[tuple[int, str]] = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            names = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            names = [node.module]
        else:
            continue  # not an import, or a relative import, which stays inside the package
        offenders.extend((node.lineno, name) for name in names if name.split(".")[0] not in ALLOWED)
    return offenders


def test_the_scan_sees_the_package() -> None:
    """Without this, a wrong path would make the next test pass on zero files."""
    scanned = {path.name for path in PACKAGE.rglob("*.py")}
    assert {"__init__.py", "keycheck.py", "doctor.py"} <= scanned


def test_package_imports_only_the_standard_library() -> None:
    offenders = [
        f"{path.relative_to(ROOT)}:{line} {name}"
        for path in sorted(PACKAGE.rglob("*.py"))
        for line, name in non_stdlib_imports(path.read_text(encoding="utf-8"))
    ]
    assert not offenders, f"non-standard-library imports in src/nightingale_coxcomb/: {offenders}"


def test_the_check_catches_third_party_imports() -> None:
    """The checker has teeth: plain, dotted, from- and nested imports of a third-party module are caught."""
    source = (
        "import json\n"
        "import anthropic\n"
        "import os, pydantic.fields\n"
        "from numpy import array\n"
        "from . import keycheck\n"
        "from nightingale_coxcomb import doctor\n"
        "def later():\n"
        "    import requests\n"
    )
    assert non_stdlib_imports(source) == [
        (2, "anthropic"),
        (3, "pydantic.fields"),
        (4, "numpy"),
        (8, "requests"),
    ]
