"""Download the scene's borrowed files into cache/assets, and prove each is the exact file assets.toml names.

Every file is pinned by size and SHA-256 (trusted on first use, 2026-12-24). A file already present is
checked, never downloaded over. Standard library only. Run: python web/scene/fetch.py
"""

from __future__ import annotations

import hashlib
import sys
import tomllib
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).parent
ASSETS = HERE / "cache" / "assets"


def matches(data: bytes, entry: dict[str, object]) -> bool:
    return len(data) == entry["bytes"] and hashlib.sha256(data).hexdigest() == entry["sha256"]


def get(entry: dict[str, object]) -> str | None:
    """Fetch or check one file; return what went wrong, if anything did."""
    path = (ASSETS / str(entry["path"])).resolve()
    if not path.is_relative_to(ASSETS.resolve()):
        return f"{entry['path']}: outside the assets folder"
    if path.exists():
        return None if matches(path.read_bytes(), entry) else f"{entry['path']}: changed on disk"
    request = urllib.request.Request(str(entry["url"]), headers={"User-Agent": "scene-fetch/1.0"})
    with urllib.request.urlopen(request, timeout=90) as reply:
        data = reply.read()
    if not matches(data, entry):
        return f"{entry['path']}: the download is not the pinned file"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return None


def main() -> int:
    entries = tomllib.loads((HERE / "assets.toml").read_text())["file"]
    with ThreadPoolExecutor(8) as pool:
        wrong = [problem for problem in pool.map(get, entries) if problem]
    print("\n".join(wrong) or f"scene: {len(entries)} files present and as pinned")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
