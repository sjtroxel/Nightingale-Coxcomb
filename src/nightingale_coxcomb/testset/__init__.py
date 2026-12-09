"""The test set's builders: files the lock hashes are made here, and the instrument never imports this code.

Phase 2 builds the test set (the label file's 53 patients, each against the trials NIH's physicians
labeled), aligns the label file's criteria to NIH's numbered ones, and keeps the records that let a
stranger rebuild all of it. Those are *build tools*: they read test-set inputs (the patients' notes, the
criterion texts, the trials), write versioned, write-once files under ``benchmark/testset/``, and are never
part of a run.

**The boundary** (``tests/test_architecture.py`` keeps it):

- ``run/`` and ``instrument/`` never import this package. What decides a figure stays in ``instrument/``,
  which Phase 2.5's lock freezes as code; what this package makes is frozen as files, by their hashes.
- ``run/`` never opens ``benchmark/testset/``: no runner command can read a test prompt.
- Only ``notes.py`` and ``criteria.py`` (and ``instrument/labels.py``) import pyarrow, and only
  ``instrument/labels.py`` names a label column. ``notes.py`` and ``criteria.py`` ask the label file for
  their own columns and no others, so no answer key reaches a record, a log line or an error message.
- ``trial_info.py`` and ``sources.py`` are standard library only.

Nothing here sends anything to any model (``planning/05`` §2).
"""
