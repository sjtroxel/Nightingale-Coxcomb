"""Architecture tests: rules about the code's shape that a convention alone would not keep.

Phase 0's code was standard library only (its IMPLEMENTATION doc §3), as Horizon Compact's guard was: the key
check must run before any dependency is installed or trusted, and a dependency update must not be able to
break it silently.

*Changed 2026-12-07 (Phase 1 IMPLEMENTATION doc §3), by a dated edit, never by deletion:* Phase 1 brings the
first runtime dependencies, so the standard-library rule narrows to the modules that must keep it (the key
check, the fetch, the ledger, the doctor and the package's ``__init__``), and two rules join it:

- ``instrument/`` (the request builder, the sentences, the parser) may not import ``run/``, so the hash Phase
  2.5's lock takes of the instrument cannot depend on run code;
- only ``run/backends.py`` may import ``anthropic``, so no other module can reach a paid model.

*Changed again 2026-12-07 (Phase 1 step 6):* ``run/runs_check.py`` joins the standard-library-only list. It
guards the append-only history of ``benchmark/runs/``, so, like the ledger, it must not depend on anything
installed.

*Changed 2026-12-08 (Phase 1.5 IMPLEMENTATION doc §3):* ``pyarrow`` arrives for the label reader, and only
``instrument/labels.py`` may import it. The library ships no types, so it sits behind one typed edge that
hands back plain Python values, and nothing else in the package can come to depend on it.
"""

from __future__ import annotations

import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "src" / "nightingale_coxcomb"
ALLOWED = set(sys.stdlib_module_names) | {"__future__", "nightingale_coxcomb"}

# The modules that stay standard library only, relative to the package.
STDLIB_ONLY = (
    "__init__.py",
    "keycheck.py",
    "fetch.py",
    "ledger.py",
    "doctor.py",
    "run/runs_check.py",
)
ANTHROPIC_ALLOWED = {"run/backends.py"}
PYARROW_ALLOWED = {"instrument/labels.py"}


def imports(source: str, package_parts: tuple[str, ...] = ()) -> list[tuple[int, str]]:
    """(line, absolute module name) for every import in ``source``.

    A relative import is resolved against ``package_parts`` (the importing module's package, as parts of a
    dotted name), so ``from ..run import store`` inside ``nightingale_coxcomb.instrument`` comes back as
    ``nightingale_coxcomb.run.store``. With no package given, relative imports are skipped.
    """
    found: list[tuple[int, str]] = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            found.extend((node.lineno, alias.name) for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.level == 0:
                if node.module:
                    found.append((node.lineno, node.module))
                continue
            if not package_parts or node.level > len(package_parts):
                continue
            base = package_parts[: len(package_parts) - node.level + 1]
            if node.module:
                found.append((node.lineno, ".".join((*base, node.module))))
            else:
                found.extend((node.lineno, ".".join((*base, alias.name))) for alias in node.names)
    return found


def non_stdlib_imports(source: str) -> list[tuple[int, str]]:
    """(line, module) for each absolute import whose top-level module is outside the standard library."""
    return [(line, name) for line, name in imports(source) if name.split(".")[0] not in ALLOWED]


def _package_parts(path: Path) -> tuple[str, ...]:
    """The dotted package a module lives in, as parts: src/nightingale_coxcomb/run/x.py -> (nc, run)."""
    return ("nightingale_coxcomb", *path.parent.relative_to(PACKAGE).parts)


def _modules() -> list[Path]:
    return sorted(PACKAGE.rglob("*.py"))


def test_the_scan_sees_the_package() -> None:
    """Without this, a wrong path would make the next tests pass on zero files."""
    scanned = {path.relative_to(PACKAGE).as_posix() for path in _modules()}
    assert set(STDLIB_ONLY) <= scanned


def test_the_guarded_modules_import_only_the_standard_library() -> None:
    offenders = [
        f"{name}:{line} {module}"
        for name in STDLIB_ONLY
        for line, module in non_stdlib_imports((PACKAGE / name).read_text(encoding="utf-8"))
    ]
    assert not offenders, (
        f"non-standard-library imports in a standard-library-only module: {offenders}"
    )


def test_the_instrument_never_imports_run_code() -> None:
    offenders = []
    for path in _modules():
        relative = path.relative_to(PACKAGE).as_posix()
        if not relative.startswith("instrument/"):
            continue
        for line, module in imports(path.read_text(encoding="utf-8"), _package_parts(path)):
            if module == "nightingale_coxcomb.run" or module.startswith("nightingale_coxcomb.run."):
                offenders.append(f"{relative}:{line} {module}")
    assert not offenders, f"instrument/ imports run/: {offenders}"


def test_only_the_backends_import_anthropic() -> None:
    offenders = [
        f"{path.relative_to(PACKAGE).as_posix()}:{line} {module}"
        for path in _modules()
        if path.relative_to(PACKAGE).as_posix() not in ANTHROPIC_ALLOWED
        for line, module in imports(path.read_text(encoding="utf-8"))
        if module.split(".")[0] == "anthropic"
    ]
    assert not offenders, f"anthropic imported outside run/backends.py: {offenders}"


def test_only_the_label_reader_imports_pyarrow() -> None:
    offenders = [
        f"{path.relative_to(PACKAGE).as_posix()}:{line} {module}"
        for path in _modules()
        if path.relative_to(PACKAGE).as_posix() not in PYARROW_ALLOWED
        for line, module in imports(path.read_text(encoding="utf-8"))
        if module.split(".")[0] == "pyarrow"
    ]
    assert not offenders, f"pyarrow imported outside instrument/labels.py: {offenders}"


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


def test_relative_imports_resolve_against_the_package() -> None:
    """The instrument rule has teeth: a relative import of run code is seen, at any depth."""
    source = (
        "from ..run import store\n"
        "from ..run.records import Reply\n"
        "from .. import run\n"
        "from . import parser\n"
    )
    assert imports(source, ("nightingale_coxcomb", "instrument")) == [
        (1, "nightingale_coxcomb.run"),
        (2, "nightingale_coxcomb.run.records"),
        (3, "nightingale_coxcomb.run"),
        (4, "nightingale_coxcomb.instrument.parser"),
    ]
