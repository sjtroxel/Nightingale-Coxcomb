// The switch (Phase 6 Part A IMPLEMENTATION doc section 4.1 item 6), run as the built script is: with no import, over a
// page the site renders, with the device's setting and the storage made up.
import { readFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { transformWithOxc } from "vite";
import { describe, expect, it } from "vitest";
import { renderSite } from "./render";
import { HELP } from "./routes";

const HERE = dirname(fileURLToPath(import.meta.url));
const code = (await transformWithOxc(readFileSync(join(HERE, "mode.ts"), "utf8"), "mode.ts")).code;
const html = renderSite({
  root: resolve(HERE, "../../.."),
  build: { commit: "0".repeat(40), dirty: false },
  assets: {
    stylesheet: "/assets/s.css",
    printStylesheet: "/assets/print.css",
    pageScript: "/assets/page-abc.js",
    finderScript: "/f.js",
    situationScript: "/situation.js",
    searchScript: "/search.js",
    script: "/assets/m.js",
    fonts: [],
  },
}).find((page) => page.path === HELP)!.html;

type Listener = (event?: unknown) => void;

interface Options {
  night?: boolean;
  stored?: string;
  blocked?: boolean;
  /** As in the browser, where the script runs in the head before the body has been read. */
  loading?: boolean;
}

function open({ night = false, stored, blocked = false, loading = false }: Options = {}) {
  const doc = new DOMParser().parseFromString(html, "text/html");
  // While the head runs, the body is not there yet.
  const body = doc.body;
  if (loading) body.remove();
  let state = loading ? "loading" : "complete";
  Object.defineProperty(doc, "readyState", { get: () => state });
  const kept = new Map<string, string>(stored === undefined ? [] : [["mode", stored]]);
  const listeners: Record<string, Listener> = {};
  const media = {
    matches: night,
    addEventListener: (type: string, fn: Listener) => (listeners[`media-${type}`] = fn),
  };
  const storage = {
    getItem: (key: string) => kept.get(key) ?? null,
    setItem: (key: string, value: string) => void kept.set(key, value),
    removeItem: (key: string) => void kept.delete(key),
  };
  const win = {
    matchMedia: (query: string) => {
      expect(query).toBe("(prefers-color-scheme: dark)");
      return media;
    },
    addEventListener: (type: string, fn: Listener) => (listeners[type] = fn),
    get localStorage() {
      if (blocked) throw new Error("blocked");
      return storage;
    },
  };
  new Function("window", "document", code)(win, doc);
  const button = body.querySelector<HTMLButtonElement>("button.switch")!;
  return {
    doc,
    button,
    kept,
    mode: () => doc.documentElement.getAttribute("data-mode"),
    bar: () => [...doc.querySelectorAll<HTMLMetaElement>('meta[name="theme-color"]')].map((m) => m.content),
    press: () => button.click(),
    ready: () => {
      if (loading) doc.documentElement.append(body);
      state = "complete";
      doc.dispatchEvent(new Event("DOMContentLoaded"));
    },
    device: (dark: boolean) => {
      media.matches = dark;
      listeners["media-change"]!();
    },
    back: (value: string | null) => {
      if (value === null) kept.delete("mode");
      else kept.set("mode", value);
      listeners["pageshow"]!({ persisted: true });
    },
  };
}

const MORNING = "#e9e3e1";
const NIGHT = "#121827";

describe("the switch", () => {
  // scripts/check-dist.mjs holds the built file to this; here the source's code, its comments aside.
  it("has no import and no export", () => {
    expect(code.replace(/\/\*[\s\S]*?\*\/|\/\/.*$/gm, "")).not.toMatch(/\b(?:import|export)\b/);
  });

  it("shows itself and names the view it goes to, with nothing stored and nothing set", () => {
    const morning = open();
    expect([morning.button.hidden, morning.button.textContent, morning.mode()]).toEqual([
      false,
      "Night",
      null,
    ]);
    const night = open({ night: true });
    expect([night.button.hidden, night.button.textContent, night.mode()]).toEqual([false, "Morning", null]);
    expect(morning.bar()).toEqual([MORNING, NIGHT]);
  });

  it("applies a stored choice before the body is read, and shows the button once it is", () => {
    const page = open({ stored: "night", loading: true });
    expect(page.mode()).toBe("night");
    expect(page.bar()).toEqual([NIGHT, NIGHT]);
    expect(page.button.hidden).toBe(true);
    page.ready();
    expect([page.button.hidden, page.button.textContent]).toEqual([false, "Morning"]);
    page.press();
    expect(page.mode()).toBeNull();
  });

  it("changes the page, the bar and its word at once, and keeps the choice", () => {
    const page = open();
    page.press();
    expect([page.mode(), page.kept.get("mode"), page.button.textContent]).toEqual([
      "night",
      "night",
      "Morning",
    ]);
    expect(page.bar()).toEqual([NIGHT, NIGHT]);
  });

  it("forgets the choice when it is the device's setting, so the page follows the device again", () => {
    const page = open();
    page.press();
    page.press();
    expect([page.mode(), page.kept.has("mode"), page.button.textContent]).toEqual([null, false, "Night"]);
    expect(page.bar()).toEqual([MORNING, NIGHT]);
  });

  it("keeps a choice against the device's setting when the device changes", () => {
    const page = open({ stored: "morning" });
    page.device(true);
    expect([page.mode(), page.button.textContent]).toEqual(["morning", "Night"]);
    expect(page.bar()).toEqual([MORNING, MORNING]);
  });

  it("changes its word when the device changes and nothing is stored", () => {
    const page = open();
    page.device(true);
    expect([page.mode(), page.button.textContent]).toEqual([null, "Morning"]);
  });

  it("takes anything else in storage as the device's setting", () => {
    const page = open({ night: true, stored: "dusk" });
    expect([page.mode(), page.button.textContent]).toEqual([null, "Morning"]);
  });

  it("works for the page when storage is blocked, and never fails", () => {
    const page = open({ blocked: true });
    expect([page.mode(), page.button.textContent]).toEqual([null, "Night"]);
    page.press();
    expect([page.mode(), page.button.textContent]).toEqual(["night", "Morning"]);
    page.press();
    expect(page.mode()).toBeNull();
  });

  it("reads the choice again when the Back button brings the page back", () => {
    const page = open();
    page.back("night");
    expect([page.mode(), page.button.textContent]).toEqual(["night", "Morning"]);
    page.back(null);
    expect(page.mode()).toBeNull();
  });
});
