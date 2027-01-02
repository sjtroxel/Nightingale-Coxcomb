// The results page (Phase 6 Part B IMPLEMENTATION doc sections 5 and 8), as finished HTML and against the files themselves.
import { readFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";
import { copy, entriesOf } from "../copy";
import { formatCount, formatPercent } from "../format";
import { SETUPS, UNUSABLE, loadResults } from "./read/results";
import { renderSite } from "./render";
import { ABOUT, FIND_LINK, HELP, HOME, RESULTS, SITE_METHODS, STORIES, storyPath } from "./routes";
import { sayFrom } from "./words";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../../..");
const pages = new Map(
  renderSite({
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
  }).map(({ path, html }) => [path, new DOMParser().parseFromString(html, "text/html")]),
);
const page = pages.get(RESULTS)!.querySelector("main")!;
const results = loadResults(ROOT);
const tell = sayFrom(copy, "results");
const { scored } = results;
const text = (element: Element | null | undefined) =>
  (element?.textContent ?? "").replace(/\s+/g, " ").trim();
const words = entriesOf(copy, "results");
const counts = (of: (id: (typeof SETUPS)[number]) => number) => SETUPS.map(of);

describe("the words of the results page", () => {
  // Names, and nothing else, may hold a digit. Everything else is a slot, so no number can drift from its file.
  const NAMES = /Claude (?:Opus|Sonnet|Haiku) 5\.5|GPT-4|Qwen3\.5-4B/g;

  it("hold no number that was typed in", () => {
    for (const { key, text: one } of words)
      expect(one.replace(NAMES, "").replace(/\{\w+\}/g, ""), key).not.toMatch(/\d/);
  });

  // The doc's section 5: what no sentence here says.
  it.each([
    ["a winner", /\b(?:better|worse) than (?!that\b)|\bbeats?\b|\bwins?\b|\bbest\b|\bworst\b/i],
    ["that two are the same", /\bas good as\b|\bequal(?:s|ly)?\b|\bnearly as good\b/i],
    ["a number made small", /\b(?:only|just)\s+\{/i],
    ["a ratio of two scores", /\btimes as (?:accurate|good)\b|\bof Claude's score\b/i],
    ["an accuracy of nothing in particular", /\baccura(?:te|cy)\b/i],
  ])("never say %s", (_name, pattern) => {
    for (const { key, text: one } of words) expect(one, key).not.toMatch(pattern);
  });

  it("are all on the page, or the page would not need them", () => {
    const source = readFileSync(join(ROOT, "web/src/site/pages/ResultsPage.tsx"), "utf8");
    const made = [/^(?:name|about)-/, /^P[123]-(?:q|a)$/, /^col-/, /^source-/, /^(?:title|description)$/];
    for (const { key } of words)
      expect(source.includes(`"${key}"`) || made.some((one) => one.test(key)), key).toBe(true);
  });
});

describe("the figures", () => {
  it("show each share with its count and its interval in the same block", () => {
    const blocks = [...page.querySelectorAll("[data-share]")];
    expect(blocks).toHaveLength(5 + 1 + 3 + 1 + 1);
    for (const block of blocks) {
      expect(text(block)).toMatch(/\d+ of \d+|\d+ against \d+ of \d+/);
      expect(text(block)).toMatch(/\d+(?:\.\d)?% interval \S+ to \S+/);
    }
  });

  it("have no percent in a sentence of any other block but those that name the chart's own marks", () => {
    const others = [...page.querySelectorAll("p, li")].filter(
      (one) => /%/.test(text(one)) && one.closest("[data-share]") === null,
    );
    expect(others.map(text)).toEqual([tell("key-band", { from: "50%", to: "95%" })]);
  });

  it("show the five setups in the fixed order, each with its own count, share and interval", () => {
    const rows = [...page.querySelectorAll(".scores li")];
    expect(rows).toHaveLength(5);
    rows.forEach((row, index) => {
      const { accuracy } = scored[SETUPS[index]!];
      expect(text(row)).toContain(tell(`name-${SETUPS[index]!}`));
      expect(text(row)).toContain(formatPercent(accuracy.value));
      expect(text(row)).toContain(`${accuracy.count} of 959`);
      expect(text(row)).toContain(
        `${formatPercent(accuracy.interval.low)} to ${formatPercent(accuracy.interval.high)}`,
      );
    });
  });

  it("draw each dot and interval where the axis says they are", () => {
    const at = (element: Element, name: string) => Number.parseFloat(element.getAttribute(name)!);
    const ticks = [...page.querySelectorAll(".scores-scale text[text-anchor=middle]")].filter((one) =>
      /^\d+%$/.test(text(one)),
    );
    const [first, last] = [ticks[0]!, ticks.at(-1)!];
    const scale = (share: number) =>
      at(first, "x") +
      ((share * 100 - Number.parseInt(text(first))) /
        (Number.parseInt(text(last)) - Number.parseInt(text(first)))) *
        (at(last, "x") - at(first, "x"));
    [...page.querySelectorAll(".scores li")].forEach((row, index) => {
      const { value, interval } = scored[SETUPS[index]!].accuracy;
      expect(at(row.querySelector(".dot")!, "cx")).toBeCloseTo(scale(value), 1);
      expect(at(row.querySelector(".range")!, "x1")).toBeCloseTo(scale(interval.low), 1);
      expect(at(row.querySelector(".range")!, "x2")).toBeCloseTo(scale(interval.high), 1);
      expect(at(row.querySelector(".floor")!, "x1")).toBeCloseTo(scale(results.floor.value), 1);
    });
  });

  it("ask the three questions at the same size, each in the rule's own words and on its own side of the line", () => {
    const questions = [...page.querySelectorAll(".question")];
    expect(questions.map((one) => one.querySelector("h3")!.id)).toEqual(["P1", "P2", "P3"]);
    questions.forEach((one, index) => {
      const primary = results.primaries[index]!;
      expect(text(one)).toContain(`The two are ${primary.wording}.`);
      const dot = Number.parseFloat(one.querySelector(".dot")!.getAttribute("cx")!);
      expect(Math.sign(dot - 50)).toBe(Math.sign(primary.value));
      expect(text(one.querySelector("[data-share]"))).toContain(
        primary.value < 0 ? "points less often" : "points more often",
      );
    });
  });

  it("give a screen reader every table as one, with a name for each column", () => {
    const tables = [...page.querySelectorAll("table")];
    expect(tables).toHaveLength(5);
    for (const table of tables) {
      const columns = [...table.querySelectorAll("thead th")].map(text);
      for (const row of table.querySelectorAll("tbody tr")) {
        expect(row.querySelectorAll("th, td")).toHaveLength(columns.length);
        expect([...row.querySelectorAll("td")].map((cell) => cell.getAttribute("data-column"))).toEqual(
          columns.slice(1),
        );
        for (const cell of row.querySelectorAll("th, td")) expect(text(cell)).not.toBe("");
      }
    }
  });
});

// The sentences that compare are words, and the words are true only while the files say so.
describe("each sentence that says how the setups compare is still so", () => {
  it("about the line that always gives the same answer", () => {
    expect(scored["open-base"].accuracy.value).toBeLessThanOrEqual(results.floor.value);
    for (const id of SETUPS.slice(0, 4))
      expect(scored[id].accuracy.value).toBeGreaterThan(results.floor.value);
  });

  it("about answers cut off, the gain and the teacher", () => {
    const [base, fine] = [scored["open-base"], scored["open-fine-tuned"]];
    const gain = fine.accuracy.count - base.accuracy.count;
    expect(base.wrongLabel.count - fine.wrongLabel.count + base.unusableCount - fine.unusableCount).toBe(
      gain,
    );
    expect(base.unusable["cut off"].count).toBeLessThan(10);
    expect(scored["claude-haiku-5-5"].unusable["cut off"].count).toBeLessThan(10);
    expect(scored.teacher.accuracy.count).toBe(fine.accuracy.count);
  });

  it("about Haiku's five runs: a spread nearly as wide as the difference, and not wider", () => {
    const difference = results.primaries[2]!.value;
    expect(results.haikuRange / difference).toBeGreaterThan(0.75);
    expect(results.haikuRange / difference).toBeLessThan(1);
  });

  it("about saying there isn't enough to go on", () => {
    const found = counts((id) => scored[id].notEnough.count);
    const wrong = counts((id) => scored[id].notEnoughSaid - scored[id].notEnough.count);
    expect(Math.max(...found)).toBe(scored["open-base"].notEnough.count);
    expect(Math.max(...wrong)).toBe(wrong[SETUPS.indexOf("open-base")]);
    expect(Math.min(...found)).toBe(scored["open-fine-tuned"].notEnough.count);
    for (const one of found) expect(one).toBeLessThan(0.65 * scored["open-base"].notEnough.of);
  });

  it("about rules that keep the patient out", () => {
    const { keptOutFound, keptOutRight } = scored["open-base"];
    expect(keptOutFound.count * 2).toBeLessThan(keptOutFound.of);
    expect(keptOutRight.of).toBeLessThan(2 * keptOutFound.of);
    for (const id of SETUPS.slice(0, 4)) {
      const { keptOutRight: right } = scored[id];
      expect(right.of, id).toBeGreaterThan(2 * keptOutFound.of);
      expect(right.count * 2, id).toBeLessThan(right.of);
    }
  });

  it("about answers that could not be used: none refused, none without a reply, and every other kind in the table", () => {
    for (const id of SETUPS) {
      expect(scored[id].unusable.refused.count + scored[id].unusable["no reply"].count).toBe(0);
    }
    const shown = [...page.querySelectorAll('table[aria-labelledby="unusable"] thead th')].map(text);
    expect(shown).toHaveLength(2 + UNUSABLE.length - 2);
  });

  it("about cost, thinking and GPT-4", () => {
    for (const id of SETUPS.slice(0, 3)) {
      const { batchPer1000, standardPer1000 } = scored[id].cost!;
      expect(standardPer1000 / batchPer1000).toBeCloseTo(2, 6);
    }
    expect(results.tokens["claude-sonnet-5-5"].thinking!.mean).toBeLessThan(10);
    for (const id of SETUPS)
      expect(scored["gpt-4"].accuracy.value).toBeGreaterThan(scored[id].accuracy.value);
  });
});

describe("what the page must say", () => {
  it("has a place for each of its lines in the doc's section 10, and no place for a line that is not there", () => {
    const doc = readFileSync(join(ROOT, "docs/phases/phase-6-site-part-b-IMPLEMENTATION.md"), "utf8");
    const owed = [...doc.matchAll(/^\| (R\d+) \|/gm)].map((match) => match[1]!);
    expect(owed).toHaveLength(10);
    const said = [...page.querySelectorAll("[data-says]")].flatMap((one) =>
      one.getAttribute("data-says")!.split(" "),
    );
    expect([...new Set(said)].sort()).toEqual([...owed].sort());
  });

  it("never gives GPT-4's figure without its caveat in the same block, on any page", () => {
    const { count, value } = scored["gpt-4"].accuracy;
    const figure = new RegExp(`${formatCount(count)}|${formatPercent(value).replace(".", "\\.")}`);
    let found = 0;
    for (const [path, doc] of pages) {
      if (path.includes("NCT")) continue;
      for (const block of doc.querySelectorAll("main p, main li, main td")) {
        if (!figure.test(text(block))) continue;
        found += 1;
        expect(text(block), path).toContain("with GPT-4\u2019s in front of them");
      }
    }
    expect(found).toBe(1);
    expect(page.querySelector(".scores")!.textContent).not.toContain("GPT-4");
  });

  it("says in its first lines who the patients are, children among them, and shows the way back", () => {
    const [heading, opening, childhood, back, child, notice] = [...page.children];
    expect(heading!.tagName).toBe("H1");
    expect(text(opening)).toContain("written description of a patient");
    // Found 2027-01-02: the page had said that every one was an adult.
    expect(text(childhood)).toContain("This site is about childhood cancer, and this test is not.");
    expect(text(childhood)).toContain(`Nine of its ${results.patients} patients are children`);
    expect(text(back)).toContain("None of the descriptions is anyone\u2019s medical record");
    expect(back!.querySelector("a")!.getAttribute("href")).toBe(SITE_METHODS);
    expect(child!.querySelector("a")!.getAttribute("href")).toBe(FIND_LINK);
    expect(notice!.className).toBe("notice");
  });

  it("is one link from every page, in the footer, and not in the header", () => {
    for (const path of [HOME, HELP, ABOUT, storyPath(STORIES[0]!.slug)]) {
      const doc = pages.get(path)!;
      expect(doc.querySelector(`footer a[href="${RESULTS}"]`), path).not.toBeNull();
      expect(doc.querySelector(`header a[href="${RESULTS}"]`), path).toBeNull();
    }
  });
});
