// The box where a reader writes about their own situation (Phase 6.6 IMPLEMENTATION doc sections 5 to 7 and 13), on a real page of the
// site. The function is the real one, with its made-up reader, unless a test hands back something else.
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { cut } from "../../situation/cut";
import { LIMITS } from "../../situation/limits";
import { madeUpReader } from "../../situation/reader";
import { pack, rulesOf } from "../../situation/rules";
import { serve } from "../../situation/serve";
import { madeUpCounts } from "../../situation/testing";
import { loadFinder } from "../read/finder";
import { renderFinder } from "../render";
import { sayFrom } from "../words";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../../../..");
const say = sayFrom();
const all = loadFinder(ROOT);
const NCT = "NCT05645718";
const LISTED = all.trials.find(({ study }) => study.nct === NCT)!;
const packed = pack([LISTED]);
const RULES = rulesOf(packed[NCT]!);
const [page] = renderFinder(
  {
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
  },
  { ...all, trials: [LISTED] },
);

const WORDS = "He is seven <b>now</b>. He had one seizure during treatment.\n\nWe are tired.";
type Fetch = (address: string, options?: RequestInit) => Promise<Response>;
const asked = vi.fn<Fetch>();
const posts = () => asked.mock.calls.filter(([, options]) => options?.method === "POST");
const reply = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status });
const answers = (beside: unknown) => reply({ version: 1, beside });
/** Answers "are you open?" with yes, and each reading with this. */
const reading =
  (answered: (options: RequestInit) => Response | Promise<Response>): Fetch =>
  async (_, options) =>
    options?.method === "POST" ? answered(options) : reply({ version: 1, open: true });

const find = <T extends HTMLElement = HTMLElement>(selector: string) => document.querySelector<T>(selector)!;
const text = () => find<HTMLTextAreaElement>("#sit-text");
const shown = (selector: string) =>
  [...document.querySelectorAll(selector)].filter((el) => el.closest("[hidden]") === null);
const wordsOf = (selector: string) =>
  shown(selector).map((el) => el.textContent!.replace(/\s+/g, " ").trim());
const trouble = () => wordsOf("[data-why], [data-after]");

async function open(answered: Fetch = reading(() => answers([])), change?: () => void): Promise<void> {
  document.body.innerHTML = new DOMParser().parseFromString(page!.html, "text/html").body.innerHTML;
  change?.();
  asked.mockReset().mockImplementation(answered);
  vi.resetModules();
  await import("./situation");
}
function write(words: string): void {
  text().value = words;
  text().dispatchEvent(new Event("input", { bubbles: true }));
}
/** Opens the box, writes, says yes and presses the button. */
function send(words = WORDS): void {
  if (!find(".sit-start").hidden) find(".sit-open").click();
  write(words);
  find<HTMLInputElement>("#sit-yes").checked = true;
  find(".sit-go").click();
}
const settled = () => vi.waitFor(() => expect(shown(".sit-wait")).toHaveLength(0));

beforeEach(() => {
  vi.stubGlobal("fetch", asked);
  Element.prototype.scrollIntoView = vi.fn();
  sessionStorage.clear();
});
afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

describe("before anything is sent", () => {
  it("shows the box and its place on the list of sections, closed", async () => {
    expect(
      new DOMParser().parseFromString(page!.html, "text/html").querySelector(".sit")!.hasAttribute("hidden"),
    ).toBe(true);
    await open();
    expect(shown(".sit")).toHaveLength(1);
    expect(shown(".on-page [data-own]")).toHaveLength(1);
    expect(shown(".sit-form")).toHaveLength(0);
    expect(asked).not.toHaveBeenCalled();
  });

  it("stays away when the rules have changed already", async () => {
    await open(undefined, () => {
      find(".now").hidden = false;
    });
    expect(shown(".sit")).toHaveLength(0);
  });

  it("asks one empty question when it is opened, and puts the reader before what to leave out", async () => {
    await open();
    find(".sit-open").click();
    expect(asked.mock.calls).toEqual([["/api/beside/", { cache: "no-store" }]]);
    expect(document.activeElement).toBe(find(".sit-form"));
    await Promise.resolve();
    expect(trouble()).toEqual([]);
  });

  it.each(["off", "day", "month"])("closed (%s): says so at once, and asks for no words", async (reason) => {
    await open(async () => reply({ version: 1, reason }, 503));
    find(".sit-open").click();
    await vi.waitFor(() => expect(trouble()).toEqual([say(`own-${reason}`), say("own-rest-works")]));
    expect(shown("#sit-text")).toHaveLength(0);
  });

  it("closed, but the reader has begun to write: their words stay in sight", async () => {
    let answer = (_: Response) => {};
    await open(() => new Promise((done) => (answer = done)));
    find(".sit-open").click();
    write("He is");
    answer(reply({ version: 1, reason: "day" }, 503));
    await vi.waitFor(() => expect(trouble()).toEqual([say("own-day"), say("own-still")]));
    expect(shown("#sit-text")).toHaveLength(1);
  });

  it("no answer to the first question: says nothing", async () => {
    await open(() => Promise.reject(new TypeError("no network")));
    find(".sit-open").click();
    await new Promise((next) => setTimeout(next));
    expect(trouble()).toEqual([]);
    expect(shown("#sit-text")).toHaveLength(1);
  });

  it("needs words, not too many, and a yes; and sends nothing until it has them", async () => {
    await open();
    find(".sit-open").click();
    const go = find(".sit-go");
    go.click();
    expect(wordsOf("[data-need]")).toEqual([say("own-need-words")]);
    write("a ".repeat(1501));
    expect(wordsOf("[data-need]")).toEqual([]);
    expect(wordsOf(".sit-count")).toEqual([say("own-count", { count: "3,002" })]);
    go.click();
    expect(wordsOf("[data-need]")).toEqual([say("own-need-shorter")]);
    write(WORDS);
    go.click();
    expect(wordsOf("[data-need]")).toEqual([say("own-need-consent")]);
    expect(document.activeElement).toBe(find("#sit-yes"));
    expect(posts()).toHaveLength(0);
  });

  it("points at what could name someone, and waits; the reader may change it or send it as it is", async () => {
    await open(reading(() => answers([])));
    const words = "Call 573-555-0100, or 573-555-0100 <i>at night</i>.";
    send(words);
    expect(wordsOf(".sit-found li")).toEqual(["573-555-0100"]);
    expect(document.activeElement).toBe(find(".sit-found"));
    write(`${words} Please.`);
    expect(shown(".sit-found")).toHaveLength(0);
    find(".sit-go").click();
    expect(shown(".sit-found")).toHaveLength(1);
    expect(posts()).toHaveLength(0);
    find(".sit-as-is").click();
    await vi.waitFor(() => expect(posts()).toHaveLength(1));
  });
});

describe("what is sent", () => {
  it("is the trial, the sum, the sentences and the yes, to this site alone", async () => {
    await open();
    send();
    await settled();
    expect(posts()).toHaveLength(1);
    const [address, options] = posts()[0]!;
    expect(address).toBe("/api/beside/");
    expect(Object.keys(options!).sort()).toEqual(["body", "cache", "headers", "method", "signal"]);
    expect(JSON.parse(String(options!.body))).toEqual({
      version: 1,
      nct: NCT,
      sum: packed[NCT]!.sum,
      sentences: cut(WORDS),
      consent: true,
    });
  });

  it("needs a new yes each time", async () => {
    await open();
    send();
    await settled();
    expect(find<HTMLInputElement>("#sit-yes").checked).toBe(false);
  });

  it("is sent once, however often the button is pressed", async () => {
    await open(reading(() => new Promise(() => {})));
    send();
    find(".sit-go").click();
    find(".sit-go").click();
    expect(posts()).toHaveLength(1);
    expect(wordsOf(".sit-wait")).toEqual([say("own-wait")]);
    expect(find(".sit-fields").inert).toBe(true);
  });
});

describe("the result", () => {
  const three = [
    [RULES[1], [2, 3]],
    [RULES[4], [1]],
  ];

  it("puts the reader's own words beside the rules, as text, and a line on every other card", async () => {
    await open(reading(() => answers(three)));
    const order = [...document.querySelectorAll(".card")].map((card) => card.id);
    send();
    await settled();
    const cards = [...document.querySelectorAll<HTMLElement>(".card[data-line]")];
    expect(cards).toHaveLength(RULES.length);
    const own = new Map(three.map(([rule, numbers]) => [String(rule), numbers as number[]]));
    const sentences = cut(WORDS).map((sentence) => sentence.trim());
    for (const card of cards) {
      const numbers = own.get(card.dataset.line!);
      expect([...card.querySelectorAll(".said .sit-mine q")].map((q) => q.textContent)).toEqual(
        (numbers ?? []).map((n) => sentences[n - 1]),
      );
      const line = card.querySelector(".said .sit-mine")!.firstChild!.textContent;
      expect(line).toBe(numbers ? say("own-wrote") : say("own-none"));
    }
    expect(find(".sit").querySelector("b")).toBeNull();
    expect([...document.querySelectorAll(".card")].map((card) => card.id)).toEqual(order);
    expect(document.querySelectorAll(".card:not([data-line]) .sit-mine")).toHaveLength(0);
  });

  it("lists every sentence in the order it was written, with links to its rules, and apart those that went beside none", async () => {
    await open(
      reading(() =>
        answers([
          [RULES[0], [1]],
          [RULES[2], [1]],
        ]),
      ),
    );
    send();
    await settled();
    const items = [...document.querySelectorAll(".sit-placed li")];
    const quotes = (list: string) => [...document.querySelectorAll(`${list} q`)].map((q) => q.textContent);
    const [first, ...others] = cut(WORDS).map((s) => s.trim());
    expect(quotes(".sit-placed")).toEqual([first]);
    expect(quotes(".sit-loose")).toEqual(others);
    const links = [...items[0]!.querySelectorAll("a")];
    expect(links.map((a) => find(a.getAttribute("href")!).dataset.line)).toEqual(
      [RULES[0], RULES[2]].map(String),
    );
    expect(links[0]!.textContent).toMatch(/^Rule 1 \S+/);
    // One line for all of them, and nothing under any one that could pass for an answer to it.
    expect(wordsOf(".sit-over > p")).toEqual([say("own-rest")]);
    for (const li of document.querySelectorAll(".sit-loose li")) expect(li.children).toHaveLength(1);
    expect(document.activeElement).toBe(find("#situation"));
    expect(find("#situation").textContent).toBe(say("own-done"));
    expect(find(".sit").classList.contains("sit-done")).toBe(true);
  });

  it("has no list of the ones that went nowhere when there are none", async () => {
    await open(reading(() => answers([[RULES[0], [1, 2, 3]]])));
    send();
    await settled();
    expect(cut(WORDS)).toHaveLength(3);
    expect(shown(".sit-over")).toHaveLength(0);
  });

  it("says who can help, whatever was written and whatever was found", async () => {
    for (const beside of [three, []]) {
      sessionStorage.clear();
      await open(reading(() => answers(beside)));
      expect(shown(".sit-danger")).toHaveLength(0);
      send();
      await settled();
      expect(wordsOf(".sit-danger")).toEqual([say("own-danger", { emergency: "911", crisis: "988" })]);
      const links = [...document.querySelectorAll<HTMLAnchorElement>(".sit-danger a")];
      expect(links.map((a) => a.getAttribute("href"))).toEqual(["tel:911", "tel:988"]);
      expect(find(".sit-result").firstElementChild).toBe(find(".sit-danger"));
    }
  });

  it("asks nobody to stop a medicine for it, beside the sentences and at the top of the page", async () => {
    await open(reading(() => answers(three)));
    expect(wordsOf(".notice > .medicine")).toEqual([say("notice-medicine")]);
    send();
    await settled();
    expect(wordsOf(".sit-some strong")).toEqual([say("notice-medicine")]);
  });

  it("names each rule by a number that no other rule on the page has", async () => {
    await open(reading(() => answers(RULES.map((rule) => [rule, [1]]))));
    send();
    await settled();
    const names = [...document.querySelectorAll(".sit-placed .sit-n")].map((n) => n.textContent);
    expect(names).toHaveLength(RULES.length);
    expect(new Set(names).size).toBe(RULES.length);
  });

  it("goes under each printed question that comes from a rule with a sentence, and no other", async () => {
    await open(reading(() => answers(three)));
    send();
    await settled();
    const on = [...document.querySelectorAll(".questions li")].filter((li) => li.querySelector(".sit-paper"));
    const lines = on.flatMap((li) =>
      [...li.querySelectorAll<HTMLAnchorElement>(".q-from a")].map((a) => find(a.hash).dataset.line),
    );
    for (const [rule] of three) expect(lines).toContain(String(rule));
    // Neither rule here shares its question, so what prints under it is what stands on its card.
    for (const li of on) {
      const card = find(li.querySelector<HTMLAnchorElement>(".q-from a")!.hash);
      const quotes = (of: Element) => [...of.querySelectorAll(".sit-mine q")].map((q) => q.textContent);
      expect(quotes(li)).toEqual(quotes(card));
      expect(quotes(li).length).toBeGreaterThan(0);
    }
    expect(on.length).toBeLessThanOrEqual(2);
  });

  it("with nothing placed, says so once and leaves the cards as they were", async () => {
    await open(reading(() => answers([])));
    const before = find("#inclusion-1").outerHTML;
    send();
    await settled();
    expect(wordsOf(".sit-nothing")).toEqual([say("own-nothing")]);
    expect(shown(".sit-some")).toHaveLength(0);
    expect(document.querySelectorAll(".sit-mine")).toHaveLength(0);
    expect(find("#inclusion-1").outerHTML).toBe(before);
  });

  it("holds with the real function and its made-up reader, and a second reading replaces the first", async () => {
    const run = serve({
      reader: madeUpReader,
      packed: () => packed,
      counts: madeUpCounts(),
      limits: LIMITS,
      secret: "s",
      now: () => new Date(),
      print: () => {},
    });
    await open((address, options) => {
      const headers = { ...(options?.headers as object), host: "a.example", origin: "https://a.example" };
      return run(
        new Request(`https://a.example${address}`, {
          method: options?.method ?? "GET",
          headers,
          body: options?.body ?? null,
        }),
      );
    });
    send();
    await settled();
    expect(shown(".sit-some")).toHaveLength(1);
    find(".sit-change").click();
    expect(text().value).toBe(WORDS);
    expect(document.activeElement).toBe(text());
    send("The treatment was in October.");
    await settled();
    const quotes = [...document.querySelectorAll(".sit-mine q")].map((q) => q.textContent);
    expect(quotes.length).toBeGreaterThan(0);
    expect(new Set(quotes)).toEqual(new Set(["The treatment was in October."]));
    expect(document.querySelectorAll(".card .sit-mine")).toHaveLength(RULES.length);
  });

  it("clearing takes the words from the box, the cards, the questions and the tab", async () => {
    await open(reading(() => answers(three)));
    send();
    await settled();
    shown(".sit-clear").forEach((button) => (button as HTMLElement).click());
    expect(text().value).toBe("");
    expect(sessionStorage).toHaveLength(0);
    expect(document.querySelectorAll(".sit-mine, .sit-list li")).toHaveLength(0);
    expect(document.body.textContent).not.toContain("seizure during treatment.");
    expect(document.activeElement).toBe(find(".sit-open"));
    expect(find("#situation").textContent).toBe(say("own-heading"));
  });
});

describe("a reading, after a look at another page", () => {
  const beside = [
    [RULES[1], [2, 3]],
    [RULES[4], [1]],
  ];
  const placed = () => [...document.querySelectorAll(".card .sit-mine q")].map((q) => q.textContent);
  async function read(): Promise<(string | null)[]> {
    await open(reading(() => answers(beside)));
    send();
    await settled();
    return placed();
  }

  it("is there again, with nothing sent and the page left where it was", async () => {
    const before = await read();
    expect(before).toHaveLength(3);
    vi.mocked(Element.prototype.scrollIntoView).mockClear();
    await open();
    expect(placed()).toEqual(before);
    expect(shown(".sit-some")).toHaveLength(1);
    expect(find(".sit").classList.contains("sit-done")).toBe(true);
    expect(asked).not.toHaveBeenCalled();
    expect(Element.prototype.scrollIntoView).not.toHaveBeenCalled();
    expect(document.activeElement).toBe(document.body);
  });

  it("holds numbers beside the words, and no more of the words", async () => {
    await read();
    const { situation, ...others } = { ...sessionStorage } as Record<string, string>;
    expect(situation).toBe(WORDS);
    expect(Object.keys(others)).toEqual([`situation ${NCT}`]);
    const { sum } = find(".fresh").dataset;
    expect(JSON.parse(others[`situation ${NCT}`]!)).toEqual({ sum, beside });
  });

  it("is gone once the words are changed, here or on another trial's page, or cleared", async () => {
    await read();
    find(".sit-change").click();
    write(`${WORDS} More.`);
    expect({ ...sessionStorage }).toEqual({ situation: `${WORDS} More.` });
    await read();
    find(".sit-result .sit-clear").click();
    expect(sessionStorage).toHaveLength(0);
  });

  it.each([
    ["other rules", (saved: { sum: string }) => ({ ...saved, sum: "1-a" })],
    ["a rule that isn't there", (saved: object) => ({ ...saved, beside: [[9999, [1]]] })],
    ["a sentence that isn't there", (saved: object) => ({ ...saved, beside: [[RULES[0], [4]]] })],
    [
      "words where numbers belong",
      (saved: object) => ({ ...saved, beside: [[RULES[0], ["He qualifies."]]] }),
    ],
    ["nothing", () => null],
  ])("is not shown when what was kept has %s", async (_, change) => {
    await read();
    const key = `situation ${NCT}`;
    sessionStorage.setItem(key, JSON.stringify(change(JSON.parse(sessionStorage.getItem(key)!))));
    await open();
    expect(placed()).toEqual([]);
    expect(shown(".sit-start")).toHaveLength(1);
    expect(text().value).toBe(WORDS);
  });

  it("is not shown when what was kept is no JSON at all", async () => {
    await read();
    sessionStorage.setItem(`situation ${NCT}`, "{");
    await open();
    expect(placed()).toEqual([]);
    expect(shown(".sit-start")).toHaveLength(1);
  });
});

describe("when there is no result", () => {
  const bad: [string, (options: RequestInit) => Response | Promise<Response>, string][] = [
    ...(["off", "day", "month", "address", "old-page", "unreadable"] as const).map(
      (reason): [string, () => Response, string] => [
        reason,
        () => reply({ version: 1, reason }, 503),
        reason,
      ],
    ),
    ["a bad request", () => reply({ version: 1, reason: "bad-request" }, 400), "failed"],
    ["no answer", () => reply({ version: 1, reason: "no-answer" }, 504), "failed"],
    ["no network", () => Promise.reject(new TypeError("Failed to fetch")), "failed"],
    ["a web page", () => new Response("<!doctype html><p>Sorry</p>", { status: 504 }), "failed"],
    ["nothing", () => reply(null), "unreadable"],
    ["words", () => reply({ version: 1, beside: [[RULES[0], ["He qualifies"]]] }), "unreadable"],
    ["words beside numbers", () => reply({ version: 1, beside: [], note: "He qualifies" }), "unreadable"],
    ["a rule that isn't here", () => answers([[999, [1]]]), "unreadable"],
    ["a sentence that isn't there", () => answers([[RULES[0], [4]]]), "unreadable"],
    [
      "a rule twice",
      () =>
        answers([
          [RULES[0], [1]],
          [RULES[0], [2]],
        ]),
      "unreadable",
    ],
    ["a reason of its own", () => reply({ version: 1, reason: "He qualifies" }, 503), "unreadable"],
  ];
  it.each(bad)("%s: says so, keeps the words, and leaves the page alone", async (_, answered, key) => {
    await open(reading(answered));
    send();
    await settled();
    expect(trouble()).toEqual([say(`own-${key}`), say("own-still")]);
    expect(text().value).toBe(WORDS);
    expect(shown("#sit-text")).toHaveLength(1);
    expect(find(".sit-fields").inert).toBe(false);
    expect(document.querySelectorAll(".sit-mine")).toHaveLength(0);
    expect(document.body.textContent).not.toContain("qualifies");
    expect(document.activeElement).toBe(find(".sit-state"));
  });

  it("the reader stops it: no message, and an answer that comes later is not shown", async () => {
    let answer = (_: Response) => {};
    await open(reading(() => new Promise((done) => (answer = done))));
    send();
    find(".sit-stop").click();
    expect((posts()[0]![1]!.signal as AbortSignal).aborted).toBe(true);
    answer(answers([[RULES[0], [1]]]));
    await settled();
    expect(trouble()).toEqual([]);
    expect(shown(".sit-result")).toHaveLength(0);
    expect(document.querySelectorAll(".sit-mine")).toHaveLength(0);
    expect(text().value).toBe(WORDS);
  });

  it("gives up after 65 seconds, and says so", async () => {
    vi.useFakeTimers({ toFake: ["setTimeout", "clearTimeout"] });
    await open(
      reading(
        ({ signal }) =>
          new Promise((_, refuse) => signal!.addEventListener("abort", () => refuse(new Error("late")))),
      ),
    );
    send();
    await vi.advanceTimersByTimeAsync(64_900);
    expect(shown(".sit-wait")).toHaveLength(1);
    await vi.advanceTimersByTimeAsync(200);
    expect(trouble()).toEqual([say("own-failed"), say("own-still")]);
  });
});

describe("what stays in the tab", () => {
  it("is the words as they are typed, and nothing else anywhere", async () => {
    await open();
    find(".sit-open").click();
    write("He is seven.");
    expect({ ...sessionStorage }).toEqual({ situation: "He is seven." });
    expect([localStorage.length, document.cookie]).toEqual([0, ""]);
    write("");
    expect(sessionStorage).toHaveLength(0);
  });

  it("is there on another trial's page, whose button says so, and nothing is sent by itself", async () => {
    sessionStorage.setItem("situation", WORDS);
    await open();
    expect(text().value).toBe(WORDS);
    expect(wordsOf(".sit-open")).toEqual([say("own-open-again")]);
    expect(asked).not.toHaveBeenCalled();
  });

  it("goes from a page the browser kept, when it was cleared on another", async () => {
    await open(reading(() => answers([[RULES[0], [1]]])));
    send();
    await settled();
    sessionStorage.clear();
    window.dispatchEvent(Object.assign(new Event("pageshow"), { persisted: true }));
    expect(text().value).toBe("");
    expect(document.querySelectorAll(".sit-mine")).toHaveLength(0);
  });

  it("is nothing when the browser keeps nothing, and the box still works", async () => {
    vi.stubGlobal("sessionStorage", undefined);
    vi.spyOn(window, "sessionStorage", "get").mockImplementation(() => {
      throw new DOMException("blocked", "SecurityError");
    });
    await open(reading(() => answers([[RULES[0], [1]]])));
    send();
    await settled();
    expect(shown(".sit-some")).toHaveLength(1);
  });
});
