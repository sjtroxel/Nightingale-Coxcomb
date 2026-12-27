// Check 7 (Phase 6 Part A IMPLEMENTATION doc section 10): axe-core over every page, with every section open. In a file of its own
// because it takes the longest and Vitest runs files side by side.
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import axe from "axe-core";
import { describe, expect, it } from "vitest";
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
    fonts: [],
  },
});

describe("accessibility, over every page", () => {
  it("covers all 40", () => expect(pages).toHaveLength(40));

  it.each(pages)("has no axe violations: $path", async ({ html }) => {
    const doc = new DOMParser().parseFromString(html, "text/html");
    for (const section of doc.querySelectorAll("details")) section.open = true;
    document.replaceChild(document.importNode(doc.documentElement, true), document.documentElement);
    // jsdom has no layout, so the color contrast rule cannot run here; it is run in a real browser (doc section 11).
    const results = await axe.run(document, { rules: { "color-contrast": { enabled: false } } });
    expect(
      results.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(" ")).join("; ")}`),
    ).toEqual([]);
  });
});
