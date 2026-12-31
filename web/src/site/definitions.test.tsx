// NCI's definitions, on the pages and in the file they come from (Phase 6 Part A IMPLEMENTATION doc section 7).
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";
import { CLINICAL_TRIAL, DEFINITIONS, RETRIEVED, addressOf, wordsIn } from "./definitions";
import { renderSite } from "./render";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../../..");
const trials = renderSite({
  root: ROOT,
  build: { commit: "0".repeat(40), dirty: false },
  assets: {
    stylesheet: "/s.css",
    printStylesheet: "/assets/print.css",
    script: "/m.js",
    pageScript: "/p.js",
    finderScript: "/f.js",
    situationScript: "/situation.js",
    searchScript: "/search.js",
    fonts: [],
  },
})
  .filter(({ path }) => path.includes("/NCT"))
  .map(({ path, html }) => ({ path, doc: new DOMParser().parseFromString(html, "text/html") }));
const found = (text: string) => wordsIn(text).map(({ term }) => term);

describe("the definitions file", () => {
  it("quotes whole opening sentences of NCI's entry, unchanged, each once", () => {
    expect(DEFINITIONS.length).toBeGreaterThan(25);
    expect(new Set(DEFINITIONS.map(({ slug }) => slug)).size).toBe(DEFINITIONS.length);
    expect(RETRIEVED).toMatch(/^2026-12-\d\d$/);
    for (const { slug, quote, full } of DEFINITIONS) {
      expect(full.startsWith(quote), slug).toBe(true);
      expect(quote, slug).toMatch(/\.$/);
      expect(quote, slug).not.toMatch(/\bU\.S\.$/);
      expect(full.slice(quote.length), slug).toMatch(/^$|^ [A-Z]/);
    }
  });

  it("leaves out what would frighten or puzzle a parent beside a rule", () => {
    for (const { slug, quote } of DEFINITIONS)
      expect(quote, slug).not.toMatch(/prognosis|addict|poison|life[- ]threatening|\bdeath|\bdie/i);
  });
});

describe("finding a word", () => {
  it("knows its forms and its short names", () => {
    expect(found("Relapsed or refractory disease")).toEqual(["relapse", "refractory"]);
    expect(found("ANC over 750, Hgb over 8, platelets over 50,000")).toEqual([
      "absolute neutrophil count",
      "hemoglobin",
      "platelet",
    ]);
    expect(found("Lansky score of 50 or more")).toEqual(["performance status"]);
    expect(found("prior autologous stem cell transplantation")).toEqual([
      "autologous",
      "stem cell transplant",
    ]);
  });

  it("does not take one thing for another", () => {
    expect(found("a solid organ transplant")).toEqual([]);
    expect(found("International Neuroblastoma Response Criteria")).toEqual([]);
    expect(found("a phase 2 study, phase II")).toEqual([]);
    expect(found("biopsychosocial distance")).toEqual([]);
  });
});

describe("on a trial page", () => {
  it("each word is explained once, with NCI's name and a link to the whole entry", () => {
    for (const { path, doc } of trials) {
      const quotes = [...doc.querySelectorAll(".words .word")];
      const links = quotes.map((word) => word.querySelector("a")!.getAttribute("href")!);
      expect(new Set(links).size, path).toBe(links.length);
      expect(links[0], path).toBe(addressOf(CLINICAL_TRIAL));
      for (const word of quotes) {
        const link = word.querySelector("a")!;
        const definition = DEFINITIONS.find((entry) => addressOf(entry) === link.getAttribute("href"))!;
        expect(word.querySelector("blockquote")!.textContent).toBe(definition.quote);
        expect(link.textContent).toBe(definition.term);
        expect(word.closest(".words")!.textContent).toContain("National Cancer Institute");
      }
    }
  });

  it("each defined word the cards use is explained, on the first open card that uses it", () => {
    for (const { path, doc } of trials) {
      const cards = [...doc.querySelectorAll(".card")];
      const open = cards.filter((card) => card.closest(".not-applying") === null);
      const order = [...open, ...cards.filter((card) => !open.includes(card))];
      // The words of a rule and its explanation; not the story, which every card repeats.
      const uses = order.map((card) =>
        found(
          [...card.querySelectorAll(".trial p, .means, .tells, .ask p:not(.ask-lead)")]
            .map((el) => el.textContent)
            .join("\n"),
        ),
      );
      const explained = order.map((card) =>
        [...card.querySelectorAll(".word a")].map((el) => el.textContent!),
      );
      const seen = new Set<string>();
      uses.forEach((terms, index) => {
        const fresh = terms.filter((term) => !seen.has(term));
        fresh.forEach((term) => seen.add(term));
        expect(explained[index]!.sort(), `${path} ${order[index]!.id}`).toEqual(fresh.sort());
      });
    }
  });
});
