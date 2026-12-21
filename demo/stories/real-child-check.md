# The real-child check (Phase 5 Part A IMPLEMENTATION doc §7.3)

Done 2026-12-21 ~12:55 PM by the drafting session, after his approval of all four stories unchanged (~12:48 PM: "they
do sound like plausible instances of cancer that could happen to real kids. it works for me"). One block per story.
The stories were drafted from their fact sheets alone; no real child's story was read while drafting (§6).

| Check | `all` (Nora) | `medullo` (Sam) | `osteo` (Jess) | `nb` (Lily) |
|---|---|---|---|---|
| Every detail in the story is on its fact sheet | yes | yes | yes | yes |
| Every clinical fact is sourced on the sheet (fresh-subagent check, `source-check.md`, corrections applied) | yes | yes | yes | yes |
| Every texture detail is marked *invented* on the sheet, and generic | brother, 7; drawing horses | sister, 5; Lego, baseball cards | only child; club soccer; a dog, Biscuit | twin brothers, 2; dinosaurs; grandmother's garden |
| First name is a common one | Nora | Sam | Jess | Lily |
| No surname, town, school, hospital or doctor's name | none | none | none | none |
| Place no finer than a region | the Midwest | the South | the Northeast | the West |
| Word check (`wording.check`, voice `own`), no `allow` line | clean | clean | clean | clean |
| Length (plan: 150-250 words, 10-16 sentences) | 193 words, 14 | 201 words, 14 | 189 words, 14 | 218 words, 15 |

**Kept by him:** Jess's "to kill any cancer cells that are left" (NCI's own wording; the softer alternative was
offered and not taken).

**Frozen 2026-12-21 ~3:15 PM** (§7.3, his OK): `story-v1.json` for each, by `demo story-freeze` with the pinned
Punkt; the numbered sentences were read back first (every cut at the story's own full stops: 14, 14, 15 and 14
sentences for `all`, `medullo`, `nb`, `osteo`). `make demo-check` and `make story-check` pass. A changed story is now a
`story-v2`, never an edit.
