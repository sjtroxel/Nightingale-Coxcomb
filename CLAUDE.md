# CLAUDE.md — Nightingale Coxcomb

Operating manual for AI coding agents in this repo. Read this first. **Then read `docs/KNOWN-GAPS.md`'s START
HERE block**, which says where the build is and what is next; it narrows every older doc. The design is
`docs/planning/00`-`09`, which is **closed** (2026-12-03): do not add numbered planning docs. Start with `09`.

## What this is

Two halves, one pipeline. **A measurement:** five model setups (Opus, Sonnet and Haiku 5.5 through the Batch API; a
small open-weights model on his laptop through Ollama; the same model fine-tuned on a larger open model's answers)
scored on NIH's TrialGPT benchmark (1,013 physician-labeled patient-criterion judgments, before alignment exclusions), with intervals, cost and
time per judgment. **A demo for families:** made-up childhood-cancer patient stories read against real recruiting
trials from ClinicalTrials.gov, every rule shown in the trial's own words and explained in plain language. Python
with `uv`, a static Vite + React + TypeScript site on Vercel, no AWS. **Since 2026-12-27 (his), v1.0 also lets a family use it for their own child:** a trial finder that runs in the reader's browser (Phase 6.5)
and a place to put in their own situation (Phase 6.6, the only server function). The four stories are worked examples.

**The project measures; it does not argue.** If the free model is far behind, or the fine-tune does not help, that
ships (`docs/planning/00` §4, principle 6). Push back when the work starts arguing a conclusion.

## Rule zero: the reader may be a frightened parent

The site **informs; it never decides** (`00` §4, principle 1). Never write "eligible", "qualifies", "can enroll",
"cure", "breakthrough" or battle words into anything a family reads; the full list and the replacements are
`docs/planning/06` §4.1. Every rule of every trial is always shown, in the trial's own text (`08` H1). A story's
silence is never shown as reassurance (`06` §4.2). **No label, and no sentence written by a model, about a real child** (his, 2026-12-27; Phase 6.6's scope doc, findings 1-3). Nobody's real
situation is ever used as test data. **Flag medical wording** in anything bound for the site, with a
neutral alternative.

## The order of operations (the benchmark's one-way door)

**No arm sees a test patient (the SIGIR set) before `docs/planning/07` is filled in and tagged `eval-v1`**
(`05` §2). A score seen early cannot be unseen.

- The walking skeleton, the bake-off, the pilot and all development use **TREC 2021 patients only**.
- The tag freezes the instrument (request builder, parser, scorer, interval code); official runs are accepted from
  any commit whose frozen files match the lock, official scoring runs from a checkout of the tag, and the runner
  refuses either when a hash does not match (`07` §14, as patched 2026-12-06).

## The other one-way doors (`docs/planning/05` §3.1)

- **Test patients are never training data.** **No Claude output is ever training data** (Anthropic's Commercial
  Terms D.4; the teacher is an open-weights model, `04` §2.1).
- Raw responses saved before parsing, write-once, with provenance. Prompts are versioned files, never edited in
  place, hashed. Inputs pinned with checksums.
- Both local arms come from the publisher's weights through one export path (`05` §4.5; its Phase 2 fallback, `09`
  F4).
- No secret in the public repo, ever. The API key lives only in his local environment. Phase 6.6's live key is a separate one, in its own workspace with a monthly maximum, kept in Vercel's settings.

## How the work is done

- **Three layers per phase** (`05` §5, the `start-a-phase` skill): a scope doc (what and why, approved on its own);
  an IMPLEMENTATION doc (how, and what is deliberately not in the phase) approved **immediately before** that phase
  is built, then kept as the as-built record with `[done]` markers; a short plain-English explanation written as
  the phase goes. Phase 0's two docs first; then **every other phase's scope doc before any Phase 1 code**; then the
  calendar check (`05` §5.1).
- **Planning is closed.** A design change is a **dated patch** to the planning doc it belongs in, noted in that
  doc's status line, or it is phase work.
- **`docs/KNOWN-GAPS.md` is newest-first and governs** when it and an older doc disagree.
- **`make check` before every commit** once Phase 0 builds it; it runs exactly what CI runs. He hates red checks.
- **Never run `git commit`, `git push` or `git tag`.** Provide the command; he runs it (`.claude/settings.json`
  denies them). Short one-line messages (`phase N: ...`), **no AI attribution, no `Co-Authored-By`**.
- **One terminal command at a time**, and say exactly what output to look for.
- **Verify against the repo, not memory.** A grep miss is not proof of absence.
- **Verify time-sensitive facts live**: prices, model IDs and availability, licenses, library behavior.
- **Before recommending a change to process, tooling or eval freezing, check it against how Horizon Compact and
  Musical Mycelium actually ran** (`~/horizon-compact`, `~/musical-mycelium`), not only against these docs (`08` §8).
- **No new emoji** in code, docs or commit messages.

## Working rules (`docs/planning/00` §10)

- **Public prose is his.** README, launch post, site copy, the patient stories, taglines and the repo description
  are his words. Claude interviews, outlines and critiques line by line, and does not hand over finished public
  prose unless he asks on that pass. When handing over any prose a reader would take as his, say so in one line
  (Claude's text carries an invisible watermark that only rewording removes).
- **Teach by building.** Local inference, quantization, LoRA, distillation and paired tests are new to him: explain
  each piece in plain words when it is first built, with a short check.
- **Model choice:** Opus for scoping, design review and stuck debugging; Sonnet for routine implementation,
  especially when usage limits are tight. Remind him occasionally.

## Cost and safety

- **$30 hard limit for v1, re-plan at $15 spent**, every provider counted together in one committed ledger
  (`03` §4.1). Caps per line in `03` §4.
- **No paid call without the runner's checks and his typed yes:** a projection against the line's cap, the true
  worst case against the Anthropic balance, arms one at a time, cheapest first (`03` §4.1, `09` F1). The Anthropic
  balance is never topped up past the $30 less the other providers' caps (about $19.78).
- **The Anthropic balance is shared with his other projects' keys**; this project uses a key of its own, and the
  ledger records the balance on its first day (`09` F6).
- **A rented GPU is shut down the moment its job ends**; the provider is prepaid only (`04` §2.5).
- **Paid reasoning-model calls (OpenRouter reviews):** split the reasoning budget from the answer, make a test call
  first, quote the worst case (`08` §6).

## Memory

This repo shares one Claude memory store with `job-search-headquarters` through a symlink. Its sub-index is
`INDEX-nightingale-coxcomb.md`. Tell him out loud what you save.
