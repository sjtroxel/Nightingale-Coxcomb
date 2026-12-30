# 02 — Architecture

- **Status:** DRAFT, 2026-12-01. Facts marked *verified* were checked on his machine or live that day.
  **Patched 2026-12-03 (his, `08` §5):** §1 the diagram (L1, M9); §2.4 the parse rule and the scorer's own tests
  (M3, `08` §8 A6); §2.5 the teacher (H4, M12, L4); §2.6 the demo builder (H1, H2, H3, M7, M8, M9, M10, and
  `08` §8 A6); §3 the repo's tooling (`08` §8 A2, A6); §5 item 1 closed. **Patched 2026-12-03 (his, `09` §7):** §5
  item 3 closed.
- **Patched 2026-12-04 (his, Phase 0 scope doc decision 5):** §3 the layout grouped under `benchmark/` and `demo/`, so
  the root holds 16 entries at most; `DATA-LICENSES.md` moves to `docs/`.
- **Patched 2026-12-21 (his, Phase 5 Part A IMPLEMENTATION doc D2, D3, D4 and D5):** §2.6 step 2, the condition rule
  defined by NLM's index, and a fourth hard rule (a trial whose rules cannot be placed is set aside); step 4, what one
  rule is (an innermost bullet with its lead-ins) and headings quoted, never interpreted.
- **Patched 2026-12-23 (his, Phase 5 Part B IMPLEMENTATION doc D1-D5):** §2.6 step 5, which lines are judged, silence and
  alternatives; step 6, the evidence rule covers every label; step 7, one call per line; step 8, the reading-level code;
  the call count and cost of a build.
- **Patched 2026-12-27 (his):** the shape in one line, new §2.8 (the finder) and §2.9 (a family's own situation), and §4's first item: v1.0 has one small function. *2026-12-28:* §2.8's last item, on Phase 6.5's approval. *2026-12-30:* §2.9, on Phase 6.6's.
- **Reads with:** `00` §4 (principles), §5 (the measurement), §6 (the demo); `01` (the sources).
- **Shape in one line:** one Python pipeline with swappable model backends produces two sets of static JSON, the
  benchmark results and the demo, and a static site reads them. ~~**No server and no model call per visitor.**~~ *Patched 2026-12-27:* **no server and no model call, except one function,
  called only when a parent asks for their own situation to be read (§2.9).**

---

## 1. The whole thing, in one picture

```
  BENCHMARK (the measurement)                         DEMO (the family-facing side)

  NIH label file + NIH repo (pinned)                  ClinicalTrials.gov API (snapshot, dated)
          |                                                     |
  build the 105 test pairs -> 210 prompts             hard rules in code: age, condition,
  align each labeled rule to its number                 recruiting at a US site; then a
                                                      seeded sample of up to 8 per story
          |                                                     |
          +-------------> MODEL BACKENDS <----------------------+
                          one interface, five arms
                          Claude x3 (Batch API) | Ollama (laptop): base, fine-tuned
          |                                                     |
  parse, score against the physicians,                split criteria (keeping group headings),
  intervals, cost and time per judgment               judge each rule, explain it from the
          |                                           checked judgment; checks; reading level
          v                                                     v
  results/*.json  ----------------------------------->  demo/*.json
                                    |
                         STATIC SITE (Vercel), reads the JSON only

  DISTILLATION (arm 5, the cut line): TREC 2021 patients -> teacher answers (open-weights Qwen3.5-27B, rented GPU)
  -> training file -> bf16 LoRA on a rented GPU -> merged, exported to GGUF there -> back into Ollama on the laptop
```

## 2. The pieces

### 2.1 Fetch (pinned)

A script downloads NIH's repo at commit `1b3242c` (2025-01-24), the Hugging Face label file at a pinned revision,
and, from NIH's FTP site, only what the 4 missing test pairs need (`01` §2). Nothing large is committed. Every file
is checksummed, so a re-run can prove it used the same inputs.

### 2.2 Benchmark builder

It turns the 105 patient-trial pairs into 210 prompts, one inclusion call and one exclusion call per pair, in NIH's
exact wording (`01` §2). Its hardest job is **alignment**: each of the 1,015 labeled criteria must be matched to
the number the prompt shows the model, or a correct answer gets scored as wrong. It gets its own tests. 971 match
by prefix today; the other 44 get a closer match or a recorded exclusion, decided in `07`. **The prompts are built
and frozen before any arm runs.**

### 2.3 Model backends (the five arms)

One interface: *give it a prompt, get back the raw text plus usage and timing.* Two implementations:

- **Claude, through the Message Batches API:** Opus 5.5, Sonnet 5.5, Haiku 5.5. Half price, results within 24
  hours. Each request carries an ID, and results are matched by ID, never by order. Thinking can't be switched off
  on these models, so effort is set explicitly and recorded. The settings are fixed in `07` and applied the same way
  to every Claude arm.
- **Ollama, on the laptop:** the open base model and, later, the same model with the fine-tuned adapter. Ollama
  runs on the Windows side, and **the WSL code reaches it at `localhost:11434`** (version 0.40.17), because WSL is
  set to mirrored networking. *Verified.* The context size is set explicitly, not left at Ollama's default, and
  recorded. Every call is checked for a truncated prompt (the prompt tokens Ollama reports against the prompt's own
  count), and fails if they differ; the smoke test's 4,096 is too small for the largest test calls (`04` §1.5).

Every response is saved raw, before any parsing, with its provenance: arm, model ID, version or quantization,
context size, prompt version, settings, date, token counts, cost, seconds. A failed parse never loses the raw text.

### 2.4 Parse and score

It parses each JSON reply into per-criterion labels, compares them with the physicians' consensus, and computes
accuracy with intervals, cost per judgment and time per judgment. How an unparseable or cut-off reply counts (as
wrong, by kind) is fixed in `07` §6.1. The scorer is also tested on inputs whose answer is known by construction
(`07` §6.4): an arm that answers nothing scores 0, a constant answer per rule type scores exactly the floor.
Scoring is plain code with its own tests, run against GPT-4's answers
in the label file: **the scorer must reproduce 0.873 from GPT-4's labels before it scores anything else.** That
check is free and proves the scoring arithmetic and label mapping. It does not prove alignment (§2.2), because
GPT-4's answers in the file are already attached to the right criteria; alignment gets its own check (`04` §1.3).

### 2.5 Distillation (arm 5)

1. **Teacher answers:** the same prompt on TREC 2021 patients (none are test patients, `01` §2), sent to the
   teacher model. **The teacher is an open-weights model, never Claude** (decided 2026-12-02, `04` §2.1), run on the
   rented GPU. **The dense Qwen3.5-27B is the default** (decided 2026-12-03, `08` H4; `05` §5.2), run with several
   requests in parallel to keep the GPU hours down (`08` M12; *whether Ollama or llama.cpp's server batches them
   well is to check*). The calls are sampled stratified by TREC's trial-level relevance labels (`07` §10). No Claude
   output is ever training data.
2. **Training file:** prompt-and-answer pairs, with replies that fail to parse dropped. A slice is held out to watch
   for overfitting.
3. **Training:** bf16 LoRA on a rented 4090, with Unsloth (checked live 2026-12-02: its Qwen3.5 guide advises against
   4-bit QLoRA on these models and puts the 4B at about 10 GB in bf16; `05` §4.5). The machine is switched off the
   moment training ends.
4. **Back to the laptop:** the merged model is exported to GGUF **on the rented machine** (converting the 4B from
   bf16 needs about 10 GB of memory and his WSL has 7 GB; `08` L4), by the same path as the base arm (`05` §4.5),
   then loaded into Ollama and scored exactly like arm 4. A quick check on TREC patients confirms that the exported
   base model parses like Ollama's library copy before either is scored.

**Cut line:** if any step here slips, v1.0 ships with four arms and this becomes v1.1 (`00` §8).

### 2.6 Demo builder

For each made-up patient story (`00` §6):

1. **Fetch candidate trials** from ClinicalTrials.gov: recruiting trials for that condition. At most one request
   per second, with back-off; the snapshot is saved with its date.
2. **Hard rules in code:** age range, condition, and **recruiting at one or more US sites**, read from each site's
   own status, not the study's overall status (`08` M9). *Measured 2026-12-03:* in a first page of 20 "recruiting"
   leukemia studies from the API (not filtered by age), 15 had no US site listed as recruiting. **Location is shown,
   never used to set a trial aside**, because families of children with cancer often travel for a trial. Trials
   that fail are set aside with the reason shown, never silently dropped.
   *Patched 2026-12-21 (his, Phase 5 Part A IMPLEMENTATION doc D2 and D5):* **the condition rule is NLM's index:** the
   study's condition MeSH terms, or their ancestors, name the story's cancer (the API's search term alone also
   returns neighbouring conditions); a study with no index is set aside with that reason. **A fourth rule, applied
   last and before the sample:** a trial whose rules the locked splitter (step 4) cannot place in inclusion or
   exclusion is set aside, with that reason shown, so every trial a story is shown is read rule by rule. The splitter
   is therefore locked before the sample is drawn.
3. **Choose which trials a story is shown, by a published rule no model is involved in** (decided 2026-12-03, `08`
   H3): a **seeded random sample of up to 8** of the trials that passed the hard rules. The story page says how many
   passed ("8 of the 212 recruiting trials that passed these checks") and links to the full ClinicalTrials.gov
   search, so the sample is never presented as the list.
4. **Split the criteria.** The API gives inclusion and exclusion as one block of text (`01` §3), so a splitter turns
   it into numbered rules, **keeping the heading each rule sat under** (many pediatric trials list rules per group:
   "Cohort B: patients with relapsed disease"; `08` M7). Split failures are logged, not guessed.
   *Patched 2026-12-21 (his, Phase 5 Part A IMPLEMENTATION doc D3 and D4):* **one rule is an innermost bullet**, or a
   paragraph that is neither a heading nor a lead-in; a line with bullets nested under it ("Bone marrow function:") is a
   **lead-in**, not judged, carried on each rule under it and shown with it. **Headings are quoted as written**, every
   enclosing one, and never classified by code as a group or a topic.
5. **Judge each rule,** with the same prompt shape as the benchmark. The judgment is structured: label, the cited
   story sentence IDs, the rule quoted back, and whether the rule is about **timing** ("at least 7 days since the
   last chemotherapy"; `08` M8).
   *Patched 2026-12-23 (his, Phase 5 Part B IMPLEMENTATION doc D1, D3 and D4):* **which lines are judged is a committed
   list**, `demo/roles.json`, written before any prompt: innermost bullets, and lead-ins that state a requirement of
   their own; notes, exceptions and "None" are shown without a label. **Silence is "not enough information"**, against
   NIH's own instruction, so the benchmark's score does not describe this prompt. **Where any one of several lines is
   enough** and the story fits another, the line is "not applicable".
6. **Check the judgment in code, before anything is written for a parent** (claims first, prose second, as Musical
   Mycelium's grounding rule required, `08` §8 A6): the quote matches the trial's text word for word; the label is
   valid for the rule type; **a "doesn't seem to stand in the way" judgment cites at least one story sentence, or it
   is shown as "the story doesn't say; ask the care team"** (`08` H2), because the benchmark's labels teach that a
   story's silence on an exclusion rule means "not excluded". *Patched 2026-12-23 (his, D2):* **every label but "the
   story doesn't say" needs a cited sentence**, or it becomes that one.
7. **Explain each checked rule in plain words.** A second call sees only the checked judgment, the rule's text and
   the cited sentences, and writes what the rule means, what the story says, and what to ask the care team (for a
   timing rule: "when would this rule be met?"). *Patched 2026-12-23 (his, D5):* one call per line, so an explanation
   cannot draw on another line's facts.
8. **Check the explanation in code:** its label matches the judgment (`04` §3.2), and its reading level is measured
   (Flesch-Kincaid per explanation, SMOG per trial page, `06` §9; *2026-12-23:* by a short module of this repo's own).
9. **Every rule is always shown, in the trial's own text as the splitter cut it, never as a model's quotation**
   (`08` H1). If a check fails, the rule is still shown, with the words "no explanation is available for this rule"
   and the standing question for the care team. A record that fails is kept and marked (`05` §4.4), never dropped:
   a family must never see a trial without the one rule that would stop their child.

**The demo runs on Sonnet 5.5** (his decision, 2026-12-01). The reader is a worried parent, so the demo
uses a strong model; it is about 120 calls per full build, **about $1.35-4.35 per build by batch** (measured in
`03` §3.3, which corrected an earlier "roughly a dollar"; *patched 2026-12-23:* with one explanation call per line, about
970 calls and an estimated $2.55-2.85, so plan on one build). Prompts are developed on Haiku 5.5, and only the final
builds run on Sonnet. The local model takes over only if it clears a bar published in advance in `07`.

### 2.7 The site

A static site: Vite + React + TypeScript, the stack Horizon Compact used. It reads only the committed JSON, holds
no API keys, makes no model calls, and is hosted on **Vercel** directly (no AWS). The pages, in `06`'s order: home
and the patient stories first, then each trial's rule-by-rule view, then the results and methods pages one click
away.

### 2.8 The trial finder (*added 2026-12-27, his; Phase 6.5, `docs/phases/phase-6.5-trial-finder.md`*)

- **The search runs in the reader's browser,** straight to ClinicalTrials.gov's API, which allows it (*verified 2026-12-27*). It sends the cancer's name, and the number of a trial the reader opens. The age and state are used on the device.
- **The hard rules of §2.6 step 2 run there too,** in TypeScript, and a test holds them equal to the Python ones on every study in the committed snapshot.
- **The plain words are made in advance,** by §2.6's pipeline without a story: split, explained, checked in code, read by a second model, committed. The splitter is the locked v3.
- **The page compares the live record's rules with the text the plain words came from,** and hides them if it changed.
- *Patched 2026-12-28 (his, Phase 6.5 D1 to D4):* **the condition rule reads the trial's own title, conditions and keywords,** not NLM's index; trials that name only a wider group ("solid tumors") are a second list, closed until opened; studies of a treatment come before other studies. Every trial listed has a page,
  built in advance, with or without plain words. If its rules changed, the cards go too, and its current text is shown.

### 2.9 A family's own situation (*added 2026-12-27, his; Phase 6.6, `docs/phases/phase-6.6-own-situation.md`*)

One function on Vercel. In: a trial's number and the parent's numbered sentences, with their consent. Out: **which sentence goes beside which rule, as numbers, and nothing else.** Code checks the numbers; the page shows
the parent's own words. Nothing is stored and no text is logged. Its key is its own, in a workspace with a monthly maximum.
*Patched 2026-12-30 (Phase 6.6 IMPLEMENTATION doc §3, §8):* the model answers for every rule, or the whole answer is thrown away, so "nothing found" never means "not looked at". The code that cuts the text, builds the request and checks the answer is written once and is what the measurement runs.
The function also keeps a daily count, a number and nothing else, in Vercel's own cache.

## 3. The repo

- **Language and tools:** Python with `uv`, the Anthropic SDK pinned to an exact version, `pydantic` for every
  record's schema, tests from the first step. **The same habits as Horizon Compact, now listed rather than implied**
  (*patched 2026-12-03, `08` §8 A2*: this bullet said only "the same habits", and Phase 0 in `05` carried a thinner
  list than Horizon Compact actually ran):
  - **`make check` runs exactly what CI runs:** `ruff` format and lint, `mypy` in strict mode, `pytest`, the root
    cap, the key check, and the site's own checks. A green `make check` means a green check on GitHub.
  - **pre-commit hooks:** `ruff`, `detect-private-key`, `check-added-large-files`, `check-merge-conflict`,
    `check-toml`, `check-yaml`, `end-of-file-fixer`, `trailing-whitespace`, as Horizon Compact's. **`make setup`**
    installs them on a fresh clone; **`make doctor`** checks they are installed.
  - **`.claude/settings.json` denies `git commit` and `git push`** to Claude, so the rule that he runs them is
    enforced, not only written down.
  - **A cap on the number of entries in the repo root** (`make root-check`), as Horizon Compact's.
- **Layout** (*patched 2026-12-04, Phase 0 scope doc decision 5*: this listed `prompts/`, `data/`, `results/`,
  `demo/` and `training/` each at the root, which with the tooling's files came to 20 root entries): `src/` (the
  pieces in §2), `tests/`, **`benchmark/`** (the versioned prompts, never edited in place; the input checksums, with
  the downloads themselves in a gitignored folder inside it; the write-once raw responses; the results JSON; the
  rented-GPU training script, run elsewhere), **`demo/`** (the stories, the dated snapshot, the demo records),
  `web/` (the site), `docs/` (this series, `ROADMAP.md`, `KNOWN-GAPS.md`, `DATA-LICENSES.md`, the spend ledger, phase
  docs in `docs/phases/`, each phase's evidence in `docs/phases/evidence/`, and the plain-English explainers). **The
  root is capped at 16 entries**, and v1.0 fills it exactly, as Horizon Compact's did: a new root entry means moving
  something out first.
- **`docs/KNOWN-GAPS.md`, newest first, with a START HERE block** saying where the build is and what is next, from
  the first commit. It governs when it and an older doc disagree. Every session starts there.
- **`docs/DATA-LICENSES.md`:** `01` §6's table, kept current, as Musical Mycelium's was (*patched 2026-12-04*: it
  was at the root, as Musical Mycelium's; nothing requires it there, and the README links to it).
- **Secrets:** the API key lives only in his local environment, never in the repo or on the site. A check in CI
  fails the build if a key-shaped string is committed.
- **CI:** everything `make check` runs, including the scorer's 0.873 check and its tests (`07` §6.4), and a build of
  the site.
- **Public from day one** (his decision, 2026-12-01), as Horizon Compact's was. The repo name waits on the
  project's name. This series is written to be publishable for that reason.

## 4. What this design deliberately leaves out

- **No server, no database, no user accounts.** Nothing a visitor types is ever stored or sent anywhere, because in
  v1 a visitor types nothing (`00` §6). *Patched 2026-12-27 (his):* **no database and no accounts still.** One function exists (§2.9); what a parent writes is sent only with their consent, and never stored by this project.
- **No AWS** (`00` §9, decided).
- **No re-running TrialGPT's GPT-4.** Their published numbers are cited. The scorer reproduces 0.873 from their
  saved answers, which proves the comparison is like for like without spending anything.
- **No retrieval or ranking benchmark** (dropped with the budget, 2026-11-29).

## 5. Open items

**His:** none left in this doc. Decided 2026-12-01: the demo runs on Sonnet 5.5 (local only if it clears a bar
fixed in `07`); the repo is public from day one.

**Claude's:**
1. ~~The training library and the adapter-to-Ollama path.~~ Checked 2026-12-02: Unsloth, bf16 LoRA, exported to GGUF for Ollama (`05` §4.5), on the rented machine (`08` L4); the toy run in Phase 4 proves it.
2. A sentence splitter for patient stories and a criteria splitter for ClinicalTrials.gov text. Check whether
   NIH's code or a small library covers them before writing one.
3. ~~The reading-level measure (with `06`).~~ *Closed by `06` §9; the library is Phase 5's (`09` §4).*
