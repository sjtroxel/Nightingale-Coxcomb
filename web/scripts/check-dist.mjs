// Checks the built files in dist/ (Phase 1.5 IMPLEMENTATION doc section 12.5). Run after `vite build`; prints what it
// measured and exits 1 if anything fails.
//
//   - dist/index.html carries a robots meta tag that says noindex;
//   - nothing the page *requests* comes from another host or from a data: URI: a script, a stylesheet, a font, an
//     image, a frame, a media file. (A link a reader clicks, an `a href`, is allowed to go anywhere.)
//   - no inline script, no <style> element, no style attribute;
//   - JavaScript is at most 100 KB gzipped, all files together;
//   - no `[his:` placeholder is left in any built file. This rule FAILS BY DESIGN until his words are written
//     (step 6): it is the second gate, beside the Vitest test "his words are written", that keeps the page from being
//     deployed with a placeholder in it.
import { existsSync, readFileSync, readdirSync } from "node:fs";
import { extname, join } from "node:path";
import { gzipSync } from "node:zlib";

// src/copy.ts's PLACEHOLDER_MARK, repeated because this script reads no TypeScript.
const PLACEHOLDER_MARK = "[his:";
const JS_BUDGET = 100 * 1024; // gzipped, all JavaScript together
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
  console.error("check-dist: there is no dist/ folder; run `vite build` first");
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

// HTML.
const htmlFiles = files.filter((f) => extname(f) === ".html");
if (!htmlFiles.some((f) => rel(f) === "index.html")) fail("dist/ has no index.html");
for (const file of htmlFiles) {
  const name = rel(file);
  const html = readFileSync(file, "utf8");
  const robots = (html.match(/<meta\b[^>]*>/gi) ?? []).filter((tag) =>
    /\bname\s*=\s*["']?robots\b/i.test(tag),
  );
  if (name === "index.html" && !robots.some((tag) => /\bcontent\s*=\s*["'][^"']*\bnoindex\b/i.test(tag)))
    fail(`${name} has no robots meta tag that says noindex`);
  for (const tag of html.match(/<script\b[^>]*>/gi) ?? []) {
    if (attribute(tag, "src") === undefined) fail(`inline <script> in ${name}: ${tag}`);
  }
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
}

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

if (failures.length > 0) {
  for (const message of failures) console.error(`check-dist FAILED: ${message}`);
  process.exit(1);
}
console.log("check-dist: ok");
