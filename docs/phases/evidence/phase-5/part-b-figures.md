# Phase 5 Part B: the published figures

From `demo/figures.json`, which `make demo-check` counts again from the saved replies and compares. **None of
these is an accuracy.** The demo has no answer key. What the models' reads found, and how each was tested, is
in the Part B IMPLEMENTATION doc §18c to §18g.

Counted over the trials the site shows, from `build-1`. *Changed 2026-12-27:* the draw was
corrected (Phase 6.5 IMPLEMENTATION doc, D6). The first draw's own counts are in the Part B doc §18.

| Figure | Value |
|---|---|
| Rules and lead-ins in the 25 records | 816 |
| Of them, by role | against_list: 7; introduction: 76; none: 1; note: 26; requirement: 47; rule: 656; unclear: 3 |
| Judged by the model / settled in code | 703 / 10 |
| Quote check: the rule quoted back word for word, of those that came back | 687 of 694 (99.0%) |
| Judgments that passed every check | 687 of 703 (97.7%) |
| Judgments that failed, by check | position: 9; quote: 7 |
| Evidence check: "nothing in the way" labels that cite a sentence | 54 of 54 (100.0%) |
| Labels the evidence rule changed, by what they were | none |
| Label-match check: the explanation carries its judgment's label | 697 of 697 (100.0%) |
| Explanations that passed every check | 696 of 697 (99.9%) |
| Explanations that failed, by check | never word: 1 |
| Taken off by the models' reads | a read found the label wrong: 19; a read found the explanation wrong: 30 |
| **Explanations a page can show** | **647 of 697 (92.8%)** |
| Explanations each model read | Claude Opus 5.6: 696; GPT-6.2 Sol: 696; Gemini 4 Hydrogen: 160 |
| **Explanations shown that a person read** | **0 of 647** |
| Flesch-Kincaid grade, each explanation shown | 1.78 to 15.5, median 6.44; 469 of 647 at grade 8 or below |
| SMOG grade, each trial's explanations together | 7.67 to 10.86, median 9.03; 3 of 25 at grade 8 or below (the target) |

## By story

For the methods page only, never beside a trial. A label is counted where a page can show it.

| Story | Trials | Rules and lead-ins | Explanations shown | Doesn't seem to stand in the way | May stand in the way | The story doesn't say. Ask the care team. | Doesn't seem to apply to this story |
|---|---|---|---|---|---|---|---|
| `all` | 5 | 97 | 82 | 4 | 3 | 63 | 16 |
| `medullo` | 8 | 422 | 322 | 15 | 25 | 204 | 93 |
| `nb` | 8 | 210 | 170 | 22 | 7 | 103 | 40 |
| `osteo` | 4 | 87 | 73 | 7 | 11 | 62 | 2 |
