// Checks 1 and 2 (Phase 6 Part A IMPLEMENTATION doc section 10), over the finished pages. What a page should hold is worked
// out here from the record files as they are on disk, not through the readers or trial.ts, so a fault in either shows up.
import { readFileSync, readdirSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";
import { renderSite } from "./render";
import { STORIES, trialPath } from "./routes";
import type { Story } from "./read/stories";
import { asShown } from "./story";
import { layOutTrial } from "./trial";
import type { Line, TrialRecord } from "./read/records";
import { WAITING } from "./waiting";
import { longDate, sayFrom, typeset } from "./words";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../../..");
const APPLY = "Doesn't seem to apply to this story";
const SILENT = "The story doesn't say. Ask the care team.";

interface RawLine {
  position: number;
  list: "inclusion" | "exclusion";
  role: string;
  text: string;
  headings: number[];
  lead_ins: number[];
  label_shown: boolean;
  shown: boolean;
  judgment: {
    label: string | null;
    model_label: string | null;
    reason: string | null;
    sentences: number[];
  } | null;
  explanation: { means: string; story: string; ask: string } | null;
}
interface RawRecord {
  nct_id: string;
  story: { id: string };
  lines: RawLine[];
}

const json = (path: string) => JSON.parse(readFileSync(join(ROOT, path), "utf8")) as unknown;
const files = readdirSync(join(ROOT, "demo/records")).filter((name) => name.endsWith(".json"));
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

const trials = files.map((name) => {
  const raw = json(`demo/records/${name}`) as RawRecord;
  const page = STORIES.find((story) => story.id === raw.story.id)!;
  const html = pages.get(trialPath(page.slug, raw.nct_id))!;
  const units = (json(`demo/split/${name}`) as { units: { position: number; text: string }[] }).units;
  // With the names a page puts in; story.test.tsx holds that nothing else differs from the file.
  const story = asShown(page.id, json(`demo/stories/${raw.story.id}/story-v1.json`) as Story);
  return {
    nct: raw.nct_id,
    name: page.name,
    lines: [...raw.lines].sort((a, b) => a.position - b.position),
    words: new Map(units.map((unit) => [unit.position, unit.text])),
    story,
    html,
    doc: new DOMParser().parseFromString(html, "text/html"),
  };
});

/** Each line of a trial with its number on its list, its card's id and whether it belongs in the closed section. */
function expected(lines: RawLine[]) {
  const counts = { inclusion: 0, exclusion: 0 };
  const byPosition = new Map(lines.map((line) => [line.position, line]));
  const closed = (line: RawLine): boolean => {
    if (line.label_shown && line.judgment!.label === APPLY) return true;
    const moves = line.role === "note" || line.role === "introduction";
    return moves && line.lead_ins.length > 0 && closed(byPosition.get(line.lead_ins.at(-1)!)!);
  };
  return lines.map((line) => {
    counts[line.list] += 1;
    const number = counts[line.list];
    return { line, number, id: `${line.list}-${number}`, closed: closed(line) };
  });
}

describe("check 1: every line of every trial is on its page, once and in its place", () => {
  it("over all 32 trials and all 1,048 lines", () => {
    expect(trials).toHaveLength(32);
    expect(trials.reduce((sum, trial) => sum + trial.lines.length, 0)).toBe(1048);
  });

  it.each(trials)("$nct has one card for each line, and no other", ({ lines, doc }) => {
    const want = expected(lines);
    const cards = [...doc.querySelectorAll(".card")];
    expect(cards.map((card) => card.id).sort()).toEqual(want.map(({ id }) => id).sort());
    for (const { line, number, id, closed } of want) {
      const card = doc.getElementById(id)!;
      // A line break inside a rule starts a paragraph; nothing else about the trial's words may differ.
      const said = [...card.querySelectorAll(".trial p")].map((p) => p.textContent).join(" ");
      expect(squashed(said) === squashed(line.text), id).toBe(true);
      expect(card.querySelectorAll(".trial"), id).toHaveLength(1);
      expect(card.querySelector(".num")!.firstElementChild!.textContent, id).toBe(`Rule ${number}`);
      expect(squashed(card.querySelector(".num p")!.textContent), id).toBe(say(`list-${line.list}`));
      expect(card.closest("section")!.getAttribute("aria-labelledby"), id).toBe(line.list);
      expect(card.closest("details") !== null, id).toBe(closed);
    }
  });

  it.each(trials)("$nct keeps the trial's order, in the open and in the closed section", ({ lines, doc }) => {
    const want = expected(lines);
    for (const list of ["inclusion", "exclusion"]) {
      const section = doc.querySelector(`section[aria-labelledby="${list}"]`)!;
      const shown = [...section.querySelectorAll(".card")].map((card) => card.id);
      const mine = want.filter(({ line }) => line.list === list);
      expect(shown).toEqual([
        ...mine.filter(({ closed }) => !closed).map(({ id }) => id),
        ...mine.filter(({ closed }) => closed).map(({ id }) => id),
      ]);
    }
  });

  it.each(trials)("$nct marks every gap where it is, and nothing else", ({ lines, doc }) => {
    const want = expected(lines);
    for (const list of ["inclusion", "exclusion"]) {
      // Walk the list as a reader does: each open card, and each number a marker names, must follow the one before it.
      const walked: { number: number; closed: boolean }[] = [];
      for (const el of doc.querySelector(`section[aria-labelledby="${list}"]`)!.children) {
        if (el.matches(".card")) walked.push({ number: Number(el.id.split("-")[1]), closed: false });
        if (!el.matches(".gap")) continue;
        const [from, to] = el.textContent!.match(/\d+/g)!.map(Number) as [number, number?];
        for (let number = from; number <= (to ?? from); number += 1) walked.push({ number, closed: true });
      }
      expect(walked).toEqual(
        want.filter(({ line }) => line.list === list).map(({ number, closed }) => ({ number, closed })),
      );
    }
  });

  it.each(trials)("$nct quotes what each line stands under", ({ lines, words, doc }) => {
    for (const { line, id } of expected(lines)) {
      const quoted = [...doc.querySelectorAll(`#${id} .under q`)].map((q) => squashed(q.textContent));
      const above = [...line.headings, ...line.lead_ins].map((position) => squashed(words.get(position)));
      expect(JSON.stringify(quoted) === JSON.stringify(above), id).toBe(true);
    }
  });

  it.each(trials)("$nct shows every heading its rules stand under, whole", ({ lines, words, doc }) => {
    const shown = [...doc.querySelectorAll(".own-heading")].map((h) => squashed(h.textContent));
    for (const position of new Set(lines.flatMap((line) => line.headings)))
      expect(shown.includes(squashed(words.get(position))), String(position)).toBe(true);
  });

  it("shows a heading that no rule names, and says so when a list has no rules", () => {
    const page = (nct: string) => trials.find((trial) => trial.nct === nct)!.doc;
    const own = [...page("NCT00588068").querySelectorAll(".own-heading")].map((h) => h.textContent);
    expect(own).toEqual(["PK DRAW INCLUSION CRITERIA (FOR PK DRAWS ONLY):", "PK Draw Inclusion Criteria"]);
    // Its second part, treatment, starts over with lists of its own.
    const parts = [...page("NCT04897321").querySelectorAll(".own-heading")].map((h) => h.id);
    expect(parts).toEqual(["heading-2", "heading-18", "heading-19", "heading-41"]);
    const bare = trials.flatMap(({ nct, doc }) =>
      [...doc.querySelectorAll("section.rules")]
        .filter((section) => section.querySelector(".card") === null)
        .map((section) => [
          nct,
          section.getAttribute("aria-labelledby"),
          section.querySelector("p")?.textContent,
        ]),
    );
    expect(bare).toEqual([["NCT01790152", "exclusion", say("no-rules")]]);
  });

  it.each(trials)("$nct closes the sections without a count", ({ doc, name }) => {
    for (const section of doc.querySelectorAll(".not-applying > summary"))
      expect(section.textContent).toBe(`Rules that don\u2019t seem to apply to ${name}\u2019s story`);
  });
});

describe("check 2: labels and explanations are the record's, and only those it says to show", () => {
  it.each(trials)("$nct", ({ lines, doc }) => {
    for (const { line, id } of expected(lines)) {
      const card = doc.getElementById(id)!;
      const text = (selector: string) => {
        const found = card.querySelector(selector);
        return found === null ? null : squashed(found.textContent);
      };
      expect(card.querySelectorAll(".label").length, id).toBe(line.label_shown ? 1 : 0);
      if (line.label_shown) expect(text(".label"), id).toBe(typeset(line.judgment!.label!));
      expect(text(".by"), id).toBe(line.label_shown ? say("ai-line") : null);

      const told = line.shown ? line.explanation! : null;
      expect(text(".means"), id).toBe(told === null ? null : squashed(typeset(told.means)));
      expect(text(".tells"), id).toBe(told === null ? null : squashed(typeset(told.story)));

      const judged = !["introduction", "note", "none"].includes(line.role);
      const questions = [...card.querySelectorAll(".ask p:not(.ask-lead)")].map((p) =>
        squashed(p.textContent),
      );
      if (!judged) expect(card.querySelector(".plain"), id).toBeNull();
      else if (told === null) {
        expect(text(".plain"), id).toContain(say("no-explanation"));
        expect(questions[0], id).toBe(say("standing-question"));
      } else if (told.ask !== "") expect(questions[0], id).toBe(squashed(typeset(told.ask)));
      expect(text(".card-notice"), id).toMatch(/not a decision/);
    }
  });

  it.each(trials)(
    "$nct lights the sentences the label rests on, in the whole story",
    ({ lines, story, doc }) => {
      for (const { line, id } of expected(lines)) {
        const where = doc.querySelector(`#${id} .where`);
        expect(where !== null, id).toBe(line.shown);
        if (where === null) continue;
        expect(squashed(where.querySelector(".story")!.textContent), id).toBe(squashed(typeset(story.text)));
        const lit = [...where.querySelectorAll("mark")].map((mark) => mark.textContent);
        const cited = story.sentences.filter((_, index) => line.judgment!.sentences.includes(index));
        expect(lit, id).toEqual(cited.map(typeset));
        const silent = line.judgment!.label === SILENT;
        expect(where.querySelector("summary")!.textContent!.startsWith("What "), id).toBe(silent);
        // "See this in the story" is only true when there is something to see.
        if (!silent) expect(lit.length, id).toBeGreaterThan(0);
      }
    },
  );

  it("never shows the judgment's reason or the model's own label, nor a label or explanation that was withheld", () => {
    let withheld = 0;
    for (const { nct, lines, doc } of trials) {
      const words = squashed(doc.body.textContent);
      // A withheld sentence may also stand inside an explanation that is shown.
      const shown = lines.filter((l) => l.shown).flatMap((l) => Object.values(l.explanation!));
      for (const line of lines) {
        const { judgment, explanation, position } = line;
        const at = `${nct} ${position}`;
        const reason = judgment?.reason;
        if (reason) expect(words.includes(squashed(typeset(reason))), at).toBe(false);
        if (line.shown || explanation === null) continue;
        withheld += 1;
        for (const part of [explanation.means, explanation.story])
          if (!shown.some((words) => words.includes(part)))
            expect(words.includes(squashed(typeset(part))), at).toBe(false);
      }
      expect(words).not.toMatch(/not enough information|not applicable|\bnot (?:included|excluded)\b/);
    }
    expect(withheld).toBe(70);
  });
});

describe("the waiting-period rules", () => {
  it("are each a rule whose card says it may stand in the way, and only they ask when the wait is over", () => {
    const asking = trials.flatMap(({ nct, lines, doc }) =>
      expected(lines)
        .filter(({ id }) => doc.getElementById(id)!.textContent!.includes(say("waiting-question")))
        .map(({ line }) => ({ nct, position: line.position, label: line.judgment!.label })),
    );
    const byPlace = (a: { nct: string }, b: { nct: string }) => a.nct.localeCompare(b.nct);
    expect(asking).toEqual(
      WAITING.map(({ nct, position }) => ({ nct, position, label: "May stand in the way" })).sort(byPlace),
    );
    for (const { reason } of WAITING) expect(reason).not.toBe("");
  });
});

describe("a trial page", () => {
  it("names its record, both dates and the places that were recruiting", () => {
    for (const { nct, doc } of trials) {
      const head = doc.querySelector(".trial-head")!;
      expect(head.querySelector("a")!.getAttribute("href")).toBe(`https://clinicaltrials.gov/study/${nct}`);
      expect(head.textContent!.match(/December 21, 2026/g)).toHaveLength(2);
    }
  });

  it("names every recruiting place in the United States once, and closes a list of more than six", () => {
    for (const story of STORIES) {
      const { studies } = json(`demo/selection/${story.id}.json`) as {
        studies: { nct_id: string; us_sites: { facility: string; status: string }[] }[];
      };
      for (const { nct_id: nct, us_sites: sites } of studies) {
        const doc = trials.find((trial) => trial.nct === nct)?.doc;
        if (doc === undefined) continue;
        const open = sites.filter((site) => site.status === "RECRUITING");
        const section = doc.querySelector('section[aria-labelledby="places"]')!;
        expect(section.querySelectorAll(".states ul li").length, nct).toBe(
          open.length === 1 ? 0 : open.length,
        );
        for (const { facility } of open) expect(section.textContent, nct).toContain(typeset(facility));
        expect(section.querySelector("details") !== null, nct).toBe(open.length > 6);
        const others = sites.length - open.length;
        expect(/(\d+) more place/.exec(section.textContent!)?.[1], nct).toBe(
          others === 0 ? undefined : String(others),
        );
      }
    }
  });

  it("skips no heading level, and offers no jump by label", () => {
    for (const { nct, doc } of trials) {
      let last = 0;
      for (const heading of doc.querySelectorAll("h1, h2, h3, h4, h5, h6")) {
        const level = Number(heading.tagName[1]);
        expect(level, `${nct}: ${heading.id}`).toBeLessThanOrEqual(last + 1);
        last = level;
      }
      const jumps = [...doc.querySelectorAll(".on-page a")].map((a) => a.getAttribute("href"));
      for (const jump of jumps)
        expect(jump).toMatch(/^#(?:places|inclusion|exclusion|questions|heading-\d+)$/);
    }
  });

  it("has no id twice", () => {
    for (const { nct, doc } of trials) {
      const ids = [...doc.querySelectorAll("[id]")].map((el) => el.id);
      expect(new Set(ids).size, nct).toBe(ids.length);
    }
  });
});

describe("layOutTrial, on made-up trials", () => {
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
    explanation: null,
    notShownBecause: null,
    ...over,
  });
  const lay = (lines: Line[]) => layOutTrial({ lines } as unknown as TrialRecord)[0]!;
  const brief = (lines: Line[]) =>
    lay(lines).items.map((item) =>
      item.kind === "card"
        ? item.card.number
        : item.kind === "gap"
          ? `${item.from}-${item.to}`
          : item.heading.text,
    );
  const A = { position: 1, text: "A" };
  const B = { position: 5, text: "B" };

  it("ends a gap at a heading, and shows a heading whose rules are all closed", () => {
    const lines = [
      line(2, { headings: [A], label: APPLY }),
      line(3, { headings: [A], label: APPLY }),
      line(6, { headings: [B], label: APPLY }),
      line(7, { headings: [B] }),
    ];
    expect(brief(lines)).toEqual(["A", "1-2", "B", "3-3", 4]);
    expect(lay(lines).closed.map((card) => card.number)).toEqual([1, 2, 3]);
  });

  it("puts a rule that is back under no heading under the list's own title", () => {
    const section = { position: 4, text: "Inclusion Criteria:" };
    expect(brief([line(2, { headings: [A] }), line(5, { section }), line(6, { section })])).toEqual([
      "A",
      1,
      "Inclusion Criteria:",
      2,
      3,
    ]);
  });

  it("moves a note with its rule, through a lead-in, and leaves one whose rule stays", () => {
    const lead = { position: 2, text: "Line 2" };
    const lines = [
      line(2, { kind: "lead_in", role: "requirement", label: APPLY }),
      line(3, { role: "note", label: null, leadIns: [lead] }),
      line(4, { role: "note", label: null }),
    ];
    expect(brief(lines)).toEqual(["1-2", 3]);
  });
});

describe("the words' helpers", () => {
  it("turn straight quotes into a book's, and a date into words", () => {
    expect(typeset(`Is "stable" Sam's 'word'?`)).toBe("Is \u201cstable\u201d Sam\u2019s \u2018word\u2019?");
    expect(longDate("2026-12-21")).toBe("December 21, 2026");
    expect(longDate("2026-01-02T10:00:04")).toBe("January 2, 2026");
    for (const bad of ["2026-13-01", "21 Dec 2026", ""]) expect(() => longDate(bad)).toThrow();
  });
});
