# Phase 2 — The Test Set and the Local Model (v0.2): IMPLEMENTATION

> **Plan, and the as-built record as the build goes.** Written 2026-12-09, immediately before the build, from the
> approved scope doc `phase-2-test-set-and-local-model.md` (its findings 1-10, Delivers 1-8, decisions 1-7 and its
> "Left for the IMPLEMENTATION doc" list), the amendment blocks of the Phase 1, 1.5, 2.5, 3, 4 and 5 scope docs that
> name this phase, `planning/01` §1, §2 and §4, `planning/04` §1.3-§1.8, `planning/05` §2, §3.1, §4.2 and §4.5,
> `planning/07` §3-§5 and §14, `planning/09` F4 and §4, and the code Phase 2 builds on (`instrument/request_builder.py`,
> `instrument/sentences.py`, `instrument/labels.py`, `instrument/request_body.py`, `fetch.py`, `run/backends.py`,
> `run/records.py`, `run/cli.py`), read the same morning. Every version and outside fact below was checked live that
> day (§2). **APPROVED 2026-12-09 ~11:47 AM (his), D1-D7 all as recommended (§15).** Each step is marked `[done]` with its date when it
> lands. It may turn out wrong; it may not be silently wrong.

## 1. What this phase delivers

**The test set built, aligned and hashed, the local model chosen and exported, and its context size fixed, all on
free, local work, with no arm having seen a test patient.** In detail:
- NIH's `trial_info.json`, fetched on request and pinned, and the 3 trials the SIGIR file lacks read from it (§5);
- the two narrow readers of the label file: the numbered notes, and the criterion texts, neither ever reading a label
  column (§5.3);
- the test set: 210 calls, written once to a versioned file, rebuilt byte for byte by `make testset-check` in CI (§6);
- the alignment map and the exclusion list's second version, decided by rules written in this doc, every row outside
  the plain prefix matches read by him, with no label in view (§7);
- the code that applies the alignment map, in `instrument/` so the lock freezes it (§7.6);
- the export of the publisher's Qwen3.5-4B weights to a `q4_k_m` GGUF loaded into Ollama, inside one timeboxed
  session, or the decided fallback (§8);
- the bake-off on TREC 2021 calls, and his choice of model with its measurements (§9);
- the context size and the reply cap for both local arms, counted, never measured by sending a test prompt (§10);
- exact input-token counts for every test call per Claude model, and line 2 re-projected on them (§11);
- the plain-English explanation of quantization and the export (§12).

**$0.** Token counting is free, NIH's file is free, and the export and the bake-off run on the laptop. The definition
of done is the scope doc's eight items; §13 maps each to its proof.

**Nothing here is a result.** No arm reads a test prompt. The bake-off reads TREC 2021 replies for format, fit and
speed, never for accuracy, which TREC cannot show at the criterion level (scope finding 2).

## 2. Versions and facts, checked live 2026-12-09

| Thing | Found | Checked against |
|---|---|---|
| **Ollama** | **0.40.21**, not the 0.40.17 Phase 1 measured: the Windows app updated itself between 12/07 and today | `GET /api/version` |
| Ollama's library `qwen3.5:4b` | digest `96f38c742e0a...`, `Q4_K_M` (file type 15), 4,326,350,848 weights, `qwen35` architecture; **renderer and parser `qwen3.5`**, template `{{ .Prompt }}`; **its own parameters `presence_penalty 1.5`, `top_k 20`, `top_p 0.95`, `temperature 1`** (our requests override only the temperature); capabilities completion, vision, tools, thinking | `POST /api/show` |
| Its layers in Ollama's registry | **model 2,648,593,216 bytes; vision projector 675,569,120 bytes** | `registry.ollama.ai/v2/library/qwen3.5/manifests/4b` |
| `gemma4:e4b` (not pulled) | model 5,493,439,296 bytes, projector 991,552,256, a 98,653,280-byte draft model | its registry manifest |
| Pulled already | `qwen3.5:4b` 3.4 GB, `qwen3:8b` 5.2 GB, `qwen3:14b` 9.3 GB | `GET /api/tags` |
| **The publisher's weights** | `Qwen/Qwen3.5-4B` at revision **`851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a`** (last modified 2026-03-02), Apache-2.0, not gated; architecture `Qwen3_5ForConditionalGeneration` (**a vision-language model**), 4,659,865,088 weights in bf16 across two safetensors files (5,329,398,688 and 3,990,429,408 bytes, each with its LFS SHA-256 in the tree); `tokenizer.json` 12,807,982 bytes; `chat_template.jinja` | Hugging Face model API and tree API |
| **llama.cpp** | builds tagged daily (newest `b13101`, 2026-12-09); **its converter registers `Qwen3_5ForConditionalGeneration`** twice: the text model (`conversion/qwen.py`) and the vision projector (`conversion/qwen3vl.py`, written only with `--mmproj`); the converter's requirements pin `torch==2.11.0` (CPU index), `transformers==4.57.6`, `numpy~=2.2.6`, `sentencepiece`, `gguf`, `protobuf`; an `ubuntu-x64` CPU release tarball carries `llama-quantize` | GitHub API (releases, contents), raw files on `master` |
| **Ollama's own import** | `ollama create` can import a safetensors folder, but **its create-time quantization now offers only MLX types** (`nvfp4`, `mxfp8`, `mxfp4`, `int4`, `int8`), not `q4_K_M`; a GGUF is imported as it is, quantized beforehand by llama.cpp's tools | Ollama's docs through Context7 (`/ollama/ollama`: `docs/api.md`, `server/create.go`) |
| `tokenizers` (Hugging Face) | **0.23.3** (2026-10-09) | PyPI JSON API |
| **NIH's `trial_info.json`** | `https://ftp.ncbi.nlm.nih.gov/pub/lu/TrialGPT/trial_info.json`: HTTP 200, **1,172,415,692 bytes, `Last-Modified: Tue, 28 May 2024 11:14:46 GMT`**, `Accept-Ranges: bytes`, no ETag or checksum file in the folder (it holds only this file and the two TREC corpora). **Its first 1,500 bytes** (a range request): one JSON object keyed by NCT ID, indented 4 spaces, each value holding `brief_title`, `phase`, `drugs`, `drugs_list`, `diseases`, `diseases_list`, `enrollment`, `inclusion_criteria`, `exclusion_criteria`, `brief_summary`, ... in NIH's format | `curl -I`; `curl -r 0-1500`; the folder's index |
| The laptop | WSL shows **7 GB** of RAM and 2 GB of swap, 22 threads, **883 GB free**; RTX 4050 Laptop GPU, 6,141 MiB, driver 621.24; `C:\Users\sjtroxel\.wslconfig` holds only `networkingMode=mirrored` (no memory line) | `free -g`, `df -h`, `nvidia-smi`, the file |
| Anthropic's `count_tokens` | free and already built (`run/backends.count_input_tokens`, Phase 1); **its rate limit for this account is unverified** (not in the claude-api reference, cached 2026-11-03) | the code; the reference |

**The bits-per-weight loose end (KNOWN-GAPS, carried item (4)) closes here.** The 3.4 GB `ollama list` shows is the
model layer plus the 676 MB vision projector. The model layer alone is 2,648,593,216 bytes × 8 / 4,326,350,848 weights
= **4.90 bits a weight**, which is what `docs/local-inference-explained.md` says. The explainer is right; §12 adds one
line saying why the listed size looks larger.

**The test-set inputs, read 2026-12-09 for structure and counts only.** A throwaway script in the scratchpad read the
label file's `annotation_id`, `patient_id`, `trial_id`, `criterion_type`, `criterion_text` and `note` columns and the
two SIGIR files. **No label column was read** (none of `expert_eligibility`, `expert_sentences`, `gpt4_eligibility`,
`gpt4_sentences`, `gpt4_explanation`, `explanation_correctness`), and no note, criterion text or trial text was printed:
only counts and IDs. `planning/05` §2's last row allows reading test-set inputs in this phase; the label-blind rule
(scope decision 2) is about labels, and it held.

| Measured | Count |
|---|---|
| Label rows, pairs, patients | 1,015; 105; 53 |
| Patients whose note differs between their rows | **0** |
| Notes whose every line is `<n>. ` numbered 0 to n-1 | **53 of 53** |
| Notes whose last numbered sentence is the consent sentence (`benchmark/prompts/matching-v1/consent.txt`) | **53 of 53**, so the builder never appends it |
| Sentences per note | 3 to 14, median 6 |
| SIGIR patients in `sigir/queries.jsonl`; of the 53, how many are there | 59; **52** (one test patient has no entry there) |
| **The pinned Punkt re-split of `queries.jsonl`'s text, consent appended, equal byte for byte to the label file's note** | **52 of 52**: no disagreement on any note that can be checked |
| Trials in `sigir/retrieved_trials.json`; trials whose record differs between two patients' lists | 2,991; **0** |
| **Label pairs with no record in their patient's list there** | **4**: `sigir-201426`/`NCT00373048`, `sigir-201426`/`NCT00497471`, `sigir-20145`/`NCT01935141`, `sigir-20153`/`NCT01139632` |
| Of those, **trials absent from the whole file** | **3** (`NCT00373048`, `NCT00497471`, `NCT01139632`); `NCT01935141` is there under other patients, and records do not differ between lists |
| Label rows on the 3 absent trials | **28** |
| Calls built from the SIGIR file (102 pairs); criteria shown; the most in one call | 204; 1,061; **29** |
| Calls carrying no labeled judgment | **0** of 210 |
| Calls with zero numbered criteria | **2**, each carrying only one of the two rows already excluded (883 and 886) |

**How the 987 rows with a trial in the file line up with NIH's numbered criteria** (`parse_criteria`'s items, the
numbers the model answers by), the measurement that matters for alignment:

| Category | Rows |
|---|---|
| **A.** The criterion's first 60 characters equal exactly one numbered criterion's | **900** (865 of them equal in full) |
| **B.** No prefix match, but the criterion text lies inside exactly one numbered criterion | **63** (59 a fragment, 4 a whole sentence of it) |
| **C.** The prefix matches two or more numbered criteria **with identical text** | **8** |
| **D.** The prefix matches two or more, and the full text picks exactly one | **3** |
| **F.** None of those: not found in that kind's text (6), contains whole numbered criteria (3), matches on 30 characters but not 60 (1), in the raw text but in no numbered criterion (1) | **11** |
| The two excluded rows (883 with no text, 886 "none"; *as built, step 1:* 883's text is **null**, not an empty string, and no row's is empty) | 2 |
| **E (overlapping A and B).** Numbered criteria that A or B would give **more than one judgment** | **12 criteria, 32 judgments** |

The 87 B, C, D and F rows sit on 29 trials, up to 11 on one.

## 3. Where the measurements differ from the scope doc, and the amendments

Each is put to him here, and written into the scope doc as a dated amendment block on his approval.

1. **"The 44" is not the review's size.** `planning/01` §2's "971 of the 1,015 match on the first 60 characters"
   (12/01; its method is not recorded) does not reproduce as a match to a *numbered criterion*. By that definition,
   the review is **85 rows plus the 28 on the absent trials, about 113**, and its largest part, B, has one obvious
   candidate each. The sample of 100 is drawn from **A's 900**, not "the 971". DoD 3 reads "every row outside A
   decided with its reason and read by him". The rule of three is unchanged.
2. **3 trials are missing, not 4.** The fourth pair's trial is in the file under other patients, with an identical
   record; the builder takes it from there and records that it did.
3. **Decision 3's risk did not happen.** The pinned Punkt reproduces the label file's numbering exactly on every note
   that can be checked. The label file's numbering still governs (one patient can only be numbered from it), and the
   methods page can say the two agree.
4. **Ollama moved under us** (0.40.17 to 0.40.21). Phase 1's truncation measurement must be re-run on the version the
   phase ends on, with the chosen model exported (scope finding 5 planned the re-run; the version change makes it
   required). And Ollama's own update must be held still before Phase 3 (§10.4).
5. **The library model carries sampling parameters our requests do not override**, among them `presence_penalty
   1.5`, which acts even at temperature 0 and penalizes repeating the same label words across criteria. `planning/07`
   §5 says only "temperature 0, seed fixed". D3.
6. **The export has one route to `q4_k_m`, not two.** The scope doc's "Unsloth's GGUF export or llama.cpp's converter"
   are the same converter (Unsloth calls llama.cpp's), and Ollama's own import no longer makes `q4_K_M`. And the
   publisher's model is a vision-language model whose text model and vision projector convert separately, which
   answers scope finding 7's first question in part: the text-only export simply does not write the projector.

## 4. The layout

```
src/nightingale_coxcomb/
    instrument/                    frozen by Phase 2.5's lock
        request_builder.py         + build_test(): SIGIR label-file patients only; refuses TREC; one prompt path (§6.1)
        sentences.py               + NUMBERING_LABEL_FILE, from_label_file(): reads the numbering, never makes it (§6.1)
        request_body.py            + the local arms' sampling options, sent explicitly (D3); think taken as a parameter (§9)
        alignment.py               NEW: reads the alignment map, applies it: parsed replies -> one Prediction per judgment (§7.6)
    testset/                       NEW, not instrument: builds files the lock hashes; never imported by run/
        trial_info.py              the 1.17 GB file's index and reader, standard library only (§5.2)
        notes.py                   narrow reader 1: patient_id and note, nothing else (§5.3)
        criteria.py                narrow reader 2: the five criterion-text columns, never a label (§5.3)
        build.py                   the test-set builder and its check (§6)
        align.py                   the label-blind review: categories, proposals, the sample, the map's writer (§7)
        tokens.py                  the open model's tokenizer count, the only importer of `tokenizers` (§10.2)
    run/cli.py                     + count-tokens (his terminal), pick-bakeoff, local --settings --calls (§9, §11)
benchmark/
    inputs/manifest.toml           + trial_info.json (on request), + Qwen3.5-4B's tokenizer.json (§5.1, §10.2)
    testset/testset-v1.jsonl       the 210 calls, one per line, write-once (§6.2)
    testset/testset-v1.toml        its inputs' hashes, counts and the file's own hash
    testset/trials-from-trial-info-v1.json   the 3 records, exactly as sliced, with their offsets (§5.2)
    alignment/alignment-v1.jsonl   each kept judgment -> request ID and criterion number, with the rule that placed it
    exclusions/exclusions-v2.toml  v1's two rows plus the review's, each with its reason and source
    export/                        the pinned export script, its tool versions, the Modelfile (§8)
    settings/bakeoff.toml          the bake-off's candidates, calls and options (§9)
docs/
    quantization-explained.md      the plain-English layer (§12)
    phases/evidence/phase-2/       the review sheet, the export record, the bake-off and the counts
```

**The root stays at 15 of 16.** New architecture rules (`tests/test_architecture.py`, each shown failing first):
`testset/` is never imported by `run/` or `instrument/`; `run/` never opens `benchmark/testset/` (a read of the path
is refused by a test over the source, as the `SIGIR` guard is); only `testset/tokens.py` imports `tokenizers`; only
`testset/criteria.py`, `testset/notes.py` and `instrument/labels.py` import `pyarrow`; `testset/trial_info.py` is
standard library only.

**Why the readers and the builder are not in `instrument/`:** the lock freezes what decides a figure. The test set,
the map and the exclusion list are frozen as files by their hashes, and `testset-check` proves the files come from
the code; what turns a reply into a scored judgment (the request builder that makes each call, the map's applier) is
in `instrument/`, so the lock freezes it as code too.

## 5. The inputs

### 5.1 `trial_info.json`, fetched on request (scope decision 7, finding 8)

- **A new manifest source, `nih-ftp`,** with no pin: the FTP folder has no commits or revisions, so the URL is fixed
  and the file is anchored by `bytes` (1,172,415,692), a new field **`last_modified`** (`2024-05-28T11:14:46Z`; *as built,
  step 1: recorded, not checked against the server at a later download*, since the recorded `sha256` pins the bytes
  exactly and a changed file fails on its hash whatever its date; refused on a pinned source) and its `sha256`, **trusted on first use**: the
  first download's hash, recorded the day it is taken. `parse_manifest` allows a pinless URL for this source only,
  and requires `last_modified` there.
- **A new field `on_request = true`**: `make fetch` skips it and says so; `fetch --only nih-trial-info` fetches it.
  CI never fetches it (`IN_CI` unchanged for it; `tests/test_ci_inputs.py` checks the workflow does not name it).
- **The first download (Opus, step 1):** `curl` to the scratchpad, size and `Last-Modified` checked, SHA-256 taken,
  the manifest entry written with it, the file moved into `benchmark/inputs/raw/nih-ftp/`, then `fetch --only`
  verifies it like any other input. About 1.2 GB; minutes on his connection.

### 5.2 The reader and the extract (`testset/trial_info.py`)

`fetch.read_verified` reads the whole file into memory once (1.17 GB; WSL has 7 GB) and hashes it, as every input is
read. `json.loads` of all of it would build several gigabytes of Python objects, so the reader does not parse the
whole file. **Every top-level key sits on its own line as `\n    "NCT<8 digits>": {`** (`json.dump` with an indent of
4); a JSON string can hold no raw newline, and nested keys are indented 8 or more, so that byte pattern can only be a
top-level key. The reader:
- builds an index of every such key's offset in one pass (`re.finditer` over the bytes), and **refuses a key that
  appears twice** or a file that does not start with `{` and end with `}`;
- reads one trial by slicing from its key to the next key (or the closing brace), dropping the trailing comma, and
  `json.loads` of that slice alone, which must be a JSON object;
- a test builds a small file in the same shape, with a trap (a string value holding `"NCT..."` text), and checks the
  index, the slices and that `json.loads` of the whole small file gives the same records.

**The extract.** The 3 absent trials are written to `benchmark/testset/trials-from-trial-info-v1.json`: for each, the
NCT ID, its byte offset and length in `trial_info.json`, the SHA-256 of the slice, and the record itself; the file
names `trial_info.json`'s SHA-256. **So CI and a stranger can rebuild the test set without the 1.17 GB file**, and
`testset-check --with-trial-info` (on request, not in CI) proves the extract equals the slices. The builder gives each
extracted record the `NCTID` key from its index key (the SIGIR file's records carry it; `trial_info.json`'s do not), and
records that it did.

**Tripwire, not a decision (§16 choice 2):** the builder also compares, for the other 102 pairs, the SIGIR file's
record with `trial_info.json`'s on the fields `print_trial` reads. If they differ on more than 5 trials, the build
stops and the question goes to him (which file NIH's labels were made from); if not, the SIGIR file stays the source
(it is the file NIH's `run_matching.py` reads for this cohort) and the count is recorded.

Phase 5 reuses this reader for the splitter's known answer (its finding 5).

### 5.3 The two narrow readers (Phase 1.5 scope amendment item 2)

As `instrument/labels.py` is built: verified bytes, `read_table(..., columns=list(COLUMNS))`, the result's names
checked to be exactly `COLUMNS`, plain frozen records out, errors that name a row's ID and field and never a value.
- **`testset/notes.py`**: `COLUMNS = ("patient_id", "note")`. Returns one note per patient and **refuses a patient
  whose rows disagree** (0 today).
- **`testset/criteria.py`**: `COLUMNS = ("annotation_id", "patient_id", "trial_id", "criterion_type",
  "criterion_text")`. Returns one record per row.

Each has the label reader's tests: the constant pinned; a recording stand-in sees exactly those columns asked for;
a parquet fixture whose label columns hold a sentinel string comes back with the sentinel nowhere in the result.
**No module outside `instrument/labels.py` names a label column** (a test greps `src/` for the six names). The
memorization probe (Phase 3) reads its notes through `notes.py`.

**CI gains the SIGIR file** (`sigir-retrieved-trials`, 8.6 MB) in `IN_CI` and the workflow's `--only` list, cached as
the label file is, so `testset-check` runs in CI. `sigir-queries` is not needed (the label file's notes govern).

## 6. The test-set builder (`testset/build.py`)

### 6.1 One prompt path, opened for building only

- **`sentences.from_label_file(patient_id, note, consent)`** reads the label file's numbering and never makes it: every
  line must be `<n>. <text>` with n running 0 to the last, and the last sentence must equal the consent sentence; any
  other note is refused, naming the patient. It returns a `NumberedNote` with `numbering = "label-file"`.
- **`request_builder.build_test(...)`** takes the same arguments as `build` and a `test_ids` set (the label file's 53
  patients). It **refuses any patient not in `test_ids`, and any TREC patient**, and a note whose numbering is not
  `label-file`; then it calls the same private function `build` uses, so a test call and a TREC call are made by one
  code path with one prompt. `build` is unchanged and still refuses every SIGIR patient.
- **The dev runner still refuses every SIGIR patient** (`backends.check_calls`, unchanged), and the official gate
  stays closed. No runner command can read `benchmark/testset/` (§4's rule). A test builds a test call and hands it to
  `check_calls`: refused.

### 6.2 The files

- **`testset-v1.jsonl`**: one call per line, sorted by request ID, each line the canonical serialization of
  `request_builder`'s request body inputs: `request_id`, `patient_id`, `nct_id`, `kind`, `system`, `user`,
  `criterion_count`, `prompt_version`, `prompt_sha256`, `numbering`, and `trial_source` (`sigir-retrieved-trials`,
  `sigir-retrieved-trials (another patient's list)` or `trial-info`). 210 lines, about 1 MB. Write-once: a change is
  `testset-v2`. Excluded from the two pre-commit fixers (Phase 1 scope amendment item 9; the test in
  `tests/test_precommit_config.py` gains it).
- **`testset-v1.toml`**: the SHA-256 of every input the build read (the label file, the SIGIR file, the extract, the
  prompt's hash), the build's code version, the call count, criteria shown, the largest criterion count (scope finding
  9), the calls with zero criteria, and the JSONL's SHA-256.
- **`make testset`** writes both once (refuses to overwrite); **`make testset-check`** rebuilds in memory and compares
  byte for byte, in `make check` and CI (about a second).

### 6.3 What the build records for later phases

The largest criterion count (Phase 2.5's `max_tokens` rule); the 2 calls with zero numbered criteria, each holding only
an excluded row (KNOWN-GAPS carried item (1), "calls with no criteria", is Phase 2.5's to decide; these 2 are its test-set
instances); the Punkt agreement (52 of 52) and the one patient numbered from the label file alone, for the methods page.

## 7. Alignment, label-blind (scope decision 2; `planning/04` §1.3)

### 7.1 The rules, written before the review

Every row is placed by one rule, and the rule is recorded on its map line. The rules for B, C and E are D1; the rest
follow the scope doc.

| Rule | Rows | What happens | Read by him |
|---|---|---|---|
| **A**, a unique 60-character prefix match | 900 | matched to that criterion | a seeded sample of 100 (§7.3) |
| **B**, inside exactly one criterion | 63 | **matched to that criterion, marked "part of criterion n"** (D1a) | every one |
| **C**, identical-text duplicates | 8 | **matched to the lowest-numbered of them; two judgments on one set of duplicates take them in annotation-ID order** (D1b) | every one |
| **D**, the full text picks one | 3 | matched to it | every one |
| **E**, a criterion that would carry two or more judgments | 12 criteria, 32 judgments | **every judgment on it excluded**: one answer cannot be scored as two judgments that may have different labels, and whether they do could only be seen by reading the labels (D1c) | every one |
| **F**, none of the above | 11 | **excluded with its reason**, unless he finds the match by eye, which is then recorded as his match with its reason | every one |
| On the 3 trials from `trial_info.json` | 28 | the same rules, once the records are read | every one outside A |
| 883, 886 | 2 | stay excluded (v1) | no |

"Every one" means he reads that row's criterion text beside its trial's numbered criteria and the proposal, and
either agrees or overrules, with a reason. **About 113 rows**, an hour or two, in his own time; nothing else waits on it
except the map (§14). **[As built, 2026-12-09: 221 answer lines: his read 91, the sample 100, and the rest of A 30
(§7.3's check of all of A, put in the same sheet); §14a.] [Amended 2026-12-09 ~2:40 PM (his; the scope doc's amendment of that day): "read by him" in this table and in §7.3-§7.4 now means: every answer filled by Claude (Opus 5.5), label-blind, and the disagreements and their one policy decided by him; §14a, step 3b.]**

### 7.2 The review sheet (`testset/align.py`)

Reads the criterion texts through `criteria.py` and the trials through the builder, never a label. Writes
`docs/phases/evidence/phase-2/alignment-review.md`: for each row outside A, its annotation ID, patient, trial and kind;
the criterion text; the trial's numbered criteria of that kind; the rule, the proposal and the reason. Rows are grouped
by rule, so he reads like with like. **His answer goes in the sheet** (a column he fills: `agree`, or his match or
exclusion and reason), and `align.py` reads the sheet back into the map. Committed with the map: it is the record that
alignment was decided without the answer key in view.

### 7.3 The sample of A

**100 of the 900, drawn by `random.Random(20261202)` over A's rows sorted by annotation ID** (the project's evaluation
seed, `planning/07` §3). Before the eye check, code flags any sampled row whose full text differs from its criterion's
(35 of the 900 do); he reads all 100. **If none is wrong, A's error rate is under about 3% at 95% confidence; if any is
wrong, all 900 are checked**, code first (every A row whose full text differs from its criterion's, and every A row
whose prefix is shared by a criterion of the other kind), then by eye on what the code flags. **[As built,
2026-12-09: A is 927 rows, 922 after E (the pool); 34 of the 922 differ (not 35 of 900), 4 in the sample and 30
outside; 0 share a prefix with the other kind. Opus's check found sampled row 307 wrong, so the 30 are in the sheet
now and he reads them with the rest; §14a.]**

### 7.4 The files

- **`alignment-v1.jsonl`**: one line per kept judgment: `annotation_id`, `patient_id`, `trial_id`, `kind`,
  `request_id`, `criterion_number`, `rule`, and, for B, C, D and his own matches, a short `note`. Sorted by annotation
  ID; write-once.
- **`exclusions-v2.toml`**: v1's two rows unchanged, then each E and F exclusion with its reason and source (`Phase 2
  IMPLEMENTATION doc §7.1, rule E; read by him 2026-12-..`; *as amended 2026-12-09: filled by Claude, decided by him*). v1 stays on disk; `score.py`'s default moves to v2.

**[As built, 2026-12-09 (step 3c): v2 holds 56 entries, v1's two first, with 883's reason corrected to "missing (null
in the label file)", step 1's finding; then the review's rows, sorted by annotation ID. Each map line's keys sit in
sorted order, because the map reuses the canonical JSON writer, as the build prompt asked; `parse_map` checks the set
of keys, not their order. §14a.]**

### 7.5 The final N

1,015 less v2's rows. On today's counts: 1,013, less E's 32, less F's 11 (unless he matches some by eye), less any of
the 28 that rules E or F take, so **at most about 970** (the build gives the number). `make score` is re-run on v2, so `reference-gpt4.json` gives GPT-4's
re-score on the final N; `page.json` changes only in its hashes and its after-exclusions figure, which the page does
not show (§16 choice 5: no redeploy in this phase).

**[As built, 2026-12-09 (step 3c): N = 959 (1,015 less v2's 56); GPT-4 842 of 959 = 0.878, the floor 624 of 959;
`page.json` changed in that figure and its instrument hashes only, and was not redeployed. §14a.]**

### 7.6 The applier (`instrument/alignment.py`)

`load_map(path)` reads the bytes once, hashes and parses them; `check_map(map, judgments, exclusions, testset)` refuses
unless **every judgment of the label file is in exactly one of the map and the exclusion list**, each map line's
patient, trial and kind equal its judgment's, its request ID is in the test set with that kind, and its criterion
number is below that call's count; and **no two map lines share a request ID and criterion number** (rule E's
guarantee, by construction). **[As built, 2026-12-09: his `match` answers could break that guarantee, so `make
align-status` already refuses (exit 1) any two judgments projected onto one criterion, while he reads; §14a.]** `predictions(map, parsed)` turns each call's parsed answers into one `Prediction` per
judgment through Phase 1.5's `from_answer`, passing a call-level failure to every judgment of the call, and refuses a
judgment with no call. Tests on constructed maps and calls; one test runs `check_map` over the real files in CI. This
closes Phase 1.5's "reply → parse → align → `Prediction`" (its IMPLEMENTATION doc §17).

## 8. The export, first, timeboxed (`planning/05` §4.5, `planning/09` F4)

### 8.1 The path

All tools outside the project's environment, in a throwaway venv and checkout under `~/nc-export/` (never in
`uv.lock`); the script and the record committed under `benchmark/export/`, so Phase 4 runs the same steps on the
rented machine.
1. **The weights:** the two safetensors files and every non-weight file at revision `851bf6e...`, by `curl` from
   `resolve/<revision>/`, each checked against the tree's size and LFS SHA-256 (about 9.3 GB).
2. **The tools:** llama.cpp at one build tag, chosen on the export day as the newest build at least 7 days old whose
   `conversion/qwen.py` registers `Qwen3_5ForConditionalGeneration`; its commit, `convert_hf_to_gguf.py`'s SHA-256 and
   the pip freeze of its requirements recorded; `llama-quantize` from the same tag's `ubuntu-x64` CPU tarball, its
   SHA-256 recorded.
3. **Convert:** `convert_hf_to_gguf.py <weights> --outtype bf16 --outfile base-bf16.gguf`, text model only (no
   `--mmproj`), under `/usr/bin/time -v` for its peak memory; **quantize:** `llama-quantize base-bf16.gguf
   base-q4_k_m.gguf Q4_K_M`; the GGUF's SHA-256 and its tensor-type counts (from `gguf`'s reader) recorded.
4. **Load:** a committed Modelfile, `FROM ./base-q4_k_m.gguf`, `TEMPLATE {{ .Prompt }}`, `RENDERER qwen3.5`, `PARSER
   qwen3.5`, and the library copy's parameter lines (D3 makes the requests set them anyway); `ollama create
   nc-qwen3.5-4b-base`. `POST /api/show` on both models, compared field by field except the weights.
5. **"Parses like the library copy"** (`planning/08` L4): both copies answer the same 20 bake-off calls (§9) at the same
   settings; **the exported copy passes if its count of calls that parse in full is no more than one below the library
   copy's** (§16 choice 3). The two copies' label agreement is recorded for the methods page; it is not a score.

**Memory.** The converter loads tensors lazily by default, so its peak may be far under the 10 GB `planning/05` §4.5
estimated (*unverified*). **WSL's 7 GB is tried first.** If the converter is killed for memory, his edit: add
`memory=12GB` under `[wsl2]` in `C:\Users\sjtroxel\.wslconfig`, then `wsl --shutdown` from Windows, then the step again.

### 8.2 The timebox and the fallback (D4)

**One session: three hours of his and Claude's time from the first converter command**, the downloads done beforehand
and not counted. Inside it, in order: the path above; if Ollama will not load the file, whether llama.cpp's own
`llama-cli` loads it (that says whether the file or Ollama is the problem, for the record). **If the session ends
without step 5 passing, the fallback is taken the same day:** the base arm is the library `qwen3.5:4b`, its provenance
saying so; arm 5 moves to v1.1 in `ROADMAP.md`; and the record says what failed. A rental is not part of this path
unless memory is the only failure and the `.wslconfig` line did not fix it (then it is his decision, from Phase 4's $8,
`planning/05` §4.5 step 0).

**[Patched 2026-12-09 ~5:25 PM (his, as recommended): the session is split from step 5's check.** Step 5 of §8.1
needs the bake-off's calls and D3's sampling options, which are step 5's code (§14), not yet built at the export. **The
timeboxed session covers §8.1 steps 1-4 and a smoke check:** the skeleton's TREC pair (2 calls, `skeleton.toml`)
through both copies with byte-identical request bodies, both parsing in full. **The 20-call "parses like" check runs in
step 5's bake-off**, where the exported copy is a candidate anyway, and the fallback rule above applies there if it
fails. If the session's own part fails (the converter, the quantizer, the load or the smoke check), the fallback is
taken the same day, as written.**]**

**[As run, 2026-12-09 ~5:41 PM: the session took about 21 minutes. The exported copy loads fully on the GPU and
parses in full on both smoke calls. The library copy failed the inclusion call (malformed JSON), the same call it
failed in Phase 1, so the rule's "both copies" letter failed on the library copy. **His call: the export's part is
passed**, and step 5's bake-off is the head-to-head. `benchmark/export/record.md`; §14a, step 4.]**

## 9. The bake-off (`planning/01` §4, `planning/04` §1.5, §1.8)

- **Calls:** `pick-bakeoff` draws **4 TREC 2021 patients by `random.Random(20261209)`** over the sorted patient IDs,
  then **5 calls per patient by the same generator**, plus **the TREC call with the most criteria**: 21 calls, written
  to `benchmark/settings/bakeoff.toml` with the seed. Never redrawn. **[Patched 2026-12-09 ~6:05 PM (his, as
  recommended): the 21st call is the TREC call with the most criteria at or below the test set's largest (29), ties
  broken by the lowest request ID: `trec-202111__NCT00625846__exc`, 29 criteria.** TREC's largest call has 141
  criteria (762 of the 30,874 TREC calls are over 29), so every model would be cut off on it at the 4,096 reply cap,
  and it would test nothing the test set presents. The 20 seeded calls are drawn from the rest. The same question
  stands for Phase 2.5's pilot, whose fixed call is "the TREC 2021 call with the most criteria" (Phase 2.5 decision 3,
  `planning/03` §5) and for §11's count of it: **open, for Phase 2.5's IMPLEMENTATION doc; KNOWN-GAPS carries it.**]**
  **[Patched 2026-12-09 ~6:20 PM (his, as recommended): no seeded call has more criteria than the test set's
  largest (29) either, and none has zero** (1,278 TREC calls have none; they test nothing). The first draw held
  `trec-202172__NCT01969136__exc` at 36 criteria, beyond anything the test set presents, which a wordy model could
  lose to the reply cap and so to D5's count. **No model had seen that draw and nothing was committed**; it was
  redrawn under this rule, which only criterion counts informed. The same 4 patients come out (`trec-202142`,
  `trec-202152`, `trec-202158`, `trec-202172`) and the same first 5 calls; 136 criteria in all (was 183), the
  largest seeded call 21. `pick-bakeoff` takes 29 from a literal in `run/cli.py` that a test checks against
  `benchmark/testset/testset-v1.toml`, so no run/ module names the test set's folder (Sonnet's build had added an
  exception to that architecture rule; Opus's review took it out).]**
- **Candidates:** `qwen3.5:4b`, `gemma4:e4b` (pulled first, about 6.6 GB) and `qwen3:8b`, each from the library; then
  the exported copy (§8.1 step 5). `local --settings benchmark/settings/bakeoff.toml --model <name> --calls bakeoff
  --run <id>`: Phase 1's runner and backend, its every check, one run folder per model, committed as Phase 1's were.
- **Settings:** thinking off, temperature 0, seed 20261209, the explicit sampling options of D3, `num_ctx` **16,384**
  (larger than the final size will be, so a model that fits here fits at the final size) and `num_predict` 4,096.
- **Measured, per model:** `ollama ps`'s GPU share and memory while it answers; seconds per call and per criterion
  (the one-time load apart); calls that parse in full, and each failure kind; visible reply tokens per criterion
  (`eval_count` over the call's criterion count), the input to §10.1; and, **for the methods page only**, 3 of the
  calls again with thinking on (`num_predict` 8,192), timed. The thinking-on replies are kept and used for nothing.
- **The choice (D5):** written before the runs. **Qwen3.5-4B, unless it does not fit fully on the card at the final
  context, or another candidate that does fit fully parses in full on at least 3 more of the 21 calls.** His choice
  either way, recorded beside the measurements. If another model is chosen, §8 runs again for it. **[Decided
  2026-12-09 ~7:43 PM (his, as the rule gives): Qwen3.5-4B.** It fits fully and parses 18 of 21 in full; `gemma4:e4b`
  parses 20 (2 more, under the rule's 3, and its fit cannot be confirmed); `qwen3:8b` does not fit (54%). §14a, step
  5.]**
- **Valid output at all:** if no candidate produces NIH's format on most calls, `planning/07` §5's output-format row is
  reopened for every arm before the tag (scope, "not in this phase"); this phase stops and brings it to him.

## 10. The context size, the reply cap, and the truncation check

### 10.1 The rule (D6)

**[Revised 2026-12-09 ~7:50 PM (his, as recommended, after the bake-off): fixed sizes, not the formula below.
`num_predict` 8,192 and `num_ctx` 16,384, for both local arms**, provided the largest test prompt (§10.2: the code's
count plus the measured overhead) plus 8,192 fits in 16,384; if it does not, `num_ctx` rises to the next 1,024 that
fits and the GPU share is measured again there. Why: the formula's input, "the largest visible reply tokens per
criterion", was 581 on the library copy and 1,566 on the export (each a 1-criterion call that did not parse), giving
25,344 or 68,224; limited to calls parsed in full it was 312 or 144. It turns one rambling short call into a setting.
What the bake-off did measure: the longest reply was 3,144 tokens (the export, the 29-criterion call, parsed in full,
77% of 4,096), so 8,192 is 2.6× it and about the Claude arms' 8,000; and the export fits fully on the card at 16,384
(3.42 GB). A reply that loops to the cap costs about 2.5 minutes at about 51 tokens a second, and no money. §10.2's
calibration still gives the overhead, and its count still gives the largest prompt, for the proviso and §10.3. The
formula, as first decided, for the record:]**

- **`num_predict`** = the bake-off's largest visible reply tokens per criterion for the chosen model × the test set's
  largest criterion count (29), × 1.5, rounded up to the next 256.
- **`num_ctx`** = the largest test prompt's tokens in the chosen model's own tokenizer (§10.2), plus the chat template's
  measured overhead, plus `num_predict`, × 1.2, rounded up to the next 1,024; at least Phase 1's floor of 2,048.
- The same two numbers for both local arms; written into the settings file Phase 2.5 freezes.

### 10.2 Counting without a model (scope finding 5)

- **The tokenizer:** Qwen3.5-4B's `tokenizer.json` at revision `851bf6e...`, added to the manifest under a new source
  `hf-qwen` (pinned like the label file's revision), read through `fetch.read_verified` by `testset/tokens.py` with
  `tokenizers` 0.23.3, a new dependency (one wheel, no runtime dependency to check at install). **[Corrected
  2026-12-09 at step 6: the lock gained four packages, not one: `tokenizers` declares `huggingface-hub` (2.6.0),
  which brings `fsspec` and `hf-xet`. All install from wheels. The code never imports them: the tokenizer is built
  from the verified bytes with `Tokenizer.from_str`, with no download path. Kept, as recommended: recent
  `tokenizers` releases all declare the same dependency.]**
- **The prompt as Ollama sees it:** Qwen's chat form written out in code (system turn, user turn, the assistant turn
  opened with thinking off), not by running the Jinja template; the code's count is then **calibrated on TREC calls**:
  for the bake-off's 21 calls, Ollama's reported `prompt_eval_count` against the code's count. **The difference must be
  the same constant on all 21** (that constant is the overhead §10.1 adds); if it varies, the rendering is wrong, and it
  is fixed before any test prompt is counted.
- **Then every test prompt is counted** by the code alone, never sent to Ollama, and the largest recorded.

### 10.3 The truncation check at that size

`measure-ollama` (Phase 1's) is re-run **on Ollama's version that day, with the exported model** (or the fallback):
the over-long prompt refused with HTTP 400 under `"truncate": false`, the window check, the floor. Then **the smallest
TREC call whose count is at least the largest test prompt's** is run at the fixed `num_ctx`: no refusal, the window
check passes, and its `prompt_eval_count` equals the code's count plus the overhead. If 0.40.21 no longer refuses an
over-long prompt, this phase stops and the rule comes back to him and Opus, as it did on 12/07.

**The reference count is not added to the per-call check** (D7): the refusal and the window check already stop a
truncated or window-filled reply, and the count would put the tokenizer in the run path. The count serves the sizing
and this proof.

### 10.4 Holding Ollama still

Before Phase 3's local runs (Phase 3 Delivers 3 stops a run on a version change), Ollama's automatic update is turned
off in the Windows app, his step, checked live then (*how the current app exposes it is unverified*). Phase 2 records
the version its measurements were made on; Phase 2.5's lock records the version and the digest.

## 11. The Claude counts (`planning/03` §6 check 2)

- **`count-tokens`**, a new runner command, **run by him in his own terminal** (the key typed into `getpass`, as
  `models-check` is): every test call's body, for each of the three Claude models, through
  `backends.count_input_tokens`, the free endpoint. **It reads `testset-v1.jsonl`, which no other runner command may**,
  and it is the only one: a dated exception to §4's rule, with its own test, because a count returns a number and no
  answer (scope finding 5). It also counts the TREC call with the most criteria (the pilot's fixed call); the pilot's 4
  seeded calls are counted by Phase 2.5's runner when they are drawn (§16 choice 4).
- One call at a time, a pause between calls, a 429 stopping the command with the counts so far saved and a rerun
  skipping them (the rate limit is unverified). 633 calls. **[Step 6, 2026-12-09: 636, two TREC calls a model, not
  one: the one with the most criteria and `trec-202111__NCT00625846__exc` (29), since which is the pilot's fixed
  call is open (KNOWN-GAPS). The rate limit, checked live: 5,000 requests a minute at the lowest tier, free and
  separate from message creation, so the 0.2 s pause is far inside it.]** Writes `docs/phases/evidence/phase-2/token-counts.json`.
- **Line 2 re-projected** on the real input counts: the input share of `planning/03` §3.1's scenarios recomputed from
  the counts at the live Batch prices (`benchmark/prices.toml`), output still the scenarios' estimate; a dated patch to
  `planning/03` §2.1 and §3.1 replaces the 3.5-characters-per-token figures.

## 12. The plain-English explanation (`docs/quantization-explained.md`)

What bf16, GGUF and `q4_k_m` mean; why the base arm is exported from the publisher's weights rather than downloaded
from Ollama's library (so the base and fine-tuned arms differ only by the adapter); what the vision projector is and
why the listed size looked larger than 4.9 bits a weight (§2); the sampling options and why they are pinned (D3). With
a short check; his answers, and Q2 of the local-inference check revisited (KNOWN-GAPS), go with it.

## 13. Definition of done, and the proof of each

| # | Scope doc item (as §3 amends it) | Proof |
|---|---|---|
| 1 | The missing pairs found or excluded; `trial_info.json` pinned | the manifest entry; the extract; `testset-check --with-trial-info` once |
| 2 | The test set built and hashed, numbered from the label file, the Punkt agreement recorded, criterion counts recorded | `testset-v1.*`; `make testset-check` in CI |
| 3 | Every row outside A decided with its reason and read by him (*amended 2026-12-09: filled by Claude, the disagreements his*); the sample of 100 (and all 900 if it fired); the map and v2 committed; the final N known; no label displayed | the review sheet with his column filled; `check_map` in CI; the readers' tests |
| 4 | Token counts for every test call per Claude model and the pilot's fixed call; the largest prompt in the open model's tokenizer; the largest criterion count; line 2 re-projected | `token-counts.json`; the tokenizer evidence; `testset-v1.toml`; the `03` patch |
| 5 | The export parses like the library copy inside one session, or the fallback taken and arm 5 in v1.1 | `evidence/phase-2/export.md`; `ROADMAP.md` if the fallback |
| 6 | The bake-off measured, his choice recorded, the context size fixed, the truncation check passing at that size | `evidence/phase-2/bakeoff.md`; the settings; the re-run of `measure-ollama` |
| 7 | `make check` and CI green; $0 (or a rental in the ledger) | CI's run on the closing commit; `make ledger-check` |
| 8 | The explanation of quantization and the export | `docs/quantization-explained.md` |

### 13a. The DoD audit, 2026-12-09 ~9:15 PM (at the close)

Two proofs live elsewhere than the table above names: there is no `evidence/phase-2/export.md` or `bakeoff.md`. The
export's record is `benchmark/export/record.md`, and the bake-off's is §14a, step 5, with its eight run folders under
`benchmark/runs/dev/`.

| # | Met? | The proof |
|---|---|---|
| 1 | **yes** | The 4 pairs: 1 found in another patient's list, 3 trials taken from `trial_info.json` (pinned, `on_request`, SHA-256 `7e927cd9...`); the extract `benchmark/testset/trials-from-trial-info-v1.json`; `testset-check --with-trial-info` ran once and passed (step 2) |
| 2 | **yes** | `benchmark/testset/testset-v1.jsonl` and `.toml`, numbered from the label file; the Punkt re-split agreed on 52 of 52 checkable notes (§2); criterion counts in the `.toml` (largest 29); `make testset-check` in `make check` |
| 3 | **yes, as amended** | Every row outside A, the sample of 100 and the rest of A decided with reasons in `evidence/phase-2/alignment-review.md` (filled by Opus, his amendment of 2026-12-09; he decided the 16 disagreements and the heading-span policy); `alignment-v1.jsonl` and `exclusions-v2.toml` committed; `make align-check` in `make check`; **N 959**; no label read or displayed in the review |
| 4 | **yes** | `evidence/phase-2/token-counts.json` (636 counts: every test call per Claude model, and both candidate pilot calls); `evidence/phase-2/local-token-counts.json` (the largest prompt in Qwen3.5-4B's tokenizer, 1,930); the largest criterion count, 29, in `testset-v1.toml`; `planning/03` patched (line 2, central $9.17) |
| 5 | **yes** | `benchmark/export/record.md`: the export loads fully on the GPU and parsed in full on both smoke calls, in about 21 minutes of the three-hour box; the bake-off's check (§8.1 step 5) passed, 19 of 21 in full against the library copy's 18. No fallback, so arm 5 stays in v1 |
| 6 | **yes** | The bake-off measured (§14a step 5); **D5, his: Qwen3.5-4B**; the context size fixed by D6 as revised (§10.1: 16,384 and 8,192; the proviso holds at 1,930 + 8,192); the re-run of `measure-ollama` with the proof call passing on 0.40.21 (`evidence/phase-2/ollama-measure-export.json`). The two numbers go into the settings file Phase 2.5 freezes; no settings file carries them yet |
| 7 | **yes, pending one read** | `make check` exit 0 at the close, 2,419 passed; CI green through `07ad3e4`. **Item 7's CI run on the closing commit is read after his commit.** `docs/spend-ledger.csv` unchanged since `a3e8fcd` (Phase 1), no rental: **$0** in this phase |
| 8 | **yes** | `docs/quantization-explained.md`, with a four-question check that also revisits Phase 1's Q2 (his answers pending) |

**No test patient was sent to any model in this phase.** The only things sent anywhere about the test set were its
prompts to Anthropic's free counting endpoint (§11, the dated exception, scope finding 5), which returns a number and
no answer.

## 14. Order of work

| Step | What | Who | Commit |
|---|---|---|---|
| 0 **[done 2026-12-09 ~11:47 AM: all seven as recommended; the scope amendment and the `07` patches applied]** | He reads this doc and takes D1-D7; the scope doc's amendment block (§3) | him | C1 |
| 1 **[done 2026-12-09 ~12:30 PM; reviewed by Opus]** | `nih-ftp` and `on_request` in `fetch.py`; the first download and its manifest entry; `testset/trial_info.py` and the extract; the two narrow readers; `IN_CI` and CI's SIGIR fetch; the architecture rules | Opus (the download), Sonnet (the code, from a `scratch/` prompt); Opus reviews | C1 |
| 2 **[done 2026-12-09 ~12:51 PM; reviewed by Opus]** | `sentences.from_label_file`, `request_builder.build_test`, `testset/build.py`, the two files, `make testset`, `make testset-check` | Sonnet; Opus reviews | C2 |
| 3a **[done 2026-12-09 ~2:15 PM, two passes; checked by Opus ~2:25 PM]** | `testset/align.py`, the review sheet; Opus checks each proposal against the sheet before he reads it | Sonnet (tool), Opus (proposals) | ~~C3~~ C4 (his, 2026-12-09 ~2:33 PM: all of step 3 in one commit) |
| 3b **[done 2026-12-09 ~2:37 PM: filled by Opus (amended, his); the heading-span policy DECIDED (his), as recommended]** | **His read of every row outside A, and of the sample of 100** *(amended: Opus fills every answer; he decides the disagreements)* | Opus; him | C4 |
| 3c **[done 2026-12-09 ~3:10 PM; reviewed by Opus ~3:30 PM, fixes ~3:45 PM]** | `alignment-v1.jsonl`, `exclusions-v2.toml`, `instrument/alignment.py`, `score.py` on v2, `make score` | Sonnet; Opus reviews | C4 |
| 4 **[done 2026-12-09 ~5:41 PM: passed, his call; about 21 minutes]** | **The export session** (§8), with him for the `.wslconfig` line if it is needed | Opus, him | C5 |
| 5 **[done 2026-12-09 ~7:43 PM: code by Sonnet, reviewed by Opus; runs by Opus; D5 DECIDED (his): Qwen3.5-4B]** | `request_body` options (D3), `pick-bakeoff`, `local --settings --calls`, the bake-off runs, the summary; **his choice** | Sonnet (code), Opus (runs); him | C6 |
| 6 **[done 2026-12-09 ~8:50 PM: code reviewed, proof passed, `count-tokens` run by him, `03` patched]** | The tokenizer and `testset/tokens.py`, the calibration, the sizes, `measure-ollama` again, the truncation proof; **`count-tokens` in his terminal**; the `03` patch | Sonnet (code), Opus (runs); him (the counts) | C7 |
| 7 **[done 2026-12-09 ~9:15 PM: his answers to the check pending]** | `docs/quantization-explained.md`, version `0.2.0`, `ROADMAP.md`, `KNOWN-GAPS.md`, the DoD audit | Opus | C7 |

**The commits are his**, each after `make check` passes, `phase 2: ...`. **Steps 4-6 do not wait on his reading (3b)**:
the export and the bake-off read no test-set file. The model reminder: Sonnet for steps 1, 2, 3a's tool, 3c and 5-6's
code; Opus for the proposals, the reviews, the export session and the bake-off runs.

**Against the calendar:** Phase 2 was planned for week 2 (12/14-12/20), beside the 12/17 re-plan. It starts on
Wednesday of week 1, about five days early. Estimated 4 to 6 sessions; his reading and the export session are the
two pieces that could stretch it.

### 14a. As built (newest last)

**Step 0, 2026-12-09 ~11:47 AM (his approval).** D1-D7 all as recommended. Applied the same hour: the scope doc's
amendment block (2026-12-09, items 1-5, §3 of this doc); `planning/07`'s status line, §4 (the alignment rules) and §5
(the context-size, reply-cap and sampling rows, D1, D3 and D6).

**Step 1, the download, 2026-12-09 ~11:48 AM (Opus).** `trial_info.json` fetched by `curl` to the scratchpad:
**1,172,415,692 bytes, `Last-Modified: Tue, 28 May 2024 11:14:46 GMT`, SHA-256
`7e927cd9b6d00c2998efcf0651b713400137cb1e94e59374604a863b0dfe05eb`** (trusted on first use), then moved to
`benchmark/inputs/raw/nih-ftp/` (ignored by git). On the real file: it starts `{\n` and ends `}\n}` (no closing
newline); **448,631 top-level keys, all `NCT` + 8 digits, all distinct**, every one matching `\n    "NCT<8>": {`, and
no other key at 4 spaces, so §5.2's index holds. **All 3 absent trials are in it** (`NCT00373048`, `NCT00497471`,
`NCT01139632`), each NCT ID appearing once in the whole file. The code is handed to Sonnet from
`scratch/p2-s1-inputs-readers-prompt.md`, with one change from §5.1: `last_modified` is recorded, not re-checked
against the server, because the recorded SHA-256 already pins the bytes exactly.

**Step 1, the code, 2026-12-09 ~12:07 PM (Sonnet, from the `scratch/` prompt; reviewed by Opus ~12:30 PM).** Built as
§5 says, with these as-built facts:
- **`fetch.py`:** `nih-ftp` has no pin and requires `last_modified` (§5.1 as corrected above); `on_request` is allowed on
  any source; a plain `fetch` skips such a file and names `fetch --only <id>`; `run_check` counts them (`13 files, all
  pinned, 1,232,641,842 bytes in all (1 on request)`); `read_verified` hashes the body without copying it. `fetch --only
  nih-trial-info` verified the file in 1.9 s with no download.
- **`testset/`:** `sources.py` (the SIGIR loader: **3,141 (patient, trial) pairs over 2,991 trials**, no record differing
  between lists), `trial_info.py`, `notes.py`, `criteria.py`, and **`extract.py`, which the prompt did not list** (the
  missing pairs, the write and the check). `extract.py` joined `STDLIB_ONLY` at the review. **`Criterion.text` is `str |
  None`:** annotation 883's text is null (the file's only null; no row's text is an empty string), and it is not
  defaulted; a test pins that exactly 883 has none. Step 3's sheet and `exclusions-v2.toml`'s reason say "no text".
- **The extract** (`benchmark/testset/trials-from-trial-info-v1.json`): 4 label pairs with no record in their patient's
  list, 3 trials absent from the whole file, each with all six fields (`inclusion_criteria`, `exclusion_criteria`,
  `brief_title`, `brief_summary`, `diseases_list`, `drugs_list`) and no `NCTID` key: `NCT00373048` (offset 247,900,251,
  1,518 bytes), `NCT00497471` (268,912,157; 1,274), `NCT01139632` (373,535,189; 1,969). `extract-trials` took 1.4 s at
  1.38 GB peak memory; `check-trials` 3.1 s at 1.33 GB. A second `extract-trials` refused (exit 2) and changed nothing.
  `check-trials` takes the manifest's SHA-256 as a fourth argument and does not recompute the absent set; the CI-safe
  test pins the three IDs.
- **Opus's review added one refusal to `trial_info.index`:** the count of lines at 4 spaces opening a string must equal
  the matched keys, and the first key must sit right after the opening `{`. Before, a top-level key of another form,
  or one whose value was not an object, was skipped without a word and its bytes folded into the trial before it. The
  real file passes (448,631 of 448,631).
- **CI** fetches the SIGIR file too (`--only` twice; the cache path is a list, its key renamed, so the first run is
  cold); the workflow never names the trial file (a test). The fixers exclude `benchmark/testset/`. Five architecture
  rules, each shown failing on a temporary edit and restored.
- **`make check`:** 1,758 passed before, **1,962 after Sonnet's work** (1,954 passed and 8 skipped under `CI=true`).

**Step 2, the test-set builder, 2026-12-09 ~12:51 PM (Sonnet, from `scratch/p2-s2-testset-builder-prompt.md`;
reviewed by Opus ~12:55 PM).** Built as §6 says, with these as-built facts:
- **`sentences.from_label_file`** reads the label file's numbering and never makes one (`NUMBERING_LABEL_FILE =
  "label-file"`); anything else raises `NumberingError` (a `ValueError`) naming the patient and the line, never the
  text. **All 53 notes pass; the pinned Punkt gives the same lines on 52 of 52**; the one patient not in
  `queries.jsonl` is **`sigir-201426`**, numbered from the label file alone. This agreement is recorded by a local
  test (it skips in CI, which fetches neither Punkt nor `queries.jsonl`) and by this entry, not by the TOML.
- **`request_builder.build_test`** refuses before any text is read (an empty `test_ids` or one holding a non-`sigir-`
  ID, a patient outside it, a note not numbered by the label file), then calls the private `_build` that `build` also
  calls; `build`'s output is unchanged (the NIH comparisons pass unedited). A test call handed to
  `backends.check_calls` is refused, and `run_anthropic_standard` sends nothing for it. **A sixth architecture rule:**
  only `instrument/request_builder.py` and `testset/build.py` may name `build_test`.
- **`testset/build.py`** and `python -m nightingale_coxcomb.testset build | check [--with-trial-info]`; exit 0 ok,
  1 a difference or inputs that do not make a test set, 2 a file missing or already there. `load_inputs` also checks
  that the extract's recorded source hash equals the manifest's hash of `trial_info.json` (a read of the manifest,
  not of the 1.17 GB file). The TOML's "code version" is `builder_version = 1`, a constant, not the package version.
- **The files:** `testset-v1.jsonl` **1,008,624 bytes, 210 lines, SHA-256
  `f0dd0e1e357e160b68424e4dacd91f55e43acf2e55c064d42fe2d954bc31adc7`**; `testset-v1.toml` 1,282 bytes, SHA-256
  `90b1d79cb539688ef194d9eda540ad8767d314312e60fb1d87eb6ed5b779ad65`. **210 calls over 53 patients; 202 / 2 / 6 by
  trial source; 1,094 criteria shown; the most in one call 29 (`sigir-201520__NCT00880347__exc`); zero criteria in
  `sigir-201519__NCT00806091__exc` and `sigir-201519__NCT02213809__exc`; `NCTID` added to `NCT00373048`,
  `NCT00497471`, `NCT01139632`**: every count equal to Opus's pre-measurement. A second `make testset` refused (exit 2)
  and changed nothing; `make testset-check` takes 0.4 s and is in `make check`; `check --with-trial-info` ran once and
  passed (§13 item 1's proof).
- **The size estimate was Opus's error, not the file's:** the ~1,013,896 bytes measured beforehand put the longest
  `trial_source` string, `sigir-retrieved-trials (another patient's list)`, on every line. The same script with each
  call's true source gives **1,008,624 bytes exactly** (found 2026-12-09 ~1:25 PM; the review's first explanation,
  `json`'s default separators, was wrong). The file is 985 KB, under the large-file hook's 1,024 KB.
- **Opus's review checks** (counts only): every call's `user` holds its patient's label-file note verbatim (210 of
  210); the three extract records, with `NCTID` added, have the same keys and value types as every SIGIR record.
- **The large-file and key-check hooks pass vacuously on untracked files** (they read staged content); Sonnet ran the
  large-file hook's code with `--enforce-all` (passes at 985 KB; fails a control at 980 KB). The commit runs both for
  real.
- **`make score` was needed:** the two result files record each `instrument/` file's SHA-256, and two changed; their
  diff is those two hash lines only, no figure. They go in C2.
- **`make check`:** 1,965 passed before, **2,030 after**. Ten guards removed one at a time, each failing a test.

**Step 3a, the alignment review sheet, 2026-12-09 (Sonnet, two passes, from `scratch/p2-s3a-align-sheet-prompt.md`
and `scratch/p2-s3a2-rest-of-a-collisions-prompt.md`; checked by Opus).** Built as §7.1-§7.3 say, with these as-built
facts:
- **`testset/align.py`** places every row by §7.1's rules, label-blind (texts through `criteria.py`, trials through
  the builder); `make align-sheet` writes `docs/phases/evidence/phase-2/alignment-review.md` once (it refuses if the
  file exists, before reading any input); `make align-status` reads it back, refusing unless nothing but an answer line
  differs from the regeneration. Neither is in `make check` (the sheet changes as he fills it in); step 3c adds the
  CI check with the map. Both print counts, IDs and hashes, never a text or a reason.
- **The counts, every one equal to Opus's measurement beforehand:** 1,015 judgments, first placed A 927, B 63, C 8,
  D 3, F 12, v1 2; E takes 12 criteria and 32 judgments (A 5, B 27); placed 1,001; **kept 969 if he agrees with every
  proposal**. His read 91 (E 32, F 12, B 36, C 8, D 3), not "about 113": 27 of the 28 rows on the extract's trials are
  A. The sample: 100 from a pool of 922 (A less E's 5, a choice his to overrule).
- **Opus's check of the first sheet, ~2:15 PM:** E's 12, C's 8, D's 3 and 35 of B's 36 hold up by eye; **sampled row
  307 is wrong** (a heading plus the five numbered criteria under it, matched to the heading alone), so §7.3's
  all-of-A check fires. Also: a `match` answer can re-create an overloaded criterion (B 99 and F 100-102 all sit in one
  criterion), which `check_map` would refuse only at 3c. **His two calls, ~1:57 PM: put the 30 rows in this sheet
  now, and have `align-status` exit 1 on a collision.**
- **The second pass:** `row_flags`, one flag function for the sample and the rest; `rest_ids`, §7.3's code-first
  check; the section `The rest of A, flagged by code (30 rows)`, grouped by call with the call's numbered criteria in
  full; `projected` (his answers over the proposals; `agree` and blank keep the proposal) and `collisions` (§7.6's
  "no two map lines share a request ID and criterion number", checked while he reads). **The rest of A: 30 rows on 15
  calls, all 30 `full text differs`, 0 sharing a prefix with the other kind; 11 of the 34 differing rows also contain
  other whole numbered criteria of their call (307 in the sample, 10 in the rest).** The flag is shown only on the 34:
  annotation 511 contains another criterion but equals its own exactly.
- **Opus's check of the second pass, ~2:25 PM (counts and IDs only):** for each of the 11, none of the criteria it
  contains carries a judgment of its own, and no other judgment sits on its matched criterion: the physicians judged
  the heading and its sub-items as one rule. So no answer on these rows can collide with a row outside the sheet.
  (The "How to answer" sentence says "exclude both, or match one elsewhere"; if the other judgment were an A row
  outside the sheet, only the second is open. No such case exists on these files; left as written.)
- **The sheet:** 136,500 bytes, **SHA-256 `781150afd2bc070d043f00a7348eb6edff2cc11d8be3b7b26c335cfaae76d2ea`**, 221
  answer lines (his read 91, the sample 100, the rest of A 30), all blank; `make align-status` on it: kept 969,
  collisions none, exit 0. The first sheet (`447eae3c...`, 191 answer lines, none filled in) was deleted and written
  again, its blankness checked by hash and count first. Every pre-commit hook passes on the new one, unchanged.
- **`make check`:** 2,030 passed before step 3a, 2,088 after the first pass, **2,099 after the second** (2,090 passed
  and 9 skipped under `CI=true`, none in `tests/test_align.py`).

**Step 3b, the answers, 2026-12-09 ~2:40 PM (Opus fills, amended; DECIDED by him ~2:37 PM, as recommended).** **His decision, ~2:26 PM:
Opus fills all 221 answer lines; an outside model through OpenRouter was offered and declined** (he accepts that
Claude checking rules Claude wrote is weaker than an independent read). Opus read every row of the sheet, label-blind,
and wrote the answers into a copy of the blank sheet first. **His call, ~2:33 PM: no C3; all of step 3 (3a, 3b, 3c) lands in C4**, so the blank sheet is never committed. It is not lost: it is the regeneration `align-status` compares against (SHA-256 `781150af...d2ea`, above), byte for byte from the committed code and inputs. The answers were copied in at ~2:35 PM (sheet SHA-256 `854306ec...0a61`):
- **205 `agree`, 3 `match`, 13 `exclude`** (16 answers differ from the proposals); `align-status` on the copy: kept
  **959**, collisions none, exit 0.
- **The three matches (F):** 299 to criterion 0 (it differs only by "lactifying" for "lactating"), 744 to criterion 3
  ("or" for "of"), 873 to criterion 0 (one space). None of the three criteria holds another judgment.
- **One exclusion as rule E (B 99):** criterion 0 of `sigir-20145__NCT00163709__exc` would carry 99 with F's 100-102,
  the same shape as E's 217-220 on another patient. F's 100-102 stay excluded.
- **The policy, DECIDED 2026-12-09 ~2:37 PM (his, as recommended): a judgment that spans a heading criterion and the
  criteria under it is excluded.**
  Twelve A rows (307 in the sample; 243, 383, 509, 510, 628, 678, 687, 732, 830, 992, 999 in the rest) and F's four
  (305, 334, 384, 629, already proposed for exclusion) have this shape: the physicians judged the heading and its
  items as one rule, which the model answers one item at a time, so no one answer stands for the judgment (rule E's
  reasoning, the other way round). For the eleven flagged by code, none of the items carries a judgment of its own;
  678 (heading 0 plus item 1, its items 2-5 judged separately) is the twelfth, found by eye. **The alternative** is to
  keep each on its heading criterion (`agree`), which keeps 12 more judgments (kept 971) and scores the model's answer
  on a heading line against the physicians' judgment of the whole group. The exclusions lean toward lab-value and
  symptom-list rules; the count is published.
- **Everything else agrees:** E's 32 (each criterion really does hold all its judgments); B's other 35 (most differ
  only by trailing punctuation, a leading number or a trailing "or"; 68 and 990 are a first clause of a longer
  criterion, as B intends); C's 8 (the lowest-numbered duplicate is in the trial's AD group, the same section D's
  three rows pick by full text); D's 3; F's 155 (it is the exclusion call's criterion 0, filed under inclusion, and a
  map line cannot cross kinds) and 912 (in no numbered criterion); 96 of the sample, whose text equals its criterion
  exactly; the sample's 366, 669, 990; and 19 of the rest of A (a trailing ";", "." or "," only; 168 is the first
  rule of a criterion that runs two together, as B).
- **Every reason in the sheet is Claude's wording**, recorded as such here; any answer he changes is his.

**Step 3c, the map and v2, 2026-12-09 ~3:10 PM (Sonnet, from `scratch/p2-s3c-map-v2-applier-prompt.md`); reviewed by
Opus ~3:30 PM; Opus's fixes ~3:45 PM, his approval ~3:40 PM.**
- **Built:** `testset/align.py` gains the writer (`build_files`, `toml_string`, `check_round_trips`,
  `write_map_files`, `check_map_files`); `instrument/alignment.py` is new (`MapLine`, `AlignmentMap`, `CallShape`,
  `parse_map`, `load_map`, `check_map`, `predictions`); `instrument/exclusions.py` gains `EXCLUSIONS_V2`, and
  `score.py`'s default is v2. **`make align-map`** writes both files once (it refuses, exit 2, if either exists, before
  any input is read); **`make align-check`** rebuilds both from the committed sheet, compares them byte for byte, and
  is in `make check`. It reads only what `testset-check` reads, plus the committed sheet, so CI needs no new fetch.
- **The files:** `benchmark/alignment/alignment-v1.jsonl`, 177,724 bytes, SHA-256 `9b31f1d1...905d`: **959 lines**,
  by rule A 910, B 35, C 8, D 3, review 3; inclusion 327, exclusion 632; on 201 of the 210 calls.
  `benchmark/exclusions/exclusions-v2.toml`, 18,463 bytes, SHA-256 `d33799a5...0248`: **56 entries**, v1 2, E 32,
  F 9, review 13. Every count equals Opus's measurement of the answered sheet; all 53 test patients keep at least 3
  judgments. The sheet is unchanged (`854306ec...0a61`).
- **`make score` on v2:** GPT-4 **842 of 959 = 0.878** (95% interval 0.8385 to 0.9120), was 884 of 1,013; the floor
  **624 of 959**, was 656 of 1,013; ruling-out recall 27 of 32 and precision 27 of 40; the smallest detectable
  difference before any run **5.7 points** with the power term, 4.2 without (5.6 and 4.1 at the 1,013). **Of the 54
  judgments v2 adds to v1's two, GPT-4 was right on 42 (0.78)**: the review, made with no label in view, removed
  judgments GPT-4 found harder than average, so its re-score rises half a point. Every arm meets the same 959.
  `page.json` changed in its after-exclusions figure and its instrument hashes only, and was not redeployed (§16
  choice 5). After the fixes below: `reference-gpt4.json` 37,488 bytes, SHA-256 `c97eeca2...e243`; `page.json` 2,240
  bytes, `182ebb6c...37e5`.
- **Choices the build made:** each map line's keys are in sorted order (§7.4's note). `parse_map` refuses a null note
  on any rule but A, and accepts a note on A. `check_map` also refuses an excluded ID that is not a judgment, and one
  listed twice.
- **Tests:** a real-file test of `check_map` over all 1,015 judgments, the committed map, v2 and the test set's calls
  runs in CI, as do the real-file counts. In `test_score.py` the tests of the committed files move to v2, with the
  figures `make score` gave; the checks against the 1,013's fixed references (its figures, the 656 floor, 5.6 and 4.1,
  the interval against step 3's reference) stay on v1 through a new `real_build_v1()`. `test_known_answers.py`,
  `test_interval_tolerance.py`, `test_comparisons.py` and `test_analysis.py` are unchanged, on v1.
- **Architecture:** `instrument/alignment.py` joins the standard-library-only list, and a new rule says no module
  under `testset/` imports `instrument.labels`. The rule reads direct imports. `align.py` reaches `labels` indirectly,
  through `exclusions.py` and `alignment.py`, for the `Judgment` type only, and reads no label. **Opus showed both
  rules failing on a temporary edit:** an import of `labels` appended to `testset/align.py` fails the new rule, which
  names the line, and an import of `testset` appended to `instrument/alignment.py` fails three rules. Each file was
  restored and its SHA-256 checked.
- **Opus's review fixes:** `instrument/results.py`'s docstring no longer names a count ("the two excluded ones", "the
  scored 1,013"), and `make score` was run again (only that file's hash changes). `planning/07` got a dated patch: §4
  the review's exclusions and N = 959, with GPT-4's re-score; §1, §6.3 and §7.2 on the 959.
- **Public wording:** every reason in v2 and every note in the map is Claude's (the review's reasons Opus's; E's and
  F's from the rules' templates), and `reference-gpt4.json` embeds all 56 reasons; each entry's `source` says who
  filled and who decided it. None of `06` §4.1's words appears in either file.
- **`make check`:** 2,099 passed before step 3c, **2,219 after** (2,210 passed and 9 skipped under `CI=true`; the 9
  are the same TREC-input tests that skipped at step 3a, none of them new).

**Step 4, the export session, 2026-12-09 (Opus; his two calls).** The full record is `benchmark/export/record.md`; in
brief:
- **His call, ~5:25 PM: the session is split from step 5's check** (§8.2's patch), since the 20-call check needs step
  5's code.
- **Before the clock (untimed):** all 14 files of the pinned revision downloaded and checked (sizes against the tree;
  both shards and `tokenizer.json` against its SHA-256). llama.cpp **`b12931`** (commit `cdaf1d9e...`, 2026-12-02), by
  §8.1's rule; its CPU tarball equal to the release's digest. The converter's venv as its requirements pin it (torch
  2.11.0+cpu, transformers 4.57.6). Written: `benchmark/export/export.sh` (one step at a time), `Modelfile` (the library
  copy's template, renderer, parser and parameter lines) and `smoke.py`.
- **The clock, 17:20:52 to 17:41:23 (about 21 of 180 minutes):** convert 58 s at a **5.1 GiB peak** (WSL's 7 GB was
  enough; no `.wslconfig` edit); quantize 42 s; `base-q4_k_m.gguf` 2,815,884,480 bytes, SHA-256 `added93f...8718`,
  **4,326,350,848 weights, equal to the library copy's**; `ollama create nc-qwen3.5-4b-base` succeeded. The tokenizer,
  template, renderer, parser and parameter values equal the library's.
- **The tensor layout differs from Ollama's own file** (llama.cpp fuses two pairs of linear-attention tensors and
  stores the multi-token-prediction layer as a 33rd block), **and Ollama 0.40.21 loads it**: §18's first uncertainty,
  closed for this version. §18's second, `transformers` 4.57.6 and Qwen3.5's tokenizer files, closed as well: the
  conversion ran clean.
- **The smoke check:** the exported copy is fully on the GPU (3.42 GB in VRAM at a 16,384 context), about 51 tokens a
  second, and parses in full on both calls, at the Modelfile's options and at D3's. **The library copy's inclusion
  reply is malformed JSON at both, as it was in Phase 1** (`skeleton-local`, Ollama 0.40.17). **His call, ~5:41 PM:
  the export's part is passed** (as recommended); the letter's failure is recorded; step 5's bake-off is the
  head-to-head, and §8.2's fallback rule applies there.
- **For step 5 and §12:** label agreement between the copies on the two calls is 0 of 3 and 5 of 11: different
  layouts and quantizer choices make different numbers, and at temperature 0 one early token changes a reply. The
  bake-off's 20 calls give the reported figure. §12's explainer gains the layout point.

**Step 5, the bake-off, 2026-12-09 (code by Sonnet, reviewed by Opus; runs by Opus; his choice).**
- **The code** (C6, `44d7b7a`): D3's options in every Ollama request (`instrument/request_body.py`; `make score`
  re-run, one hash line per result file); `OllamaSettings` gains the four, none defaulted, and Phase 1's pins load as
  `PhaseOneOllamaSettings` (both models forbid extra keys, so neither shape can be read as the other; a Phase 1 folder
  cannot be resumed); `OllamaProvenance` gains the four and `/api/ps`'s two sizes, read after each answered call and
  before the reply is saved (so a call's `seconds` includes that read, milliseconds); `pick-bakeoff`; `local
  --settings --calls bakeoff --first --model --think --num-predict --presence-penalty`; `bakeoff-summary` with
  `--compare`. **Opus's review:** Sonnet had added an exception to the architecture rule that no run/ module names the
  test set's folder (my prompt asked it to read 29 from `testset-v1.toml`); the exception is gone, 29 is a literal in
  `run/cli.py`, and a test checks it against the record. **His call, ~6:16 PM: the draw redrawn** with every call at
  or below 29 criteria (§9's second patch; the first draw's 36-criteria call no model saw).
- **`bakeoff.toml`:** patients `trec-202142`, `trec-202152`, `trec-202158`, `trec-202172`; 21 calls, 136 criteria;
  the largest seeded call 21; the fixed call `trec-202111__NCT00625846__exc` (29), last.
- **The runs** (Ollama 0.40.21; `num_ctx` 16,384, `num_predict` 4,096, seed 20261209, temperature 0, D3's options,
  thinking off), one folder each under `benchmark/runs/dev/`, `bakeoff-summary`'s figures:

| Run | Model (digest) | Parsed in full | Criteria by status | s per call, median (largest) | s per criterion | GPU share | Wall time |
|---|---|---|---|---|---|---|---|
| `bakeoff-qwen35-4b` | `qwen3.5:4b` (`96f38c742e0a`) | 18 of 21 | ok 129; missing 5; invalid label 1; unparseable 1 | 10.3 (46.7) | 2.00 | 100% (3.55 GB) | 4.5 min |
| `bakeoff-gemma4-e4b` | `gemma4:e4b` (`dc35e8d9c606`) | 20 of 21 | ok 107; unparseable 29 (the fixed call) | 4.0 (21.1) | 0.85 | not confirmed (below) | 2.5 min |
| `bakeoff-qwen3-8b` | `qwen3:8b` (`500a1f067a9f`) | 18 of 21 | ok 129; missing 7 | 37.9 (221.2) | 7.75 | 54.1% | 17 min |
| `bakeoff-export` | `nc-qwen3.5-4b-base` (`2270a565fa0d`) | 19 of 21 | ok 130; unparseable 6 | 14.8 (93.0) | 3.19 | 100% (3.42 GB) | 7 min |
| `bakeoff-qwen35-4b-pp15` | `qwen3.5:4b`, `presence_penalty` 1.5 | 18 of 21 | ok 130; missing 1; invalid label 4; unparseable 1 | 15.4 (51.5) | 2.65 | 100% | about 6 min |

- **Thinking on, for the methods page only** (the first 3 calls, `num_predict` 8,192; `bakeoff-think-*`):
  `qwen3.5:4b` 2 of 3 in full, median 165 s per call, one reply cut off at 8,192 (5,781 tokens on a 1-criterion call
  in another); `gemma4:e4b` 3 of 3, median 12 s; `qwen3:8b` 2 of 3, median 90 s. `eval_count` includes the thinking.
- **The export's check (§8.1 step 5): passes**, 19 in full against the library copy's 18 over the 21 calls both
  answered. **Label agreement between the two copies: 60 of 124** criteria both parsed (for the methods page, not a
  score). The prompts are equal token for token on all 21 calls (`prompt_eval_count`), and the runner, template and
  architecture metadata are the same; the replies part within the first few characters on most calls. The largest
  disagreement is the library's "not enough information" against the export's "not excluded" (36). Read as step 4
  did: two Q4_K_M files of different layout and quantizer choices are different numbers, and a 4B model's labels at
  4 bits are fragile to them. Both local arms come through the export path, so they share it; it adds noise to their
  paired difference, not bias. **Not run, offered:** the export's bf16 file on the same 21 calls, which would show
  whether either 4-bit copy sits nearer the full-precision model.
- **`/api/ps` cannot measure `gemma4:e4b`:** it reports its size as 256,072,744 bytes against a 6.6 GB file
  (`nvidia-smi` showed 3.7 GB in use), so the summary's "fits fully" for it is wrong. The likely reason is that
  Gemma's E models keep their per-layer embeddings off the GPU and Ollama does not count them; not checked further,
  since D5 did not turn on it.
- **D5, his call, ~7:43 PM: Qwen3.5-4B**, as the rule written before the runs gives (§9).
- **Open for step 6, D6:** §10.1's `num_predict` takes "the largest visible reply tokens per criterion". On the
  chosen model that is 581 (the export: 1,566), from a 1-criterion call that did not parse, where a reply's fixed
  length falls on one criterion; × 29 × 1.5 it gives over 25,000 tokens. The rule is reconsidered at step 6, before
  any size is fixed. **[Settled 2026-12-09 ~7:50 PM (his): fixed sizes, 8,192 and 16,384; §10.1.]**
- **A test fixed in review:** the real-file test of every committed run folder assumed all were Phase 1's shape, so
  the first D3 folders failed it; it now names Phase 1's five and checks every later folder for D3's four.
  **`make check`: 2,219 before step 5, 2,323 after** (with the eight bake-off folders).

**Step 6, the counts and the proof, 2026-12-09 (code by Sonnet, reviewed by Opus; the proof run by Opus).**

- **Built:** the tokenizer pinned (`qwen-tokenizer`, source `hf-qwen`, revision `851bf6e...`, SHA-256
  `5f9e4d49...cb42`, copied from step 4's checked download and verified by `fetch`); `testset/tokens.py` (Qwen's chat
  form in code, from `chat_template.jinja`'s thinking-off branch, lines 61-65, 88 and 147-150); `count-local` and
  `count-local --check` (`make count-local`, `make count-local-check`; local only, not in `check`); `measure-ollama
  --settings --model --num-predict --proof-call`; `count-tokens` (`run/count_tokens.py`, wired in `run/cli.py`, the
  one dated exception to §4's rule, pinned by its own architecture test); `records.window_state`, kept equal to
  `check_reply` by a test. **`make check`: 2,323 before, 2,419 after** (under `CI=true` 2,404 and 15 skipped: the 10
  before and 5 new, each needing the tokenizer or the TREC inputs).
- **The calibration: the constant is 0 on all 42 calls** (both runs on the Qwen3.5-4B weights, 21 each): the code's
  count equals Ollama's `prompt_eval_count` exactly. Opus's suspicion that a prompt cache would make
  `prompt_eval_count` count only the uncached part did not hold: 29 of the 42 had a nonzero
  `prompt_eval_cached_count` (up to 622), and every one still differs by 0.
- **The counts** (`docs/phases/evidence/phase-2/local-token-counts.json`, 42,186 bytes, SHA-256 `efea991a...428c`,
  written once; `count-local --check` recomputed it byte for byte in review): the 210 test calls run from 661 to
  **1,930** tokens (median 905.5), the largest `sigir-201421__NCT00997100__exc`; the 30,874 TREC calls' largest is
  `trec-202154__NCT02834013__inc` at 5,760. **The proviso holds:** 1,930 + 8,192 = 10,122 ≤ 16,384, so `num_ctx`
  stays 16,384.
- **The proof (§10.3), on Ollama 0.40.21 and the export** (`nc-qwen3.5-4b-base`, digest `2270a565...`, Q4_K_M;
  `docs/phases/evidence/phase-2/ollama-measure-export.json`): **every over-long prompt was refused with HTTP 400**
  (at 1,024 and 2,048, as `ollama_body` builds it and under every variant), so Phase 1's rule stands on this
  version. **The proof call `trec-202175__NCT04284436__exc`** (1,930 by the code, tying the longest test prompt; 21
  criteria) **was not refused, its `prompt_eval_count` was 1,930, and the window check passed** (1,930 + 8,192 under
  16,384). The largest TREC call, sent at 16,384 with a 1-token reply, gave `prompt_eval_count` 5,760, the code's
  count again.
- **Found by the proof: its reply ran to the cap.** `eval_count` 8,192, `done_reason` "length", 214 seconds (about 38
  tokens a second, not §10.1's 51). The proof's three conditions do not depend on the reply, so it passes; under
  `planning/07` §6.1 such a reply on a test call counts as "cut off". The bake-off's longest reply on the export was
  3,144 tokens, so this is the first one seen to run out, on a 21-criterion call, thinking off. The reply's text was
  not saved (`measure-ollama` keeps counts only). Phase 3's time budget should assume some test calls take about 3.6
  minutes each.
- **Review:** every number re-run; the four new architecture rules read; `measure-ollama`'s proof refuses a
  non-TREC ID before sending; `count-tokens` asks for the key only after every local check, and refuses a saved file
  made with different settings rather than merging it. One slip in the build, caught and undone by Sonnet: it wrote
  its tests over `tests/test_count_tokens.py` (Phase 1's) without reading it, restored that file from `HEAD`, and moved
  them to `tests/test_count_tokens_command.py`. `--out` on `measure-ollama` still overwrites (Phase 1's behavior), so
  the proof was written to a new file.
- **`count-tokens`, run by him, ~8:44 PM** (`docs/phases/evidence/phase-2/token-counts.json`, 636 counts, none
  failed): **the 210 test calls are 305,851 input tokens per model, the same on Haiku, Sonnet and Opus 5.5 call by
  call**, largest 2,832 (`sigir-201421__NCT00997100__exc`, the same call as the open model's largest), median 1,351.
  That three models gave the same counts was checked against the code, not taken on trust: each body names its own
  model, and a test keeps them distinct. The pilot's two candidates: 6,455 (`trec-202134__NCT04141696__inc`, the most
  criteria) and 3,656 (`trec-202111__NCT00625846__exc`).
- **Line 2 re-projected** (`planning/03` §2.1, §3.1, §4, §6, dated): the Batch prices were checked live and are
  unchanged; input is 15% above the 3.5-characters-a-token estimate (the real ratio is 3.03), which adds about 12
  cents to every scenario: light $3.75, central **$9.17**, heavy $19.39, ceiling $26.55. Line 2's cap ($13) and the
  $29.97 total of caps are unchanged; the central total is about $21.47. `planning/05` still quotes $21.35 as of
  2026-12-03, a dated reference left as it is.

**Step 7, the close, 2026-12-09 ~9:00-9:15 PM (Opus).** `docs/quantization-explained.md` (bf16, GGUF, `Q4_K_M` on
this export, the vision projector, why the base arm is exported, D3's options, counting without the model; a
four-question check revisiting Phase 1's Q2, his answers pending); version **`0.2.0`** (`pyproject.toml`,
`__init__.py`, `uv.lock` by `uv lock --offline`); `docs/ROADMAP.md`; `docs/KNOWN-GAPS.md`; the DoD audit (§13a).
**Found while writing it:** the export record's reading of the library copy's text tensors (2,710,300,672 bytes) is
larger than the library's whole model layer as §2 read it from the registry (2,648,593,216), so one of the two
readings is not what it says; the explainer avoids comparing them, and KNOWN-GAPS carries it. Nothing measured on the
export depends on it. **Phase 2 closed**, item 7's CI read pending on his one closing commit (his call, ~8:41 PM:
steps 6 and 7 together with everything since `07ad3e4`).

## 15. Decisions for him

Recommendations are Claude's; each decision is his. **All seven DECIDED 2026-12-09 (his): (a), as recommended.**

- **D1. The alignment rules for the rows that do not line up plainly** (§7.1), written before he reads them.
  - (a) **Recommended: B matched, marked "part of criterion n" (63 rows, less those rule E takes); C matched to the
    lowest-numbered identical criterion (8); E excluded, every judgment on a criterion that would carry two or more
    (32).** B keeps NIH's
    numbering and its own prompt: the physicians labeled part of a rule the model sees whole, the same for every arm,
    and the count is published. E cannot be scored honestly: one answer would stand for two judgments that may carry
    different labels, and checking whether they do means reading the labels. C's choice is arbitrary but label-blind,
    and identical rules make it matter little.
  - (b) Exclude B as well (about 6% more of the key): stricter about like-for-like, at the cost of N, and the
    excluded set would lean toward long, compound rules.
  - (c) Keep E, scoring the one answer against each of its judgments: N stays higher, but some judgments would be
    marked wrong by construction.
- **D2. Where the test prompts' trials come from.**
  - (a) **Recommended: the SIGIR file** (`sigir/retrieved_trials.json`, what NIH's `run_matching.py` reads for this
    cohort), the fourth pair from the same file's record under another patient, and `trial_info.json` only for the 3
    absent trials, with §5.2's tripwire.
  - (b) `trial_info.json` for all 105: one source, but not the file NIH's pipeline reads for SIGIR.
- **D3. The local arms' sampling options.**
  - (a) **Recommended: every option sent in each request, never left to a Modelfile:** temperature 0, the seed,
    `top_k` 20 and `top_p` 0.95 as the library ships (inert at temperature 0, sent so a Modelfile cannot change them),
    and **`presence_penalty` 0**: at the library's 1.5 it penalizes repeating the same label words across criteria,
    which a 29-criterion reply must do. The bake-off records the parse rate at 0 and at 1.5 for Qwen3.5-4B, for the
    record. A dated patch to `planning/07` §5's sampling row.
  - (b) Keep the library's 1.5, sent explicitly: matches what Phase 1 ran, and Qwen's own advice for chat.
  - (c) Leave the options to the Modelfile, as now: then the exported Modelfile must copy the library's exactly, and
    any later Ollama default would change both arms unseen.
- **D4. The export's timebox.**
  - (a) **Recommended: three hours of working time from the first converter command, downloads not counted**, the
    ladder in §8.2, and the fallback recorded the same day.
  - (b) One calendar day: more room, and a day the bake-off and the counts cannot use.
- **D5. How the open model is chosen.**
  - (a) **Recommended: a rule written now** (§9): Qwen3.5-4B unless it does not fit fully at the final context, or a
    candidate that fits parses in full on at least 3 more of the 21 calls. His choice confirms or overrules it, on the
    record.
  - (b) His choice after the measurements, with no rule: simpler, and the bake-off has no accuracy to tempt it.
- **D6. The headroom rule** (§10.1). **[Revised 2026-12-09 ~7:50 PM (his): fixed sizes, `num_predict` 8,192 and
  `num_ctx` 16,384, with the proviso in §10.1; (a) below was taken at step 0 and set aside after the bake-off.]**
  - (a) **Recommended: `num_predict` 1.5 × the largest per-criterion reply × 29, up to the next 256; `num_ctx` 1.2 ×
    (prompt + overhead + `num_predict`), up to the next 1,024.** Enough for a long-winded reply on the largest call,
    small enough that the card's memory is not spent on unused window.
  - (b) A flat `num_ctx` of 16,384 and `num_predict` 4,096, the skeleton's: no arithmetic, but more window than any call
    needs, which a 6 GB card may not hold at full speed.
- **D7. The reference count in the per-call check** (scope finding 5, as amended 2026-12-07).
  - (a) **Recommended: not added** (§10.3), provided the re-run on Ollama's current version shows the refusal still
    holds. The count is used for the sizes and for the proof.
  - (b) Added: every local call compared with the tokenizer's count, the tokenizer then in the run path and the lock.

## 16. Smaller choices made in this doc (any of them his to overrule)

1. **`trial_info.json` read by a byte-pattern index**, not a full parse or a streaming library: standard library, low
   memory, and tested against a full parse on a small file.
2. **The trial-text tripwire at more than 5 trials** (§5.2), beyond which the source question goes to him.
3. **"Parses like" means within one call of 20** (§8.1 step 5).
4. **The pilot's 4 seeded calls counted in Phase 2.5**, not here; only its fixed call (the most criteria) is counted now.
5. **No redeploy in this phase.** `page.json` changes only in hashes and a figure the page does not show; the live page
   shows the commit it was built from, so it stays true. Phase 6 deploys once, complete.
6. **The bake-off's seed `20261209`** and its 21 calls; the sample of A on the evaluation seed `20261202`.
7. **The export tools outside `uv.lock`**: the project never imports torch or llama.cpp; the script and the recorded
   versions are what Phase 4 reruns.

## 17. Deliberately not in this phase

Everything in the scope doc's "Explicitly not in this phase", and also:
- **Sending any test prompt to any model**, for an answer, a prefill, a token count from Ollama, or anything else; the
  Claude counting endpoint is the one recorded exception (finding 5).
- **Deciding the calls with no scored judgment** (the 2 here, and TREC's 4.1%): Phase 2.5, carried item (1).
- **The settings file and its format**, the pilot, `07` filled, the lock: Phase 2.5. This phase hands it numbers.
- **A llama.cpp-server backend**, if Ollama will not load the export: not built; the fallback is F4's.
- **Ollama's auto-update setting**: recorded here, turned off before Phase 3 (§10.4).

## 18. What is uncertain, named

- **Whether Ollama 0.40.21 loads a llama.cpp-made `qwen35` GGUF.** Ollama runs this architecture through its own
  engine and a compatibility layer for llama.cpp's metadata; whether `qwen35` is covered is not documented where it was
  read. The timebox meets this first.
- **Whether the converter's pinned `transformers` 4.57.6 reads Qwen3.5's tokenizer files**, a model released after it.
  The converter reads the config itself; the tokenizer may need a newer `transformers`, which would be recorded.
- **The converter's peak memory** in 7 GB (§8.1).
- **Why the labels' criterion units are finer than NIH's numbered criteria** on 63 rows. The likeliest reading is that
  NIH's annotation tool split trial text differently from the pinned `parse_criteria`; it cannot be checked without
  NIH's annotation code. Every arm sees the pinned prompt, and the methods page says so.
- **The counting endpoint's rate limit** for this account (§11).
- **How the Windows app turns off Ollama's updates** (§10.4).
- **Whether `trial_info.json` holds the 3 trials at all.** If one is absent, its rows are excluded with that reason,
  and the 105 pairs become 104 or fewer.

## Sources checked live 2026-12-09

Ollama's `/api/version`, `/api/tags` and `/api/show` on his machine; Ollama's registry manifests for `qwen3.5:4b` and
`gemma4:e4b`; Ollama's docs through Context7 (`/ollama/ollama`); the Hugging Face model and tree APIs for
`Qwen/Qwen3.5-4B`; the GitHub API and raw files for `ggml-org/llama.cpp` (releases, `conversion/qwen.py`,
`conversion/qwen3vl.py`, the converter's requirements); PyPI for `tokenizers` and `gguf`; NIH's FTP folder, the
headers and first 1,500 bytes of `trial_info.json`; `free`, `df`, `nvidia-smi` and `.wslconfig` on the laptop; the
label file's six non-label columns named in §2 and the two SIGIR files, for counts and IDs only.
