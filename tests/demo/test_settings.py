from __future__ import annotations

import datetime
from pathlib import Path

import pytest

from nightingale_coxcomb.demo import settings as demo_settings
from tests.demo.builders import SETTINGS_FILE, real_settings

WRITTEN = SETTINGS_FILE.read_text(encoding="utf-8")


def test_the_committed_settings_are_the_docs_values() -> None:
    settings = real_settings()
    assert (settings.sample_seed, settings.splitter_seed) == (20261221, 20261222)
    assert settings.age_reference_date == datetime.date(2026, 12, 21)
    assert [
        (s.id, s.query_cond, s.display_name, s.age_years, s.age_months, s.region)
        for s in settings.stories
    ] == [
        ("all", "acute lymphoblastic leukemia", "acute lymphoblastic leukemia", 4, 5, "the Midwest"),
        ("medullo", "medulloblastoma", "medulloblastoma", 9, 2, "the South"),
        ("nb", "neuroblastoma", "neuroblastoma", 6, 10, "the West"),
        ("osteo", "osteosarcoma", "osteosarcoma", 15, 7, "the Northeast"),
    ]  # fmt: skip


def test_stories_come_back_in_id_order_whatever_the_file_order() -> None:
    head, *tables = WRITTEN.split("[[story]]")
    reordered = head + "".join("[[story]]" + table + "\n" for table in reversed(tables))
    parsed = demo_settings.parse_settings(reordered)
    assert [story.id for story in parsed.stories] == ["all", "medullo", "nb", "osteo"]


@pytest.mark.parametrize(
    ("old", "new", "says"),
    [
        ("schema_version = 1\n", "", "missing `schema_version`"),
        ("schema_version = 1", "schema_version = 2", "`schema_version` must be 1"),
        ("sample_seed = 20261221\n", "", "missing `sample_seed`"),
        ("sample_seed = 20261221", "sample_seed = 0", "`sample_seed` must be positive"),
        ("sample_seed = 20261221", "sample_seed = -4", "`sample_seed` must be positive"),
        (
            "splitter_seed = 20261222",
            'splitter_seed = "20261222"',
            "`splitter_seed` must be an integer",
        ),
        ("splitter_seed = 20261222", "splitter_seed = true", "`splitter_seed` must be an integer"),
        ("sample_seed = 20261221", "sample_seed = 1\nextra = 2", "unknown key `extra`"),
        ('"2026-12-21"', '"21 December 2026"', "YYYY-MM-DD"),
        ('"2026-12-21"', '"2026-02-30"', "YYYY-MM-DD"),
        ('"2026-12-21"', "2026-12-21", "`age_reference_date` must be a non-empty string"),
        ('region = "the South"\n', "", "story medullo: missing `region`|missing `region`"),
        ('region = "the South"', 'region = "the South"\nzip = "x"', "unknown key `zip`"),
        (
            'region = "the South"',
            "region = 5",
            "story medullo: `region` must be a non-empty string",
        ),
        ('region = "the South"', 'region = " "', "`region` must be a non-empty string"),
        ('id = "nb"', 'id = "NB"', "`id` must be lowercase letters"),
        ('id = "nb"', 'id = "../x"', "`id` must be lowercase letters"),
        ('id = "nb"', 'id = "all"', "`all` appears twice"),
        (
            'names = ["neuroblastoma"',
            'names = ["Neuroblastoma"',
            "`names` holds something that is not",
        ),
        (
            'names = ["neuroblastoma", "neuroblastomas"]',
            'names = ["neuroblastoma", "neuroblastoma"]',
            "`names` holds something twice",
        ),
        ('names = ["neuroblastoma", "neuroblastomas"]', "names = []", "`names` must be a list"),
        ('exact = ["ALL"]', "", "missing `exact`"),
        ('exact = ["ALL"]', 'exact = "ALL"', "`exact` must be a list"),
        ('exact = ["ALL"]', 'exact = [" ALL"]', "`exact` holds something that is not"),
        ('"NCT01109394"', '"NCT1"', "`development` holds something that is not of the form"),
        ("age_months = 10", "age_months = 12", "`age_months` must be 0 to 11"),
        ("age_months = 10", "age_months = -1", "`age_months` must be 0 to 11"),
        ("age_years = 6", "age_years = -1", "`age_years` must not be negative"),
        ("age_years = 6", "age_years = 6.5", "`age_years` must be an integer"),
    ],
)
def test_each_refusal(old: str, new: str, says: str) -> None:
    assert old in WRITTEN
    with pytest.raises(demo_settings.SettingsError, match=says):
        demo_settings.parse_settings(WRITTEN.replace(old, new, 1))


def test_bad_toml_no_stories_and_a_missing_file_are_refused(tmp_path: Path) -> None:
    with pytest.raises(demo_settings.SettingsError, match="not valid TOML"):
        demo_settings.parse_settings("schema_version = ")
    head = WRITTEN.split("[[story]]")[0]
    with pytest.raises(demo_settings.SettingsError, match="missing `story`"):
        demo_settings.parse_settings(head)
    with pytest.raises(demo_settings.SettingsError, match="one or more"):
        demo_settings.parse_settings(head + "story = []\n")
    with pytest.raises(demo_settings.SettingsError, match="cannot read"):
        demo_settings.load_settings(tmp_path / "none.toml")


def test_an_unknown_story_id_is_refused_by_name() -> None:
    with pytest.raises(demo_settings.SettingsError, match="no story 'zz'"):
        real_settings().story("zz")
