"""The two requests the demo sends, built from the lines a role allows (Part B doc §5.1, §5.3 and §7).

**The prompt text is not here.** It is a folder of files under ``demo/prompts/``, never edited in place, and
this module only fills its ``user.txt`` slots. A slot's value is put in as it is and never read again, because
a trial's rule may hold braces.

**The explanation request is built from one line and the story.** Its builder is not given the judgment's
``reason`` (no check has verified it), so that cannot reach the request. It is given the whole story since
``explanation-v2``: shown only the cited sentences, the model said the story "does not mention" things it
does mention (``dev-3``, 2026-12-23). The cited sentences stay in a slot of their own.

Standard library only.
"""

from __future__ import annotations

import hashlib
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from nightingale_coxcomb.demo import DemoError, roles

JUDGMENT = "judgment"
EXPLANATION = "explanation"
STAGES = (JUDGMENT, EXPLANATION)
CHUNK_LIMIT = 25  # judged lines a call: the benchmark's largest call held 29
# The same two as ``instrument/request_body.py``'s, written here because importing that module loads nltk.
EFFORTS = ("medium", "high")

# NIH's labels, a list each (the benchmark's parser accepts exactly these).
NOT_APPLICABLE = "not applicable"
NOT_ENOUGH = "not enough information"
MODEL_LABELS: Mapping[str, tuple[str, ...]] = {
    "inclusion": ("included", "not included", NOT_ENOUGH, NOT_APPLICABLE),
    "exclusion": ("excluded", "not excluded", NOT_ENOUGH, NOT_APPLICABLE),
}

# The site's four labels (planning/06 §4.2), exactly, with straight apostrophes.
NOT_IN_THE_WAY = "Doesn't seem to stand in the way"
MAY_BE_IN_THE_WAY = "May stand in the way"
NOT_SAID = "The story doesn't say. Ask the care team."
DOES_NOT_APPLY = "Doesn't seem to apply to this story"
SITE_LABELS = (NOT_IN_THE_WAY, MAY_BE_IN_THE_WAY, NOT_SAID, DOES_NOT_APPLY)

_SLOT = re.compile(r"\{([A-Za-z_][A-Za-z0-9_]*)\}")
_VERSION = re.compile(r"[a-z0-9][a-z0-9-]{0,31}")
_SYSTEM = {
    JUDGMENT: {"inclusion": "system-inclusion.txt", "exclusion": "system-exclusion.txt"},
    EXPLANATION: {"": "system.txt"},
}
SLOTS = {
    JUDGMENT: ("title", "conditions", "story", "outline", "positions"),
    EXPLANATION: (
        "list",
        "above",
        "line",
        "label",
        "sentences",
        "timing",
        "option",
        "note",
        "first_sentence",
        "story",
    ),
}
# How a prompt shows the story: its first sentence only (``explanation-v1``), or all of it (v2 on).
# A prompt must have at least one of them.
STORY_SLOTS = frozenset(("first_sentence", "story"))
NOTES = {
    roles.AGAINST_LIST: "The rule's wording and the list it is on do not seem to agree.",
    roles.UNCLEAR: "The record does not say what this rule asks.",
}
NO_NOTE = "(none)"


class RequestError(DemoError):
    """A prompt folder or a request is refused. Nothing is sent."""


@dataclass(frozen=True)
class Prompt:
    stage: str
    version: str
    sha256: str
    files: Mapping[str, str]


@dataclass(frozen=True)
class Call:
    """One request: its ID, the trial and list, the positions it asks about, and the exact body."""

    request_id: str
    stage: str
    nct_id: str
    section: str
    positions: tuple[int, ...]
    body: dict[str, Any]


def prompt_folder(demo_dir: Path, stage: str, version: str) -> Path:
    return demo_dir / "prompts" / f"{stage}-{version}"


def prompt_files(stage: str) -> tuple[str, ...]:
    return (*_SYSTEM[stage].values(), "user.txt")


def load_prompt(demo_dir: Path, stage: str, version: str) -> Prompt:
    """Exactly the stage's files, none missing, extra or empty, with one hash over names and bytes."""
    if stage not in STAGES:
        raise RequestError(f"no stage {stage!r}")
    if not _VERSION.fullmatch(version):
        raise RequestError(f"prompt version {version!r} must be lowercase letters, digits or -")
    folder = prompt_folder(demo_dir, stage, version)
    where = f"prompt {stage}-{version}"
    if not folder.is_dir():
        raise RequestError(f"{where}: there is no folder {folder}")
    wanted = set(prompt_files(stage))
    present = {path.name for path in folder.iterdir()}
    if present != wanted:
        missing, extra = sorted(wanted - present), sorted(present - wanted)
        raise RequestError(f"{where}: missing {missing}, extra {extra}")
    files: dict[str, str] = {}
    digest = hashlib.sha256()
    for name in sorted(wanted):
        try:
            body = (folder / name).read_bytes()
            text = body.decode("utf-8")
        except (OSError, UnicodeDecodeError) as error:
            raise RequestError(
                f"{where}: {name} cannot be read ({type(error).__name__})"
            ) from error
        if not text.strip():
            raise RequestError(f"{where}: {name} is empty")
        digest.update(f"{name}\0{len(body)}\0".encode())
        digest.update(body)
        files[name] = text
    _check_slots(files["user.txt"], stage, where)
    return Prompt(stage, version, digest.hexdigest(), files)


def _check_slots(template: str, stage: str, where: str) -> None:
    found = set(_SLOT.findall(template))
    wanted = set(SLOTS[stage])
    if stage == EXPLANATION and found & STORY_SLOTS:
        wanted -= STORY_SLOTS - found
    if found != wanted:
        raise RequestError(
            f"{where}: user.txt is missing the slots {sorted(wanted - found)} and names unknown ones "
            f"{sorted(found - wanted)}"
        )


def fill(template: str, values: Mapping[str, str], stage: str) -> str:
    """The template with each slot's value put in once, literally: a value is never expanded again."""
    _check_slots(template, stage, f"the {stage} prompt")
    if set(values) != set(SLOTS[stage]):
        raise RequestError(f"the {stage} request does not give every slot exactly once")
    return _SLOT.sub(lambda match: values[match[1]], template)


def _object(properties: dict[str, Any]) -> dict[str, Any]:
    return {
        "type": "object",
        "properties": properties,
        "required": list(properties),
        "additionalProperties": False,
    }


def judgment_schema(section: str) -> dict[str, Any]:
    """The same in every call of a list: positions are not in it, because each new schema costs a compile."""
    item = _object(
        {
            "position": {"type": "integer"},
            "quote": {"type": "string"},
            "reason": {"type": "string"},
            "sentences": {"type": "array", "items": {"type": "integer"}},
            "label": {"type": "string", "enum": list(MODEL_LABELS[section])},
            "timing": {"type": "boolean"},
            "option": {"type": "boolean"},
        }
    )
    return _object({"lines": {"type": "array", "items": item}})


def explanation_schema() -> dict[str, Any]:
    return _object(
        {
            "label": {"type": "string", "enum": list(SITE_LABELS)},
            "means": {"type": "string"},
            "story": {"type": "string"},
            "ask": {"type": "string"},
        }
    )


def body(
    *,
    model: str,
    effort: str,
    max_tokens: int,
    system: str,
    user: str,
    schema: dict[str, Any],
    cache: bool = False,
) -> dict[str, Any]:
    """The Messages API body: exactly the five keys, the reply's format inside ``output_config``.

    ``cache`` marks the instructions for five-minute caching. The text the model reads is the same."""
    if effort not in EFFORTS:
        raise RequestError(f"effort must be one of {EFFORTS}, not {effort!r}")
    if isinstance(max_tokens, bool) or not isinstance(max_tokens, int) or max_tokens <= 0:
        raise RequestError("max_tokens must be a positive whole number")
    return {
        "model": model,
        "max_tokens": max_tokens,
        "system": [{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}]
        if cache
        else system,
        "messages": [{"role": "user", "content": user}],
        "output_config": {"effort": effort, "format": {"type": "json_schema", "schema": schema}},
    }


def asks_for_caching(request: Mapping[str, Any]) -> bool:
    return isinstance(request["system"], list)


# --- which lines go in which call --------------------------------------------------------


def groups(trial: roles.Trial, section: str) -> list[list[int]]:
    """The judged positions of each top-level line and everything under it, in the list's order."""
    built: dict[int, list[int]] = {}
    for line in trial.in_list(section):
        top = line.lead_ins[0] if line.lead_ins else line.position
        built.setdefault(top, [])
        if line.judged:
            built[top].append(line.position)
    return [positions for positions in built.values() if positions]


def pack(grouped: Sequence[Sequence[int]], limit: int = CHUNK_LIMIT) -> list[tuple[int, ...]]:
    """Whole groups, in order, at most ``limit`` lines a call; a group is cut only if it alone is bigger."""
    chunks: list[tuple[int, ...]] = []
    current: list[int] = []
    for group in grouped:
        rest = list(group)
        if len(current) + len(rest) <= limit:
            current += rest
            continue
        if current:
            chunks.append(tuple(current))
        while len(rest) > limit:
            chunks.append(tuple(rest[:limit]))
            rest = rest[limit:]
        current = rest
    if current:
        chunks.append(tuple(current))
    return chunks


def check_partition(judged: Sequence[int], chunks: Sequence[Sequence[int]]) -> None:
    """Every judged line is in exactly one call."""
    asked = [position for chunk in chunks for position in chunk]
    twice = sorted({p for p in asked if asked.count(p) > 1})
    if twice:
        raise RequestError(f"position {twice[0]} is in two calls")
    missing = sorted(set(judged) - set(asked))
    if missing:
        raise RequestError(f"position {missing[0]} is in no call")
    extra = sorted(set(asked) - set(judged))
    if extra:
        raise RequestError(f"position {extra[0]} is asked about and is not a judged line")


def chunks(trial: roles.Trial, section: str) -> list[tuple[int, ...]]:
    packed = pack(groups(trial, section))
    check_partition([line.position for line in trial.judged(section)], packed)
    return packed


# --- the judgment request -----------------------------------------------------------------


def outline(trial: roles.Trial, section: str) -> str:
    """The whole list, a line a unit, so the model can see what is an alternative to what."""
    rows = []
    for line in trial.in_list(section):
        text = roles.evened(line.text)
        if line.role is None:  # a heading or a section heading
            rows.append(f"# {text}")
            continue
        note = " (note)" if line.role in roles.UNLABELED else ""
        rows.append(f"{'  ' * len(line.lead_ins)}[{line.position}] {text}{note}")
    return "\n".join(rows)


def judgment_calls(
    *,
    trial: roles.Trial,
    title: str,
    conditions: Sequence[str],
    sentences: Sequence[str],
    prompt: Prompt,
    model: str,
    effort: str,
    max_tokens: int,
) -> list[Call]:
    """One call a list, more only past ``CHUNK_LIMIT`` lines; a list with no judged line makes none."""
    story = "\n".join(f"{index}. {sentence}" for index, sentence in enumerate(sentences))
    built = []
    for section, short in (("inclusion", "inc"), ("exclusion", "exc")):
        for number, positions in enumerate(chunks(trial, section), start=1):
            values = {
                "title": roles.evened(title),
                "conditions": "; ".join(roles.evened(c) for c in conditions),
                "story": story,
                "outline": outline(trial, section),
                "positions": ", ".join(str(p) for p in positions),
            }
            request = body(
                model=model,
                effort=effort,
                max_tokens=max_tokens,
                system=prompt.files[_SYSTEM[JUDGMENT][section]],
                user=fill(prompt.files["user.txt"], values, JUDGMENT),
                schema=judgment_schema(section),
            )
            built.append(
                Call(
                    f"j-{trial.nct_id}-{short}-{number}",
                    JUDGMENT,
                    trial.nct_id,
                    section,
                    positions,
                    request,
                )
            )
    return built


# --- the explanation request --------------------------------------------------------------


def above(trial: roles.Trial, line: roles.Line) -> list[str]:
    """The line's headings, then its lead-ins, outermost first, spaces evened out."""
    return [roles.evened(h) for h in line.headings] + [
        roles.evened(trial.line(position).text) for position in line.lead_ins
    ]


def explanation_call(
    *,
    trial: roles.Trial,
    line: roles.Line,
    label: str,
    cited: Sequence[str],
    timing: bool,
    option: bool,
    story: Sequence[str],
    prompt: Prompt,
    model: str,
    effort: str,
    max_tokens: int,
    cache: bool = False,
) -> Call:
    """One line's explanation. It is given the story, and never the judgment's ``reason``."""
    if label not in SITE_LABELS:
        raise RequestError(
            f"{trial.nct_id} position {line.position}: {label!r} is not a site label"
        )
    if line.section is None or line.section not in MODEL_LABELS:
        raise RequestError(f"{trial.nct_id} position {line.position}: is on neither list")
    over = above(trial, line)
    values = {
        "list": line.section,
        "above": "\n".join(over) if over else "(nothing)",
        "line": roles.evened(line.text),
        "label": label,
        "sentences": "\n".join(cited) if cited else "(none)",
        "timing": "yes" if timing else "no",
        "option": "yes" if option else "no",
        "note": NOTES.get(line.role or "", NO_NOTE),
        "first_sentence": story[0],
        "story": "\n".join(story),
    }
    request = body(
        model=model,
        effort=effort,
        max_tokens=max_tokens,
        system=prompt.files[_SYSTEM[EXPLANATION][""]],
        user=fill(prompt.files["user.txt"], values, EXPLANATION),
        schema=explanation_schema(),
        cache=cache,
    )
    return Call(
        f"e-{trial.nct_id}-{line.position}",
        EXPLANATION,
        trial.nct_id,
        line.section,
        (line.position,),
        request,
    )
