// Check 7 (Phase 6 Part A IMPLEMENTATION doc section 10): axe-core over every page, with every section open. In a file of its own
// because it takes the longest and Vitest runs files side by side.
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";
import { axeFaults } from "./axeFaults";
import { renderSite } from "./render";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../../..");
const pages = renderSite({
  root: ROOT,
  build: { commit: "0".repeat(40), dirty: false },
  assets: {
    stylesheet: "/s.css",
    printStylesheet: "/assets/print.css",
    script: "/m.js",
    pageScript: "/p.js",
    finderScript: "/f.js",
    situationScript: "/situation.js",
    searchScript: "/search.js",
    fonts: [],
  },
});

describe("accessibility, over every page", () => {
  it("covers all 44", () => expect(pages).toHaveLength(44));

  it.each(pages)("has no axe violations: $path", async ({ html }) => {
    expect(await axeFaults(html)).toEqual([]);
  });
});
