# Phase 5 Part B: the published figures

From `demo/figures.json`, which `make demo-check` counts again from the saved replies and compares. **None of
these is an accuracy.** The demo has no answer key. What the models' reads found, and how each was tested, is
in the Part B IMPLEMENTATION doc §18c to §18g.

Counted over the trials the site shows, from `build-1` and `build-2`. *Changed 2026-12-27:* the draw was
corrected (Phase 6.5 IMPLEMENTATION doc, D6). The first draw's own counts are in the Part B doc §18.

| Figure | Value |
|---|---|
| Rules and lead-ins in the 32 records | 1,048 |
| Of them, by role | against_list: 11; introduction: 90; none: 1; note: 53; requirement: 60; rule: 829; unclear: 4 |
| Judged by the model / settled in code | 889 / 15 |
| Quote check: the rule quoted back word for word, of those that came back | 873 of 880 (99.2%) |
| Judgments that passed every check | 873 of 889 (98.2%) |
| Judgments that failed, by check | position: 9; quote: 7 |
| Evidence check: "nothing in the way" labels that cite a sentence | 69 of 69 (100.0%) |
| Labels the evidence rule changed, by what they were | none |
| Label-match check: the explanation carries its judgment's label | 888 of 888 (100.0%) |
| Explanations that passed every check | 887 of 888 (99.9%) |
| Explanations that failed, by check | never word: 1 |
| Taken off by the models' reads | a read found the label wrong: 24; a read found the explanation wrong: 45 |
| **Explanations a page can show** | **818 of 888 (92.1%)** |
| Explanations each model read | Claude Opus 5.6: 887; GPT-6.2 Sol: 887; Gemini 4 Hydrogen: 208 |
| **Explanations shown that a person read** | **0 of 818** |
| Flesch-Kincaid grade, each explanation shown | 1.78 to 15.5, median 6.54; 589 of 818 at grade 8 or below |
| SMOG grade, each trial's explanations together | 7.67 to 10.86, median 8.98; 3 of 32 at grade 8 or below (the target) |

## By story

For the methods page only, never beside a trial. A label is counted where a page can show it.

| Story | Trials | Rules and lead-ins | Explanations shown | Doesn't seem to stand in the way | May stand in the way | The story doesn't say. Ask the care team. | Doesn't seem to apply to this story |
|---|---|---|---|---|---|---|---|
| `all` | 8 | 175 | 147 | 7 | 5 | 115 | 25 |
| `medullo` | 8 | 422 | 322 | 15 | 25 | 204 | 93 |
| `nb` | 8 | 210 | 170 | 22 | 7 | 103 | 40 |
| `osteo` | 8 | 241 | 179 | 18 | 23 | 138 | 23 |
