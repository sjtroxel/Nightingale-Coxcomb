"""``python -m nightingale_coxcomb.deploy check``: build the page for Vercel and check it before he deploys.

Phase 1.5 IMPLEMENTATION doc §12.7 (scope decision 1; D4 (a)). ``make deploy-check`` runs it. It never
deploys: it builds, checks what it built, and prints the one command he types to upload exactly that.

**In order, stopping at the first refusal:**

1. **The tree is clean** (``git status --porcelain`` lists nothing), so the commit on the page is the code
   that was built.
2. **``HEAD`` equals ``origin/main``** (the local ref, as of his last push or fetch; no network), so the
   commit the page links to exists on GitHub.
3. **``web/.vercel/project.json`` exists**: the folder is linked to the Vercel project (``vercel link``,
   once, his).
4. **``npx --yes vercel@68.6.0 build --prod``** from ``web/``, its output shown as it runs. ``vercel.json``
   makes its install ``npm ci``, which never writes the lock file.
5. **The tree is still clean** after the build (the install and the build wrote only ignored files).
6. **The build output** (``web/.vercel/output``): ``static/index.html`` carries a robots meta tag saying
   ``noindex``; ``config.json``'s routes carry every header of ``web/vercel.json``, value for value (the
   ``X-Robots-Tag: noindex`` and the content security policy among them; §18's open item, checked here
   rather than assumed); no built file still holds a ``[his:`` placeholder; the built JavaScript holds the
   full SHA of ``HEAD``, so the page shows the commit just checked.

Then it prints the deploy command and stops. Every refusal names what failed and what to do.

**Exit codes:** 0 everything passed; 1 a check failed; 2 a usage error (argparse). Git and the build are
parameters, so the tests run every refusal without git state or a network.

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

EXIT_OK = 0
EXIT_FAILED = 1

VERCEL = "vercel@68.6.0"  # the CLI Phase 0 deployed with (IMPLEMENTATION doc §2)
BUILD_COMMAND = ("npx", "--yes", VERCEL, "build", "--prod")
DEPLOY_COMMAND = f"npx {VERCEL} deploy --prebuilt --prod"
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


def run_git(args: Sequence[str]) -> str:
    completed = subprocess.run(["git", *args], capture_output=True, text=True, check=True)
    return completed.stdout


def run_build(web: Path) -> int:
    print(f"deploy-check: running {' '.join(BUILD_COMMAND)} in {web}/", flush=True)
    return subprocess.run(list(BUILD_COMMAND), cwd=web).returncode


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


def expected_headers(paths: Paths) -> dict[str, str]:
    config = json.loads(paths.vercel_json.read_text(encoding="utf-8"))
    out: dict[str, str] = {}
    for rule in config.get("headers", []):
        for header in rule.get("headers", []):
            out[header["key"].lower()] = header["value"]
    if not out:
        raise DeployCheckFailed(f"{paths.vercel_json} names no headers")
    return out


def check_output(paths: Paths, headers: dict[str, str], head: str) -> list[str]:
    """Every failure in the build output, as messages (empty when it passes)."""
    failures: list[str] = []
    output = paths.output
    index = output / "static" / "index.html"
    if not index.is_file():
        return [f"{index} is missing: the build wrote no page"]
    html = index.read_text(encoding="utf-8")
    robots = [
        tag
        for tag in re.findall(r"<meta\b[^>]*>", html, re.IGNORECASE)
        if re.search(r"\bname\s*=\s*[\"']?robots\b", tag, re.IGNORECASE)
    ]
    if not any(re.search(r"\bcontent\s*=\s*[\"'][^\"']*\bnoindex\b", t, re.I) for t in robots):
        failures.append("static/index.html has no robots meta tag that says noindex")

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

    static = output / "static"
    scripts = ""
    for file in sorted(p for p in static.rglob("*") if p.is_file()):
        if file.suffix not in TEXT_SUFFIXES:
            continue
        text = file.read_text(encoding="utf-8", errors="replace")
        if PLACEHOLDER_MARK in text:
            failures.append(f"{file.relative_to(output)} still holds a placeholder")
        if file.suffix == ".js":
            scripts += text
    if head not in scripts:
        failures.append(f"the built JavaScript does not hold HEAD's SHA ({head[:7]})")
    return failures


def run_check(paths: Paths, git: Git = run_git, build: Build = run_build) -> int:
    try:
        check_tree_clean(git, "before the build")
        head = check_head_pushed(git)
        check_linked(paths)
        headers = expected_headers(paths)
        print(f"deploy-check: tree clean, HEAD {head[:7]} is origin/main, folder linked")
        code = build(paths.web)
        if code != 0:
            raise DeployCheckFailed(f"the Vercel build exited {code}")
        check_tree_clean(git, "after the build")
        failures = check_output(paths, headers, head)
    except DeployCheckFailed as error:
        print(f"deploy-check FAILED: {error}", file=sys.stderr)
        return EXIT_FAILED
    if failures:
        for message in failures:
            print(f"deploy-check FAILED: {message}", file=sys.stderr)
        return EXIT_FAILED
    print(
        f"deploy-check: the build output carries noindex (meta and header), the policy and every header "
        f"of vercel.json, no placeholder, and commit {head[:7]}"
    )
    print("deploy-check: ok. To deploy exactly this build, from web/, type:")
    print(f"    {DEPLOY_COMMAND}")
    return EXIT_OK


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m nightingale_coxcomb.deploy",
        description="Build the page for Vercel and check it; never deploys.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check", help="check the tree, build with the Vercel CLI, check the output")
    parser.parse_args(argv)
    return run_check(Paths())


if __name__ == "__main__":
    sys.exit(main())
