"""The price file as it was read on 2026-12-10, before Sonnet 5.6 was added to the real one on 2026-12-28.

The benchmark's tests run on fixed days in December, and the loader refuses a file read after "today". So they
read this copy, and ``test_prices.py`` alone holds the real file to what Anthropic's page said.
"""

from __future__ import annotations

from pathlib import Path

PATH = Path(__file__).with_name("prices-2026-12-10.toml")
