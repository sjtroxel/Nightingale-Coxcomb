// The home page's search (Phase 6.5 IMPLEMENTATION doc sections 5 and 12 items 2 and 3), on the real home page, with
// ClinicalTrials.gov's answers made from the snapshot's own records or made up here.
import { readFileSync, readdirSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { axeFaults } from "../axeFaults";
import { NCI } from "../contacts";
import { loadFinder } from "../read/finder";
import { renderSite } from "../render";
import { STAGE_ID, finderPath } from "../routes";
import { sayFrom } from "../words";
import { FOUND_WORDS } from "./handover";
import { adultsOnly, names, namesGroup, readStudy, takesAge } from "./rules";
import { titleSays } from "./stage";
import { STATES } from "./states";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../../../..");
const say = sayFrom();
const finder = loadFinder(ROOT);
const HTML = renderSite(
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
  finder,
).find(({ path }) => path === "/")!.html;

/** Every record of the snapshot, and which of them each search returned that day. */
const SNAPSHOT = `${ROOT}/demo/finder/snapshot/${finder.snapshot.date}`;
interface Served {
  protocolSection: Record<string, unknown> & { identificationModule: { nctId: string; briefTitle: string } };
}
const served = (name: string) =>
  (JSON.parse(readFileSync(`${SNAPSHOT}/${name}`, "utf8")) as { studies: Served[] }).studies;
const nctOf = (record: Served) => record.protocolSection.identificationModule.nctId;
const records = new Map(
  readdirSync(SNAPSHOT)
    .filter((name) => /^studies-\d+\.json$/.test(name))
    .flatMap(served)
    .map((record) => [nctOf(record), record]),
);
const returned = (search: string) => served(`${search}-1.json`).map((one) => records.get(nctOf(one))!);

const reply = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status });
const list = (studies: unknown[], more: object = {}) => ({ totalCount: studies.length, studies, ...more });
const VERSION = { apiVersion: "2.0.5", dataTimestamp: "2026-12-28T10:00:05" };

type Answer = (address: URL) => Response | Promise<Response>;
const asked = vi.fn<typeof fetch>();
const addresses = () => asked.mock.calls.map(([address]) => new URL(String(address)));
/** Answers the search and the wider search from the snapshot, and the version. */
const usual =
  (cancer: string, group = "group-blood"): Answer =>
  ({ pathname, searchParams }) => {
    if (pathname.endsWith("/version")) return reply(VERSION);
    const wide = finder.cancers.groups.some((one) => one.wide_search === searchParams.get("query.cond"));
    return reply(list(returned(wide ? group : `cancer-${cancer}`)));
  };

const listen = window.addEventListener.bind(window);
const stops: AbortController[] = [];
/** Opens the page, with this in the tab's history, and runs its script as a browser would. */
async function open(answer: Answer, state: unknown = null): Promise<void> {
  // Each script of a test before this one is still listening on the window: they are let go.
  for (const stop of stops.splice(0)) stop.abort();
  const stop = new AbortController();
  stops.push(stop);
  vi.spyOn(window, "addEventListener").mockImplementation(
    (type: string, heard: EventListenerOrEventListenerObject) => listen(type, heard, { signal: stop.signal }),
  );
  document.body.className = "";
  document.body.innerHTML = new DOMParser().parseFromString(HTML, "text/html").body.innerHTML;
  history.replaceState(state, "", "/");
  asked.mockReset().mockImplementation(async (address) => answer(new URL(String(address))));
  vi.resetModules();
  await import("./search");
}

const $ = <T extends HTMLElement = HTMLElement>(selector: string) => document.querySelector<T>(selector)!;
const words = (selector: string) => ($(selector)?.textContent ?? "").replace(/\s+/g, " ").trim();
const waiting = () => document.querySelector("#results [role='status']") !== null;
const settled = () => vi.waitFor(() => expect(waiting()).toBe(false), { timeout: 5000 });
async function search(cancer: string, age: string, state = ""): Promise<void> {
  $<HTMLSelectElement>("#cancer").value = cancer;
  $<HTMLSelectElement>("#age").value = age;
  $<HTMLSelectElement>("#state").value = state;
  $("#finder").dispatchEvent(new Event("submit", { cancelable: true, bubbles: true }));
  await settled();
}
const linked = (within: string) =>
  [...document.querySelectorAll(`${within} li a`)]
    .filter((a) => a.closest(".stage") === null)
    .map((a) => /NCT\d{8}/.exec(a.getAttribute("href")!)![0]);
async function unfold(id: string): Promise<void> {
  const box = $<HTMLDetailsElement>(`[data-fold="${id}"]`);
  box.open = true;
  box.dispatchEvent(new Event("toggle"));
  await settled();
}
const back = (state: unknown, hash = "") => {
  history.replaceState(state, "", `/${hash}`);
  window.dispatchEvent(new PopStateEvent("popstate", { state }));
};

beforeEach(() => {
  vi.stubGlobal("fetch", asked);
  vi.stubGlobal("scrollTo", vi.fn());
  Element.prototype.scrollIntoView = vi.fn();
});
afterEach(() => {
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

describe("the search as the page is written", () => {
  const doc = new DOMParser().parseFromString(HTML, "text/html");

  it("offers every cancer once, in its group, then something else; ages to 21; every state, then another country", () => {
    const options = (id: string) => [...doc.querySelectorAll<HTMLOptionElement>(`#${id} option`)];
    expect(options("cancer").map((o) => o.value)).toEqual([
      "",
      ...finder.cancers.groups.flatMap((group) =>
        finder.cancers.cancers.filter((c) => c.group === group.id).map((c) => c.id),
      ),
      "other",
    ]);
    expect(finder.cancers.cancers).toHaveLength(34);
    expect(options("age").map((o) => o.value)).toEqual(["", ...Array.from({ length: 22 }, (_, i) => `${i}`)]);
    expect(options("state").map((o) => o.value)).toEqual(["", ...STATES, "abroad"]);
    expect(STATES).toHaveLength(52);
    expect([...STATES].sort()).toEqual(STATES);
    const inRecords = new Set(finder.trials.flatMap(({ sites }) => sites.map(({ state }) => state)));
    for (const state of inRecords) expect(STATES).toContain(state);
  });

  it("is not there for a reader without JavaScript, who has a link and a phone number instead", () => {
    expect(doc.querySelector("#finder")!.hasAttribute("hidden")).toBe(true);
    expect(doc.querySelector("#results")!.hasAttribute("hidden")).toBe(true);
    const instead = doc.querySelector("#find noscript")!.textContent!;
    expect(instead).toContain(say("find-no-script"));
    expect(doc.querySelector("#talk")).not.toBeNull();
  });

  it("holds every word of the results, and every trial with a page here", () => {
    const template = doc.querySelector<HTMLTemplateElement>("#found-words")!;
    const keys = [...template.content.querySelectorAll<HTMLElement>("[data-key]")].map((p) => p.dataset.key);
    expect(keys).toEqual([...FOUND_WORDS]);
    const { pages } = JSON.parse(doc.querySelector<HTMLElement>("#results")!.dataset.finder!) as {
      pages: Record<string, string>;
    };
    const all = Object.values(pages).flatMap((digits) => digits.split(" "));
    expect(all.sort()).toEqual(finder.trials.map(({ study }) => study.nct.slice(3)));
  });
});

describe("a search", () => {
  it("lists each trial the rules list, once, each under what its record says", async () => {
    await open(usual("all"));
    expect($("#finder").hidden).toBe(false);
    await search("all", "4", "Missouri");
    const cancer = finder.cancers.cancers.find(({ id }) => id === "all")!;
    const studies = returned("cancer-all").map(readStudy);
    const right = studies.filter((s) => names(s, cancer) && takesAge(s, 4) && s.places.length > 0);
    expect(right.length).toBeGreaterThan(50);
    expect(words("#results h2")).toBe(say("found-heading-many", { count: String(right.length) }));
    expect(linked("#results .found").sort()).toEqual(right.map((s) => s.nct).sort());

    const here = right.filter((s) => s.places.some(({ state }) => state === "Missouri"));
    const first = [...document.querySelectorAll("#results > .found")].flatMap((ul) =>
      [...ul.querySelectorAll("a")].map((a) => /NCT\d{8}/.exec(a.href)![0]),
    );
    expect(first.slice().sort()).toEqual(here.map((s) => s.nct).sort());
    expect(words("#results > .place")).toBe(
      say("place-here", { state: "Missouri", count: `${here.length}` }),
    );
    expect($<HTMLDetailsElement>("[data-fold=others]").open).toBe(false);
    // Treatment studies first; by number inside each kind.
    const kinds = [...document.querySelectorAll("#results > .found")].map((ul) =>
      [...ul.querySelectorAll("a")].map((a) => /NCT\d{8}/.exec(a.href)![0]),
    );
    expect(kinds).toHaveLength(2);
    for (const one of kinds) expect(one).toEqual([...one].sort());
    const purpose = new Map(studies.map((s) => [s.nct, s.purpose]));
    expect(kinds[0]!.every((nct) => purpose.get(nct) === "TREATMENT")).toBe(true);
    expect(kinds[1]!.some((nct) => purpose.get(nct) === "TREATMENT")).toBe(false);
  });

  it("leaves no trial out without a reason: what is not listed is set aside, and nothing is on both", async () => {
    await open(usual("glioma"));
    await search("glioma", "4");
    const all = returned("cancer-glioma").map(nctOf);
    const listed = linked("#results .found");
    const aside = linked("[data-fold=aside]");
    expect(aside.length).toBeGreaterThan(0);
    expect([...listed, ...aside].sort()).toEqual([...all].sort());
    expect(new Set([...listed, ...aside]).size).toBe(all.length);
  });

  it("asks for the cancer and for children, and never says the age or the state", async () => {
    await open(usual("all"));
    await search("all", "7", "Missouri");
    await unfold("wide");
    expect(addresses().map(({ pathname }) => pathname)).toEqual([
      "/api/v2/studies",
      "/api/v2/version",
      "/api/v2/studies",
    ]);
    for (const [address, options] of asked.mock.calls) {
      const { origin, search: sent } = new URL(String(address));
      expect(origin).toBe("https://clinicaltrials.gov");
      expect(decodeURIComponent(sent)).not.toMatch(/Missouri|\b7\b/);
      expect(options).toMatchObject({ credentials: "omit", cache: "no-store" });
    }
    const sent = Object.fromEntries(addresses()[0]!.searchParams);
    expect(sent).toMatchObject({
      "query.cond": finder.cancers.cancers[0]!.search,
      "query.locn": "United States",
      "filter.overallStatus": "RECRUITING",
      aggFilters: "ages:child",
    });
    expect(location.pathname + location.search + location.hash).toBe("/");
    expect(localStorage.length + sessionStorage.length).toBe(0);
    expect(document.cookie).toBe("");
  });

  it("says no more of an age than which side of 18 it is on, as the page tells the reader", async () => {
    const sentAt = async (age: string) => {
      await open(usual("nb"));
      await search("nb", age);
      return addresses()[0]!.search;
    };
    const [baby, child, almost, grown, oldest] = [
      await sentAt("0"),
      await sentAt("9"),
      await sentAt("17"),
      await sentAt("18"),
      await sentAt("21"),
    ];
    expect(new Set([baby, child, almost]).size).toBe(1);
    expect(new Set([grown, oldest]).size).toBe(1);
    expect(grown).not.toContain("child");
  });

  it("takes the page over, names what was searched for, says the notice, and moves the reader to the heading", async () => {
    await open(usual("all"));
    await search("all", "0", "Puerto Rico");
    expect(document.body.classList.contains("showing")).toBe(true);
    expect(words(".band")).toContain("Acute lymphoblastic leukemia (ALL)");
    expect(words(".band")).toContain("Under 1. Puerto Rico.");
    expect(document.activeElement!.id).toBe("results-h");
    expect(words("#results .notice")).toBe(words("#main > .notice"));
    expect(words("#results > .lead")).toContain(say("found-ages-babies"));
    expect(words("#results .order")).toContain("December 28, 2026");
    const calls = [...document.querySelectorAll("#results a")].map((a) => a.getAttribute("href"));
    expect(calls).toContain(NCI.dial);
  });

  it("links a trial with a page here to it, and says how its rules are shown; any other to its own record", async () => {
    const form = new Map(finder.trials.map((t) => [t.study.nct, t]));
    const fresh = structuredClone(returned("cancer-all")[0]!);
    fresh.protocolSection.identificationModule.nctId = "NCT99999999";
    await open(({ pathname }) =>
      reply(pathname.endsWith("/version") ? VERSION : list([...returned("cancer-all"), fresh])),
    );
    await search("all", "4");
    const told = new Set<string>();
    for (const li of document.querySelectorAll("#results .found > li")) {
      const link = li.querySelector("a")!;
      const nct = /NCT\d{8}/.exec(link.href)![0];
      const trial = form.get(nct);
      const have = li.lastElementChild!.textContent!;
      told.add(have);
      expect(link.getAttribute("href")).toBe(
        trial ? `/trials/${nct}/` : `https://clinicaltrials.gov/study/${nct}`,
      );
      const key = !trial ? "none" : trial.rules === null ? "whole" : trial.explained ? "words" : "rules";
      expect(have, nct).toBe(say(`have-${key}`));
    }
    expect(told.size).toBe(4);
  });

  it("at 18 and over, keeps the trials only for adults in a closed list of their own", async () => {
    const adult = structuredClone(returned("cancer-ewing")[0]!) as Served & {
      protocolSection: { eligibilityModule: { minimumAge: string; maximumAge?: string } };
    };
    adult.protocolSection.identificationModule.nctId = "NCT99999998";
    adult.protocolSection.eligibilityModule = { minimumAge: "18 Years" };
    const answer: Answer = ({ pathname }) =>
      reply(pathname.endsWith("/version") ? VERSION : list([...returned("cancer-ewing"), adult]));
    expect(adultsOnly(readStudy(adult))).toBe(true);
    await open(answer);
    await search("ewing", "19");
    expect(linked("[data-fold=adults]")).toEqual(["NCT99999998"]);
    expect(linked("#results").filter((nct) => nct === "NCT99999998")).toHaveLength(1);
    expect($<HTMLDetailsElement>("[data-fold=adults]").open).toBe(false);
    expect(words("[data-fold=adults] li")).toContain(say("have-adults"));
    expect(words("#results > .lead")).toContain(say("found-adults-one"));
    await open(answer);
    await search("ewing", "17");
    expect(document.querySelector("[data-fold=adults]")).toBeNull();
    expect(linked("[data-fold=aside]")).toContain("NCT99999998");
  });

  it("asks for the wider group only when it is opened, and lists none that names the cancer", async () => {
    await open(usual("all"));
    await search("all", "4", "Ohio");
    expect(asked).toHaveBeenCalledTimes(2);
    await unfold("wide");
    expect(asked).toHaveBeenCalledTimes(3);
    const cancer = finder.cancers.cancers.find(({ id }) => id === "all")!;
    const group = finder.cancers.groups.find(({ id }) => id === "blood")!;
    const right = returned("group-blood")
      .map(readStudy)
      .filter((s) => !names(s, cancer) && namesGroup(s, group) && takesAge(s, 4) && s.places.length > 0);
    expect(right.length).toBeGreaterThan(10);
    expect(linked("[data-fold=wide]").sort()).toEqual(right.map((s) => s.nct).sort());
    await unfold("wide");
    expect(asked).toHaveBeenCalledTimes(3);
  });

  it("says of each trial what its title, or its rules, say of new or returned cancer, and moves none of them", async () => {
    await open(usual("nb"));
    await search("nb", "6", "Kansas");
    expect($("#results").textContent).toContain(say("stage-lead"));
    const rowOf = (nct: string) =>
      [...document.querySelectorAll<HTMLElement>("#results .found > li")].find(
        (row) => row.querySelector(".title a")!.getAttribute("href") === finderPath(nct),
      )!;
    const lineOf = (nct: string) => rowOf(nct).querySelector(".stage")?.textContent;
    expect(lineOf("NCT06465199")).toBe(
      say("row-stage-full", { words: "\u201crelapsed\u201d and \u201crefractory\u201d" }),
    );
    const byRules = finder.trials.filter(
      ({ study, stage }) => stage.length > 0 && titleSays(study).words.length === 0 && rowOf(study.nct),
    );
    expect(byRules.length).toBeGreaterThan(3);
    for (const { study } of byRules) {
      const link = rowOf(study.nct).querySelector(".stage a")!;
      expect(link.getAttribute("href")).toBe(`${finderPath(study.nct)}#${STAGE_ID}`);
      expect(link.getAttribute("aria-label")).toBe(`${link.textContent}: ${study.title}`);
    }
    const [here] = [...document.querySelectorAll("#results .found")];
    const order = [...here!.querySelectorAll(".title a")].map((a) => a.getAttribute("href")!);
    expect(order).toEqual([...order].sort());
  });

  it("reads the titles of a trial it has no page for, and says nothing of its rules", async () => {
    const made = (nct: string, briefTitle: string) => {
      const record = structuredClone(returned("cancer-nb")[0]!);
      record.protocolSection.identificationModule = { nctId: nct, briefTitle };
      return record;
    };
    const studies = [
      made("NCT99999991", "Drug A for Recurrent Neuroblastoma"),
      made("NCT99999992", "Drug B for Neuroblastoma"),
    ];
    await open(({ pathname }) => reply(pathname.endsWith("/version") ? VERSION : list(studies)));
    await search("nb", "6");
    const rows = [...document.querySelectorAll("#results .found > li")];
    expect(rows.map((row) => row.querySelector(".stage")?.textContent)).toEqual([
      say("row-stage-title", { words: "\u201crecurrent\u201d" }),
      undefined,
    ]);
  });

  it("says when no trial has a place in the state, and when none passes at all", async () => {
    await open(usual("ppb"));
    await search("ppb", "3", "Wyoming");
    expect($("#results").textContent).toContain(say("place-none", { state: "Wyoming" }));
    const far = { ...returned("cancer-all")[0]! };
    await open(({ pathname }) => reply(pathname.endsWith("/version") ? VERSION : list([far])));
    await search("ppb", "3", "Wyoming");
    expect(words("#results h2")).toBe(say("found-heading-none"));
    expect(words("#results > .lead")).toBe(say("found-none", { ages: say("found-ages", { age: "3" }) }));
    expect(linked("[data-fold=aside]")).toHaveLength(1);
    expect(document.querySelector("[data-fold=wide]")).not.toBeNull();
    expect($("#results").textContent).not.toContain(say("found-not-advice"));
  });

  it("sends a family in another country to the list of every country, above the trials", async () => {
    await open(usual("osteo"));
    await search("osteo", "11", "abroad");
    const text = $("#results").textContent!;
    expect(text.indexOf(say("found-abroad"))).toBeGreaterThan(0);
    expect(text.indexOf(say("found-abroad"))).toBeLessThan(text.indexOf("Across the United States"));
    const [every] = [...document.querySelectorAll<HTMLAnchorElement>("#results .lead a")];
    expect(every!.href).not.toContain("locn");
    expect(new URL(every!.href).searchParams.get("cond")).toBe("osteosarcoma");
  });

  it("moves the reader to the results at once, before the answer has come", async () => {
    await open(() => new Promise(() => {}));
    $<HTMLSelectElement>("#cancer").value = "nb";
    $<HTMLSelectElement>("#age").value = "4";
    $("#finder button").focus();
    $("#finder").dispatchEvent(new Event("submit", { cancelable: true }));
    expect(words("#results h2")).toBe(say("found-asking-heading"));
    expect(document.activeElement!.id).toBe("results-h");
  });

  it("something else, or not sure: asks nobody, and says whom to call", async () => {
    await open(usual("all"));
    await search("other", "4");
    expect(asked).not.toHaveBeenCalled();
    expect(words("#results h2")).toBe(say("other-heading"));
    const links = [...document.querySelectorAll("#results a")].map((a) => a.getAttribute("href"));
    expect(links[0]).toBe(NCI.dial);
    expect(links[1]).toContain("https://clinicaltrials.gov/search?cond=childhood+cancer");
  });

  it("has no axe violations, with every list open", async () => {
    await open(usual("ewing", "group-bone-soft"));
    await search("ewing", "19", "Texas");
    await unfold("wide");
    for (const box of document.querySelectorAll("details")) box.open = true;
    const page = HTML.replace(/<body>[\s\S]*<\/body>/, () => `<body>${document.body.innerHTML}</body>`);
    expect(await axeFaults(page)).toEqual([]);
  });
});

describe("when something goes wrong", () => {
  const studies = returned("cancer-nb");
  const page =
    (body: unknown): Answer =>
    ({ pathname }) =>
      reply(pathname.endsWith("/version") ? VERSION : body);

  it.each<[string, Answer]>([
    ["no network", () => Promise.reject(new TypeError("Failed to fetch"))],
    ["a 500", () => reply({}, 500)],
    ["a 429", () => reply({}, 429)],
    ["a web page instead of data", () => new Response("<!doctype html><p>Down</p>", { status: 200 })],
    ["zero trials", page(list([]))],
    ["no list", page({ totalCount: 3 })],
    ["fewer trials than it counts", page({ totalCount: studies.length + 1, studies })],
    ["no count", page({ studies })],
    ["a page that comes again and again", page(list(studies, { nextPageToken: "again" }))],
    ["a record with no number", page(list([...studies, { protocolSection: {} }]))],
    ["no date", ({ pathname }) => reply(pathname.endsWith("/version") ? {} : list(studies))],
  ])("%s: says the list didn't load, and leaves three ways on", async (_name, answer) => {
    await open(answer);
    await search("nb", "4", "Ohio");
    expect(words("#results h2")).toBe(say("trouble-heading"));
    expect(document.activeElement!.id).toBe("results-h");
    expect(document.querySelector("#results .found")).toBeNull();
    const links = [...document.querySelectorAll("#results a")].map((a) => a.getAttribute("href"));
    expect(links[0]).toBe(
      "https://clinicaltrials.gov/search?cond=neuroblastoma&locn=United+States&aggFilters=status%3Arec%2Cages%3Achild",
    );
    expect(links).toContain(NCI.dial);
    asked.mockImplementation(async (address) => usual("nb")(new URL(String(address))));
    $("#results .trouble button").click();
    await settled();
    expect(document.querySelectorAll("#results .found > li").length).toBeGreaterThan(20);
  });

  it("gives up on an answer that takes more than 15 seconds", async () => {
    vi.useFakeTimers({ toFake: ["setTimeout", "clearTimeout"] });
    try {
      await open(() => new Promise(() => {}));
      asked.mockImplementation(
        (_address, options) =>
          new Promise((_answer, refuse) =>
            options!.signal!.addEventListener("abort", () => refuse(new DOMException("", "AbortError"))),
          ),
      );
      $<HTMLSelectElement>("#cancer").value = "nb";
      $<HTMLSelectElement>("#age").value = "4";
      $("#finder").dispatchEvent(new Event("submit", { cancelable: true }));
      await vi.advanceTimersByTimeAsync(14_900);
      expect(waiting()).toBe(true);
      await vi.advanceTimersByTimeAsync(200);
      expect(words("#results h2")).toBe(say("trouble-heading"));
    } finally {
      vi.useRealTimers();
    }
  });

  it("follows every page of an answer, and counts a trial that comes twice once", async () => {
    await open(({ pathname, searchParams }) => {
      if (pathname.endsWith("/version")) return reply(VERSION);
      return searchParams.get("pageToken") === "two"
        ? reply({ studies: studies.slice(9) })
        : reply({ totalCount: studies.length, studies: studies.slice(0, 10), nextPageToken: "two" });
    });
    await search("nb", "4");
    const all = [...linked("#results .found"), ...linked("[data-fold=aside]")];
    expect(all.sort()).toEqual(studies.map(nctOf).sort());
  });

  it("names a trial whose record it can't read, and still lists the others", async () => {
    const odd = structuredClone(studies[0]!);
    odd.protocolSection["eligibilityModule"] = { minimumAge: "Two Years" };
    await open(page(list([odd, ...studies.slice(1)])));
    await search("nb", "4");
    expect(linked("[data-fold=aside]")).toContain(nctOf(odd));
    expect($("[data-fold=aside]").textContent).toContain(say("set-aside-unread", { count: "1" }));
    expect(linked("#results .found").length).toBeGreaterThan(20);
  });

  it("puts a trial's own words in as text, whatever they are", async () => {
    const hostile = structuredClone(studies[0]!);
    const title = "Neuroblastoma <img src=x onerror=alert(1)><script>alert(1)</script>";
    hostile.protocolSection.identificationModule.briefTitle = title;
    await open(page(list([hostile])));
    await search("nb", "4");
    expect($("#results").textContent).toContain(title);
    expect(document.querySelector("#results img, #results script")).toBeNull();
  });

  it("a wider list that doesn't load says so in its place, and the first list stays", async () => {
    let down = true;
    await open((address) => {
      const wide = address.searchParams.get("query.cond")?.startsWith("solid");
      return wide && down ? reply({}, 503) : usual("nb", "group-solid")(address);
    });
    await search("nb", "4");
    const before = linked("#results > .found").length;
    await unfold("wide");
    expect(words("[data-fold=wide] .trouble")).toContain(say("trouble-words"));
    expect(linked("#results > .found")).toHaveLength(before);
    down = false;
    $("[data-fold=wide] .trouble button").click();
    await settled();
    expect(linked("[data-fold=wide]").length).toBeGreaterThan(0);
  });
});

describe("going back and forth", () => {
  const CHOSEN = { cancer: "all", age: "4", state: "Missouri" };

  it("keeps the choices in the tab's history: a search, then its results", async () => {
    const replaced = vi.spyOn(history, "replaceState");
    const pushed = vi.spyOn(history, "pushState");
    await open(usual("all"));
    replaced.mockClear();
    await search("all", "4", "Missouri");
    expect(replaced.mock.calls).toEqual([[{ ...CHOSEN, view: "search" }, ""]]);
    expect(pushed.mock.calls).toEqual([[{ ...CHOSEN, view: "results" }, ""]]);
  });

  it("Back from the results is the search, with the choices still made", async () => {
    await open(usual("all"));
    await search("all", "4", "Missouri");
    back({ ...CHOSEN, view: "search" });
    expect(document.body.classList.contains("showing")).toBe(false);
    expect($("#results").hidden && $(".band").hidden).toBe(true);
    expect($<HTMLSelectElement>("#state").value).toBe("Missouri");
    expect(document.activeElement!.id).toBe("cancer");
  });

  it("Back from a trial asks again, and puts the reader where they were, with the same lists open", async () => {
    await open(usual("all"));
    await search("all", "4", "Missouri");
    await unfold("wide");
    await unfold("wide-others");
    const link = [...document.querySelectorAll<HTMLAnchorElement>("[data-fold=wide-others] a")].at(-1)!;
    link.focus();
    Object.defineProperty(window, "scrollY", { value: 1234, configurable: true });
    window.dispatchEvent(new Event("pagehide"));
    const kept = history.state as { at: string };
    expect(kept).toMatchObject({ ...CHOSEN, view: "results", y: 1234, open: ["wide", "wide-others"] });

    await open(usual("all"), kept);
    await vi.waitFor(() => expect(window.scrollTo).toHaveBeenLastCalledWith(0, 1234));
    expect($<HTMLDetailsElement>("[data-fold=wide-others]").open).toBe(true);
    expect($<HTMLDetailsElement>("[data-fold=others]").open).toBe(false);
    expect(document.activeElement!.getAttribute("href")).toBe(link.getAttribute("href"));
    expect($<HTMLSelectElement>("#cancer").value).toBe("all");
  });

  it("a link in the header to a part of this page leaves the results for it", async () => {
    await open(usual("all"));
    await search("all", "4");
    back(null, "#stories");
    expect(document.body.classList.contains("showing")).toBe(false);
    expect(vi.mocked(Element.prototype.scrollIntoView).mock.contexts.at(-1)).toBe($("#stories"));
  });

  it("Skip to content means the results while they are showing, and does not leave them", async () => {
    await open(usual("all"));
    await search("all", "4");
    $(".band button").focus();
    const press = new MouseEvent("click", { cancelable: true, bubbles: true });
    $(".skip").dispatchEvent(press);
    expect(press.defaultPrevented).toBe(true);
    expect(document.activeElement!.id).toBe("results-h");
  });

  it("forgets a search that was changed before its answer came", async () => {
    let answer: (reply: Response) => void = () => {};
    await open(({ pathname }) =>
      pathname.endsWith("/version") ? reply(VERSION) : new Promise((done) => (answer = done)),
    );
    $<HTMLSelectElement>("#cancer").value = "all";
    $<HTMLSelectElement>("#age").value = "4";
    $("#finder").dispatchEvent(new Event("submit", { cancelable: true }));
    back({ ...CHOSEN, state: "", view: "search" });
    answer(reply(list(returned("cancer-all"))));
    await new Promise((done) => setTimeout(done, 20));
    expect($("#results").childElementCount).toBe(0);
    expect(document.body.classList.contains("showing")).toBe(false);
  });

  it("ignores a history it did not write", async () => {
    for (const state of [5, "x", {}, { view: "results", cancer: "gone", age: "4", state: "" }]) {
      await open(usual("all"), state);
      expect(asked).not.toHaveBeenCalled();
      expect(document.body.classList.contains("showing")).toBe(false);
    }
  });
});
