"""The pinned fetch, with a fake in place of the network and temporary directories in place of raw/.

No test here downloads anything or reads the real inputs; the real manifest is only parsed.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import urllib.error
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from nightingale_coxcomb import fetch

ROOT = Path(__file__).resolve().parents[1]
COMMIT = "1" * 40
REVISION = "2" * 40
NLTK_COMMIT = "3" * 40
QWEN_REVISION = "4" * 40
PINS = {
    "nih_github_commit": COMMIT,
    "hf_revision": REVISION,
    "nltk_data_commit": NLTK_COMMIT,
    "qwen_revision": QWEN_REVISION,
}
GH = f"https://raw.githubusercontent.com/ncbi-nlp/TrialGPT/{COMMIT}/"
HF = f"https://huggingface.co/datasets/ncbi/TrialGPT-Criterion-Annotations/resolve/{REVISION}/"
FTP = "https://ftp.ncbi.nlm.nih.gov/pub/lu/TrialGPT/"
QWEN = f"https://huggingface.co/Qwen/Qwen3.5-4B/resolve/{QWEN_REVISION}/"

# Content that must never appear in any output (the test set rule: hash, never print).
MARKER = b"PATIENT-TEXT-MUST-NOT-BE-PRINTED"
QUERIES = MARKER + b" queries\n" * 50
LABELS = MARKER + b" labels\x00\x01\x02" * 40


def blob_of(body: bytes) -> str:
    return hashlib.sha1(f"blob {len(body)}\0".encode() + body, usedforsecurity=False).hexdigest()


def sha_of(body: bytes) -> str:
    return hashlib.sha256(body).hexdigest()


def gh_entry(path: str, body: bytes, **override: Any) -> dict[str, Any]:
    entry: dict[str, Any] = {
        "id": path.replace("/", "-"),
        "source": "nih-github",
        "url": GH + path,
        "dest": f"nih-github/{path}",
        "bytes": len(body),
        "git_blob": blob_of(body),
        "sha256": sha_of(body),
    }
    entry.update(override)
    return {k: v for k, v in entry.items() if v is not None}


def hf_entry(path: str, body: bytes, **override: Any) -> dict[str, Any]:
    entry: dict[str, Any] = {
        "id": "hf-" + path.replace("/", "-"),
        "source": "hf-labels",
        "url": HF + path,
        "dest": f"hf-labels/{path}",
        "bytes": len(body),
        "sha256": sha_of(body),
    }
    entry.update(override)
    return {k: v for k, v in entry.items() if v is not None}


def ftp_entry(path: str, body: bytes, **override: Any) -> dict[str, Any]:
    """A source with no pin (added 2026-12-09, Phase 2): it records ``last_modified`` instead."""
    entry: dict[str, Any] = {
        "id": "ftp-" + path.replace("/", "-"),
        "source": "nih-ftp",
        "url": FTP + path,
        "dest": f"nih-ftp/{path}",
        "bytes": len(body),
        "sha256": sha_of(body),
        "last_modified": "2024-05-28T11:14:46Z",
    }
    entry.update(override)
    return {k: v for k, v in entry.items() if v is not None}


def qwen_entry(path: str, body: bytes, **override: Any) -> dict[str, Any]:
    """The open model's tokenizer (added 2026-12-09, Phase 2 step 6): pinned by revision, held by SHA-256."""
    entry: dict[str, Any] = {
        "id": "qwen-" + path.replace("/", "-"),
        "source": "hf-qwen",
        "url": QWEN + path,
        "dest": f"hf-qwen/{path}",
        "bytes": len(body),
        "sha256": sha_of(body),
    }
    entry.update(override)
    return {k: v for k, v in entry.items() if v is not None}


def toml_of(entries: list[dict[str, Any]], pins: dict[str, str] | None = None) -> str:
    pins = pins if pins is not None else PINS
    lines = ["[pins]", *(f"{k} = {json.dumps(v)}" for k, v in pins.items())]
    for entry in entries:
        lines += ["", "[[file]]"]
        lines += [f"{k} = {json.dumps(v)}" for k, v in entry.items()]
    return "\n".join(lines) + "\n"


class FakeNet:
    """Serves bodies by URL in small chunks, records every request, and can fail on demand."""

    def __init__(self, bodies: dict[str, bytes], fail: BaseException | None = None) -> None:
        self.bodies = bodies
        self.fail = fail
        self.calls: list[tuple[str, float]] = []
        self.chunks_served = 0

    def __call__(self, url: str, timeout: float) -> Iterator[bytes]:
        self.calls.append((url, timeout))
        body = self.bodies[url]
        for start in range(0, len(body), 64):
            if self.fail is not None and start > 0:
                raise self.fail
            self.chunks_served += 1
            yield body[start : start + 64]


@pytest.fixture
def setup(tmp_path: Path) -> tuple[Path, Path]:
    """(manifest path, raw directory)."""
    return tmp_path / "manifest.toml", tmp_path / "raw"


def write_manifest(path: Path, entries: list[dict[str, Any]]) -> None:
    path.write_text(toml_of(entries), encoding="utf-8")


def leftovers(raw: Path) -> list[str]:
    return (
        sorted(str(p.relative_to(raw)) for p in raw.rglob("*") if p.is_file())
        if raw.exists()
        else []
    )


def assert_never_printed(capsys: pytest.CaptureFixture[str]) -> tuple[str, str]:
    captured = capsys.readouterr()
    assert MARKER.decode() not in captured.out + captured.err
    return captured.out, captured.err


# --- the real manifest ------------------------------------------------------------


def test_the_real_manifest_passes(capsys: pytest.CaptureFixture[str]) -> None:
    entries = fetch.load_manifest(ROOT / fetch.MANIFEST)
    assert len(entries) == 14
    assert {e.source for e in entries} == {
        "nih-github",
        "hf-labels",
        "nltk-data",
        "nih-ftp",
        "hf-qwen",
    }
    assert all(e.git_blob for e in entries if e.source in fetch.BLOB_REQUIRED)
    assert fetch.run_check(ROOT / fetch.MANIFEST) == fetch.EXIT_OK
    out = capsys.readouterr().out
    assert "14 files, all pinned" in out
    assert "(1 on request)" in out


def test_the_real_manifest_holds_the_label_files_sha256_from_07() -> None:
    """The answer key is the file docs/planning/07 was measured on, not merely a file that matches itself."""
    entries = {e.id: e for e in fetch.load_manifest(ROOT / fetch.MANIFEST)}
    assert entries["hf-criterion-labels"].sha256 == (
        "14c547184fac9b013cd17441fd028845b40150c76b022e58334f5494077e5234"
    )


# --- the pin ----------------------------------------------------------------------


@pytest.mark.parametrize(
    "url",
    [
        "https://raw.githubusercontent.com/ncbi-nlp/TrialGPT/main/dataset/sigir/queries.jsonl",
        "https://raw.githubusercontent.com/ncbi-nlp/TrialGPT/master/dataset/sigir/queries.jsonl",
        "https://raw.githubusercontent.com/ncbi-nlp/TrialGPT/refs/heads/main/dataset/sigir/queries.jsonl",
        f"https://raw.githubusercontent.com/ncbi-nlp/TrialGPT/{'3' * 40}/dataset/sigir/queries.jsonl",
        f"http://raw.githubusercontent.com/ncbi-nlp/TrialGPT/{COMMIT}/dataset/sigir/queries.jsonl",
        f"https://raw.githubusercontent.com/someone-else/TrialGPT/{COMMIT}/dataset/sigir/queries.jsonl",
    ],
    ids=["main", "master", "refs-heads", "another-commit", "http", "another-owner"],
)
def test_a_url_that_does_not_name_the_pin_fails(url: str) -> None:
    entry = gh_entry("dataset/sigir/queries.jsonl", QUERIES, url=url)
    with pytest.raises(fetch.ManifestError, match=r"pinned|branch"):
        fetch.parse_manifest(toml_of([entry]))


def test_a_url_with_a_branch_after_the_pin_fails() -> None:
    entry = gh_entry("main/queries.jsonl", QUERIES)
    with pytest.raises(fetch.ManifestError, match="branch"):
        fetch.parse_manifest(toml_of([entry]))


@pytest.mark.parametrize("pin", ["main", "1b3242c", "G" * 40, ""])
def test_a_pin_that_is_not_a_full_commit_id_fails(pin: str) -> None:
    pins = {**PINS, "nih_github_commit": pin}
    with pytest.raises(fetch.ManifestError, match="nih_github_commit"):
        fetch.parse_manifest(toml_of([gh_entry("a.txt", b"x")], pins=pins))


def test_a_hugging_face_url_must_name_its_revision() -> None:
    entry = hf_entry(
        "data/x.parquet",
        LABELS,
        url="https://huggingface.co/datasets/ncbi/TrialGPT-Criterion-Annotations/resolve/main/data/x.parquet",
    )
    with pytest.raises(fetch.ManifestError, match="hf_revision"):
        fetch.parse_manifest(toml_of([entry]))


def test_manifest_check_mode_fails_a_bad_manifest(
    setup: tuple[Path, Path], capsys: pytest.CaptureFixture[str]
) -> None:
    manifest, _ = setup
    entry = gh_entry("a.txt", b"x", url=GH.replace(COMMIT, "main") + "a.txt")
    write_manifest(manifest, [entry])
    assert fetch.main(["check", "--manifest", str(manifest)]) == fetch.EXIT_MISMATCH
    assert "manifest-check FAILED" in capsys.readouterr().err


# --- the manifest's shape ---------------------------------------------------------


@pytest.mark.parametrize(
    ("override", "message"),
    [
        ({"sha256": None}, "missing `sha256`"),
        ({"url": None}, "missing `url`"),
        ({"extra": "x"}, "unknown field"),
        ({"source": "elsewhere"}, "unknown source"),
        ({"sha256": "ab" * 31}, "sha256"),
        ({"sha256": "AB" * 32}, "sha256"),
        ({"git_blob": None}, "git_blob` is required"),
        ({"git_blob": "ab" * 19}, "git_blob"),
        ({"bytes": 0}, "bytes"),
        ({"bytes": "12"}, "bytes"),
        ({"bytes": True}, "bytes"),
        ({"dest": "nih-github/other.txt"}, "dest"),
        ({"dest": "../outside/a.txt"}, "dest"),
        ({"dest": "/etc/a.txt"}, "dest"),
        ({"id": ""}, "id"),
    ],
)
def test_a_malformed_entry_fails(override: dict[str, Any], message: str) -> None:
    with pytest.raises(fetch.ManifestError, match=message):
        fetch.parse_manifest(toml_of([gh_entry("a.txt", b"x", **override)]))


def test_a_query_in_the_url_fails() -> None:
    entry = gh_entry("a.txt", b"x")
    entry["url"] += "?token=1"
    with pytest.raises(fetch.ManifestError, match=r"query|dest"):
        fetch.parse_manifest(toml_of([entry]))


def test_an_nltk_data_url_must_name_its_commit_and_carry_a_blob() -> None:
    """Added 2026-12-07 with Punkt's data (Phase 1): the third source is pinned like NIH's."""
    body = b"punkt"
    path = "packages/tokenizers/punkt_tab.zip"
    good = {
        "id": "punkt",
        "source": "nltk-data",
        "url": f"https://raw.githubusercontent.com/nltk/nltk_data/{NLTK_COMMIT}/{path}",
        "dest": f"nltk-data/{path}",
        "bytes": len(body),
        "git_blob": blob_of(body),
        "sha256": sha_of(body),
    }
    (entry,) = fetch.parse_manifest(toml_of([good]))
    assert entry.source == "nltk-data"
    branch = {**good, "url": f"https://raw.githubusercontent.com/nltk/nltk_data/gh-pages/{path}"}
    with pytest.raises(fetch.ManifestError, match="nltk_data_commit"):
        fetch.parse_manifest(toml_of([branch]))
    no_blob = {k: v for k, v in good.items() if k != "git_blob"}
    with pytest.raises(fetch.ManifestError, match="git_blob` is required"):
        fetch.parse_manifest(toml_of([no_blob]))
    with pytest.raises(fetch.ManifestError, match="nltk_data_commit"):
        fetch.parse_manifest(toml_of([good], pins={**PINS, "nltk_data_commit": "gh-pages"}))


def test_the_real_manifest_pins_the_qwen_tokenizer_by_revision_and_sha256() -> None:
    """The tokenizer is the file step 4 checked against the tree's LFS SHA-256 (IMPLEMENTATION doc §10.2)."""
    entries = {e.id: e for e in fetch.load_manifest(ROOT / fetch.MANIFEST)}
    entry = entries["qwen-tokenizer"]
    assert entry.source == "hf-qwen"
    assert entry.sha256 == "5f9e4d4901a92b997e463c1f46055088b6cca5ca61a6522d1b9f64c4bb81cb42"
    assert entry.bytes == 12807982
    assert entry.git_blob is None
    assert not entry.on_request  # 12.8 MB, fetched with the rest
    assert "851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a" in entry.url


def test_a_qwen_tokenizer_url_must_name_its_revision() -> None:
    (entry,) = fetch.parse_manifest(toml_of([qwen_entry("tokenizer.json", b"tok")]))
    assert entry.source == "hf-qwen"
    branch = qwen_entry(
        "tokenizer.json",
        b"tok",
        url="https://huggingface.co/Qwen/Qwen3.5-4B/resolve/main/tokenizer.json",
    )
    with pytest.raises(fetch.ManifestError, match="qwen_revision"):
        fetch.parse_manifest(toml_of([branch]))
    other_model = qwen_entry(
        "tokenizer.json",
        b"tok",
        url=f"https://huggingface.co/Qwen/Qwen3.5-9B/resolve/{QWEN_REVISION}/tokenizer.json",
    )
    with pytest.raises(fetch.ManifestError, match="qwen_revision"):
        fetch.parse_manifest(toml_of([other_model]))
    with pytest.raises(fetch.ManifestError, match="qwen_revision"):
        fetch.parse_manifest(
            toml_of([qwen_entry("tokenizer.json", b"tok")], pins={**PINS, "qwen_revision": "main"})
        )
    no_pin = {k: v for k, v in PINS.items() if k != "qwen_revision"}
    with pytest.raises(fetch.ManifestError, match="qwen_revision"):
        fetch.parse_manifest(toml_of([qwen_entry("tokenizer.json", b"tok")], pins=no_pin))


def test_hugging_face_files_may_omit_the_git_blob() -> None:
    (entry,) = fetch.parse_manifest(toml_of([hf_entry("data/x.parquet", LABELS)]))
    assert entry.git_blob is None


@pytest.mark.parametrize("field", ["id", "dest"])
def test_duplicates_fail(field: str) -> None:
    first = gh_entry("a.txt", b"x")
    second = gh_entry("b.txt", b"y")
    second[field] = first[field]
    if field == "dest":
        second["url"] = first["url"]
    with pytest.raises(fetch.ManifestError, match=f"duplicate `{field}`"):
        fetch.parse_manifest(toml_of([first, second]))


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("this is = = not toml", "not valid TOML"),
        ('[[file]]\nid = "a"\n', r"\[pins\]"),
        (toml_of([]), "no"),
    ],
    ids=["not-toml", "no-pins", "no-files"],
)
def test_a_manifest_without_its_tables_fails(text: str, message: str) -> None:
    with pytest.raises(fetch.ManifestError, match=message):
        fetch.parse_manifest(text)


# --- hashing ----------------------------------------------------------------------


def test_the_git_blob_id_is_gits_own(tmp_path: Path) -> None:
    file = tmp_path / "sample.bin"
    file.write_bytes(LABELS)
    expected = subprocess.run(
        ["git", "hash-object", str(file)], check=True, capture_output=True, text=True
    ).stdout.strip()
    assert fetch.digests(file).git_blob == expected


def test_digests_read_in_chunks_match_one_read(tmp_path: Path) -> None:
    body = bytes(range(256)) * (fetch.CHUNK_BYTES // 256 * 2 + 3)  # crosses chunk boundaries
    file = tmp_path / "big.bin"
    file.write_bytes(body)
    found = fetch.digests(file)
    assert (found.bytes, found.git_blob, found.sha256) == (len(body), blob_of(body), sha_of(body))


# --- downloading ------------------------------------------------------------------


def test_a_good_download_lands(
    setup: tuple[Path, Path], capsys: pytest.CaptureFixture[str]
) -> None:
    manifest, raw = setup
    entries = [gh_entry("dataset/q.jsonl", QUERIES), hf_entry("data/l.parquet", LABELS)]
    write_manifest(manifest, entries)
    net = FakeNet({GH + "dataset/q.jsonl": QUERIES, HF + "data/l.parquet": LABELS})
    assert fetch.run_fetch(manifest, raw, net) == fetch.EXIT_OK
    assert (raw / "nih-github/dataset/q.jsonl").read_bytes() == QUERIES
    assert (raw / "hf-labels/data/l.parquet").read_bytes() == LABELS
    assert leftovers(raw) == ["hf-labels/data/l.parquet", "nih-github/dataset/q.jsonl"]
    assert [timeout for _, timeout in net.calls] == [120.0, 120.0]
    out, _ = assert_never_printed(capsys)
    assert "2 files, all checksums match (2 downloaded, 0 already present)" in out


@pytest.mark.parametrize(
    ("served", "override", "check"),
    [
        (QUERIES[:-1], {}, "size"),
        (QUERIES[:-1] + b"?", {}, "git blob id"),
        (QUERIES, {"sha256": "0" * 64}, "SHA-256"),
    ],
    ids=["wrong-size", "wrong-blob", "wrong-sha256"],
)
def test_a_failed_check_leaves_nothing_and_names_the_file(
    setup: tuple[Path, Path],
    capsys: pytest.CaptureFixture[str],
    served: bytes,
    override: dict[str, Any],
    check: str,
) -> None:
    manifest, raw = setup
    write_manifest(manifest, [gh_entry("dataset/q.jsonl", QUERIES, **override)])
    net = FakeNet({GH + "dataset/q.jsonl": served})
    assert fetch.run_fetch(manifest, raw, net) == fetch.EXIT_MISMATCH
    assert leftovers(raw) == []
    _, err = assert_never_printed(capsys)
    assert "nih-github/dataset/q.jsonl" in err
    assert check in err


def test_the_sha256_alone_guards_a_file_without_a_blob_id(
    setup: tuple[Path, Path], capsys: pytest.CaptureFixture[str]
) -> None:
    manifest, raw = setup
    write_manifest(manifest, [hf_entry("data/l.parquet", LABELS)])
    tampered = LABELS[:-1] + b"!"
    assert fetch.run_fetch(manifest, raw, FakeNet({HF + "data/l.parquet": tampered})) == 1
    assert leftovers(raw) == []
    assert "SHA-256" in assert_never_printed(capsys)[1]


def test_a_download_that_runs_long_stops_early(setup: tuple[Path, Path]) -> None:
    manifest, raw = setup
    write_manifest(manifest, [gh_entry("q.jsonl", QUERIES[:100])])
    net = FakeNet({GH + "q.jsonl": QUERIES})  # 500 bytes served for a 100-byte file
    assert fetch.run_fetch(manifest, raw, net) == fetch.EXIT_MISMATCH
    assert net.chunks_served == 2  # stopped at the chunk that crossed 100 bytes, not at the end
    assert leftovers(raw) == []


def test_the_first_failure_stops_the_fetch(setup: tuple[Path, Path]) -> None:
    manifest, raw = setup
    write_manifest(manifest, [gh_entry("a.txt", QUERIES), gh_entry("b.txt", QUERIES)])
    net = FakeNet({GH + "a.txt": QUERIES[:-1], GH + "b.txt": QUERIES})
    assert fetch.run_fetch(manifest, raw, net) == fetch.EXIT_MISMATCH
    assert [url for url, _ in net.calls] == [GH + "a.txt"]


def test_a_network_error_exits_2_and_leaves_nothing(
    setup: tuple[Path, Path], capsys: pytest.CaptureFixture[str]
) -> None:
    manifest, raw = setup
    write_manifest(manifest, [gh_entry("q.jsonl", QUERIES)])
    net = FakeNet({GH + "q.jsonl": QUERIES}, fail=urllib.error.URLError("connection reset"))
    assert fetch.run_fetch(manifest, raw, net) == fetch.EXIT_ERROR
    assert leftovers(raw) == []
    assert "COULD NOT RUN" in assert_never_printed(capsys)[1]


def test_an_interrupt_leaves_no_part_file(setup: tuple[Path, Path]) -> None:
    manifest, raw = setup
    write_manifest(manifest, [gh_entry("q.jsonl", QUERIES)])
    net = FakeNet({GH + "q.jsonl": QUERIES}, fail=KeyboardInterrupt())
    with pytest.raises(KeyboardInterrupt):
        fetch.run_fetch(manifest, raw, net)
    assert leftovers(raw) == []


def test_a_stale_part_file_is_replaced(setup: tuple[Path, Path]) -> None:
    manifest, raw = setup
    write_manifest(manifest, [gh_entry("q.jsonl", QUERIES)])
    stale = raw / "nih-github" / "q.jsonl.part"
    stale.parent.mkdir(parents=True)
    stale.write_bytes(b"half a download from last night")
    assert fetch.run_fetch(manifest, raw, FakeNet({GH + "q.jsonl": QUERIES})) == fetch.EXIT_OK
    assert leftovers(raw) == ["nih-github/q.jsonl"]


def test_a_bad_manifest_downloads_nothing(setup: tuple[Path, Path]) -> None:
    manifest, raw = setup
    write_manifest(manifest, [gh_entry("q.jsonl", QUERIES, sha256="short")])
    net = FakeNet({GH + "q.jsonl": QUERIES})
    assert fetch.run_fetch(manifest, raw, net) == fetch.EXIT_ERROR
    assert net.calls == []


# --- files already present --------------------------------------------------------


def test_a_present_good_file_is_verified_not_downloaded(
    setup: tuple[Path, Path], capsys: pytest.CaptureFixture[str]
) -> None:
    manifest, raw = setup
    write_manifest(manifest, [gh_entry("q.jsonl", QUERIES)])
    (raw / "nih-github").mkdir(parents=True)
    (raw / "nih-github" / "q.jsonl").write_bytes(QUERIES)
    net = FakeNet({})
    assert fetch.run_fetch(manifest, raw, net) == fetch.EXIT_OK
    assert net.calls == []
    assert "(0 downloaded, 1 already present)" in assert_never_printed(capsys)[0]


def test_an_altered_file_fails_by_name_and_is_not_overwritten(
    setup: tuple[Path, Path], capsys: pytest.CaptureFixture[str]
) -> None:
    manifest, raw = setup
    write_manifest(manifest, [gh_entry("q.jsonl", QUERIES)])
    altered = bytearray(QUERIES)
    altered[100] ^= 0x01  # one bit of one byte
    target = raw / "nih-github" / "q.jsonl"
    target.parent.mkdir(parents=True)
    target.write_bytes(bytes(altered))
    net = FakeNet({GH + "q.jsonl": QUERIES})
    assert fetch.run_fetch(manifest, raw, net) == fetch.EXIT_MISMATCH
    assert target.read_bytes() == bytes(altered)
    assert net.calls == []
    _, err = assert_never_printed(capsys)
    assert "nih-github/q.jsonl does not match the manifest" in err
    assert "delete it and run `make fetch` again" in err


def test_a_directory_where_a_file_belongs_fails(setup: tuple[Path, Path]) -> None:
    manifest, raw = setup
    write_manifest(manifest, [gh_entry("q.jsonl", QUERIES)])
    (raw / "nih-github" / "q.jsonl").mkdir(parents=True)
    assert fetch.run_fetch(manifest, raw, FakeNet({})) == fetch.EXIT_MISMATCH


def test_main_fetch_mode_uses_its_arguments(setup: tuple[Path, Path]) -> None:
    manifest, raw = setup
    write_manifest(manifest, [gh_entry("q.jsonl", QUERIES)])
    net = FakeNet({GH + "q.jsonl": QUERIES})
    assert fetch.main(["fetch", "--manifest", str(manifest), "--raw", str(raw)], net) == 0
    assert leftovers(raw) == ["nih-github/q.jsonl"]


# --- fetching named inputs only (added 2026-12-08, Phase 1.5: CI fetches the label file alone) --------


def test_only_fetches_the_named_inputs_and_nothing_else(
    setup: tuple[Path, Path], capsys: pytest.CaptureFixture[str]
) -> None:
    manifest, raw = setup
    queries = gh_entry("dataset/q.jsonl", QUERIES)
    labels = hf_entry("data/l.parquet", LABELS)
    write_manifest(manifest, [queries, labels])
    # The other URL is not served: asking for it would fail the test.
    net = FakeNet({HF + "data/l.parquet": LABELS})
    argv = ["fetch", "--manifest", str(manifest), "--raw", str(raw), "--only", labels["id"]]
    assert fetch.main(argv, net) == 0
    assert leftovers(raw) == ["hf-labels/data/l.parquet"]
    assert [url for url, _ in net.calls] == [HF + "data/l.parquet"]
    out, _ = assert_never_printed(capsys)
    assert "1 files (--only), all checksums match (1 downloaded, 0 already present)" in out


def test_only_still_verifies_a_present_file(setup: tuple[Path, Path]) -> None:
    """A cached file (CI's actions/cache) is checked, never trusted: an altered one fails by name."""
    manifest, raw = setup
    labels = hf_entry("data/l.parquet", LABELS)
    write_manifest(manifest, [labels])
    (raw / "hf-labels/data").mkdir(parents=True)
    (raw / "hf-labels/data/l.parquet").write_bytes(LABELS[:-1] + b"?")
    assert fetch.run_fetch(manifest, raw, FakeNet({}), [labels["id"]]) == fetch.EXIT_MISMATCH
    (raw / "hf-labels/data/l.parquet").write_bytes(LABELS)
    net = FakeNet({})
    assert fetch.run_fetch(manifest, raw, net, [labels["id"]]) == fetch.EXIT_OK
    assert net.calls == []


def test_only_is_repeatable(setup: tuple[Path, Path]) -> None:
    manifest, raw = setup
    queries = gh_entry("dataset/q.jsonl", QUERIES)
    labels = hf_entry("data/l.parquet", LABELS)
    write_manifest(manifest, [queries, labels])
    net = FakeNet({GH + "dataset/q.jsonl": QUERIES, HF + "data/l.parquet": LABELS})
    argv = ["fetch", "--manifest", str(manifest), "--raw", str(raw)]
    assert fetch.main([*argv, "--only", labels["id"], "--only", queries["id"]], net) == 0
    assert leftovers(raw) == ["hf-labels/data/l.parquet", "nih-github/dataset/q.jsonl"]


def test_only_with_an_unknown_id_downloads_nothing_and_exits_2(
    setup: tuple[Path, Path], capsys: pytest.CaptureFixture[str]
) -> None:
    manifest, raw = setup
    labels = hf_entry("data/l.parquet", LABELS)
    write_manifest(manifest, [labels])
    net = FakeNet({HF + "data/l.parquet": LABELS})
    assert fetch.run_fetch(manifest, raw, net, [labels["id"], "not-there"]) == fetch.EXIT_ERROR
    assert net.calls == []
    assert "not-there" in capsys.readouterr().err


def test_only_is_refused_in_check_mode(setup: tuple[Path, Path]) -> None:
    manifest, _ = setup
    write_manifest(manifest, [gh_entry("q.jsonl", QUERIES)])
    with pytest.raises(SystemExit) as stopped:
        fetch.main(["check", "--manifest", str(manifest), "--only", "x"])
    assert stopped.value.code == 2


def test_the_ci_label_file_id_is_in_the_real_manifest() -> None:
    """CI's `fetch --only hf-criterion-labels` names a real entry (the workflow and tests/inputs.py use
    it)."""
    ids = {entry.id for entry in fetch.load_manifest(ROOT / fetch.MANIFEST)}
    assert "hf-criterion-labels" in ids


# --- reading a verified input (added 2026-12-07, Phase 1) ---------------------------


def test_read_verified_returns_the_bytes_that_matched(setup: tuple[Path, Path]) -> None:
    manifest, raw = setup
    entry = gh_entry("dataset/q.jsonl", QUERIES)
    write_manifest(manifest, [entry])
    (raw / "nih-github/dataset").mkdir(parents=True)
    (raw / "nih-github/dataset/q.jsonl").write_bytes(QUERIES)
    body, found = fetch.read_verified(entry["id"], manifest, raw)
    assert body == QUERIES
    assert found.sha256 == sha_of(QUERIES)


def test_read_verified_refuses_a_changed_or_missing_file(setup: tuple[Path, Path]) -> None:
    manifest, raw = setup
    entry = gh_entry("dataset/q.jsonl", QUERIES)
    write_manifest(manifest, [entry])
    with pytest.raises(fetch.CheckFailed, match="make fetch"):
        fetch.read_verified(entry["id"], manifest, raw)
    (raw / "nih-github/dataset").mkdir(parents=True)
    (raw / "nih-github/dataset/q.jsonl").write_bytes(QUERIES[:-1] + b"?")
    with pytest.raises(fetch.CheckFailed, match="does not match"):
        fetch.read_verified(entry["id"], manifest, raw)
    with pytest.raises(fetch.ManifestError, match="no input"):
        fetch.read_verified("not-there", manifest, raw)


def test_the_read_verified_hashes_are_the_ones_digests_takes(
    setup: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    """*Added 2026-12-09:* ``read_verified`` no longer builds ``blob <size>\\0`` + body (a second copy of a
    1.17 GB file); its size, git blob id and SHA-256 must still be exactly what ``digests`` and git give."""
    manifest, raw = setup
    body = bytes(range(256)) * 41 + b"tail"
    entry = gh_entry("dataset/q.jsonl", body)
    write_manifest(manifest, [entry])
    target = raw / "nih-github/dataset/q.jsonl"
    target.parent.mkdir(parents=True)
    target.write_bytes(body)
    seen: list[fetch.Digests] = []
    real_mismatch = fetch.mismatch

    def recording(found_entry: fetch.Entry, found: fetch.Digests) -> str | None:
        seen.append(found)
        return real_mismatch(found_entry, found)

    monkeypatch.setattr(fetch, "mismatch", recording)
    returned, _ = fetch.read_verified(entry["id"], manifest, raw)
    assert returned == body
    assert seen == [fetch.digests(target)]
    git = subprocess.run(
        ["git", "hash-object", str(target)], check=True, capture_output=True, text=True
    ).stdout.strip()
    assert seen[0].git_blob == git == blob_of(body)


# --- a source with no pin, and files on request (added 2026-12-09, Phase 2 IMPLEMENTATION doc §5.1) ---------

TRIAL_INFO = MARKER + b' {"NCT00000000": {}}\n' * 30


def test_a_source_with_no_pin_is_accepted_with_last_modified() -> None:
    (entry,) = fetch.parse_manifest(toml_of([ftp_entry("trial_info.json", TRIAL_INFO)]))
    assert entry.source == "nih-ftp"
    assert entry.last_modified == "2024-05-28T11:14:46Z"
    assert entry.git_blob is None
    assert entry.on_request is False


def test_a_source_with_no_pin_needs_no_pins_table_entry() -> None:
    """The three pinned sources still need theirs (tested above); the pinless one has none to need."""
    assert fetch.SOURCES["nih-ftp"][1] is None
    (entry,) = fetch.parse_manifest(toml_of([ftp_entry("trial_info.json", TRIAL_INFO)], pins=PINS))
    assert entry.id == "ftp-trial_info.json"


def test_a_source_with_no_pin_is_refused_without_last_modified() -> None:
    entry = ftp_entry("trial_info.json", TRIAL_INFO, last_modified=None)
    with pytest.raises(fetch.ManifestError, match="`last_modified` is required for nih-ftp"):
        fetch.parse_manifest(toml_of([entry]))


@pytest.mark.parametrize(
    "value",
    [
        "2024-05-28",
        "2024-05-28 11:14:46Z",
        "2024-05-28T11:14:46",
        "2024-05-28T11:14:46+00:00",
        "2024-05-28T11:14:46.5Z",
        "Tue, 28 May 2024 11:14:46 GMT",
        "2024-13-28T11:14:46Z",
        "2024-02-30T11:14:46Z",
        "2024-05-28T25:14:46Z",
        "",
        "not a date",
        20240528,
    ],
)
def test_a_malformed_last_modified_is_refused(value: Any) -> None:
    entry = ftp_entry("trial_info.json", TRIAL_INFO, last_modified=value)
    with pytest.raises(fetch.ManifestError, match="last_modified"):
        fetch.parse_manifest(toml_of([entry]))


def test_a_toml_date_is_not_a_string_and_is_refused() -> None:
    text = toml_of([ftp_entry("trial_info.json", TRIAL_INFO)]).replace(
        '"2024-05-28T11:14:46Z"', "2024-05-28T11:14:46Z"
    )
    assert "last_modified = 2024-05-28T11:14:46Z" in text
    with pytest.raises(fetch.ManifestError, match="last_modified"):
        fetch.parse_manifest(text)


@pytest.mark.parametrize(
    "entry",
    [
        gh_entry("a.txt", b"x", last_modified="2024-05-28T11:14:46Z"),
        hf_entry("data/x.parquet", LABELS, last_modified="2024-05-28T11:14:46Z"),
    ],
    ids=["github", "hugging-face"],
)
def test_last_modified_is_refused_on_a_pinned_source(entry: dict[str, Any]) -> None:
    with pytest.raises(fetch.ManifestError, match="last_modified` is refused"):
        fetch.parse_manifest(toml_of([entry]))


@pytest.mark.parametrize(
    ("override", "message"),
    [
        ({"url": "https://example.org/pub/lu/TrialGPT/trial_info.json"}, "URL must start with"),
        ({"url": "http://ftp.ncbi.nlm.nih.gov/pub/lu/TrialGPT/trial_info.json"}, "URL must start"),
        ({"url": FTP + "main/trial_info.json", "dest": "nih-ftp/main/trial_info.json"}, "branch"),
        ({"url": FTP + "trial_info.json?x=1"}, r"query|dest"),
        ({"dest": "nih-ftp/other.json"}, "dest"),
        ({"dest": "nih-github/trial_info.json"}, "dest"),
        ({"dest": "../trial_info.json"}, "dest"),
    ],
)
def test_a_source_with_no_pin_keeps_the_prefix_branch_query_and_dest_checks(
    override: dict[str, Any], message: str
) -> None:
    with pytest.raises(fetch.ManifestError, match=message):
        fetch.parse_manifest(toml_of([ftp_entry("trial_info.json", TRIAL_INFO, **override)]))


@pytest.mark.parametrize("value", ["true", "yes", 1, 0, [True]])
def test_on_request_that_is_not_a_boolean_is_refused(value: Any) -> None:
    entry = ftp_entry("trial_info.json", TRIAL_INFO, on_request=value)
    with pytest.raises(fetch.ManifestError, match="on_request"):
        fetch.parse_manifest(toml_of([entry]))


def test_on_request_defaults_to_false_and_is_allowed_on_any_source() -> None:
    entries = fetch.parse_manifest(
        toml_of(
            [
                gh_entry("a.txt", b"x"),
                gh_entry("b.txt", b"y", on_request=True),
                hf_entry("data/x.parquet", LABELS, on_request=True),
                ftp_entry("trial_info.json", TRIAL_INFO, on_request=True),
            ]
        )
    )
    assert [e.on_request for e in entries] == [False, True, True, True]


def test_a_plain_fetch_skips_a_file_on_request_and_says_how_to_get_it(
    setup: tuple[Path, Path], capsys: pytest.CaptureFixture[str]
) -> None:
    manifest, raw = setup
    ftp = ftp_entry("trial_info.json", TRIAL_INFO, on_request=True)
    write_manifest(manifest, [gh_entry("dataset/q.jsonl", QUERIES), ftp])
    net = FakeNet({GH + "dataset/q.jsonl": QUERIES})  # the FTP URL is not served: asking would fail
    assert fetch.run_fetch(manifest, raw, net) == fetch.EXIT_OK
    assert [url for url, _ in net.calls] == [GH + "dataset/q.jsonl"]
    assert leftovers(raw) == ["nih-github/dataset/q.jsonl"]
    out, _ = assert_never_printed(capsys)
    assert "skipped" in out
    assert "nih-ftp/trial_info.json" in out
    assert f"fetch --only {ftp['id']}" in out
    assert (
        "1 files, all checksums match (1 downloaded, 0 already present); 1 skipped, on request"
        in out
    )


def test_a_plain_fetch_with_nothing_on_request_prints_the_summary_it_always_did(
    setup: tuple[Path, Path], capsys: pytest.CaptureFixture[str]
) -> None:
    manifest, raw = setup
    write_manifest(manifest, [gh_entry("dataset/q.jsonl", QUERIES)])
    assert fetch.run_fetch(manifest, raw, FakeNet({GH + "dataset/q.jsonl": QUERIES})) == 0
    out, _ = assert_never_printed(capsys)
    assert out.rstrip().endswith("(1 downloaded, 0 already present)")
    assert "skipped" not in out


def test_only_fetches_a_file_on_request(setup: tuple[Path, Path]) -> None:
    manifest, raw = setup
    ftp = ftp_entry("trial_info.json", TRIAL_INFO, on_request=True)
    write_manifest(manifest, [gh_entry("dataset/q.jsonl", QUERIES), ftp])
    net = FakeNet({FTP + "trial_info.json": TRIAL_INFO})
    assert fetch.run_fetch(manifest, raw, net, [ftp["id"]]) == fetch.EXIT_OK
    assert [url for url, _ in net.calls] == [FTP + "trial_info.json"]
    assert leftovers(raw) == ["nih-ftp/trial_info.json"]
    assert (raw / "nih-ftp/trial_info.json").read_bytes() == TRIAL_INFO


def test_only_verifies_a_file_on_request_that_is_already_there(setup: tuple[Path, Path]) -> None:
    """A plain fetch does not even read a present file on request (it is 1.17 GB); ``--only`` checks it."""
    manifest, raw = setup
    ftp = ftp_entry("trial_info.json", TRIAL_INFO, on_request=True)
    write_manifest(manifest, [ftp])
    target = raw / "nih-ftp/trial_info.json"
    target.parent.mkdir(parents=True)
    target.write_bytes(TRIAL_INFO[:-1] + b"?")
    net = FakeNet({})
    assert fetch.run_fetch(manifest, raw, net) == fetch.EXIT_OK  # skipped, not read
    assert fetch.run_fetch(manifest, raw, net, [ftp["id"]]) == fetch.EXIT_MISMATCH
    target.write_bytes(TRIAL_INFO)
    assert fetch.run_fetch(manifest, raw, net, [ftp["id"]]) == fetch.EXIT_OK
    assert net.calls == []


def test_a_mismatch_on_a_file_on_request_names_the_only_command(
    setup: tuple[Path, Path], capsys: pytest.CaptureFixture[str]
) -> None:
    manifest, raw = setup
    ftp = ftp_entry("trial_info.json", TRIAL_INFO, on_request=True)
    write_manifest(manifest, [ftp])
    target = raw / "nih-ftp/trial_info.json"
    target.parent.mkdir(parents=True)
    target.write_bytes(TRIAL_INFO[:-1] + b"?")
    assert fetch.run_fetch(manifest, raw, FakeNet({}), [ftp["id"]]) == fetch.EXIT_MISMATCH
    err = assert_never_printed(capsys)[1]
    assert f"fetch --only {ftp['id']}" in err
    assert "`make fetch`" not in err


def test_manifest_check_reports_how_many_files_are_on_request(
    setup: tuple[Path, Path], capsys: pytest.CaptureFixture[str]
) -> None:
    manifest, _ = setup
    write_manifest(
        manifest,
        [gh_entry("a.txt", b"x"), ftp_entry("trial_info.json", TRIAL_INFO, on_request=True)],
    )
    assert fetch.run_check(manifest) == fetch.EXIT_OK
    assert "2 files, all pinned" in capsys.readouterr().out
    write_manifest(manifest, [gh_entry("a.txt", b"x")])
    assert fetch.run_check(manifest) == fetch.EXIT_OK
    assert "on request" not in capsys.readouterr().out


def test_read_verified_on_a_missing_file_on_request_names_the_only_command(
    setup: tuple[Path, Path],
) -> None:
    manifest, raw = setup
    ftp = ftp_entry("trial_info.json", TRIAL_INFO, on_request=True)
    write_manifest(manifest, [ftp])
    with pytest.raises(fetch.CheckFailed, match=f"fetch --only {ftp['id']}"):
        fetch.read_verified(ftp["id"], manifest, raw)


def test_read_verified_reads_a_pinless_file_and_checks_it_by_size_and_sha256(
    setup: tuple[Path, Path],
) -> None:
    manifest, raw = setup
    ftp = ftp_entry("trial_info.json", TRIAL_INFO, on_request=True)
    write_manifest(manifest, [ftp])
    target = raw / "nih-ftp/trial_info.json"
    target.parent.mkdir(parents=True)
    target.write_bytes(TRIAL_INFO)
    body, entry = fetch.read_verified(ftp["id"], manifest, raw)
    assert body == TRIAL_INFO
    assert entry.last_modified == "2024-05-28T11:14:46Z"
    target.write_bytes(TRIAL_INFO[:-1] + b"?")
    with pytest.raises(fetch.CheckFailed, match=r"size|SHA-256"):
        fetch.read_verified(ftp["id"], manifest, raw)
    target.write_bytes(TRIAL_INFO.replace(b"NCT0", b"NCT1", 1))  # same size, one byte changed
    with pytest.raises(fetch.CheckFailed, match="SHA-256"):
        fetch.read_verified(ftp["id"], manifest, raw)
