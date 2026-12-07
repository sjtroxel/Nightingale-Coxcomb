"""The run path: records, the write-once store, the backends and the runner (Phase 1).

Nothing here is hashed by Phase 2.5's lock; the instrument lives in ``instrument/`` and may not import this
package (``tests/test_architecture.py``). Only ``run/backends.py`` may import ``anthropic``.
"""
