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

*Changed 2026-12-08 (Phase 1.5 step 4a):* the interval and analysis code join the standard-library-only
list: ``instrument/intervals.py``, ``instrument/comparisons.py``, ``instrument/analysis.py``,
``instrument/costs.py`` and ``instrument/memorization.py``. The first two had said "standard library only" in
their docstrings since step 3 without the list naming them, so nothing enforced it. Phase 2.5's lock freezes
this arithmetic, and it must not come to depend on an installed library whose update could change a published
interval or figure.

*Changed 2026-12-08 (Phase 1.5 step 4b):* ``instrument/results.py`` (the shape every published figure is
written in) and ``score.py`` (the two make targets) join the standard-library-only list, and ``score.py``
gets a rule of its own: it imports ``instrument/`` and ``fetch`` and nothing else of the package, never
``run/`` (IMPLEMENTATION doc §3). The rule reads the imported *names* as well as the module, so ``from
nightingale_coxcomb import run`` is seen, which ``imports()`` alone reports only as ``nightingale_coxcomb``.

*Changed 2026-12-08 (Phase 1.5 step 5):* ``wording.py`` (the word check over the site's own text, §12.4)
joins the standard-library-only list. It runs over the words a family will read, in ``make check`` and
later over the stories and explanations, so it must not depend on anything an update could change. It is
not in ``instrument/``: the lock does not freeze it.

*Changed 2026-12-08 (Phase 1.5 step 7):* ``deploy.py`` (``make deploy-check``, §12.7) joins the list: it
runs git and the Vercel CLI as subprocesses and reads their output with the standard library alone.

*Changed 2026-12-09 (Phase 2 IMPLEMENTATION doc §4, step 1):* ``testset/`` joins the package, and five rules
come with it:

- ``testset/trial_info.py`` (the 1.17 GB file's reader), ``testset/sources.py`` (the SIGIR loader) and
  ``testset/extract.py`` (the extract's writer and checker; added at Opus's review) join the
  standard-library-only list: what the test set is built from must not depend on an installed library
  whose update could change a slice or a record;
- ``pyarrow`` may be imported by three modules, not one: ``instrument/labels.py`` and the two narrow
  readers of the same file, ``testset/notes.py`` and ``testset/criteria.py`` (each asks for its own columns
  and no others). The first rule below is renamed to say so (the old name said "the label reader");
- nothing under ``run/`` or ``instrument/`` imports ``nightingale_coxcomb.testset``: the lock freezes
  ``instrument/`` as code and the test set as files, and a run must never reach a build tool;
- no source file under ``run/`` contains the string ``benchmark/testset``: no runner command can read the
  test set (§4). Step 6's ``count-tokens`` will be the one dated exception, and is not built yet. The scan
  is of the text, so it sees a comment or a docstring too; a path built from two separate strings is not
  seen, which is the same limit the SIGIR guard has;
- no module other than ``instrument/labels.py`` contains any of the six answer-column names: the answer key is
  read in one place. ``testset/notes.py`` and ``testset/criteria.py`` name their own columns and refer to the
  rest only as "an answer column".

*Changed 2026-12-09 (Phase 2 step 5):* ``run/bakeoff.py`` (the draw and the reading of saved bake-off runs)
gets a rule of its own: it may import ``instrument/`` and ``run/`` and nothing else of the package, and
nothing in ``instrument/`` imports it. The run/ rule above stays without exception: ``pick-bakeoff``'s "test
set's largest criterion count" is a literal in ``run/cli.py``, checked against the test set's record by a
test.

*Changed 2026-12-09 (Phase 2 step 3c):* ``instrument/alignment.py`` (the map's applier) joins the
standard-library-only list: it reads the map with ``json`` and ``instrument/`` alone, and the lock freezes it.
A new rule keeps the alignment label-blind at its root: no module under ``testset/`` imports
``instrument.labels``, in any spelling (a ``from`` import is read as each name it brings in as well as the
module, which ``imports()`` alone does not do).

*Changed 2026-12-09 (Phase 2 step 6):* two rules move.

- ``tokenizers`` arrives for the open model's token count, and only ``testset/tokens.py`` may import it (one
  typed edge, as ``pyarrow`` has, so nothing else comes to depend on it; ``tokens.py`` is not standard
  library only, so it is not in that list).
- ``count-tokens`` (§11) is the one runner command that reads the test set, so **the "no ``run/`` module
  names the test set's folder" rule gets exactly one dated exception: ``run/count_tokens.py``**, which names
  one file (``benchmark/testset/testset-v1.jsonl``), once, as ``TEST_SET_PATH``. Its own test pins that: the
  folder's name appears in that module once and only as that file, and it imports nothing from ``testset/``.
  Every other ``run/`` module, ``run/cli.py`` included, still names it nowhere (``cli`` reaches the path
  through ``count_tokens.TEST_SET_PATH``).

*Changed 2026-12-13 (Phase 2.5 IMPLEMENTATION doc §10.2, step 4):* ``official --dry-run`` is the one command,
besides ``count-tokens``, that calls ``read_test_calls``, and a new rule pins the two. It reaches the path
through ``count_tokens.TEST_SET_PATH``, and ``run/lock.py`` builds the two paths it hashes from the same
constant, so the folder is still named once. ``review.py`` (§8, the outside review) joins the
standard-library-only list: it holds a key and spends money, and Phase 7 runs it unchanged.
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
    "instrument/intervals.py",
    "instrument/comparisons.py",
    "instrument/analysis.py",
    "instrument/costs.py",
    "instrument/memorization.py",
    "instrument/results.py",
    "score.py",
    "pages.py",
    "wording.py",
    "deploy.py",
    "testset/trial_info.py",
    "testset/sources.py",
    "testset/extract.py",
    "instrument/alignment.py",
    "review.py",
    "assemble.py",
    # Added 2026-12-21 (Phase 5 Part A step 4a, IMPLEMENTATION doc §4.2): the demo's code, every module but
    # ``demo/stories.py`` (which reads Punkt through instrument/sentences.py) and the two that import it,
    # ``demo/check.py`` and ``demo/cli.py`` (corrected at Opus's review: their own imports are
    # package-internal, but importing either loads nltk through stories.py, so listing them would be untrue).
    "demo/__init__.py",
    "demo/__main__.py",
    "demo/ctgov.py",
    "demo/hard_rules.py",
    "demo/selection.py",
    "demo/settings.py",
    # Added 2026-12-21 (step 4b): the splitter, its known answer and score, and the sample.
    "demo/known_answer.py",
    "demo/sample.py",
    "demo/splitter.py",
    "demo/splitter_score.py",
    # Added 2026-12-23 (Phase 5 Part B step 2). Not listed: ``inputs.py``, which reads stories.py, and the
    # modules that import it (``runfiles.py``, ``run.py``, ``reads.py``, ``records.py``, ``figures.py``,
    # ``report.py``).
    "demo/roles.py",
    "demo/requests.py",
    "demo/judgments.py",
    "demo/explanations.py",
    "demo/reading.py",
    "demo/build.py",
    # Added 2026-12-28 (Phase 6.5 step 2): the trial finder. Not listed, since step 4: ``cli.py`` and the
    # runner's modules (``run.py``, ``runs.py``, ``report.py``), which load ``run/``.
    "finder/__init__.py",
    "finder/__main__.py",
    "finder/cancers.py",
    "finder/expected.py",
    "finder/live.py",
    "finder/lock.py",
    "finder/order.py",
    "finder/plain.py",
    "finder/rules.py",
    "finder/snapshot.py",
    "finder/trials.py",
    # Added 2026-12-30 (Phase 6.6 step 3): the measurement's material. Not listed: the runner's modules,
    # which load ``run/`` (``run.py``, ``runs.py``, ``score.py``, ``report.py``, ``cli.py``).
    "situation/__init__.py",
    "situation/__main__.py",
    "situation/cases.py",
    "situation/draw.py",
    "situation/lock.py",
)
ANTHROPIC_ALLOWED = {"run/backends.py"}
PYARROW_ALLOWED = {"instrument/labels.py", "testset/notes.py", "testset/criteria.py"}
TOKENIZERS_ALLOWED = {"testset/tokens.py"}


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


# What instrument/ may import of this package: itself, and fetch (labels.py and others read a pinned file
# through ``fetch.read_verified``). Phase 2.5's lock freezes instrument/; nothing outside these two may come
# to change what it computes.
INSTRUMENT_MAY_IMPORT = {"instrument", "fetch"}


def package_names(source: str, package_parts: tuple[str, ...] = ()) -> list[tuple[int, str]]:
    """``imports()``, plus each name of ``from nightingale_coxcomb import x`` as ``nightingale_coxcomb.x``.

    ``imports()`` reports that spelling as the bare package, which names no part of it, so a rule on
    ``imports()`` alone would not see ``from nightingale_coxcomb import run``.
    """
    found = imports(source, package_parts)
    for node in ast.walk(ast.parse(source)):
        if (
            isinstance(node, ast.ImportFrom)
            and node.level == 0
            and node.module == "nightingale_coxcomb"
        ):
            found += [(node.lineno, f"nightingale_coxcomb.{alias.name}") for alias in node.names]
    return found


def outside(names: list[tuple[int, str]], allowed: set[str]) -> list[tuple[int, str]]:
    """The package imports in ``names`` whose first segment below the package is not in ``allowed``."""
    return [
        (line, name)
        for line, name in names
        if name.split(".")[0] == "nightingale_coxcomb"
        and len(name.split(".")) > 1
        and name.split(".")[1] not in allowed
    ]


def test_the_instrument_imports_only_the_instrument_and_fetch() -> None:
    """*Added at Opus's step 4b review, 2026-12-08:* the rule above, on ``imports()`` alone, did not see
    ``from nightingale_coxcomb import run`` (step 4b's noticed item). This one does, and is narrower: not only
    never ``run/``, but nothing of the package except ``instrument/`` and ``fetch``."""
    offenders = [
        f"{path.relative_to(PACKAGE).as_posix()}:{line} {name}"
        for path in _modules()
        if path.relative_to(PACKAGE).as_posix().startswith("instrument/")
        for line, name in outside(
            package_names(path.read_text(encoding="utf-8"), _package_parts(path)),
            INSTRUMENT_MAY_IMPORT,
        )
    ]
    assert not offenders, f"instrument/ imports outside instrument/ and fetch: {offenders}"


def test_the_instrument_import_rule_has_teeth() -> None:
    """Every spelling, absolute and relative, as seen from a module in ``instrument/``."""
    source = (
        "import nightingale_coxcomb.run.store\n"
        "from nightingale_coxcomb.run import store\n"
        "from nightingale_coxcomb import run\n"
        "from nightingale_coxcomb import fetch, ledger\n"
        "from .. import run\n"
        "from ..run import records\n"
        "from . import scorer\n"
        "from .labels import load_labels\n"
        "from nightingale_coxcomb.instrument.results import serialize\n"
        "from nightingale_coxcomb import fetch\n"
        "import nightingale_coxcomb\n"
        "import json\n"
    )
    parts = ("nightingale_coxcomb", "instrument")
    assert sorted(outside(package_names(source, parts), INSTRUMENT_MAY_IMPORT)) == [
        (1, "nightingale_coxcomb.run.store"),
        (2, "nightingale_coxcomb.run"),
        (3, "nightingale_coxcomb.run"),
        (4, "nightingale_coxcomb.ledger"),
        (5, "nightingale_coxcomb.run"),
        (6, "nightingale_coxcomb.run"),
    ]


# What score.py may import of this package: fetch, and the instrument (IMPLEMENTATION doc §3).
SCORE_MAY_IMPORT = {"fetch", "instrument"}


def package_imports_outside(source: str, allowed: set[str]) -> list[tuple[int, str]]:
    """(line, name) for each import of this package whose first segment below it is not in ``allowed``.

    ``import nightingale_coxcomb.run.store``, ``from nightingale_coxcomb.run import store`` and
    ``from nightingale_coxcomb import run`` all give ``run``. A relative import is read as made from a
    module at the package root (``score.py``). Importing the package itself names no part of it.
    """
    found: list[tuple[int, str]] = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            names = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            base = (
                node.module or ""
                if node.level == 0
                else ".".join(("nightingale_coxcomb", *([node.module] if node.module else [])))
            )
            # `from nightingale_coxcomb import run` names `run` only in the aliases.
            names = (
                [f"{base}.{a.name}" for a in node.names]
                if base == "nightingale_coxcomb"
                else [base]
            )
        else:
            continue
        found += [
            (node.lineno, name)
            for name in names
            if name.split(".")[0] == "nightingale_coxcomb"
            and len(name.split(".")) > 1
            and name.split(".")[1] not in allowed
        ]
    return found


def test_score_imports_the_instrument_and_fetch_and_never_run_code() -> None:
    source = (PACKAGE / "score.py").read_text(encoding="utf-8")
    assert not package_imports_outside(source, SCORE_MAY_IMPORT), package_imports_outside(
        source, SCORE_MAY_IMPORT
    )


# *Added 2026-12-15 (Phase 3 IMPLEMENTATION doc §5, D2):* the scoring assembly is frozen by its own hash
# (``benchmark/lock-scoring.json``), so what it may import is pinned too: the instrument, fetch, and
# score.py's two helpers. Never run code: everything a published figure depends on is in ``lock.json`` or
# its own hash.
ASSEMBLE_MAY_IMPORT = {"fetch", "instrument", "score"}


def test_assemble_imports_the_instrument_fetch_and_score_and_never_run_code() -> None:
    source = (PACKAGE / "assemble.py").read_text(encoding="utf-8")
    found = package_imports_outside(source, ASSEMBLE_MAY_IMPORT)
    assert not found, found


def test_the_score_import_rule_has_teeth() -> None:
    """Every spelling of an import of run code, or of any other part of the package, is seen."""
    source = (
        "import nightingale_coxcomb.run.store\n"
        "from nightingale_coxcomb.run import store\n"
        "from nightingale_coxcomb import run\n"
        "from nightingale_coxcomb import fetch, ledger\n"
        "from . import doctor\n"
        "from .run import records\n"
        "from nightingale_coxcomb.instrument.results import serialize\n"
        "from nightingale_coxcomb import fetch\n"
        "import nightingale_coxcomb\n"
        "import json\n"
    )
    assert package_imports_outside(source, SCORE_MAY_IMPORT) == [
        (1, "nightingale_coxcomb.run.store"),
        (2, "nightingale_coxcomb.run"),
        (3, "nightingale_coxcomb.run"),
        (4, "nightingale_coxcomb.ledger"),
        (5, "nightingale_coxcomb.doctor"),
        (6, "nightingale_coxcomb.run"),
    ]


def test_only_the_backends_import_anthropic() -> None:
    offenders = [
        f"{path.relative_to(PACKAGE).as_posix()}:{line} {module}"
        for path in _modules()
        if path.relative_to(PACKAGE).as_posix() not in ANTHROPIC_ALLOWED
        for line, module in imports(path.read_text(encoding="utf-8"))
        if module.split(".")[0] == "anthropic"
    ]
    assert not offenders, f"anthropic imported outside run/backends.py: {offenders}"


def test_only_the_three_label_file_readers_import_pyarrow() -> None:
    """Renamed 2026-12-09 from ``test_only_the_label_reader_imports_pyarrow``: the two narrow readers of the
    same file (``testset/notes.py``, ``testset/criteria.py``) join ``instrument/labels.py``."""
    offenders = [
        f"{path.relative_to(PACKAGE).as_posix()}:{line} {module}"
        for path in _modules()
        if path.relative_to(PACKAGE).as_posix() not in PYARROW_ALLOWED
        for line, module in imports(path.read_text(encoding="utf-8"))
        if module.split(".")[0] == "pyarrow"
    ]
    assert not offenders, f"pyarrow imported outside {sorted(PYARROW_ALLOWED)}: {offenders}"


def test_the_pyarrow_readers_exist_so_the_rule_is_not_vacuous() -> None:
    scanned = {path.relative_to(PACKAGE).as_posix() for path in _modules()}
    assert scanned >= PYARROW_ALLOWED
    for name in PYARROW_ALLOWED:
        modules = [module for _, module in imports((PACKAGE / name).read_text(encoding="utf-8"))]
        assert "pyarrow" in modules, f"{name} no longer imports pyarrow: shrink PYARROW_ALLOWED"


def test_only_the_token_counter_imports_tokenizers() -> None:
    """Added 2026-12-09 (Phase 2 step 6): the open model's tokenizer library has one door."""
    offenders = [
        f"{path.relative_to(PACKAGE).as_posix()}:{line} {module}"
        for path in _modules()
        if path.relative_to(PACKAGE).as_posix() not in TOKENIZERS_ALLOWED
        for line, module in imports(path.read_text(encoding="utf-8"))
        if module.split(".")[0] == "tokenizers"
    ]
    assert not offenders, f"tokenizers imported outside {sorted(TOKENIZERS_ALLOWED)}: {offenders}"


def test_the_token_counter_exists_so_the_tokenizers_rule_is_not_vacuous() -> None:
    scanned = {path.relative_to(PACKAGE).as_posix() for path in _modules()}
    assert scanned >= TOKENIZERS_ALLOWED
    for name in TOKENIZERS_ALLOWED:
        modules = [module for _, module in imports((PACKAGE / name).read_text(encoding="utf-8"))]
        assert "tokenizers" in modules, (
            f"{name} no longer imports tokenizers: shrink TOKENIZERS_ALLOWED"
        )


def test_the_tokenizers_rule_has_teeth() -> None:
    """Every spelling of an import of the library is seen, so a second door could not be opened quietly."""
    source = (
        "import tokenizers\n"
        "import tokenizers.models\n"
        "from tokenizers import Tokenizer\n"
        "from tokenizers.pre_tokenizers import Whitespace\n"
        "import json\n"
        "from nightingale_coxcomb.testset import tokens\n"
        "def later():\n"
        "    import tokenizers\n"
    )
    assert [line for line, module in imports(source) if module.split(".")[0] == "tokenizers"] == [
        1,
        2,
        3,
        4,
        8,
    ]


# --- the test set stays out of the run path (added 2026-12-09, Phase 2 step 1) ----------------------------

TESTSET_PACKAGE = "nightingale_coxcomb.testset"
TESTSET_PATH = "benchmark/testset"
ANSWER_COLUMNS = (
    "expert_eligibility",
    "expert_sentences",
    "gpt4_eligibility",
    "gpt4_sentences",
    "gpt4_explanation",
    "explanation_correctness",
)
ANSWER_COLUMNS_ALLOWED = {"instrument/labels.py"}


def imports_of_the_testset(source: str, package_parts: tuple[str, ...]) -> list[tuple[int, str]]:
    """(line, name) for each import of ``nightingale_coxcomb.testset`` or anything inside it."""
    return [
        (line, name)
        for line, name in package_names(source, package_parts)
        if name == TESTSET_PACKAGE or name.startswith(TESTSET_PACKAGE + ".")
    ]


def test_nothing_in_run_or_instrument_imports_the_testset() -> None:
    offenders = [
        f"{path.relative_to(PACKAGE).as_posix()}:{line} {name}"
        for path in _modules()
        if path.relative_to(PACKAGE).as_posix().startswith(("run/", "instrument/"))
        for line, name in imports_of_the_testset(
            path.read_text(encoding="utf-8"), _package_parts(path)
        )
    ]
    assert not offenders, f"run/ or instrument/ imports the test set's build tools: {offenders}"


def test_the_testset_import_rule_has_teeth() -> None:
    """Every spelling, absolute and relative, as seen from a module in ``run/`` and in ``instrument/``."""
    source = (
        "import nightingale_coxcomb.testset\n"
        "import nightingale_coxcomb.testset.notes\n"
        "from nightingale_coxcomb import testset\n"
        "from nightingale_coxcomb.testset import criteria\n"
        "from nightingale_coxcomb.testset.sources import load_sigir_trials\n"
        "from .. import testset\n"
        "from ..testset import notes\n"
        "from ..testset.criteria import load_criteria\n"
        "from nightingale_coxcomb import fetch\n"
        "from nightingale_coxcomb.run import store\n"
        "from . import testsets\n"
        "import json\n"
    )
    for parts in (("nightingale_coxcomb", "run"), ("nightingale_coxcomb", "instrument")):
        assert sorted(line for line, _ in imports_of_the_testset(source, parts)) == [
            1,
            2,
            3,
            4,
            5,
            6,
            7,
            8,
        ]


# *Added 2026-12-09 (Phase 2 step 6): the one dated exception.* ``count-tokens`` counts the test set's prompts
# with Anthropic's free counting endpoint (§11), so ``run/count_tokens.py`` names the test set's one file.
COUNT_TOKENS_MODULE = "run/count_tokens.py"
TESTSET_FILE = "benchmark/testset/testset-v1.jsonl"


def run_modules_naming_the_testset(sources: dict[str, str]) -> list[str]:
    """The ``run/`` modules (path -> text) that name the test set's folder, apart from the one exception."""
    return [
        name
        for name, text in sources.items()
        if name.startswith("run/") and name != COUNT_TOKENS_MODULE and TESTSET_PATH in text
    ]


def test_no_run_module_names_the_testset_folder_but_count_tokens() -> None:
    sources = {
        path.relative_to(PACKAGE).as_posix(): path.read_text(encoding="utf-8")
        for path in _modules()
    }
    offenders = run_modules_naming_the_testset(sources)
    assert not offenders, (
        f"run/ names {TESTSET_PATH}: no runner command but count-tokens may read the test set (§4): "
        f"{offenders}"
    )


def test_the_testset_folder_rule_has_teeth() -> None:
    """A second ``run/`` module that names the folder is caught, in code or in a comment; the exception is
    exactly one module; modules outside ``run/`` are not this rule's business."""
    sources = {
        "run/cli.py": "x = 1\n",
        "run/count_tokens.py": f'TEST = "{TESTSET_FILE}"\n',
        "run/backends.py": f"# reads {TESTSET_PATH}/x\n",
        "run/spend.py": f'p = "{TESTSET_PATH}"\n',
        "testset/build.py": f'DIR = "{TESTSET_PATH}"\n',
    }
    assert run_modules_naming_the_testset(sources) == ["run/backends.py", "run/spend.py"]
    assert run_modules_naming_the_testset({"run/cli.py": f'p = "{TESTSET_FILE}"\n'}) == [
        "run/cli.py"
    ]


def test_count_tokens_names_one_file_once_and_imports_nothing_from_the_testset_package() -> None:
    """The exception is pinned to that one command's one read: the folder's name appears once, as the file."""
    path = PACKAGE / COUNT_TOKENS_MODULE
    source = path.read_text(encoding="utf-8")
    assert source.count(TESTSET_PATH) == 1 and source.count(TESTSET_FILE) == 1
    assert 'TEST_SET_PATH = Path("benchmark/testset/testset-v1.jsonl")' in source
    assert not imports_of_the_testset(source, _package_parts(path))
    assert "anthropic" not in {name.split(".")[0] for _, name in imports(source)}
    for column in ANSWER_COLUMNS:
        assert column not in source
    cli = (PACKAGE / "run/cli.py").read_text(encoding="utf-8")
    assert "counting.TEST_SET_PATH" in cli and TESTSET_PATH not in cli


# *Added 2026-12-13 (Phase 2.5 step 4):* who may call the one reader of the test set's file.
# *Changed 2026-12-15 (Phase 3 IMPLEMENTATION doc §6.1):* every official command, the dry run included, reads
# the test calls through ``Runner._official_calls``, which also checks the bytes read against the lock's hash.
READ_TEST_CALLS = "read_test_calls"
TEST_CALL_READERS = {("run/cli.py", "count_tokens"), ("run/cli.py", "_official_calls")}


def uses_of_the_test_reader(source: str) -> list[str]:
    """The function each use of ``read_test_calls`` sits in (``<module>`` outside one): a call, or any other
    mention of the name, so binding it to another name is seen too."""
    found: list[str] = []

    def walk(node: ast.AST, inside: str) -> None:
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            inside = node.name
        named = (
            (isinstance(node, ast.Attribute) and node.attr == READ_TEST_CALLS)
            or (isinstance(node, ast.Name) and node.id == READ_TEST_CALLS)
            or (isinstance(node, ast.alias) and node.name == READ_TEST_CALLS)
        )
        if named:
            found.append(inside)
        for child in ast.iter_child_nodes(node):
            walk(child, inside)

    walk(ast.parse(source), "<module>")
    return found


def test_only_count_tokens_and_the_official_dry_run_read_the_test_calls() -> None:
    found = {
        (path.relative_to(PACKAGE).as_posix(), function)
        for path in _modules()
        for function in uses_of_the_test_reader(path.read_text(encoding="utf-8"))
    }
    assert found == TEST_CALL_READERS


def test_the_test_reader_rule_has_teeth() -> None:
    source = (
        "from x import read_test_calls\n"
        "def a():\n"
        "    counting.read_test_calls(p)\n"
        "def b():\n"
        "    read = counting.read_test_calls\n"
    )
    assert uses_of_the_test_reader(source) == ["<module>", "a", "b"]


# *Added 2026-12-09 (Phase 2 step 5):* run/bakeoff.py reads saved records through instrument/ (``parse`` over
# ``ollama_view``, exactly as scoring will) and the run/ records and store. It never reaches the test set, a
# build tool, a paid model or the answer key, and nothing in instrument/ may import it.
BAKEOFF_MAY_IMPORT = {"instrument", "run"}


def test_run_bakeoff_follows_the_run_rules() -> None:
    path = PACKAGE / "run/bakeoff.py"
    source = path.read_text(encoding="utf-8")
    names = package_names(source, _package_parts(path))
    assert any(name.startswith("nightingale_coxcomb.instrument") for _, name in names), (
        "run/bakeoff.py no longer imports the instrument: the reading must go through its parser"
    )
    assert not outside(names, BAKEOFF_MAY_IMPORT), outside(names, BAKEOFF_MAY_IMPORT)
    assert not imports_of_the_testset(source, _package_parts(path))
    assert "anthropic" not in {name.split(".")[0] for _, name in imports(source)}
    assert TESTSET_PATH not in source
    for column in ANSWER_COLUMNS:
        assert column not in source
    for module in _modules():
        if module.relative_to(PACKAGE).as_posix().startswith("instrument/"):
            text = module.read_text(encoding="utf-8")
            assert "run.bakeoff" not in text and "run import bakeoff" not in text


def test_the_run_scan_sees_the_run_package() -> None:
    """Without this, a wrong path would make the rule above pass on zero files."""
    runs = [path for path in _modules() if path.relative_to(PACKAGE).as_posix().startswith("run/")]
    assert len(runs) >= 8
    assert any(path.name == "backends.py" for path in runs)


# Added 2026-12-09 (Phase 2 step 2): build_test is the test-set builder's door onto the test patients
# (instrument/request_builder.py), so nothing else may name it: the runner, the scorer and the rest of the
# instrument have no way to build a test call.
BUILD_TEST_ALLOWED = {"instrument/request_builder.py", "testset/build.py"}


def test_only_the_test_set_builder_names_build_test() -> None:
    offenders = [
        path.relative_to(PACKAGE).as_posix()
        for path in _modules()
        if path.relative_to(PACKAGE).as_posix() not in BUILD_TEST_ALLOWED
        and "build_test" in path.read_text(encoding="utf-8")
    ]
    assert not offenders, f"build_test is named outside {sorted(BUILD_TEST_ALLOWED)}: {offenders}"


def test_the_build_test_rule_is_not_vacuous() -> None:
    for name in BUILD_TEST_ALLOWED:
        assert "build_test" in (PACKAGE / name).read_text(encoding="utf-8"), name


def test_only_the_label_reader_names_an_answer_column() -> None:
    offenders = [
        f"{path.relative_to(PACKAGE).as_posix()}: {name}"
        for path in _modules()
        if path.relative_to(PACKAGE).as_posix() not in ANSWER_COLUMNS_ALLOWED
        for name in ANSWER_COLUMNS
        if name in path.read_text(encoding="utf-8")
    ]
    assert not offenders, f"an answer column is named outside instrument/labels.py: {offenders}"


def test_the_label_reader_does_name_the_answer_columns() -> None:
    """The rule above is not vacuous: the one allowed module does name all six."""
    text = (PACKAGE / "instrument/labels.py").read_text(encoding="utf-8")
    assert all(name in text for name in ANSWER_COLUMNS)


# *Added 2026-12-17 (Phase 4 Part 1):* arm5/ is run code for the fine-tuned arm, TREC 2021 only. It may import
# run/, instrument/, fetch, the ledger and the token counter; never anthropic, never the test set.
ARM5_MAY_IMPORT = {"arm5", "run", "instrument", "testset", "fetch", "ledger"}


def arm5_modules() -> list[Path]:
    return [p for p in _modules() if p.relative_to(PACKAGE).as_posix().startswith("arm5/")]


def arm5_testset_imports(source: str, package_parts: tuple[str, ...]) -> list[str]:
    """Everything imported from the test set's package except its token counter."""
    tokens = f"{TESTSET_PACKAGE}.tokens"
    return [
        name
        for _, name in import_targets(source, package_parts)
        if name.startswith(TESTSET_PACKAGE + ".")
        and name != tokens
        and not name.startswith(tokens + ".")
    ]


def test_the_arm5_testset_rule_has_teeth() -> None:
    source = (
        "from nightingale_coxcomb.testset import tokens\n"
        "from nightingale_coxcomb.testset.tokens import render\n"
        "from nightingale_coxcomb.testset import build\n"
    )
    parts = ("nightingale_coxcomb", "arm5")
    assert arm5_testset_imports(source, parts) == ["nightingale_coxcomb.testset.build"]


def test_arm5_follows_its_rules() -> None:
    assert len(arm5_modules()) >= 8, "the scan must see arm5/"
    for path in arm5_modules():
        name = path.relative_to(PACKAGE).as_posix()
        source = path.read_text(encoding="utf-8")
        names = package_names(source, _package_parts(path))
        assert not outside(names, ARM5_MAY_IMPORT), (name, outside(names, ARM5_MAY_IMPORT))
        assert not arm5_testset_imports(source, _package_parts(path)), name
        assert "anthropic" not in {n.split(".")[0] for _, n in imports(source)}, name
        assert TESTSET_PATH not in source, name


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


# --- the testset package never imports the label reader (added 2026-12-09, Phase 2 step 3c) -------------

LABELS_MODULE = "nightingale_coxcomb.instrument.labels"


def import_targets(source: str, package_parts: tuple[str, ...] = ()) -> list[tuple[int, str]]:
    """(line, dotted name) for each module an import could bring in: ``from x import y`` is both ``x`` and
    ``x.y`` (``y`` may be a module), and a relative import is resolved against ``package_parts``."""
    found: list[tuple[int, str]] = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            found.extend((node.lineno, alias.name) for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.level == 0:
                base = node.module or ""
            else:
                if node.level > len(package_parts):
                    continue
                anchor = package_parts[: len(package_parts) - node.level + 1]
                base = ".".join((*anchor, *([node.module] if node.module else [])))
            found.append((node.lineno, base))
            found.extend((node.lineno, f"{base}.{alias.name}") for alias in node.names)
    return found


def imports_the_label_reader(source: str, package_parts: tuple[str, ...]) -> list[int]:
    return sorted(
        {
            line
            for line, name in import_targets(source, package_parts)
            if name == LABELS_MODULE or name.startswith(LABELS_MODULE + ".")
        }
    )


def test_no_module_in_the_testset_package_imports_the_label_reader() -> None:
    """The alignment is label-blind: ``testset/align.py`` never reads a label column, and nothing under
    ``testset/`` may so much as import the module that does."""
    offenders = [
        f"{path.relative_to(PACKAGE).as_posix()}:{line}"
        for path in _modules()
        if path.relative_to(PACKAGE).as_posix().startswith("testset/")
        for line in imports_the_label_reader(path.read_text(encoding="utf-8"), _package_parts(path))
    ]
    assert not offenders, f"testset/ imports instrument.labels: {offenders}"


def test_the_testset_scan_sees_the_testset_package() -> None:
    testset = [
        path for path in _modules() if path.relative_to(PACKAGE).as_posix().startswith("testset/")
    ]
    assert any(path.name == "align.py" for path in testset)
    assert len(testset) >= 8


def test_the_label_reader_rule_has_teeth() -> None:
    """Every spelling, absolute and relative, as seen from a module in ``testset/``."""
    source = (
        "import nightingale_coxcomb.instrument.labels\n"
        "from nightingale_coxcomb.instrument import labels\n"
        "from nightingale_coxcomb.instrument.labels import load_labels\n"
        "from ..instrument import labels\n"
        "from ..instrument.labels import Judgment\n"
        "from nightingale_coxcomb.instrument import exclusions, label_notes\n"
        "from nightingale_coxcomb.instrument.exclusions import load_exclusions\n"
        "from . import labels_elsewhere\n"
        "import json\n"
    )
    assert imports_the_label_reader(source, ("nightingale_coxcomb", "testset")) == [1, 2, 3, 4, 5]


def test_alignment_never_imports_the_testset_and_the_rule_that_says_so_has_teeth() -> None:
    """The applier is in ``instrument/``, so the rule above (``test_nothing_in_run_or_instrument_imports_the_
    testset``) already covers it; this shows that rule fails on the one spelling that matters here."""
    path = PACKAGE / "instrument" / "alignment.py"
    assert not imports_of_the_testset(path.read_text(encoding="utf-8"), _package_parts(path))
    bad = path.read_text(encoding="utf-8") + "\nfrom nightingale_coxcomb.testset import align\n"
    assert imports_of_the_testset(bad, _package_parts(path))
