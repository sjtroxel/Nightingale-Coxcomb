"""The open model's token count (``testset/tokens.py``, Phase 2 step 6), against a tiny made-up tokenizer.

Nothing here reads the pinned Qwen file except the tests marked as needing it, which skip in CI by name
(the tokenizer is not one of the inputs CI fetches) and never skip locally. The made-up tokenizer gives one
token to each word, ``<|im_start|>``, ``<|im_end|>``, ``<think>`` and ``</think>``, so every count is
checkable by eye. No test prints or saves a prompt's text.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
from collections.abc import Iterable
from pathlib import Path

import pytest
from tokenizers import Tokenizer, models, pre_tokenizers

from nightingale_coxcomb import fetch
from nightingale_coxcomb.instrument.request_builder import MatchingCall
from nightingale_coxcomb.testset import __main__ as testset_cli
from nightingale_coxcomb.testset import tokens
from tests import inputs
from tests.runs import a_call
from tests.test_fetch import PINS, qwen_entry, toml_of

ROOT = Path(__file__).resolve().parents[1]
SYSTEM_TEXT, USER_TEXT = "be careful", "first criterion here"
# <|im_start|> system be careful <|im_end|> <|im_start|> user first criterion here <|im_end|>
# <|im_start|> assistant <think> </think>
EXPECTED_TOKENS = 1 + 1 + 2 + 1 + 1 + 1 + 3 + 1 + 1 + 1 + 1 + 1


def tiny_tokenizer_json() -> str:
    tokenizer = Tokenizer(models.WordLevel({"[UNK]": 0}, unk_token="[UNK]"))
    tokenizer.pre_tokenizer = pre_tokenizers.Whitespace()
    tokenizer.add_special_tokens(["<|im_start|>", "<|im_end|>"])
    tokenizer.add_tokens(["<think>", "</think>"])
    return tokenizer.to_str()


@pytest.fixture
def counter() -> tokens.TokenCounter:
    return tokens.TokenCounter.from_bytes(tiny_tokenizer_json().encode())


# --- render and count ---------------------------------------------------------------------------


def test_render_is_qwens_chat_form_with_thinking_off() -> None:
    assert tokens.render("S", "U") == (
        "<|im_start|>system\nS<|im_end|>\n<|im_start|>user\nU<|im_end|>\n"
        "<|im_start|>assistant\n<think>\n\n</think>\n\n"
    )


def test_render_trims_both_messages_as_the_template_does() -> None:
    assert tokens.render("  S\n", "\n\nU \n") == tokens.render("S", "U")
    assert tokens.render("S", "U\twith a tab\n\n") == tokens.render("S", "U\twith a tab")


def test_render_keeps_what_is_inside_a_message_untouched() -> None:
    form = tokens.render("a  b\n\nc", "x\n\n\ny")
    assert "a  b\n\nc<|im_end|>" in form and "x\n\n\ny<|im_end|>" in form


def test_count_is_the_rendered_forms_tokens_with_special_tokens_recognised(
    counter: tokens.TokenCounter,
) -> None:
    assert counter.count(SYSTEM_TEXT, USER_TEXT) == EXPECTED_TOKENS
    assert counter.count_text("<|im_start|>") == 1 and counter.count_text("<think>") == 1
    assert counter.count_text("") == 0


def test_a_batch_is_the_same_as_one_at_a_time(counter: tokens.TokenCounter) -> None:
    chats = [(f"system {n}", "word " * n) for n in range(1, 150)]  # more than one chunk
    assert list(counter.count_chats(chats)) == [counter.count(s, u) for s, u in chats]
    assert list(counter.count_chats([])) == []


def test_a_file_that_is_not_a_tokenizer_is_refused() -> None:
    with pytest.raises(tokens.TokensError, match="cannot be read"):
        tokens.TokenCounter.from_bytes(b"not a tokenizer")


# --- the pinned tokenizer, through the manifest -----------------------------------------------------


def fake_manifest(tmp_path: Path, body: bytes) -> tuple[Path, Path]:
    raw = tmp_path / "raw"
    (raw / "hf-qwen").mkdir(parents=True)
    (raw / "hf-qwen/tokenizer.json").write_bytes(body)
    manifest = tmp_path / "manifest.toml"
    manifest.write_text(toml_of([qwen_entry("tokenizer.json", body, id=tokens.TOKENIZER_ID)]))
    return manifest, raw


def test_the_counter_is_read_through_the_verified_reader(tmp_path: Path) -> None:
    body = tiny_tokenizer_json().encode()
    manifest, raw = fake_manifest(tmp_path, body)
    counter, info = tokens.load_counter(manifest, raw)
    assert counter.count(SYSTEM_TEXT, USER_TEXT) == EXPECTED_TOKENS
    assert (info.id, info.sha256, info.bytes) == (
        "qwen-tokenizer",
        hashlib.sha256(body).hexdigest(),
        len(body),
    )
    assert info.revision == PINS["qwen_revision"]
    assert info.tokenizers_version == "0.23.3"


def test_a_tokenizer_file_that_does_not_match_the_manifest_is_refused(tmp_path: Path) -> None:
    manifest, raw = fake_manifest(tmp_path, tiny_tokenizer_json().encode())
    (raw / "hf-qwen/tokenizer.json").write_bytes(tiny_tokenizer_json().encode() + b" ")
    with pytest.raises(fetch.CheckFailed, match="does not match the manifest"):
        tokens.load_counter(manifest, raw)


# --- the calibration ----------------------------------------------------------------------------------


def request_id(order: int) -> str:
    return f"trec-2021{order:02d}__NCT{order:08d}__{'inc' if order % 2 else 'exc'}"


def write_runs(
    root: Path,
    counter: tokens.TokenCounter,
    *,
    differences: dict[tuple[str, int], int] | None = None,
    cached: dict[tuple[str, int], int] | None = None,
    runs: tuple[str, ...] = tokens.CALIBRATION_RUNS,
) -> tuple[Path, Path]:
    """Two run folders of 21 saved calls each and a bake-off settings file naming them in order."""
    ids = [request_id(order) for order in range(1, 22)]
    settings = root / "bakeoff.toml"
    settings.write_text("[bakeoff]\ncalls = [" + ", ".join(json.dumps(i) for i in ids) + "]\n")
    for run in runs:
        folder = root / "runs" / run
        folder.mkdir(parents=True)
        for order, rid in enumerate(ids, start=1):
            system, user = f"sys {order}", " ".join(["word"] * order)
            offset = (differences or {}).get((run, order), 0)
            reply: dict[str, object] = {"prompt_eval_count": counter.count(system, user) + offset}
            if (run, order) in (cached or {}):
                reply["prompt_eval_cached_count"] = (cached or {})[(run, order)]
            (folder / f"{rid}.request.json").write_text(
                json.dumps(
                    {
                        "body": {
                            "messages": [
                                {"role": "system", "content": system},
                                {"role": "user", "content": user},
                            ]
                        }
                    }
                )
            )
            (folder / f"{rid}.reply.json").write_text(
                json.dumps({"outcome": "reply", "reply": reply})
            )
    return root / "runs", settings


def test_a_constant_difference_is_the_overhead(
    tmp_path: Path, counter: tokens.TokenCounter
) -> None:
    runs_dir, settings = write_runs(
        tmp_path,
        counter,
        differences={(r, o): 3 for r in tokens.CALIBRATION_RUNS for o in range(1, 22)},
    )
    rows = tokens.calibration_rows(counter, runs_dir, settings=settings)
    assert len(rows) == 42 and [row.run for row in rows[:21]] == ["bakeoff-export"] * 21
    assert [row.order for row in rows[:21]] == list(range(1, 22))
    assert tokens.overhead_of(rows) == 3


def test_a_difference_of_zero_is_a_constant_too(
    tmp_path: Path, counter: tokens.TokenCounter
) -> None:
    runs_dir, settings = write_runs(tmp_path, counter)
    assert tokens.overhead_of(tokens.calibration_rows(counter, runs_dir, settings=settings)) == 0


def test_a_difference_that_varies_is_refused_and_the_pattern_is_named(
    tmp_path: Path, counter: tokens.TokenCounter
) -> None:
    """Four calls, the first of each run and one more, are off: the message says where, by every axis."""
    off = {("bakeoff-export", 1): 5, ("bakeoff-export", 2): 5, ("bakeoff-qwen35-4b", 1): 5}
    cached = dict.fromkeys(off, 5)
    runs_dir, settings = write_runs(tmp_path, counter, differences=off, cached=cached)
    rows = tokens.calibration_rows(counter, runs_dir, settings=settings)
    with pytest.raises(tokens.CalibrationError) as stop:
        tokens.overhead_of(rows)
    text = str(stop.value)
    assert "not one constant" in text and "Nothing was written" in text
    assert "0 on 39, 5 on 3" in text
    assert "by run: bakeoff-export: 2 off of 21; bakeoff-qwen35-4b: 1 off of 21" in text
    assert (
        "by call order (position in the bake-off's list), off the usual: 1 to 2; on it: 2 to 21"
        in text
    )
    assert "by kind: exc: 1 off of 20, inc: 2 off of 22" in text
    assert "by size (the code's token count), off the usual:" in text
    # The cache: each off call is 5 over the usual, so "usual minus difference" is -5, not its cached 5.
    assert "by cache: of the 3 calls off the usual, 0 have" in text
    assert request_id(1) in text and request_id(2) in text


def test_the_cache_line_counts_only_the_calls_whose_difference_matches_their_cached_count(
    tmp_path: Path, counter: tokens.TokenCounter
) -> None:
    """A prompt cache that made Ollama count only the uncached part: difference = usual - cached."""
    off = {("bakeoff-export", 4): -7, ("bakeoff-export", 5): -9}
    cached = {("bakeoff-export", 4): 7, ("bakeoff-export", 5): 8}  # the second does not match
    runs_dir, settings = write_runs(tmp_path, counter, differences=off, cached=cached)
    rows = tokens.calibration_rows(counter, runs_dir, settings=settings)
    lines = tokens.describe_pattern(rows)
    (cache_line,) = [line for line in lines if line.startswith("by cache")]
    assert "of the 2 calls off the usual, 1 have" in cache_line


def test_the_calibration_never_fits_or_averages(counter: tokens.TokenCounter) -> None:
    rows = [
        tokens.CalibrationRow("r", n, request_id(n), "inc", 100, 100 + (n % 2), None)
        for n in range(1, 22)
    ]
    with pytest.raises(tokens.CalibrationError):
        tokens.overhead_of(rows)
    assert not hasattr(tokens, "fit")


def test_the_pattern_is_described_in_counts_and_ids_only(counter: tokens.TokenCounter) -> None:
    rows = [
        tokens.CalibrationRow("r", n, request_id(n), "inc", 100 + n, 100 + n + (n == 3), 0)
        for n in range(1, 8)
    ]
    text = "\n".join(tokens.describe_pattern(rows))
    assert "SYSTEM" not in text and request_id(3) in text


def test_a_run_folder_with_the_wrong_calls_is_refused(
    tmp_path: Path, counter: tokens.TokenCounter
) -> None:
    runs_dir, settings = write_runs(tmp_path, counter)
    (runs_dir / "bakeoff-export" / f"{request_id(21)}.request.json").unlink()
    with pytest.raises(tokens.TokensError, match="holds 20 request records, not the bake-off's 21"):
        tokens.calibration_rows(counter, runs_dir, settings=settings)


def test_a_reply_without_a_prompt_eval_count_is_refused(
    tmp_path: Path, counter: tokens.TokenCounter
) -> None:
    runs_dir, settings = write_runs(tmp_path, counter)
    reply = runs_dir / "bakeoff-export" / f"{request_id(3)}.reply.json"
    reply.write_text(json.dumps({"outcome": "no reply", "reply": {}}))
    with pytest.raises(tokens.TokensError, match="prompt_eval_count"):
        tokens.calibration_rows(counter, runs_dir, settings=settings)


# --- the counts, the proof call and the proviso ---------------------------------------------------------


def counts(*pairs: tuple[str, int]) -> list[tokens.CallCount]:
    return [tokens.CallCount(name, number) for name, number in pairs]


def test_the_largest_call_is_the_one_with_the_most_tokens_and_a_tie_goes_to_the_lowest_id() -> None:
    assert tokens.largest_call(counts(("b", 5), ("a", 7), ("c", 7))).request_id == "a"
    with pytest.raises(tokens.TokensError):
        tokens.largest_call([])


def test_the_proof_call_is_the_smallest_trec_call_at_least_as_long_as_the_largest_test_prompt() -> (
    None
):
    trec = counts(("t4", 90), ("t3", 100), ("t2", 100), ("t1", 140), ("t0", 99))
    proof = tokens.proof_call(trec, 100)
    assert proof == tokens.CallCount("t2", 100), "a tie goes to the lowest request ID"
    assert tokens.proof_call(trec, 101) == tokens.CallCount("t1", 140)
    assert tokens.proof_call(trec, 141) is None


@pytest.mark.parametrize(
    ("largest", "fits", "num_ctx"),
    [
        (100, True, 16384),
        (8192, True, 16384),  # 8,192 + 8,192 is exactly 16,384: it fits
        (8193, False, 17408),  # one over: the next 1,024 that fits
        (9000, False, 17408),  # 17,192 -> 17,408
        (10240, False, 18432),  # 18,432 is already a multiple of 1,024
    ],
)
def test_the_proviso_both_ways(largest: int, fits: bool, num_ctx: int) -> None:
    result = tokens.proviso(largest)
    assert result.needed == largest + 8192 and result.limit == 16384
    assert (result.fits, result.num_ctx) == (fits, num_ctx)


def test_the_proviso_numbers_are_the_decided_ones() -> None:
    assert (tokens.NUM_PREDICT, tokens.NUM_CTX) == (8192, 16384)


# --- the evidence ---------------------------------------------------------------------------------------


def write_world(tmp_path: Path, counter: tokens.TokenCounter, *, off: bool = False) -> tokens.Paths:
    body = tiny_tokenizer_json().encode()
    manifest, raw = fake_manifest(tmp_path, body)
    runs_dir, settings = write_runs(
        tmp_path, counter, differences={("bakeoff-export", 2): 4} if off else None
    )
    test_set = tmp_path / "testset.jsonl"
    lines = [
        {
            "request_id": f"sigir-{n}__NCT0000000{n}__inc",
            "system": "sys",
            "user": " ".join(["word"] * (n * 3)),
        }
        for n in (1, 2, 3)
    ]
    test_set.write_text("".join(json.dumps(line) + "\n" for line in lines))
    trec = [
        dataclasses.replace(a_call(f"NCT0000000{n}"), user=" ".join(["w"] * (n * 5)))
        for n in range(1, 8)
    ]

    def factory(_manifest: Path, _raw: Path) -> Iterable[MatchingCall]:
        return iter(trec)

    return tokens.Paths(
        manifest=manifest,
        raw=raw,
        runs_dir=runs_dir,
        bakeoff_settings=settings,
        test_set=test_set,
        evidence=tmp_path / "evidence" / "counts.json",
        trec_calls=factory,
    )


def test_the_evidence_holds_the_calibration_the_counts_the_proof_call_and_the_proviso(
    tmp_path: Path, counter: tokens.TokenCounter
) -> None:
    paths = write_world(tmp_path, counter)
    document = tokens.write(paths)
    saved = json.loads(paths.evidence.read_text())
    assert saved == document
    assert saved["tokenizer"]["manifest_id"] == "qwen-tokenizer"
    assert saved["tokenizer"]["revision"] == PINS["qwen_revision"]
    assert saved["calibration"]["constant"] == 0 and len(saved["calibration"]["rows"]) == 42
    row = saved["calibration"]["rows"][0]
    assert set(row) == {
        "run",
        "order",
        "request_id",
        "code_count",
        "prompt_eval_count",
        "prompt_eval_cached_count",
        "difference",
    }
    test = saved["test_calls"]
    assert test["count"] == 3 and [c["request_id"] for c in test["per_call"]] == [
        "sigir-1__NCT00000001__inc",
        "sigir-2__NCT00000002__inc",
        "sigir-3__NCT00000003__inc",
    ]
    assert test["largest"]["request_id"] == "sigir-3__NCT00000003__inc"
    largest = test["largest"]["code_count"]
    assert largest == counter.count("sys", " ".join(["word"] * 9))
    assert saved["trec_calls"]["counted"] == 7
    proof = saved["trec_calls"]["proof_call"]
    assert proof["code_count"] >= largest
    smaller = [
        c for c in range(1, 8) if counter.count("SYSTEM é", " ".join(["w"] * (c * 5))) >= largest
    ]
    assert proof["request_id"].endswith(f"NCT0000000{min(smaller)}__inc")
    assert saved["proviso"]["fits"] is True and saved["proviso"]["num_ctx"] == 16384


def test_the_evidence_holds_no_prompt_text(tmp_path: Path, counter: tokens.TokenCounter) -> None:
    paths = write_world(tmp_path, counter)
    tokens.write(paths)
    text = paths.evidence.read_text()
    for needle in ("word word", "be careful", "SYSTEM", "USER", "sentence"):
        assert needle not in text


def test_the_evidence_is_write_once_and_refuses_before_reading_anything(tmp_path: Path) -> None:
    evidence = tmp_path / "counts.json"
    evidence.write_text("{}")
    nothing_exists = tokens.Paths(
        manifest=tmp_path / "no-manifest.toml",
        raw=tmp_path / "no-raw",
        runs_dir=tmp_path / "no-runs",
        test_set=tmp_path / "no-test-set.jsonl",
        evidence=evidence,
    )
    with pytest.raises(tokens.EvidenceExists, match="write-once"):
        tokens.write(nothing_exists)
    assert evidence.read_text() == "{}"


def test_a_calibration_that_fails_writes_nothing(
    tmp_path: Path, counter: tokens.TokenCounter
) -> None:
    paths = write_world(tmp_path, counter, off=True)
    with pytest.raises(tokens.CalibrationError, match="not one constant"):
        tokens.write(paths)
    assert not paths.evidence.exists() and not paths.evidence.parent.exists()


def test_a_calibration_that_fails_stops_before_any_test_prompt_is_counted(
    tmp_path: Path, counter: tokens.TokenCounter
) -> None:
    paths = write_world(tmp_path, counter, off=True)
    paths.test_set.unlink()  # were it read first, this would be a TokensError, not a CalibrationError
    with pytest.raises(tokens.CalibrationError):
        tokens.compute(paths)


def test_check_passes_on_what_write_made_and_names_the_first_difference_otherwise(
    tmp_path: Path, counter: tokens.TokenCounter
) -> None:
    paths = write_world(tmp_path, counter)
    with pytest.raises(tokens.EvidenceMissing, match="count-local first"):
        tokens.check(paths)
    tokens.write(paths)
    assert tokens.check(paths)["test_calls"]["count"] == 3
    saved = paths.evidence.read_text()
    paths.evidence.write_text(saved.replace('"constant": 0', '"constant": 1'))
    with pytest.raises(tokens.EvidenceDiffers, match=r"first difference at line \d+"):
        tokens.check(paths)


def test_the_test_set_is_read_as_plain_json_and_a_duplicate_or_a_bad_line_is_refused(
    tmp_path: Path,
) -> None:
    path = tmp_path / "t.jsonl"
    row = {"request_id": "a", "system": "s", "user": "u"}
    path.write_text(json.dumps(row) + "\n" + json.dumps(row) + "\n")
    with pytest.raises(tokens.TokensError, match="twice"):
        tokens.read_test_prompts(path)
    path.write_text("not json\n")
    with pytest.raises(tokens.TokensError, match="line 1"):
        tokens.read_test_prompts(path)
    path.write_text(json.dumps({"request_id": "a", "system": 1, "user": "u"}) + "\n")
    with pytest.raises(tokens.TokensError, match="must be strings"):
        tokens.read_test_prompts(path)


# --- the command ---------------------------------------------------------------------------------------


def test_count_local_refuses_when_the_evidence_exists_and_prints_nothing_of_the_inputs(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    evidence = tmp_path / "counts.json"
    evidence.write_text("{}")
    code = testset_cli.main(
        ["count-local", "--counts", str(evidence), "--manifest", str(tmp_path / "none.toml")]
    )
    assert code == testset_cli.EXIT_ERROR
    assert "write-once" in capsys.readouterr().err and evidence.read_text() == "{}"


def test_count_local_check_without_the_evidence_says_so(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code = testset_cli.main(["count-local", "--check", "--counts", str(tmp_path / "none.json")])
    assert code == testset_cli.EXIT_ERROR
    assert "count-local first" in capsys.readouterr().err


def test_check_is_refused_for_any_other_mode() -> None:
    with pytest.raises(SystemExit) as stop:
        testset_cli.main(["build", "--check"])
    assert stop.value.code == 2


def test_the_command_prints_the_headline_numbers_and_writes_once(
    tmp_path: Path, counter: tokens.TokenCounter, capsys: pytest.CaptureFixture[str]
) -> None:
    paths = write_world(tmp_path, counter)
    assert testset_cli._count_local(paths, check=False) == testset_cli.EXIT_OK
    out = capsys.readouterr().out
    assert "calibration: the difference is 0 on all 42 calls" in out
    assert "test set: 3 calls counted; the largest is sigir-3__NCT00000003__inc" in out
    assert "proviso:" in out and "fits" in out and "wrote" in out
    assert "sha256" in out
    assert testset_cli._count_local(paths, check=True) == testset_cli.EXIT_OK
    assert "equals the recomputation, byte for byte" in capsys.readouterr().out


def test_a_failed_calibration_exits_1_with_the_pattern_on_stderr(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    def refuse(_paths: tokens.Paths) -> dict[str, object]:
        raise tokens.CalibrationError(
            "the calibration's difference is not one constant\n0 on 40, 5 on 2"
        )

    monkeypatch.setattr(tokens, "write", refuse)
    assert (
        testset_cli.main(["count-local", "--counts", str(tmp_path / "c.json")])
        == testset_cli.EXIT_FAILED
    )
    err = capsys.readouterr().err
    assert "count-local FAILED" in err and "0 on 40, 5 on 2" in err


def test_a_missing_input_exits_2(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    code = testset_cli.main(
        [
            "count-local",
            "--counts",
            str(tmp_path / "c.json"),
            "--manifest",
            str(tmp_path / "none.toml"),
        ]
    )
    assert code == testset_cli.EXIT_ERROR
    assert "COULD NOT RUN" in capsys.readouterr().err
    assert not (tmp_path / "c.json").exists()


# --- the real tokenizer and the real inputs (skipped in CI by name; never skipped locally) -------------


def test_the_real_tokenizer_counts_the_chat_markers_as_single_tokens() -> None:
    inputs.require("qwen-tokenizer")
    real, info = tokens.load_counter()
    assert info.revision == "851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a"
    assert info.sha256 == "5f9e4d4901a92b997e463c1f46055088b6cca5ca61a6522d1b9f64c4bb81cb42"
    for marker in ("<|im_start|>", "<|im_end|>", "<think>", "</think>"):
        assert real.count_text(marker) == 1, marker
    assert real.count_text("<|im_start|>assistant\n<think>\n\n</think>\n\n") == 7
    assert real.count_text("hello world") == 2


def test_the_real_calibration_is_one_constant_across_all_42_saved_calls() -> None:
    inputs.require("qwen-tokenizer")
    real, _ = tokens.load_counter()
    rows = tokens.calibration_rows(real)
    assert len(rows) == 42 and {row.run for row in rows} == set(tokens.CALIBRATION_RUNS)
    assert tokens.overhead_of(rows) == 0


def test_every_test_call_has_a_count_and_the_largest_fits_the_fixed_window() -> None:
    inputs.require("qwen-tokenizer")
    real, _ = tokens.load_counter()
    prompts = tokens.read_test_prompts(ROOT / tokens.TEST_SET)
    found = tokens.count_prompts(real, prompts)
    assert len(found) == 210 and all(call.code_count > 0 for call in found)
    assert tokens.proviso(tokens.largest_call(found).code_count).fits


def test_the_generator_makes_the_calls_the_runners_builder_makes() -> None:
    """``testset/`` may not import ``run/``, so its copy of ``all_trec_calls`` is proved equal here."""
    from nightingale_coxcomb.run import cli

    inputs.require("trec2021-queries", "trec2021-retrieved-trials", "nltk-punkt-tab")
    built = cli.all_trec_calls()
    produced = list(tokens.iter_trec_calls())
    assert len(produced) == len(built) == 2 * 15437
    assert produced == built


def test_the_committed_local_counts_are_what_the_code_recomputes() -> None:
    inputs.require(
        "qwen-tokenizer", "trec2021-queries", "trec2021-retrieved-trials", "nltk-punkt-tab"
    )
    path = ROOT / tokens.EVIDENCE_PATH
    if not path.exists():
        pytest.fail(f"{tokens.EVIDENCE_PATH} is missing: run `make count-local`")
    assert tokens.check(tokens.Paths(evidence=path))["calibration"]["constant"] == 0
