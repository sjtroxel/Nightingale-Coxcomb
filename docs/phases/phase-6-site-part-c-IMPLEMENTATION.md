# Phase 6 — The Site, Part C (the showcase and its film): IMPLEMENTATION

> **NOT APPROVED AS IT STANDS. The concept is open (2026-12-24, ~2:55 AM).** He approved a first version at ~2:42 AM, saw its opening scene as a
> working sketch, and turned the concept down (§1). **What still stands, his:** there is a showcase, at its own address, which posts link to
> directly; the family home opens at `/`; motion and a silent film are allowed here only; every screen size is designed for from the start. **What is open:** the new concept's detail, the
> scenes, the look and the address. **Nothing is built until he approves a new §1 and §4.**
> It carries out what he asked for on 2026-12-23, ~7:25 PM: a dual-purpose site, one side plain and businesslike and one side cinematic. Written from the
> scope doc's amendment; `planning/00` §2 and §4; `planning/04` §3.1 and §5; `planning/06` §4-§8; `planning/07` §1, §7 and §13; the committed results in
> `benchmark/results/`; and the live research in §2. Part A's doc (`phase-6-site-part-a-IMPLEMENTATION.md`) sets the shell this part stands on.
> Each step is marked `[done]` with its date when it lands. This doc may turn out wrong; it may not be silently wrong.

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

### The direction in its place (his yes to it, ~2:58 AM: more color, and the magic moment, are necessary; the detail still needs his approval)

**Open with the project itself.** A wall of real trial rules that nobody could read; it breaks apart and the pieces become clear cards; then the 959 judgments sort themselves as
five AI setups take the same test. Nothing needs explaining, for either kind of reader. **It should be bolder than the sketch was:** more color, more depth, more movement. The results
may still form petals, as a quiet nod to the name and no more.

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

## 4. The scenes (a proposal, for his approval)

Four, in two layers (§11). Scenes 1, 2 and 4 are what remained of the first version once the history came out; scene 3 is an open question. Each is written as **what you see**, **what is
true about it**, and **what a still looks like**.

### Scene 1. The page nobody can read *(layer 1; the signature)*

- **You see** a wall of text fill the screen edge to edge: one real trial's rules, exactly as published. It holds, a
  beat too long. Then it comes apart along its real seams. Every rule lifts out and settles into order, and one comes
  forward and becomes **the actual card from the family pages,** the trial's words in one voice and the plain words in another.
- **True:** the text is the real record, cut by the project's real splitter, with its date and NCT number. The trial is chosen
  by a stated rule, the longest in the sample (NCT04978727, 114 lines), not for its looks. No story is attached and no label is shown.
- **Then** the first door: "This is what a family sees," to the family home.
- **Still:** the wall beside the card.

### Scene 2. 959 judgments, five setups *(layer 1; the result)*

- **You see 959 dots, and each one is a real judgment** that physicians labeled. For each setup the dots sort themselves:
  agreed with the physicians, or didn't. The agreed ones gather into a petal. **Every dot takes the same
  room, so the petal's area is the count,** with no way to exaggerate. A thin arc marks what a script
  scores by always giving the most common answer: 65.1%.
- **The turn:** the free model on a laptop lands at 58.7%, **under that line, though its interval reaches 65.1%, so the page says it did no
  better than the line, never that it did worse.** Then it is trained on a larger open model's answers,
  the dots that changed move, and it rises to 70.7%.
- **Then the petals flatten into the plain chart,** because petals are beautiful and hard to compare. Five points, five
  intervals, the floor, and the physicians' own range:

| Setup | Agreed, of 959 | Share | 95% interval |
|---|---|---|---|
| Opus 5.5 | 759 | 79.1% | 75.1-82.7% |
| Sonnet 5.5 | 742 | 77.4% | 72.8-81.5% |
| Haiku 5.5 | 710 | 74.0% | 69.1-78.6% |
| Free model, fine-tuned | 678 | 70.7% | 65.5-75.5% |
| Free model, as published | 563 | 58.7% | 52.5-65.1% |
| *Always the most common answer* | *624* | *65.1%* | *59.9-69.6%* |

- **True:** dot by dot, from the committed replies and the frozen scorer; a test holds each setup's dots equal to its published count. **Written on
  the chart:** adults' written case descriptions, never children's; each physician's own labels scored 88.7-90.0% against the consensus, by the paper; the
  fine-tuning gain is 12.0 points (98.3% interval 1.4 to 21.3), which the test calls distinguishable **and which could be small**.
- **Still:** the plain chart, which is also the page's main picture for search and sharing.

### Scene 3. What went wrong *(layer 2; open, his)*

- **You see** a short, plain list of what went wrong here or fell short: the splitter that put "Pregnant or breastfeeding" on the wrong list and was fixed; the
  explanations that read at grade 9 against a target of 8; 59 of 863 explanations withheld; and that no person checked the rest. Each line links to its place in the repo.
- **It came from the turned-down story,** so whether it stays is his call again. The case for it on its own: hardly any showcase admits anything, and a senior engineer would remember it.

### Scene 4. How it was kept honest, and the doors out *(layer 2)*

- **You see** the test sealed before any setup saw it, one reveal, the total spent against the $30 limit, and time and
  cost per thousand judgments. Then the doors: the results, the methods, the code, and the family side.
- **The film** (§9) is offered here, never autoplayed.

## 5. Every screen, from the first sketch

- **Designed for a phone held upright first, then widened.** Each scene has two compositions, tall and wide, not one
  squeezed. On a phone the picture fills the width and the words sit below it, never on top of it.
- **The same nine widths, phone-on-its-side and three browser engines as Part A §11,** with a picture of every scene at its start,
  middle and end.
- **Slower phones get a lighter version by measurement, not by guessing the model:** if frames run slow in the first second, the effects thin out, never the
  959 dots, since each is one judgment.
- **Less motion** (`prefers-reduced-motion`), or a **"Show without motion" button** that anyone can press: the stills, in
  order, with all the words. Designed as a real version of the page, not a fallback.

## 6. How it is built

- **The page is finished HTML like every other** (Part A §4), with every word and every still in it. **One script then brings it to
  life.** If the script fails, the page is still complete.
- **GSAP with ScrollTrigger** ties each scene to the reader's scroll, and its own media handling switches between tall, wide and no-motion.
  D2 has the alternatives.
- **The moving pieces are drawn by the graphics chip with a small hand-written WebGL program,** so there is room for depth and a great many particles. If the new concept
  wants true 3D, three.js (136 KB) is reconsidered in D2. *Measured in the sketch: about 18,000 dots on ordinary canvas took 17 ms a frame with no graphics chip, right at the limit for smooth motion.*
- **No React in the browser here either.** That keeps the page under the existing 100 KB budget for code: about 46 KB of GSAP plus ours.
- **Weight: at most 1.5 MB before anyone plays the film,** close to the lightest of the winners measured in §2 (1.4 MB).
- **Speed, measured on a slowed-down phone profile:** the first scene readable within 2.5 seconds; no page jumping; scrolling
  that stays smooth, with no freeze over 50 ms once loaded.
- **Security policy:** `media-src 'self'` for the film. Step 1 proves GSAP and WebGL run under the current policy, served as Vercel
  will serve it. If GSAP needs a looser one, D2 is reopened rather than the policy loosened.

**New data, one file:** `web/src/data/judgments.json` (959 rows, agreed or not for each setup). It is written by a new module from the committed replies
through the frozen scorer, checked byte for byte in `make check`. It is the published result drawn one dot at a time: no new figure and no
new analysis. Nothing in `instrument/` changes, so the lock holds.

## 7. The look (open)

- The old-paper look came from the turned-down story, so **it is open again, here and on the family side** (Part A §5, D2). The new previews offer clearly different directions, not one with variations.
- **Bolder than the sketch:** color, depth, movement. Still not the machine-made look §2 describes, and not a black page with a glow.
- **In the results, no color ever means bad or good.**
- The two sides should still feel like one project.

## 8. The words

**Under 250 words of his on the whole page.** The pictures do the work. About 14 short pieces: a title, one or two sentences a scene, the
doors. Claude outlines each with its facts and critiques, or drafts on a pass where he asks. The sentences that state results are drafted by
Claude from `planning/06` §5's templates and approved by him word for word (scope decision 5). The trial's words are quoted, with their source.

## 9. The film

**For LinkedIn, the film is the showcase,** because most people there will never click. So it is planned as its own piece.

- **35 to 45 seconds, silent, words on screen,** in two shapes: tall (1080 by 1350) for the feed, wide (1920 by 1080) for the
  site and the README. The first two seconds have to work as a still.
- **Recorded from the page itself:** a script steps the real scenes one frame at a time, at 60 frames a second, and ffmpeg joins them. Nothing is redrawn
  or generated by a video model, so **every number in it is the page's number**, and a fix to the page is a re-run.
- **The check:** Claude reads a frame from every second against the data and `planning/06` §4 before he sees it. Horizon Compact's video took four
  attempts for wrong numbers; this method removes that kind of error.
- **On the site:** played only when asked, at most 10 MB, with a text version beside it. It is over the repo's 1 MB file limit, so it gets a named exception.
- The post itself, and its timing, stay Phase 7's and his.

## 10. Checks

Part A's checks 3, 4, 6, 7 and 9 cover this page. Added here:

1. Every number on the page comes from a committed file; each setup's dots equal its published count.
2. No word about war, deaths or wounds is in the page's own text or its data.
3. With JavaScript off and with motion off, every sentence and every number is present and in order.
4. None of the children's names is on the page.
5. "Coxcomb" is never used for her diagram (`planning/00` §2).
6. Weight and speed limits (§6).

**And people:** his reaction to each preview; one fresh session as a hiring manager with 30 seconds; one as a hostile
statistician; one as a parent who clicked the wrong door.

## 11. Order of work, and what gets cut first

**A finished site exists after Part B. Everything after that makes it better, never makes it possible.** Dates are estimates.

| When | What |
|---|---|
| *12/24, ~2:50 AM* | *First previews of the opening shown: all three turned down (§1)* |
| **next session** | **The new concept, talked through and approved by him, before any more is drawn** |
| 12/26-12/27 | **New previews, beside Part A's:** the opening first, in clearly different directions; the policy and phone tests |
| 12/27-12/31 | Part A |
| **01/01-01/04** | **Layer 1: Scenes 1 and 2,** on every screen, stills first and motion second |
| 01/05-01/07 | Part B: results, methods, the re-run checks |
| **01/07** | **Checkpoint.** If Part B is not finished, layer 2 waits until after v1.0 |
| 01/08-01/11 | Layer 2: Scenes 3 and 4; polish; the film |
| 01/12-01/13 | The close: cold reads, his page look, one deploy, still hidden from search |
| 01/13-01/17 | Phase 7 and v1.0 |

**Cut in this order if time runs short:** Scene 4's animation; Scene 3; the wide film. **Never cut:** the plain chart, the stills, the phone version, the notice.

**Models:** Opus for the previews, Scenes 1 and 2 and the reviews; Sonnet for the stills, the data module, the film script and the remaining scenes.

**Cost: $0.** No model call; every tool named here is free for this use.

## 12. Definition of done

1. Scenes 1 and 2 work forward and back on all nine widths, in three engines and on his phone; the no-motion version is complete.
2. Every check in §10 passes in `make check` and CI.
3. The weight and speed limits are met, with the measurements written down.
4. Layer 2 is done, or its cut is recorded with the date.
5. The film exists in the shapes that were kept, and its frame check is recorded.
6. A stranger with 30 seconds can say what was measured and what was found, and it is right.

## 13. Decisions

**Decided, his (2026-12-24):** the family home opens at `/`, the showcase has its own address, and LinkedIn and similar posts link straight to the showcase. The history is out (§1).

**Agreed in general on the first version, to confirm with the new concept:** a panel near the bottom of the family home as the door; GSAP with a hand-written renderer; a silent film
recorded from the page; the order and the 01/07 checkpoint in §11.

**Open, his:**
1. **D1. The new concept in detail (§1, §4).** The direction has his yes: the trial rules breaking apart as the opening, in color.
2. **D2. The tools,** if the concept wants true 3D: GSAP with a hand-written renderer (46 KB and ours), or three.js (136 KB more).
3. **D3. The look,** for both sides of the site (§7).
4. **D4. Scene 3, what went wrong:** keep or drop.
5. **D5. The address.** `/lamp/` is a placeholder he does not like. Turned down: `/coxcomb/` (repeats the site's name), `/1858/` (reads like a serial number, and the date is no longer the
   story). He likes `/story/` but finds it a little plain, and it sits close to the family side's `/stories/`. Not yet reacted to: `/findings/`, `/unfolded/`, `/petals/`. Settled before the close.
6. **D6. The name of the project,** only if it still bothers him.

## 14. Deliberately not in this part

- Sound, narration, a custom cursor, page-wide smooth scrolling, a loading screen, a game.
- Any image or video made by a generative model. Everything shown is drawn from real data.
- GPT-4's re-score, the teacher's score and the paired tests: results page (Part B).
- The launch post, the README and removing the hide-from-search setting: Phase 7.

## 15. What is uncertain, named

- **Whether it is stunning.** The first attempt was not, for him. The next concept is talked through before it is drawn.
- **Smoothness on a cheap phone,** until measured. §5's lighter version is the answer if it is poor.
- **Four days for layer 1** is the tightest estimate in either doc.

## Sources checked live 2026-12-24

DappaSol's measured winners
(dappasol.com/guides/award-winning-websites) and Utsubo's three.js roundup (utsubo.com), both agencies with something to sell; InfoQ on
Firefox 159 and Mozilla's browser-compat-data; Chrome's scrollytelling guide; WebKit's scroll-animation guide; W3C on WCAG 2.2.2 and 2.3.3;
GSAP's standard license; Remotion's license FAQ; the npm registry.
