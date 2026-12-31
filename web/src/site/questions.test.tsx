// The gathered questions (Phase 6 Part A IMPLEMENTATION doc section 8). What each page should hold is worked out from the record
// files as they are on disk, not through questions.ts.
import { readFileSync, readdirSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";
import { gatherQuestions } from "./questions";
import type { Line, TrialRecord } from "./read/records";
import { renderSite } from "./render";
import { STORIES, trialPath } from "./routes";
import { layOutTrial } from "./trial";
import { WAITING } from "./waiting";
import { sayFrom, typeset } from "./words";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../../..");

interface RawLine {
  position: number;
  list: "inclusion" | "exclusion";
  role: string;
  text: string;
  headings: number[];
  lead_ins: number[];
  shown: boolean;
  explanation: { ask: string } | null;
}
interface RawRecord {
  nct_id: string;
  story: { id: string };
  lines: RawLine[];
}

const say = sayFrom();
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
  }).map(({ path, html }) => [path, html]),
);
const squashed = (text: string | null | undefined) => (text ?? "").replace(/\s+/g, " ").trim();

const trials = readdirSync(join(ROOT, "demo/records"))
  .filter((name) => name.endsWith(".json"))
  .map((name) => {
    const raw = JSON.parse(readFileSync(join(ROOT, "demo/records", name), "utf8")) as RawRecord;
    const page = STORIES.find((story) => story.id === raw.story.id)!;
    const split = JSON.parse(readFileSync(join(ROOT, "demo/split", name), "utf8")) as {
      units: { position: number; text: string }[];
    };
    const counts = { inclusion: 0, exclusion: 0 };
    const lines = [...raw.lines]
      .sort((a, b) => a.position - b.position)
      .map((line) => ({ ...line, number: (counts[line.list] += 1) }));
    return {
      nct: raw.nct_id,
      name: page.name,
      lines,
      words: new Map(split.units.map((unit) => [unit.position, squashed(unit.text)])),
      doc: new DOMParser().parseFromString(pages.get(trialPath(page.slug, raw.nct_id))!, "text/html"),
    };
  });

/** Every pair of a rule and a question its card asks, as "list-number: words", from the record. */
function wanted({ nct, lines }: (typeof trials)[number]): string[] {
  const judged = lines.filter((line) => !["introduction", "note", "none"].includes(line.role));
  const silent = (list: string) => judged.filter((line) => line.list === list && !line.shown).length;
  return judged.flatMap((line) => {
    const id = `${line.list}-${line.number}`;
    const own = line.shown ? line.explanation!.ask : "";
    const waits = WAITING.some((rule) => rule.nct === nct && rule.position === line.position);
    return [
      ...(own === "" ? [] : [`${id}: ${typeset(own)}`]),
      ...(line.shown
        ? []
        : [`${id}: ${say(silent(line.list) === 1 ? "standing-question" : "standing-question-many")}`]),
      ...(waits ? [`${id}: ${say("waiting-question")}`] : []),
    ];
  });
}

const items = (doc: Document) => [...doc.querySelectorAll(".questions li")];
const asked = (item: Element) => squashed(item.querySelector("label span")!.textContent);
const links = (item: Element) =>
  [...item.querySelectorAll(".q-from a")].map((a) => a.getAttribute("href")!.slice(1));

describe("the gathered questions", () => {
  it("are the 599 of the records, and one for each list with rules that show no explanation", () => {
    const own = trials.flatMap((t) => t.lines.filter((l) => l.shown && l.explanation!.ask !== ""));
    expect(own).toHaveLength(599);
  });

  it.each(trials)(
    "$nct has every question its cards ask, with the rules it came from, and no other",
    (trial) => {
      const found = items(trial.doc).flatMap((item) => links(item).map((id) => `${id}: ${asked(item)}`));
      expect([...found].sort()).toEqual(wanted(trial).sort());
    },
  );

  it.each(trials)("$nct shows a question once in each list, in the trial's order", ({ doc }) => {
    for (const list of doc.querySelectorAll(".q-list")) {
      const own = [...list.querySelectorAll("li")];
      expect(new Set(own.map(asked)).size).toBe(own.length);
      const first = own
        .filter((item) => item.closest(".q-group")!.querySelector(".q-own") === null)
        .map((item) => Number(links(item)[0]!.split("-")[1]));
      expect(first).toEqual([...first].sort((a, b) => a - b));
      for (const item of own) {
        const numbers = links(item).map((id) => Number(id.split("-")[1]));
        expect(numbers).toEqual([...numbers].sort((a, b) => a - b));
      }
    }
  });

  it.each(trials)(
    "$nct prints each question's rules in the trial's own words, whole",
    ({ lines, words, doc }) => {
      const byId = new Map(lines.map((line) => [`${line.list}-${line.number}`, line]));
      for (const item of items(doc)) {
        const rules = [...item.querySelectorAll(".q-rule")];
        const from = links(item).map((id) => byId.get(id)!);
        expect(rules.map((rule) => squashed(rule.querySelector("blockquote")!.textContent))).toEqual(
          from.map((line) => squashed(line.text)),
        );
        expect(
          rules.map((rule) => [...rule.querySelectorAll("q")].map((q) => squashed(q.textContent))),
        ).toEqual(from.map((line) => line.lead_ins.map((position) => words.get(position))));
      }
    },
  );

  it.each(trials)("$nct puts each question under the trial's headings its rule stands under", (trial) => {
    const byId = new Map(trial.lines.map((line) => [`${line.list}-${line.number}`, line]));
    for (const item of items(trial.doc)) {
      const group = item.closest(".q-group")!;
      if (group.querySelector(".q-own") !== null) continue;
      const above = byId.get(links(item)[0]!)!.headings.map((position) => trial.words.get(position));
      const shown = [...group.querySelectorAll("h4 span")].map((span) => squashed(span.textContent));
      // A rule back under no heading, after some, stands under the list's own title.
      if (above.length > 0) expect(shown).toEqual(above);
      else expect(shown.length).toBeLessThanOrEqual(1);
    }
  });

  it("says they are about a made-up child, with its name, and never speaks of one question as many", () => {
    for (const { name, doc } of trials) {
      const text = squashed(doc.querySelector(".questions > p")!.textContent);
      const one = items(doc).length === 1;
      expect(text).toContain(say(one ? "questions-about-one" : "questions-about", { name }));
      expect(text.includes(say("questions-lead"))).toBe(!one);
    }
    expect(trials.filter(({ doc }) => items(doc).length === 1).map(({ nct }) => nct)).toEqual([
      "NCT00588068",
    ]);
  });

  it("says an AI model wrote them, where it is read and where it is printed", () => {
    for (const { doc } of trials) {
      const by = doc.querySelector(".questions > .by")!;
      expect(squashed(by.textContent)).toBe(say("ai-line"));
      expect(by.closest("[hidden], details")).toBeNull();
    }
  });

  it("has a box for each that the browser is told not to remember, and hides what only the script can do", () => {
    for (const { doc } of trials) {
      for (const item of items(doc)) {
        const box = item.querySelector("label input")!;
        expect([box.getAttribute("type"), box.getAttribute("autocomplete")]).toEqual(["checkbox", "off"]);
        expect(box.hasAttribute("name")).toBe(false);
      }
      for (const part of doc.querySelectorAll(".q-choose, .q-print"))
        expect(part.hasAttribute("hidden")).toBe(true);
      expect(doc.querySelector("form")).toBeNull();
    }
  });
});

describe("gatherQuestions, on a made-up trial", () => {
  const line = (position: number, over: Partial<Line> = {}): Line => ({
    position,
    list: "inclusion",
    kind: "rule",
    role: "rule",
    text: `Line ${position}`,
    headings: [],
    leadIns: [],
    section: null,
    label: "May stand in the way",
    sentences: [0],
    explanation: { means: "m", story: "s", ask: `Ask ${position}?` },
    notShownBecause: null,
    ...over,
  });
  const gather = (lines: Line[]) => gatherQuestions("NCT0", layOutTrial({ lines } as unknown as TrialRecord));
  const same = { explanation: { means: "m", story: "s", ask: "Same?" } };
  const A = { position: 1, text: "A" };

  it("joins a question that repeats in a list, and keeps the two lists apart", () => {
    const [first, second] = gather([
      line(2, same),
      line(3),
      line(4, same),
      line(5, { ...same, list: "exclusion" }),
    ]);
    expect(first!.groups[0]!.questions.map((q) => q.cards.map((c) => c.number))).toEqual([[1, 3], [2]]);
    expect(second!.groups[0]!.questions.map((q) => q.cards.map((c) => c.number))).toEqual([[1]]);
  });

  it("puts a rule of the closed section back in its place, and starts a group at each heading", () => {
    const apply = { label: "Doesn't seem to apply to this story" as const };
    const [list] = gather([line(2, apply), line(3), line(4, { headings: [A] })]);
    expect(list!.groups.map((g) => [g.headings.length, g.questions.map((q) => q.cards[0]!.number)])).toEqual([
      [0, [1, 2]],
      [1, [3]],
    ]);
  });

  it("gathers the rules with no explanation at the end, and leaves out a list that asks nothing", () => {
    const none = { explanation: null, label: null };
    const lists = gather([
      line(2, none),
      line(3),
      line(4, none),
      line(5, { ...none, role: "none", list: "exclusion" }),
    ]);
    expect(lists.map(({ list }) => list)).toEqual(["inclusion"]);
    expect(lists[0]!.unexplained!.cards.map((card) => card.number)).toEqual([1, 3]);
  });
});
