# Brief: an independent review of a filled evaluation spec, before it is frozen

You are reviewing the evaluation spec of a solo engineer's benchmark project. It was written by a different AI
model (Claude Opus 5.5) with the engineer, who approved it. You are from a different vendor, so you should not
share that model's blind spots. Find what it missed. Agreement is useless unless you say why a likely attack fails.

Soon after this review, these files are hashed and tagged `eval-v1`. After the tag, no value can change without a
public, logged deviation, and only then does any model see a test patient. This is the last cheap moment to find a
flaw.

## The project in brief

Five model setups (Claude Haiku, Sonnet and Opus 5.5 through a batch API; Qwen3.5-4B, an open-weights model, on a
laptop through Ollama; later the same model fine-tuned) are scored on NIH's TrialGPT criterion-level benchmark
(patient-criterion judgments labeled by physicians), with patient-clustered intervals, cost and time per judgment.
The budget is $30 in all. The project measures; it does not argue for a result.

## What you are given

1. `07-EVAL-SPEC.md`, the spec, filled with values from a pilot and a bake-off.
2. `eval-v1.toml`, the settings file the runner reads.
3. `pilot-summary.md`, the pilot that chose the Claude settings by rules committed before it ran (development
   patients only).
4. An outline of the analysis code: each module's first docstring paragraph.

Withheld on purpose: the test set, every model reply, the answer key.

**One fact the files do not carry:** in the local model's proof run (temperature 0, thinking off, reply cap
8,192), the proof call, a 21-criterion development call whose prompt ties the longest test prompt in length, ran to
the cap: 8,192 output tokens, done reason "length", on two Ollama versions. The bake-off's longest local reply was
3,144 tokens. Under §6.1, such a reply on a test call is "cut off" and wrong for every criterion in it.

## Your training cutoff is older than these files

They are dated December 2026 and name models, prices and versions newer than you may know. Do not correct a dated,
sourced fact from memory. Say "I cannot verify this" and why it looks wrong. Spend your effort on reasoning and
consistency, where your knowledge does not go stale.

## What to check, in priority order

1. **Where could a result be bent after the fact?** Any value, rule or analysis choice the tag leaves open: a
   threshold, an exclusion, a tie-break, a retry, an interval method, which comparison gets reported. For each, how
   a motivated author could use it, and the fix that closes it now.
2. **Where do the settings and the evidence disagree?** Check each value in §5 and `eval-v1.toml` against the run
   it cites. Include the local reply cap above. Also: Sonnet 5.5 did not think on any pilot reply, at either effort
   level. Does one effort setting mean a comparable thing across the three Claude arms, and does the spec say how
   that is reported?
3. **What would a hostile methodologist attack first?** §2.1 (the physicians labeled with GPT-4's answers in view)
   and §2.2 (contamination); the clustered bootstrap and the three comparisons fixed in advance (§7); the parsing and
   failure rules (§6); the run counts (§9). Show arithmetic when you claim something does not follow.
4. **Overclaiming.** Any planned claim (§13, §17) the data could not support, or one reachable by construction.
5. **Contradictions** within `07`, or between `07` and the settings file. `07` carries dated patches: a
   struck-through value is history, not a contradiction.

## What not to do

- Do not redesign the project or relitigate decisions marked as the engineer's (§15) unless you show a concrete way
  one fails; then say it once.
- Do not pad. Five sharp findings beat twenty soft ones.
- Keep the answer under 2,000 words. It has a hard length limit, and a cut-off answer is discarded.

## Output (Markdown)

1. **Verdict:** one paragraph. Is this safe to freeze, and what is the single biggest risk?
2. **Findings, most severe first.** Each: a title; severity HIGH, MEDIUM or LOW; the section; what is wrong; a
   concrete failure scenario; a specific fix, or "no change, because...".
3. **Facts I could not verify,** each with why it looked off.
4. **What I deliberately did not recommend.**
