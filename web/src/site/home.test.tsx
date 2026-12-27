// The home page and the page that is not there (Phase 6 Part A IMPLEMENTATION doc sections 6.1 and 14.1), against the frozen
// stories on disk, and the "talk with someone" section on every page that has it.
import { readFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";
import { ALSF, NCI } from "./contacts";
import { renderSite } from "./render";
import { ABOUT, HELP, HOME, NOT_FOUND, STORIES, storyPath } from "./routes";
import { asShown, blurbOf } from "./story";
import { sayFrom, typeset } from "./words";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../../..");
const pages = new Map(
  renderSite({
    root: ROOT,
    build: { commit: "0".repeat(40), dirty: false },
    assets: { stylesheet: "/assets/s.css", script: "/assets/m.js", pageScript: "/assets/p.js", fonts: [] },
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

  it("opens on its paragraph, then the notice, then the stories, then who to talk to", () => {
    const [opening, notice, stories, talk, ...rest] = [...home.children];
    expect(opening!.textContent).toBe(`${say("lead-1")} ${say("lead-2")}`);
    expect(notice!.className).toBe("notice");
    expect(stories!.id).toBe("stories");
    expect(talk!.querySelector("h2")!.id).toBe("talk");
    expect(rest).toEqual([]);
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

  it("is finished", () => {
    expect(home.textContent).not.toContain(say("unfinished"));
  });
});

describe("the page that is not there", () => {
  it("links home and to all four stories, and is finished", () => {
    const page = main(NOT_FOUND);
    expect([...page.querySelectorAll("a")].map((a) => a.getAttribute("href"))).toEqual([
      HOME,
      ...STORIES.map((story) => storyPath(story.slug)),
    ]);
    expect(page.textContent).not.toContain(say("unfinished"));
  });
});

describe("the help page", () => {
  const page = main(HELP);

  it("names the care team first, then NCI, then the foundation, each way to reach them a link", () => {
    expect([...page.querySelectorAll("section")].map((s) => s.querySelector("h2")!.id)).toEqual([
      "team",
      "nci",
      "alsf",
    ]);
    const links = (id: string) =>
      [...page.querySelectorAll(`section[aria-labelledby="${id}"] a`)].map((a) => a.getAttribute("href"));
    expect(links("nci")).toEqual([NCI.dial, NCI.chat, `mailto:${NCI.email}`]);
    expect(links("alsf")).toEqual([ALSF.form, `mailto:${ALSF.email}`, ALSF.dial, ALSF.page]);
  });

  it("says what the form asks for before the link to it, and shows each number and address it links", () => {
    const words = page.textContent!;
    expect(words.indexOf(say("help-alsf-form"))).toBeLessThan(words.indexOf(say("help-alsf-ask")));
    for (const shown of [NCI.phone, NCI.digits, NCI.email, ALSF.email, ALSF.phone])
      expect(words).toContain(shown);
    expect(words).not.toContain(say("unfinished"));
  });
});

describe("the about page", () => {
  const words = main(ABOUT).textContent!;

  it("says who checked what, and that the stories are made up", () => {
    for (const key of ["about-stories-words", "about-names"]) expect(words).toContain(say(key));
    expect(words).toContain(say("about-plain-checks"));
    expect(words).not.toContain(say("unfinished"));
  });

  it("is true to the record of who read the plain words", () => {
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
