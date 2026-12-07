"""The instrument: what turns the benchmark's inputs into requests, and replies into answers.

The request builder, the sentence splitter and the parser live here and nowhere else, so Phase 2.5's lock can
hash exactly this folder (Phase 1 scope doc amendment item 2). Nothing here may import ``run/``
(``tests/test_architecture.py``), so the lock's hash never depends on run code.
"""
