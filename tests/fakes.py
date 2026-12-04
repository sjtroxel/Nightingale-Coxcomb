"""Fake keys for the key check's tests, assembled at runtime from pieces.

No key-shaped literal is ever written in a tracked file: one would trip this repo's own `history` scan
forever, and possibly GitHub's push protection (Phase 0 IMPLEMENTATION doc §8). So each fake is joined
here, in memory, from parts that are not key-shaped on their own. None of these is, or was ever, a real key.
"""

from __future__ import annotations

# Bodies: long runs of key characters with no meaning.
BODY_MIXED = "A1b2" * 24  # 96 characters, letters and digits
BODY_HEX = "0123456789abcdef" * 4  # 64 lowercase hex characters


def anthropic() -> str:
    return "sk-" + "ant-" + "api03-" + BODY_MIXED


def anthropic_admin() -> str:
    return "sk-" + "ant-" + "admin01-" + BODY_MIXED


def openrouter() -> str:
    return "sk-" + "or-" + "v1-" + BODY_HEX


def huggingface() -> str:
    return "hf" + "_" + BODY_MIXED[:34]


def github_classic() -> str:
    return "gh" + "p_" + BODY_MIXED[:36]


def github_fine_grained() -> str:
    return "github" + "_pat_" + "11ABCDEFG" + "_" + BODY_MIXED[:60]


def runpod() -> str:
    return "rpa" + "_" + BODY_MIXED[:40]


def assignment_env() -> str:
    """A key of no known format, beside its variable's name, as in a `.env` line."""
    return "RUNPOD" + "_API_KEY" + "=" + "QWERTY123456ASDFGH789"


def assignment_json() -> str:
    return '"' + "OPENROUTER" + "_API_KEY" + '": "' + "zx9" * 8 + '"'


ALL: dict[str, str] = {
    "anthropic": anthropic(),
    "anthropic-admin": anthropic_admin(),
    "openrouter": openrouter(),
    "huggingface": huggingface(),
    "github-classic": github_classic(),
    "github-fine-grained": github_fine_grained(),
    "runpod": runpod(),
    "assignment-env": assignment_env(),
    "assignment-json": assignment_json(),
}

RULE_FOR: dict[str, str] = {
    "anthropic": "anthropic",
    "anthropic-admin": "anthropic",
    "openrouter": "openrouter",
    "huggingface": "huggingface",
    "github-classic": "github",
    "github-fine-grained": "github",
    "runpod": "runpod",
    "assignment-env": "assignment",
    "assignment-json": "assignment",
}
