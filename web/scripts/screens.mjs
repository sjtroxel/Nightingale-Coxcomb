// Every page type on every screen, in real browsers (Phase 6 Part A IMPLEMENTATION doc section 11). Run after `npm run build`:
//
//   node scripts/screens.mjs [chromium] [firefox] [webkit] [--shots=FOLDER] [--only=NAME]
//
// With no browser named it runs Chromium, which is what `make check` and CI do. It serves dist/ itself, under the headers the
// deploy serves, and exits 1 if on any page at any size:
//
//   - the page scrolls sideways, as it opens or with every section open;
//   - two pieces of text lie on top of each other;
//   - something to tap is under 44 px either way (a link inside a sentence is exempt, as in WCAG 2.5.8);
//   - the browser reports an error, which includes anything the security policy blocks;
//   - axe-core finds a fault, color contrast included, which the Vitest run cannot see (at two sizes, one in each mode);
//   - a reader using only the keyboard reaches something they cannot see: no focus ring, or hidden under a bar;
//   - the page as printed shows what it should not, or leaves out a rule or a chosen question;
//   - a page asks another host for anything, but for the one question a trial of the finder asks ClinicalTrials.gov, and the
//     search's, which must not say the age or the state.
//
// The box where a reader writes about their own situation is answered by the site's own function with its made-up reader, which
// vite.config.ts serves, so what a browser sends and the function's own checks on it are the real ones.
//
// ClinicalTrials.gov's answers are made here, so that no run depends on it: the same rules, changed ones, a trial that has
// closed, and no answer; and for the search, the snapshot's own trials, or a failure. The security policy is the real one, so a page that could not ask would be seen.
//
// `--only=own` looks at the page types whose names start so, while something is being built. `make check` never uses it.
// `--shots` also saves one sheet of small pictures for each page type and browser, to look at.
import { existsSync, mkdirSync, readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import * as playwright from "playwright";
import { preview } from "vite";

const WEB = fileURLToPath(new URL("../", import.meta.url));
const AXE = readFileSync(join(WEB, "node_modules/axe-core/axe.min.js"), "utf8");
const ENGINES = ["chromium", "firefox", "webkit"];

// Phones, one on its side, tablets, laptops and up. 640 by 400 is a 1280 px laptop zoomed to 200%, and 320 by 256 is WCAG
// 1.4.10's smallest: the same laptop at 400%.
const SIZES = [
  [320, 256],
  [360, 740],
  [390, 844],
  [430, 932],
  [844, 390],
  [640, 400],
  [768, 1024],
  [1024, 768],
  [1280, 800],
  [1440, 900],
  [1920, 1080],
  [2560, 1440],
];

const args = process.argv.slice(2);
const shots = args.find((arg) => arg.startsWith("--shots="))?.slice("--shots=".length);
const only = args.find((arg) => arg.startsWith("--only="))?.slice("--only=".length) ?? "";
const named = args.filter((arg) => !arg.startsWith("--"));
if (named.some((name) => !ENGINES.includes(name))) {
  console.error(`screens: choose from ${ENGINES.join(", ")}`);
  process.exit(2);
}
const engines = named.length === 0 ? ["chromium"] : named;
// Pages open at once in each engine; the engines run side by side.
const AT_ONCE = engines.length === 1 ? 6 : 4;

/**
 * The trials the finder lists: the heaviest page with plain words and without, one shown whole, and a middling one with plain
 * words after each other answer.
 */
function finderTypes() {
  const all = readdirSync(join(WEB, "dist/trials"))
    .map((nct) => ({
      nct,
      path: `/trials/${nct}/`,
      html: readFileSync(join(WEB, "dist/trials", nct, "index.html"), "utf8"),
    }))
    .sort((a, b) => a.html.length - b.html.length);
  const listed = all.filter(({ html }) => html.includes('class="on-page"'));
  const whole = all.filter(({ html }) => !html.includes('class="on-page"'));
  const plain = listed.filter(({ html }) => html.includes('class="means"'));
  const bare = listed.filter(({ html }) => !html.includes('class="means"'));
  const middling = plain[Math.floor(plain.length / 2)];
  const type = (name, { nct, path }, answer) => ({ name, path, nct, answer });
  return [
    type("trial-words", plain.at(-1), "same"),
    type("trial-rules", bare.at(-1), "same"),
    type("whole", whole.at(-1), "same"),
    type("changed", middling, "changed"),
    type("closed", middling, "closed"),
    type("none", middling, "none"),
    // The reader's own box: filled in, with a warning; read, on the page with the most to show; read, and nothing found; closed.
    { ...type("own-form", middling, "same"), own: "form" },
    { ...type("own-result", plain.at(-1), "same"), own: "result" },
    { ...type("own-nothing", middling, "same"), own: "nothing" },
    { ...type("own-closed", middling, "same"), own: "closed" },
  ];
}

/** The page types where a rule that is chosen gets a space for a note. */
const TAKES_NOTES = ["trial-words", "trial-rules"];

const API = "https://clinicaltrials.gov/api/v2/studies/";
const NEW_RULES =
  "Inclusion Criteria:\n\n* Age \\>= 2 years\n  * With a part\n\nExclusion Criteria:\n\n* None";
const snapshots = join(WEB, "../demo/finder/snapshot");
const snapshot = join(snapshots, readdirSync(snapshots).sort().at(-1));
const served = (name) => JSON.parse(readFileSync(join(snapshot, name), "utf8"));
const numberOf = ({ protocolSection: s }) => s.identificationModule.nctId;
const records = new Map(
  readdirSync(snapshot)
    .filter((name) => /^studies-\d+\.json$/.test(name))
    .flatMap((name) => served(name).studies)
    .map((record) => [numberOf(record), record]),
);

/**
 * The home page after a search. Each `search` is what is chosen, and how ClinicalTrials.gov answers: one cancer with a state
 * and its wider group, the same at an age that brings in trials only for adults, a failure, and no cancer of the list.
 */
const SEARCHES = [
  { name: "results", search: { cancer: "all", group: "blood", age: "4", state: "Missouri" } },
  { name: "results-grown", search: { cancer: "ewing", group: "bone-soft", age: "19", state: "" } },
  { name: "results-failed", search: { cancer: "nb", age: "6", state: "abroad", down: true } },
  { name: "results-other", search: { cancer: "other", age: "12", state: "" } },
];
const cancerList = JSON.parse(readFileSync(join(WEB, "../demo/finder/cancers.json"), "utf8"));

/** Answers a search as ClinicalTrials.gov did on the snapshot's day; null for a question it was not asked then. */
function answerSearch(url, { cancer, group, age, state, down }) {
  if (!url.href.startsWith("https://clinicaltrials.gov/api/v2/")) return null;
  if (new RegExp(`${state || "Missouri"}|\\b${age}\\b`).test(decodeURIComponent(url.search))) return null;
  if (down) return { status: 503, body: "" };
  const headers = { "Access-Control-Allow-Origin": "*" };
  if (url.pathname.endsWith("/version")) return { headers, json: served("version.json") };
  const asked = url.searchParams.get("query.cond");
  const wide = cancerList.groups.find(({ id }) => id === group).wide_search;
  const one = cancerList.cancers.find(({ id }) => id === cancer).search;
  if (asked !== wide && asked !== one) return null;
  const studies = served(`${asked === wide ? `group-${group}` : `cancer-${cancer}`}-1.json`).studies.map(
    (record) => records.get(numberOf(record)),
  );
  if (age >= 18) {
    // The snapshot's searches were for children, so a trial only for adults is made from one of them.
    const adult = structuredClone(studies[0]);
    adult.protocolSection.identificationModule.nctId = "NCT99999999";
    adult.protocolSection.eligibilityModule = { minimumAge: "18 Years" };
    studies.push(adult);
  }
  return { headers, json: { totalCount: studies.length, studies } };
}

/** What is written in the reader's own box. Nobody real: the words are made up, and the number is one kept for such uses. */
const OWN = {
  form: "She is six.\nHer nurse is at 573-555-0100, and her last scan was on March 14, 2026.",
  result:
    "He is seven. He has leukemia, and it came back in his bone marrow in October. He had chemotherapy and one other treatment before that. " +
    "His heart and his kidneys were fine at the last tests. He gets tired fast, but some mornings he goes to school. We are so tired.",
  nothing: "Oh no.",
  closed: "",
};

/** Opens the reader's own box and does with it what a reader would, as far as this page type goes. */
async function write(page, own, faults) {
  if (own === "closed")
    await page.route("**/api/beside/", (route) =>
      route.fulfill({ status: 503, json: { version: 1, reason: "day" } }),
    );
  await page.click(".sit-open");
  if (own === "closed") {
    await page.locator('[data-why="day"]').waitFor({ timeout: 10_000 });
    if (await page.locator("#sit-text").isVisible()) faults.push("asks for words when it is closed");
    return;
  }
  await page.fill("#sit-text", OWN[own]);
  await page.check("#sit-yes");
  await page.click(".sit-go");
  if (own === "form") {
    const hits = await page.locator(".sit-found li").allTextContents();
    if (hits.join() !== "573-555-0100,March 14, 2026") faults.push(`points at "${hits.join()}"`);
    return;
  }
  await page
    .locator(".sit-result")
    .waitFor({ timeout: 10_000 })
    .catch(() => faults.push("the box gave no result"));
  const seen = await page.evaluate(() => ({
    focus: document.activeElement.id,
    beside: [...document.querySelectorAll(".card .sit-mine q")].map((q) => q.textContent),
    none: document.querySelectorAll(".card .sit-none").length,
    bare: [...document.querySelectorAll(".card[data-line]")].filter((c) => !c.querySelector(".sit-mine"))
      .length,
    listed: [...document.querySelectorAll(".sit-list q")].map((q) => q.textContent),
    placed: document.querySelectorAll(".sit-placed li").length,
    loose: document.querySelectorAll(".sit-loose li").length,
  }));
  if (seen.focus !== "situation") faults.push(`after a reading the focus is on "${seen.focus}"`);
  if (own === "nothing") {
    if (seen.beside.length + seen.none + seen.listed.length > 0)
      faults.push("nothing was found, and cards say so");
    return;
  }
  const sorted = (sentences) => [...sentences].sort().join(" ");
  if (sorted(seen.listed) !== sorted(OWN.result.split(/(?<=\.) /)))
    faults.push("the lists are not what was written");
  if (seen.placed === 0 || seen.loose === 0) faults.push("one of the two lists is empty");
  if (seen.beside.length === 0 || seen.none === 0 || seen.bare > 0) faults.push("a rule says nothing");
  if (seen.beside.some((words) => !OWN.result.includes(words))) faults.push("words the reader did not write");
}

/** Answers for ClinicalTrials.gov, and refuses every other host. */
async function answerFor(context, type, faults) {
  await context.route(
    (url) => url.hostname !== "127.0.0.1",
    async (route) => {
      const url = route.request().url();
      const found = type.search && answerSearch(new URL(url), type.search);
      if (found) return route.fulfill(found);
      if (
        type.nct === undefined ||
        url !== `${API}${type.nct}?fields=NCTId,OverallStatus,EligibilityCriteria`
      ) {
        faults.push(`asked for ${url.slice(0, 120)}`);
        return route.abort();
      }
      if (type.answer === "none") return route.fulfill({ status: 500, body: "" });
      return route.fulfill({
        headers: { "Access-Control-Allow-Origin": "*" },
        json: {
          protocolSection: {
            identificationModule: { nctId: type.nct },
            statusModule: { overallStatus: type.answer === "closed" ? "COMPLETED" : "RECRUITING" },
            eligibilityModule: {
              eligibilityCriteria:
                type.answer === "changed"
                  ? NEW_RULES
                  : records.get(type.nct).protocolSection.eligibilityModule.eligibilityCriteria,
            },
          },
        },
      });
    },
  );
}

/** One of each page type; of the trials beside a story, the heaviest and the lightest file. */
function pageTypes() {
  const stories = join(WEB, "dist/stories");
  const trials = readdirSync(stories)
    .flatMap((slug) => readdirSync(join(stories, slug)).map((name) => `/stories/${slug}/${name}/`))
    .filter((path) => existsSync(join(WEB, "dist", path, "index.html")))
    .map((path) => ({ path, bytes: readFileSync(join(WEB, "dist", path, "index.html")).length }))
    .sort((a, b) => a.bytes - b.bytes);
  return [
    { name: "home", path: "/" },
    ...SEARCHES.map((type) => ({ ...type, path: "/" })),
    { name: "story", path: "/stories/nora/" },
    { name: "trial-long", path: trials.at(-1).path },
    { name: "trial-short", path: trials[0].path },
    { name: "help", path: "/help/" },
    { name: "about", path: "/about/" },
    { name: "privacy", path: "/privacy/" },
    { name: "results", path: "/results/" },
    { name: "methods", path: "/methods/" },
    { name: "site-methods", path: "/methods/site/" },
    { name: "not-found", path: "/404.html" },
    ...finderTypes(),
  ];
}

/** Runs in the page: what is wrong with its layout now. */
function layoutFaults() {
  const faults = [];
  const wide = document.documentElement.scrollWidth - document.documentElement.clientWidth;
  if (wide > 0) faults.push(`scrolls ${wide} px sideways`);

  const shown = (el) => el.checkVisibility({ visibilityProperty: true, contentVisibilityAuto: true });
  const label = (el) =>
    `${el.tagName.toLowerCase()}.${el.className || "-"} "${el.textContent.trim().slice(0, 28)}"`;
  // A link is inside a sentence when the block it is in has words of its own beside it.
  const inSentence = (el) => {
    if (el.tagName !== "A" || getComputedStyle(el).display !== "inline") return false;
    const rest = (el.closest("p, li")?.textContent ?? "").replace(el.textContent, "").trim();
    return rest.length > 0;
  };
  for (const el of document.querySelectorAll("a, button, summary, label, select")) {
    // A label over its box is not what is tapped: the box is.
    if (
      !shown(el) ||
      el.classList.contains("skip") ||
      inSentence(el) ||
      el.matches("#finder label, .sit-label")
    )
      continue;
    const { width, height } = el.getBoundingClientRect();
    if (height < 43.5 || width < 43.5)
      faults.push(`${Math.round(width)}x${Math.round(height)} to tap: ${label(el)}`);
  }

  // Text on text. Bars that stay in place are meant to lie over what scrolls beneath them, and the header over its picture. Of the drawings, only the charts have words (.strip).
  const pieces = [];
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let node = walker.nextNode(); node !== null; node = walker.nextNode()) {
    const parent = node.parentElement;
    if (
      node.data.trim() === "" ||
      !shown(parent) ||
      parent.closest(".skip, .on-page, .q-print, svg:not(.strip)")
    )
      continue;
    let clip = null;
    for (let up = parent; up !== document.body; up = up.parentElement)
      if (/hidden|clip/.test(getComputedStyle(up).overflowY)) clip = up.getBoundingClientRect();
    const range = document.createRange();
    range.selectNodeContents(node);
    for (const box of range.getClientRects()) {
      const middle = (box.top + box.bottom) / 2;
      if (box.width < 2 || (clip !== null && (middle > clip.bottom || middle < clip.top))) continue;
      // A font's box is taller than its letters: the middle half of it is ink in any line.
      const quarter = box.height / 4;
      pieces.push({
        node,
        left: box.left + 1,
        right: box.right - 1,
        top: box.top + quarter,
        bottom: box.bottom - quarter,
      });
    }
  }
  pieces.sort((a, b) => a.top - b.top);
  pieces.forEach((one, index) => {
    for (let next = index + 1; next < pieces.length && pieces[next].top < one.bottom; next += 1) {
      const two = pieces[next];
      if (two.left < one.right && one.left < two.right && one.node !== two.node)
        faults.push(
          `text on text: "${one.node.data.trim().slice(0, 24)}" and "${two.node.data.trim().slice(0, 24)}"`,
        );
    }
  });
  return faults;
}

/** Runs in the page: what a keyboard reader would miss about the element that has the focus. */
function focusFault() {
  const el = document.activeElement;
  if (el === null || el === document.body) return { at: null };
  const style = getComputedStyle(el);
  const name = `${el.tagName.toLowerCase()}.${el.className || "-"} "${el.textContent.trim().slice(0, 28)}"`;
  const box = el.getClientRects()[0] ?? el.getBoundingClientRect();
  const at = [...document.querySelectorAll("a, button, summary, input, select, textarea, main")].indexOf(el);
  if (style.outlineStyle === "none" || Number.parseFloat(style.outlineWidth) < 1)
    return { at, fault: `no ring: ${name}` };
  const x = Math.min(Math.max(box.left + Math.min(box.width / 2, 20), 0), innerWidth - 1);
  const seen = [0.25, 0.5, 0.75].some((share) => {
    const top = document.elementFromPoint(x, box.top + box.height * share);
    return top !== null && (el.contains(top) || top.contains(el) || top.closest("label")?.contains(el));
  });
  return seen ? { at } : { at, fault: `focused and out of sight: ${name}` };
}

async function open(browser, size, night, type, url, faults) {
  const context = await browser.newContext({
    viewport: { width: size[0], height: size[1] },
    colorScheme: night ? "dark" : "light",
    reducedMotion: "reduce",
  });
  await answerFor(context, type, faults);
  const page = await context.newPage();
  // The page that is not there is a 404, and a browser says so; so it does of the answer that is made to fail.
  const expected =
    type.answer === "none" ? /500/ : type.search?.down || type.own === "closed" ? /503/ : /404/;
  page.on("console", (message) => {
    if (message.type() === "error" && !expected.test(message.text()))
      faults.push(`console: ${message.text().slice(0, 160)}`);
  });
  page.on("pageerror", (error) => faults.push(`error: ${String(error).slice(0, 160)}`));
  await page.goto(url);
  await page.evaluate(() => document.fonts.ready.then(() => undefined));
  if (type.answer !== undefined) {
    const said = page.locator(`[data-fresh="${type.answer}"]`);
    await said.waitFor({ timeout: 10_000 }).catch(() => faults.push(`never said "${type.answer}"`));
    const [cards, now] = await page.evaluate(() =>
      [".card, section .whole", ".now"].map((all) =>
        [...document.querySelectorAll(all)].some((el) => el.checkVisibility()),
      ),
    );
    if (!cards) faults.push("shows no rules at all");
    if (now !== (type.answer === "changed")) faults.push("today's rules are shown, or not, by mistake");
  }
  if (type.search !== undefined) await search(page, type.search, faults);
  if (type.own !== undefined) await write(page, type.own, faults);
  return page;
}

/** Chooses, presses the button and waits for the list, or for what stands in its place; then opens the wider list. */
async function search(page, { cancer, age, state, group }, faults) {
  await page.selectOption("#cancer", cancer);
  await page.selectOption("#age", age);
  await page.selectOption("#state", state);
  await page.click("#finder button");
  const settle = () => page.waitForFunction(() => !document.querySelector("#results [role='status']"));
  await settle();
  const { focus, listed, y } = await page.evaluate(() => ({
    focus: document.activeElement.id,
    listed: document.querySelectorAll("#results .found > li").length,
    y: scrollY,
  }));
  if (focus !== "results-h") faults.push(`after a search the focus is on "${focus}", not on the results`);
  if (y !== 0) faults.push(`the results open ${y} px down`);
  if (listed > 0 !== (group !== undefined)) faults.push(`lists ${listed} trials`);
  if (new URL(page.url()).search + new URL(page.url()).hash !== "") faults.push("the address has changed");
  if (group === undefined) return;
  await page.click("[data-fold=wide] > summary");
  const wider = page.locator("[data-fold=wide] .found > li").first();
  await wider.waitFor({ state: "attached", timeout: 10_000 }).catch(() => faults.push("no wider list"));
  await page.evaluate(() => {
    document.querySelector("[data-fold=wide]").open = false;
    document.querySelector("#results-h").focus();
    scrollTo(0, 0);
  });
}

const openAll = () => {
  for (const details of document.querySelectorAll("details"))
    if (!details.closest(".on-page")) details.open = true;
};

async function screen(browser, engine, type, size, index, url) {
  const faults = [];
  const night = index % 2 === 1;
  const page = await open(browser, size, night, type, url, faults);
  let picture;
  if (shots !== undefined) {
    await page.waitForLoadState("networkidle");
    // Playwright puts a style of its own into Safari's engine to take a picture, and the policy refuses it: not the site's.
    const before = faults.length;
    picture = await page.screenshot({ type: "jpeg", quality: 70 });
    faults.length = before;
  }
  faults.push(...(await page.evaluate(layoutFaults)));
  await page.evaluate(openAll);
  faults.push(...(await page.evaluate(layoutFaults)).map((fault) => `all open: ${fault}`));
  if (size[0] === 360 || size[0] === 1280) {
    await page.evaluate(AXE);
    faults.push(
      ...(await page.evaluate(async () => {
        const { violations } = await globalThis.axe.run();
        return violations.map((v) => `axe ${v.id}, ${v.nodes.length} times: ${v.nodes[0].target}`);
      })),
    );
  }
  await page.context().close();
  return {
    where: `${engine} ${type.name} ${size.join("x")} ${night ? "night" : "morning"}`,
    faults,
    picture,
  };
}

/** Tab through a page. The longest pages stop after 150 steps, by when every kind of thing has had the focus. */
async function keyboard(browser, engine, type, size, url) {
  const faults = [];
  const page = await open(browser, size, false, type, url, faults);
  // After a search the focus is on the results already, so this goes back to the top of the page first.
  if (type.search !== undefined || type.own !== undefined)
    await page.evaluate(() => document.querySelector(".skip").focus());
  let last = -1;
  let steps = 0;
  for (; steps < 150; steps += 1) {
    await page.keyboard.press("Tab");
    const { at, fault } = await page.evaluate(focusFault);
    if (at === null || at < last) break;
    if (fault !== undefined) faults.push(fault);
    last = at;
  }
  if (steps < 5) faults.push(`the Tab key reached only ${steps} things`);
  if (type.name.startsWith("trial")) {
    // From the end back up through the questions, where a bar stays at the foot of a wide window.
    await page.evaluate(() => document.querySelector(".q-print button").focus());
    for (let step = 0; step < 12; step += 1) {
      await page.keyboard.press("Shift+Tab");
      const { fault } = await page.evaluate(focusFault);
      if (fault !== undefined) faults.push(`backward: ${fault}`);
    }
    await page.evaluate(() => document.querySelector(".questions input").focus());
    await page.keyboard.press("Space");
    const said = await page.evaluate(() => document.querySelector(".q-print [role='status']").textContent);
    if (!said.startsWith("1 ")) faults.push(`the space bar did not choose a question: "${said}"`);
    if (TAKES_NOTES.includes(type.name)) {
      await page.keyboard.press("Tab");
      await page.keyboard.press("Tab");
      const note = await page.evaluate(() => document.activeElement.matches(".note textarea"));
      if (!note) faults.push("the keyboard does not reach the note of a chosen rule");
      const { fault } = await page.evaluate(focusFault);
      if (fault !== undefined) faults.push(`note: ${fault}`);
    }
  }
  await page.context().close();
  return { where: `${engine} ${type.name} ${size.join("x")} keyboard`, faults };
}

/** A trial's page as the browser prints it: from each button, and from the browser's own command. */
async function paper(browser, engine, type, url) {
  const faults = [];
  const page = await open(browser, [720, 960], true, type, url, faults);
  const look = (press) =>
    page.evaluate((selector) => {
      window.print = () => {};
      if (selector !== null) document.querySelector(selector).click();
      window.dispatchEvent(new Event("beforeprint"));
      const seen = (all) => [...document.querySelectorAll(all)].filter((el) => el.checkVisibility()).length;
      const body = getComputedStyle(document.body);
      return {
        cards: seen(".card"),
        questions: seen(".questions li"),
        rules: seen(".q-rule"),
        notice: seen(".notice"),
        written: seen(".questions > .by"),
        paper: [...document.querySelectorAll(".note-paper")].filter((el) => el.checkVisibility()).length,
        boxes: seen("textarea"),
        screenOnly: seen(
          ".picture, .switch, .on-page, .q-print, .q-choose, .sit-form, .sit-start, .sit-buttons, .sit-danger",
        ),
        own: seen(".card .sit-mine:not(.sit-none)"),
        ownList: seen(".sit-list li"),
        ownAsked: seen(".questions .sit-paper"),
        colors: `${body.backgroundColor} ${body.color}`,
      };
    }, press);
  const cards = await page.evaluate(() => document.querySelectorAll(".card").length);
  const all = await page.evaluate(() => document.querySelectorAll(".questions li").length);
  await page.emulateMedia({ media: "print" });
  const want = (name, got, wanted) => {
    for (const [key, value] of Object.entries({
      notice: 1,
      written: type.name === "trial-rules" ? 0 : 1,
      paper: 0,
      boxes: 0,
      screenOnly: 0,
      colors: "rgb(255, 255, 255) rgb(34, 40, 58)",
      own: 0,
      ownList: 0,
      ownAsked: 0,
      ...wanted,
    }))
      if (got[key] !== value) faults.push(`${name}: ${key} is ${got[key]}, not ${value}`);
  };
  const questions = "button[data-print='questions']";
  if (type.own === "result") {
    // With a reading: under each question that comes from a rule with a sentence, and in the cards of the whole page.
    const [own, ownAsked, ownList] = await page.evaluate(() =>
      [".card .sit-mine:not(.sit-none)", ".questions .sit-paper", ".sit-list li"].map(
        (all) => document.querySelectorAll(all).length,
      ),
    );
    if (ownAsked === 0) faults.push("no question has the reader's own words");
    want("the questions", await look(questions), { cards: 0, questions: all, ownAsked });
    want("the browser's own print", await look(null), { cards, questions: all, rules: 0, own, ownList });
    await page.context().close();
    return { where: `${engine} ${type.name} paper`, faults };
  }
  want("the questions", await look(questions), { cards: 0, questions: all });
  await page.evaluate(() => document.querySelector(".questions input").click());
  const notes = TAKES_NOTES.includes(type.name) ? { paper: 1 } : {};
  if (TAKES_NOTES.includes(type.name)) {
    // A note is printed whole, as words; the box it was typed in is not.
    await page.emulateMedia({ media: "screen" });
    await page.locator(".note textarea").fill("Ask on Tuesday.\n".repeat(12));
    await page.emulateMedia({ media: "print" });
  }
  want("the chosen one", await look(questions), { cards: 0, questions: 1, ...notes });
  want("the whole page", await look("button[data-print='page']"), {
    cards,
    questions: all,
    rules: 0,
    ...notes,
  });
  want("the browser's own print", await look(null), { cards, questions: all, rules: 0, ...notes });
  await page.context().close();
  return { where: `${engine} ${type.name} paper`, faults };
}

/** One sheet of a page type's pictures, drawn by the browser itself. */
async function sheet(browser, name, pictures) {
  const page = await browser.newPage({ viewport: { width: 1800, height: 900 } });
  const cells = pictures.map(
    ({ where, picture }) =>
      `<figure><img src="data:image/jpeg;base64,${picture.toString("base64")}"><figcaption>${where}</figcaption></figure>`,
  );
  await page.setContent(
    `<style>body{margin:10px;display:flex;flex-wrap:wrap;gap:12px;background:#888;font:13px sans-serif}
     figure{margin:0}img{display:block;height:400px;max-width:700px}</style>${cells.join("")}`,
  );
  await page.screenshot({ path: join(shots, `${name}.png`), fullPage: true });
  await page.close();
}

/** Runs the jobs, a few at a time, and keeps their order. */
async function pool(jobs) {
  const results = [];
  let next = 0;
  const work = async () => {
    while (next < jobs.length) {
      const mine = next;
      next += 1;
      results[mine] = await jobs[mine]();
    }
  };
  await Promise.all(Array.from({ length: AT_ONCE }, work));
  return results;
}

const server = await preview({
  root: WEB,
  logLevel: "error",
  preview: { port: 4198, host: "127.0.0.1" },
});
if (shots !== undefined) mkdirSync(shots, { recursive: true });
const types = pageTypes().filter(({ name }) => name.startsWith(only));
let failed = 0;
const slashless = await fetch(new URL("/help", server.resolvedUrls.local[0]));
if (!slashless.ok || !slashless.url.endsWith("/help/")) {
  console.error("screens FAILED: an address without its last slash does not reach the page");
  failed += 1;
}
let looks = 0;
try {
  const run = async (engine) => {
    const started = performance.now();
    const browser = await playwright[engine].launch();
    const url = (type) => new URL(type.path, server.resolvedUrls.local[0]).href;
    const trials = types.filter(({ name }) => name.startsWith("trial"));
    const results = await pool([
      ...[...trials, ...types.filter(({ own }) => own === "result")].map(
        (type) => () => paper(browser, engine, type, url(type)),
      ),
      ...types.flatMap((type) =>
        // Safari leaves links out of the Tab order unless its owner asks for them, and so does its engine here.
        engine === "webkit"
          ? []
          : [
              [1280, 800],
              [390, 844],
            ].map((size) => () => keyboard(browser, engine, type, size, url(type))),
      ),
      ...types.flatMap((type) =>
        SIZES.map((size, index) => () => screen(browser, engine, type, size, index, url(type))),
      ),
    ]);
    for (const { where, faults } of results) {
      looks += 1;
      if (faults.length === 0) continue;
      failed += 1;
      const some = [...new Set(faults)];
      console.error(`screens FAILED: ${where}`);
      for (const fault of some.slice(0, 6)) console.error(`  ${fault}`);
      if (some.length > 6) console.error(`  and ${some.length - 6} more`);
    }
    if (shots !== undefined)
      for (const { name } of types)
        await sheet(
          browser,
          `${engine}-${name}`,
          results.filter((r) => r.picture && r.where.startsWith(`${engine} ${name} `)),
        );
    console.log(
      `screens: ${engine} ${browser.version()}, ${results.length} looks, ${((performance.now() - started) / 1000).toFixed(0)} s`,
    );
    await browser.close();
  };
  await Promise.all(engines.map(run));
} finally {
  await server.close();
}
console.log(
  `screens: ${types.length} page types, ${SIZES.length} sizes; ${failed} of ${looks} looks found something`,
);
process.exit(failed > 0 ? 1 : 0);
