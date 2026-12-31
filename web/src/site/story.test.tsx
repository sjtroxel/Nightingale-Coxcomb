// The story pages against the files they are made from (Phase 6 Part A IMPLEMENTATION doc sections 6.2 and 14.1). What a
// page should hold is worked out here from the JSON on disk, not through the readers or story.ts, so a fault in either shows up.
import { readFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";
import { DRAWINGS } from "./drawings";
import type { Sample, Selection } from "./read/selection";
import { renderSite } from "./render";
import { HELP, STORIES, storyPath, trialPath } from "./routes";
import { SAMPLED, TELLINGS, asShown, liveSearch, paragraphsOf, trialsOf } from "./story";
import { curly, sayFrom, typeset } from "./words";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../../..");

interface RawSite {
  city: string;
  facility: string;
  state: string;
  status: string;
}
interface RawStudy {
  brief_title: string;
  nct_id: string;
  passed: boolean;
  reasons: { rule: number; words: string }[];
  us_sites: RawSite[];
}

const json = (path: string) => JSON.parse(readFileSync(join(ROOT, path), "utf8")) as unknown;
const pages = new Map(
  renderSite({
    root: ROOT,
    build: { commit: "0".repeat(40), dirty: false },
    assets: {
      stylesheet: "/assets/s.css",
      printStylesheet: "/assets/print.css",
      script: "/assets/m.js",
      pageScript: "/assets/p.js",
      finderScript: "/f.js",
      situationScript: "/situation.js",
      searchScript: "/search.js",
      fonts: [],
    },
  }).map(({ path, html }) => [path, html]),
);
const say = sayFrom();
const squashed = (text: string | null | undefined) => (text ?? "").replace(/\s+/g, " ").trim();

const stories = STORIES.map((page) => {
  const selection = json(`demo/selection/${page.id}.json`) as { studies: RawStudy[] };
  const doc = new DOMParser().parseFromString(pages.get(storyPath(page.slug))!, "text/html");
  return {
    ...page,
    doc,
    main: doc.querySelector("main")!,
    told: json(`demo/stories/${page.id}/story-v1.json`) as { sentences: string[]; text: string },
    studies: selection.studies,
    sampled: (json(`demo/sample/${page.id}.json`) as { sampled: string[] }).sampled,
  };
});

describe.each(stories)("$name's page", ({ id, name, age, slug, doc, main, told, studies, sampled }) => {
  const drawn = [...main.querySelectorAll(".drawn-trials > li")];
  const groups = [...main.querySelectorAll(".set-aside details")];
  const aside = studies.filter((study) => !study.passed);

  it("tells the whole frozen story, word for word but for the name in three places, and says it is made up", () => {
    const paragraphs = [...main.querySelectorAll(".letter p")].map((p) => p.textContent);
    expect(paragraphs.length).toBeGreaterThan(3);
    const shown = paragraphs.join(" ").split(" ");
    // The one contraction a name undoes: "She's in the first phase" is "Nora is in the first phase" (his).
    const frozen = typeset(told.sentences.join(" "))
      .replace("She\u2019s in the first phase", "She is in the first phase")
      .split(" ");
    expect(shown).toHaveLength(frozen.length);
    const changed = shown.flatMap((word, index) => (word === frozen[index] ? [] : [[frozen[index]!, word]]));
    expect(changed).toHaveLength(3);
    for (const [was, now] of changed as [string, string][]) {
      // "Her" is "Nora's"; "she" and "him" are "Nora" and "Sam".
      const owned = /^(?:her|his)$/i.test(was);
      expect(was).toMatch(/^(?:she|he|him\.|her|his)$/i);
      expect(now.replace(".", "")).toBe(owned ? `${name}\u2019s` : name);
    }
    expect(main.querySelector(".made")!.textContent).toBe(say("made-up-story"));
    expect(main.querySelector("h1")!.textContent).toBe(`${name}, ${age}`);
    expect(squashed(main.textContent)).toContain(`${name} is not a real child.`);
    expect(main.querySelector(".letter")!.closest("details")).toBeNull();
  });

  it("shows the child's drawing, and the other three as the way to the other stories", () => {
    const names = [...main.querySelectorAll("svg.crayon")].map((svg) => svg.getAttribute("aria-label"));
    const others = STORIES.filter((other) => other.id !== id);
    expect(names).toEqual([id, ...others.map((other) => other.id)].map((each) => DRAWINGS[each].alt));
    expect([...main.querySelectorAll(".others a")].map((a) => a.getAttribute("href"))).toEqual(
      others.map((other) => storyPath(other.slug)),
    );
    const frames = [...main.querySelectorAll(".drawn")].map((frame) => frame.className);
    expect(new Set(frames).size).toBe(4);
  });

  it("puts the live search before any trial of ours, for this cancer and recruiting studies only", () => {
    const outside = [...main.querySelectorAll("a")].map((a) => a.getAttribute("href")!);
    const live = outside.findIndex((href) => href.startsWith("https://clinicaltrials.gov/search?"));
    expect(live).toBe(0);
    const url = new URL(outside[live]!);
    expect(url.searchParams.get("cond")).toBe(TELLINGS[id].cancer);
    expect(url.searchParams.get("aggFilters")).toBe("status:rec");
    // The rule's own set-aside reasons name the cancer too.
    const named = aside.flatMap((study) => study.reasons).filter((r) => r.rule === 2);
    for (const { words } of named)
      expect(words).toBe(`it doesn't name ${TELLINGS[id].cancer} in its title, conditions or keywords`);
  });

  it("lists the eight drawn trials whole, in the order of their numbers, each linked to its page", () => {
    expect(sampled).toHaveLength(8);
    expect(drawn.map((li) => li.querySelector("h3 + p")!.textContent)).toEqual([...sampled].sort());
    drawn.forEach((li, index) => {
      const study = studies.find((each) => each.nct_id === [...sampled].sort()[index])!;
      const link = li.querySelector("h3 a")!;
      expect(link.textContent).toBe(study.brief_title);
      expect(link.getAttribute("href")).toBe(trialPath(slug, study.nct_id));
    });
  });

  it("names every place that was recruiting, and counts the rest", () => {
    for (const li of drawn) {
      const study = studies.find((each) => each.nct_id === li.querySelector("h3 + p")!.textContent)!;
      const open = study.us_sites.filter((site) => site.status === "RECRUITING");
      const rest = study.us_sites.length - open.length;
      if (open.length === 1) {
        const { facility, city, state } = open[0]!;
        expect(li.querySelector("p[data-quoted]")!.textContent).toBe(curly(`${facility}, ${city}, ${state}`));
        expect(li.querySelector("details")).toBeNull();
      } else {
        const listed = [...li.querySelectorAll(".states > li")].flatMap((state) =>
          [...state.querySelectorAll("li")].map(
            (place) => `${state.querySelector("strong")!.textContent}: ${place.textContent}`,
          ),
        );
        expect([...listed].sort()).toEqual(
          open.map(({ facility, city, state }) => curly(`${state}: ${facility}, ${city}`)).sort(),
        );
        expect(li.querySelector("summary")!.textContent).toBe(`${open.length} places in the United States`);
      }
      const others = squashed(li.textContent).match(/(\d+) more places? in the United States/);
      expect(others === null ? 0 : Number(others[1]), study.nct_id).toBe(rest);
    }
  });

  it("lists every trial set aside once, under its first reason, with all its reasons", () => {
    // A check that set nothing aside first has no group.
    const rules = [...new Set(aside.map((study) => study.reasons[0]!.rule))].sort();
    expect(groups).toHaveLength(rules.length);
    const found = groups.flatMap((group, index) => {
      const items = [...group.querySelectorAll("ul > li")];
      expect(group.querySelector(".count")!.textContent).toBe(String(items.length));
      return items.map((li) => ({
        nct: li.querySelector("a")!.getAttribute("href")!.replace("https://clinicaltrials.gov/study/", ""),
        title: li.querySelector("a")!.textContent,
        rule: rules[index],
        words: li.querySelector("p")!.textContent,
      }));
    });
    const wanted = aside.map((study) => ({
      nct: study.nct_id,
      title: study.brief_title,
      rule: study.reasons[0]!.rule,
      words: curly(study.reasons.map((reason) => reason.words).join("; ")),
    }));
    const byNumber = (a: { nct: string }, b: { nct: string }) => (a.nct < b.nct ? -1 : 1);
    expect(found.sort(byNumber)).toEqual(wanted.sort(byNumber));
  });

  it("accounts for every trial the search returned", () => {
    const words = squashed(main.textContent);
    const passed = studies.length - aside.length;
    expect(words).toContain(`These are 8 of the ${passed} recruiting trials`);
    expect(words).toContain(`The other ${passed - 8} are not on this page.`);
    expect(words).toContain(`The ${aside.length} trials set aside`);
    expect(words).toContain(`listed ${studies.length} recruiting trials that day`);
  });

  it("shows no label beside any trial", () => {
    const words = squashed(main.textContent).replaceAll("\u2019", "'");
    expect(words).not.toMatch(/stand in the way|seem to apply|story doesn't say/i);
    expect([...doc.querySelectorAll("main a")].map((a) => a.getAttribute("href"))).toContain(HELP);
  });
});

describe("what the page refuses", () => {
  const study = (nct: string, passed: boolean, rule = 1) => ({
    nct,
    briefTitle: nct,
    passed,
    reasons: passed ? [] : [{ rule, words: "x" }],
    usSites: [],
  });
  const ids = Array.from({ length: SAMPLED }, (_, index) => `NCT0000000${index}`);
  const made = (change: { sampled?: string[]; setAside?: number; passed?: number; rule?: number }) => {
    const studies = [...ids.map((nct) => study(nct, true)), study("NCT00000009", false, change.rule)];
    const counts = { fetched: 9, passed: 8, setAside: change.setAside ?? 1 };
    const selection = { storyId: "all", snapshotDate: "", counts, studies } as unknown as Selection;
    const sample: Sample = {
      storyId: "all",
      snapshotDate: "",
      passed: change.passed ?? 8,
      sampled: change.sampled ?? ids,
    };
    return () => trialsOf(selection, sample);
  };

  it("is a draw or a count that does not fit the list", () => {
    expect(made({})().groups).toHaveLength(1);
    expect(made({ sampled: ids.slice(1) })).toThrow("7 were drawn");
    expect(made({ sampled: [...ids].reverse() })).toThrow("order of their ID numbers");
    expect(made({ sampled: [...ids.slice(1), "NCT00000009"] })).toThrow("did not pass");
    expect(made({ setAside: 2 })).toThrow("counts do not agree");
    expect(made({ passed: 9 })).toThrow("counts do not agree");
    expect(made({ rule: 5 })).toThrow("no known reason");
  });

  it("is a paragraph break that would lose or repeat a sentence", () => {
    const story = { id: "all", version: "v1", text: "", sentences: ["A.", "B.", "C."] };
    expect(paragraphsOf(story, [0, 2])).toEqual(["A. B.", "C."]);
    for (const starts of [[1], [], [0, 2, 2], [0, 3]])
      expect(() => paragraphsOf(story, starts)).toThrow("do not fit");
  });

  it("is a name for a sentence that does not hold the words it replaces", () => {
    const story = { id: "all", version: "v1", text: "", sentences: Array.from({ length: 15 }, () => "A.") };
    expect(() => asShown("all", story)).toThrow("not the one a name goes in");
  });

  it("encodes the search the way he checked it", () => {
    expect(liveSearch("acute lymphoblastic leukemia")).toBe(
      "https://clinicaltrials.gov/search?cond=acute%20lymphoblastic%20leukemia&aggFilters=status:rec",
    );
  });
});
