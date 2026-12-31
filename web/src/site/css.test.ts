// @vitest-environment node
// What the stylesheets promise (Phase 6 Part A IMPLEMENTATION doc sections 4.1 and 5).
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";
import { THEME_COLOR } from "./parts/colors";

const read = (name: string) =>
  readFileSync(fileURLToPath(new URL(name, import.meta.url)), "utf8").replace(/\/\*[\s\S]*?\*\//g, "");
const site = read("./site.css");
const drawings = read("./drawings.css");
const print = read("./print.css");

/** The declarations of the one block this selector opens, trimmed, in order. */
function block(css: string, selector: string): string[] {
  const start = css.indexOf(`${selector} {`);
  expect(start, selector).toBeGreaterThanOrEqual(0);
  expect(css.indexOf(`${selector} {`, start + 1), `${selector} is stated twice`).toBe(-1);
  const body = css.slice(css.indexOf("{", start) + 1, css.indexOf("}", start));
  return body
    .split(";")
    .map((line) => line.trim())
    .filter((line) => line !== "");
}

const DEVICE = ':root:not([data-mode="morning"])';
const CHOSEN = ':root[data-mode="night"]';

describe.each([
  ["site.css", site],
  ["drawings.css", drawings],
])("morning and night in %s", (_name, css) => {
  it("state the night the same under the device's setting and under the reader's choice", () => {
    expect(block(css, DEVICE).length).toBeGreaterThan(3);
    expect(block(css, CHOSEN)).toEqual(block(css, DEVICE));
    expect(css).toMatch(/@media \(prefers-color-scheme: dark\) \{\s*:root:not\(\[data-mode="morning"\]\)/);
  });

  it("set every morning value again at night, and use no light-dark()", () => {
    const names = (lines: string[]) => lines.map((line) => line.split(":")[0]).sort();
    expect(names(block(css, CHOSEN))).toEqual(names(block(css, ":root")));
    expect(css).not.toMatch(/light-dark\(|\.night\b/);
  });
});

describe("print.css", () => {
  it("prints in the morning's colors, whichever mode the page is in, on white", () => {
    const paper = block(print, ":root:root:root");
    const morning = [...block(site, ":root"), ...block(drawings, ":root")].filter(
      (line) => !line.includes("url("),
    );
    const white = (line: string) => line.replace(/^(--ground|--paper): .*/, "$1: #fff");
    expect([...paper].sort()).toEqual(morning.map(white).sort());
  });

  it("hides no part of a page that a reader would miss, and opens the closed section", () => {
    const hidden = [...print.matchAll(/([^{}]+)\{\s*display: none/g)].map((match) => match[1]!.trim());
    const always = hidden.flatMap((list) => list.split(",\n")).filter((one) => !one.includes("data-print"));
    expect(always.sort()).toEqual(
      [
        "#finder",
        ".band button",
        ".copyright",
        ".jump",
        ".trouble button",
        ".note label",
        ".note textarea",
        ".not-applying > summary::before",
        ".on-page",
        ".picture",
        ".places > summary::before",
        ".q-choose",
        ".q-print",
        ".sit-buttons",
        ".sit-danger",
        ".sit:not(.sit-done)",
        ".site .end",
        ".skip",
        ".where:not([open])",
        ".words:not([open])",
      ].sort(),
    );
    expect(block(print, ".not-applying::details-content")).toContain("content-visibility: visible");
  });
});

describe("site.css", () => {
  it("brings in the drawings' colors, without which they are black", () => {
    expect(site).toMatch(/^\s*@import "\.\/drawings\.css";/);
  });

  it("gives the browser's bar the ground of each mode", () => {
    expect(block(site, ":root")).toContain(`--ground: ${THEME_COLOR.morning}`);
    expect(block(site, CHOSEN)).toContain(`--ground: ${THEME_COLOR.night}`);
  });

  it("sets color-scheme for both", () => {
    expect(block(site, ":root")).toContain("color-scheme: light");
    expect(block(site, CHOSEN)).toContain("color-scheme: dark");
  });

  it("swaps every font, and ends every font list in the reader's own serif or sans", () => {
    const faces = site.match(/@font-face \{[^}]*\}/g)!;
    expect(faces).toHaveLength(3);
    for (const face of faces) expect(face).toContain("font-display: swap");
    const rules = site.replace(/@font-face \{[^}]*\}/g, "").replace(/\s+/g, " ");
    const lists = [...rules.matchAll(/ (?:font|font-family): ([^;}]*)/g)]
      .map((match) => match[1]!.trim())
      .filter((value) => /Garamond|Atkinson/.test(value));
    expect(lists.length).toBeGreaterThan(2);
    for (const value of lists) expect(value).toMatch(/(?:sans-serif|serif)$/);
  });

  it("keeps the words at 16 px or more, and paragraphs at 18", () => {
    const flat = site.replace(/\s+/g, " ");
    expect(flat).toMatch(/body \{[^}]*font: 400 18px\//);
    const sizes = [...flat.matchAll(/ font(?:-size)?: [^;}]*?\b(\d+)px/g)].map((match) => Number(match[1]));
    expect(sizes.length).toBeGreaterThan(3);
    expect(Math.min(...sizes)).toBeGreaterThanOrEqual(16);
  });

  it("does not let a class bring back a hidden button", () => {
    expect(block(site, "\n[hidden]")).toEqual(["display: none !important"]);
    // The one exception keeps the search's place until its script is there, and is still not seen or reached.
    const others = [...site.matchAll(/([^{}]*\[hidden\][^{}]*)\{([^}]*)\}/g)].filter(
      ([, one]) => one!.trim() !== "[hidden]",
    );
    expect(
      others
        .filter(([, , body]) => /display/.test(body!) && !/display: none/.test(body!))
        .map(([, one]) => one!.trim()),
    ).toEqual(["#finder[hidden]"]);
    expect(block(site, "#finder[hidden]")).toContain("visibility: hidden");
  });
});
