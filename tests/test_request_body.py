"""The request bodies and the hash over them (Phase 1 IMPLEMENTATION doc §4, ``planning/07`` §5).

Offline, and it reads no pinned input: the call is built by hand, so these run in CI too. The pinned digest is
written out literally, so any change to the serialization fails the test and has to be a decision.
"""

from __future__ import annotations

import subprocess
import sys
from typing import Any

import pytest

from nightingale_coxcomb.instrument.request_body import (
    ANTHROPIC_KEYS,
    FORBIDDEN_KEYS,
    OLLAMA_KEYS,
    OLLAMA_OPTION_KEYS,
    anthropic_body,
    body_sha256,
    canonical_bytes,
    ollama_body,
)
from nightingale_coxcomb.instrument.request_builder import MatchingCall


def a_call() -> MatchingCall:
    return MatchingCall(
        request_id="trec-20211__NCT00000001__inc",
        patient_id="trec-20211",
        nct_id="NCT00000001",
        kind="inclusion",
        system="SYSTEM é",
        user="USER 0. a sentence.\n1. another.",
        criterion_count=2,
        prompt_version="matching-v1",
        prompt_sha256="0" * 64,
        numbering="nltk-punkt-tab",
    )


def anthropic(**changes: Any) -> dict[str, Any]:
    settings: dict[str, Any] = {"model": "claude-haiku-5-5", "effort": "medium", "max_tokens": 8000}
    return anthropic_body(a_call(), **{**settings, **changes})


def ollama(**changes: Any) -> dict[str, Any]:
    settings: dict[str, Any] = {
        "model": "qwen3.5:4b",
        "num_ctx": 16384,
        "num_predict": 4096,
        "seed": 20261207,
        "top_k": 20,
        "top_p": 0.95,
        "presence_penalty": 0,
        "think": False,
    }
    return ollama_body(a_call(), **{**settings, **changes})


# --- the serialization and the hash ------------------------------------------


def test_the_serialization_is_sorted_compact_utf8_and_unescaped() -> None:
    body = {"b": {"d": None, "c": 1}, "a": ["é", "x y"], "e": False}
    assert canonical_bytes(body) == '{"a":["é","x y"],"b":{"c":1,"d":null},"e":false}'.encode()


def test_one_pinned_digest_so_any_change_to_the_serialization_fails() -> None:
    """Computed outside this code, with ``sha256sum`` over the literal bytes above."""
    body = {"b": {"d": None, "c": 1}, "a": ["é", "x y"], "e": False}
    assert body_sha256(body) == "d9e8a551992c07d30a4fbc4352f69e51f9106f260325aa46bce1828256f71687"


def test_key_order_does_not_change_the_hash() -> None:
    one = {
        "model": "m",
        "options": {"seed": 1, "num_ctx": 2},
        "messages": [{"role": "user", "content": "x"}],
    }
    two = {
        "messages": [{"content": "x", "role": "user"}],
        "options": {"num_ctx": 2, "seed": 1},
        "model": "m",
    }
    assert list(one) != list(two)
    assert body_sha256(one) == body_sha256(two)


def test_a_changed_value_changes_the_hash() -> None:
    assert body_sha256(anthropic()) != body_sha256(anthropic(max_tokens=8001))
    assert body_sha256(anthropic()) != body_sha256(anthropic(effort="high"))
    assert body_sha256(ollama()) != body_sha256(ollama(seed=1))
    # D3: each of the four new values is part of the request's fingerprint.
    for change in ({"top_k": 40}, {"top_p": 0.9}, {"presence_penalty": 1.5}, {"think": True}):
        assert body_sha256(ollama()) != body_sha256(ollama(**change))


def test_the_hash_is_the_same_in_another_process() -> None:
    code = (
        "from nightingale_coxcomb.instrument.request_body import body_sha256, anthropic_body\n"
        "from tests.test_request_body import a_call\n"
        "print(body_sha256(anthropic_body(a_call(), model='claude-haiku-5-5', effort='medium', "
        "max_tokens=8000)))\n"
    )
    done = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, check=True, timeout=60
    )
    assert done.stdout.strip() == body_sha256(anthropic())
    assert len(done.stdout.strip()) == 64


def test_nan_and_infinity_are_refused() -> None:
    for bad in (float("nan"), float("inf"), float("-inf")):
        with pytest.raises(ValueError, match="Out of range"):
            canonical_bytes({"x": bad})


# --- the Anthropic body -------------------------------------------------------


def test_the_anthropic_body_has_exactly_the_listed_keys() -> None:
    body = anthropic()
    assert set(body) == set(ANTHROPIC_KEYS)
    assert body == {
        "model": "claude-haiku-5-5",
        "max_tokens": 8000,
        "system": "SYSTEM é",
        "messages": [{"role": "user", "content": "USER 0. a sentence.\n1. another."}],
        "output_config": {"effort": "medium"},
    }


def test_no_body_carries_a_forbidden_key_at_any_depth() -> None:
    """Named one by one: the sampling settings, thinking, fallbacks, stop sequences, tools, output format."""

    def keys(value: Any) -> set[str]:
        if isinstance(value, dict):
            return set(value) | {k for v in value.values() for k in keys(v)}
        if isinstance(value, list):
            return {k for v in value for k in keys(v)}
        return set()

    assert set(FORBIDDEN_KEYS) >= {
        "temperature",
        "top_p",
        "top_k",
        "thinking",
        "fallbacks",
        "stop_sequences",
        "tools",
        "output_format",
    }
    assert not keys(anthropic()) & set(FORBIDDEN_KEYS)
    # The Ollama body sends temperature (07 §5) and, since D3 (2026-12-09), top_k and top_p, by design, and
    # only inside its options. Nothing else of the list reaches it, at any depth.
    assert (keys(ollama()) & set(FORBIDDEN_KEYS)) == {"temperature", "top_k", "top_p"}
    assert {"temperature", "top_k", "top_p"} <= set(ollama()["options"])
    assert not {"temperature", "top_k", "top_p"} & set(ollama())  # never at the top level
    assert "temperature" not in ollama()


@pytest.mark.parametrize("effort", ["low", "max", "", "Medium", "xhigh"])
def test_an_effort_other_than_medium_or_high_is_refused_naming_the_spec(effort: str) -> None:
    with pytest.raises(ValueError, match=r"planning/07 §5"):
        anthropic(effort=effort)


@pytest.mark.parametrize("effort", ["medium", "high"])
def test_medium_and_high_are_sent_as_given(effort: str) -> None:
    assert anthropic(effort=effort)["output_config"] == {"effort": effort}


# --- the Ollama body ----------------------------------------------------------


def test_the_ollama_body_has_exactly_the_listed_keys() -> None:
    body = ollama()
    assert set(body) == set(OLLAMA_KEYS)
    assert set(body["options"]) == set(OLLAMA_OPTION_KEYS)
    assert body == {
        "model": "qwen3.5:4b",
        "messages": [
            {"role": "system", "content": "SYSTEM é"},
            {"role": "user", "content": "USER 0. a sentence.\n1. another."},
        ],
        "stream": False,
        "think": False,
        "truncate": False,
        "options": {
            "num_ctx": 16384,
            "num_predict": 4096,
            "temperature": 0,
            "seed": 20261207,
            "top_k": 20,
            "top_p": 0.95,
            "presence_penalty": 0,
        },
    }


def test_think_is_a_top_level_key_taken_from_the_argument_both_ways() -> None:
    """D3 (2026-12-09): ``think`` is no longer fixed in code; it stays top level, never inside ``options``."""
    off, on = ollama(think=False), ollama(think=True)
    assert off["think"] is False and on["think"] is True
    assert "think" not in off["options"] and "think" not in on["options"]
    assert {**off, "think": True} == on  # nothing else differs


def test_every_sampling_option_is_required_with_no_default() -> None:
    """D3: a caller that forgets one gets a TypeError, so no Modelfile or later default decides unseen."""
    import inspect

    parameters = inspect.signature(ollama_body).parameters
    for name in (
        "model",
        "num_ctx",
        "num_predict",
        "seed",
        "top_k",
        "top_p",
        "presence_penalty",
        "think",
    ):
        assert parameters[name].kind is inspect.Parameter.KEYWORD_ONLY, name
        assert parameters[name].default is inspect.Parameter.empty, name
    full: dict[str, Any] = {
        "model": "m",
        "num_ctx": 4096,
        "num_predict": 512,
        "seed": 1,
        "top_k": 20,
        "top_p": 0.95,
        "presence_penalty": 0,
        "think": False,
    }
    assert ollama_body(a_call(), **full)
    for name in ("top_k", "top_p", "presence_penalty", "think"):
        with pytest.raises(TypeError, match=name):
            ollama_body(a_call(), **{k: v for k, v in full.items() if k != name})


def test_the_option_keys_are_the_seven_d3_names() -> None:
    assert OLLAMA_OPTION_KEYS == (
        "num_ctx",
        "num_predict",
        "temperature",
        "seed",
        "top_k",
        "top_p",
        "presence_penalty",
    )


def test_truncate_is_false_at_the_top_level_and_absent_from_options() -> None:
    """His rule, 2026-12-07: ask for the refusal. In `options` Ollama 0.40.17 ignores it (evidence fact 5)."""
    body = ollama()
    assert body["truncate"] is False
    assert "truncate" not in body["options"]
    assert "shift" not in body and "shift" not in body["options"], "shift changed nothing; not sent"
    assert "truncate" in OLLAMA_KEYS


def test_temperature_is_fixed_at_zero_in_code_not_a_setting() -> None:
    assert ollama()["options"]["temperature"] == 0
    with pytest.raises(TypeError):
        ollama(temperature=0.7)
