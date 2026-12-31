// The script of a finder trial's page (Phase 6.5 IMPLEMENTATION doc sections 7, 8 and 12 item 3), on a real page of the
// site, with ClinicalTrials.gov's answers made up here.
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { loadFinder } from "../read/finder";
import { renderFinder } from "../render";
import { sayFrom } from "../words";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../../../..");
const say = sayFrom();
const all = loadFinder(ROOT);
const LISTED = all.trials.find(({ study }) => study.nct === "NCT05645718")!;
const WHOLE = all.trials.find(({ rules }) => rules === null)!;
const OPTIONS = {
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
};
const pages = renderFinder(OPTIONS, { ...all, trials: [LISTED, WHOLE] });

const COPIED = { copied: "December 28, 2026" };
const answer = (change: { rules?: unknown; status?: unknown; nct?: string } = {}, trial = LISTED) => ({
  protocolSection: {
    identificationModule: { nctId: change.nct ?? trial.study.nct },
    statusModule: { overallStatus: "status" in change ? change.status : "RECRUITING" },
    eligibilityModule: { eligibilityCriteria: "rules" in change ? change.rules : trial.criteria },
  },
});
const reply = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status });

const asked = vi.fn<typeof fetch>();

/** Opens the page, runs its script and waits for it to have said something. */
async function open(trial: typeof LISTED, answered: () => Promise<Response>, settle = true): Promise<void> {
  const html = pages[trial === LISTED ? 0 : 1]!.html;
  document.body.innerHTML = new DOMParser().parseFromString(html, "text/html").body.innerHTML;
  asked.mockReset().mockImplementation(answered);
  vi.resetModules();
  await import("./trial");
  if (settle) await vi.waitFor(() => expect(said()).not.toEqual(["asking"]));
}
const said = () =>
  [...document.querySelectorAll<HTMLElement>("[data-fresh]:not([hidden])")].map((line) => line.dataset.fresh);
const words = (selector: string) =>
  document.querySelector(selector)!.textContent!.replace(/\s+/g, " ").trim();
const shown = (selector: string) =>
  [...document.querySelectorAll(selector)].filter((el) => el.closest("[hidden]") === null).length;

beforeEach(() => {
  vi.stubGlobal("fetch", asked);
});
afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

it("says what a group of rules is for even when another heading comes right after it", () => {
  const trial = all.trials.find(({ study }) => study.nct === "NCT04588922")!;
  const [page] = renderFinder(OPTIONS, { ...all, trials: [trial] });
  const doc = new DOMParser().parseFromString(page!.html, "text/html");
  const own = [...doc.querySelectorAll(".own-heading")].map((h) => h.textContent);
  expect(own.filter((heading) => heading === "For Groups 4 and 5:")).toHaveLength(2);
  const groups = [...doc.querySelectorAll(".q-group h4")].map((h) => h.textContent!);
  expect(groups.some((heading) => heading.startsWith("For Groups 4 and 5: Patients eligible"))).toBe(true);
});

describe("is it still current?", () => {
  it("says nothing before the script runs, but in the part for a reader without JavaScript", () => {
    const doc = new DOMParser().parseFromString(pages[0]!.html, "text/html");
    for (const line of doc.querySelectorAll("[data-fresh]")) expect(line.hasAttribute("hidden")).toBe(true);
    expect(doc.querySelector(".fresh noscript")!.textContent).toContain(say("fresh-script", COPIED));
    expect(doc.querySelector(".now")!.hasAttribute("hidden")).toBe(true);
  });

  it("asks one address, which names the trial and nothing else, and keeps no cookie", async () => {
    await open(LISTED, () => new Promise(() => {}), false);
    expect(said()).toEqual(["asking"]);
    expect(asked).toHaveBeenCalledTimes(1);
    const [address, options] = asked.mock.calls[0]!;
    expect(address).toBe(
      "https://clinicaltrials.gov/api/v2/studies/NCT05645718?fields=NCTId,OverallStatus,EligibilityCriteria",
    );
    expect(options).toMatchObject({ credentials: "omit", cache: "no-store" });
    expect(Object.keys(options!).sort()).toEqual(["cache", "credentials", "signal"]);
  });

  it("the same rules: says so with today's date, and everything stays", async () => {
    vi.useFakeTimers({ now: new Date(2027, 0, 5, 12), toFake: ["Date"] });
    await open(LISTED, async () => reply(answer()));
    expect(said()).toEqual(["same"]);
    expect(words("[data-fresh=same]")).toBe(say("fresh-same", { today: "January 5, 2027" }));
    expect(document.querySelector(".fresh")!.classList.contains("warn")).toBe(false);
    expect(shown(".card")).toBe(document.querySelectorAll(".card").length);
    expect(shown(".now")).toBe(0);
  });

  it("different rules: puts away all that was made from the old ones, and shows today's as text", async () => {
    const rules = "Inclusion Criteria:\n\n* Age \\>= 2\n* <img src=x onerror=alert(1)>";
    await open(LISTED, async () => reply(answer({ rules })));
    expect(said()).toEqual(["changed"]);
    expect(words("[data-fresh=changed]")).toContain(say("fresh-changed", COPIED));
    expect(document.querySelector(".fresh")!.classList.contains("warn")).toBe(true);
    for (const old of [".card", ".questions", ".on-page", "[data-ours]", ".means"])
      expect(shown(old), old).toBe(0);
    expect(document.querySelectorAll(".means").length).toBeGreaterThan(0);
    expect([...document.querySelectorAll(".now p")].map((p) => p.textContent)).toEqual([
      "Inclusion Criteria:",
      "* Age >= 2",
      "* <img src=x onerror=alert(1)>",
    ]);
    expect(shown(".now")).toBe(1);
    expect(document.querySelector("main .whole img")).toBeNull();
    // What is still true stays: the places, whom to talk to, the notice.
    for (const kept of [".notice", "#places", "#talk", ".trial-title"]) expect(shown(kept), kept).toBe(1);
  });

  it("one changed sign is a change", async () => {
    await open(LISTED, async () => reply(answer({ rules: LISTED.criteria.replace("≥", "≤") })));
    expect(LISTED.criteria).toContain("≥");
    expect(said()).toEqual(["changed"]);
  });

  it("the same for a trial shown whole", async () => {
    await open(WHOLE, async () => reply(answer({}, WHOLE)));
    expect(said()).toEqual(["same"]);
    await open(WHOLE, async () => reply(answer({ rules: "Something new" }, WHOLE)));
    expect(said()).toEqual(["changed"]);
    expect(shown(".whole")).toBe(1);
    expect(words(".now .whole")).toBe("Something new");
  });

  it("no longer recruiting: says so, and the rest stays; both, when the rules changed too", async () => {
    await open(LISTED, async () => reply(answer({ status: "COMPLETED" })));
    expect(said()).toEqual(["closed"]);
    expect(shown(".card")).toBeGreaterThan(0);
    await open(LISTED, async () => reply(answer({ status: "SUSPENDED", rules: "New" })));
    expect(said()).toEqual(["closed", "changed"]);
    expect(shown(".card")).toBe(0);
  });

  it.each([
    ["the network is blocked", () => Promise.reject(new TypeError("Failed to fetch"))],
    ["a 500", async () => reply(answer(), 500)],
    ["a 429", async () => reply(answer(), 429)],
    ["no such trial", async () => reply("not found", 404)],
    ["a web page, not data", async () => new Response("<!doctype html><p>Sorry</p>")],
    ["nothing", async () => reply(null)],
    ["no rules", async () => reply(answer({ rules: undefined }))],
    ["empty rules", async () => reply(answer({ rules: " \n" }))],
    ["no status", async () => reply(answer({ status: undefined }))],
    ["another trial", async () => reply(answer({ nct: "NCT00000001" }))],
  ])("%s: says it couldn't check, and nothing is put away", async (_, answered) => {
    await open(LISTED, answered);
    expect(said()).toEqual(["none"]);
    expect(words("[data-fresh=none]")).toContain(say("fresh-none", COPIED));
    expect(shown("[data-fresh=none] a")).toBe(1);
    expect(shown(".card")).toBe(document.querySelectorAll(".card").length);
    expect(shown(".now")).toBe(0);
  });

  it("gives up after 15 seconds", async () => {
    vi.useFakeTimers({ toFake: ["setTimeout", "clearTimeout"] });
    const slow = () =>
      new Promise<Response>((_, refuse) => {
        const { signal } = asked.mock.calls[0]![1]!;
        signal!.addEventListener("abort", () => refuse(new DOMException("late", "AbortError")));
      });
    await open(LISTED, slow, false);
    await vi.advanceTimersByTimeAsync(14_900);
    expect(said()).toEqual(["asking"]);
    await vi.advanceTimersByTimeAsync(200);
    expect(said()).toEqual(["none"]);
  });
});

describe("choosing rules and writing notes", () => {
  const link = (number: number) =>
    document.querySelector<HTMLAnchorElement>(`#inclusion-${number} .told a.mark`)!;
  const item = (number: number) => document.getElementById(`ask-inclusion-${number}`)!;
  const box = (number: number) => item(number).querySelector<HTMLInputElement>("input")!;
  /** Presses a link; true when the browser would follow it. */
  const press = (number: number) =>
    link(number).dispatchEvent(new MouseEvent("click", { bubbles: true, cancelable: true }));
  const write = (number: number, text: string) => {
    const area = item(number).querySelector("textarea")!;
    area.value = text;
    area.dispatchEvent(new Event("input", { bubbles: true }));
    return area;
  };

  beforeEach(() => open(LISTED, async () => reply(answer())));

  it("the first press on a card marks the rule and stays there; the next goes to it", () => {
    expect(press(2)).toBe(false);
    expect(box(2).checked).toBe(true);
    expect(link(2).textContent).toBe(say("ask-rule-on", { number: "2" }));
    expect(link(1).textContent).toBe(say("ask-rule", { number: "1" }));
    expect(press(2)).toBe(true);
    expect(box(2).checked).toBe(true);
    box(2).click();
    expect(link(2).textContent).toBe(say("ask-rule", { number: "2" }));
  });

  it("two rules that ask the same question share it: marking one says so on both cards", async () => {
    const trial = all.trials.find(({ study }) => study.nct === "NCT05304585")!;
    const [page] = renderFinder(OPTIONS, { ...all, trials: [trial] });
    document.body.innerHTML = new DOMParser().parseFromString(page!.html, "text/html").body.innerHTML;
    vi.resetModules();
    await import("./trial");
    const cards = [...document.querySelectorAll<HTMLAnchorElement>("a.mark")];
    const shared = cards.filter(({ hash }) => cards.filter((other) => other.hash === hash).length === 8);
    expect(shared).toHaveLength(8);
    shared[3]!.click();
    for (const card of cards) {
      const { on } = card.dataset;
      expect(card.textContent === on, card.textContent!).toBe(shared.includes(card));
    }
    expect(document.querySelectorAll(".questions input:checked")).toHaveLength(1);
    document.querySelector<HTMLInputElement>(".questions input:checked")!.click();
    expect(cards.some((card) => card.textContent === card.dataset.on)).toBe(false);
  });

  it("a note opens under a checked rule, is not remembered or read by the browser, and says what it is", () => {
    expect(document.querySelector(".questions textarea")).toBeNull();
    box(1).click();
    const area = item(1).querySelector("textarea")!;
    expect([area.getAttribute("autocomplete"), area.getAttribute("spellcheck")]).toEqual(["off", "false"]);
    expect(area.hasAttribute("name")).toBe(false);
    expect(item(1).querySelector<HTMLLabelElement>(".note label")!.htmlFor).toBe(area.id);
    expect(words(".note label")).toBe(say("note-label"));
    expect(document.querySelectorAll(".questions textarea")).toHaveLength(1);
  });

  it("a note survives its rule being unchecked by mistake, and is hidden until it is checked again", () => {
    box(1).click();
    write(1, "Ask on Tuesday");
    box(1).click();
    expect(item(1).querySelector<HTMLElement>(".note")!.hidden).toBe(true);
    box(1).click();
    expect(item(1).querySelector<HTMLElement>(".note")!.hidden).toBe(false);
    expect(item(1).querySelector("textarea")!.value).toBe("Ask on Tuesday");
    expect(item(1).querySelectorAll("textarea")).toHaveLength(1);
  });

  it("a note is on the paper as text, and an empty one is not", () => {
    box(1).click();
    write(1, "<b>Tuesday</b>\nor Friday ");
    const paper = item(1).querySelector(".note-paper")!;
    expect(paper.textContent).toBe(`${say("note-printed")} <b>Tuesday</b>\nor Friday`);
    write(1, "  ");
    expect(paper.textContent).toBe("");
  });

  it("nothing is stored or sent, whatever is chosen or written", () => {
    const before = [document.cookie, localStorage.length, sessionStorage.length, location.href];
    box(1).click();
    write(1, "private");
    expect([document.cookie, localStorage.length, sessionStorage.length, location.href]).toEqual(before);
    expect(asked).toHaveBeenCalledTimes(1);
  });
});
