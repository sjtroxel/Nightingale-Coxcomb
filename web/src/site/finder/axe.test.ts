// axe-core over the pages of the trials the finder lists: 40 of the 622, to keep CI short (Phase 6.5 IMPLEMENTATION doc section
// 12 item 5). All of them were run at the phase's close, in Chromium, which takes a minute and sees contrast too (section 13.9).
// Here they take over nine: AXE_ALL=1 npx vitest run src/site/finder/axe.test.ts
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";
import { axeFaults } from "../axeFaults";
import { renderFinder } from "../render";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../../../..");
const pages = renderFinder({
  root: ROOT,
  build: { commit: "0".repeat(40), dirty: false },
  assets: {
    stylesheet: "/s.css",
    printStylesheet: "/print.css",
    script: "/m.js",
    pageScript: "/p.js",
    finderScript: "/f.js",
    situationScript: "/situation.js",
    searchScript: "/search.js",
    fonts: [],
  },
});
const longest = pages.reduce((a, b) => (b.html.length > a.html.length ? b : a));
// Every 16th in the order of their numbers, which says nothing of what they are, and the longest.
const drawn = pages.filter(
  (page, index) => process.env["AXE_ALL"] !== undefined || index % 16 === 8 || page === longest,
);

describe("accessibility, over the trials the finder lists", () => {
  it("covers 40 of them, some shown whole", () => {
    expect(drawn.length).toBeGreaterThanOrEqual(40);
    expect(drawn.some(({ html }) => !html.includes("on-page"))).toBe(true);
  });

  it.each(drawn)(
    "has no axe violations: $path",
    async ({ html }) => expect(await axeFaults(html)).toEqual([]),
    30_000,
  );
});
