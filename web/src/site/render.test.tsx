// Every page as finished HTML, so every check here is also the page with JavaScript off (Phase 6 Part A IMPLEMENTATION
// doc section 10): a reader without it gets exactly these words, and the switch stays `hidden`.
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import axe from "axe-core";
import { describe, expect, it } from "vitest";
import { findPrivate } from "../../scripts/privacy.mjs";
import { copy, entriesOf, readCopy } from "../copy";
import { loadDemo } from "./read/demo";
import { filesNamed, renderSite } from "./render";
import { ABOUT, HELP, HOME, NOT_FOUND, STORIES, routesFor, trialPath } from "./routes";
import { noticeParts, sayFrom } from "./words";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../../..");
const COMMIT = "0123456789abcdef0123456789abcdef01234567";
const ASSETS = {
  stylesheet: "/assets/site-abc.css",
  script: "/assets/mode-abc.js",
  fonts: ["/assets/a.woff2", "/assets/b.woff2"],
};
const build = (dirty: boolean) => ({ commit: COMMIT, dirty });
const pages = renderSite({ root: ROOT, build: build(false), assets: ASSETS });
const demo = loadDemo(
  ROOT,
  STORIES.map((story) => story.id),
);
const say = sayFrom();
const notice = noticeParts(say);
const FULL_NOTICE = `${notice.lead} ${notice.advice} ${notice.more}`;

const parse = (html: string) => new DOMParser().parseFromString(html, "text/html");
const byPath = new Map(pages.map((page) => [page.path, parse(page.html)]));
const squashed = (text: string | null) => (text ?? "").replace(/\s+/g, " ").trim();
const meta = (doc: Document, name: string) =>
  doc.querySelector(`meta[name="${name}"], meta[property="${name}"]`)?.getAttribute("content") ?? null;

const NORA_TRIAL = trialPath("nora", demo.samples.get("all")!.sampled[0]!);
const ONE_OF_EACH = [HOME, "/stories/nora/", NORA_TRIAL, HELP, ABOUT, NOT_FOUND];

describe("the pages", () => {
  it("are 40, one for each address, and no two addresses equal", () => {
    const routes = routesFor(new Map([...demo.samples].map(([id, sample]) => [id, sample.sampled])));
    expect(pages).toHaveLength(40);
    expect(byPath.size).toBe(40);
    expect(pages.map((page) => page.path)).toEqual(routes.map((route) => route.path));
  });

  it("each carry the full notice where a reader sees it, and start their description with the short one", () => {
    for (const [path, doc] of byPath) {
      const found = doc.querySelector("main .notice");
      expect(squashed(found?.textContent ?? null), path).toBe(FULL_NOTICE);
      expect(found!.closest("details, [hidden]"), path).toBeNull();
      expect(meta(doc, "description")!.startsWith(notice.short), path).toBe(true);
      expect(meta(doc, "og:description"), path).toBe(meta(doc, "description"));
    }
  });

  it("use curly apostrophes for the site's own words", () => {
    expect(notice.lead).toContain("child\u2019s");
    for (const [path, doc] of byPath) {
      expect(squashed(doc.querySelector(".notice")!.textContent), path).not.toContain("'");
      expect(meta(doc, "description"), path).not.toContain("'");
    }
  });

  it("each name their language, are not indexed and have the three icons", () => {
    for (const [path, doc] of byPath) {
      expect(doc.documentElement.getAttribute("lang"), path).toBe("en");
      expect(meta(doc, "robots"), path).toBe("noindex");
      const icons = [...doc.querySelectorAll('link[rel$="icon"]')].map((l) => l.getAttribute("href"));
      expect(icons, path).toEqual(["/favicon.ico", "/favicon.svg", "/apple-touch-icon.png"]);
    }
  });

  it("hold one script, a file in the head that is classic, and nothing inline", () => {
    for (const { path, html } of pages) {
      const doc = byPath.get(path)!;
      const scripts = [...doc.querySelectorAll("script")];
      expect(scripts, path).toHaveLength(1);
      expect(scripts[0]!.parentElement!.tagName).toBe("HEAD");
      expect(scripts[0]!.getAttribute("src")).toBe(ASSETS.script);
      for (const name of ["type", "defer", "async"]) expect(scripts[0]!.hasAttribute(name)).toBe(false);
      expect(scripts[0]!.textContent).toBe("");
      expect(html, path).not.toMatch(/<style\b|\sstyle\s*=|\son[a-z]+\s*=/i);
    }
  });

  it("set the theme-color tags before the script", () => {
    for (const [path, doc] of byPath) {
      const head = [...doc.head.children];
      const tags = head.filter((el) => el.getAttribute("name") === "theme-color");
      expect(
        tags.map((el) => el.getAttribute("data-mode")),
        path,
      ).toEqual(["morning", "night"]);
      const script = head.findIndex((el) => el.tagName === "SCRIPT");
      expect(
        tags.every((el) => head.indexOf(el) < script),
        path,
      ).toBe(true);
    }
  });

  it("carry the commit, and say the tree was not clean only when it was not", () => {
    for (const [path, doc] of byPath) {
      expect(meta(doc, "build-commit"), path).toBe(COMMIT);
      expect(meta(doc, "build-dirty"), path).toBeNull();
    }
    for (const { path, html } of renderSite({ root: ROOT, build: build(true), assets: ASSETS }))
      expect(meta(parse(html), "build-dirty"), path).toBe("true");
  });

  it("have the titles the site gives them", () => {
    const title = (path: string) => byPath.get(path)!.title;
    const nct = demo.samples.get("all")!.sampled[0]!;
    expect(title(HOME)).toBe("Nightingale Coxcomb");
    expect(title("/stories/nora/")).toBe("Nora, four: a made-up story | Nightingale Coxcomb");
    expect(title(NORA_TRIAL)).toBe(`${nct} beside Nora\u2019s made-up story | Nightingale Coxcomb`);
    expect(title(HELP)).toBe("Get help | Nightingale Coxcomb");
    expect(title(ABOUT)).toBe("About | Nightingale Coxcomb");
    expect(title(NOT_FOUND)).toBe("Page not found | Nightingale Coxcomb");
    for (const [path, doc] of byPath) expect(meta(doc, "og:title"), path).toBe(doc.title);
  });

  it("have one main heading: the name on the home page, and each page's own elsewhere", () => {
    for (const [path, doc] of byPath) {
      const headings = [...doc.querySelectorAll("h1, h2, h3, h4, h5, h6")];
      expect(
        headings.filter((h) => h.tagName === "H1"),
        path,
      ).toHaveLength(1);
      expect(headings[0]!.tagName, path).toBe("H1");
    }
    expect(byPath.get(HOME)!.querySelector("h1")!.closest("header.banner")).not.toBeNull();
    expect(byPath.get(HELP)!.querySelector(".banner h1")).toBeNull();
  });

  it("show each trial's title whole, from its record", () => {
    for (const story of STORIES) {
      for (const nct of demo.samples.get(story.id)!.sampled) {
        const doc = byPath.get(trialPath(story.slug, nct))!;
        expect(doc.querySelector("h1")!.textContent).toBe(demo.records.get(nct)!.title);
      }
    }
  });

  it("put the picture behind the header only where the doc says", () => {
    for (const [path, doc] of byPath) {
      const picture = doc.querySelector(".picture");
      const plain = [HELP, ABOUT, NOT_FOUND].includes(path);
      expect(picture === null, path).toBe(plain);
      expect(doc.querySelector("header.banner")!.classList.contains("over"), path).toBe(!plain);
      expect(doc.querySelector("main")!.classList.contains("sheet-wide"), path).toBe(
        path === HOME || path.includes("/NCT"),
      );
      if (picture !== null) {
        expect(picture.closest("header.banner"), path).not.toBeNull();
        expect(picture.getAttribute("role")).toBe("img");
        expect(picture.getAttribute("aria-label"), path).toBeTruthy();
      }
    }
    expect(byPath.get(NORA_TRIAL)!.querySelector(".picture")!.classList.contains("picture-trial")).toBe(true);
    expect(byPath.get("/stories/nora/")!.querySelector(".picture")!.classList.contains("picture-story")).toBe(
      true,
    );
  });

  it("mark the current page in the navigation", () => {
    for (const [path, doc] of byPath) {
      const marked = [...doc.querySelectorAll("[aria-current]")].map((el) => el.getAttribute("href"));
      expect(marked, path).toEqual(path === HELP || path === ABOUT ? [path] : []);
    }
  });

  it("hide the switch until the script shows it, so a reader without JavaScript sees no dead button", () => {
    for (const [path, doc] of byPath) {
      const buttons = [...doc.querySelectorAll("button")];
      expect(buttons, path).toHaveLength(1);
      expect(buttons[0]!.hasAttribute("hidden"), path).toBe(true);
    }
  });

  it("start with a skip link to the main part, and end with the independence line and a way to help", () => {
    for (const [path, doc] of byPath) {
      const first = doc.body.querySelector("a")!;
      expect(first.getAttribute("href"), path).toBe("#main");
      expect(doc.getElementById("main")?.tagName, path).toBe("MAIN");
      const footer = doc.querySelector("footer")!;
      expect(footer.textContent).toContain(say("independence"));
      expect(footer.querySelector("a")!.getAttribute("href")).toBe(HELP);
    }
  });

  it("link only to pages and ids that exist", () => {
    let followed = 0;
    for (const [path, doc] of byPath) {
      for (const link of doc.querySelectorAll("a")) {
        const href = link.getAttribute("href")!;
        expect(link.textContent!.trim(), `${path} ${href}`).not.toBe("");
        if (!href.startsWith("/") && !href.startsWith("#")) continue; // another host: none yet
        const [target, id] = href.split("#") as [string, string?];
        const to = target === "" ? doc : byPath.get(target);
        expect(to, `${path} links to ${href}`).toBeDefined();
        if (id !== undefined) expect(to!.getElementById(id), `${path} links to ${href}`).not.toBeNull();
        followed += 1;
      }
    }
    expect(followed).toBeGreaterThan(100);
  });

  it("link home from the page that is not there", () => {
    const links = [...byPath.get(NOT_FOUND)!.querySelectorAll("main a")].map((a) => a.getAttribute("href"));
    expect(links).toContain(HOME);
  });
});

describe("accessibility, over one page of each type", () => {
  it.each(ONE_OF_EACH)("has no axe violations: %s", async (path) => {
    const doc = byPath.get(path)!;
    document.replaceChild(document.importNode(doc.documentElement, true), document.documentElement);
    // jsdom has no layout, so the color contrast rule cannot run; the pictures of every page are read by eye.
    const results = await axe.run(document, { rules: { "color-contrast": { enabled: false } } });
    expect(
      results.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(" ")).join("; ")}`),
    ).toEqual([]);
  });
});

describe("privacy", () => {
  it("finds no email address or phone number in any page", () => {
    expect(pages.flatMap(({ path, html }) => findPrivate(html).map((hit) => `${path}: ${hit.kind}`))).toEqual(
      [],
    );
  });

  // Step 3 shows these texts, so the search runs over them now.
  it("finds none in any text the readers return", () => {
    const texts: [string, string][] = [];
    const walk = (value: unknown, where: string) => {
      if (typeof value === "string") texts.push([where, value]);
      else if (value instanceof Map) for (const [key, item] of value) walk(item, `${where}.${String(key)}`);
      else if (Array.isArray(value)) value.forEach((item, index) => walk(item, `${where}.${index}`));
      else if (typeof value === "object" && value !== null)
        for (const [key, item] of Object.entries(value)) walk(item, `${where}.${key}`);
    };
    walk(demo, "demo");
    expect(texts.length).toBeGreaterThan(5000);
    expect(texts.flatMap(([where, text]) => findPrivate(text).map((hit) => `${where}: ${hit.kind}`))).toEqual(
      [],
    );
  });
});

describe("the site's words", () => {
  it("have no placeholder left", () => {
    expect(entriesOf(copy, "site").filter((e) => e.text.includes("[his:"))).toEqual([]);
  });

  it("are Claude's drafts, apart from the site's name and the words he approved", () => {
    expect(
      entriesOf(copy, "site")
        .filter((e) => !e.draft)
        .map((e) => e.key),
    ).toEqual([
      "site-name",
      "notice-lead",
      "notice-advice",
      "notice-more",
      "lead-1",
      // The home page's line about each child, which he kept on 2026-12-25 (Part A doc section 14.1).
      "story-line-nora",
      "story-line-sam",
      "story-line-jess",
      "story-line-lily",
      // Quoted, not the site's own.
      "source-disclaimer",
    ]);
  });

  it("marks a draft with true and nothing else", () => {
    const file = (draft: unknown) => ({
      pages: { site: { entries: [{ key: "a", voice: "own", text: "x", draft }] } },
    });
    expect(entriesOf(readCopy(file(true)), "site")[0]!.draft).toBe(true);
    for (const value of [false, "yes", 1, null])
      expect(() => readCopy(file(value))).toThrow('"draft" must be true');
  });
});

describe("the files a page names", () => {
  it("are every href, src and url() that is a path of the site, as files of dist/", () => {
    expect(
      filesNamed('<a href="/stories/nora/#x"></a><script src="/assets/m.js"></script><a href="//x.org/y">'),
    ).toEqual(["stories/nora/index.html", "assets/m.js"]);
    expect(filesNamed("a{b:url(/assets/p.avif)}c{d:url('https://x.org/q')}")).toEqual(["assets/p.avif"]);
  });
});
