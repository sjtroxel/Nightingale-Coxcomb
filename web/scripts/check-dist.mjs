// Checks the built files in dist/ (Phase 1.5 IMPLEMENTATION doc section 12.5; Phase 6 Part A doc section 10). Run after
// `npm run build`; prints what it measured and exits 1 if anything fails. Every rule reads the finished HTML, so a page
// with JavaScript off is what is checked.
//
//   - every HTML file carries a robots meta tag that says noindex;
//   - nothing a page *requests* comes from another host or from a data: URI: a script, a stylesheet, a font, an image,
//     a frame, a media file. (A link a reader clicks, an `a href`, is allowed to go anywhere.)
//   - no inline script, no <style> element, no style attribute; one <script> per page, the morning and night switch, on a
//     trial page a second, on the page of a trial the finder lists its own and the one of the box to write in, and on the home page the search, all deferred; all classic scripts whose
//     built files hold no import or export;
//   - weight, gzipped: a page's HTML with its stylesheet at most 45 KB, the fonts it can load at most 120 KB, all
//     scripts at most 25 KB (the doc allows 90 and 40; Phase 6.5's doc section 12 set 25, for the finder);
//   - no email address or phone number in any page (scripts/privacy.mjs);
//   - no `[his:` placeholder is left in any built file. This rule FAILS BY DESIGN until his words are written: it is
//     the second gate, beside the Vitest test "his words are written";
//   - each page names a link-preview image of its own that dist/ holds, 1200 by 630 and at most 300 KB (the trials the
//     finder lists share one: over 600 would weigh more than all the rest of the site);
//   - the Vite manifest does not ship.
// It also prints how many entries of copy.json are still Claude's drafts; `make deploy-check` refuses while any are.
import { existsSync, readFileSync, readdirSync } from "node:fs";
import { extname, join } from "node:path";
import { gzipSync } from "node:zlib";
import { findPrivate } from "./privacy.mjs";

// src/copy.ts's PLACEHOLDER_MARK, repeated because this script reads no TypeScript.
const PLACEHOLDER_MARK = "[his:";
const PAGE_BUDGET = 45 * 1024; // gzipped: one page's HTML and its stylesheet
const FONT_BUDGET = 120 * 1024; // gzipped: the fonts a page can load
const IMAGE_BUDGET = 300 * 1024; // one preview image, which only a site that shows a link fetches
const JS_BUDGET = 25 * 1024; // gzipped, all JavaScript together
// The scripts a reader is sent: the switch (src/site/mode.ts), a trial page's own (src/site/page.ts), and the one that asks
// whether a trial's rules have changed (src/site/finder/trial.ts), and the home page's, the search (src/site/finder/search.ts).
const SWITCH_SRC = /^\/assets\/mode-[\w-]+\.js$/;
const PAGE_SRC = /^\/assets\/page-[\w-]+\.js$/;
const FINDER_SRC = /^\/assets\/trial-[\w-]+\.js$/;
// The box where a reader writes about their own situation (src/site/finder/situation.ts).
const SITUATION_SRC = /^\/assets\/situation-[\w-]+\.js$/;
const SEARCH_SRC = /^\/assets\/search-[\w-]+\.js$/;
const FINDER_PAGE = /^trials\/NCT\d{8}\/index\.html$/;
const TRIAL_PAGE = /^stories\/[a-z]+\/NCT\d{8}\/index\.html$/;
const TEXT_EXTENSIONS = new Set([
  ".html",
  ".js",
  ".css",
  ".json",
  ".map",
  ".svg",
  ".txt",
  ".xml",
  ".webmanifest",
]);

const DIST = new URL("../dist/", import.meta.url).pathname;
const failures = [];
const fail = (message) => failures.push(message);

/** Every file under a folder, as absolute paths. */
function walk(folder) {
  return readdirSync(folder, { withFileTypes: true }).flatMap((entry) =>
    entry.isDirectory() ? walk(join(folder, entry.name)) : [join(folder, entry.name)],
  );
}

if (!existsSync(DIST)) {
  console.error("check-dist: there is no dist/ folder; run `npm run build` first");
  process.exit(1);
}

const files = walk(DIST);
const rel = (path) => path.slice(DIST.length);

// A value names another host or a non-file scheme (data:, javascript:, https:, a protocol-relative //host).
const isHost = (value) => /^(?:[a-z][a-z0-9+.-]*:)?\/\//i.test(value) || /^[a-z][a-z0-9+.-]*:/i.test(value);

/** The value of one attribute of one tag, or undefined. */
function attribute(tag, name) {
  const match = new RegExp(`\\s${name}\\s*=\\s*(?:"([^"]*)"|'([^']*)'|([^\\s>]+))`, "i").exec(tag);
  return match === null ? undefined : (match[1] ?? match[2] ?? match[3]);
}

// The tags that make the browser request something, and the attributes that name what.
const REQUESTING_TAGS = {
  script: ["src"],
  link: ["href"],
  img: ["src", "srcset"],
  source: ["src", "srcset"],
  video: ["src", "poster"],
  audio: ["src"],
  track: ["src"],
  iframe: ["src"],
  frame: ["src"],
  embed: ["src"],
  object: ["data"],
  input: ["src"],
};

/** The dist/ file an absolute address names. */
const fileAt = (address) => join(DIST, address.slice(1));
const gzips = new Map();
const gzipOf = (path) => {
  if (!gzips.has(path)) gzips.set(path, gzipSync(readFileSync(path)).length);
  return gzips.get(path);
};

// HTML.
const htmlFiles = files.filter((f) => extname(f) === ".html");
for (const required of ["index.html", "404.html"]) {
  if (!htmlFiles.some((f) => rel(f) === required)) fail(`dist/ has no ${required}`);
}
const weights = [];
const images = new Set();
for (const file of htmlFiles) {
  const name = rel(file);
  const html = readFileSync(file, "utf8");
  const robots = (html.match(/<meta\b[^>]*>/gi) ?? []).filter((tag) =>
    /\bname\s*=\s*["']?robots\b/i.test(tag),
  );
  if (!robots.some((tag) => /\bcontent\s*=\s*["'][^"']*\bnoindex\b/i.test(tag)))
    fail(`${name} has no robots meta tag that says noindex`);

  const scriptTags = html.match(/<script\b[^>]*>/gi) ?? [];
  const finds = FINDER_PAGE.test(name);
  // A trial shown whole has no list to follow and nothing to choose.
  const follows = TRIAL_PAGE.test(name) || (finds && html.includes('class="on-page"'));
  const allowed = [
    SWITCH_SRC,
    ...(follows ? [PAGE_SRC] : []),
    ...(finds ? [FINDER_SRC] : []),
    ...(finds && follows ? [SITUATION_SRC] : []),
    ...(name === "index.html" ? [SEARCH_SRC] : []),
  ];
  if (scriptTags.length !== allowed.length)
    fail(`${name} has ${scriptTags.length} <script> tags, not ${allowed.length}`);
  scriptTags.forEach((tag, index) => {
    const src = attribute(tag, "src");
    if (src === undefined) fail(`inline <script> in ${name}: ${tag}`);
    else if (!allowed[index]?.test(src)) fail(`${name}: a script it should not have: ${tag}`);
    if (/\s(?:type|async|nomodule)\b/i.test(tag)) fail(`${name}: not a classic script: ${tag}`);
    // The switch runs before the page is drawn; the page's own waits until it has been read.
    if (/\sdefer\b/i.test(tag) !== index > 0) fail(`${name}: deferred when it should not be, or not: ${tag}`);
  });
  if (/<script\b[^>]*>\s*[^<\s][^<]*<\/script>/i.test(html)) fail(`script with a body in ${name}`);
  if (/<style\b/i.test(html)) fail(`<style> element in ${name}`);
  if (/\sstyle\s*=/i.test(html)) fail(`style attribute in ${name}`);
  for (const [tagName, attributes] of Object.entries(REQUESTING_TAGS)) {
    for (const tag of html.match(new RegExp(`<${tagName}\\b[^>]*>`, "gi")) ?? []) {
      for (const attributeName of attributes) {
        const value = attribute(tag, attributeName);
        if (value !== undefined && isHost(value))
          fail(`${name}: <${tagName}> ${attributeName}="${value}" asks for another host or a data: URI`);
      }
    }
  }

  // Weight: this page with its stylesheets, and the fonts those stylesheets can load.
  const stylesheets = (html.match(/<link\b[^>]*>/gi) ?? [])
    .filter((tag) => attribute(tag, "rel") === "stylesheet")
    .map((tag) => fileAt(attribute(tag, "href") ?? "/"));
  if (stylesheets.length === 0) fail(`${name} links no stylesheet`);
  const present = stylesheets.filter((path) => existsSync(path));
  if (present.length < stylesheets.length) fail(`${name} links a stylesheet that dist/ does not hold`);
  const bytes = gzipOf(file) + present.reduce((sum, path) => sum + gzipOf(path), 0);
  const fontFiles = new Set(
    present.flatMap((path) =>
      [...readFileSync(path, "utf8").matchAll(/url\(\s*["']?([^"')]+\.woff2)["']?\s*\)/gi)].map((m) => m[1]),
    ),
  );
  const fonts = [...fontFiles].reduce((sum, address) => sum + gzipOf(fileAt(address)), 0);
  if (bytes > PAGE_BUDGET) fail(`${name} with its stylesheet is ${bytes} bytes gzipped, over ${PAGE_BUDGET}`);
  if (fonts > FONT_BUDGET) fail(`${name} can load ${fonts} bytes of fonts gzipped, over ${FONT_BUDGET}`);
  weights.push({ name, bytes, fonts });

  // The picture a shared link shows. Its address is whole, so the check of what a page names does not see it.
  const image = (html.match(/<meta\b[^>]*>/gi) ?? []).find(
    (tag) => attribute(tag, "property") === "og:image",
  );
  const at = new URL(attribute(image ?? "", "content") ?? "none:").pathname;
  if (finds !== (at === "/previews/trial.png")) fail(`${name} has the wrong kind of preview image`);
  if (!/^\/previews\/[\w-]+\.png$/.test(at) || !existsSync(fileAt(at)))
    fail(`${name} names no preview image that dist/ holds`);
  else if (!finds || !images.has(at)) {
    const png = readFileSync(fileAt(at));
    if (images.has(at)) fail(`${name} has another page's preview image`);
    images.add(at);
    if (png.readUInt32BE(16) !== 1200 || png.readUInt32BE(20) !== 630) fail(`${at} is not 1200 by 630`);
    if (png.length > IMAGE_BUDGET) fail(`${at} is ${png.length} bytes, over ${IMAGE_BUDGET}`);
  }

  // Privacy. The message names the page and the kind, never what was found.
  for (const { kind } of findPrivate(html))
    fail(`${name} holds an ${kind === "email address" ? kind : `unlisted ${kind}`}`);
}
if (files.some((f) => rel(f).startsWith(".vite/")))
  fail("dist/.vite/ is the build's manifest; it must not ship");

// CSS: no @import, and every url() is a file of the build.
for (const file of files.filter((f) => extname(f) === ".css")) {
  const text = readFileSync(file, "utf8");
  if (/@import\b/i.test(text)) fail(`${rel(file)} has an @import`);
  for (const match of text.matchAll(/url\(\s*["']?([^"')]+)["']?\s*\)/gi)) {
    if (isHost(match[1])) fail(`${rel(file)} has url(${match[1]}), which is another host or a data: URI`);
  }
}

// JavaScript, gzipped, all of it together.
const scripts = files.filter((f) => extname(f) === ".js");
const gzipped = scripts.map((f) => ({ name: rel(f), bytes: gzipSync(readFileSync(f)).length }));
const jsGzip = gzipped.reduce((sum, f) => sum + f.bytes, 0);
if (scripts.length === 0) fail("dist/ holds no JavaScript");
for (const file of scripts) {
  const code = readFileSync(file, "utf8");
  if (/\b(?:import|export)\b/.test(code))
    fail(`${rel(file)} holds an import or an export, so it is not a classic script`);
  // Two on one page would otherwise share their outermost names (vite.config.ts).
  if (!code.startsWith("(()=>{") || !code.endsWith("\n})();\n"))
    fail(`${rel(file)} is not in a function of its own`);
}
if (jsGzip > JS_BUDGET) fail(`JavaScript is ${jsGzip} bytes gzipped, over the ${JS_BUDGET} budget`);

// His words: none of the placeholder marker may reach a built file.
for (const file of files.filter((f) => TEXT_EXTENSIONS.has(extname(f)))) {
  if (readFileSync(file, "utf8").includes(PLACEHOLDER_MARK))
    fail(`${rel(file)} still holds a "${PLACEHOLDER_MARK}" placeholder: his words are not written yet`);
}

console.log(
  `check-dist: ${files.length} files in dist/ (${htmlFiles.length} HTML, ${scripts.length} JavaScript)`,
);
for (const f of gzipped) console.log(`check-dist: ${f.name}: ${f.bytes} bytes gzipped`);
console.log(
  `check-dist: JavaScript ${jsGzip} bytes gzipped in all (${(jsGzip / 1024).toFixed(1)} KB), budget ${JS_BUDGET} (${JS_BUDGET / 1024} KB)`,
);

const heaviest = weights.sort((a, b) => b.bytes - a.bytes)[0];
if (heaviest !== undefined) {
  console.log(
    `check-dist: heaviest page ${heaviest.name}: ${heaviest.bytes} bytes gzipped with its stylesheet (${(heaviest.bytes / 1024).toFixed(1)} KB), budget ${PAGE_BUDGET / 1024} KB`,
  );
  console.log(
    `check-dist: fonts a page can load ${heaviest.fonts} bytes gzipped (${(heaviest.fonts / 1024).toFixed(1)} KB), budget ${FONT_BUDGET / 1024} KB`,
  );
}
const drafts = Object.values(
  JSON.parse(readFileSync(new URL("../src/copy.json", import.meta.url), "utf8")).pages,
)
  .flatMap((page) => page.entries)
  .filter((entry) => entry.draft === true).length;
console.log(
  `check-dist: ${drafts} entries of copy.json are still drafts (make deploy-check refuses while any are)`,
);

if (failures.length > 0) {
  for (const message of failures) console.error(`check-dist FAILED: ${message}`);
  process.exit(1);
}
console.log("check-dist: ok");
