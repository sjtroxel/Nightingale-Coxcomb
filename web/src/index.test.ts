// @vitest-environment node
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";

const HTML = readFileSync(fileURLToPath(new URL("../index.html", import.meta.url)), "utf8");

describe("index.html", () => {
  it("asks search engines not to index the page", () => {
    expect(HTML).toMatch(/<meta\s+name="robots"\s+content="noindex"\s*\/?>/);
  });

  it("is titled with the project's name", () => {
    expect(HTML).toMatch(/<title>Nightingale Coxcomb<\/title>/);
  });

  // The lit window (Phase 6 Part A IMPLEMENTATION doc section 14.1). No manifest: the policy's default-src 'none' would
  // refuse it.
  it("has the lit window as its icon, in files of this site that exist", () => {
    const icons = [...HTML.matchAll(/<link rel="(?:apple-touch-)?icon" href="([^"]+)"/g)].map((m) => m[1]!);
    expect(icons).toEqual(["/favicon.ico", "/favicon.svg", "/apple-touch-icon.png"]);
    const read = (path: string) => readFileSync(fileURLToPath(new URL(`../public${path}`, import.meta.url)));
    expect(read("/favicon.ico").readUInt16LE(2)).toBe(1); // an icon file
    expect(
      [...Array(read("/favicon.ico").readUInt16LE(4)).keys()].map((i) => read("/favicon.ico")[6 + 16 * i]),
    ).toEqual([16, 32, 48]);
    expect(read("/apple-touch-icon.png").readUInt32BE(16)).toBe(180); // its width
    expect(read("/favicon.svg").toString()).not.toMatch(/style|script|href/);
  });

  it("names its language, and holds one script, which is a file, and nothing inline", () => {
    expect(HTML).toMatch(/<html lang="en">/);
    const scripts = HTML.match(/<script\b[^>]*>/g) ?? [];
    expect(scripts).toHaveLength(1);
    expect(scripts[0]).toMatch(/\bsrc="\/src\/main\.tsx"/);
    expect(HTML).not.toMatch(/<style\b/i);
    expect(HTML).not.toMatch(/\sstyle\s*=/i);
  });
});
