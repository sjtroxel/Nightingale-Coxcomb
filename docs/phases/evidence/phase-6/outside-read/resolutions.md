# The free outside read of `/results/` and `/methods/`, 2027-01-02: what was done with each point

He pasted `what-they-read.txt` (a prompt in the voice of someone thinking of interviewing him, and both pages as text) into the
free Gemini and ChatGPT apps, each on its default model, which neither app named. Their replies are `gemini.md` and
`chatgpt.md`. Each point was checked against the files by Claude (Opus). $0. This is not the paid review of Phase 7.

## Held up, and fixed

| Point | Whose | What was done |
|---|---|---|
| "How well AI models read the rules of clinical trials in general" claims too much | both | The paragraph on both pages now says "on one test" |
| A limit "for everything", which then leaves things out | ChatGPT | "For paid AI models and rented graphics cards" |
| $3.56 is "training" on one page, "the teacher and the training" on the other | ChatGPT | The results page says that it includes the teacher |
| 54 judgments taken out, where 56 were left out | Gemini | All but two were taken out by one review |
| 1,094 rules sent, 1,015 judgments: not explained | ChatGPT | The physicians' file has no answer for some rules |
| 2,100 requests, where the table adds up to 2,110 | ChatGPT | The memory check's 10 are named |
| What the 63 partial rows mean for the score | Gemini | 35 are scored against the whole rule, 28 were left out |
| Do the training data and the test overlap? | ChatGPT | **Not said before: 4 of the test's 103 trials, in 6 of the 3,000 training requests.** No patient. `planning/07` §3 allowed it. Now on the page, and in the limits |
| A review by an AI model is not an independent audit | ChatGPT | Said outright, and in the limits |
| "Three physicians had already settled the answer" says too much | ChatGPT | They had been shown GPT-4's answers: now in the first paragraph |
| An interval is not where the true share "probably sits" | ChatGPT | How far the share could move with other patients like these |
| The re-scoring check could be taken for a repeat of the test | ChatGPT | Said that the Claude models would not give the same replies twice |
| "As published", for a model cut down to 5 bits | ChatGPT | The line under its name says so, and the methods page says "quantized" |
| "A rougher form"; "a character that two programs count differently" | both | Eight bits for sixteen; a Greek question mark |
| How disagreement leads to the smallest difference | Gemini | One sentence added |
| No table of answer by answer; no worked example | both | Both existed in the repo. The page links to them |
| Exact versions of the models | ChatGPT | Anthropic gives these three no dated version, and the page says so |

## Wrong, or answered already

- **"The teacher and the fine-tuned model have the same count and other intervals, hinting at a different denominator" (Gemini).** No: the
  intervals come from drawing patients again, and the two were right about different patients. One sentence now says so, since a reader may
  wonder.
- **"Claim of no post-lock changes to scoring" (Gemini).** The page makes no such claim; the words are Gemini's.
- **"An explicit precision measure is missing" (ChatGPT).** It is the table's last column, "The physicians agreed".
- **Runs of one, 53 patients, GPT-4's influence, unread reasons, no doctor's check:** all true, and all on the page before they said it.

## Not done, and why

- **A separate score for the nine children (ChatGPT).** Not planned before the results, and Part B allows no new analysis (§16).
- **More runs of the other setups, a physician's read of the reasons, a second dataset.** Work and money that v1 does not have. The limits stand.
- **How the physicians were chosen and how often they differed.** NIH's paper, which the page cites, is the source for that.
- **What the site itself does with a visitor's words.** `/methods/site/`, next, and the privacy page.
