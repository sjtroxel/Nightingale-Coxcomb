"""``demo/settings.toml``: each story's search, the names of its cancer, its age, and the two seeds (§8.1).

Every key is required and no other key is accepted, so a misspelled one cannot be read as a default.
"""

from __future__ import annotations

import datetime
import re
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from nightingale_coxcomb.demo import DEMO_DIR, DemoError

SETTINGS = DEMO_DIR / "settings.toml"
SCHEMA_VERSION = 1

STORY_ID = re.compile(r"[a-z]+")
_ISO_DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")

_TOP_KEYS = ("schema_version", "sample_seed", "splitter_seed", "age_reference_date", "story")
_NAME = re.compile(r"[a-z0-9]+(?: [a-z0-9]+)*")  # as ``hard_rules.plain`` writes a text
_EXACT = re.compile(r"\S(?:.*\S)?")
_NCT_ID = re.compile(r"NCT[0-9]{8}")

_STRING_KEYS = ("query_cond", "display_name", "region")
_STORY_KEYS = ("id", *_STRING_KEYS, "names", "exact", "development", "age_years", "age_months")


class SettingsError(DemoError):
    """The settings file is missing or malformed."""


@dataclass(frozen=True)
class Story:
    id: str
    query_cond: str
    names: tuple[str, ...]  # how a trial can name the cancer
    exact: tuple[str, ...]  # names that count only as a whole condition or keyword, as written
    development: tuple[str, ...]  # trials the prompts were developed on: never drawn
    display_name: str
    region: str
    age_years: int
    age_months: int


@dataclass(frozen=True)
class Settings:
    sample_seed: int
    splitter_seed: int
    age_reference_date: datetime.date
    stories: tuple[Story, ...]  # in id order

    def story(self, story_id: str) -> Story:
        for story in self.stories:
            if story.id == story_id:
                return story
        raise SettingsError(
            f"no story {story_id!r} in the settings; there are: "
            f"{', '.join(story.id for story in self.stories)}"
        )


def _keys(table: dict[str, Any], wanted: tuple[str, ...], where: str) -> None:
    missing = [key for key in wanted if key not in table]
    if missing:
        raise SettingsError(f"{where}: missing `{missing[0]}`")
    extra = sorted(set(table) - set(wanted))
    if extra:
        raise SettingsError(f"{where}: unknown key `{extra[0]}`")


def _integer(table: dict[str, Any], key: str, where: str) -> int:
    value = table[key]
    if isinstance(value, bool) or not isinstance(value, int):
        raise SettingsError(f"{where}: `{key}` must be an integer")
    return value


def _string(table: dict[str, Any], key: str, where: str) -> str:
    value = table[key]
    if not isinstance(value, str) or not value.strip():
        raise SettingsError(f"{where}: `{key}` must be a non-empty string")
    return value


def _strings(
    table: dict[str, Any], key: str, shape: re.Pattern[str], where: str, *, empty: bool = False
) -> tuple[str, ...]:
    value = table[key]
    if not isinstance(value, list) or not (value or empty):
        wanted = "a list" if empty else "a list with something in it"
        raise SettingsError(f"{where}: `{key}` must be {wanted}")
    if not all(isinstance(item, str) and shape.fullmatch(item) for item in value):
        raise SettingsError(f"{where}: `{key}` holds something that is not of the form it needs")
    if len(set(value)) != len(value):
        raise SettingsError(f"{where}: `{key}` holds something twice")
    return tuple(value)


def _story(table: Any, number: int) -> Story:
    where = f"[[story]] #{number}"
    if not isinstance(table, dict):
        raise SettingsError(f"{where}: not a table")
    _keys(table, _STORY_KEYS, where)
    story_id = _string(table, "id", where)
    if not STORY_ID.fullmatch(story_id):
        raise SettingsError(f"{where}: `id` must be lowercase letters a-z")
    where = f"story {story_id}"
    texts = {key: _string(table, key, where) for key in _STRING_KEYS}
    years = _integer(table, "age_years", where)
    months = _integer(table, "age_months", where)
    if years < 0:
        raise SettingsError(f"{where}: `age_years` must not be negative")
    if not 0 <= months <= 11:
        raise SettingsError(f"{where}: `age_months` must be 0 to 11")
    return Story(
        id=story_id,
        names=_strings(table, "names", _NAME, where),
        exact=_strings(table, "exact", _EXACT, where, empty=True),
        development=_strings(table, "development", _NCT_ID, where),
        age_years=years,
        age_months=months,
        **texts,
    )


def parse_settings(text: str) -> Settings:
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        raise SettingsError(f"the settings are not valid TOML: {error}") from error
    where = "settings"
    _keys(data, _TOP_KEYS, where)
    if _integer(data, "schema_version", where) != SCHEMA_VERSION:
        raise SettingsError(f"{where}: `schema_version` must be {SCHEMA_VERSION}")
    seeds = {key: _integer(data, key, where) for key in ("sample_seed", "splitter_seed")}
    for key, seed in seeds.items():
        if seed <= 0:
            raise SettingsError(f"{where}: `{key}` must be positive")
    written = _string(data, "age_reference_date", where)
    bad_date = f"{where}: `age_reference_date` must be a date as YYYY-MM-DD"
    if not _ISO_DATE.fullmatch(written):
        raise SettingsError(bad_date)
    try:
        reference = datetime.date.fromisoformat(written)
    except ValueError as error:
        raise SettingsError(bad_date) from error
    tables = data["story"]
    if not isinstance(tables, list) or not tables:
        raise SettingsError(f"{where}: `story` must be one or more [[story]] tables")
    stories = [_story(table, number) for number, table in enumerate(tables, start=1)]
    ids = [story.id for story in stories]
    repeated = sorted({story_id for story_id in ids if ids.count(story_id) > 1})
    if repeated:
        raise SettingsError(f"{where}: the story id `{repeated[0]}` appears twice")
    return Settings(
        sample_seed=seeds["sample_seed"],
        splitter_seed=seeds["splitter_seed"],
        age_reference_date=reference,
        stories=tuple(sorted(stories, key=lambda story: story.id)),
    )


def load_settings(path: Path = SETTINGS) -> Settings:
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise SettingsError(f"cannot read {path} ({type(error).__name__})") from error
    return parse_settings(text)
