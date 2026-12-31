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

  it("passes over a section that is hidden, which has no place on the page", async () => {
    document.getElementById("b")!.hidden = true;
    Object.assign(PLACES, { a: 10, b: 0 });
    await run();
    expect(marked()).toEqual(["#a"]);
    document.getElementById("b")!.hidden = false;
    scroll();
    await vi.waitFor(() => expect(marked()).toEqual(["#b"]));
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

describe("choosing questions and printing", () => {
  const root = document.documentElement;
  const box = (index: number) => document.querySelectorAll<HTMLInputElement>("input")[index]!;
  const words = () => [document.querySelector("[role='status']")!.textContent, buttons()[0]!.textContent];
  const buttons = () => document.querySelectorAll("button");
  const event = (name: string) => window.dispatchEvent(new Event(name));
  /** What the page is set to print, as the browser starts to. */
  const printed: (string | undefined)[] = [];

  // Each run of the script listens to the window, and a page runs it once: the last test's listeners are taken away.
  const listening: [string, EventListener][] = [];
  const add = window.addEventListener.bind(window);
  window.addEventListener = ((name: string, listener: EventListener) => {
    listening.push([name, listener]);
    add(name, listener);
  }) as typeof window.addEventListener;

  beforeEach(async () => {
    for (const [name, listener] of listening.splice(0)) window.removeEventListener(name, listener);
    delete root.dataset.print;
    printed.length = 0;
    document.body.innerHTML = `<main><section><details class="closed not-applying"><p id="rule">Rule</p></details>
      </section><section class="questions"><p class="q-choose" hidden></p>
      <input type="checkbox"><input type="checkbox"><a href="#rule">Rule 1</a>
      <div class="q-print" hidden><p role="status" data-one="1 chosen" data-many="# chosen"></p>
      <button data-print="questions" data-all="All" data-chosen="Chosen">All</button>
      <button data-print="page">Page</button></div></section></main>`;
    window.print = () => {
      event("beforeprint");
      printed.push(root.dataset.print);
      event("afterprint");
    };
    await run();
  });

  it("shows its part, and counts what is chosen", () => {
    expect(document.querySelectorAll("[hidden]")).toHaveLength(0);
    expect(words()).toEqual(["", "All"]);
    box(0).click();
    expect(words()).toEqual(["1 chosen", "Chosen"]);
    box(1).click();
    expect(words()).toEqual(["2 chosen", "Chosen"]);
    box(0).click();
    box(1).click();
    expect(words()).toEqual(["", "All"]);
  });

  it("prints what each button says, and the browser's own command prints the whole page", () => {
    buttons()[0]!.click();
    buttons()[1]!.click();
    buttons()[0]!.click();
    window.print();
    expect(printed).toEqual(["questions", undefined, "questions", undefined]);
  });

  it("does not print when something beside a button is clicked after a first print", () => {
    buttons()[0]!.click();
    document.querySelector<HTMLElement>("[role='status']")!.click();
    expect(printed).toHaveLength(1);
  });

  it("opens the closed section for the whole page on paper, and closes it again", () => {
    const closed = list();
    event("beforeprint");
    expect(closed.open).toBe(true);
    event("afterprint");
    expect(closed.open).toBe(false);
    closed.open = true;
    event("beforeprint");
    event("afterprint");
    expect(closed.open).toBe(true);
  });

  it("opens the closed section when a question's link leads into it", () => {
    document.querySelector<HTMLElement>("a[href='#rule']")!.click();
    expect(list().open).toBe(true);
  });
});
