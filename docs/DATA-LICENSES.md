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
| **ClinicalTrials.gov** (the demo's dated snapshot, Phase 5) | the snapshot's date, recorded when it is taken | **Terms and Conditions read 2026-12-21** (the page's own date: last updated January 31, 2023), quoted below. Publication and distribution are allowed on conditions; no license is named | Attribute to ClinicalTrials.gov; keep the data current or say it may not be; show the date the data were processed; state every modification; claim no rights; no marketing use of email addresses (below) |
| **Qwen3.5-4B** (the open model, if chosen in Phase 2) | chosen in Phase 2 | Apache-2.0 | Keep the license notice with any shared weights or adapter |
| **Qwen3.5-27B, the teacher** (`planning/05` §5.2) | chosen in Phase 4 | Apache-2.0 (*re-read on the model card before use*) | Keep its notice with the teacher's answers, if they are published |
| **NCI Dictionary of Cancer Terms, PDQ summaries** (`planning/06` §4.3, §6.2) | when quoted | Free reuse with credit; no NCI logo or PDQ trademark on adapted material | Credit NCI where quoted |
| **NCI patient pages for neuroblastoma** (not PDQ since NCI's restructuring; the `nb` fact sheet, Phase 5) | accessed 2026-12-21, pages updated October 23, 2024 | *Facts restated only, no text copied*, so no reuse question arises; NCI's reuse policy to be re-read before any is quoted | Credit NCI's patient information on the methods page |
| **Poly Haven** (`polyhaven.com`): ten objects, two surfaces and one sky in the showcase's kitchen (Phase 6 Part C) | each file's size and SHA-256, in `web/scene/assets.toml` (2026-12-24) | **CC0**, public domain: any use, commercial included (its license page, read 2026-12-24) | Nothing required. It asks for a mention, and the site gives one. The files are downloaded, not committed |
| **Tinos, Arimo and EB Garamond** (Google Fonts), in the showcase's pictures and film | one commit of `github.com/google/fonts`, in `web/scene/assets.toml` | SIL Open Font License 1.1 | Pictures made with a font carry no obligation. If a font file itself is ever served, its license goes with it |
| **EB Garamond and Atkinson Hyperlegible Next** (Google Fonts), served by the site itself (Phase 6 Part A) | the same commit of `github.com/google/fonts`; each file's SHA-256 in `web/fonts/make.py` | SIL Open Font License 1.1 | The license travels with the files: `web/src/site/fonts/*-OFL.txt`. The files are cut down to the characters the site uses **Changed (2026-12-26):** both fonts are cut down to the characters the site uses, and the slash is taken out of Atkinson's zero; its license reserves no font name, so the changed file may keep it. **Added (2026-12-27):** three plain TTFs of the same two fonts, in `web/fonts/previews/`, draw the link-preview images at build time and are never served; the same licenses cover them. |

**Not affiliated with or endorsed by** NIH, NCBI, NLM, NCI or ClinicalTrials.gov. The public domain notices also
disclaim every warranty of the data's accuracy; this project's own findings are its own.

## ClinicalTrials.gov's terms, read 2026-12-21

**Read by him in a browser on 2026-12-21 (~9:00 AM CST)** and pasted into the session; the site's pages load by
script, so they cannot be fetched by a tool (Phase 5 Part A IMPLEMENTATION doc §5). Quoted word for word.

**Terms and Conditions** (`clinicaltrials.gov/about-site/terms-conditions`, "Last updated on January 31, 2023"):

> The following Terms and Conditions apply for use of ClinicalTrials.gov data. Downloading ClinicalTrials.gov data
> indicates your acceptance of the following Terms and Conditions. These Terms and Conditions apply to all data
> obtained from ClinicalTrials.gov, independent of format and method of acquisition.

> ClinicalTrials.gov data are available to all requesters, both within and outside the United States, at no charge.

> In any publication or distribution of these data, you should:
>
> - Attribute the source of the data as ClinicalTrials.gov
> - Update the data such that they are current at all times
> - Clearly display the date the data were processed by ClinicalTrials.gov
> - State any modifications made to the content of the data, along with a complete description of the modifications
>
> You shall not assert any proprietary rights to any portion of the database, or represent the database or any part
> thereof to anyone as other than a United States Government database.
>
> You shall not use any email addresses extracted from our database for marketing or other promotional purposes.
>
> The ClinicalTrials.gov data carry an international copyright outside the United States and its Territories or
> Possessions. Some ClinicalTrials.gov data may be subject to the copyright of third parties; you should consult these
> entities for any additional terms of use.
>
> These terms and conditions are in effect as long as the user retains any of the data obtained from
> ClinicalTrials.gov.

The same page disclaims every warranty and all liability for any use of the data.

**What each condition means here** (the redistribution question is answered: allowed, on these conditions, so the
scope doc's fallback is not needed):

| Condition | How this project meets it | Where |
|---|---|---|
| Attribute the source as ClinicalTrials.gov | Every story and trial page, and the methods page, name ClinicalTrials.gov as the source, and NLM with it (the linking page asks for both) | Phase 6 |
| "Update the data such that they are current at all times" (a *should*) | **Not literally met:** the demo is one dated snapshot, by design (`planning/04` §3.4). Met as far as a snapshot can be: the snapshot date on every page, each trial linked by NCT ID to its live record, and the line that the live record governs and may have changed | Phase 6 |
| *The same condition, for the trial finder (added 2026-12-28, Phase 6.5)* | **Better met than by any copy:** the search is made live, from the reader's browser to ClinicalTrials.gov, so its results are the registry's own that minute. It sends the cancer's name and the number of a trial opened, and no contact detail is asked for. The trial pages are still copies; each checks itself against the live record when opened, and shows the current text if the rules changed | Phase 6.5 |
| Display the date the data were processed by ClinicalTrials.gov | The API's `dataTimestamp`, saved in the snapshot's `version.json`, shown beside the snapshot date | Phase 5 (saved), Phase 6 (shown) |
| State every modification, with a complete description | The splitter cuts each criteria block into rules and keeps headings and lead-ins as quoted; markdown escapes are removed for display. The site says so in plain words; the methods page and `docs/demo-explained.md` give the complete description | Phases 5-7 |
| No proprietary rights; not represented as other than a US Government database | **Already met:** `LICENSE` says the trials' eligibility text quoted from ClinicalTrials.gov "keeps its own terms and is not relicensed here"; the about page names it a US Government database | `LICENSE`; Phase 6 |
| No marketing use of email addresses | No contact detail is ever shown or used; the site shows none (Phase 6's test) | Phases 5-6 |
| Third-party copyright in some data | **A named residual risk:** the trial text is quoted as served, attributed, and linked; nothing is done to identify third-party rights in a record | recorded here |

**Rate limit:** none stated on the terms page, the API page (`clinicaltrials.gov/data-api/api`, "Last updated on
August 26, 2025"), About the API, the API Migration Guide ("Last updated on August 27, 2024") or How to Download Study
Records ("Last updated on August 31, 2026"). **Searched further 2026-12-21:** no NLM page found states a number. NLM's
Technical Bulletin "Does Screen Scraping ClinicalTrials.gov Work?" (posted July 31, 2025) objects to automated
searches of the website "at a frequency that far exceeds human capabilities" and points automated users to the API,
with no rate for it; "ClinicalTrials.gov API Version 2.0 Now Available" (March 19, 2024) states none. Third-party
documentation (tool and wrapper docs, not NLM) reports **about 50 requests a minute per IP**, with HTTP 429 above it;
*unverified, and treated as the ceiling to stay well under.* The project's own rule stands: at most one request a
second, back-off on HTTP 429 (Phase 5 Part A IMPLEMENTATION doc §5); the whole snapshot is about five requests.

**Data refresh,** from the API page: "Data on ClinicalTrials.gov is refreshed daily Monday through Friday, generally by
9 a.m. ET (14:00 UTC). However, to ensure your API requests gather the most recent data, please check the
“dataTimestamp” field available at https://clinicaltrials.gov/api/v2/version to ensure the refresh has completed."
The same page notes a modernized data ingest as of August 26, 2025, under which some markup fields differ in format
from the classic pipeline and locations come from a different geographic database.

**Linking to This Site** (`clinicaltrials.gov/about-site/linking`, "Last updated on June 28, 2024"), read by him the
same morning:

> The data on ClinicalTrials.gov change daily. New studies are published on the website and existing studies are
> updated every day. To ensure that the most up-to-date and accurate information is provided to the public, please do
> not make static copies of studies or search results. Instead, use a link to the ClinicalTrials.gov site to perform a
> new search or display the latest version of an existing study.

> Use of ClinicalTrials.gov data is subject to these Terms and Conditions. If you link to this site, please provide
> proper attribution to NLM and ClinicalTrials.gov.

It also gives the record link form, `https://clinicaltrials.gov/study/<NCT ID>`, and asks that the name be written
"ClinicalTrials.gov" (uppercase C and T, lowercase g, no space). **Decided 2026-12-21 (his, Phase 5 Part A IMPLEMENTATION doc D9 (a)):**
the demo is a static copy of studies, which this page asks sites not to make; the Terms allow publication and
distribution on conditions (above). The demo keeps its dated snapshot, because a frozen copy is what lets every
judgment be checked against the text it read, and meets the page's reason on every page: each story page leads with
the live full search, each trial links to its live record, the snapshot date, the data's processing date and "the live
record governs" sit beside every trial, and the methods page states this request and why the demo still copies.

**Disclaimer** (`clinicaltrials.gov/about-site/disclaimer`, "Last updated on August 03, 2023"), for Phase 6 to link
from the trial pages:

> The U.S. government does not review or approve the safety and science of all studies listed on this website. The
> study sponsor or investigator submits information about their study to ClinicalTrials.gov and is responsible for the
> safety, science, and accuracy of any study they list.

> Choosing to join a study is an important personal decision. Before you join a study, learn about the possible risks
> and benefits and discuss all options with your health care professional.

## NCI's reuse policy, read 2026-12-24

`cancer.gov/policies/copyright-reuse`, marked "Reviewed: March 12, 2025", read before any definition is committed (Phase 6 decision 7):

> Unless otherwise indicated, all text within National Cancer Institute (NCI) products is free of copyright and may be reused without our permission.
> Credit the National Cancer Institute as the source.

It asks that a digital copy link to the original by its title. "The NCI logo and the PDQ trademark may only be used in reproductions of original, wholly
unchanged NCI products", so the site uses neither. **Here:** each quoted definition names NCI and links to its page in the Dictionary of Cancer Terms. The definitions were copied on 2026-12-26 from the
dictionary's own service (`webapis.cancer.gov/glossary/v1`), whole, into `web/src/site/definitions.json`; a page quotes the opening sentences.

## The two companies a parent's words pass through, read 2026-12-31

What the privacy page (`/privacy/`) says of them rests on these lines (Phase 6.6). Each was read on its owner's own page that day. *Read again in the week of the launch (Phase 7).*

**Anthropic, how long it keeps what it is sent** (`privacy.claude.com`, article 7996866, dated July 1, 2026):

> For Anthropic API users, we automatically delete inputs and outputs on our backend within 30 days of receipt or generation

with exceptions, one of them for text "flagged by our automated trust and safety systems as violating our Usage Policy": "We retain inputs and outputs for up to 2 years", and "trust and safety classification scores for up to 7 years".

**Anthropic, a limit on a workspace** (`platform.claude.com`, "Rate limits", read 2026-12-31). The function knows the month's maximum by the start of this sentence (Phase 6.6 IMPLEMENTATION doc §12.6):

> When usage reaches a spend limit you set, requests return HTTP 400 with error type `invalid_request_error`. The message starts with `You have reached your specified API usage limits`, or `You have reached your specified workspace API usage limits` for a workspace limit

**Anthropic, Commercial Terms** (effective June 17, 2025):

> Anthropic may not train models on Customer Content from Services.

**Anthropic, Usage Policy** (effective December 8, 2026). Its requirements for high-risk uses "apply to anyone who uses our products to make a High-risk AI Recommendation", and leave out "workflows that are related to" but "do not actually provide" one. **Here:** the box says which sentence stands beside which rule, and never what that means. It is not a chatbot, and the page says all the same that an AI model reads.

**Vercel, Terms of Service** (last updated 2026-10-19):

> if you are on a Hobby plan or trial Pro plan [...] you agree that we may use Your Content to train our artificial intelligence

> You may opt-out of Model Training at any time by adjusting your Team account settings

"Your Content" takes in what is "otherwise transmit[ted]" through its services, and may also be used "to provide and improve the Services". **Here:** the setting was seen to be off on 2026-12-30, before any text was sent.

**The 988 Lifeline** (`988lifeline.org`): "The 988 Lifeline is available 24/7/365." "Your conversations are free and confidential."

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
