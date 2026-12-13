## 1. Verdict

**Not safe to freeze yet.** The architecture of the pre-registration is unusually strong, but freezing today bakes in one critical empirical failure and one configuration omission. The single biggest risk is **Arm 4's local decoding setup**: in the proof run cited to justify `num_ctx = 16384` and `num_predict = 8192`, `nc-qwen3.5-4b-base` actually ran all the way to the 8,192-token cap (`done_reason = "length"`) on a 21-criterion development call matching the longest test prompt—almost certainly entering a greedy repetition loop after `presence_penalty` was overridden from `1.5` to `0.0`. Under §6.1, hitting `8,192` wipes out *every criterion* in that call as `"cut off"`, which will artificially depress Arm 4 against Haiku (P1) and inflate the fine-tuning gain (P2). Compounding this, `eval-v1.toml` omits `temperature = 0.0` altogether. Fix the local decoding/settings discrepancies, tighten Phase 4's post-tag loopholes, and clean up stale `N = 1,013` constants before tagging `eval-v1`.

---

## 2. Findings, most severe first

### 1. Local proof call hit the 8,192-token cap, contradicting §5's headroom claim
- **Severity:** HIGH | **Section:** `07` §5, §6.1; `eval-v1.toml` `[local]`
- **What is wrong:** `07` §5 justifies `num_predict = 8192` as `"2.6× the bake-off's longest reply (3,144 tokens)"` and cites the local proof (`ollama-measure-export-0.40.22.json`). It omits that on the proof's 21-criterion development call (whose prompt ties the longest test prompt), the exported model hit `8,192` tokens (`done_reason = "length"`) on both Ollama `0.40.21` and `0.40.22`. Furthermore, `07` §5 overrides Qwen's default `presence_penalty` from `1.5` to `0.0` at `temperature = 0`—a known trigger for degenerate greedy repetition loops on long prompts when thinking is disabled.
- **Concrete failure scenario:** Under §6.1, any call returning `done_reason = "length"` is marked `"cut off"` and scored **wrong on every criterion in that call**—even if a complete JSON object was emitted before trailing loop text. Just two long test calls hitting `8,192` can zero out 35–45 judgments (~4% of `N = 959`), handing Haiku an artificial win on **P1** and creating a spurious **P2** distillation gain if fine-tuning merely stops the trailing loop.
- **Specific fix:** Before tagging, inspect the 8,192-token TREC proof reply. If `presence_penalty = 0.0` caused repetition, test a modest penalty (or Qwen's default) on TREC development calls only, and log the proof result honestly in §5. Also specify in §6.1 whether `done_reason = "length"` / `stop_reason = "max_tokens"` overrides a syntactically complete JSON object emitted earlier in the reply.

### 2. `temperature = 0.0` is missing from `eval-v1.toml`
- **Severity:** HIGH | **Section:** `eval-v1.toml` `[local]`, `[claude]`; `07` §5, §14.1
- **What is wrong:** `07` §5 mandates `temperature 0` for local arms (`"every option sent in each request, never left to a Modelfile: top_k 20 and top_p 0.95 (inert at temperature 0)"`), and §14.1 states `eval-v1.toml` `"holds every value §5 fixes for an official run... read by a model that refuses an unknown or missing key."` Yet `eval-v1.toml` `[local]` contains `seed`, `top_k`, `top_p`, `presence_penalty`, and `think`, with **no `temperature` key**. `[claude]` likewise omits the recorded API sampling defaults promised in §5.
- **Concrete failure scenario:** If `request_body.py` constructs Ollama options strictly from `eval-v1.toml`, Ollama falls back to its Modelfile/server default (`temperature = 0.8`), making `top_k = 20` and `top_p = 0.95` active instead of inert and invalidating §9's justification for a single deterministic local run. Even if `0.0` is hardcoded in `request_body.py`, `eval-v1.toml` violates §14.1.
- **Specific fix:** Add `temperature = 0.0` to `[local]` in `eval-v1.toml`, ensure `request_body.py` reads it from settings, and record the explicit `[claude]` sampling regime (e.g., `sampling = "api_default"`).

### 3. Post-tag degrees of freedom in Arm 5's addendum and an underpowered §10.7 kill-switch
- **Severity:** HIGH | **Section:** `07` §10.1–§10.7, §7.2
- **What is wrong:** First, Phase 4's addendum is written *after* `eval-v1` (and potentially after Arm 4's test score is seen), leaving three unquantified choices open: (a) swapping Qwen3.5-27B for an unnamed MoE teacher if 27B `"cannot produce valid output"` (no parse-failure threshold); (b) `"sampled stratified by TREC 2021's own trial-level relevance labels"` (target stratum proportions unfixed); and (c) tuning hyperparameters on the 10-patient validation loss with no cap on search trials. Second, §10.7 cancels student training and labels Arm 5 `"uninterpretable"` (`"a teacher no better than itself"`) unless the 95% paired CI of `(teacher − base)` lies wholly above zero. Using §7.2's variance model ($N = 959$, 10% disagreement, $DEFF = 3 \Rightarrow SE = \sqrt{3 \times 0.10 / 959} = 0.01769$), clearing zero at 95% confidence ($z_{0.975} = 1.96$) requires an observed gap of **$\ge 3.5$ points** and a true gap of **$(1.96 + 0.842) \times 1.769 = 5.0$ points** for 80% power.
- **Concrete failure scenario:** Knowing Arm 4 scored, say, `0.845` (near GPT-4's `0.878`), a 27B teacher scoring `0.875` (+3.0 points, matching the benchmark ceiling) yields a 95% CI of roughly `[-0.5, +6.5]` points—triggering §10.7 to abort Arm 5 and falsely claim the teacher is "no better than" the 4B base, violating §7.2 and §12's own rule that non-significance is low power, not equivalence. Alternatively, a motivated author could adjust teacher quantization or validation search depth post-Phase 3.
- **Specific fix:** Fix the exact MoE fallback threshold (e.g., `<80%` valid JSON on 10 dev calls), exact TREC stratum weights,MoE model ID, and max hyperparameter trials in `07` now (or require the Phase 4 addendum to be locked *before* any Arm 1–4 test run is scored). In §10.7, reword a non-significant positive gap from `"a teacher no better than itself / uninterpretable"` to `"teacher advantage not distinguishable at N = 959; student skipped per budget gate."`

### 4. `effort = "high"` means incompatible regimes across Claude arms, and `07` omits thinking-token reporting
- **Severity:** MEDIUM | **Section:** `07` §5, §6.3, §8, §9; `pilot-summary.md`
- **What is wrong:** In the pilot at `effort = "high"`, Haiku averaged **968.0** thinking tokens/call, Opus averaged **232.8** (4.2× fewer), and Sonnet produced **0.0** thinking tokens across all 10 calls (`medium` and `high`). While `pilot-summary.md` notes a decision to leave the design unchanged and report Sonnet's zero thinking `"as a result"`, `07-EVAL-SPEC.md` never mentions this asymmetry, and neither §6.3 nor §8 requires publishing thinking-token counts per arm. Additionally, §9 uses 5 Haiku runs (`968` thinking tokens/call) to represent run-to-run API variance, which does not generalize to zero-thinking Sonnet or low-thinking Opus.
- **Concrete failure scenario:** Readers interpret `"one value for all three: high"` (§5) as controlled test-time reasoning across Claude tiers, unaware that Haiku thought >4× longer than Opus in **P3** and Sonnet did not think at all.
- **Specific fix:** Add mean, median, and max thinking tokens and visible output tokens per call to §6.3/§8's mandatory per-arm outputs, document Sonnet's 0-thinking JSON behavior in §5, and state in §9 that the 5-run variance estimate applies solely to Haiku (and enforce that Run 1 is completed/timestamped before Runs 2–5 are submitted).

### 5. Alignment exclusions disproportionately stripped harder compound criteria ($p = 0.031$), and §2.1 overclaims arm-to-arm neutrality
- **Severity:** MEDIUM | **Section:** `07` §2.1 (Rule 4), §4, §17
- **What is wrong:** On the 54 judgments removed by `exclusions-v2.toml`, GPT-4 scored $42/54 = \mathbf{0.778}$ versus $842/959 = \mathbf{0.878}$ on the kept 959—a **10.0-point drop** ($z = -2.15, p = 0.031$). That happened because 32 exclusions (Rule E) and 12 review exclusions were numbered lines spanning multiple clinical judgments or heading-plus-subcriteria—systematically excising multi-part boolean rules. Meanwhile, §2.1 Rule 4 and §17 claim the five arms `"are fairly compared with each other"` despite GPT-4 consensus anchoring.
- **Concrete failure scenario:** A hostile reviewer points out two compounding biases: (1) stripping the hardest multi-part criteria compresses dynamic range between the `0.651` floor and `~0.89` ceiling, biasing **P3** toward `"not distinguishable"`; and (2) GPT-4 anchoring *does* bias arm-to-arm comparisons if one arm shares stronger pretraining/distillation correlation with GPT-4-0613 or ingested `ncbi/TrialGPT-Criterion-Annotations` (public since 2024).
- **Specific fix:** Keep `N = 959` (scoring 1-to-many alignments is genuinely ill-defined), but disclose in §4 that alignment rules systematically removed harder multi-part criteria, and qualify §2.1 Rule 4 / §17 to note that differential correlation or contamination with GPT-4 can still tilt inter-arm comparisons.

### 6. Cluster bootstrap leaves $0/0$ precision draws undefined and undercovers at 98.33% with $G = 53$
- **Severity:** MEDIUM | **Section:** `07` §6.3, §7.1, §7.2
- **What is wrong:** (§7.2's SDD arithmetic checks out: at $1 - 0.05/3 = 0.98333$, $z = 2.3940$, giving $2.3940 \times 0.017687 = 0.042342$ without power and $(2.3940 + 0.8416) \times 0.017687 = 0.057228$ at 80% power.) However, three bootstrap details are underspecified or fragile:
  1. Only **32 ruling-out judgments** remain across 53 patients (so $\ge 21$ patients have zero). For a conservative arm, some of the 10,000 patient resamples will contain zero predicted ruling-out labels, making precision $0/0$ (`NaN`). `07` does not state how `intervals.py` treats $0/0$ replicates.
  2. §7.1 does not state explicitly that resampled accuracy is the judgment-weighted ratio of sums ($\sum c_i^* / \sum m_i^*$) rather than the unweighted mean of patient accuracies.
  3. With $G = 53$ clusters of 14-fold varying size (`3` to `43` judgments), raw unstudentized percentile intervals at extreme **98.33%** tails (83rd and 9,917th draws) have known finite-sample undercoverage.
- **Concrete failure scenario:** Dropping `NaN` bootstrap draws versus mapping $0/0 \to 0$ materially shifts ruling-out precision intervals; reviewers attack 98.3% percentile claims as anticonservative at $G_{\text{eff}} < 40$.
- **Specific fix:** State the ratio-of-sums estimator and exact $0/0$ precision/recall rule in §7.1/§6.3, and acknowledge finite-cluster ($G = 53$) tail undercoverage beside the 98.3% intervals.

### 7. Parser extra-key wipeout asymmetry and unfrozen runner timeouts
- **Severity:** MEDIUM | **Section:** `07` §6.1, §6.2, §14
- **What is wrong:** In §6.1, omitting a criterion key marks *only* that criterion wrong (`"missing"`), whereas adding *one* extra key (e.g., `"notes"` or an off-by-one sub-criterion key) violates `"with no key outside them"`, disqualifying the entire JSON object and marking **every criterion in the call** `"unparseable"`. Separately, §14 leaves runner code unfrozen (`"calling a model... retrying a transport failure"`), and client HTTP/socket timeouts are not in `eval-v1.toml`.
- **Concrete failure scenario:** Adjusting local client timeouts in unfrozen runner code post-tag can turn slow local calls into retried timeouts/`"no reply"`; meanwhile, one stray metadata key from Qwen wipes out a 20-criterion call.
- **Specific fix:** Move request timeout constants into `eval-v1.toml`, and confirm in §6.1 whether strict extra-key rejection of the entire call is intentional (if not, restrict keys to matching criterion numbers or reject only non-numeric keys).

### 8. §11 memorization probe tests 2016 clinical corpus exposure, not 2024 TrialGPT contamination
- **Severity:** LOW | **Section:** `07` §2.2, §11
- **What is wrong:** SIGIR patient notes have been public since **2016**, whereas NIH's TrialGPT labels/GPT-4 outputs have been public since **2024** (§2.2). Autocompleting raw 2016 patient notes measures pretraining exposure to 2016 clinical text, not exposure to TrialGPT's 2024 criterion judgments—and SFT contamination on JSON criterion pairs need not produce verbatim half-note continuations.
- **Specific fix:** Narrow §11's claim to `"evidence of 2016 patient-note memorization (necessary for verbatim lookup, not proof of 2024 label contamination)."`

### 9. Internal contradictions and stale pre-exclusion constants in `07`
- **Severity:** LOW | **Section:** `07` §5, §6.3, §6.4, §7.1, §12
- **What is wrong & specific fixes:**
  1. **§5 (Local reply cap):** says `"about the Claude arms' 8,000"`, contradicting Claude `max_tokens = 6,000` four rows above. Update to `6,000`.
  2. **§5 (Local context/cap citations):** cites `phase-2/ollama-measure-export.json`, whereas `eval-v1.toml` `[inputs]` and the 2026-12-13 header cite `phase-2.5/ollama-measure-export-0.40.22.json`. Harmonize both rows.
  3. **§6.4 (Test 2):** asserts the floor script scores `"656 of 1,013"` instead of final `N = 959`'s **`624 of 959`** (§1).
  4. **§6.3 (Descriptive evidence):** cites `"on the 405 rows that have any"` (measured on `1,015` in §2.1, never recomputed on `N = 959`). Recompute and patch.
  5. **§7.1 (Cluster sizes):** says `"between 5 and 43 of them (median 18)"`, contradicting §4's post-exclusion `"at least 3 judgments"`. Recompute min/median/max on `N = 959`.
  6. **§12 (Demo replacement bar):** headlines `"When the local model may replace Sonnet 5.5"` while rule (a) tests only `"open base minus Sonnet 5.5"` (clarify whether Arm 5 is excluded by design, and freeze how rule (b)'s `"published stories"` are chosen).

---

## 3. Facts I could not verify

My knowledge cutoff predates December 2026; I treated the following dated, sourced facts as given rather than checking them from memory:
- **Claude 5.5 models and behavior:** The existence, undated canonical IDs (`claude-opus-5-5`, `claude-sonnet-5-5`, `claude-haiku-5-5`), Batch API prices implied by the pilot projections, server-side refusal fallback setting, and documented Sonnet 5.5 zero-thinking behavior on JSON outputs.
- **Qwen3.5 models and defaults:** The Qwen3.5-4B / Qwen3.5-27B / MoE releases, Qwen3.5's library Modelfile shipping `presence_penalty = 1.5`, and Unsloth's Qwen3.5 `bf16` LoRA guide.
- **Ollama `0.40.21` / `0.40.22`:** Version numbering is much higher than historical `0.x` releases I know, though internal digest handling is consistent.
- **External file hashes:** Exact SHA-256 digests and commits for `ncbi/TrialGPT-Criterion-Annotations`, `TrialGPT.py`, and local GGUF exports (though TrialGPT's `N = 1,015` and GPT-4's `0.873` / `0.899` / `0.859` match the published paper).

---

## 4. What I deliberately did not recommend

- **Adding structured/grammar-constrained JSON decoding (§5):** Keeping unconstrained raw prompt adherence across all five arms is a valid design choice—provided the local `presence_penalty = 0.0` cap-hit issue (Finding 1) is diagnosed first.
- **Changing the three primary comparisons, dropping the $30 cap, or adding duplicate temperature-0 local runs (§15.1, §15.4):** P1–P3 map cleanly to the project's questions without post-hoc selection, and repeating deterministic local runs wastes compute without measuring variance.
- **Running the memorization probe on paid Claude arms (§15.5) or abandoning TrialGPT over GPT-4 anchoring (§15.3):** Paying API budget for an inconclusive continuation check is poor value, and physician anchoring is inherent to NIH's dataset—honest disclosure (with Finding 5's correction) is the right remedy.
