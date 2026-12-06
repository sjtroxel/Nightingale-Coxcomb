# Data licenses and attribution

Every outside source this project uses, its license or terms, and what it asks of us. From `docs/planning/01` §6,
kept current here. Each fetched input is pinned to one commit or revision, and its size and hashes are in
`benchmark/inputs/manifest.toml` (`make fetch` downloads and verifies them).

## The sources

| Source | Pinned at | License or terms | What it asks |
|---|---|---|---|
| **TrialGPT code, prompt and cohort files** (NCBI, `github.com/ncbi-nlp/TrialGPT`): `LICENSE`, `README.md`, `trialgpt_matching/TrialGPT.py`, `trialgpt_matching/run_matching.py`, and the SIGIR and TREC 2021 queries and retrieved trials, plus TREC 2021's relevance labels | commit `1b3242cd50c153a9c324661d4a0bd94fc68a4226` | **Public domain.** Its `LICENSE` is NCBI's Public Domain Notice: a United States Government Work, with no restriction placed on its use or reproduction, and no warranty | Cite the TrialGPT paper (below) |
| **The physician labels** (NCBI, Hugging Face dataset `ncbi/TrialGPT-Criterion-Annotations`): `data/train-00000-of-00001.parquet`, `LICENSE` | revision `1cfcafde94a1560a33b4addc1638664fe28fc059` | **Public domain.** Its `LICENSE` is the same NCBI Public Domain Notice, word for word | Cite the TrialGPT paper |
| **The SIGIR 2016 and TREC 2021 patient cohorts**, as packaged in the TrialGPT repository above | (as above) | NCBI's README asks that each dataset be cited | Cite the dataset papers (below). TREC 2022 is not used in v1, so its paper is listed only for completeness |
| **ClinicalTrials.gov** (the demo's dated snapshot, Phase 5) | the snapshot's date, recorded when it is taken | **Current terms not yet read**; read in Phase 5, before any trial text is committed (`planning/09` §4, patched 2026-12-06; `planning/01` §3) | Attribute; link each record; show the snapshot date |
| **Qwen3.5-4B** (the open model, if chosen in Phase 2) | chosen in Phase 2 | Apache-2.0 | Keep the license notice with any shared weights or adapter |
| **Qwen3.5-27B, the teacher** (`planning/05` §5.2) | chosen in Phase 4 | Apache-2.0 (*re-read on the model card before use*) | Keep its notice with the teacher's answers, if they are published |
| **NCI Dictionary of Cancer Terms, PDQ summaries** (`planning/06` §4.3, §6.2) | when quoted | Free reuse with credit; no NCI logo or PDQ trademark on adapted material | Credit NCI where quoted |

**Not affiliated with or endorsed by** NIH, NCBI, NLM, NCI or ClinicalTrials.gov. The public domain notices also
disclaim every warranty of the data's accuracy; this project's own findings are its own.

## Citations

**TrialGPT**, asked by both `LICENSE` files and by NCBI's README:

> Qiao Jin, Zifeng Wang, Charalampos S. Floudas, Fangyuan Chen, Changlin Gong, Dara Bracken-Clarke, Elisabetta Xue,
> Yifan Yang, Jimeng Sun, Zhiyong Lu. Matching patients to clinical trials with large language models. *Nature
> Communications* 15, 9074 (2024).

**The SIGIR cohort**, as NCBI's README lists them:

> Bevan Koopman, Guido Zuccon. A test collection for matching patients to clinical trials. *Proceedings of the 39th
> International ACM SIGIR Conference on Research and Development in Information Retrieval*, 669-672 (2016).
>
> Kirk Roberts, Matthew S. Simpson, Ellen M. Voorhees, William R. Hersh. Overview of the TREC 2015 Clinical Decision
> Support Track. *Proceedings of the Twenty-Fourth Text REtrieval Conference (TREC 2015)* (2015).
>
> Matthew S. Simpson, Ellen M. Voorhees, William R. Hersh. Overview of the TREC 2014 Clinical Decision Support Track.
> *Proceedings of the Twenty-Third Text REtrieval Conference (TREC 2014)* (2014).

**The TREC cohorts:**

> Kirk Roberts, Dina Demner-Fushman, Ellen M. Voorhees, Steven Bedrick, William R. Hersh. Overview of the TREC 2021
> Clinical Trials Track. *Proceedings of the Thirtieth Text REtrieval Conference (TREC 2021)* (2021).
>
> Kirk Roberts, Dina Demner-Fushman, Ellen M. Voorhees, Steven Bedrick, William R. Hersh. Overview of the TREC 2022
> Clinical Trials Track. *Proceedings of the Thirty-first Text REtrieval Conference (TREC 2022)* (2022). *(Not used
> in v1.)*

The citations are copied from NCBI's `README.md` at the pinned commit, with "Willian" in its TREC entries corrected to
"William" (the same author as the 2014 and 2015 entries).
