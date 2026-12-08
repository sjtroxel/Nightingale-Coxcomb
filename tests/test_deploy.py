"""``make deploy-check`` (Phase 1.5 IMPLEMENTATION doc §12.7): every refusal, with git and the build
handed in, so no test needs git state, the Vercel CLI or a network."""

from __future__ import annotations

import json
import subprocess
from collections.abc import Sequence
from pathlib import Path

import pytest

from nightingale_coxcomb import deploy
from nightingale_coxcomb.deploy import Paths, check_output, run_check

ROOT = Path(__file__).resolve().parents[1]
HEAD = "0123456789abcdef0123456789abcdef01234567"
HEADERS = json.loads((ROOT / "web" / "vercel.json").read_text(encoding="utf-8"))["headers"]


def fake_git(
    status: str = "", head: str = HEAD, remote: str | None = HEAD
) -> tuple[deploy.Git, list[list[str]]]:
    calls: list[list[str]] = []

    def git(args: Sequence[str]) -> str:
        calls.append(list(args))
        if args[0] == "status":
            return status
        if args == ["rev-parse", "HEAD"]:
            return head + "\n"
        if args == ["rev-parse", "origin/main"]:
            if remote is None:
                raise subprocess.CalledProcessError(128, "git")
            return remote + "\n"
        raise AssertionError(args)

    return git, calls


def write_output(web: Path, *, meta: bool = True, headers: dict[str, str] | None = None) -> None:
    """A build output as `vercel build` writes it: static files and config.json's routes."""
    static = web / ".vercel" / "output" / "static"
    (static / "assets").mkdir(parents=True)
    robots = '<meta name="robots" content="noindex" />' if meta else ""
    (static / "index.html").write_text(f"<html><head>{robots}</head></html>", encoding="utf-8")
    (static / "assets" / "index.js").write_text(f'const c="{HEAD}";', encoding="utf-8")
    served = (
        headers
        if headers is not None
        else {h["key"]: h["value"] for rule in HEADERS for h in rule["headers"]}
    )
    config = {
        "version": 3,
        "routes": [
            {"src": "^/(.*)$", "headers": served, "continue": True},
            {"handle": "filesystem"},
        ],
    }
    (web / ".vercel" / "output" / "config.json").write_text(json.dumps(config), encoding="utf-8")


@pytest.fixture
def web(tmp_path: Path) -> Path:
    web = tmp_path / "web"
    (web / ".vercel").mkdir(parents=True)
    (web / ".vercel" / "project.json").write_text("{}", encoding="utf-8")
    (web / "vercel.json").write_text(json.dumps({"headers": HEADERS}), encoding="utf-8")
    return web


def headers_of(web: Path) -> dict[str, str]:
    return deploy.expected_headers(Paths(web))


def test_a_good_build_passes_and_prints_the_deploy_command(
    web: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    git, _ = fake_git()
    built: list[Path] = []

    def build(folder: Path) -> int:
        built.append(folder)
        write_output(folder)
        return 0

    assert run_check(Paths(web), git, build) == 0
    assert built == [web]
    out = capsys.readouterr().out
    assert "npx vercel@68.6.0 deploy --prebuilt --prod" in out
    assert "0123456" in out


def test_a_dirty_tree_is_refused_before_the_build(
    web: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    git, _ = fake_git(status=" M web/src/copy.json\n")
    assert run_check(Paths(web), git, lambda _f: pytest.fail("built")) == 1
    assert "not clean before the build" in capsys.readouterr().err


def test_a_head_that_is_not_pushed_is_refused(
    web: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    git, _ = fake_git(remote="f" * 40)
    assert run_check(Paths(web), git, lambda _f: pytest.fail("built")) == 1
    assert "push first" in capsys.readouterr().err


def test_no_origin_main_is_refused(web: Path, capsys: pytest.CaptureFixture[str]) -> None:
    git, _ = fake_git(remote=None)
    assert run_check(Paths(web), git, lambda _f: pytest.fail("built")) == 1
    assert "no origin/main" in capsys.readouterr().err


def test_an_unlinked_folder_is_refused_with_the_link_command(
    web: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (web / ".vercel" / "project.json").unlink()
    git, _ = fake_git()
    assert run_check(Paths(web), git, lambda _f: pytest.fail("built")) == 1
    assert "npx vercel@68.6.0 link" in capsys.readouterr().err


def test_a_failed_build_is_refused(web: Path, capsys: pytest.CaptureFixture[str]) -> None:
    git, _ = fake_git()
    assert run_check(Paths(web), git, lambda _f: 3) == 1
    assert "the Vercel build exited 3" in capsys.readouterr().err


def test_a_build_that_dirties_the_tree_is_refused(
    web: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    state = {"built": False}

    def git(args: Sequence[str]) -> str:
        if args[0] == "status":
            return " M web/package-lock.json\n" if state["built"] else ""
        return HEAD

    def build(folder: Path) -> int:
        state["built"] = True
        write_output(folder)
        return 0

    assert run_check(Paths(web), git, build) == 1
    assert "not clean after the build" in capsys.readouterr().err


def test_the_output_passes_when_everything_is_there(web: Path) -> None:
    write_output(web)
    assert check_output(Paths(web), headers_of(web), HEAD) == []


def test_the_output_fails_without_the_robots_meta(web: Path) -> None:
    write_output(web, meta=False)
    assert check_output(Paths(web), headers_of(web), HEAD) == [
        "static/index.html has no robots meta tag that says noindex"
    ]


def test_the_output_fails_on_a_missing_header(web: Path) -> None:
    served = {h["key"]: h["value"] for rule in HEADERS for h in rule["headers"]}
    del served["X-Robots-Tag"]
    write_output(web, headers=served)
    assert check_output(Paths(web), headers_of(web), HEAD) == [
        "config.json's routes do not carry the header x-robots-tag"
    ]


def test_the_output_fails_on_a_changed_policy(web: Path) -> None:
    served = {h["key"]: h["value"] for rule in HEADERS for h in rule["headers"]}
    served["Content-Security-Policy"] = "default-src *"
    write_output(web, headers=served)
    assert check_output(Paths(web), headers_of(web), HEAD) == [
        "config.json's routes carry content-security-policy with a different value"
    ]


def test_header_names_are_compared_without_case(web: Path) -> None:
    served = {h["key"].lower(): h["value"] for rule in HEADERS for h in rule["headers"]}
    write_output(web, headers=served)
    assert check_output(Paths(web), headers_of(web), HEAD) == []


def test_the_output_fails_on_a_placeholder(web: Path) -> None:
    write_output(web)
    js = web / ".vercel" / "output" / "static" / "assets" / "index.js"
    js.write_text(js.read_text(encoding="utf-8") + '"[his: x]"', encoding="utf-8")
    assert check_output(Paths(web), headers_of(web), HEAD) == [
        "static/assets/index.js still holds a placeholder"
    ]


def test_the_output_fails_when_the_script_lacks_heads_sha(web: Path) -> None:
    write_output(web)
    assert check_output(Paths(web), headers_of(web), "f" * 40) == [
        "the built JavaScript does not hold HEAD's SHA (fffffff)"
    ]


def test_the_output_fails_with_no_page(web: Path) -> None:
    assert check_output(Paths(web), headers_of(web), HEAD)[0].endswith("the build wrote no page")


def test_the_real_vercel_json_installs_with_npm_ci_and_names_the_four_headers() -> None:
    config = json.loads((ROOT / "web" / "vercel.json").read_text(encoding="utf-8"))
    assert config["installCommand"] == "npm ci"
    assert set(deploy.expected_headers(Paths(ROOT / "web"))) == {
        "x-robots-tag",
        "content-security-policy",
        "x-content-type-options",
        "referrer-policy",
    }


def test_the_command_is_a_usage_error_without_check() -> None:
    with pytest.raises(SystemExit) as exit_info:
        deploy.main([])
    assert exit_info.value.code == 2
