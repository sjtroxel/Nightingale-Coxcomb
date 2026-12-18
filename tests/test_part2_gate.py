"""The gate for the teacher and arm 5 (Phase 4 Part 2 IMPLEMENTATION doc §5.1; its step 2 prompt §1).

On ``tests/part2_tree.py``'s synthetic checkout. Ollama is a fake that records what it was asked.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from nightingale_coxcomb.arm5 import addendum, lock_arm5
from nightingale_coxcomb.run import backends, eval_settings, gate, lock, lock_scoring
from nightingale_coxcomb.run.records import OllamaSettings
from tests import lock_tree, part2_tree
from tests.lock_tree import commit_all, put

BASE_DIGEST = "2270a565fa0dc1321c0672e3975a9a07d66ab645c4222a65b903a91f3466dce1"
VERSION = lock_tree.SETTINGS_VERSION


class Reader:
    """An ``IdentityReader`` that records what it was asked and answers as scripted."""

    def __init__(self, version: str = VERSION, digest: str = part2_tree.TEACHER_DIGEST) -> None:
        self.version, self.digest = version, digest
        self.asked: list[tuple[str, str]] = []

    def __call__(self, host: str, model: str) -> backends.OllamaIdentity:
        self.asked.append((host, model))
        return backends.OllamaIdentity(self.version, self.digest, "Q4_K_M")


def closed(root: Path, arm: str, reader: gate.IdentityReader) -> str:
    with pytest.raises(gate.GateClosed) as caught:
        gate.check_official(arm, root=root, reader=reader)
    return str(caught.value)


@pytest.fixture
def root(tmp_path: Path) -> Path:
    return part2_tree.tree(tmp_path)


def settings_of(root: Path) -> eval_settings.EvalSettings:
    return eval_settings.load_eval_settings(root / lock.SETTINGS)


# --- the settings --------------------------------------------------------------------------------


def test_the_teachers_settings_are_stage_1s_every_one_and_the_tunnels_host(root: Path) -> None:
    sent = gate.request_settings("teacher", settings_of(root), root)
    stage1 = addendum.load_stage1(root).teacher
    assert isinstance(sent, OllamaSettings)
    assert sent.host == gate.TEACHER_HOST == "http://127.0.0.1:11435"
    assert sent.model == stage1.model == "nc-qwen3.5-27b-teacher"
    for name in type(stage1.settings).model_fields:
        assert getattr(sent, name) == getattr(stage1.settings, name), name


def test_the_teachers_settings_are_the_base_arms_in_the_real_repository() -> None:
    root = lock_tree.ROOT
    settings = eval_settings.load_eval_settings(root / lock.SETTINGS)
    teacher = gate.request_settings("teacher", settings, root)
    base = gate.request_settings("base", settings)
    assert isinstance(teacher, OllamaSettings) and isinstance(base, OllamaSettings)
    for name in ("num_ctx", "num_predict", "seed", "top_k", "top_p", "presence_penalty", "think"):
        assert getattr(teacher, name) == getattr(base, name), name
    assert teacher.model != base.model


def test_arm_5s_settings_are_locals_every_one_with_its_own_model(root: Path) -> None:
    settings = settings_of(root)
    fine = gate.request_settings("fine", settings)
    base = gate.request_settings("base", settings)
    assert isinstance(fine, OllamaSettings) and isinstance(base, OllamaSettings)
    assert fine.model == gate.FINE_MODEL == "nc-qwen3.5-4b-fine"
    assert fine.model_copy(update={"model": base.model}) == base  # nothing else differs


def test_the_teacher_asked_for_without_a_checkout_is_refused(root: Path) -> None:
    with pytest.raises(gate.GateClosed, match="a checkout is needed"):
        gate.request_settings("teacher", settings_of(root))


def test_the_phase_3_arms_settings_are_what_they_were(root: Path) -> None:
    settings = settings_of(root)
    base = gate.request_settings("base", settings)
    assert isinstance(base, OllamaSettings)
    assert base.model == "nc-qwen3.5-4b-base" and base.host == settings.local.host
    haiku = gate.request_settings("haiku", settings, root)  # a root is ignored
    assert haiku == gate.request_settings("haiku", settings)
    with pytest.raises(gate.GateClosed, match="no arm 'gpt'"):
        gate.request_settings("gpt", settings)


# --- the gate opens ----------------------------------------------------------------------------------


def test_the_teacher_opens_through_the_tunnel_and_returns_the_locks_hash(root: Path) -> None:
    reader = Reader()
    sha = gate.check_official("teacher", root=root, reader=reader)
    assert sha == lock.load(root / lock.LOCK)[1]
    assert reader.asked == [("http://127.0.0.1:11435", "nc-qwen3.5-27b-teacher")]


def test_arm_5_opens_at_the_laptop_with_the_locks_version_and_stage_3s_digest(root: Path) -> None:
    reader = Reader(digest=part2_tree.FINE_DIGEST)
    sha = gate.check_official("fine", root=root, reader=reader)
    assert sha == lock.load(root / lock.LOCK)[1]
    host = settings_of(root).local.host
    assert reader.asked == [(host, "nc-qwen3.5-4b-fine")]


def test_the_phase_3_arms_never_read_the_arm_5_locks(tmp_path: Path) -> None:
    root = part2_tree.tree(tmp_path, stages=0)
    for arm in ("haiku", "sonnet", "opus"):
        gate.check_official(arm, root=root, reader=Reader())
    gate.check_official("base", root=root, reader=Reader(digest=BASE_DIGEST))


# --- the stage locks (check 1) ---------------------------------------------------------------------------


def test_the_teacher_needs_stages_1_and_2_and_arm_5_needs_all_three(tmp_path: Path) -> None:
    root = part2_tree.tree(tmp_path, stages=1)
    message = closed(root, "teacher", Reader())
    assert "stage 2's arm-5 lock does not exist (needed by teacher)" in message
    assert "stage 1" not in message.replace("stage 1's", "")  # stage 1 is fine
    part2_tree.add_stage(root, 2)
    gate.check_official("teacher", root=root, reader=Reader())
    message = closed(root, "fine", Reader(digest=part2_tree.FINE_DIGEST))
    assert "stage 3's arm-5 lock does not exist (needed by fine)" in message
    part2_tree.add_stage(root, 3)
    gate.check_official("fine", root=root, reader=Reader(digest=part2_tree.FINE_DIGEST))


def test_a_stage_lock_that_is_not_committed_is_refused(root: Path) -> None:
    # Stage 3's dependency changes and is committed: the lock no longer matches. A second lock is written, and
    # until it is committed the gate names it.
    put(root, "benchmark/arm5/pip-freeze-train.txt", "a changed freeze\n")
    commit_all(root, "a changed stage-3 dependency")
    message = closed(root, "fine", Reader(digest=part2_tree.FINE_DIGEST))
    assert "lock-arm5-3.json: benchmark/arm5/pip-freeze-train.txt differs from its lock" in message
    lock_arm5.write(root, 3)  # the second lock, written and **not** committed
    message = closed(root, "fine", Reader(digest=part2_tree.FINE_DIGEST))
    assert "benchmark/lock-arm5-3-2.json is not committed in HEAD" in message
    commit_all(root, "the second stage-3 lock")
    gate.check_official("fine", root=root, reader=Reader(digest=part2_tree.FINE_DIGEST))
    gate.check_official("teacher", root=root, reader=Reader())  # stages 1-2 never cared


def test_a_changed_dependency_of_stage_1_closes_both_part_2_arms(root: Path) -> None:
    put(root, "benchmark/arm5/pod.sh", "changed\n")
    commit_all(root, "a changed pod.sh")
    for arm, digest in (("teacher", part2_tree.TEACHER_DIGEST), ("fine", part2_tree.FINE_DIGEST)):
        message = closed(root, arm, Reader(digest=digest))
        assert "lock-arm5-1.json: benchmark/arm5/pod.sh differs from its lock" in message


def test_every_failure_is_named_at_once(root: Path) -> None:
    put(root, "benchmark/arm5/pod.sh", "changed\n")  # not even committed
    message = closed(root, "teacher", Reader(version="0.0.1", digest="0" * 64))
    for words in (
        "pod.sh differs from its lock",
        "a tracked file differs from HEAD: benchmark/arm5/pod.sh",
        "Ollama's version differs from the teacher's addendum: 0.0.1",
        "the digest of nc-qwen3.5-27b-teacher differs from the teacher's addendum",
    ):
        assert words in message
    assert all(line.startswith("official refused: ") for line in message.splitlines())


# --- check 3 ---------------------------------------------------------------------------------------


def test_a_teacher_whose_stage_1_differs_from_the_base_arm_is_refused(root: Path) -> None:
    path = root / addendum.path_of(1)
    path.chmod(0o644)
    path.write_text(path.read_text(encoding="utf-8").replace("seed = 20261202", "seed = 1", 1))
    commit_all(root, "an edited stage 1")
    message = closed(root, "teacher", Reader())
    assert "stage 1's seed against the base arm's differs: 1, expected 20261202" in message


# --- check 5 ---------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("arm", "good_digest", "source", "model"),
    [
        ("teacher", part2_tree.TEACHER_DIGEST, "the teacher's addendum", "nc-qwen3.5-27b-teacher"),
        ("fine", part2_tree.FINE_DIGEST, "arm 5's addendum", "nc-qwen3.5-4b-fine"),
    ],
)
def test_the_identity_read_live_must_match_the_stages(
    root: Path, arm: str, good_digest: str, source: str, model: str
) -> None:
    assert f"Ollama's version differs from {source}: 0.0.1" in closed(
        root, arm, Reader(version="0.0.1", digest=good_digest)
    )
    message = closed(root, arm, Reader(digest=BASE_DIGEST))
    assert f"the digest of {model} differs from {source}: {BASE_DIGEST}" in message
    assert "version" not in message


def test_an_ollama_that_cannot_be_read_closes_the_part_2_gate(root: Path) -> None:
    def unreachable(_host: str, _model: str) -> backends.OllamaIdentity:
        raise backends.RunStopped("Ollama is not answering")

    for arm in ("teacher", "fine"):
        assert "Ollama could not be checked" in closed(root, arm, unreachable)


def test_stage_2_missing_the_teacher_gate_says_so_and_does_not_crash(tmp_path: Path) -> None:
    root = part2_tree.tree(tmp_path, stages=1)
    message = closed(root, "teacher", Reader())
    assert "Ollama could not be checked: cannot read the addendum" in message
    assert "addendum-2.toml" in message


# --- the base arm is what it was ---------------------------------------------------------------------


def test_the_base_arms_messages_and_return_value_are_unchanged(root: Path) -> None:
    assert (
        gate.check_official("base", root=root, reader=Reader(digest=BASE_DIGEST))
        == (lock.load(root / lock.LOCK)[1])
    )
    assert closed(root, "base", Reader(version="0.0.1", digest=BASE_DIGEST)).splitlines() == [
        f"official refused: Ollama's version differs from eval-v1: 0.0.1, the lock has {VERSION}"
    ]
    assert closed(root, "base", Reader(digest="0" * 64)).splitlines() == [
        "official refused: the digest of nc-qwen3.5-4b-base differs from eval-v1: "
        f"{'0' * 64}, the lock has {BASE_DIGEST}"
    ]


# --- the addendum lock's hash ---------------------------------------------------------------------------


def test_the_addendum_lock_hash_is_the_highest_lock_of_the_stage_the_arm_needs(root: Path) -> None:
    two = hashlib.sha256((root / "benchmark/lock-arm5-2.json").read_bytes()).hexdigest()
    three = hashlib.sha256((root / "benchmark/lock-arm5-3.json").read_bytes()).hexdigest()
    assert gate.addendum_lock_sha256("teacher", root) == two
    assert gate.addendum_lock_sha256("fine", root) == three
    for arm in ("haiku", "sonnet", "opus", "base"):
        assert gate.addendum_lock_sha256(arm, root) is None
    # a second stage-2 lock is the highest of its stage, and is the one hashed
    (root / "benchmark/lock-arm5-2-2.json").write_bytes(b"{}\n")
    assert gate.addendum_lock_sha256("teacher", root) == hashlib.sha256(b"{}\n").hexdigest()
    assert gate.addendum_lock_sha256("fine", root) == three


def test_a_missing_stage_lock_is_refused_not_none(tmp_path: Path) -> None:
    root = part2_tree.tree(tmp_path, stages=1)
    with pytest.raises(gate.GateClosed, match="stage 2's arm-5 lock does not exist"):
        gate.addendum_lock_sha256("teacher", root)


# --- from C2 until C3 -------------------------------------------------------------------------------------


def test_a_changed_assembly_closes_the_official_send_until_the_next_scoring_lock(
    root: Path,
) -> None:
    gate.check_scoring_lock(root)  # as written
    put(root, part2_tree.ASSEMBLE, "x = 'the new assembly: Phase 4 Part 2'\n")
    commit_all(root, "C2: the new assembly")
    with pytest.raises(gate.GateClosed, match="the scoring assembly differs from its lock"):
        gate.check_scoring_lock(root)
    path, _ = lock_scoring.write(root)
    assert path.as_posix() == "benchmark/lock-scoring-2.json"
    with pytest.raises(gate.GateClosed, match="is not committed in HEAD"):
        gate.check_scoring_lock(root)
    commit_all(root, "C3: lock-scoring-2.json")
    gate.check_scoring_lock(root)
