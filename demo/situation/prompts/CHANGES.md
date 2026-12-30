# The situation box's prompt, version by version

A prompt is never edited in place: a change is a new folder, with a line here saying why. Written by Claude (Opus), developed only
on Phase 5's eight development trials and the eight made-up situations of `cases/development.json` (Phase 6.6 IMPLEMENTATION doc §7
and §10).

| Version | Date | Why |
|---|---|---|
| `pair-v1` | 2026-12-30 | The first. "About" means the sentence and the rule speak of the same thing, whichever way it points; it is never asked whether a rule is met. From the demo's `judgment-v5`: what is left out is unknown, the child's own cancer is not another cancer, and a rule for a donor or a parent is about that person. New: a rule on the patient is not about a sentence on a brother or sister, feelings and family life are about no rule, any language will do, and an order in a sentence is a sentence like the others |
| `pair-v2` | 2026-12-30 | From `dev-1` (32 replies, every miss and every pair outside the keys read by Opus). A brother's epilepsy stood beside a rule on the patient's seizures at both effort levels, though `pair-v1` forbade it in one sentence, so who the patient is now comes first. Rules for another kind of leukemia, or for a cancer that came back, had got no sentence where the story says which kind it is and that it was just found; the rule on groups is now spelled out. *The round's largest fault was not the prompt's:* the model took the trial's own "4." for our rule 4, so `request.ts` leaves the trials' own numbers out (its form 2). A sentence on two children who may both be patients was drafted and taken out again before any run, because it came from knowing a case of set B |
