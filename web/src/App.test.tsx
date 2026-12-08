import { cleanup, render } from "@testing-library/react";
import axe from "axe-core";
import { afterEach, describe, expect, it, vi } from "vitest";
import { App } from "./App";
import { REPOSITORY } from "./build";
import type { Build } from "./build";
import { copy, entriesOf, entryOf } from "./copy";
import type { Copy } from "./copy";
import { PAGE_SCHEMA, page as realPage, readPage } from "./data";

afterEach(cleanup);

const PAGE = "skeleton";
// Made up: no test reads the real git state (the build constants are the config's, tested in build.test.ts).
const SHA = "0123456789abcdef0123456789abcdef01234567";
const CLEAN: Build = { commit: SHA, dirty: false };
const DIRTY: Build = { commit: SHA, dirty: true };

async function violations(container: HTMLElement) {
  // jsdom has no layout, so axe's color-contrast rule cannot run here. The page sets no colors of its own, so its
  // contrast is the browser's default text on its default background; the review checks it in the browser, at 200%
  // zoom and in both color schemes (IMPLEMENTATION doc section 12.6).
  const results = await axe.run(container, { rules: { "color-contrast": { enabled: false } } });
  return results.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(" ")).join("; ")}`);
}

function copyKeysShown(container: HTMLElement): string[] {
  return Array.from(container.querySelectorAll("[data-copy]")).map((el) => el.getAttribute("data-copy")!);
}

describe("the rendered page", () => {
  it("has no axe violations", async () => {
    const { container } = render(<App build={CLEAN} />);
    expect(await violations(container)).toEqual([]);
  });

  it("has no axe violations when the build was from an unclean tree", async () => {
    const { container } = render(<App build={DIRTY} />);
    expect(await violations(container)).toEqual([]);
  });

  it("has one h1, which is the project's name, and no skipped heading level", () => {
    const { container } = render(<App build={CLEAN} />);
    const levels = Array.from(container.querySelectorAll("h1, h2, h3, h4, h5, h6")).map((h) =>
      Number(h.tagName.slice(1)),
    );
    expect(levels.filter((level) => level === 1)).toHaveLength(1);
    expect(container.querySelector("h1")?.textContent).toBe("Nightingale Coxcomb");
    expect(levels[0]).toBe(1);
    levels.forEach((level, i) => {
      if (i > 0)
        expect(level, `heading ${i + 1} follows a ${levels[i - 1]}`).toBeLessThanOrEqual(levels[i - 1]! + 1);
    });
  });

  it("gives every link non-empty text and a destination", () => {
    for (const build of [CLEAN, DIRTY]) {
      const { container, unmount } = render(<App build={build} />);
      const links = Array.from(container.querySelectorAll("a"));
      expect(links.length).toBeGreaterThan(0);
      for (const link of links) {
        expect(link.textContent?.trim(), link.outerHTML).not.toBe("");
        expect(link.getAttribute("href"), link.outerHTML).toBeTruthy();
      }
      unmount();
    }
  });

  it("shows the count, the percent and the interval together, in one element", () => {
    const { container } = render(<App build={CLEAN} />);
    const figure = container.querySelector('[data-copy="figure"]');
    expect(figure).not.toBeNull();
    expect(figure!.textContent).toContain("886");
    expect(figure!.textContent).toContain("1,015");
    expect(figure!.textContent).toContain("87.3%");
    expect(figure!.textContent).toContain("83.4% to 90.7%");
    if (entryOf(copy, PAGE, "figure").slots.includes("level")) expect(figure!.textContent).toContain("95%");
    expect(figure!.textContent).not.toMatch(/[{}]/);
  });

  it("takes every number from the page's data, not from a sentence", () => {
    const made = readPage({
      schema: PAGE_SCHEMA,
      gpt4_all_judgments: {
        count: 1000,
        of: 4000,
        value: 0.25,
        interval: { low: 0.2, high: 0.3, level: 0.9 },
      },
      published_accuracy: 0.25,
    });
    const { container } = render(<App build={CLEAN} page={made} />);
    const text = container.querySelector('[data-copy="figure"]')!.textContent!;
    expect(text).toContain("1,000");
    expect(text).toContain("4,000");
    expect(text).toContain("25.0%");
    expect(text).toContain("20.0% to 30.0%");
    if (entryOf(copy, PAGE, "figure").slots.includes("level")) {
      expect(text).toContain("90%");
      expect(text).not.toContain("95%");
    }
    expect(text).not.toContain("886");
  });

  // "First mention" in the word check means what a reader sees first, so the page must follow the file.
  it("renders the entries in the file's order", () => {
    const keys = entriesOf(copy, PAGE).map((e) => e.key);
    const dirty = render(<App build={DIRTY} />);
    expect(copyKeysShown(dirty.container)).toEqual(keys);
    dirty.unmount();
    const clean = render(<App build={CLEAN} />);
    expect(copyKeysShown(clean.container)).toEqual(keys.filter((key) => key !== "built-from-dirty"));
  });

  it("shows each entry's text exactly as the file has it, apart from the figure's slots", () => {
    const { container } = render(<App build={DIRTY} />);
    for (const entry of entriesOf(copy, PAGE)) {
      if (entry.key === "figure") continue;
      const shown = container.querySelector(`[data-copy="${entry.key}"]`);
      expect(shown?.textContent, entry.key).toBe(entry.text);
    }
  });

  it("links to the commit it was built from, and to the repository", () => {
    const { container } = render(<App build={CLEAN} />);
    const commit = Array.from(container.querySelectorAll("a")).find((a) => a.textContent === SHA.slice(0, 7));
    expect(commit?.getAttribute("href")).toBe(
      `https://github.com/sjtroxel/Nightingale-Coxcomb/commit/${SHA}`,
    );
    const source = Array.from(container.querySelectorAll("a")).find(
      (a) => a.getAttribute("href") === REPOSITORY,
    );
    expect(source).toBeDefined();
  });

  it("says nothing about the tree when it was clean", () => {
    const { container } = render(<App build={CLEAN} />);
    expect(container.querySelector('[data-copy="built-from-dirty"]')).toBeNull();
  });

  it("says so when the tree was not clean, and still links the commit", () => {
    const { container } = render(<App build={DIRTY} />);
    const line = container.querySelector('[data-copy="built-from-dirty"]');
    expect(line).not.toBeNull();
    expect(line!.textContent).toBe(entriesOf(copy, PAGE).find((e) => e.key === "built-from-dirty")!.text);
    expect(container.querySelector(`a[href$="/commit/${SHA}"]`)).not.toBeNull();
  });

  it("sets no style: no style attribute, no style element, no script, no image", () => {
    for (const build of [CLEAN, DIRTY]) {
      const { container, unmount } = render(<App build={build} />);
      expect(container.querySelector("[style]")).toBeNull();
      expect(container.querySelector("style, script, img, link, iframe")).toBeNull();
      expect(document.querySelector("style")).toBeNull();
      unmount();
    }
  });

  it("refuses a copy that lacks an entry the page uses, naming it", () => {
    const withoutCaveat: Copy = { [PAGE]: entriesOf(copy, PAGE).filter((e) => e.key !== "caveat") };
    const quiet = vi.spyOn(console, "error").mockImplementation(() => undefined);
    try {
      expect(() => render(<App build={CLEAN} copy={withoutCaveat} page={realPage} />)).toThrow(
        'no entry "caveat"',
      );
    } finally {
      quiet.mockRestore();
    }
  });
});
