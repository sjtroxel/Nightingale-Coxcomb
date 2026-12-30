"""The lock (Phase 2.5 IMPLEMENTATION doc §9): hashing, the writer and ``lock-check``, on a synthetic tree."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from nightingale_coxcomb.run import cli, lock, store
from tests import lock_tree
from tests.lock_tree import ONE_OF_EACH, PARSER, PROMPT_FILE, put
from tests.make_targets import commands


def runner(root: Path) -> tuple[cli.Runner, list[str]]:
    said: list[str] = []

    def never(prompt: str) -> str:
        raise AssertionError(f"the lock commands ask for nothing: {prompt}")

    return cli.Runner(root=root, say=said.append, getpass=never, ask=never), said


def files_of(root: Path) -> list[str]:
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if ".git" not in p.parts)


def instrument_hash(root: Path) -> str:
    return lock.hash_set(root, lock.set_members(root, "instrument")).sha256


# --- hashing ---------------------------------------------------------------------------------------


def test_the_set_hash_is_path_nul_bytes_nul_in_sorted_order(tmp_path: Path) -> None:
    put(tmp_path, "b", "two")
    put(tmp_path, "a", "one")
    assert (
        lock.hash_set(tmp_path, ["b", "a"]).sha256
        == hashlib.sha256(b"a\0one\0b\0two\0").hexdigest()
    )


def test_the_set_hash_changes_on_a_rename_an_added_file_and_one_byte(tmp_path: Path) -> None:
    root = lock_tree.build(tmp_path, commit=False)
    seen = {instrument_hash(root)}
    (root / PARSER).rename(root / f"{lock.INSTRUMENT_DIR}/parser2.py")
    seen.add(instrument_hash(root))
    put(root, f"{lock.INSTRUMENT_DIR}/new.py", "")
    seen.add(instrument_hash(root))
    put(root, f"{lock.INSTRUMENT_DIR}/parser2.py", "x = 2\n")
    seen.add(instrument_hash(root))
    assert len(seen) == 4


def test_bytecode_is_never_listed_and_an_untracked_module_is(tmp_path: Path) -> None:
    root = lock_tree.build(tmp_path)
    before = lock.set_members(root, "instrument")
    put(root, f"{lock.INSTRUMENT_DIR}/__pycache__/parser.cpython-312.pyc", "x")
    put(root, f"{lock.INSTRUMENT_DIR}/__pycache__/odd.py", "x")
    put(root, f"{lock.INSTRUMENT_DIR}/stray.pyc", "x")
    put(root, f"{lock.PROMPT_DIR}/__pycache__/x.pyc", "x")
    assert lock.set_members(root, "instrument") == before
    assert len(lock.set_members(root, "prompt")) == 4
    put(root, f"{lock.INSTRUMENT_DIR}/deeper/untracked.py", "x")
    assert f"{lock.INSTRUMENT_DIR}/deeper/untracked.py" in lock.set_members(root, "instrument")


def test_the_instrument_set_is_instrument_and_score_and_fetch_in_the_real_tree() -> None:
    members = lock.set_members(lock_tree.ROOT, "instrument")
    assert set(lock.INSTRUMENT_EXTRA) <= set(members)
    assert all(m.startswith(lock.INSTRUMENT_DIR) or m in lock.INSTRUMENT_EXTRA for m in members)
    assert len(lock.set_members(lock_tree.ROOT, "prompt")) == 4


# --- lock and lock --write -------------------------------------------------------------------------


def test_lock_prints_everything_and_writes_nothing(tmp_path: Path) -> None:
    root = lock_tree.build(tmp_path)
    rig, said = runner(root)
    before = files_of(root)
    assert rig.lock(write=False) == cli.EXIT_OK
    assert files_of(root) == before
    text = "\n".join(said)
    computed = lock.compute(root)
    for name, sha256 in computed.files.items():
        assert f"{sha256}  {name}" in text
    assert computed.written_from_commit in text and computed.sets.instrument.sha256 in text
    assert "claude-opus-5-5" in text and "nothing written" in text


def test_lock_write_makes_the_documented_form_byte_for_byte_and_it_round_trips(
    tmp_path: Path,
) -> None:
    root = lock_tree.build(tmp_path)
    rig, _ = runner(root)
    assert rig.lock(write=True) == cli.EXIT_OK
    body = (root / lock.LOCK).read_bytes()
    document = json.loads(body)
    assert body == (json.dumps(document, indent=2, sort_keys=True) + "\n").encode()
    assert set(document) == {
        "lock_version",
        "protocol",
        "written_from_commit",
        "files",
        "sets",
        "claude",
        "local",
        "record_only",
    }
    assert (document["lock_version"], document["protocol"]) == (1, "eval-v1")
    assert set(document["sets"]) == {"prompt", "instrument"}
    assert document["claude"] == {
        "haiku": "claude-haiku-5-5",
        "sonnet": "claude-sonnet-5-5",
        "opus": "claude-opus-5-5",
        "effort": "high",
        "max_tokens": 6000,
    }
    assert set(document["local"]) == {"base_model", "base_digest", "ollama_version"}
    assert lock.TEST_SET in document["files"] and lock.TEST_SET_RECORD in document["files"]
    assert (
        document["files"][lock.SPEC] == hashlib.sha256((root / lock.SPEC).read_bytes()).hexdigest()
    )
    loaded, sha256 = lock.load(root / lock.LOCK)
    assert lock.render(loaded) == body and sha256 == hashlib.sha256(body).hexdigest()
    assert lock.differences(root, loaded) == []


def test_lock_write_never_overwrites_and_reads_nothing_more(tmp_path: Path) -> None:
    put(
        tmp_path, lock.LOCK.as_posix(), "old"
    )  # no repository and no frozen file: nothing else to read
    with pytest.raises(lock.LockError, match="never overwritten"):
        lock.write(tmp_path)
    assert (tmp_path / lock.LOCK).read_text(encoding="utf-8") == "old"


@pytest.mark.parametrize("name", ONE_OF_EACH)
def test_lock_write_refuses_a_modified_frozen_file_and_names_it(tmp_path: Path, name: str) -> None:
    root = lock_tree.build(tmp_path)
    with (root / name).open("a", encoding="utf-8") as handle:
        handle.write("\n")
    with pytest.raises(lock.LockError) as caught:
        lock.write(root)
    assert f"M {name}" in str(caught.value)
    assert not (root / lock.LOCK).exists()


@pytest.mark.parametrize(
    "name", [f"{lock.INSTRUMENT_DIR}/extra.py", f"{lock.INSTRUMENT_DIR}/ignored_extra.py"]
)
def test_lock_write_refuses_an_untracked_or_ignored_module(tmp_path: Path, name: str) -> None:
    root = lock_tree.build(tmp_path)
    put(root, name, "x")
    with pytest.raises(lock.LockError, match=Path(name).name):
        lock.write(root)
    assert not (root / lock.LOCK).exists()


def test_lock_write_is_not_refused_by_bytecode(tmp_path: Path) -> None:
    root = lock_tree.build(tmp_path)
    put(root, f"{lock.INSTRUMENT_DIR}/__pycache__/parser.cpython-312.pyc", "x")
    lock.write(root)


def test_lock_write_refuses_a_removed_frozen_module(tmp_path: Path) -> None:
    root = lock_tree.build(tmp_path)
    (root / PARSER).unlink()
    with pytest.raises(lock.LockError, match=r"D .*parser\.py"):
        lock.write(root)


def test_lock_write_refuses_when_models_check_is_missing(tmp_path: Path) -> None:
    root = lock_tree.build(tmp_path)
    (root / "docs/phases/evidence/phase-2.5/models-check.json").unlink()
    with pytest.raises(lock.LockError, match=r"\[inputs\] names is missing: .*models-check"):
        lock.write(root)
    assert not (root / lock.LOCK).exists()


def test_the_written_lock_is_write_once(tmp_path: Path) -> None:
    root = lock_tree.build(tmp_path)
    lock.write(root)
    with pytest.raises(store.AlreadyWritten):
        store.write_once(root / lock.LOCK, b"x")


# --- lock-check ------------------------------------------------------------------------------------


def test_lock_check_passes_with_no_lock_and_says_so(tmp_path: Path) -> None:
    rig, said = runner(tmp_path)
    assert rig.lock_check() == cli.EXIT_OK
    assert said == ["lock-check: no lock yet; nothing to check"]


def test_lock_check_passes_when_everything_matches_and_needs_no_git(tmp_path: Path) -> None:
    root = lock_tree.build(tmp_path / "a")
    lock.write(root)
    (root / ".git").rename(root / "no-git")
    rig, said = runner(root)
    assert rig.lock_check() == cli.EXIT_OK
    assert "frozen files match" in said[-1]


def test_lock_check_names_every_change_of_every_kind(tmp_path: Path) -> None:
    root = lock_tree.locked(tmp_path)
    for name in ONE_OF_EACH:
        with (root / name).open("a", encoding="utf-8") as handle:
            handle.write("\n")
    put(root, f"{lock.INSTRUMENT_DIR}/added.py", "x")
    (root / f"{lock.PROMPT_DIR}/consent.txt").unlink()
    rig, said = runner(root)
    assert rig.lock_check() == cli.EXIT_FAILED
    text = "\n".join(said)
    for name in ONE_OF_EACH:
        assert f"since eval-v1: {name}" in text or f"differs from eval-v1: {name}" in text, name
    assert f"instrument: added since eval-v1: {lock.INSTRUMENT_DIR}/added.py" in text
    assert f"prompt: removed since eval-v1: {lock.PROMPT_DIR}/consent.txt" in text
    assert f"prompt differs from eval-v1: {PROMPT_FILE}" in text
    assert f"{len(ONE_OF_EACH) + 2} differences" in text


@pytest.mark.parametrize(
    ("change", "words"),
    [
        (lambda d: d["files"].pop(lock.SPEC), "spec is not in the lock"),
        (lambda d: d["files"].update({"extra.txt": "0" * 64}), "not frozen: extra.txt"),
        (lambda d: d["sets"]["prompt"].update(sha256="0" * 64), "the set's hash differs"),
    ],
    ids=["entry-dropped", "entry-added", "set-hash"],
)
def test_lock_check_fails_on_an_edited_lock(tmp_path: Path, change: object, words: str) -> None:
    root = lock_tree.build(tmp_path)
    lock.write(root)
    document = json.loads((root / lock.LOCK).read_text(encoding="utf-8"))
    change(document)  # type: ignore[operator]
    (root / lock.LOCK).chmod(0o644)
    put(root, lock.LOCK.as_posix(), json.dumps(document))
    loaded, _ = lock.load(root / lock.LOCK)
    assert any(words in line for line in lock.differences(root, loaded))


@pytest.mark.parametrize(
    "body",
    [
        "not json",
        "[]",
        "{}",
        '{"lock_version": 2}',
        '{"lock_version": true}',
        '{"lock_version": 1}',
    ],
)
def test_a_bad_lock_is_refused_not_read(tmp_path: Path, body: str) -> None:
    put(tmp_path, lock.LOCK.as_posix(), body)
    with pytest.raises(lock.LockError):
        lock.load(tmp_path / lock.LOCK)


def test_the_command_line_runs_lock_and_lock_check(tmp_path: Path) -> None:
    root = lock_tree.build(tmp_path)
    rig, _ = runner(root)
    assert cli.main(["lock"], runner=rig) == cli.EXIT_OK
    assert cli.main(["lock-check"], runner=rig) == cli.EXIT_OK
    assert cli.main(["lock", "--write"], runner=rig) == cli.EXIT_OK
    assert cli.main(["lock", "--write"], runner=rig) == cli.EXIT_FAILED


def test_make_check_runs_lock_check() -> None:
    makefile = (lock_tree.ROOT / "Makefile").read_text(encoding="utf-8")
    assert any(line.endswith("nightingale_coxcomb.run lock-check") for line in commands("check"))
    assert "lock-check: ##" in makefile and "$(PY).run lock-check" in makefile


# *Added 2026-12-13 (Opus's review of step 4).*
def test_a_compiled_module_in_instrument_is_listed(tmp_path: Path) -> None:
    root = lock_tree.build(tmp_path)
    so = f"{lock.INSTRUMENT_DIR}/parser.cpython-312-x86_64-linux-gnu.so"
    put(root, so, "x")  # Python would import it before parser.py
    assert so in lock.set_members(root, "instrument")


def test_lock_write_refuses_a_modified_uv_lock(tmp_path: Path) -> None:
    root = lock_tree.build(tmp_path)
    put(root, lock.UV_LOCK, "version = 2\n")  # the lock records its hash with the commit
    with pytest.raises(lock.LockError, match=r"uv\.lock"):
        lock.write(root)
    assert not (root / lock.LOCK).exists()
