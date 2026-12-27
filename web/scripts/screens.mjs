// Every page type on every screen, in real browsers (Phase 6 Part A IMPLEMENTATION doc section 11). Run after `npm run build`:
//
//   node scripts/screens.mjs [chromium] [firefox] [webkit] [--shots=FOLDER]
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
//   - the page as printed shows what it should not, or leaves out a rule or a chosen question.
//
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
const named = args.filter((arg) => !arg.startsWith("--"));
if (named.some((name) => !ENGINES.includes(name))) {
  console.error(`screens: choose from ${ENGINES.join(", ")}`);
  process.exit(2);
}
const engines = named.length === 0 ? ["chromium"] : named;
// Pages open at once in each engine; the engines run side by side.
const AT_ONCE = engines.length === 1 ? 6 : 4;

/** One of each page type; of the trials, the heaviest and the lightest file. */
function pageTypes() {
  const stories = join(WEB, "dist/stories");
  const trials = readdirSync(stories)
    .flatMap((slug) => readdirSync(join(stories, slug)).map((name) => `/stories/${slug}/${name}/`))
    .filter((path) => existsSync(join(WEB, "dist", path, "index.html")))
    .map((path) => ({ path, bytes: readFileSync(join(WEB, "dist", path, "index.html")).length }))
    .sort((a, b) => a.bytes - b.bytes);
  return [
    { name: "home", path: "/" },
    { name: "story", path: "/stories/nora/" },
    { name: "trial-long", path: trials.at(-1).path },
    { name: "trial-short", path: trials[0].path },
    { name: "help", path: "/help/" },
    { name: "about", path: "/about/" },
    { name: "not-found", path: "/404.html" },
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
  for (const el of document.querySelectorAll("a, button, summary, label")) {
    if (!shown(el) || el.classList.contains("skip") || inSentence(el)) continue;
    const { width, height } = el.getBoundingClientRect();
    if (height < 43.5 || width < 43.5)
      faults.push(`${Math.round(width)}x${Math.round(height)} to tap: ${label(el)}`);
  }

  // Text on text. Bars that stay in place are meant to lie over what scrolls beneath them, and the header over its picture.
  const pieces = [];
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let node = walker.nextNode(); node !== null; node = walker.nextNode()) {
    const parent = node.parentElement;
    if (node.data.trim() === "" || !shown(parent) || parent.closest(".skip, .on-page, .q-print, svg"))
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
  const at = [...document.querySelectorAll("a, button, summary, input, main")].indexOf(el);
  if (style.outlineStyle === "none" || Number.parseFloat(style.outlineWidth) < 1)
    return { at, fault: `no ring: ${name}` };
  const x = Math.min(Math.max(box.left + Math.min(box.width / 2, 20), 0), innerWidth - 1);
  const seen = [0.25, 0.5, 0.75].some((share) => {
    const top = document.elementFromPoint(x, box.top + box.height * share);
    return top !== null && (el.contains(top) || top.contains(el) || top.closest("label")?.contains(el));
  });
  return seen ? { at } : { at, fault: `focused and out of sight: ${name}` };
}

async function open(browser, size, night, url, faults) {
  const context = await browser.newContext({
    viewport: { width: size[0], height: size[1] },
    colorScheme: night ? "dark" : "light",
    reducedMotion: "reduce",
  });
  const page = await context.newPage();
  // The page that is not there is a 404, and a browser says so.
  page.on("console", (message) => {
    if (message.type() === "error" && !/404/.test(message.text()))
      faults.push(`console: ${message.text().slice(0, 160)}`);
  });
  page.on("pageerror", (error) => faults.push(`error: ${String(error).slice(0, 160)}`));
  await page.goto(url);
  await page.evaluate(() => document.fonts.ready.then(() => undefined));
  return page;
}

const openAll = () => {
  for (const details of document.querySelectorAll("details"))
    if (!details.closest(".on-page")) details.open = true;
};

async function screen(browser, engine, type, size, index, url) {
  const faults = [];
  const night = index % 2 === 1;
  const page = await open(browser, size, night, url, faults);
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
  const page = await open(browser, size, false, url, faults);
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
  }
  await page.context().close();
  return { where: `${engine} ${type.name} ${size.join("x")} keyboard`, faults };
}

/** A trial's page as the browser prints it: from each button, and from the browser's own command. */
async function paper(browser, engine, type, url) {
  const faults = [];
  const page = await open(browser, [720, 960], true, url, faults);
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
        screenOnly: seen(".picture, .switch, .on-page, .q-print, .q-choose"),
        colors: `${body.backgroundColor} ${body.color}`,
      };
    }, press);
  const cards = await page.evaluate(() => document.querySelectorAll(".card").length);
  const all = await page.evaluate(() => document.querySelectorAll(".questions li").length);
  await page.emulateMedia({ media: "print" });
  const want = (name, got, wanted) => {
    for (const [key, value] of Object.entries({
      notice: 1,
      written: 1,
      screenOnly: 0,
      colors: "rgb(255, 255, 255) rgb(34, 40, 58)",
      ...wanted,
    }))
      if (got[key] !== value) faults.push(`${name}: ${key} is ${got[key]}, not ${value}`);
  };
  const questions = "button[data-print='questions']";
  want("the questions", await look(questions), { cards: 0, questions: all });
  await page.evaluate(() => document.querySelector(".questions input").click());
  want("the chosen one", await look(questions), { cards: 0, questions: 1 });
  want("the whole page", await look("button[data-print='page']"), { cards, questions: all, rules: 0 });
  want("the browser's own print", await look(null), { cards, questions: all, rules: 0 });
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
const types = pageTypes();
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
      ...trials.map((type) => () => paper(browser, engine, type, url(type))),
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
