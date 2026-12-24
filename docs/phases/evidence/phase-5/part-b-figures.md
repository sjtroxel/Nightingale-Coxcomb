# Phase 5 Part B: the published figures

From `demo/figures.json`, which `make demo-check` counts again from the saved replies and compares. **None of
these is an accuracy.** The demo has no answer key. What the models' reads found, and how each was tested, is
in the Part B IMPLEMENTATION doc §18c to §18g.

| Figure | Value |
|---|---|
| Rules and lead-ins in the 32 records | 1,001 |
| Of them, by role | against_list: 7; introduction: 92; none: 1; note: 29; requirement: 48; rule: 821; unclear: 3 |
| Judged by the model / settled in code | 869 / 10 |
| Quote check: the rule quoted back word for word, of those that came back | 853 of 860 (99.2%) |
| Judgments that passed every check | 853 of 869 (98.2%) |
| Judgments that failed, by check | position: 9; quote: 7 |
| Evidence check: "nothing in the way" labels that cite a sentence | 63 of 63 (100.0%) |
| Labels the evidence rule changed, by what they were | none |
| Label-match check: the explanation carries its judgment's label | 863 of 863 (100.0%) |
| Explanations that passed every check | 862 of 863 (99.9%) |
| Explanations that failed, by check | never word: 1 |
| Taken off by the models' reads | a read found the label wrong: 26; a read found the explanation wrong: 32 |
| **Explanations a page can show** | **804 of 863 (93.2%)** |
| Explanations each model read | Claude Opus 5.6: 862; GPT-6.2 Sol: 862; Gemini 4 Hydrogen: 197 |
| **Explanations shown that a person read** | **0 of 804** |
| Flesch-Kincaid grade, each explanation shown | 1.78 to 15.5, median 6.52; 582 of 804 at grade 8 or below |
| SMOG grade, each trial's explanations together | 7.67 to 10.86, median 9.04; 4 of 32 at grade 8 or below (the target) |

## By story

For the methods page only, never beside a trial. A label is counted where a page can show it.

| Story | Trials | Rules and lead-ins | Explanations shown | Doesn't seem to stand in the way | May stand in the way | The story doesn't say. Ask the care team. | Doesn't seem to apply to this story |
|---|---|---|---|---|---|---|---|
| `all` | 8 | 160 | 127 | 5 | 16 | 89 | 23 |
| `medullo` | 8 | 422 | 322 | 15 | 25 | 204 | 93 |
| `nb` | 8 | 210 | 170 | 22 | 7 | 103 | 40 |
| `osteo` | 8 | 209 | 185 | 14 | 20 | 155 | 5 |
