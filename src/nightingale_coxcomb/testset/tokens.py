"""The open model's token count, without running the model (Phase 2 IMPLEMENTATION doc §10.2, finding 5).

**What it is for.** D6 (revised 2026-12-09, his) fixes both local arms at ``num_predict`` 8,192 and
``num_ctx`` 16,384, *provided the largest test prompt plus 8,192 fits in 16,384* (§10.1). This module counts
every test prompt in the chosen model's own tokenizer, without sending any of them to a model, so the
proviso can be read off a number. It also finds the proof call (§10.3): the smallest TREC 2021 call at least
as long as the longest test prompt, which Opus then runs on the export.

**The tokenizer** is Qwen3.5-4B's ``tokenizer.json`` at the pinned revision (manifest ID ``qwen-tokenizer``,
source ``hf-qwen``), read through ``fetch.read_verified`` (the bytes that were hashed are the bytes parsed)
and counted with ``tokenizers``, which **only this module imports** (``tests/test_architecture.py``).

**The prompt as Ollama sends it** is Qwen's chat form written out here, not rendered from the Jinja template
at run time (no template engine in this path). ``render`` follows ``chat_template.jinja`` of the pinned
revision (the copy in the export folder, whose every file step 4 checked), in its no-tools,
``enable_thinking`` false branch:

- the system turn, lines 61-65: ``<|im_start|>system\\n``, the system prompt **trimmed** (the template's
  ``|trim``, line 63), ``<|im_end|>\\n``;
- the user turn, line 88: ``<|im_start|>user\\n``, the user message trimmed (``|trim``, line 82),
  ``<|im_end|>\\n``;
- the generation prompt, lines 147-150: ``<|im_start|>assistant\\n`` and, for thinking off,
  ``<think>\\n\\n</think>\\n\\n``.

The tokenizer has a ``ByteLevel`` post-processor that adds no token, so ``add_special_tokens`` changes
nothing; it is passed as false so that nothing is added that the text does not hold. The special tokens in
the text (``<|im_start|>`` and ``<|im_end|>``; ``<think>`` and ``</think>`` are ordinary added tokens) are
recognised as single tokens, which a test checks on the real file.

**The calibration** (§10.2): the rendering is Ollama's, written by hand, so it is checked against Ollama.
For the 21 calls of each of the two saved bake-off runs on the Qwen3.5-4B weights (``bakeoff-export`` and
``bakeoff-qwen35-4b``), read as plain JSON (nothing from ``run/`` is imported), the request record's system
and user messages are counted by ``count`` and set against the reply record's ``prompt_eval_count``. **The
difference must be one constant across all 42**; it is the overhead (0 if the rendering is exact). If it is
not constant the rendering is wrong or ``prompt_eval_count`` does not mean what it is taken to mean on some
calls (a prompt cache could make it count only the uncached part), and ``CalibrationError`` describes the
pattern, by run, call order, kind, size and cached count. **Nothing is fitted or averaged**, and nothing is
written.

**The evidence file** is ``docs/phases/evidence/phase-2/local-token-counts.json``, written once, never
overwritten (a change is a new file), and it holds counts, request IDs, sizes and hashes, never a prompt's
text. ``check`` recomputes it in memory and compares it byte for byte (local only: the tokenizer and the TREC
inputs are not fetched in CI).
"""

from __future__ import annotations

import json
import tomllib
from collections import Counter
from collections.abc import Callable, Iterable, Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import tokenizers
from tokenizers import Tokenizer

from nightingale_coxcomb import fetch
from nightingale_coxcomb.instrument import request_builder as rb
from nightingale_coxcomb.instrument.sentences import NumberedNote, load_splitter, number_trec_note
from nightingale_coxcomb.testset import build as builder

TOKENIZER_ID = "qwen-tokenizer"
REVISION_PIN = "qwen_revision"

# D6, revised 2026-12-09 (his): fixed sizes for both local arms (IMPLEMENTATION doc §10.1).
NUM_PREDICT = 8192
NUM_CTX = 16384
CTX_STEP = 1024  # the next window that fits is a multiple of this

# The two saved runs on the Qwen3.5-4B weights: the exported copy and Ollama's library copy.
RUNS_DIR = Path("benchmark/runs/dev")
CALIBRATION_RUNS = ("bakeoff-export", "bakeoff-qwen35-4b")
BAKEOFF_SETTINGS = Path("benchmark/settings/bakeoff.toml")
TEST_SET = builder.TESTSET_DIR / builder.JSONL_NAME
EVIDENCE_PATH = Path("docs/phases/evidence/phase-2/local-token-counts.json")

DOCUMENT_VERSION = 1
CHUNK = 64  # prompts encoded together (the encoder runs a batch in parallel)

SYSTEM_OPEN = "<|im_start|>system\n"
USER_OPEN = "<|im_start|>user\n"
TURN_END = "<|im_end|>\n"
ASSISTANT_OPEN_THINKING_OFF = "<|im_start|>assistant\n<think>\n\n</think>\n\n"

# What the evidence file says the rendered form is: a description, never a prompt's text.
RENDERED_FORM = (
    "system turn: `<|im_start|>system`, newline, the system prompt trimmed, `<|im_end|>`, newline "
    "(chat_template.jinja lines 61-65, the no-tools branch)",
    "user turn: `<|im_start|>user`, newline, the user message trimmed, `<|im_end|>`, newline (line 88)",
    "generation prompt, thinking off: `<|im_start|>assistant`, newline, `<think>`, two newlines, "
    "`</think>`, two newlines (lines 147-150)",
    "no tools block and no BOS token; special tokens in the text are recognised; add_special_tokens false",
)


class TokensError(Exception):
    """An input the counts need is missing or is not what the code reads."""


class CalibrationError(Exception):
    """The calibration's difference is not one constant. The message describes the pattern."""


class EvidenceExists(Exception):
    """The evidence file is there already: it is write-once."""


class EvidenceMissing(Exception):
    """``check`` has no committed evidence file to compare with."""


class EvidenceDiffers(Exception):
    """The committed evidence file is not what the recomputation gives."""


# --- the chat form and the count ---------------------------------------------


def render(system: str, user: str) -> str:
    """Qwen's chat form for one system and one user message, thinking off, as Ollama's renderer sends it."""
    return (
        f"{SYSTEM_OPEN}{system.strip()}{TURN_END}"
        f"{USER_OPEN}{user.strip()}{TURN_END}"
        f"{ASSISTANT_OPEN_THINKING_OFF}"
    )


class TokenCounter:
    """The one place the ``tokenizers`` library is used: a count of the tokens of a text, or of a chat."""

    def __init__(self, tokenizer: Tokenizer) -> None:
        self._tokenizer = tokenizer

    @classmethod
    def from_bytes(cls, body: bytes) -> TokenCounter:
        try:
            return cls(Tokenizer.from_str(body.decode("utf-8")))
        except Exception as error:  # the library raises a bare Exception for a malformed file
            raise TokensError(f"the tokenizer file cannot be read: {error}") from error

    def count_text(self, text: str) -> int:
        return len(self._tokenizer.encode(text, add_special_tokens=False).ids)

    def count_texts(self, texts: Sequence[str]) -> list[int]:
        encodings = self._tokenizer.encode_batch(list(texts), add_special_tokens=False)
        return [len(encoding.ids) for encoding in encodings]

    def count(self, system: str, user: str) -> int:
        """The tokens of the rendered chat (``render``), special tokens recognised."""
        return self.count_text(render(system, user))

    def count_chats(self, chats: Iterable[tuple[str, str]]) -> Iterator[int]:
        """``count`` for many (system, user) pairs, a chunk at a time, in order."""
        pending: list[str] = []
        for system, user in chats:
            pending.append(render(system, user))
            if len(pending) == CHUNK:
                yield from self.count_texts(pending)
                pending = []
        if pending:
            yield from self.count_texts(pending)


@dataclass(frozen=True)
class TokenizerInfo:
    id: str
    revision: str
    sha256: str
    bytes: int
    tokenizers_version: str


def load_counter(
    manifest: Path = fetch.MANIFEST, raw: Path = fetch.RAW
) -> tuple[TokenCounter, TokenizerInfo]:
    """The pinned tokenizer, read through ``fetch.read_verified``, and the facts the evidence records."""
    body, entry = fetch.read_verified(TOKENIZER_ID, manifest, raw)
    pins = tomllib.loads(manifest.read_text(encoding="utf-8")).get("pins", {})
    revision = pins.get(REVISION_PIN)
    if not isinstance(revision, str):
        raise TokensError(f"the manifest has no [pins] {REVISION_PIN}")
    info = TokenizerInfo(entry.id, revision, entry.sha256, entry.bytes, tokenizers.__version__)
    return TokenCounter.from_bytes(body), info


# --- the calibration ----------------------------------------------------------


@dataclass(frozen=True)
class CalibrationRow:
    run: str
    order: int  # 1-21: the call's place in the bake-off's list
    request_id: str
    kind: str  # "inc" or "exc"
    code_count: int
    prompt_eval_count: int
    cached_count: int | None  # Ollama's prompt_eval_cached_count, if the reply has one

    @property
    def difference(self) -> int:
        return self.prompt_eval_count - self.code_count

    def as_dict(self) -> dict[str, Any]:
        return {
            "run": self.run,
            "order": self.order,
            "request_id": self.request_id,
            "code_count": self.code_count,
            "prompt_eval_count": self.prompt_eval_count,
            "prompt_eval_cached_count": self.cached_count,
            "difference": self.difference,
        }


def _read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise TokensError(f"cannot read {path}: {error}") from error
    if not isinstance(value, dict):
        raise TokensError(f"{path} is not a JSON object")
    return value


def bakeoff_call_ids(settings: Path = BAKEOFF_SETTINGS) -> list[str]:
    """The bake-off's 21 request IDs, in the file's order (plain TOML: the order is the call order)."""
    try:
        data = tomllib.loads(settings.read_text(encoding="utf-8"))
        calls = data["bakeoff"]["calls"]
    except (OSError, ValueError, KeyError) as error:
        raise TokensError(f"cannot read the bake-off's calls from {settings}: {error}") from error
    if not isinstance(calls, list) or not all(isinstance(c, str) for c in calls):
        raise TokensError(f"{settings}: [bakeoff] calls is not a list of request IDs")
    return list(calls)


def _kind_of(request_id: str) -> str:
    return request_id.rsplit("__", 1)[-1]


def calibration_rows(
    counter: TokenCounter,
    runs_dir: Path = RUNS_DIR,
    runs: Sequence[str] = CALIBRATION_RUNS,
    settings: Path = BAKEOFF_SETTINGS,
) -> list[CalibrationRow]:
    """One row per call per run, in run order then call order, from the saved records read as plain JSON."""
    ids = bakeoff_call_ids(settings)
    rows: list[CalibrationRow] = []
    for run in runs:
        folder = runs_dir / run
        saved = sorted(
            path.name.removesuffix(".request.json") for path in folder.glob("*.request.json")
        )
        if saved != sorted(ids):
            raise TokensError(
                f"{folder} holds {len(saved)} request records, not the bake-off's {len(ids)} calls "
                "(or not the same ones)"
            )
        for order, request_id in enumerate(ids, start=1):
            request = _read_json(folder / f"{request_id}.request.json")
            reply = _read_json(folder / f"{request_id}.reply.json")
            try:
                messages = request["body"]["messages"]
                roles = [message["role"] for message in messages]
                system, user = messages[0]["content"], messages[1]["content"]
                answer = reply["reply"]
                evaluated, cached = (
                    answer["prompt_eval_count"],
                    answer.get("prompt_eval_cached_count"),
                )
            except (KeyError, IndexError, TypeError) as error:
                raise TokensError(
                    f"{folder / request_id}: the records are not in the saved shape: {error!r}"
                ) from error
            if (
                roles != ["system", "user"]
                or not isinstance(system, str)
                or not isinstance(user, str)
            ):
                raise TokensError(
                    f"{request_id} in {run}: the request is not one system and one user message"
                )
            if isinstance(evaluated, bool) or not isinstance(evaluated, int):
                raise TokensError(
                    f"{request_id} in {run}: the reply has no whole-number prompt_eval_count"
                )
            if isinstance(cached, bool) or not isinstance(cached, int):
                cached = None
            rows.append(
                CalibrationRow(
                    run=run,
                    order=order,
                    request_id=request_id,
                    kind=_kind_of(request_id),
                    code_count=counter.count(system, user),
                    prompt_eval_count=evaluated,
                    cached_count=cached,
                )
            )
    return rows


def _span(values: Sequence[int]) -> str:
    return (
        "-"
        if not values
        else (str(values[0]) if min(values) == max(values) else f"{min(values)} to {max(values)}")
    )


def describe_pattern(rows: Sequence[CalibrationRow]) -> list[str]:
    """The pattern of a calibration that is not one constant: by run, call order, kind, size and cached count.

    The "usual" difference is the most common one (the smaller on a tie); a row off it is a "deviant". Counts
    and IDs only, never a text.
    """
    tally = Counter(row.difference for row in rows)
    usual = min(tally, key=lambda value: (-tally[value], value))
    odd = [row for row in rows if row.difference != usual]
    normal = [row for row in rows if row.difference == usual]
    lines = [
        "the difference (prompt_eval_count minus the code's count) over "
        f"{len(rows)} calls: " + ", ".join(f"{value} on {tally[value]}" for value in sorted(tally)),
        f"the usual difference is {usual}; {len(odd)} calls are off it, {len(normal)} are on it",
        "by run: "
        + "; ".join(
            f"{run}: {sum(row.run == run for row in odd)} off of {sum(row.run == run for row in rows)}"
            for run in dict.fromkeys(row.run for row in rows)
        ),
        "by call order (position in the bake-off's list), off the usual: "
        + _span(sorted(row.order for row in odd))
        + "; on it: "
        + _span(sorted(row.order for row in normal)),
        "by kind: "
        + ", ".join(
            f"{kind}: {sum(row.kind == kind for row in odd)} off of {sum(row.kind == kind for row in rows)}"
            for kind in sorted({row.kind for row in rows})
        ),
        "by size (the code's token count), off the usual: "
        + _span([row.code_count for row in odd])
        + "; on it: "
        + _span([row.code_count for row in normal]),
    ]
    with_cache = [row for row in odd if row.cached_count is not None]
    explained = [row for row in with_cache if usual - row.difference == row.cached_count]
    lines.append(
        f"by cache: of the {len(odd)} calls off the usual, {len(explained)} have "
        "(usual difference minus their difference) equal to their prompt_eval_cached_count"
        + (
            f" ({len(odd) - len(with_cache)} have no cached count)"
            if len(with_cache) != len(odd)
            else ""
        )
    )
    for row in odd:
        lines.append(
            f"  {row.run} #{row.order:<2} {row.request_id}: code {row.code_count}, "
            f"prompt_eval_count {row.prompt_eval_count}, cached {row.cached_count}, "
            f"difference {row.difference}"
        )
    return lines


def overhead_of(rows: Sequence[CalibrationRow]) -> int:
    """The one constant difference, or ``CalibrationError`` naming the pattern. Nothing is fitted."""
    if not rows:
        raise TokensError("no calibration rows")
    differences = {row.difference for row in rows}
    if len(differences) != 1:
        raise CalibrationError(
            "the calibration's difference is not one constant, so the rendering is wrong or "
            "prompt_eval_count does not mean what it is taken to mean on every call. Nothing was written.\n"
            + "\n".join(describe_pattern(rows))
        )
    return next(iter(differences))


# --- the calls ----------------------------------------------------------------


@dataclass(frozen=True)
class CallCount:
    request_id: str
    code_count: int


def read_test_prompts(path: Path = TEST_SET) -> list[tuple[str, str, str]]:
    """(request ID, system, user) for every line of the test set, read as plain JSON."""
    prompts: list[tuple[str, str, str]] = []
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as error:
        raise TokensError(f"cannot read the test set {path}: {error}") from error
    for number, line in enumerate(text.splitlines(), start=1):
        try:
            record = json.loads(line)
            request_id, system, user = record["request_id"], record["system"], record["user"]
        except (ValueError, KeyError, TypeError) as error:
            raise TokensError(f"{path} line {number} is not a test call: {error!r}") from error
        if not all(isinstance(value, str) for value in (request_id, system, user)):
            raise TokensError(f"{path} line {number}: request_id, system and user must be strings")
        prompts.append((request_id, system, user))
    if len({request_id for request_id, _, _ in prompts}) != len(prompts):
        raise TokensError(f"{path} names a request ID twice")
    return prompts


def iter_trec_calls(
    manifest: Path = fetch.MANIFEST, raw: Path = fetch.RAW
) -> Iterator[rb.MatchingCall]:
    """Every TREC 2021 call, inclusion then exclusion for each pair, in the pairs' sorted order.

    The same calls, in the same order, as ``run/cli.all_trec_calls`` builds (a test proves it; this module may
    not import ``run/``). A generator, so thirty thousand prompts are never all in memory at once.
    """
    prompt = rb.load_prompt()
    trec_ids = rb.load_trec_patient_ids(manifest, raw)
    splitter = load_splitter(manifest, raw)
    notes: dict[str, NumberedNote] = {}
    for pair in rb.load_trec_pairs(manifest, raw):
        if pair.patient_id not in notes:
            notes[pair.patient_id] = number_trec_note(
                pair.patient_id, pair.note, prompt.consent, splitter
            )
        for kind in rb.KINDS:
            yield rb.build(
                patient_id=pair.patient_id,
                nct_id=pair.nct_id,
                trial=pair.trial,
                kind=kind,
                note=notes[pair.patient_id],
                prompt=prompt,
                trec_ids=trec_ids,
            )


def count_prompts(
    counter: TokenCounter, prompts: Iterable[tuple[str, str, str]]
) -> list[CallCount]:
    """The code's count for each (request ID, system, user), in order."""
    ids: list[str] = []

    def chats() -> Iterator[tuple[str, str]]:
        for request_id, system, user in prompts:
            ids.append(request_id)
            yield system, user

    counts = list(counter.count_chats(chats()))
    return [CallCount(request_id, count) for request_id, count in zip(ids, counts, strict=True)]


def largest_call(counts: Sequence[CallCount]) -> CallCount:
    """The call with the most tokens; a tie goes to the lowest request ID."""
    if not counts:
        raise TokensError("no calls were counted")
    return min(counts, key=lambda call: (-call.code_count, call.request_id))


def proof_call(trec: Iterable[CallCount], largest_test_count: int) -> CallCount | None:
    """The smallest TREC call whose count is at least ``largest_test_count`` (a tie: the lowest request
    ID), or None if no TREC call is that long."""
    eligible = [call for call in trec if call.code_count >= largest_test_count]
    return min(eligible, key=lambda call: (call.code_count, call.request_id)) if eligible else None


@dataclass(frozen=True)
class Proviso:
    needed: int  # the largest test prompt (with the overhead) plus the reply cap
    limit: int  # NUM_CTX
    fits: bool
    num_ctx: int  # NUM_CTX if it fits, else the next multiple of 1,024 that does

    def as_dict(self) -> dict[str, Any]:
        return {
            "largest_test_prompt_with_overhead_plus_num_predict": self.needed,
            "num_predict": NUM_PREDICT,
            "limit": self.limit,
            "fits": self.fits,
            "num_ctx": self.num_ctx,
        }


def proviso(largest_with_overhead: int) -> Proviso:
    """D6's proviso (§10.1): the largest test prompt plus ``NUM_PREDICT`` fits in ``NUM_CTX``, true or false,
    and the ``num_ctx`` it implies (``NUM_CTX``, or the next 1,024 that fits)."""
    needed = largest_with_overhead + NUM_PREDICT
    fits = needed <= NUM_CTX
    window = NUM_CTX if fits else -(-needed // CTX_STEP) * CTX_STEP
    return Proviso(needed, NUM_CTX, fits, window)


# --- the evidence file --------------------------------------------------------


def build_document(
    counter: TokenCounter,
    info: TokenizerInfo,
    *,
    test_prompts: Sequence[tuple[str, str, str]],
    trec_calls: Iterable[rb.MatchingCall],
    rows: Sequence[CalibrationRow],
) -> dict[str, Any]:
    """The whole evidence document. Raises ``CalibrationError`` first if the difference is not constant."""
    overhead = overhead_of(rows)
    test = count_prompts(counter, test_prompts)
    biggest = largest_call(test)
    trec = count_prompts(counter, ((c.request_id, c.system, c.user) for c in trec_calls))
    trec_largest = largest_call(trec)
    proof = proof_call(trec, biggest.code_count)
    window = proviso(biggest.code_count + overhead)
    return {
        "version": DOCUMENT_VERSION,
        "tokenizer": {
            "manifest_id": info.id,
            "revision": info.revision,
            "sha256": info.sha256,
            "bytes": info.bytes,
            "tokenizers_version": info.tokenizers_version,
        },
        "rendered_form": list(RENDERED_FORM),
        "calibration": {
            "runs": list(dict.fromkeys(row.run for row in rows)),
            "calls": len(rows),
            "constant": overhead,
            "rows": [row.as_dict() for row in rows],
        },
        "test_calls": {
            "count": len(test),
            "overhead": overhead,
            "largest": {
                "request_id": biggest.request_id,
                "code_count": biggest.code_count,
                "expected_prompt_eval_count": biggest.code_count + overhead,
            },
            "per_call": [
                {
                    "request_id": call.request_id,
                    "code_count": call.code_count,
                    "expected_prompt_eval_count": call.code_count + overhead,
                }
                for call in test
            ],
        },
        "trec_calls": {
            "counted": len(trec),
            "largest": {
                "request_id": trec_largest.request_id,
                "code_count": trec_largest.code_count,
            },
            "proof_call": None
            if proof is None
            else {
                "request_id": proof.request_id,
                "code_count": proof.code_count,
                "expected_prompt_eval_count": proof.code_count + overhead,
            },
        },
        "proviso": window.as_dict(),
    }


def encode_document(document: dict[str, Any]) -> bytes:
    """The one serialization: sorted keys, two-space indent, UTF-8, one closing newline."""
    return (json.dumps(document, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode(
        "utf-8"
    )


def headline_lines(document: dict[str, Any]) -> list[str]:
    """The numbers worth reading at once. Counts and IDs only."""
    calibration, test = document["calibration"], document["test_calls"]
    trec, window = document["trec_calls"], document["proviso"]
    proof = trec["proof_call"]
    return [
        f"calibration: the difference is {calibration['constant']} on all {calibration['calls']} calls "
        f"({', '.join(calibration['runs'])})",
        f"test set: {test['count']} calls counted; the largest is {test['largest']['request_id']}, "
        f"{test['largest']['code_count']} tokens by the code, "
        f"{test['largest']['expected_prompt_eval_count']} with the overhead",
        f"TREC 2021: {trec['counted']} calls counted; the largest is {trec['largest']['request_id']}, "
        f"{trec['largest']['code_count']} tokens",
        "proof call: "
        + (
            "none: no TREC call is as long as the longest test prompt"
            if proof is None
            else f"{proof['request_id']}, {proof['code_count']} tokens by the code, "
            f"{proof['expected_prompt_eval_count']} expected from Ollama"
        ),
        f"proviso: {window['largest_test_prompt_with_overhead_plus_num_predict']:,} tokens needed "
        f"(longest test prompt with the overhead plus {NUM_PREDICT:,}) against {window['limit']:,}: "
        f"{'fits' if window['fits'] else 'DOES NOT FIT'}; num_ctx {window['num_ctx']:,}",
    ]


@dataclass(frozen=True)
class Paths:
    """Where each input and the output are. A test points them at a temporary folder."""

    manifest: Path = fetch.MANIFEST
    raw: Path = fetch.RAW
    runs_dir: Path = RUNS_DIR
    runs: tuple[str, ...] = CALIBRATION_RUNS
    bakeoff_settings: Path = BAKEOFF_SETTINGS
    test_set: Path = TEST_SET
    evidence: Path = EVIDENCE_PATH
    # Where the TREC 2021 calls come from; a test swaps in a few made-up ones (the real inputs are not in CI).
    trec_calls: Callable[[Path, Path], Iterable[rb.MatchingCall]] = iter_trec_calls


def compute(paths: Paths = Paths()) -> dict[str, Any]:
    """Read every input and build the document. Sends nothing anywhere."""
    counter, info = load_counter(paths.manifest, paths.raw)
    rows = calibration_rows(counter, paths.runs_dir, paths.runs, paths.bakeoff_settings)
    overhead_of(rows)  # a non-constant difference stops here, before any test prompt is counted
    return build_document(
        counter,
        info,
        test_prompts=read_test_prompts(paths.test_set),
        trec_calls=paths.trec_calls(paths.manifest, paths.raw),
        rows=rows,
    )


def write(paths: Paths = Paths()) -> dict[str, Any]:
    """Compute and write the evidence once. Refuses, before reading anything, if the file exists."""
    if paths.evidence.exists():
        raise EvidenceExists(
            f"{paths.evidence} exists; it is write-once (a change is a new file, not an edit)"
        )
    document = compute(paths)
    paths.evidence.parent.mkdir(parents=True, exist_ok=True)
    try:
        with paths.evidence.open("xb") as handle:
            handle.write(encode_document(document))
    except FileExistsError:
        raise EvidenceExists(
            f"{paths.evidence} appeared while counting: nothing was written"
        ) from None
    return document


def _first_difference(expected: bytes, found: bytes) -> str:
    left, right = expected.splitlines(), found.splitlines()
    for number, (a, b) in enumerate(zip(left, right, strict=False), start=1):
        if a != b:
            return f"line {number}"
    return f"line {min(len(left), len(right)) + 1}" if len(left) != len(right) else "no line"


def check(paths: Paths = Paths()) -> dict[str, Any]:
    """Recompute in memory; compare byte for byte with the committed file, naming the first difference."""
    if not paths.evidence.is_file():
        raise EvidenceMissing(f"{paths.evidence} does not exist: run count-local first")
    document = compute(paths)
    expected, found = encode_document(document), paths.evidence.read_bytes()
    if expected != found:
        raise EvidenceDiffers(
            f"{paths.evidence} is not what the recomputation gives (first difference at "
            f"{_first_difference(expected, found)}; {len(found):,} bytes committed, {len(expected):,} computed)"
        )
    return document
