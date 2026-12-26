# 09 — Priorities, What Is Still Open, and the Path to the First Commit

- **Status:** **APPROVED 2026-12-03.** **The last numbered planning doc.** The name decided that morning (Nightingale
  Coxcomb, §6.1 item 1, §8); his other eight §6.1 decisions the same day, all as recommended; the text patches in §7
  applied the same day. **Planning is closed** (§1). What remains is §6.2 (his line) and §6.3 (scheduled), then §9.
- **Patched 2026-12-06 (his, Phase 5 scope doc decision 3):** §4, ClinicalTrials.gov's terms are read in Phase 5,
  before any trial text is committed.
- **Patched 2026-12-06 (his, Phase 6 scope doc decision 7):** §4, NCI's reuse policy is re-read in Phase 6, before
  the first quoted definition is committed; the help services' details stay in Phase 7.
- **Patched 2026-12-06 (his, the calendar check):** §6.3, the date decision taken and arm 5's rule re-dated.
- **Patched 2026-12-26 (Phase 6 Part A step 0):** §4, Vercel's terms read.
- **Read after:** `08-REVIEW`. **Read before:** the repo's Phase 0 scope doc.
- **What this doc is:** the forward-looking half of the review, and one list of everything still open across `00`-`08`:
  every decision not yet made, every check not yet run, and every piece of work a fix assigned to a phase. It is built
  from a full read of `00`-`08` on 2026-12-03, checked against Horizon Compact's and Musical Mycelium's `09` and
  against Horizon Compact's repo.
- **How it differs from Horizon Compact's `09`:** there, `09` carried the patch list and the patches were applied after
  it was written. Here `08`'s fixes were **already applied on 2026-12-03** (`08` §5, §8), so this doc does not repeat
  them. What it adds is **six findings from writing it** (§5). Two of them are rules in the plan that would block the
  plan's own runs.

---

## 1. Where planning ends

`00`-`07` set the design; `08` reviewed it, he decided its five items, and the fixes landed in `00`-`07`. After this
doc, **planning is closed.** No `10` follows. From then on a change is made one of two ways (`00` §10):

- **A dated patch** to the planning doc it belongs in, noted in that doc's status line, for anything that changes
  the design.
- **Phase work**, written in that phase's scope and IMPLEMENTATION docs (`05` §5), for everything that is building.

The folder travels into the repo as `docs/planning/` and stays the authority for every design decision.

## 2. The priority stack, stated once

When two pieces of work compete for a session, this is the order:

1. **The credibility of the measurement.** The order of operations in `05` §2, above all: no arm sees a test patient
   before `eval-v1` is tagged. A build mistake costs a few evenings; a peek costs the result.
2. **The reader's safety.** Nothing reaches a family that could read as a verdict, hide a rule, or turn a story's
   silence into reassurance (`04` §3, `06`). This sits beside the first priority, not below it: it is the risk
   Horizon Compact did not have.
3. **A working skeleton on the real path** (`05` §1): one TREC patient through every piece to a public page.
4. **The five arms, then the demo's breadth, then the site's polish.**

Under pressure, priority 4 gives first, by the cut list in `05` §5.3. Priorities 1 and 2 never give: `05` §5.3's
"never cut" list is all of them.

## 3. Where the plan stands, in one table

| Doc | Status | Still open in it |
|---|---|---|
| `00` | drafted 12/01, patched 12/03 | §9 "still his": items 1, 2, 4, 5, 6 (§6 here); its checks list is partly stale (§7) |
| `01` | drafted 12/01, patched 12/03 | §7: the open model (bake-off); four checks (§4 here) |
| `02` | drafted 12/01, patched 12/03 | §5: the two splitters, the reading-level library |
| `03` | drafted 12/01, patched 12/03 | §6 checks before the first dollar; §7 whose money; **§4.1 and §5 conflict with the caps (§5, F1-F2)** |
| `04` | drafted 12/02, patched 12/03 | §8 items 2-3, both scheduled (§6.3) |
| `05` | approved 12/02, patched 12/03 | **§4.5 places one check in the wrong phase (§5, F4)** |
| `06` | approved 12/02, patched 12/03 | carried to here: the naming constraint (§8); his disclosure line (§6.2) |
| `07` | approved 12/02, patched 12/03 | the TBD-PILOT and TBD-BAKEOFF values, filled in Phase 2; **§12 uses an undefined term (§5, F5)** |
| `08` | approved 12/03 | nothing; every fix applied, M13 rejected |

## 4. Open checks, gathered in one place

Every item marked *unverified* or *to check* across `00`-`08`, with the phase that closes it. Checks are Claude's and
use live sources only (`00` §10), except where his account or his browser is needed.

| Check | From | Closes in |
|---|---|---|
| His Anthropic account: prepaid, auto-reload off; the current balance read from the dashboard; whether a workspace with its own spend limit is available (F6) | `00` §9 check 4, `03` §6 | Phase 0 (his) |
| Whether the API reports the prepaid balance, or the ledger is the only source | `03` §4.1 | Phase 1 (the spend check) |
| Ollama 0.40.17's behaviour on a prompt longer than its context (the truncation check is built either way) | `04` §1.5 | Phase 1 |
| Live Claude prices, replacing the 2026-11-03 table | `03` §6 check 1 | before the first paid call (Phase 1) |
| Exact token counts for the 210 test prompts and the pilot prompts | `03` §6 check 2 | Phase 2 |
| The 4 test pairs missing from `sigir/retrieved_trials.json`; the 44 criteria that need a closer match | `01` §7, `04` §1.3 | Phase 2 |
| Memory and speed of the candidates at the real context size (the bake-off) | `01` §4, §7 | Phase 2 |
| The host laptop's RAM, the converter's real peak memory, and whether Qwen3.5's vision parts need anything in a text-only export | `05` §4.5 | **Phase 2** (moved from Phase 4, F4) |
| RunPod's 4090 price on its own page; whether a free notebook GPU supports bf16 | `03` §6 check 4, `05` §5.2 | before any rental (Phase 2 if the export needs one, else Phase 4) |
| Whether the GPU provider stops a running machine at a zero balance | `04` §2.5 | before any rental |
| Qwen3.5-27B's license on its own model card; whether vLLM now supports Qwen3.5; whether Ollama or llama.cpp's server runs parallel requests well on one card | `01` §6, `05` §5.2, `02` §2.5 | Phase 4 |
| A sentence splitter for the stories and a criteria splitter for ClinicalTrials.gov text: does NIH's code or a small library cover them | `02` §5 | Phase 5 |
| `textstat` on short text | `06` §9 | Phase 5 |
| ClinicalTrials.gov's rate limit in practice (one request a second, back off on 429) | `01` §3 | Phase 5 |
| ClinicalTrials.gov's current terms of use (needs a browser) | `01` §3, §7 | **Phase 5, before any trial text is committed** (*patched 2026-12-06*; was Phase 7, before launch) |
| NCI's reuse policy re-read | `06` §4.3 | **Phase 6, before the first quoted definition is committed** (*patched 2026-12-06*; was Phase 7, before launch). **Read 2026-12-24**, `docs/DATA-LICENSES.md` |
| The two help services' numbers, hours and links on their own sites, within a week of launch | `06` §7, §11 | Phase 7 |
| Vercel's free-tier terms | `03` §3.4, `04` §4.4 | Phase 6 step 0, his browser (*patched 2026-12-24*: the film's size makes it matter sooner). **Read 2026-12-26**, Phase 6 Part A doc §2; again in Phase 7 |

**Closed, recorded so they are not re-opened:** `00` §9 check 2 (the label file's license, public domain, `01` §1);
check 6 (the adapter path, `05` §4.5); check 7 (the reading-level measure and target, `06` §9; only the library is
left); `01` §7 Claude's item 4 (the stories' sources are NCI's PDQ summaries, `06` §6.2); `02` §5 item 1 (Unsloth,
bf16 LoRA, GGUF); Anthropic's terms for training data (`04` §7 item 2: nothing further to read, since no Claude
output is ever training data).

## 5. Findings from writing this doc

Six. F1 and F2 would stop the plan's own runs; F3-F6 are gaps. Each has a recommendation and a decision in §6.

### F1. The worst-case spend rule would refuse the official runs

`03` §4.1 item 2 (from `08` M11 and §8 A4): before any paid batch, the runner computes the worst case, every request
at its full `max_tokens`, and refuses if it would pass the line's remaining cap. On `03`'s own figures (Batch prices,
0.27M input tokens per arm, 210 calls per arm), the official runs' worst case is:

| `max_tokens` per call | all three Claude arms | Opus alone |
|---|---|---|
| 8,000 (the `03` ceiling row) | $26.44 | $17.34 |
| 6,000 | $20.04 | $13.14 |
| 4,000 | $13.63 | $8.94 |
| 3,800 | $12.99 | $8.52 |

Line 2's cap is $13.00. **So the rule refuses the official runs unless `max_tokens` is under about 3,800**, and refuses
Opus alone above about 5,900. `07` §5 sets `max_tokens` from the pilot's largest reply plus headroom. The largest test
call has 29 criteria, about 2,000 visible tokens before any thinking (`04` §1.5), so at the central thinking guess the
pilot will likely land above 3,800. The two rules were each sensible and were never put side by side.

The root of it: **a worst-case guarantee and a heavily thinking Opus do not both fit in $30.** Either the guarantee
gives or `max_tokens` gives. Two ways to settle it:

- **A. Keep the worst-case rule; let `max_tokens` give.** `max_tokens` is capped at what line 2 allows (about 3,800
  now). If the pilot shows the arms need more, effort is lowered for all three (`03` §4.2, lever 1) until replies fit.
  The cost: if effort cannot be lowered far enough, replies are cut off, a cut-off counts as wrong (`07` §6.1), and
  Opus, the heaviest thinker, is penalized for its budget, not its judgment. That would bend P3.
- **B. Two checks, each doing one job** (*recommended*). (1) **Against the line's cap, a projection:** the pilot's
  measured cost per call for that arm, times its calls, times 1.5; refuse if that passes the line's remaining cap.
  (2) **Against the Anthropic balance, the true worst case**, so no batch can run out of money partway (`08` M11). Arms
  are submitted one at a time, cheapest first (Haiku, Sonnet, Opus), each after the previous one's real cost is in the
  ledger. **The balance is never loaded past what the $30 allows** once the other providers' lines are taken out
  (about $19.78 now), so the $30 stays a hard stop in code. The cost: a line can overrun its own cap and use later
  lines' room, which is exactly what the $15 re-plan point exists to catch.

B keeps the measurement honest and keeps the $30 absolute; only the per-line caps become soft. On `03`'s central
figures it fits: the pilot, Haiku and Sonnet would spend about $3.50, leaving about $16 of balance room against an Opus
worst case of $13.14 at 6,000 tokens. Lands in `03` §4.1 and `07` §5 (patches T4, T7).

### F2. The pilot does not fit its own cap

`03` §5 says the pilot runs 10 calls per Claude arm, at the proposed effort level and at one level below, and costs "at
most about $1.25, even if every call hit an 8,000-token cap". On `03`'s own figures, 10 calls per arm at 8,000 tokens is
about **$1.26**, a cent over line 1's $1.25 cap, so the worst-case check refuses it. And if "10 calls" means 10 at each
of the two levels, it is about **$2.53**. The text is ambiguous, and either reading fails the check.

**Recommended:** 5 calls per arm at each level (10 per arm in all), each level's 5 including the largest prompt in the
sample, with the pilot's `max_tokens` at 7,500: worst case about **$1.19**. A reply that reaches 7,500 is itself the
finding (that level thinks heavily), so the lower ceiling costs no information the pilot needs. Lands in `03` §5 (T4).

### F3. The extra noise runs have no room in the caps

`04` §1.7 says any extra Haiku run is "a new line in `03` §4, inside the $30". The caps total $29.97, so there are 3
cents of room. A Haiku run is about $0.15 at the central guess and about $0.43 at the ceiling (`03` §3.1); five runs
in all would add about $0.60-1.72. **Recommended:** if the extra runs are chosen at the pilot, they are part of line 2,
inside its cap, not a new line. Under F1's option B they are simply part of Haiku's projection. Lands in `04` §1.7,
`07` §9 (T5).

### F4. The base arm now depends on an export path that has never run, and its check is in the wrong phase

`05` §8 item 1 (decided 12/02) builds both local arms from the publisher's weights through one export path, so the
base arm is exported in Phase 2 for Phase 3 (`05` §4.5, step 0). But `05` §4.5 still says the vision-parts question
"the toy run in Phase 4 finds out". **The base export meets that question first, in Phase 2.** And arm 4, unlike arm
5, is not on the cut list: before 12/02 only the fine-tuned arm depended on the export path; now the base arm does
too.

**Recommended:** the export is Phase 2's first risky step, with a timebox of one session. **If it cannot be made to
work in that time, the base arm is scored on Ollama's library `qwen3.5:4b`** (its provenance says so), **and arm 5
moves to v1.1**, since it could not be exported either. When v1.1 solves the export, the base arm is re-run through
the same path, for free on the laptop, and both base results are published. That keeps v1.0's four arms on schedule
and keeps `05` §3.1's one-way door: the two local arms are only ever compared when they came through one path. If the
export needs a short rental, it comes from Phase 4's pooled $8 (`05` §4.5), so the GPU account opens in Phase 2.
Lands in `05` §4.5, §5 (T6).

### F5. "Development stories" is used once and never defined

`07` §12 lets the local model replace Sonnet 5.5 in the demo only if (a) it is non-inferior on the benchmark, and (b)
"on the development stories" its pass rates are at least Sonnet's. No doc says what the development stories are; the
demo has only the four or five published stories (`06` §6.1). **Recommended:** (b) is measured on the published
stories, and run only if (a) passes, since a local build costs time and `07` §12 expects (a) to fail. Lands in `07`
§12 (T7).

### F6. The Anthropic balance is shared with other projects

`03` §4.1 reads the refusal check against "the Anthropic balance in the ledger", and item 3 says each account holds
only what its lines may spend. But the account's prepaid balance is shared by every key on it: Horizon Compact's
records show the balance moving because of another project's key, and they recorded about $11 left on 2026-11-03
(*not current; read it live*). So the balance is not this project's alone, and the ledger cannot read it as if it
were. **Recommended:** a key of its own for this project; the ledger records the balance on the day the project
starts, and every later reading against that start; and, if the Console offers a workspace with its own spend limit
(*to check, Phase 0*), the project's key lives in one, with the limit set to F1's balance ceiling. Lands in `03` §4.1
(T4).

## 6. Decisions for him

Recommendations are Claude's; each decision is his. Grouped by when it is needed.

### 6.1 Needed before the repo exists

1. **The name** (`00` §9 item 1). **DECIDED 2026-12-03, his: Nightingale Coxcomb** (`00` §2). It also names the repo, the local folder, the Vercel address and this folder (§8).
   Named before the repo is created (`04` §6.3); if it slips, the repo gets a neutral working name and is renamed
   later, since GitHub redirects renamed repos.
2. **F1, the spend rule.** **DECIDED 2026-12-03: B.** *Was recommended: B,* a projection against each line's cap and the true worst case against a
   balance never loaded past what the $30 allows. Needed before Phase 1 builds the runner.
3. **F2, the pilot's shape.** **DECIDED 2026-12-03, as recommended.** *Was recommended:* 5 calls per arm at each of two effort levels, `max_tokens` 7,500 for the
   pilot.
4. **F4, the fallback if the export fails in Phase 2.** **DECIDED 2026-12-03, as recommended.** *Was recommended:* base arm on the library model, arm 5 to v1.1,
   both base results published when the export works.
5. **Whose money** (`00` §9 item 4, `03` §7 item 2). **DECIDED 2026-12-03, as recommended.** *Was recommended:* the existing Anthropic balance, on a new key for
   this project (F6), topped up only when a batch's worst case needs it, never past F1's ceiling. OpenRouter keeps
   paying for the reviews from his balance; the GPU provider gets Phase 4's $8 when the first rental is due.
6. **Hosting** (`00` §9 item 6). **DECIDED 2026-12-03: Vercel,** as `02` §2.7 already says and Horizon Compact used. This only
   closes the item.
7. **The local folder and the shared memory.** **DECIDED 2026-12-03:** `~/nightingale-coxcomb`, joined to the shared memory store by
   symlink, as Horizon Compact and Musical Mycelium were.
8. **Copy `08a` and `08b` into the repo.** **DECIDED 2026-12-03: yes,** as Horizon Compact did: they show how the outside review
   was made, failure included. A grep of both for personal terms found nothing; a full read before the copy is in §9.
9. **The license.** **DECIDED 2026-12-03:** Horizon Compact's two licenses: MIT for the code, CC BY 4.0 for the project's own
   writing and results, with a line that quoted ClinicalTrials.gov text and NCI definitions keep their own terms
   (`01` §6).

### 6.2 Already decided, but owed in his words

- **The one line in `docs/planning/README`** saying the planning docs were drafted with Claude from his interviews and
  decisions (`06` §10), as Horizon Compact's README has. His wording, written at the bootstrap.

### 6.3 Scheduled, not now

| Decision | When | From |
|---|---|---|
| The open model (*recommended Qwen3.5-4B*) | Phase 2, the bake-off on TREC patients | `00` §9 item 2, `01` §4 |
| Effort level and `max_tokens` for the Claude arms | Phase 2, the pilot | `07` §5 |
| Extra Haiku runs for noise (one extra, or four for five in all) | Phase 2, the pilot, priced inside line 2 (F3) | `04` §8 item 3, `07` §9 |
| Keep 2027-01-03 and cut, or move the date | **decided 2026-12-06 at the calendar check** (his): 2027-01-17, the cut list kept as levers | `05` §5.1, §8 item 2 |
| The three-story cut line | the re-plan, 12/17 | `04` §8 item 2, `05` §8 item 4 |
| Arm 5 kept or moved to v1.1 | Monday 2027-01-04 (*re-dated 2026-12-06*; was 12/28) | `05` §5.1 |
| Confirming the teacher (dense Qwen3.5-27B by default) | Phase 4, the 20-call timing run | `05` §5.2 |
| How many explanations a person reads, or the published sample's size | Phase 5, once the snapshot shows the count | `04` §3.2 |
| The second Sonnet demo build | Phase 5, by rule: only if the first costs $2.50 or less | `03` §4 |
| The pre-launch reviewer's model | Phase 7 | `05` Phase 7 |

## 7. Text patches to apply on his yes

Small, and none needs a run or a purchase. Each lands as a dated patch in the doc's status line. **All eight applied
2026-12-03**, after his decisions, each marked where it lands.

| # | Doc and section | The patch |
|---|---|---|
| T1 | `00` header, §9 | Status points to `09`. §9 "still his": item 2 to the Phase 2 bake-off; items 4 and 6 as decided in §6.1; checks 1 and 7 marked as §4 records them |
| T2 | `01` §7 | Claude's item 4 closed (`06` §6.2) |
| T3 | `02` §5 | Item 3 closed by `06` §9; the library is Phase 5's |
| T4 | `03` §4.1, §5, §7 | The spend rule as decided (F1); the pilot's shape (F2); the shared balance and the project's own key (F6); §7 item 2 as decided, item 3 settled by §4's rule |
| T5 | `04` §1.7, §8; `07` §9 | Extra noise runs are part of line 2 (F3) |
| T6 | `05` §4.5, §5 | The vision-parts check and the export timebox in Phase 2; the fallback (F4); the GPU account may open in Phase 2 |
| T7 | `07` §5, §12 | `max_tokens` under the decided spend rule (F1); (b) measured on the published stories, only if (a) passes (F5) |
| T8 | `README.md` | The `09` row |

## 8. The name

**Decided 2026-12-03, his: Nightingale Coxcomb**, story first, with a plain tagline in his words. Its story and its
known costs are in `00` §2. The repo is `nightingale-coxcomb` (§9). Kept below as written, as the record of what it
was chosen against.

**The constraints, gathered from the series:**

- **It must sound medical or health-related** (`00` §2). A name that reads as a security or developer tool fails;
  "Protocol" did.
- **It should suggest understanding or preparing, never finding or matching** (`06` §2). "Trial finder", the working
  label, promises what the site must not claim.
- **"Trial" alone reads as a courtroom to some readers** (`06` §4.1), so a name that uses it must make the medical
  sense obvious.
- **Two words, sayable cold, no spelling detour.**
- **History is welcome**, the way the Mayflower Compact opened Horizon Compact. The 1954 Salk field trial is a candidate
  opening for the README either way (`00` §2).

**The open question the last round ended on:** names with a real historical story tend not to sound medical, and names
that sound medical tend to be generic or already owned by an institution. So the first choice is which one leads:
**medical first**, with the history carried by the README's opening; or **story first**, with a plain tagline that says
what it is. The candidates offered so far, and the reasons each was set aside, are in the private record, not here.

**The availability screen, before falling for a finalist:** a web search; his own Google search, which has caught
collisions the automated searches missed; the app stores; GitHub (authenticated search); and the Vercel address.

## 9. Repo bootstrap checklist (mechanical, once the name is chosen)

In order. Horizon Compact's first commit existed to stop a real company's name reaching a public commit. Here the
equivalent risks are an API key and a model file, so the first commit guards those.

1. **Create the repo on GitHub**, public (decided 2026-12-01). He runs the commands.
2. **First commit, before anything else:** `.gitignore` (`.env`, `.venv`, caches, downloaded NIH files, model files
   such as `*.gguf` and `*.safetensors`) and the pre-commit config with `detect-private-key` and
   `check-added-large-files` (`02` §3). Tested once with a fake key-shaped string, never a real key.
3. **Read `08a` and `08b` in full** for anything private (§6.1 item 8), then **copy this folder to `docs/planning/`.**
   The private record stays in `job-search-headquarters`. Check `git status` before committing.
4. **Replace the working title** in every doc's heading with the name, as a dated patch, and rename the folder.
5. **`CLAUDE.md`** from `00` §10, plus: planning is closed (§1); nothing official runs before the `eval-v1` tag
   (`05` §2); no Claude output and no test patient is ever training data (`05` §3.1).
6. **`docs/planning/README`**: the read order, `00` through `09`, with `08a` and `08b` as records, and his line
   (§6.2).
7. **`LICENSE`** (§6.1 item 9).
8. **The shared memory symlink** for the new local path (§6.1 item 7).
9. **Claim `<name>.vercel.app`** early, as a placeholder.
10. **Then Phase 0's scope doc and IMPLEMENTATION doc** (`05` §5), each approved before any code.

## 10. Building assignments, by phase

Work the fixes and decisions assigned to a phase. Each goes into that phase's IMPLEMENTATION doc, so nothing is lost
between here and there. Every one is already written into `02`, `05` or `07`; this table is the index.

| Phase | Assignments |
|---|---|
| **0** | The tooling in `02` §3 (`make check` identical to CI, pre-commit with `make setup` and `make doctor`, ruff, strict mypy, the root cap, `.claude/settings.json` denying `git commit` and `git push`); `docs/KNOWN-GAPS.md` with START HERE; `docs/ROADMAP.md` from `05`; `DATA-LICENSES.md` from `01` §6; the spend ledger file (`03` §4.1); the pinned fetch script with checksums (`02` §2.1); his account set-up and the project's key (§6.1 item 5, F6) |
| **1** | The model interface and both backends (`05` §4.1); raw responses write-once with provenance; resumable runs (`04` §4.2); the truncation check on every local call (`04` §1.5); the parser by `07` §6.1; the scorer with the 0.873 check and its own tests in CI (`07` §6.4); the runner's spend checks as decided in F1, with the typed yes; one page on Vercel |
| **2** | The 210 prompts; the alignment review (`04` §1.3); exact token counts; the export first, timeboxed (F4); the bake-off; the pilot (F2); the TBDs in `07` filled; the noise-run decision; `eval-v1` tagged over the instrument code (`07` §14) |
| **3** | Arms 1-4 under the tag, one arm at a time, cheapest first (F1); every `07` §6.3 figure, the floor beside each arm, the ruling-out recall and precision, the jointly parsed accuracy, the smallest-detectable-difference estimate re-computed (`07` §7.2); the memorization probe (`07` §11); results JSON and a plain page |
| **4** | GPU checks (§4); the teacher's 20-call run; parallel requests; the stratified sample and its seed (`07` §10); the toy run (`04` §2.2); training; export on the rented machine; scored once; the teacher's own score and the teacher-beats-base rule (`07` §10 item 7); the dashboard checked last |
| **5** | Fact sheets, then his stories, frozen (`06` §6.3); the snapshot; hard rules with unit tests on age units (`04` §3.7); US-site status; the seeded sample of up to 8 (`02` §2.6); the splitter with group headings, scored against NIH's split trials; judgments with the timing flag; the checks before any explanation (quote, evidence, label match); Flesch-Kincaid and pooled SMOG |
| **6** | `06`'s site; previews per decision, the trial card first (`06` §8.3); the notice inside every card; the help page; WCAG AA; the banned-word check in code over the demo JSON and the site's text (`06` §11.1); the results page through the `dataviz` skill |
| **7** | The pre-launch review, with a separate reasoning budget (`08` §6); README and launch post in his words; the project-level plain-English doc; the standing reply for families (`04` §3.5); the Phase 7 checks in §4; the definition-of-done audit against `00` §8, published |

## 11. The sequence from here

**His decisions (§6.1, done) → the text patches (§7, done) → the name (§8, done) → the repo bootstrap (§9) → Phase 0's scope and
IMPLEMENTATION docs → Phase 0 build → the scope docs for Phases 1-7 → the calendar check → Phase 1.**

**The calendar, read honestly** (`05` §5.1). Today is Thursday 2026-12-03, the end of week 0, which planned the
remaining docs, the name and the repo by Sunday 12/06. Week 1 (12/07-12/13) then holds Phase 0, seven scope docs, the
calendar check and Phase 1. On paper it is the most loaded week of the plan. Horizon Compact wrote most of its scope
docs in one day, so it can be done, but if the name or the bootstrap slips past 12/06, week 1 is the first thing the
calendar check reads.

## 12. Bottom line

- **Planning closes with this doc**: ten documents, `00` through `09`, plus the two review records.
- **`08`'s fixes are already in.** What this doc adds is six findings from reading the whole series side by side.
  **Two would have stopped the plan's own runs:** the worst-case spend rule refuses the official runs at any realistic
  `max_tokens` (F1), and the pilot does not fit its own cap (F2). Both are settled by a decision now rather than a
  surprise in Phase 2.
- **The base arm now leans on an export path nobody has run** (F4). A timebox and a fallback keep four arms on
  schedule.
- **Nine decisions before the repo, all made 2026-12-03**: the name Nightingale Coxcomb, and the other eight as
  recommended. The §7 patches are applied, so nothing in `00`-`08` contradicts this doc.
- **Nothing has been run on a test patient, so nothing has been seen.** Every change here lands before the tag, which
  is the only time changes are free.
