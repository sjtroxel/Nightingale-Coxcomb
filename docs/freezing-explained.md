# Freezing the measurement, explained

Written 2026-12-14, on tag day, at the close of Phase 2.5. Why the settings were fixed before any model saw a test
patient, what the pilot was allowed to see, what each of the four pieces made on tag day proves, and what was
deliberately left unfrozen. Every value is from `docs/phases/evidence/phase-2.5/tag-record.md` or `benchmark/lock.json`.
The as-built record is `docs/phases/phase-2.5-pilot-and-tag-IMPLEMENTATION.md`.

## Why freeze at all: forking paths

A measurement has dozens of small choices: how much each model may think, how long a reply may be, what counts as a
correct answer, which judgments are left out, how the interval is computed. Each one is defensible either way. If they
are made after the scores are seen, every choice can lean, a little and without anyone meaning it, toward the result
that looks best, and a dozen small leans add up to a result that was chosen, not measured. Statisticians call this the
garden of forking paths. The cure is order: **make every choice, write it down, fix it so it cannot quietly move, and
only then look.** That is what `eval-v1` is. Before it, no arm saw a test patient (the SIGIR set); after it, the
choices cannot change without a dated entry in the spec's deviations section and every arm re-scored.

## What the pilot was allowed to see

Some choices cannot be made blind. How much thinking room a model needs depends on how the model behaves, so
something had to be run first. The pilot ran **30 calls on TREC 2021 patients only**, the development set, never a
test patient. And the rules that turned the pilot's numbers into settings were **committed as code before it ran**:
the three rules went in on 2026-12-10 at 8:29 AM (`08142ac`), and the pilot ran the next morning (`7f566d0`, 12/11).
So when the numbers came back, the rule picked effort `high` and `max_tokens` 6,000; nobody looked at the numbers and
then decided what rule would have been sensible. A rule written after the data has the same problem as a choice made
after the data.

## The four pieces, and what each proves

A git tag alone is a name on a commit. On tag day it got four kinds of backing, each proving something the others do
not.

1. **The lock (`benchmark/lock.json`): which bytes.** It holds the SHA-256 of every frozen file: the spec (`07`), the
   prompt files, the test set, the alignment map, the exclusion list, the settings file, the input manifest, and the
   instrument's code (the request builder, the parser, the scorer, the interval code, the label reader). 29 files in
   all. The runner hashes them again before any official run and refuses if one byte differs. That was tried on tag
   day: one letter changed to upper case in each of five frozen files, in turn, and each time the gate refused and sent
   nothing. Without the lock, the tag says which commit, but not whether the files a run actually used were that
   commit's.
2. **The ruleset (GitHub, `eval tags`): the tag was not moved.** A git tag can be deleted and remade on another
   commit, and a reader would never know. The ruleset makes GitHub refuse to update, delete or force-push any `eval-*`
   tag, with no one on the bypass list. It is a guard, not proof: the repository's owner can delete the ruleset.
3. **The archive (Software Heritage): an outside party saw it.** Software Heritage is a public archive of source code
   that keeps what it collects. At 14:42 UTC on 2026-12-14 it copied this repository and recorded that `eval-v1`
   pointed to the tag object `d3d1e09d...` and through it to the commit `948d16dc...`
   (snapshot `swh:1:snp:a8e0f151...`). Nobody in this project can change that record. If the tag were ever moved, the
   archive would still show where it was on that date. This is the piece that makes "decided before looking" checkable
   by a stranger.
4. **The release (GitHub): a public pointer.** It proves nothing the other three do not. It is where a reader finds
   the tag without knowing git.

## What is deliberately not frozen, and why that is safe

The lock does **not** freeze the run code: the code that calls a model, polls a Batch, retries a dropped connection
and stores the reply. Freezing it would mean a network bug found mid-run forces a new tag. Leaving it out is safe
because of how the pieces fit:

- **Run code cannot choose an answer.** It sends a request the frozen request builder made, and saves what comes back.
- **Every raw reply is saved before anything parses it,** write-once, with its commit and the lock's hash. So a reply
  can always be re-read.
- **The parsing and scoring are frozen,** and official scoring runs only from a checkout of the tag. Whatever the run
  code did, the answer is read by the same code that was fixed in advance.
- **A fix to run code after the tag is logged** in the spec's deviations section with its effect on the runs.

`uv.lock` (the exact library versions) is recorded in the lock but not checked: closing this phase bumps the version
number, which changes that file.

**What freezing cannot do.** A model behind the same ID could change on the provider's side. Tag day recorded the
Models API's entry for each Claude ID (all `active`, none deprecated or retiring), and every reply records the model
that answered, so a change would at least be visible. And the frozen settings are only as good as the choices in
them: the tag stops them moving, not being wrong. That is what the pilot, the outside review and the spec's own
caveats were for.

## A short check

1. Effort `high` and `medium` both passed the pilot's tests. Why did it matter that the rule choosing between them
   was committed the day before the pilot ran, and not written once the numbers were in?
2. After the tag, someone fixes a real bug in `instrument/parser.py` and starts an official run. What happens? What
   does the spec require for that fix to be allowed?
3. The ruleset and the archive both protect the tag. What does the archive prove that the ruleset cannot?
4. A bug turns up in the Batch polling code mid-run. Why can it be fixed without a new tag, when a parser fix cannot?
