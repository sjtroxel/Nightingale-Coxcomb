# 05 — Evolution Plan

- **Status:** APPROVED 2026-12-02 (his four decisions in §8). Becomes the repo's `ROADMAP.md` once the repo exists. Facts marked *verified* were
  checked live that day. Anything marked *proposed* is Claude's and waits on his yes.
  **Patched 2026-12-03 (his, `08` §5 and §8):** §3.1 the tag freezes the instrument code (A3); §4.4 the demo record
  (H1, H2, M7, M8); §4.5 where the export runs (L4); §5 the phase convention stated as the `start-a-phase` skill
  states it (M13 rejected), every scope doc written before Phase 1's code (A1), the Phase 0 tooling (A2), and the
  phase rows and costs (H3, H4, M9, M12, decision 3); §5.1 the calendar check (A1); §5.2 the teacher (H4, M12).
  **Patched 2026-12-03 (his, `09` §7):** §4.5 the export's check moved to Phase 2, and its fallback (F4); §5 Phase 0
  and Phase 2 rows.
- **Patched 2026-12-04 (his, Phase 0 scope doc decision 5):** §3.1 the prompts live in `benchmark/prompts/`.
- **Split 2026-12-06 (his, Phase 1 scope doc decision 1):** §5's Phase 1 is now two phases: **Phase 1
  `walking-skeleton`** (v0.1, the run path: TREC replies from Haiku 5.5 and the local model, raw, parsed,
  spend-checked) and **Phase 1.5 `score-and-publish`** (v0.1.5: the scorer, the 0.873 check, the scorer's own tests,
  the first page). Both are done before Phase 2's code starts. §5's table keeps the original row as the outline; the
  split is recorded in `docs/ROADMAP.md` §3.
- **Split 2026-12-06 (his, Phase 2 scope doc decision 1):** §5's Phase 2 is now **Phase 2 `test-set-and-local-model`**
  (v0.2: the test set built, aligned and hashed; the export; the bake-off; the context size) and **Phase 2.5
  `pilot-and-tag`** (v0.2.5: the pilot, `07` filled, a review, the lock and `eval-v1`). Recorded in `docs/ROADMAP.md` §3.
- **Patched 2026-12-06 (his, Phase 2 scope doc decision 2):** §2's last row, alignment is reviewed label-blind.
- **Patched 2026-12-09 (his, Phase 2 scope doc amendment):** §2's last row, the review sheet is filled by Claude and he
  decides the disagreements.
- **Patched 2026-12-06 (his, Phase 2.5 scope doc decision 2):** §3.1's first row, what the lock freezes and where
  official runs may run from.
- **Patched 2026-12-15 (his, Phase 3 IMPLEMENTATION doc D2):** §3.1's first row, official scoring runs from a commit
  matching `lock.json` and `benchmark/lock-scoring.json`, since the tag holds no code that reads a run folder; the
  deviations log is `benchmark/deviations-eval-v1.md`, since `07` is frozen.
- **Patched 2026-12-06 (his, Phase 3 scope doc decisions 2 and 5):** §5's Phase 3 row, no results page until Phase 6;
  the cuts §5.3 lists, and arm 5's 12/28 decision, are made by rules fixed before the first official batch (the
  Phase 3 and Phase 4 scope docs).
- **Patched 2026-12-06 (his, Phase 4 scope doc decision 2):** §5.1, arm 5's 12/28 cut-or-keep is a rule that reads no
  score.
- **Patched 2026-12-06 (his, Phase 6 scope doc decisions 3 and 4):** §5's Phase 6 row, the site is deployed once,
  complete, at the phase's close, and "re-run every arm" is shown by three checks.
- **Patched 2026-12-06 (Phase 7 scope doc finding 1, a correction):** §5's Phase 7 row, ClinicalTrials.gov's terms
  moved to Phase 5 and NCI's policy to Phase 6 (both already patched in `09` §4); the launch checks and `noindex` named.
- **Patched 2026-12-06 (his, the calendar check, `docs/phases/calendar-check.md`):** §5.1, the target moves to Sunday
  2027-01-17 with the full scope planned; a new six-week table; arm 5's rule moves to Monday 2027-01-04; Phase 1 goes
  before Phase 1.5; §8 item 2 re-decided. The calendar is a rough sketch, reported against each session.
- **Patched 2026-12-17 (his, Phase 4 Part 1 IMPLEMENTATION doc D1):** §5.1 arm 5's rule is applied when Part 1's
  record is complete, no later than Monday 2027-01-04. **The 12/17 halfway re-plan (his, the same morning):** nothing
  slipped, no lever pulled; §5.3 item 2, the three-story cut, is not taken: four stories.
- **Patched 2026-12-24 (his, Phase 6 scope doc's amendment):** §5's Phase 6 row, a third part (the showcase); §5.1, weeks 4 to 6 as they now stand.
- **Added 2026-12-27 (his): two phases before the launch,** **6.5 `trial-finder`** (v0.6.5) and **6.6 `own-situation`** (v0.6.6). §3.2's last row, §5's table, §5.1's weeks 4 to 6, §5.3 and §6 are patched. Recorded in `docs/ROADMAP.md` §3.
- **Patched 2026-12-18 (his, Phase 4 Part 2 IMPLEMENTATION doc D1):** §4.5 item 0 and §5's Phase 4 row, the fine-tuned
  arm is exported on the laptop, where the base arm was, not on the rented machine: the toy run found the pod's export
  differs from the laptop's by the machine alone (21 `ssm_a` tensors, 1 ULP).
- **Patched 2026-12-03 (publishability, before the public repo):** §5.1 one personal aside removed; §8 a quote of his reply
  removed (the decision stands).
- **Read after:** `04-RISK-REGISTER`. **Read before:** `06-READER-DESIGN-AND-VOCABULARY`.
- **Answers three questions:** in what order v1 gets *built* so that nothing built early has to be thrown away; in
  what order the benchmark gets *run* so that nothing seen early can bend the result; and how two products (the
  benchmark and the demo) fit into about five weeks at about a quarter of each week.

The first two questions are the ones Horizon Compact's plan answered, and its answers carry over: **a walking
skeleton** (§1) and **an order of operations that protects the result** (§2). The third is new, because this project
is two pipelines feeding one site, on a shorter schedule (§5).

---

## 1. Walking skeleton, not prototype (carried over)

A **prototype** answers a question and is thrown away. A **walking skeleton** performs a tiny end-to-end slice of real
function on the real architecture: every component present and connected, each doing the least interesting version of
its job. It grows by thickening in place. Musical Mycelium and Horizon Compact were both built this way without a
rewrite.

For this project the skeleton is: **one TREC 2021 patient and one trial, sent through the real model interface to
Haiku 5.5 and to the local model, saved raw with provenance, parsed by the real parser; the real scorer reproducing
GPT-4's 0.873 from NIH's saved answers; and one page of the real site on Vercel showing that re-scored number.** Every
later phase adds content (prompts, arms, stories, pages), not structure.

The skeleton never touches a test patient (§2). The re-scored 0.873 is NIH's own published result, so showing it
reveals nothing about any arm.

## 2. The benchmark's order of operations

**The rule:** nobody, the author included, sees any arm's answers on a test patient before `07` is written and tagged
(`04` §1.6). Several things a build would normally do early count as looking, and the plan handles each:

| Something a build normally does early | Why it counts as looking | How the plan handles it |
|---|---|---|
| A skeleton that runs a real test pair | It shows how an arm does on the test set before the settings are fixed | **The skeleton runs a TREC 2021 patient** (§1); test pairs are only built and read, never sent to a model, until the tag |
| Choosing the open model by trying candidates | Choosing by test score biases that arm | **The bake-off runs on TREC 2021 patients only** (`01` §4), and is judged on fit, speed and valid output, not accuracy |
| A pilot to set effort and `max_tokens` | It is a run of the official prompt on the official models | **The pilot runs on TREC 2021 calls only** (`03` §5); its settings go into `07` before the tag |
| Tuning the fine-tune until it scores well | Every re-train after seeing a test score is a forking path | **The fine-tuned arm is scored on the test set once.** Training choices are made on a held-out TREC slice. Any re-train after its test score is seen is published as exploratory |
| Reading test criteria and labels to check alignment | It shows the answer key, though not any arm's answers | **Allowed and stated:** the author has read the physicians' labels while checking alignment (`04` §1.3), and the methods page says so. No prompt is changed after that review except to fix alignment. *Patched 2026-12-06 (his, Phase 2 scope doc decision 2):* **the review is label-blind**: its tool shows criterion texts only, never a consensus or GPT-4 label, so the methods page can say alignment was decided without the answer key in view. *Patched 2026-12-09 (his, Phase 2 scope doc amendment of that day):* **the review sheet is filled by Claude (Opus 5.5, in Claude Code), label-blind, and he decides the disagreements**; the methods page says so. That session is not an arm: it sees criterion texts and IDs, never a patient note, a label or a prompt sent to a model, and nothing it writes enters a prompt or training data |

**Why this matters more than any other choice in the plan:** a late build mistake costs a few evenings, but a peek
before the settings are fixed costs the result its credibility, and that cannot be repaired afterwards. Everything else
in this plan can be changed later.

## 3. One-way and two-way doors

### 3.1 One-way doors: right from the first commit

| Decision | Why it locks | What "right" means from the start |
|---|---|---|
| **No arm sees a test patient before `07` is tagged** (§2) | A score seen early cannot be unseen | The runner refuses an official run unless the `07` tag's hash is in its config; development runs accept TREC patient IDs only. *Patched 2026-12-03 (`08` §8 A3):* the tag freezes the instrument, not only the scorer: the request builder, the parser, the scorer and the interval code (`07` §14), and official runs run from a checkout of the tag, as Horizon Compact's did after its 2026-10-09 patch. *Patched 2026-12-06 (his, Phase 2.5 decision 2):* that patch froze Horizon Compact's **analysis** to the tag and let run code be fixed with each fix logged; this project does the same. The lock also freezes the label reader and the code that applies the alignment map and exclusion list; an official run is accepted from any commit whose frozen files match the lock; official scoring runs from a checkout of the tag (`07` §14). *Patched 2026-12-15 (his, Phase 3 IMPLEMENTATION doc D2):* the tag holds no code that reads a run folder into the frozen analysis, so that code (`assemble.py`) is written in Phase 3 and frozen by `benchmark/lock-scoring.json` before the first official Batch; official runs and official scoring both refuse unless `lock.json` and `lock-scoring.json` match, and the scoring runs from such a commit. Deviations are logged in `benchmark/deviations-eval-v1.md`, since `07` is frozen |
| **Test patients are never training data** (`00` §4, principle 5) | One leaked test patient taints the fine-tuned arm for good | The training-file builder refuses any SIGIR patient ID, and a test fails if one appears |
| **No Claude output is ever training data** (`04` §2.1, decided 2026-12-02) | A training file built from Claude answers would put his account at risk, and it can't be un-published | The training-file builder accepts only records whose provenance names an open-weights teacher |
| **Raw responses kept, write-once, with provenance** (`02` §2.3) | A scoring or parsing bug found later would otherwise mean paying for every run again | Raw text saved before parsing, from the first skeleton call; never overwritten |
| **Prompts as versioned files, hashed** (`02` §3) | A prompt edited in code drifts silently between arms | `benchmark/prompts/` files are never edited in place; every response records the prompt's hash |
| **Pinned inputs with checksums** (`02` §2.1) | Results from inputs that can't be re-fetched can't be re-run by anyone | The fetch script pins NIH's commit and the label file's revision, and checks every checksum |
| **Both local arms use the same converted weights and the same quantization** (*new, §4.5*) | If the base arm is Ollama's library model and the fine-tuned arm is a home-made export, the two differ by more than the fine-tune | Both arms are built from the publisher's weights through one export path (§4.5), so the only difference is the adapter |
| **Secrets never in the public repo** (`04` §4.3) | A key pushed to a public repo is exposed at once | The CI key check is in the first commit; the repo is public from that commit |

**Eight.** Horizon Compact had nine. Everything not on this list is cheap to change.

### 3.2 Two-way doors: decide late, change freely

| Decision | Why it stays cheap |
|---|---|
| Which open model, which teacher | A config value behind the model interface (§4.1) |
| Effort level, `max_tokens`, context size | Settings fixed in `07`, read by the runner; no code depends on them |
| How many patient stories, which cancers | Data files; the demo builder does not know how many exist |
| Reading-level measure and target | One function over the demo records (§4.4); re-run for free |
| The site's look, its charts, its copy | The site reads static JSON (§4.3); it can be rebuilt without touching either pipeline |
| Static host | The site is plain files; Vercel is the default, not a dependency |
| A live "type your own story" mode | A new endpoint beside a static site, ~~after v1.0 (§6)~~ in v1.0 since 2026-12-27 (Phase 6.6); the precomputed pages do not change |

## 4. The seams

Five interfaces carry the structure. Each exists in the skeleton with the simplest implementation behind it.

### 4.1 The model interface (pipeline to any model)

```python
class Backend(Protocol):
    name: str                         # "anthropic-batch", "anthropic", "ollama"
    def complete(self, request: Request) -> RawResponse: ...

@dataclass
class RawResponse:
    request_id: str                   # results are matched by ID, never by order (02 §2.3)
    raw_text: str                     # exactly what came back, kept forever
    usage: Usage                      # input, output and thinking tokens as billed or reported
    timing: Timing                    # seconds, and load time separately for local models
    provenance: Provenance            # model ID, version or quantization, context size, effort,
                                      # prompt hash, backend version, date
```

Adding an arm, a teacher or a new open model is a config line or a new implementation, never a change to the run
loop. Parsing happens after this seam, in one place, so every arm is held to the same rules (`04` §1.4). The local
backend also checks every call for a truncated prompt here (`04` §1.5).

### 4.2 The frozen test set (benchmark data to runs)

The 210 prompts, the alignment map from each labeled criterion to the number the model sees, and the exclusion list,
all written to versioned files and hashed. The `07` tag records the hash. Runs are idempotent: a request ID that already
has a saved response is skipped, so an interrupted run resumes rather than restarts (`04` §4.2).

### 4.3 Results to the site (the static data contract)

```
raw responses (write-once) --> scorer (a pure function) --> results JSON (versioned schema) --> site
```

The scorer is a pure function of saved raw responses, so a scoring fix re-scores everything for free. Development
results never reach the published JSON.

### 4.4 The demo record (demo pipeline to the site)

Each rule a visitor can read is one record: the story, the trial's NCT ID and snapshot date, the rule's exact text as
the splitter cut it, whether it is inclusion or exclusion, **the group heading it sat under, if any** (`08` M7), the
judgment with its cited story sentences and **whether it is a timing rule** (`08` M8), the plain-language explanation,
and the checks in code (quote found word for word, a "doesn't stand in the way" judgment backed by a cited sentence,
explanation label matches judgment, reading level; `02` §2.6, `04` §3.2). A record that fails a check is kept and
marked, never shown as if it passed, and **its rule is shown all the same**, with "no explanation is available for this
rule" (`08` H1). The site reads only these records.

### 4.5 The training file and the export path (arm 5)

**Training file:** one record per teacher answer: the prompt, the answer, and the teacher's provenance. The builder
enforces both training rules from §3.1 before it writes a line.

**Export path (checked live 2026-12-02):** Unsloth's Qwen3.5 guide says **4-bit QLoRA training is not recommended on
any Qwen3.5 model**, because quantization differs more than usual, and recommends **bf16 LoRA**, which for the 4B uses
about 10 GB. It exports a trained model to GGUF at a chosen quantization (`q4_k_m` among them), which Ollama loads
with a one-line Modelfile. *Verified from the guide; not yet run.* So the plan is:

0. **Where:** not in WSL as it is set up today. Converting the 4B from bf16 needs about 10 GB of memory, and his WSL
   has 7 GB (`08` L4). The base arm is needed in Phase 3, before any GPU is rented, so the export is settled in
   Phase 2. Options, cheapest first: **raise WSL's memory limit in `.wslconfig`**, free, if the laptop has the RAM
   (*the host's RAM, and the converter's real peak memory, are unchecked*); or a short rental, a dollar at most, taken
   from Phase 4's pooled $8 and entered in the ledger (`03` §4.1). ~~The fine-tuned arm is exported on the rented
   machine in Phase 4 either way.~~ **The fine-tuned arm's merged weights are brought to the laptop and exported where
   the base arm's were** (*patched 2026-12-18, his, Phase 4 Part 2 IMPLEMENTATION doc D1*: the toy run found the pod's
   export of unchanged weights differs from the laptop's in 21 `ssm_a` tensors, 1 ULP, so a pod export would differ
   from the base arm by the machine as well as the adapter).
1. **The base arm** is the publisher's Qwen3.5-4B weights exported through that same GGUF path at `q4_k_m`, untrained.
2. **The fine-tuned arm** is the same weights plus the trained adapter, merged and exported the same way.
3. Both are loaded into Ollama on the laptop from their GGUF files, with the same chat template and settings.

The bake-off (Phase 2) can still use Ollama's library `qwen3.5:4b`, because it only checks fit and speed. **A quick check
on TREC patients confirms the exported base model parses like the library copy** before either local arm is scored
(`08` L4). If the bake-off picks another model, the same path applies to it. *Unverified:* whether Qwen3.5's vision parts need anything special
in a text-only export; **the base export in Phase 2 finds out first** (*patched 2026-12-03, `09` F4*: this said the
Phase 4 toy run would, but the base arm is exported in Phase 2).

**If the export fails** (*decided 2026-12-03, `09` F4*): the export is Phase 2's first risky step, **timeboxed to one
session**. If it cannot be made to work in that time, **the base arm is scored on Ollama's library `qwen3.5:4b`**, its
provenance says so, **and arm 5 moves to v1.1**, since it could not be exported either. When v1.1 solves the export,
the base arm is re-run through that path, free on the laptop, and both base results are published. The two local arms
are only ever compared when both came through one path (§3.1). If the export needs a short rental, it comes from
Phase 4's pooled $8 (step 0), so the GPU account may open in Phase 2.

## 5. The phases to v1.0

**Each phase follows the convention from Musical Mycelium and Horizon Compact, as the `start-a-phase` skill states
it** (*rewritten 2026-12-03, `08` §5 item 4 and §8: M13, which proposed merging the scope and IMPLEMENTATION docs, is
rejected*):

1. **A scope doc:** what and why. Approved on its own.
2. **An IMPLEMENTATION doc:** how, and what is deliberately not in the phase. Written and approved immediately before
   that phase is built, then kept as the as-built record with `[done]` markers. In Horizon Compact one scope doc
   sometimes needed several IMPLEMENTATION docs (Phase 4 had two, Phase 5 three), which a merged doc could not have
   held.
3. **A short plain-English explanation, written as the phase goes,** with no jargon: the cold-articulation rep, and
   interview preparation that is much harder to reconstruct months later (`04` §6.2). Short means short: in Musical
   Mycelium and Horizon Compact these were often one explainer for the phase's new idea (`eval-suite-explained.md`,
   `name-guard-explained.md`) or running notes in the phase's evidence folder. In this project the new ideas are
   local inference, quantization, paired tests, LoRA and distillation, so most phases have an obvious one.

**When the scope docs are written** (*patched 2026-12-03, `08` §8 A1*): **Phase 0's scope and IMPLEMENTATION docs
first,** because the repo, its guards and its tooling must exist before anything else lands in it, as in Horizon
Compact. **Then the scope docs for Phases 1-7, all of them, before any Phase 1 code**, one at a time, each approved.
Horizon Compact wrote its scope docs up front in this way (most on 2026-10-04), and writing them found six phase
splits before those phases were built: its 8 planned phases became 14 (0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4, 5, 5.5, 6,
6.5, 7; its `05` status line records each split). This table is their outline. Costs are from `03` §4, re-measured where a phase
says so, and the caps are the most a phase may spend before work stops for a re-plan.

**A design change after this series is closed is a dated patch** to the doc it belongs in, noted in that doc's status
line, or it is phase work (Horizon Compact's rule, `00` §10).

**Two tracks.** The benchmark (Phases 2-4) spends most of its time waiting: batches take up to 24 hours and laptop
runs take hours. The demo (Phase 5) depends on none of the benchmark's results, so it is built in those waits rather
than after them. Phase 5 starts once `06` is written.

| Phase | Version | Delivers | Done when | Cost (central / cap) |
|---|---|---|---|---|
| **0. Scaffold and guardrails** | v0.0 | Repo, public from the first commit, under the chosen name (`04` §6.3); `CLAUDE.md` from `00` §10; this series copied in; `uv` project; **the tooling Horizon Compact ran, listed in `02` §3** (*patched 2026-12-03, `08` §8 A2*): `make check` identical to CI (ruff, strict mypy, pytest, root cap, key check), pre-commit hooks with `make setup` and `make doctor`, `.claude/settings.json` denying `git commit` and `git push`, `docs/KNOWN-GAPS.md` with its START HERE block, `docs/ROADMAP.md` (this doc), `DATA-LICENSES.md`, the spend ledger (`03` §4.1); the pinned fetch script with checksums; the Anthropic account set up by him (prepaid, auto-reload off, the project's own key, the starting balance in the ledger, `03` §4.1); the key in his local environment; Ollama reachable from WSL | CI green on a public repo; `make check` passes locally and matches CI; the fetch reproduces every checksum; a commit with a fake key-shaped string is refused by the hook and fails CI; Claude's `git commit` is denied | $0 |
| **1. Walking skeleton** | v0.1 | §1: one TREC 2021 call through Haiku 5.5 (standard API and Batch) and through the local model, saved raw with provenance, parsed; the scorer reproducing 0.873 from GPT-4's saved answers, run in CI, and the scorer's own tests (`07` §6.4); the runner's spend check and typed confirmation (`03` §4.1) on the first paid call; one site page live on Vercel showing it | The public URL shows the re-scored 0.873; CI runs that check; a TREC call from each backend is on disk with full provenance | under $0.05 |
| **2. The test set, frozen, and the settings** | v0.2 | The 210 prompts built; alignment: the 44 read by eye, a sample of the 971 checked, the 4 missing pairs found or excluded (`04` §1.3); exact token counts from the free counting endpoint (`03` §6); the bake-off on TREC patients, measuring fit, speed and valid output at the real context size, thinking on and off for the record (both local arms run with it off, `07` §5); the open model chosen; the base arm exported **first, timeboxed to one session, with the fallback in §4.5** (`09` F4), and where that runs settled; live prices; the pilot (`03` §5); the extra noise runs decided (`04` §1.7, his, deferred to here; `07` §9 has Musical Mycelium's five-run lesson); `07` written and tagged `eval-v1` | Tag exists and covers the instrument code (`07` §14); the runner refuses an official run without its hash; the exclusion list is published; `03` line 2 re-projected from the pilot | $0.40 / $1.25 |
| **3. Official runs, arms 1-4** | v0.3 | The three Claude arms by Batch, the base arm on the laptop (overnight, resumable); scored with paired comparisons, intervals, parse-failure rates, cost and time per judgment (`07`); results JSON; a plain results page (*patched 2026-12-06, his, Phase 3 scope doc decision 5:* **no page in Phase 3**: the results are committed as data, with a plain summary table in the phase's evidence; the results page waits for Phase 6, beside the methods page and `06`'s claim templates) | Four arms scored under the tag; spend compared with `03` §4 and the $15 re-plan point checked | $9.05 / $13.00 |
| **4. The fine-tuned arm** (the cut line) | v0.4 | The teacher confirmed by a live check and a 20-call timing run on a rented GPU, TREC only: **the dense Qwen3.5-27B by default** (§5.2, `08` H4); teacher calls run several at a time and sampled stratified by TREC's relevance labels (`07` §10, `08` M12); the toy end-to-end run: about 50 examples to an adapter that loads in Ollama and answers (`04` §2.2); teacher answers, as many calls as the cap buys; bf16 LoRA training with a held-out TREC slice; the export ~~on the rented machine~~ on the laptop, where the base arm's ran (§4.5; *patched 2026-12-18*); the arm scored on the test set **once**; the teacher's own test score as a reference result, and the teacher-beats-base rule applied (`07` §10, item 7) | Arm 5 scored under the tag, or **cut on the date in §5.1** and moved to v1.1; the GPU provider's balance and dashboard checked last (`04` §2.5) | about $4.30 / $8.00 (`03`'s lines 3-4 kept as the estimate; now all GPU time, unmeasured, re-priced in this phase) |
| **5. The demo** (second track) | v0.5 | Four or five stories, his wording for anything a reader sees (`06` §6); a dated ClinicalTrials.gov snapshot; hard rules in code with tests (`04` §3.7), recruiting read from US sites' own status and location shown, never used to set a trial aside (`02` §2.6, `08` M9); **the published trial-selection rule: a seeded sample of up to 8 per story** (`08` H3); the splitter, keeping group headings, scored against NIH's split trials and tested on real pediatric records with groups (`04` §3.3, `08` M7); prompts developed on Haiku 5.5; the judgment checks before any explanation is written (quote, evidence for "doesn't stand in the way", `08` H2), timing rules marked (`08` M8), then the label-match and reading-level checks (`04` §3.2); one or two Sonnet 5.5 builds | Every rule of every judged trial is shown, with its explanation or with "no explanation is available" (`08` H1); every record has passed or is marked; every story's trials are set aside with reasons, sampled by the rule, or judged rule by rule; a person has read every explanation shown, or the published sample is fixed (`04` §3.2) | $5.60 / $5.50 (two Sonnet builds fit the cap only if the first costs $2.50 or less, `03` §4) |
| **6. The site** | v0.6 | `06`'s family-first site: home, the stories, each trial's rule-by-rule view, then results and methods one click away; the notice on every page (`04` §3.1); the independence statement (`04` §5.3); the snapshot date and live links (`04` §3.4) | A person has read every page a visitor can reach (`04` §3.1); the methods page lets a skeptical reader re-run every arm from published inputs (*patched 2026-12-06, his, Phase 6 scope doc decisions 3 and 4:* shown by three checks: re-scoring in CI from the committed raw replies, failing on any difference; request reconstruction by a fresh session, byte for byte, with no model call; and a test that every rule in the demo's records is on its page. The site is built and previewed locally and deployed once, complete, at the close, still `noindex`. *Patched 2026-12-24, his:* a third part, the showcase and its film, `phase-6-site-part-c-IMPLEMENTATION.md`) | $0 |
| **6.5. The trial finder** (*added 2026-12-27, his*) | v0.6.5 | `docs/phases/phase-6.5-trial-finder.md`: search recruiting US trials by cancer, age and state, in the reader's browser; any trial rule by rule, with plain words made in advance; the home page leads with it | The search agrees with the Python rules by test; every rule on its page; changed trials show no plain words; a fresh reader can say what the site is for | at most $6.00 (line 8) |
| **6.6. Your own situation** (*added 2026-12-27, his*) | v0.6.6 | `docs/phases/phase-6.6-own-situation.md`: a parent's own words set beside each rule, by one function that can answer only in numbers; consent, privacy page, limits; its own risk pass | The bar written first is met; nothing but numbers can come back; every limit seen to work | at most $2.00 to build, ~~$5.00~~ $3.85 for the first month (lines 9 and 10) |
| **7. Write-up and launch** | v1.0 | **A pre-launch outside review** of the finished site, results and README by another vendor's model, with its claims verified (added 2026-12-02, his yes; Horizon Compact never got one); README and launch post (his prose, `00` §10), the plain-English write-up, the standing reply for families (`04` §3.5), ClinicalTrials.gov's current terms read (`01` §3) (*patched 2026-12-06, Phase 7 scope doc finding 1:* **not here**: read in Phase 5, before any trial text is committed; NCI's reuse policy in Phase 6; this phase instead runs **the launch checks**: the help services re-checked within a week of launch, Vercel's free-tier terms, what a search result shows for each page type, and the outside review's findings resolved, **then `noindex` off**), a definition-of-done audit against `00` §8, published in the repo as Horizon Compact's was | The outside review's findings each fixed or answered; every item in `00` §8 checked with evidence, partial passes marked partial; total spend at or under $30 | $1.00 / $1.25, **inside the $30** (*patched 2026-12-03, `08` §5 item 3*; the review script gives the answer its own room, `08` §6) |

**Total: about $21.35 central, caps $29.97**, including the $0.97 already spent on `08` (`03` §4, patched 2026-12-03),
inside the $30 limit, with the same honest reading as `03` §4: it fits, with 3 cents of margin at the caps, and the
pilot decides which version is real. (Line 3 and line 4 of `03` §4 now both pay for GPU time,
because the teacher is an open model; their caps are kept and pooled, $8 for the phase.)

### 5.1 The calendar

**Patched 2026-12-06 (his, the calendar check, `docs/phases/calendar-check.md` decisions 1-3): this calendar
replaces the one below, which is kept as the record.** The check estimated v1.0 at about 35 to 50 days from 12/07 at
Horizon Compact's measured pace (about 2027-01-10 to 01-25), so 2027-01-03 held only at the fast end of every
estimate and without arm 5. **Target v1.0 Sunday 2027-01-17, all five arms and four stories planned,** the cut list
(§5.3) kept as the levers at the 12/17 re-plan and the arm-5 rule. **Phase 1 before Phase 1.5.** No days off are
assumed. His framing: a rough sketch of expectations; outpacing it is welcome, falling behind it is acceptable, and
each session reports where the build stands against it.

| Week | Dates | Benchmark track | Demo track |
|---|---|---|---|
| 1 | 12/07-12/13 | Phase 1 (IMPLEMENTATION, build); Phase 1.5 begins | Phase 5 Part A once Punkt is pinned: ClinicalTrials.gov's terms, the fact sheets |
| 2 | 12/14-12/20 | Phase 1.5 closes; Phase 2 (export first, timeboxed); **re-plan Thursday 12/17** | Part A: stories drafted and edited by him, snapshot, hard rules, splitter |
| 3 | 12/21-12/27 | Phase 2.5 (pilot, `07` filled, review, lock, `eval-v1`); Phase 4 Part 1 once the export works | Part A closes; Part B prompts on Haiku 5.5 |
| 4 | 12/28-01/03 | Phase 3 (batches wait; the base arm overnight); Phase 4's timing run | Part B: the Sonnet build, checks, his read of the explanations; Phase 6 shell and previews on made-up records |
| 5 | 01/04-01/10 | **Arm 5's rule Monday 01/04**; Phase 4 Part 2 if kept | Phase 6 Part A on the real records; Part B once Phase 3 (and 4) close |
| 6 | 01/11-01/17 | Phase 6 closes, deployed once; Phase 7; **v1.0** | (the post's date is his) |

*Patched 2026-12-24 (his): weeks 4 to 6 as they now stand,* the benchmark and the demo both being done early: previews 12/26-12/27; Phase 6 Part A to about 01/01;
the showcase's first layer by about 01/05; Part B by 01/07, **the checkpoint** (if it is unfinished, the showcase's second layer waits until after v1.0); the second
layer and the film by 01/11; one deploy by 01/13; Phase 7 and **v1.0 on 01/17**.

*Patched 2026-12-27 (his): the two new phases go in, nothing is cut, and v1.0 moves from 2027-01-17 to* ***about Sunday 2027-01-24, and no later than 01/31.*** He accepts late January in exchange for both features working. The dates below are a sketch,
as always.

| Dates | What |
|---|---|
| 12/27-12/29 | The two scope docs approved (`[done 12/27]`); Phase 6 Part A steps 6 and 7 |
| 12/30-01/03 | **Phase 6.5**, the trial finder |
| 01/04-01/08 | **Phase 6.6**, your own situation. **Checkpoint Friday 01/08:** if its bar is not met, the showcase waits |
| 01/09-01/11 | Phase 6 Part B: results and methods, with the two new phases in the methods |
| 01/12-01/15 | Phase 6 Part C, the showcase's first half |
| 01/16-01/18 | Its second half and the finished film: the first thing to go to after v1.0 if this runs late |
| 01/19-01/20 | The close: cold reads, his page look, one deploy, still hidden from search |
| 01/21-01/24 | Phase 7 and **v1.0**; the launch post after it, on his date. The week to 01/31 is room for a slip |

*The calendar as written 2026-12-02, kept as the record:*

Today is Wednesday 2026-12-02. The weeks run Monday to Sunday. Builds take about a quarter of each week alongside the
search (`00` §8), and the last two weeks cross Christmas and New Year.

| Week | Dates | Benchmark track | Demo track |
|---|---|---|---|
| 0 | 12/02-12/06 | Planning docs `06`-`09`, `08`'s fixes (applied 12/03); the name; the repo | — |
| 1 | 12/07-12/13 | Phase 0 (scope, IMPLEMENTATION, build); **the scope docs for Phases 1-7**; **the calendar check**; Phase 1 | — |
| 2 | 12/14-12/20 | Phase 2; **halfway re-plan Thursday 12/17** (`04` §6.1) | Phase 5 begins: stories, snapshot, splitter |
| 3 | 12/21-12/27 | Phase 3 (batches and laptop runs mostly wait, so little hands-on time); Phase 4 toy run | Phase 5 continues |
| 4 | 12/28-01/03 | Phase 4, **cut-or-keep decision for arm 5 on Monday 12/28** | Phases 5 and 6; Phase 7 |

**The honest reading:** this calendar has no slack. Phase 2 is the heaviest phase and sits in week 2. Phase 4 depends on
a rented GPU and two steps never run before. Phases 5-7 share the holiday week. If week 2 slips, the 12/17 re-plan
uses the cut list below, in order, before moving the date. **The most likely v1.0 on 2027-01-03 is four arms and the
demo, with arm 5 in v1.1**, and that is a complete project by `00` §8. If he would rather move the date than cut, that
is his decision at the re-plan (§8, item 2).

**The calendar check, after the scope docs** (*added 2026-12-03, `08` §8 A1*). Horizon Compact's record is the
warning: it took about 7.5 weeks from approved plan (2026-10-03) to v1.0 (2026-11-25), and its 8 planned phases became 14 when their scope docs were written. Carbon's
reasoning (`08b`) reached the same worry from the other side: eight phases at a quarter of each week, with Phase 5's
scope unbounded, did not look feasible to it. H3 now bounds Phase 5. **Writing every scope doc in week 1 is how this
project finds out early.** If they split phases the way Horizon Compact's did, the cut list or a later date is
decided then, in week 1, not at the 12/17 re-plan. The scope docs are short, but they are real work at a quarter of a
week, so they may themselves push Phase 1 into week 2; that is the first thing the check reads.

**Why 12/28 for the arm-5 decision:** the training and the export need about two evenings, and the site and the
launch need the last week's remaining time. Deciding on the 28th leaves enough time for either outcome.

**The 12/28 rule** (*re-dated 2026-12-06 by the calendar check: it now runs on **Monday 2027-01-04**, and "by 12/29"
reads "by 01/05"; the conditions are unchanged*) (*patched 2026-12-17, his, Phase 4 Part 1 IMPLEMENTATION doc D1: **it is
applied as soon as Part 1's record is complete, no later than Monday 2027-01-04**, by the same conditions; "by
01/05" reads "Part 2's doc can be approved within a day". The rule reads no score, so its date was a deadline, not a
start*) (*patched 2026-12-06, his, Phase 4 scope doc decision 2*; by then arms 1-4 are likely scored, so
the decision reads no score): arm 5 is kept only if every one of these is true on Monday 12/28, each shown by a
recorded fact: Phase 2's export worked; the toy run passed (an adapter exported by Phase 2's path loads in Ollama
on the laptop and its reply to a TREC call parses); the teacher's timing run produced valid answers and the sample-size
rule gives at least 1,000 calls with the money left; the projected cost to finish fits what remains of the pooled $8
and the $30 projection; and the run can start by 12/29. Otherwise arm 5 moves to v1.1, with the failed condition
recorded. The teacher-beats-base rule (`07` §10.7) is separate, applied after the teacher's test run.

### 5.2 Choosing the teacher (Phase 4)

**Candidates, checked live 2026-12-02** (Hugging Face model pages and secondary sources; the license text itself is
re-read on the model card before use):

| candidate | kind | license | why it might fit |
|---|---|---|---|
| Qwen3.5-27B | dense, 27B | Apache-2.0 | same family as the student, so the same answer style and chat template; at 4-bit should fit a 24 GB 4090 |
| Qwen3.5-35B-A3B | mixture of experts, 35B total, 3B active | Apache-2.0 | same family; only 3B active per token, so likely much faster to run; a tighter fit in 24 GB |

Both were released in February 2026, as the 4B student was. **The teacher runs on the rented GPU,** not the laptop:
neither fits 6 GB. The proposed runtime is Ollama or llama.cpp's server on the rented machine, the tools the laptop
already uses, because Unsloth's guide said vLLM did not yet support Qwen3.5 (the current state is *unverified*).

**How it is chosen, using no test data** (*rewritten 2026-12-03, `08` H4*): **the dense Qwen3.5-27B is the default
teacher.** The mixture-of-experts model replaces it only if the 27B cannot run on the rented card or cannot produce
valid output in a 20-call run on TREC 2021 patients. *The earlier rule, "the faster one that parses cleanly wins",
rewarded speed, not skill:* with only about 3B parameters active per token and thinking off, the 35B-A3B may be no
more accurate than the 4.7B student, and a teacher no better than its student makes arm 5's result uninterpretable
(`07` §10, item 7). **Speed then sets the size of the teacher sample, not the choice of teacher:** the sample is
**sized to the budget**, not fixed at 3,000 in advance. The teacher runs several requests at a time (`08` M12; how
well Ollama or llama.cpp's server does this on one card is *to check*), because at one request at a time 3,000 calls
on a 27B could take most of a day of rented time. Thinking is off for the teacher, because the
student learns only from visible answers (`04` §2.3), and thinking would multiply GPU time.

**Rented GPU prices, from secondary sources only:** RunPod's RTX 4090 at about $0.34 an hour on Community Cloud
(reported 2026-11-22) and $0.69-0.89 on Secure Cloud. *Not verified on RunPod's own page;* checked in his account
before Phase 4 spends anything (`03` §6, check 4).

**Free GPUs are probably out.** Kaggle's free tier is reported as about 30 GPU-hours a week on T4 or P100 cards. Those
cards are not known for bf16 support, which is what Unsloth now recommends for Qwen3.5. *Not verified;* worth a
ten-minute check before Phase 4, since it would make the phase free.

### 5.3 If v1 runs long: the cut list (from `04` §6.1)

In this order, each cut stated on the methods page:

1. **Arm 5 moves to v1.1** (decided, `00` §8).
2. **Three stories instead of four or five** (`04` §8, provisionally yes; confirmed here at the halfway re-plan).
3. **One Sonnet demo build instead of two** (`03` §4.2).
4. **The memorization probe** (`04` §1.2), if it was adopted in `07`.

*Added 2026-12-27:* **the showcase gives way before Phases 6.5 and 6.6 do**, second half first, then the first; after that the date moves. The bar and the safety tests of Phase 6.6 are on the never-cut list.

**Never cut:** `07` tagged before any test run; the alignment review; the scorer's 0.873 check; the parse-failure and
interval reporting; the notice on every page and a person reading every page before launch; the quote check; the rule
that no Claude output and no test patient is ever training data; the $30 limit.

## 6. After v1.0

**Every phase after v1.0 needs its own budget and his yes before its scope doc is written.** The $30 covers v1 only,
and anything after it is his cash.

| Phase | What it adds | Which seam absorbs it | Order (proposed) |
|---|---|---|---|
| **v1.1: arm 5**, if cut | The fine-tuned arm, unchanged plan | Training file and export path (§4.5) | First, if needed |
| **More conditions** | Stories for a rare childhood disease that is not cancer, first candidate sickle cell disease or cystic fibrosis (`00` §6) | Demo record (§4.4) | Second |
| **A Claude teacher, only with written approval from Anthropic** | The "learn from Claude" version he would have preferred (`04` §2.1, option B) | Training file (§4.5), with the provenance rule changed only on that approval | Whenever an answer arrives, if he asks |
| **A second student size** | Qwen3.5-2B or 9B through the same path, to show how accuracy grows with size | Model interface (§4.1), export path (§4.5) | Third |
| ~~**"Type your own story"**~~ (*moved into v1.0 on 2026-12-27, his: Phase 6.6*) | A live mode, rate-limited and budget-capped (`00` §6) | A new endpoint beside the static site; **the first always-on component**, so it gets its own risk pass, and the first time a visitor's medical details would be sent anywhere | Fourth, and only after its own risk register |
| **A trial watch** | Flags newly opened trials that fit a story | Demo record (§4.4), a scheduled snapshot | Fifth |
| **Retrieval and ranking** | TrialGPT's other two stages | Frozen test set (§4.2) | Sixth: the largest, dropped with the budget (`02` §4) |

## 7. What is honestly still at risk of rework

- **Alignment** (`04` §1.3). If the 44 hide a pattern (for example, NIH's criterion numbering differing from the trial
  text in a systematic way), the test-set builder changes. That is why Phase 2 freezes it before anything runs.
- **The export path** (§4.5). Unsloth documents it, but nobody here has run it, and Qwen3.5 is a vision-language model.
  The toy run exists to find this out for well under a dollar.
- **The teacher's speed on a rented card.** Unmeasured. It sets the teacher sample size and possibly the cut decision.
- **The splitter** for ClinicalTrials.gov text (`04` §3.3). Real pediatric criteria are long and loosely formatted
  (`03` §2.3); a first splitter will need iteration, which is why it is scored against NIH's split trials.
- **Prompt wording for the explanations.** Continuous churn in Phase 5 by nature; `06` sets the target first.

**The aim is bounded rework, not none.** What the plan cannot afford is a result seen before its settings were fixed,
which is why §2 exists.

## 8. Decisions for him

**All four decided 2026-12-02, his, as recommended.** Kept below as written.

1. **Both local arms are built from the publisher's weights through one export path, not Ollama's library model**
   (§3.1, §4.5). *Recommended: yes.* In plain words: the base model and the fine-tuned model should differ only by
   the training, so they are packaged the same way. It costs one extra export step and nothing else.
2. **The date.** *Recommended: keep 2027-01-03 as the target, use the cut list at the 12/17 re-plan, and expect arm 5 in
   v1.1.* The alternative is to keep all five arms in v1.0 and let the date move, likely into mid-January.
   **Re-decided 2026-12-06 (his, the calendar check decision 1):** target Sunday 2027-01-17, the full scope planned,
   the cut list kept as the levers (§5.1).
3. **Two tracks:** the demo is built while the benchmark waits (§5). *Recommended: yes.* The alternative, one track,
   adds about a week.
4. **The three-story cut line** (`04` §8, provisionally yes), confirmed at the 12/17 re-plan, not now.

**Already decided, not re-opened here:** the five arms, the $30 limit and the $15 re-plan point, no AWS, an
open-weights teacher, no Claude output as training data, the demo on Sonnet 5.5, pediatric stories demo-only, the
repo public from day one, the extra noise runs deferred to the pilot.

## 9. Patches this plan makes to earlier docs (applied 2026-12-02)

- `00` §3 and §5.2, `01` §4, `02` §1, §2.5 and §5, `03` §3.5, `04` §2.2: **QLoRA becomes bf16 LoRA** (Unsloth's Qwen3.5 guide; §4.5). The
  4B needs about 10 GB to train, which fits a rented 4090. Free notebook GPUs become doubtful.
- `03` §4 lines 3-4: both are GPU time now; caps kept and pooled for Phase 4 (§5).
- `00` header read order unchanged; `README.md` status updated.

**Applied 2026-12-03, from `08`** (his decisions in `08` §5, and the check against the earlier projects in `08` §8):
§3.1 (A3), §4.4 (H1, H2, M7, M8), §4.5 (L4), §5 (M13 rejected, A1, A2, H3, H4, M9, M12, decision 3), §5.1 (A1), §5.2
(H4, M12), §10.

## 10. Bottom line

- Build a **walking skeleton** on a TREC patient: every piece connected, no test patient touched (§1).
- **Eight one-way doors** (§3.1). The two that matter most are the order of operations (§2) and the two training-data
  rules: no test patient and no Claude output, ever.
- **Five seams** (§4). The new one is the export path, which makes the base and fine-tuned arms differ only by the
  training.
- **Eight phases on two tracks** (§5), about $21.35 central and $29.97 at the caps (the outside reviews included,
  patched 2026-12-03), with a calendar that has no slack, a calendar check in week 1 once every scope doc exists, and
  a cut list that never touches the tag, the alignment check or the reader protections.
- **Each phase keeps its three layers** (scope, IMPLEMENTATION, a short plain-English explanation), as both earlier
  projects did and the `start-a-phase` skill requires.
- **The likely v1.0 on 2027-01-03 is four arms and the demo**, with arm 5 in v1.1 (*superseded 2026-12-06 by the
  calendar check: target 2027-01-17, the full scope planned, §5.1*). That is a complete project, and
  saying so now is what keeps the last week from turning into a scramble.
