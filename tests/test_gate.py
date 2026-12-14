"""The official gate, the tag-checkout guard and the official dry run (Phase 2.5 IMPLEMENTATION doc §10).

On a synthetic tree in ``tmp_path`` (``tests/lock_tree.py``), so they hold after the real lock exists. Ollama,
the Anthropic client and the key prompt are fakes.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pytest

from nightingale_coxcomb.instrument.request_builder import Refused
from nightingale_coxcomb.run import backends, cli, count_tokens, gate, lock
from tests import lock_tree
from tests.fake_backends import FakeAnthropic, FakeOllama, as_client
from tests.lock_tree import ONE_OF_EACH, PARSER, put
from tests.runs import a_call, git

MODEL = "nc-qwen3.5-4b-base"
DIGEST = "2270a565fa0dc1321c0672e3975a9a07d66ab645c4222a65b903a91f3466dce1"
VERSION = lock_tree.SETTINGS_VERSION  # the real settings file's (changed 2026-12-13: 0.40.22)
CLAUDE_ARMS = ("haiku", "sonnet", "opus")


def identity(version: str = VERSION, digest: str = DIGEST) -> gate.IdentityReader:
    return lambda _host, _model: backends.OllamaIdentity(version, digest, "Q4_K_M")


def unreachable(_host: str, _model: str) -> backends.OllamaIdentity:
    raise backends.RunStopped("Ollama is not answering")


def check(root: Path, arm: str = "haiku", reader: gate.IdentityReader | None = None) -> str:
    return gate.check_official(arm, root=root, reader=reader or identity())


def refusal(root: Path, arm: str = "haiku", reader: gate.IdentityReader | None = None) -> str:
    with pytest.raises(gate.GateClosed) as caught:
        check(root, arm, reader)
    return str(caught.value)


def edit_lock(root: Path, change: Callable[[dict[str, Any]], None]) -> None:
    """Change the lock and commit it, so only the check under test can fail."""
    path = root / lock.LOCK
    document = json.loads(path.read_text(encoding="utf-8"))
    change(document)
    path.chmod(0o644)
    path.write_text(json.dumps(document, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    lock_tree.commit_all(root, "an edited lock")


@pytest.fixture
def root(tmp_path: Path) -> Path:
    return lock_tree.locked(tmp_path / "tree")


# --- the gate ----------------------------------------------------------------------------------------


def test_with_no_lock_the_message_is_exactly_no_lock(tmp_path: Path) -> None:
    with pytest.raises(gate.GateClosed) as caught:
        check(tmp_path)
    assert str(caught.value) == "no lock: `eval-v1` is not tagged (Phase 2.5)"


# Rewritten on tag day, 2026-12-14 (IMPLEMENTATION doc §10.4, §11 step 3): this said the real lock did not
# exist yet. The lock is committed, so it now says the real lock matches the real files. Only the lock and the
# files: the whole gate also refuses an uncommitted tree, which a working checkout often is.
def test_the_real_lock_matches_the_real_files() -> None:
    locked, _ = lock.load(lock_tree.ROOT / gate.LOCK)
    assert locked.protocol == "eval-v1"
    assert lock.differences(lock_tree.ROOT, locked) == []


@pytest.mark.parametrize("arm", gate.ARMS)
def test_it_opens_when_everything_matches_and_returns_the_locks_hash(root: Path, arm: str) -> None:
    assert check(root, arm) == lock.load(root / lock.LOCK)[1]


def test_a_lock_version_it_does_not_know_is_refused(root: Path) -> None:
    edit_lock(root, lambda d: d.update(lock_version=2))
    assert "lock_version 2" in refusal(root)


@pytest.mark.parametrize("name", ONE_OF_EACH)
def test_one_byte_in_each_kind_of_frozen_file_is_refused(root: Path, name: str) -> None:
    with (root / name).open("a", encoding="utf-8") as handle:
        handle.write("\n")
    message = refusal(root)
    assert f"differs from eval-v1: {name}" in message
    assert message.startswith("official refused: ")


def test_an_untracked_module_in_instrument_is_refused(root: Path) -> None:
    put(root, f"{lock.INSTRUMENT_DIR}/sneaky.py", "x")
    message = refusal(root)
    assert message == (
        f"official refused: instrument: added since eval-v1: {lock.INSTRUMENT_DIR}/sneaky.py"
    )


def test_a_removed_file_is_refused(root: Path) -> None:
    (root / PARSER).unlink()
    assert f"instrument: removed since eval-v1: {PARSER}" in refusal(root)


@pytest.mark.parametrize(
    ("arm", "change", "words"),
    [
        ("haiku", {"haiku": "claude-haiku-9"}, "haiku's model differs"),
        ("opus", {"opus": "claude-opus-9"}, "opus's model differs"),
        ("sonnet", {"effort": "medium"}, "sonnet's effort differs"),
        ("haiku", {"max_tokens": 6500}, "haiku's max_tokens differs"),
    ],
)
def test_a_request_that_differs_from_the_locks_is_refused(
    root: Path, arm: str, change: dict[str, Any], words: str
) -> None:
    edit_lock(root, lambda d: d["claude"].update(change))
    assert words in refusal(root, arm)


@pytest.mark.parametrize(
    ("change", "words"),
    [
        ({"base_model": "other"}, "base's model differs"),
        ({"base_digest": "0" * 64}, "base's digest differs"),
    ],
)
def test_a_local_model_that_differs_from_the_locks_is_refused(
    root: Path, change: dict[str, str], words: str
) -> None:
    edit_lock(root, lambda d: d["local"].update(change))
    assert words in refusal(root, "base")


def test_a_dirty_tracked_tree_is_refused_and_an_untracked_file_elsewhere_is_not(root: Path) -> None:
    put(root, "notes.txt", "untracked")
    check(root)
    put(root, lock.UV_LOCK, "version = 2\n")  # tracked, and not frozen
    assert refusal(root) == "official refused: a tracked file differs from HEAD: uv.lock"


def test_the_local_arm_refuses_another_ollama_version_or_digest(root: Path) -> None:
    assert "Ollama's version differs" in refusal(root, "base", identity(version="0.0.1"))
    assert "digest" in refusal(root, "base", identity(digest="0" * 64))


def test_an_ollama_that_cannot_be_reached_fails_the_check(root: Path) -> None:
    assert "Ollama could not be checked" in refusal(root, "base", unreachable)
    check(root, "haiku", unreachable)  # a Claude arm never asks


def test_every_failure_is_reported_at_once(root: Path) -> None:
    put(root, lock.SPEC, "changed\n")
    put(root, f"{lock.INSTRUMENT_DIR}/sneaky.py", "x")
    message = refusal(root, "base", identity(version="0.1.0"))
    for words in ("spec differs", "sneaky.py", "a tracked file differs", "Ollama's version"):
        assert words in message
    assert all(line.startswith("official refused: ") for line in message.splitlines())


def test_the_fine_tuned_arm_and_an_unknown_arm_are_refused(root: Path) -> None:
    assert "arm 5 is Phase 4's addendum" in refusal(root, "fine")
    assert "no arm 'gpt'" in refusal(root, "gpt")


# --- the tag-checkout guard ----------------------------------------------------------------------------


def tag(root: Path) -> None:
    git(root, "tag", "-a", "eval-v1", "-m", "eval-v1: evaluation spec v1")


def not_from_the_tag(root: Path) -> str:
    with pytest.raises(gate.GateClosed) as caught:
        gate.check_tag_checkout(root=root)
    return str(caught.value)


def test_the_tagged_commit_is_accepted_through_an_annotated_tag(root: Path) -> None:
    tag(root)
    assert git(root, "cat-file", "-t", "refs/tags/eval-v1").strip() == "tag"
    assert gate.check_tag_checkout(root=root) == lock.load(root / lock.LOCK)[1]


def test_one_commit_later_is_refused(root: Path) -> None:
    tag(root)
    put(root, "notes.txt", "later")
    lock_tree.commit_all(root, "later")
    assert "not the commit eval-v1 points to" in not_from_the_tag(root)


def test_a_dirty_tree_and_a_changed_frozen_file_are_both_named(root: Path) -> None:
    tag(root)
    put(root, lock.SPEC, "changed\n")
    message = not_from_the_tag(root)
    assert "a tracked file differs" in message and "spec differs" in message


def test_no_such_tag_is_refused(root: Path) -> None:
    git(root, "branch", "eval-v1")  # a branch of the same name is not the tag
    assert "the tag eval-v1 cannot be read" in not_from_the_tag(root)


def test_a_lock_that_is_not_in_the_tagged_commit_is_refused(tmp_path: Path) -> None:
    root = lock_tree.build(tmp_path / "tree")
    tag(root)
    lock.write(root)  # untracked: the clean-tree check alone would not see it
    assert "lock.json is not committed in HEAD" in not_from_the_tag(root)


def test_the_tag_guard_with_no_lock_says_no_lock(tmp_path: Path) -> None:
    root = lock_tree.build(tmp_path / "tree")
    tag(root)
    assert gate.NO_LOCK in not_from_the_tag(root)


# --- the official calls' form --------------------------------------------------------------------------


def test_the_official_form_wants_exactly_the_frozen_sets_calls() -> None:
    calls = [a_call(f"NCT{n:08d}", "inclusion", "sigir-20141") for n in (1, 2, 3)]
    ids = [call.request_id for call in calls]
    backends.check_official_calls(calls, ids)
    with pytest.raises(Refused, match="missing"):
        backends.check_official_calls(calls[:2], ids)
    with pytest.raises(Refused, match="not in the frozen set"):
        backends.check_official_calls(calls, ids[:2])
    with pytest.raises(Refused, match="twice"):
        backends.check_official_calls([*calls, calls[0]], ids)
    trec = a_call()
    with pytest.raises(Refused, match="not a test call"):
        backends.check_official_calls([trec], [trec.request_id])


# --- official --dry-run --------------------------------------------------------------------------------


@dataclass
class Rig:
    runner: cli.Runner
    client: FakeAnthropic
    asked: list[str] = field(default_factory=list)
    said: list[str] = field(default_factory=list)


def ollama() -> FakeOllama:
    fake = FakeOllama()
    fake.version, fake.digest, fake.model = VERSION, DIGEST, f"{MODEL}:latest"
    return fake


def a_rig(root: Path, http: FakeOllama) -> Rig:
    client = FakeAnthropic()
    rig = Rig(cli.Runner(), client)

    def asked(prompt: str) -> str:
        rig.asked.append(prompt)
        return "yes"

    def make_client(_key: str) -> backends.Client:
        rig.asked.append("make_client")
        return as_client(client)

    rig.runner = cli.Runner(
        root=root,
        getpass=asked,
        ask=asked,
        say=rig.said.append,
        make_client=make_client,
        http=http,
        environ={},
    )
    return rig


def tree_of(root: Path) -> dict[str, bytes]:
    return {
        p.relative_to(root).as_posix(): p.read_bytes()
        for p in root.rglob("*")
        if p.is_file() and ".git" not in p.parts
    }


@pytest.mark.parametrize("arm", gate.ARMS)
def test_the_dry_run_builds_210_calls_and_sends_asks_and_writes_nothing(
    root: Path, arm: str
) -> None:
    http = ollama()
    rig = a_rig(root, http)
    before = tree_of(root)
    assert cli.main(["official", "--arm", arm, "--dry-run"], runner=rig.runner) == cli.EXIT_OK
    assert tree_of(root) == before
    assert rig.asked == [] and rig.client.sent == [] and rig.client.counted == []
    assert rig.client.batches.created == [] and http.chat_bodies == []
    assert all(path in ("/api/version", "/api/tags") for _, path in http.requests)
    assert bool(http.requests) == (arm == "base")
    text = "\n".join(rig.said)
    assert f"official {arm}: " in text and "test calls built and checked: 210" in text
    assert lock.load(root / lock.LOCK)[1] in text and rig.said[-1] == "dry run: nothing sent"
    assert "made-up" not in text and "sigir-" not in text  # no prompt, note or criterion
    expected = MODEL if arm == "base" else f"claude-{arm}-5-5"
    assert f'"model": "{expected}"' in text


def test_the_dry_run_refuses_test_bytes_that_are_not_the_locked_ones(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The gate has already compared the file; this is the file changing between the two reads."""
    real = count_tokens.read_test_calls
    monkeypatch.setattr(count_tokens, "read_test_calls", lambda path: (real(path)[0], "0" * 64))
    rig = a_rig(root, ollama())
    with pytest.raises(gate.GateClosed, match="not the ones the lock names"):
        rig.runner.official("haiku", True)
    assert rig.said == []


def test_the_dry_run_is_refused_by_the_gate_before_the_test_set_is_read(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    put(root, lock.SPEC, "changed\n")

    def never(_path: Path) -> object:
        raise AssertionError("the test set was read past a closed gate")

    monkeypatch.setattr(count_tokens, "read_test_calls", never)
    with pytest.raises(gate.GateClosed, match="spec differs"):
        a_rig(root, ollama()).runner.official("haiku", True)


def test_without_dry_run_it_is_refused_before_anything_is_read(tmp_path: Path) -> None:
    rig = a_rig(tmp_path / "nothing-here", ollama())
    with pytest.raises(gate.GateClosed, match="Phase 3's; nothing was read or sent"):
        rig.runner.official("haiku", False)
    assert rig.asked == []


# *Added 2026-12-13 (Opus's review of step 4):* the official gate, like the tag guard, wants the lock in HEAD.
def test_an_untracked_lock_is_refused_by_the_official_gate(tmp_path: Path) -> None:
    root = lock_tree.build(tmp_path / "tree")
    lock.write(root)  # untracked: check 4 alone (tracked files only) would not see it
    assert refusal(root) == "official refused: benchmark/lock.json is not committed in HEAD"
