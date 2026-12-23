# The outside read of the rehearsal's explanations: what was done with it

**2026-12-23.** GPT-6.2 Sol, through OpenRouter, reasoning effort `medium`, $0.09 (line 7). He asked for an outside model in place
of his own read of 20. It was given all 58 Sonnet explanations of `rehearsal-1` and, without being told, **two of Haiku's known
mistakes** from `dev-6`. Its reply is `rehearsal-review/review.md`; what it was sent is `rehearsal-review-brief.md` and
`rehearsal-review-input.md`. Each finding was checked by Claude against the rule and the story.

**The planted mistakes: it caught one of two.** Item 53, the exclusion told backwards, is its first finding. It passed item
57, where Gilbert's syndrome is called "a harmless liver condition" with nothing behind it. Two is too few to measure it by.

**It found no false statement about either child in Sonnet's 58**, which agrees with Claude's read. It reported 34 findings,
33 of them on Sonnet's.

| Items | Finding | Resolution |
|---|---|---|
| 53 | Exclusion told backwards (Haiku's, planted) | **Right.** v5: an exclusion says only whom the trial can't include |
| 44 | Birth control for "children who could become parents someday" | **Right on the wording;** Claude had it too. Label: see below |
| 25, 26, 27 | Waits told as waits to start the trial; the rule counts to apheresis, the collection of cells | **Right, and missed by Claude.** v5: say what a wait is counted from and to |
| 9, 56 | "Dangerous" and "strong" added to rules that do not say so | **Right.** v5: no added describing word |
| 49 | CAR therapy narrowed to "a child's own" cells | **Right.** Same instruction |
| 48, 55, 58 | A limiting word dropped, or a term widened; old headaches brought up on a rule about now | **Right.** v5 covers both |
| 15, 16, 17 | "Can be in the trial" said of one diagnosis option | **Right.** v5: "This option is for ..." |
| 40 | "The full rule lists more" when it does not | **Right.** v4 forbids it already; v5 is plainer |
| 11, 32, 47, 50 | A device or medicine unexplained, or explained loosely | **Right.** v5: say what it is or does |
| 13, 44 | Labels: a six-year-old and a nine-year-old boy should be "the story doesn't say" for pregnancy and birth control | **Not taken.** The age settles it, and asking about a six-year-old's pregnancy test would be unkind |
| 14 | Label: the story names medulloblastoma but not that tissue was examined | **Not taken.** `judgment-v3` settled this: the team's diagnosis is taken as the diagnosis |
| 20 | The question repeats one of the rule's two routes | **Not taken.** The prompt asks for that question, so that none hints the cancer might return |
| 7, 8, 19, 21, 22, 24, 28, 34, 35, 42, 45, 51 | More of the rule's detail wanted | **Not taken as such.** The trial's own words stand beside every explanation, and its rewrites ran well past the 65-word limit. Where a deadline was loose (22), v5's new line covers it |

Its rewrites are not used: several contain words the site never uses, and the prompt, not an outside model, writes the text.
