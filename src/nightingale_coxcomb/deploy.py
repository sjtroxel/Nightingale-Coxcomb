"""``python -m nightingale_coxcomb.deploy check``: build the site for Vercel and check it before he deploys.

Phase 1.5 IMPLEMENTATION doc §12.7 (scope decision 1; D4 (a)). ``make deploy-check`` runs it. It never
deploys: it builds, checks what it built, and prints the one command he types to upload exactly that.

**In order, stopping at the first refusal:**

1. **The tree is clean** (``git status --porcelain`` lists nothing), so the commit on the page is the code
   that was built.
2. **``HEAD`` equals ``origin/main``** (the local ref, as of his last push or fetch; no network), so the
   commit the page links to exists on GitHub.
3. **``web/.vercel/project.json`` exists**: the folder is linked to the Vercel project (``vercel link``,
   once, his).
4. **``web/src/copy.json`` has no ``draft``**: words Claude wrote that he has not approved. The keys are
   named. It stops here, before the build.
5. **``npx --yes vercel@68.6.0 build --prod``** from ``web/``, its output shown as it runs. ``vercel.json``
   makes its install ``npm ci``, which never writes the lock file.
6. **The tree is still clean** after the build (the install and the build wrote only ignored files).
7. **The build output** (``web/.vercel/output``): every HTML file under ``static/`` carries a robots meta
   tag saying ``noindex``, has the full SHA of ``HEAD`` in ``<meta name="build-commit">`` (so the page shows
   the commit just checked) and has no ``<meta name="build-dirty">``; ``config.json``'s routes carry every
   header of ``web/vercel.json``, value for value (the ``X-Robots-Tag: noindex`` and the content security
   policy among them; §18's open item, checked here rather than assumed); no built file still holds a
   ``[his:`` placeholder.

8. **The site's one function** (Phase 6.6 IMPLEMENTATION doc §13 item 5): ``api/beside`` and no other, on Node
   22, with the rules and the prompt packed beside it and no setting built in. **No key in anything built,**
   page or function: ``keycheck``'s rules over every file.

Then it prints the deploy command and stops. Every refusal names what failed and what to do.

**``check --preview``** (Phase 6.6) is the same for a protected preview, which only he can open, signed in to
Vercel. Two things are looser: words he has not approved are counted and allowed, since a preview is how he
sees them, and the commit need not be on GitHub. The tree must still be clean, so what he tries is a commit.

**Exit codes:** 0 everything passed; 1 a check failed; 2 a usage error (argparse). Git and the build are
parameters, so the tests run every refusal without git state or a network.

*Changed 2026-12-26 (Phase 6 Part A step 2):* the site is many pages of finished HTML, so the commit is
looked for in each page's meta tag rather than in the built JavaScript, ``noindex`` in every page, and a
draft in ``copy.json`` stops a deploy.

Standard library only (``tests/test_architecture.py``).
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from nightingale_coxcomb import keycheck
from nightingale_coxcomb.wording import WordingError, draft_keys

EXIT_OK = 0
EXIT_FAILED = 1

VERCEL = "vercel@68.6.0"  # the CLI Phase 0 deployed with (IMPLEMENTATION doc §2)
BUILD_COMMAND = ("npx", "--yes", VERCEL, "build", "--prod")
DEPLOY_COMMAND = f"npx {VERCEL} deploy --prebuilt --prod"
PREVIEW_BUILD_COMMAND = BUILD_COMMAND[:-1]
PREVIEW_COMMAND = f"npx {VERCEL} deploy --prebuilt"
FUNCTION = "api/beside.func"
RUNTIME = "nodejs22.x"
CARRIED = ("build/rules.json", "build/prompt.json")  # what the function reads
PLACEHOLDER_MARK = "[his:"  # web/src/copy.ts's PLACEHOLDER_MARK
TEXT_SUFFIXES = {".html", ".js", ".css", ".json", ".txt", ".xml", ".svg", ".map"}

Git = Callable[[Sequence[str]], str]
Build = Callable[[Path], int]


class DeployCheckFailed(Exception):
    """A check failed; the message says which and what to do."""


@dataclass(frozen=True)
class Paths:
    web: Path = Path("web")

    @property
    def project(self) -> Path:
        return self.web / ".vercel" / "project.json"

    @property
    def output(self) -> Path:
        return self.web / ".vercel" / "output"

    @property
    def vercel_json(self) -> Path:
        return self.web / "vercel.json"

    @property
    def copy(self) -> Path:
        return self.web / "src" / "copy.json"


def run_git(args: Sequence[str]) -> str:
    completed = subprocess.run(["git", *args], capture_output=True, text=True, check=True)
    return completed.stdout


def run_build(web: Path) -> int:
    return _run_build(web, BUILD_COMMAND)


def run_preview_build(web: Path) -> int:
    return _run_build(web, PREVIEW_BUILD_COMMAND)


def _run_build(web: Path, command: Sequence[str]) -> int:
    print(f"deploy-check: running {' '.join(command)} in {web}/", flush=True)
    return subprocess.run(list(command), cwd=web).returncode


def check_tree_clean(git: Git, when: str) -> None:
    if git(["status", "--porcelain"]).strip():
        raise DeployCheckFailed(
            f"the tree is not clean {when}: commit or remove every change first "
            "(`git status` lists them); the page must show the commit it was built from"
        )


def check_head_pushed(git: Git) -> str:
    head = git(["rev-parse", "HEAD"]).strip()
    try:
        remote = git(["rev-parse", "origin/main"]).strip()
    except subprocess.CalledProcessError as error:
        raise DeployCheckFailed("there is no origin/main to compare HEAD with") from error
    if head != remote:
        raise DeployCheckFailed(
            f"HEAD ({head[:7]}) is not origin/main ({remote[:7]}): push first, so the commit the page "
            "links to exists on GitHub"
        )
    return head


def check_linked(paths: Paths) -> None:
    if not paths.project.is_file():
        raise DeployCheckFailed(
            f"{paths.project} is missing: link the folder once, from web/, with "
            f"`npx {VERCEL} link` and then `npx {VERCEL} pull --yes --environment=production`"
        )


def check_drafts(paths: Paths, *, preview: bool = False) -> None:
    try:
        drafts = draft_keys(paths.copy.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, WordingError) as error:
        raise DeployCheckFailed(f"{paths.copy} cannot be read ({type(error).__name__})") from error
    if drafts and preview:
        print(
            f"deploy-check: {len(drafts)} entries of copy.json are drafts, which a preview may show"
        )
    elif drafts:
        raise DeployCheckFailed(
            f"{paths.copy} still has {len(drafts)} draft entries, words he has not approved: "
            f"{', '.join(drafts)}"
        )


def expected_headers(paths: Paths) -> dict[str, str]:
    config = json.loads(paths.vercel_json.read_text(encoding="utf-8"))
    out: dict[str, str] = {}
    for rule in config.get("headers", []):
        for header in rule.get("headers", []):
            out[header["key"].lower()] = header["value"]
    if not out:
        raise DeployCheckFailed(f"{paths.vercel_json} names no headers")
    return out


def meta_contents(html: str, name: str) -> list[str]:
    """The ``content`` of each ``<meta name="name">`` of a page (empty string for none)."""
    found: list[str] = []
    for tag in re.findall(r"<meta\b[^>]*>", html, re.IGNORECASE):
        if re.search(rf"\bname\s*=\s*[\"']?{name}[\"'\s/>]", tag, re.IGNORECASE):
            content = re.search(r"\bcontent\s*=\s*[\"']([^\"']*)[\"']", tag, re.IGNORECASE)
            found.append(content.group(1) if content else "")
    return found


def check_page(name: str, html: str, head: str) -> list[str]:
    """What one built page is missing or must not carry."""
    failures: list[str] = []
    if not any(re.search(r"\bnoindex\b", c, re.IGNORECASE) for c in meta_contents(html, "robots")):
        failures.append(f"{name} has no robots meta tag that says noindex")
    if meta_contents(html, "build-commit") != [head]:
        failures.append(
            f"{name} does not carry HEAD's SHA ({head[:7]}) in its build-commit meta tag"
        )
    if meta_contents(html, "build-dirty"):
        failures.append(f"{name} says it was built from a tree that was not clean")
    return failures


def check_output(paths: Paths, headers: dict[str, str], head: str) -> list[str]:
    """Every failure in the build output, as messages (empty when it passes)."""
    failures: list[str] = []
    output = paths.output
    static = output / "static"
    if not (static / "index.html").is_file():
        return [f"{static / 'index.html'} is missing: the build wrote no page"]
    for page in sorted(static.rglob("*.html")):
        name = str(page.relative_to(output))
        failures.extend(check_page(name, page.read_text(encoding="utf-8"), head))

    config_path = output / "config.json"
    if not config_path.is_file():
        failures.append("config.json is missing from the build output")
    else:
        routes = json.loads(config_path.read_text(encoding="utf-8")).get("routes", [])
        served: dict[str, str] = {}
        for route in routes:
            for key, value in (route.get("headers") or {}).items():
                served.setdefault(key.lower(), value)
        for key, value in headers.items():
            if key not in served:
                failures.append(f"config.json's routes do not carry the header {key}")
            elif served[key] != value:
                failures.append(f"config.json's routes carry {key} with a different value")

    for file in sorted(p for p in static.rglob("*") if p.is_file()):
        if file.suffix not in TEXT_SUFFIXES:
            continue
        if PLACEHOLDER_MARK in file.read_text(encoding="utf-8", errors="replace"):
            failures.append(f"{file.relative_to(output)} still holds a placeholder")
    return failures


def check_function(paths: Paths) -> list[str]:
    """What is wrong with the built function (empty when it passes)."""
    functions = paths.output / "functions"
    found = sorted(str(p.relative_to(functions)) for p in functions.rglob("*.func"))
    if found != [FUNCTION]:
        return [
            f"the build must hold one function, {FUNCTION}, and holds: {', '.join(found) or 'none'}"
        ]
    folder = functions / FUNCTION
    config = json.loads((folder / ".vc-config.json").read_text(encoding="utf-8"))
    failures: list[str] = []
    if config.get("runtime") != RUNTIME:
        failures.append(f"the function runs on {config.get('runtime')}, not {RUNTIME}")
    if config.get("environment"):
        failures.append("the function has settings built into it; they belong in Vercel's own")
    # Large files are named here and uploaded from where they lie.
    for name in CARRIED:
        mapped = (config.get("filePathMap") or {}).get(name)
        file = paths.web / mapped if mapped else folder / name
        if not file.is_file():
            failures.append(f"the function does not carry {name}")
        elif file.read_bytes() != (paths.web / name).read_bytes():
            failures.append(f"the function's {name} is not the one this build wrote")
    return failures


def check_keys(paths: Paths) -> list[str]:
    """No key in anything built. The message is keycheck's own, which never prints the key."""
    failures: list[str] = []
    for file in sorted(p for p in paths.output.rglob("*") if p.is_file()):
        data = file.read_bytes()
        if keycheck.is_binary(data):
            continue
        name = str(file.relative_to(paths.output))
        text = data.decode("utf-8", errors="replace")
        failures.extend(finding.report() for finding in keycheck.scan_text(text, name))
    return failures


def run_check(
    paths: Paths, git: Git = run_git, build: Build | None = None, *, preview: bool = False
) -> int:
    run = build or (run_preview_build if preview else run_build)
    try:
        check_tree_clean(git, "before the build")
        head = git(["rev-parse", "HEAD"]).strip() if preview else check_head_pushed(git)
        check_linked(paths)
        check_drafts(paths, preview=preview)
        headers = expected_headers(paths)
        where = "a preview" if preview else "origin/main"
        print(f"deploy-check: tree clean, HEAD {head[:7]} is for {where}, folder linked")
        code = run(paths.web)
        if code != 0:
            raise DeployCheckFailed(f"the Vercel build exited {code}")
        check_tree_clean(git, "after the build")
        failures = check_output(paths, headers, head) + check_function(paths) + check_keys(paths)
    except DeployCheckFailed as error:
        print(f"deploy-check FAILED: {error}", file=sys.stderr)
        return EXIT_FAILED
    if failures:
        for message in failures:
            print(f"deploy-check FAILED: {message}", file=sys.stderr)
        return EXIT_FAILED
    print(
        f"deploy-check: every page carries noindex and commit {head[:7]} and was built from a clean tree; "
        "the routes carry the policy and every header of vercel.json; no placeholder; one function, "
        "with its rules; no key in anything built"
    )
    print("deploy-check: ok. To deploy exactly this build, from web/, type:")
    print(f"    {PREVIEW_COMMAND if preview else DEPLOY_COMMAND}")
    return EXIT_OK


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m nightingale_coxcomb.deploy",
        description="Build the page for Vercel and check it; never deploys.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser(
        "check", help="check the tree, build with the Vercel CLI, check the output"
    )
    check.add_argument("--preview", action="store_true", help="for a preview only he can open")
    return run_check(Paths(), preview=parser.parse_args(argv).preview)


if __name__ == "__main__":
    sys.exit(main())
