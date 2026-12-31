// The link-preview images (Phase 6 Part A IMPLEMENTATION doc section 9): their words are read back out of the drawings.
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";
import { assertFaces, fontFiles, makeMeasure, rasterize } from "../../scripts/preview-render.mjs";
import { FACES, PREVIEW_WIDTH, previewSvg } from "./preview";
import { LABELS } from "./read/records";
import { renderSite } from "./render";
import { noticeParts, sayFrom, typeset } from "./words";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../../..");
const measure = makeMeasure(FACES);
const say = sayFrom();
const drawn = renderSite({
  root: ROOT,
  build: { commit: "0".repeat(40), dirty: false },
  assets: {
    stylesheet: "/s.css",
    printStylesheet: "/p.css",
    script: "/m.js",
    pageScript: "/p.js",
    finderScript: "/f.js",
    situationScript: "/situation.js",
    searchScript: "/search.js",
    fonts: [],
  },
}).map(({ path, preview }) => {
  const svg = previewSvg(preview, measure);
  const doc = new DOMParser().parseFromString(svg, "image/svg+xml");
  const texts = [...doc.querySelectorAll("text")];
  return { path, preview, svg, doc, texts, words: texts.map((text) => text.textContent).join(" ") };
});

describe("the preview images", () => {
  it.each(drawn)(
    "$path holds the short notice, the title whole, and nothing not on its list",
    ({ preview, words, doc }) => {
      expect(doc.querySelector("parsererror")).toBeNull();
      const { site, kicker, title, line, notice } = preview;
      const flat = (text: string) => text.replace(/\s+/g, " ").trim();
      const parts = [site, `${notice.lead} ${notice.advice}`, kicker, title, line].filter(
        (part) => part !== null,
      );
      expect(words).toBe(parts.map(flat).join(" "));
      expect(`${notice.lead} ${notice.advice}`).toBe(noticeParts(say).short);
    },
  );

  it("say a story is made up, on each story's and each trial's", () => {
    const beside = drawn.filter(({ path }) => path.startsWith("/stories/"));
    expect(beside).toHaveLength(36);
    for (const { words } of beside) expect(words).toMatch(/made-up story/);
  });

  it("never show a label", () => {
    for (const { words } of drawn) for (const label of LABELS) expect(words).not.toContain(typeset(label));
  });

  it("keep every line inside the picture, and none on top of another", () => {
    for (const { path, preview, texts } of drawn) {
      const beside = preview.drawings.length === 1;
      const lines = new Map<number, number>();
      for (const text of texts) {
        const size = Number(text.getAttribute("font-size"));
        const y = Number(text.getAttribute("y"));
        const face = (Object.keys(FACES) as (keyof typeof FACES)[]).find(
          (key) =>
            FACES[key].family === text.getAttribute("font-family") &&
            FACES[key].weight === Number(text.getAttribute("font-weight")),
        )!;
        const end = Number(text.getAttribute("x")) + (measure(text.textContent!, face) * size) / 100;
        const notice = size === 25;
        expect(end, path).toBeLessThan(beside && !notice ? 836 : PREVIEW_WIDTH - 40);
        expect(size, path).toBeGreaterThanOrEqual(25);
        lines.set(y, size);
      }
      const sorted = [...lines].sort(([a], [b]) => a - b);
      sorted.slice(1).forEach(([y, size], index) => {
        expect(y - sorted[index]![0], `${path} at ${y}`).toBeGreaterThan(size * 0.9);
      });
    }
  });

  it("leave no color for the drawing program to work out", () => {
    for (const { svg } of drawn) expect(svg).not.toMatch(/var\(|color-mix/);
  });

  it("are 1200 by 630, in the committed fonts, and a missing font is refused", () => {
    expect(() => assertFaces(Object.values(FACES))).not.toThrow();
    expect(() => assertFaces([{ family: "EB Garamon", weight: 500 }])).toThrow("no font for");
    expect(fontFiles()).toHaveLength(3);
    const png = Buffer.from(rasterize(drawn[0]!.svg));
    expect([png.readUInt32BE(16), png.readUInt32BE(20)]).toEqual([1200, 630]);
  });

  it("refuse a title that cannot be shown whole", () => {
    const preview = { ...drawn[0]!.preview, title: "word ".repeat(300) };
    expect(() => previewSvg(preview, measure)).toThrow("does not fit");
  });
});
