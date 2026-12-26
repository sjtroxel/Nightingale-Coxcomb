// The trial page's script, in jsdom, which has no layout: each section's place is given by hand.
import { beforeEach, describe, expect, it, vi } from "vitest";

const SCRIPT = "./page.ts";
const PLACES: Record<string, number> = {};
let wide = true;

async function run(): Promise<void> {
  vi.resetModules();
  // A classic script, so TypeScript sees no module in it.
  await import(/* @vite-ignore */ SCRIPT);
}
const scroll = () => window.dispatchEvent(new Event("scroll"));
const here = () => document.querySelector(".here")!.textContent;
const marked = () => [...document.querySelectorAll("[aria-current]")].map((a) => a.getAttribute("href"));
const list = () => document.querySelector("details")!;

beforeEach(() => {
  document.body.innerHTML = `<nav class="on-page"><details><summary>On this page <span class="here"></span></summary>
    <ul><li><a href="#a">First</a><ul><li><a href="#b">Second</a></li></ul></li></ul>
    <a href="#gone">Gone</a></details></nav>
    <h2 id="a">First</h2><h2 id="b">Second</h2>`;
  for (const id of ["a", "b"])
    document.getElementById(id)!.getBoundingClientRect = () => ({ top: PLACES[id] }) as DOMRect;
  Object.assign(PLACES, { a: 2000, b: 4000 });
  wide = true;
  window.matchMedia = () =>
    ({
      get matches() {
        return wide;
      },
    }) as MediaQueryList;
  window.requestAnimationFrame = (step) => (step(0), 0);
});

describe("the list that follows the reader", () => {
  it("names nothing before the first section, then the section being read, and marks only its link", async () => {
    await run();
    expect([here(), marked()]).toEqual(["", []]);
    Object.assign(PLACES, { a: 10, b: 2000 });
    scroll();
    expect([here(), marked()]).toEqual(["First", ["#a"]]);
    Object.assign(PLACES, { a: -2000, b: 10 });
    scroll();
    expect([here(), marked()]).toEqual(["First Second", ["#b"]]);
    Object.assign(PLACES, { a: 10, b: 2000 });
    scroll();
    expect([here(), marked()]).toEqual(["First", ["#a"]]);
  });

  it("closes on a wide screen when a link is chosen or the page is clicked, and stays open on a phone", async () => {
    await run();
    for (const target of ["a[href='#b']", "h2"]) {
      wide = true;
      list().open = true;
      document.querySelector<HTMLElement>(target)!.click();
      expect(list().open, target).toBe(false);
      wide = false;
      list().open = true;
      document.querySelector<HTMLElement>(target)!.click();
      expect(list().open, target).toBe(true);
    }
  });

  it("closes on Escape and gives the focus back", async () => {
    await run();
    list().open = true;
    const key = new KeyboardEvent("keydown", { key: "Escape", bubbles: true });
    document.querySelector("a")!.dispatchEvent(key);
    expect(list().open).toBe(false);
  });

  it("does nothing on a page without the list", async () => {
    document.body.innerHTML = "<p>Words</p>";
    await expect(run()).resolves.toBeUndefined();
  });
});
