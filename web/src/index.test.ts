// @vitest-environment node
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";

const HTML = readFileSync(fileURLToPath(new URL("../index.html", import.meta.url)), "utf8");

describe("index.html", () => {
  it("asks search engines not to index the page", () => {
    expect(HTML).toMatch(/<meta\s+name="robots"\s+content="noindex"\s*\/?>/);
  });

  it("is titled with the project's name and has no favicon", () => {
    expect(HTML).toMatch(/<title>Nightingale Coxcomb<\/title>/);
    expect(HTML).not.toMatch(/rel="(?:shortcut )?icon"/);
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
