// The home page and the page that is not there (Phase 6 Part A IMPLEMENTATION doc sections 6.1 and 14.1), against the frozen
// stories on disk, and the "talk with someone" section on every page that has it.
import { readFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";
import { ALSF, NCI } from "./contacts";
import { renderSite } from "./render";
import { ABOUT, HELP, HOME, NOT_FOUND, RESULTS, STORIES, storyPath } from "./routes";
import { asShown, blurbOf } from "./story";
import { sayFrom, typeset } from "./words";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../../..");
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
  }).map(({ path, html }) => [path, new DOMParser().parseFromString(html, "text/html")]),
);
const say = sayFrom();
const main = (path: string) => pages.get(path)!.querySelector("main")!;
const told = (id: string) =>
  JSON.parse(readFileSync(join(ROOT, `demo/stories/${id}/story-v1.json`), "utf8")) as {
    id: "all";
    version: string;
    text: string;
    sentences: string[];
  };

describe("the home page", () => {
  const home = main(HOME);
  const rows = [...home.querySelectorAll(".rows > li")];

  it("opens on its paragraph, then the search beside an example, the notice, the stories, and who to talk to", () => {
    const [opening, jump, two, notice, band, results, words, stories, talk, test, ...rest] = [
      ...home.children,
    ];
    expect(opening!.textContent).toBe(say("lead"));
    expect(jump!.querySelector("a")!.getAttribute("href")).toBe("#example");
    expect([...two!.children].map(({ id }) => id)).toEqual(["find", "example"]);
    expect(two!.querySelector("#example a")!.getAttribute("href")).toBe(storyPath("nora"));
    expect(notice!.className).toBe("notice");
    // What the search needs is there and not seen.
    expect([band!.hasAttribute("hidden"), results!.hasAttribute("hidden")]).toEqual([true, true]);
    expect(words!.tagName).toBe("TEMPLATE");
    expect(stories!.id).toBe("stories");
    expect(talk!.querySelector("h2")!.id).toBe("talk");
    expect(test!.querySelector("a")!.getAttribute("href")).toBe(RESULTS);
    expect(test!.textContent).not.toMatch(/\d/);
    expect(rest).toEqual([]);
  });

  it("has no id twice, with a drawing on it twice", () => {
    const ids = [...pages.get(HOME)!.querySelectorAll("[id]")].map(({ id }) => id);
    expect(new Set(ids).size).toBe(ids.length);
  });

  it("has a row for each story, in the site's order, marked made up, with one link", () => {
    expect(rows).toHaveLength(4);
    rows.forEach((row, index) => {
      const { name, age, slug } = STORIES[index]!;
      expect(row.querySelector("h3")!.textContent).toBe(`${name}, ${age}`);
      expect(row.querySelector(".made")!.textContent).toBe(say("made-up-story"));
      expect(row.querySelector(`.drawn-${slug} svg`)).not.toBeNull();
      expect(row.textContent).toContain(say(`story-line-${slug}`));
      expect([...row.querySelectorAll("a")].map((a) => a.getAttribute("href"))).toEqual([storyPath(slug)]);
    });
  });

  it("quotes each story whole sentence by whole sentence, in order, as its own page shows them", () => {
    rows.forEach((row, index) => {
      const { id, slug } = STORIES[index]!;
      const quote = row.querySelector(".blurb q")!.textContent!;
      const letter = [...main(storyPath(slug)).querySelectorAll(".letter p")]
        .map((p) => p.textContent)
        .join(" ");
      const parts = quote.split(" \u2026 ");
      let from = -1;
      for (const part of parts) {
        const at = letter.indexOf(part);
        expect(at, `${slug}: ${part}`).toBeGreaterThan(from);
        expect(at === 0 || /[.?!] $/.test(letter.slice(0, at)), part).toBe(true);
        expect(part).toMatch(/[.?!]$/);
        from = at;
      }
      // An ellipsis stands exactly where the story has a sentence the quote leaves out.
      expect(letter.includes(quote)).toBe(parts.length === 1);
      expect(quote).toBe(typeset(blurbOf(id, asShown(id, told(id)))));
    });
  });
});

describe("the page that is not there", () => {
  it("links home and to all four stories", () => {
    const page = main(NOT_FOUND);
    expect([...page.querySelectorAll("a")].map((a) => a.getAttribute("href"))).toEqual([
      HOME,
      ...STORIES.map((story) => storyPath(story.slug)),
    ]);
  });
});

describe("the help page", () => {
  const page = main(HELP);

  it("names the care team first, then help right now, then NCI and the foundation, each way to reach them a link", () => {
    expect([...page.querySelectorAll("section")].map((s) => s.querySelector("h2")!.id)).toEqual([
      "team",
      "crisis",
      "nci",
      "alsf",
    ]);
    const links = (id: string) =>
      [...page.querySelectorAll(`section[aria-labelledby="${id}"] a`)].map((a) => a.getAttribute("href"));
    expect(links("crisis")).toEqual(["tel:988"]);
    expect(links("nci")).toEqual([NCI.dial, NCI.chat, `mailto:${NCI.email}`]);
    expect(links("alsf")).toEqual([ALSF.form, `mailto:${ALSF.email}`, ALSF.dial, ALSF.page]);
  });

  it("says what the form asks for before the link to it, and shows each number and address it links", () => {
    const words = page.textContent!;
    expect(words.indexOf(say("help-alsf-form"))).toBeLessThan(words.indexOf(say("help-alsf-ask")));
    for (const shown of [NCI.phone, NCI.digits, NCI.email, ALSF.email, ALSF.phone])
      expect(words).toContain(shown);
  });
});

describe("the about page", () => {
  const words = main(ABOUT).textContent!;

  it("says who checked what, and that the stories are made up", () => {
    for (const key of [
      ...["about-stories-words", "about-names", "about-plain-checks", "about-plain-search"],
      ...["about-plain-nobody", "about-search-sent", "about-private"],
    ])
      expect(words).toContain(say(key));
  });

  it("is true to the record of who wrote and read the search's plain words", () => {
    const lock = readFileSync(join(ROOT, "demo/finder/lock.toml"), "utf8");
    const models = [...lock.matchAll(/^model = "(.*)"$/gm)].map((match) => match[1]!);
    // One that writes and two that read. "No other company's model checked these."
    expect(models).toHaveLength(3);
    for (const model of models) expect(model).toMatch(/^claude-/);
    const figures = JSON.parse(readFileSync(join(ROOT, "demo/finder/figures.json"), "utf8")) as {
      read_by_a_person: number;
    };
    expect(figures.read_by_a_person).toBe(0);
    expect(words).toContain("December 21, 2026 for the stories and on December 28, 2026 for the search");
  });

  it("is true to the record of who read the stories' plain words", () => {
    const { reads } = JSON.parse(readFileSync(join(ROOT, "demo/figures.json"), "utf8")) as {
      explanations: { reads?: unknown };
      reads: { explanations_shown_that_a_person_read: number; models: Record<string, number> };
    };
    expect(reads.explanations_shown_that_a_person_read).toBe(0);
    const counts = Object.values(reads.models).sort((a, b) => b - a);
    expect(counts).toHaveLength(3);
    expect(counts[0]).toBe(counts[1]);
    expect(counts[2]).toBeLessThan(counts[1]!);
  });
});

describe("talk with someone", () => {
  it("is on the home, story and trial pages: the care team, then NCI's line, then the help page", () => {
    const having = [...pages].filter(([, doc]) => doc.getElementById("talk") !== null);
    expect(having).toHaveLength(37);
    for (const [path, doc] of having) {
      const section = doc.getElementById("talk")!.parentElement!;
      const words = section.textContent!;
      expect(words.indexOf(say("talk-start")), path).toBeGreaterThan(0);
      expect(words.indexOf(say("talk-start"))).toBeLessThan(words.indexOf(say("talk-nci")));
      expect([...section.querySelectorAll("a")].map((a) => a.getAttribute("href"))).toEqual([NCI.dial, HELP]);
    }
  });
});
