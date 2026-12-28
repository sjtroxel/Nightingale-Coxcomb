"""``finder/cancers.py``: the committed list reads, and a malformed one is refused."""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

import pytest

from nightingale_coxcomb.demo.settings import load_settings
from nightingale_coxcomb.finder import cancers

WRITTEN = cancers.CANCERS.read_text(encoding="utf-8")


def changed(change: Callable[[dict[str, Any]], object]) -> str:
    data = json.loads(WRITTEN)
    change(data)
    return json.dumps(data)


def test_the_committed_list() -> None:
    listed = cancers.load_cancers()
    assert len(listed.cancers) == 34
    assert [group.id for group in listed.groups] == [
        "blood",
        "lymphoma",
        "brain",
        "bone-soft",
        "solid",
    ]
    assert listed.group_of(listed.cancers[0]).id == "blood"
    names = [cancer.name for cancer in listed.cancers]
    assert len(set(names)) == len(names)
    assert [cancer.id for cancer in listed.cancers if cancer.nci is None] == ["choroid"]


def test_the_stories_cancers_are_named_as_on_the_story_pages() -> None:
    listed = {cancer.id: cancer for cancer in cancers.load_cancers().cancers}
    for story in load_settings().stories:
        assert set(story.names) == set(listed[story.id].names)
        assert story.exact == listed[story.id].exact


@pytest.mark.parametrize(
    ("change", "says"),
    [
        (lambda d: d.update(extra=1), "the list: needs exactly the keys"),
        (lambda d: d.update(schema_version=2), "`schema_version` must be 1"),
        (lambda d: d["cancers"][0].pop("exact"), "cancers #1: needs exactly the keys"),
        (lambda d: d["cancers"][0].update(group="none"), "cancer all: no group `none`"),
        (lambda d: d["cancers"][0].update(id="ALL"), "the id `ALL` must be lowercase"),
        (lambda d: d["cancers"][1].update(id="all"), "an id is there twice"),
        (lambda d: d["cancers"][0].update(names=[]), "`names`: must be a list with something"),
        (lambda d: d["cancers"][0].update(names=["B-ALL"]), "`B-ALL` is not written as the rule"),
        (lambda d: d["cancers"][0].update(names=["b all", "b all"]), "holds something twice"),
        (lambda d: d["cancers"][0].update(exact=[" ALL"]), "no space at its ends"),
        (lambda d: d["cancers"][0].update(search=""), "`search`: must be a non-empty string"),
        (lambda d: d["cancers"][0].update(nci="https://example.org"), "`nci` must be a page under"),
        (lambda d: d["groups"].append({**d["groups"][0], "id": "new"}), "group new: has no cancer"),
        (lambda d: d.update(groups=[]), "`groups` must be a list with something in it"),
    ],
)
def test_each_refusal(change: Callable[[dict[str, Any]], object], says: str) -> None:
    with pytest.raises(cancers.CancersError, match=says):
        cancers.parse_cancers(changed(change))


def test_bad_json_and_a_missing_file_are_refused(tmp_path: Any) -> None:
    with pytest.raises(cancers.CancersError, match="not JSON"):
        cancers.parse_cancers("{")
    with pytest.raises(cancers.CancersError, match="cannot read"):
        cancers.load_cancers(tmp_path / "none.json")
