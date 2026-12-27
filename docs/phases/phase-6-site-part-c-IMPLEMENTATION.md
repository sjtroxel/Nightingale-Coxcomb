# Phase 6 — The Site, Part C (the showcase and its film): IMPLEMENTATION

> **APPROVED, TENTATIVELY, 2026-12-24 ~9:06 AM (his): "i tentatively approve everything as recommended", and `/window/` as the address (§13). Step 1 is done (§11).** Rewritten the same morning around the lit
> window, after he watched a 30-second test film (~8:58 AM: "yes, it does. nice works"). *Tentatively* means he may still change a scene when he sees the page.
> **Stands from before, his:** a showcase at its own address, which posts link to directly; the family home opens at `/`; motion and a silent film are allowed here only; every screen size is designed
> for from the start. **Open:** §13. Two earlier concepts were turned down (§1); neither comes back.
> It carries out what he asked for on 2026-12-23, ~7:25 PM: a dual-purpose site, one side plain and businesslike and one side cinematic. Written from the
> scope doc's amendment; `planning/00` §2 and §4; `planning/04` §3.1 and §5; `planning/06` §4-§8; `planning/07` §1, §7 and §13; the committed results in
> `benchmark/results/`; and the live research in §2. Part A's doc (`phase-6-site-part-a-IMPLEMENTATION.md`) sets the shell this part stands on.
> Each step is marked `[done]` with its date when it lands. This doc may turn out wrong; it may not be silently wrong.

> **2026-12-27: the dates in §11 are replaced** by `planning/05` §5.1 as patched that day, because Phases 6.5 and 6.6 go first. Layer 1 is now 01/12-01/15 and layer 2 (scene 5 and the finished film) 01/16-01/18.
> Layer 2 is the first thing to move to after v1.0 if the date is at risk; the film's second cut exists and could carry the launch post. One of the page's doors now leads to the trial finder.

**The point of this part, in one line:** one page that makes an engineer stop scrolling, tells the true story of what was
measured, and could not belong to any other project.

## 1. The idea

### Turned down, 2026-12-24 (his): the history as the story

The first version opened with Florence Nightingale's own chart and what it counted, and built the page around it. He saw three versions of that scene and
**disliked all of them.** His reasons, and they are now rules for whatever replaces it:

- **This project is about childhood cancer trials.** War, deaths, disease counts and wounds have no place on any page of this site.
- **A table of numbers means nothing to a parent, and is dull to a recruiter.**
- The history was carrying a narrative the site was supposed to stay away from.

**So:** no scene, page, picture or film tells the story of what her diagrams counted. The name gets one or two sentences on the about page, about the booklet that made a dense
official document readable, and nothing about the war (`planning/00` §2 has the facts).

**He also asked whether the name itself is flawed.** Claude's view: no. "Nightingale" says nursing and care, and the trouble came from the scene, not the name;
changing it would touch the repo, the address and most of the docs. **His to settle, by day, if it still bothers him.**

### Also turned down, 2026-12-24, ~8:23 AM (his): the "magic moment"

The wall of trial rules that breaks apart into cards, and the 959 judgments that sort themselves. His word was "ridiculous": this is not a game show. Claude had read "magic moment" as a
visual trick; he meant a feeling, "more cinematic/emotion stirring on the fancy side". **Do not bring back exploding text, swarming dots or any other effect for its own sake.**

### The lit window (his: the direction ~8:28 AM, the look ~8:58 AM, 2026-12-24)

**What you see:** a dark house late at night, one warm window. Inside, a kitchen table: a lamp, a cup of tea, reading glasses, a printed trial with a pencil question mark beside one line. Nobody is
shown, only signs that someone has been sitting there reading. Night slowly turns to morning, the lamp goes off, sunlight reaches the page, and **that same line is given in plain words.** Then, in
daylight, the page says what the project is, what it measured and what it found.

- **Color:** midnight blue, amber lamplight, dark red wood, soft dawn.
- **The line to hold:** morning means "now I can read this", never "everything will be fine". Nothing suggests a child in the house, or how anything turns out.
- **How the pictures are made:** he has no lamp or camera for a shoot, and free stock footage had nothing that fits. So the room is a **3D scene, lit by simulated light and rendered on his laptop** with
  Blender (free) and objects from Poly Haven (public domain). The same room, camera and table from midnight to morning. **No image or video model is used.**
- **Where it lives:** `web/scene/` (the scripts, and `assets.toml` with every borrowed file's size and hash); the pictures are in `web/src/window/`. The first test film is in
  `scratch/previews/lit-window-2026-12-24/`, not in git.

## 2. Facts checked 2026-12-24

| Fact | What was found | How |
|---|---|---|
| What award winners weigh | 12 winners measured on 2026-11-12: median about 6.3 MB on load, from 1.4 to 20.9. The weight is video, images and sound, not code. **One sent more to phones (38 MB) than to desktops** | a design agency's own measurements |
| Where winners are weak | **Accessibility was the lowest developer-jury score on 21 of 23 winners** | the same source |
| What makes them memorable | **One object, taken seriously.** The April 2026 Site of the Month was a cork coaster presented like a flagship phone | two agency roundups |
| The machine-made look | Purple gradients, rounded cards, a centered headline, icons in circles. The advice: would the design survive swapping the name? | several developer blogs; opinion |
| Scroll-driven animation in CSS alone | Now in every major browser: Chrome 115, Safari 26, Firefox 159 (2026-10-27) | Mozilla's compatibility data; InfoQ |
| Animation library | GSAP 3.15.1 with ScrollTrigger: **46 KB** compressed, free for any website including commercial. It is not open source, so it is installed and never copied into the repo. Motion 15.0.3: 36 KB, MIT. three.js 0.188.0: **136 KB** for the few pieces needed | sizes measured this morning in a scratch folder; GSAP's license page |
| Making the film | ffmpeg with H.264 and AV1 is installed; so are Playwright's browsers. Remotion is free for one person, and not needed | his laptop; Remotion's license page |
| Rendering the scene *(added ~9 AM)* | Blender 5.3.1 as a Python package runs on his RTX 4050: about 7 seconds for a 960-wide test frame | measured |
| Weight of the pictures *(the final set)* | All thirteen for one screen, as AVIF: **770 KB for a large wide screen, 437 KB for a small one, 628 KB for a sharp phone, 381 KB for a lighter one** | measured |
| Poly Haven's license *(added ~9 AM)* | CC0: any use, commercial included, no credit required. It asks for a mention, and gets one | its license page and FAQ |

## 3. What the page may never do

The showcase is on the same site a parent may be reading, so rule zero holds here too.

1. **The notice is on it,** and a clear way back to the family side is always in view.
2. **None of the four children appears.** Nora, Sam, Jess and Lily are not material for a spectacle.
3. **No war, deaths, disease counts or wounds,** in any scene, picture, caption or frame of the film (§1).
4. **No claim past `planning/06` §5.** Every number has its count and interval beside it, on screen, before the scene ends.
   No "as accurate as a doctor", no "beats", no ratio of two scores.
5. **Everything the motion says is also said in plain text,** in the page's HTML, in order. A reader with motion turned off,
   JavaScript turned off or a screen reader gets the whole story.
6. **The scroll is never taken over.** The reader's own scrolling moves the scenes, forward and back, at their speed. No
   forced smooth-scrolling, no sound, no loading screen, no custom cursor.
7. **It says what the pictures are:** made on a computer, with real words on the page on the table. Nobody is led to think it is a photograph of a real family's kitchen.
8. **The trial on the table is not a suggestion.** The page says why it was picked (§4, scene 2) and links to all of its rules.

## 4. The scenes (approved, tentatively, 2026-12-24)

Five, in two layers (§11). The first three are the film he saw. **Every word below that is not a quotation is a placeholder; his replace them (§8).**

### Scene 1. The house *(layer 1)*

- **You see** a dark house, a tree against a deep blue sky, one lit window with an orange lamp just visible inside. As you scroll, you drift slowly toward it.
- **Words:** one short line. *Placeholder: "It's late."*

### Scene 2. The page on the table *(layer 1)*

- **You see** the kitchen table by lamplight, then the page up close: the small print, the pencil lying across it, the question mark. *Placeholder: "Someone is still up, reading."*
- **Then the line itself,** under the label "The trial's words": "Total bilirubin ≤ 1.5 x upper limit of normal (ULN) for age".
- **True:** the page is the real text of NCT06172296, lines 15 to 34 of its 44, as saved on 2026-12-21. It was picked because those lines are dense lab limits with nothing frightening in them, and
  because this one has a clear explanation in the project's record. The page says so in a sentence. The pencil marks are ours.
  ClinicalTrials.gov's terms ask that changes be stated (`DATA-LICENSES.md`), so the page also says: an excerpt, laid out again, with pencil marks added.

### Scene 3. Morning *(layer 1; the signature)*

- **You see** the night turn to morning at the speed you scroll: blue, then a pink and gold dawn, then daylight. The lamp goes off. Sun reaches the page.
- **Then the same line,** under the label "In plain words": "Bilirubin, a liver blood test, must be no more than 1.5 times the upper limit of normal for the child's age."
- **True:** that is the record's own explanation, word for word. Beside it: an AI model wrote it, other AI models read it, and no doctor or other person checked it.
- **The first door:** this trial's page on the family side, with every one of its rules.

### Scene 4. What was measured *(layer 1; the result)*

- **You see** the picture give way to a calm page in the morning's colors. No effect: a few sentences and **one clean chart.** Five points, five intervals, the most-common-answer line and the physicians'
  own range:

| Setup | Agreed, of 959 | Share | 95% interval |
|---|---|---|---|
| Opus 5.5 | 759 | 79.1% | 75.1-82.7% |
| Sonnet 5.5 | 742 | 77.4% | 72.8-81.5% |
| Haiku 5.5 | 710 | 74.0% | 69.1-78.6% |
| Free model, fine-tuned | 678 | 70.7% | 65.5-75.5% |
| Free model, as published | 563 | 58.7% | 52.5-65.1% |
| *Always the most common answer* | *624* | *65.1%* | *59.9-69.6%* |

- **Written on the chart:** adults' written case descriptions, never children's; each physician's own labels scored 88.7-90.0% against the consensus, by the paper; the free model as published did no
  better than the most-common-answer line (its interval reaches it, so never "worse"); the fine-tuning gain is 12.0 points (98.3% interval 1.4 to 21.3), distinguishable **and possibly small**.
- **Why it follows from the kitchen:** the question scene 3 leaves open is whether a machine's reading of that page can be trusted. This is the test of it.

### Scene 5. How it was kept honest, what went wrong, and the doors out *(layer 2)*

- **You see** a few plain lines: the test was sealed before any setup saw it and scored once; what it all cost against the $30 limit; time and cost per thousand judgments.
- **What went wrong** *(D4; recommended: keep, as three or four lines)*: the splitter that put "Pregnant or breastfeeding" on the wrong list, and was fixed; explanations that read at grade 9 against a
  target of 8; 59 of 863 withheld; no person checked the rest. Hardly any showcase admits anything, and a senior engineer would remember it.
- **The doors:** the results, the methods, the code, the family side, and the film (§9), never autoplayed.

## 5. Every screen, from the first sketch

- **Designed for a phone held upright first, then widened.** Each scene has two compositions, tall and wide, not one
  squeezed. On a phone the words sit in the dark space under the table or below the picture, never over the page or the window.
- **The same nine widths, phone-on-its-side and three browser engines as Part A §11,** with a picture of every scene at its start,
  middle and end.
- **The scene is rendered twice,** once wide and once tall, with the camera placed for each. The tall one leaves the dark under the table for the words. Each screen loads only its own set.
- **Less motion** (`prefers-reduced-motion`), or a **"Show without motion" button** that anyone can press: the stills, in
  order, with all the words. Designed as a real version of the page, not a fallback.

## 6. How it is built

- **The page is finished HTML like every other** (Part A §4), with every word and every still in it. **One script then brings it to
  life.** If the script fails, the page is still complete.
- **The scenes are still pictures, and the scroll decides which two are blended.** About eight pictures carry the night to morning; a slow push in is a gentle enlargement. **One small script of ours, no
  animation library and no WebGL** (D2). *The earlier plan needed 46 KB of GSAP and a custom graphics program.*
- **The scene's scripts live in the repo** (`web/scene/`): the room, the printed page, the film, and a downloader that pins every borrowed object by checksum. Blender is a tool for making the pictures, not
  a dependency of the project; CI never runs it. The finished pictures are committed.
- **No React in the browser here either.** The page's own code stays far under the existing 100 KB budget.
- **Weight: at most 1 MB before anyone plays the film,** under the lightest of the winners measured in §2 (1.4 MB).
- **Speed, measured on a slowed-down phone profile:** the first scene readable within 2.5 seconds; no page jumping; scrolling
  that stays smooth, with no freeze over 50 ms once loaded.
- **Security policy:** `media-src 'self'` for the film. Nothing else about the policy changes.

**No new data.** The chart reads the committed results; the two quoted lines are read from `demo/records/NCT06172296.json` when the site is built, never typed in. Nothing in `instrument/` changes, so
the lock holds.

## 7. The look

- **The showcase's look is the pictures'** (his, 12/24): night blue, lamplight, dark wood, morning. The type is a book serif, EB Garamond in the test. **Its figures must be the upright kind:** the default "1"
  looks like a capital I, which turned "≤ 1.5" into "≤ I.5" in the first cut.
- **Improved in step 1 `[done 2026-12-24]`:** a real winter sunrise over water, with a blue, a rose and a gold stage before daylight; bare trees; a garden table and a planter by the house; print sharp enough to
  read in the close-up.
- **The family side's look is still open** (Part A §5, D2). It should feel like the same house in the morning: light, wood, the same serif for the trials' words.
- **In the results, no color ever means bad or good.**

## 8. The words

**Under 250 words of his on the whole page.** The pictures do the work. About 14 short pieces: a title, a line or two a scene, the
doors. Claude outlines each with its facts and critiques, or drafts on a pass where he asks. The sentences that state results are drafted by
Claude from `planning/06` §5's templates and approved by him word for word (scope decision 5). The trial's words are quoted, with their source.

## 9. The film

**For LinkedIn, the film is the showcase,** because most people there will never click. So it is planned as its own piece.

- **About 30 to 40 seconds, silent, words on screen,** in two shapes: tall (1080 by 1350) for the feed, wide (1920 by 1080) for the
  site and the README. The first two seconds have to work as a still.
- **The test film is its first cut:** scenes 1 to 3, then the name. *Second cut, 2026-12-24, from the final pictures, in both shapes: tall 7.5 MB, wide 11.2 MB, so the wide one
  must shrink a little to meet the limit below.* The finished one adds a closing card with what was found, in `planning/06` §5's words.
- **Made by a script from the same pictures as the page,** so a fix is a re-run and the film and the page cannot disagree. The quoted lines and every number are read from the committed files.
- **The check:** Claude reads a frame from every second against the data and `planning/06` §4 before he sees it. Horizon Compact's video took four
  attempts for wrong numbers; this method removes that kind of error.
- **On the site:** played only when asked, at most 10 MB, with a text version beside it. It is over the repo's 1 MB file limit, so it gets a named exception.
- The post itself, and its timing, stay Phase 7's and his.

## 10. Checks

Part A's checks 3, 4, 6, 7 and 9 cover this page. Added here:

1. Every number on the page comes from a committed file, and both quoted lines match the record exactly.
2. No word about war, deaths or wounds is in the page's own text or its data.
3. With JavaScript off and with motion off, every sentence and every number is present and in order.
4. None of the children's names is on the page.
5. "Coxcomb" is never used for her diagram (`planning/00` §2).
6. Weight and speed limits (§6).
7. The sentence saying what the pictures are, and the one saying why this trial, are on the page (§3).

**And people:** his reaction to each preview; one fresh session as a hiring manager with 30 seconds; one as a hostile
statistician; one as a parent who clicked the wrong door.

## 11. Order of work, and what gets cut first

**A finished site exists after Part B. Everything after that makes it better, never makes it possible.** Dates are estimates.

| When | What |
|---|---|
| *12/24, ~2:50 AM* | *First previews of the opening shown: all three turned down (§1)* |
| *12/24, ~8:58 AM* | *The lit window's test film shown: his yes to the look* |
| *12/24, ~9:06 AM* | *His tentative yes to §4 and §13* |
| **12/24** `[done]` | **Step 1, three days early:** the scripts in the repo with every borrowed file pinned; §7's improvements; the wide and tall sets, final; `tests/test_window_scene.py` |
| 12/26-12/27 | Part A's previews |
| 12/27-12/31 | Part A |
| **01/01-01/04** | **Layer 1: Scenes 1 to 4,** on every screen, stills first and motion second |
| 01/05-01/07 | Part B: results, methods, the re-run checks |
| **01/07** | **Checkpoint.** If Part B is not finished, layer 2 waits until after v1.0 |
| 01/08-01/11 | Layer 2: Scene 5; polish; the film |
| 01/12-01/13 | The close: cold reads, his page look, one deploy, still hidden from search |
| 01/13-01/17 | Phase 7 and v1.0 |

**Cut in this order if time runs short:** Scene 5's "what went wrong"; the wide film. **Never cut:** the plain chart, the stills, the phone version, the notice.

**Models:** Opus for the pictures, Scenes 1 to 3 and the reviews; Sonnet for the page around them, the chart and Scene 5.

**Cost: $0.** No model call; every tool named here is free for this use.

## 12. Definition of done

1. Scenes 1 to 4 work forward and back on all nine widths, in three engines and on his phone; the no-motion version is complete.
2. Every check in §10 passes in `make check` and CI.
3. The weight and speed limits are met, with the measurements written down.
4. Layer 2 is done, or its cut is recorded with the date.
5. The film exists in the shapes that were kept, and its frame check is recorded.
6. A stranger with 30 seconds can say what was measured and what was found, and it is right.

## 13. Decisions

**Decided, his (2026-12-24):** the family home opens at `/`, the showcase has its own address, and LinkedIn and similar posts link straight to the showcase. The history is out (§1).

**Decided, his (2026-12-24, ~8:58 AM):** the lit window, and its look as the test film shows it.

**Decided, his, tentatively (2026-12-24, ~9:06 AM), all as recommended:** D1, the five scenes (§4); D2, no animation library; D4, "What went wrong" stays, in three or four lines; **D5, the address is `/window/`.**
Turned down before it: `/coxcomb/`, `/1858/`, `/lamp/`; he found `/story/` a little plain.

**Carried from the first version unless he says otherwise:** a panel near the bottom of the family home as the door; the order and the 01/07 checkpoint in §11.

**Open, his:**
1. **D3. The family side's look** (§7), with Part A's previews.
2. **D6. The name of the project,** only if it still bothers him.

## 14. Deliberately not in this part

- Sound, narration, a custom cursor, page-wide smooth scrolling, a loading screen, a game.
- Any image or video made by a generative model. The pictures are rendered from a 3D scene; every number and every trial's words are real.
- GPT-4's re-score, the teacher's score and the paired tests: results page (Part B).
- The launch post, the README and removing the hide-from-search setting: Phase 7.

## 15. What is uncertain, named

- **How the scroll feels,** until it is built. The film shows the pictures at a fixed pace; a reader's thumb does not.
- **Smoothness on a cheap phone,** until measured. Blending two pictures is light work, so this is a smaller worry than it was.
- **Four days for layer 1** was the tightest estimate in either doc; the simpler build should ease it. The date is not moved.

## Sources checked live 2026-12-24

DappaSol's measured winners
(dappasol.com/guides/award-winning-websites) and Utsubo's three.js roundup (utsubo.com), both agencies with something to sell; InfoQ on
Firefox 159 and Mozilla's browser-compat-data; Chrome's scrollytelling guide; WebKit's scroll-animation guide; W3C on WCAG 2.2.2 and 2.3.3;
GSAP's standard license; Remotion's license FAQ; the npm registry.
