"""``make deploy-check`` (Phase 1.5 IMPLEMENTATION doc §12.7): every refusal, with git and the build
handed in, so no test needs git state, the Vercel CLI or a network."""

from __future__ import annotations

import json
import shutil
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


PAGES = ("index.html", "404.html", "stories/nora/index.html")


def page(*, noindex: bool = True, commit: str = HEAD, dirty: bool = False) -> str:
    """A built page's head, with what the check looks for, as React writes it."""
    robots = '<meta name="robots" content="noindex"/>' if noindex else ""
    mark = '<meta name="build-dirty" content="true"/>' if dirty else ""
    return f'<html><head>{robots}<meta name="build-commit" content="{commit}"/>{mark}</head></html>'


def write_output(web: Path, *, meta: bool = True, headers: dict[str, str] | None = None) -> None:
    """A build output as `vercel build` writes it: static files and config.json's routes."""
    static = web / ".vercel" / "output" / "static"
    (static / "assets").mkdir(parents=True)
    for name in PAGES:
        (static / name).parent.mkdir(parents=True, exist_ok=True)
        (static / name).write_text(page(noindex=meta), encoding="utf-8")
    (static / "assets" / "mode.js").write_text("(()=>{})();", encoding="utf-8")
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
    write_function(web)


def write_function(web: Path, **changed: object) -> Path:
    """The built function as `vercel build` writes it: its code, its settings, and where its rules lie."""
    (web / "build").mkdir(exist_ok=True)
    (web / "build" / "rules.json").write_text('{"NCT00000001": {}}', encoding="utf-8")
    (web / "build" / "prompt.json").write_text('{"version": "pair-v0"}', encoding="utf-8")
    folder = web / ".vercel" / "output" / "functions" / "api" / "beside.func"
    (folder / "api").mkdir(parents=True, exist_ok=True)
    (folder / "api" / "beside.js").write_text("export default {};", encoding="utf-8")
    config = {
        "runtime": "nodejs22.x",
        "environment": {},
        "filePathMap": {name: name for name in deploy.CARRIED},
        **changed,
    }
    (folder / ".vc-config.json").write_text(json.dumps(config), encoding="utf-8")
    return folder


@pytest.fixture
def web(tmp_path: Path) -> Path:
    web = tmp_path / "web"
    (web / ".vercel").mkdir(parents=True)
    (web / ".vercel" / "project.json").write_text("{}", encoding="utf-8")
    (web / "vercel.json").write_text(json.dumps({"headers": HEADERS}), encoding="utf-8")
    write_copy(web)
    return web


def write_copy(web: Path, *drafts: str) -> None:
    entries: list[dict[str, object]] = [{"key": "approved", "voice": "own", "text": "Words."}]
    entries += [{"key": key, "voice": "own", "text": "Words.", "draft": True} for key in drafts]
    (web / "src").mkdir(exist_ok=True)
    (web / "src" / "copy.json").write_text(
        json.dumps({"pages": {"site": {"entries": entries}}}), encoding="utf-8"
    )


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
        f"static/{name} has no robots meta tag that says noindex" for name in sorted(PAGES)
    ]


@pytest.mark.parametrize(
    ("html", "message"),
    [
        (page(noindex=False), "has no robots meta tag that says noindex"),
        (page(commit="f" * 40), "does not carry HEAD's SHA (0123456) in its build-commit meta tag"),
        (
            page().replace('name="build-commit"', 'name="other"'),
            "does not carry HEAD's SHA (0123456) in its build-commit meta tag",
        ),
        (page(dirty=True), "says it was built from a tree that was not clean"),
    ],
)
def test_the_output_fails_on_any_one_page(web: Path, html: str, message: str) -> None:
    write_output(web)
    nested = web / ".vercel" / "output" / "static" / "stories" / "nora" / "index.html"
    nested.write_text(html, encoding="utf-8")
    assert check_output(Paths(web), headers_of(web), HEAD) == [
        f"static/stories/nora/index.html {message}"
    ]


def test_a_draft_stops_the_deploy_before_the_build_naming_the_keys(
    web: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write_copy(web, "unfinished", "footer-help")
    git, _ = fake_git()
    assert run_check(Paths(web), git, lambda _f: pytest.fail("built")) == 1
    err = capsys.readouterr().err
    assert "2 draft entries" in err
    assert "site/unfinished, site/footer-help" in err


@pytest.mark.parametrize("content", [None, "{not json", '{"pages": {}}'])
def test_a_copy_file_that_cannot_be_read_is_refused(
    web: Path, capsys: pytest.CaptureFixture[str], content: str | None
) -> None:
    path = web / "src" / "copy.json"
    if content is None:
        path.unlink()
    else:
        path.write_text(content, encoding="utf-8")
    git, _ = fake_git()
    assert run_check(Paths(web), git, lambda _f: pytest.fail("built")) == 1
    assert "cannot be read" in capsys.readouterr().err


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
    js = web / ".vercel" / "output" / "static" / "assets" / "mode.js"
    js.write_text(js.read_text(encoding="utf-8") + '"[his: x]"', encoding="utf-8")
    assert check_output(Paths(web), headers_of(web), HEAD) == [
        "static/assets/mode.js still holds a placeholder"
    ]


def test_the_output_fails_when_the_pages_hold_another_sha(web: Path) -> None:
    write_output(web)
    assert check_output(Paths(web), headers_of(web), "f" * 40) == [
        f"static/{name} does not carry HEAD's SHA (fffffff) in its build-commit meta tag"
        for name in sorted(PAGES)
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


def test_no_function_brings_an_install_of_its_own() -> None:
    """Vercel runs a plain ``npm install`` for a function unless told not to; npm 11 rewrites the lock."""
    config = json.loads((ROOT / "web" / "vercel.json").read_text(encoding="utf-8"))
    assert [f["installCommand"] for f in config["functions"].values()] == [""]


def test_the_command_is_a_usage_error_without_check() -> None:
    with pytest.raises(SystemExit) as exit_info:
        deploy.main([])
    assert exit_info.value.code == 2


# The function and the keys (Phase 6.6 IMPLEMENTATION doc §13 item 5).


def test_the_function_passes_with_its_rules_and_its_prompt_beside_it(web: Path) -> None:
    write_output(web)
    assert deploy.check_function(Paths(web)) == []
    folder = write_function(web, filePathMap={})
    assert deploy.check_function(Paths(web)) == [
        "the function does not carry build/rules.json",
        "the function does not carry build/prompt.json",
    ]
    (folder / "build").mkdir()
    for name in deploy.CARRIED:
        (folder / name).write_bytes((web / name).read_bytes())
    assert deploy.check_function(Paths(web)) == []
    for name in deploy.CARRIED:
        (folder / name).write_text("{}", encoding="utf-8")
    assert deploy.check_function(Paths(web)) == [
        f"the function's {name} is not the one this build wrote" for name in deploy.CARRIED
    ]


def test_a_build_with_no_function_or_one_too_many_fails(web: Path) -> None:
    write_output(web)
    functions = web / ".vercel" / "output" / "functions"
    (functions / "api" / "other.func").mkdir()
    assert "and holds: api/beside.func, api/other.func" in deploy.check_function(Paths(web))[0]
    shutil.rmtree(functions)
    assert "and holds: none" in deploy.check_function(Paths(web))[0]


def test_a_function_on_another_node_or_with_settings_built_in_fails(web: Path) -> None:
    write_output(web)
    write_function(web, runtime="nodejs26.x", environment={"SITUATION": "on"})
    assert deploy.check_function(Paths(web)) == [
        "the function runs on nodejs26.x, not nodejs22.x",
        "the function has settings built into it; they belong in Vercel's own",
    ]


@pytest.mark.parametrize(
    "where", ["static/assets/mode.js", "functions/api/beside.func/api/beside.js", "config.json"]
)
def test_a_key_in_anything_built_stops_the_deploy_and_is_not_printed(
    web: Path, capsys: pytest.CaptureFixture[str], where: str
) -> None:
    key = "sk-ant-" + "api03-" + "a1" * 20
    git, _ = fake_git()

    def build(folder: Path) -> int:
        write_output(folder)
        file = folder / ".vercel" / "output" / where
        text = file.read_text(encoding="utf-8")
        added = f'{text[:-1]}, "x": "{key}"}}' if where == "config.json" else f'{text}"{key}"'
        file.write_text(added, encoding="utf-8")
        return 0

    assert run_check(Paths(web), git, build) == 1
    err = capsys.readouterr().err
    assert f"KEY FOUND [anthropic] {where}:1" in err
    assert key not in err


def test_a_preview_may_have_drafts_and_an_unpushed_commit_and_prints_its_own_command(
    web: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write_copy(web, "unfinished")
    git, calls = fake_git(remote=None)

    def build(folder: Path) -> int:
        write_output(folder)
        return 0

    assert run_check(Paths(web), git, build, preview=True) == 0
    out = capsys.readouterr().out
    assert "1 entries of copy.json are drafts" in out
    assert out.rstrip().endswith("npx vercel@68.6.0 deploy --prebuilt")
    assert ["rev-parse", "origin/main"] not in calls


def test_a_preview_is_still_a_clean_commit(web: Path, capsys: pytest.CaptureFixture[str]) -> None:
    git, _ = fake_git(status=" M web/api/beside.ts\n")
    assert run_check(Paths(web), git, lambda _f: pytest.fail("built"), preview=True) == 1
    assert "not clean before the build" in capsys.readouterr().err
