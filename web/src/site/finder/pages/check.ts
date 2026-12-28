// The pages of the trials the finder lists (Phase 6.5 IMPLEMENTATION doc sections 6 and 12). What each should hold is worked
// out from the files as they are on disk, not through read/finder.ts or trial.ts, so a fault in either shows up. There are over
// 600 pages, so the four test files beside this one each take a quarter, and Vitest runs them side by side.
import { readFileSync, readdirSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
// @ts-expect-error: jsdom has no types here, and one call needs none
import { JSDOM } from "jsdom";
import { expect, it } from "vitest";
import { findPrivate } from "../../../../scripts/privacy.mjs";
import { sumOf } from "../text";
import { LABELS } from "../../read/records";
import { loadFinder } from "../../read/finder";
import { filesNamed, renderFinder } from "../../render";
import { STORIES, finderPath, previewPath } from "../../routes";
import { noticeParts, sayFrom, typeset } from "../../words";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../../../../..");
const ASSETS = {
  stylesheet: "/assets/s.css",
  printStylesheet: "/assets/print.css",
  script: "/assets/m.js",
  pageScript: "/assets/p.js",
  finderScript: "/assets/trial.js",
  fonts: [],
};

interface RawUnit {
  position: number;
  kind: "section_heading" | "heading" | "lead_in" | "rule";
  list: "inclusion" | "exclusion" | null;
  headings: number[];
  lead_ins: number[];
  text: string;
  says_none?: boolean;
}
interface RawTrial {
  nct_id: string;
  snapshot_date: string;
  lines: RawUnit[] | null;
}
interface RawStudy {
  protocolSection: {
    identificationModule: { nctId: string; briefTitle: string };
    eligibilityModule: { eligibilityCriteria: string };
    contactsLocationsModule: { locations: { country: string; status: string; facility: string }[] };
  };
}

const json = <T>(path: string) => JSON.parse(readFileSync(join(ROOT, path), "utf8")) as T;
const files = readdirSync(join(ROOT, "demo/finder/trials")).map((name) =>
  json<RawTrial>(`demo/finder/trials/${name}`),
);
const folder = `demo/finder/snapshot/${files[0]!.snapshot_date}`;
const studies = new Map(
  readdirSync(join(ROOT, folder))
    .filter((name) => /^studies-\d+\.json$/.test(name))
    .flatMap((name) => json<{ studies: RawStudy[] }>(`${folder}/${name}`).studies)
    .map(({ protocolSection: found }) => [found.identificationModule.nctId, found]),
);
const say = sayFrom();
const notice = noticeParts(say);
const squashed = (text: string | null | undefined) => (text ?? "").replace(/\s+/g, " ").trim();
const letters = (text: string) => text.replace(/[\s\\]+/g, "");
const LISTS = ["inclusion", "exclusion"] as const;
const JUST_THE_LIST = /^\W*(?:inclusion|exclusion)s?(?:\s+criteria)?\W*$/i;

/** What is wrong with the rules of one trial on its page. */
function rulesFaults(units: RawUnit[], doc: Document): string[] {
  const faults: string[] = [];
  const check = (right: boolean, what: string) => right || faults.push(what);
  const text = new Map(units.map((unit) => [unit.position, squashed(unit.text)]));
  const cards = new Map<number, string>();
  const chosen: string[] = [];

  for (const list of LISTS) {
    const section = doc.querySelector(`section.rules[aria-labelledby="${list}"]`)!;
    // A heading written before the trial's first list belongs with the rules after it.
    const mine = units.filter(
      (unit, index) => (unit.list ?? units.slice(index).find((next) => next.list)?.list) === list,
    );
    const title = mine.find(({ kind }) => kind === "section_heading");
    const lines = mine.filter(({ kind }) => kind === "rule" || kind === "lead_in");
    lines.forEach((line, index) => cards.set(line.position, `${list}-${index + 1}`));

    // The page's list, read from top to bottom, is the trial's: every heading and every line, once, in order.
    const isJustTheTitle = (position: number) =>
      position === title?.position && JUST_THE_LIST.test(title.text);
    const want = mine
      .filter(({ position }) => !isJustTheTitle(position))
      .map(({ position, kind }) =>
        kind === "rule" || kind === "lead_in" ? cards.get(position) : `heading-${position}`,
      );
    const found = [...section.querySelectorAll(".card, .own-heading")].map((el) => el.id);
    // The list's title is said again where the trial goes back from a group to its general rules.
    const again = (id: string) => {
      const [, position, time] = /^heading-(\d+)(-\d+)?$/.exec(id) ?? [];
      return position !== undefined && (time !== undefined || isJustTheTitle(Number(position)));
    };
    check(want.join() === found.filter((id) => !again(id)).join(), `${list}: not the trial's order`);
    check(
      lines.length > 0 !== squashed(section.textContent).endsWith(say("no-rules")) || lines.length > 0,
      list,
    );
    if (lines.length === 0)
      check(section.querySelector("p")?.textContent === say("no-rules"), `${list}: bare`);

    for (const line of lines) {
      const id = cards.get(line.position)!;
      const card = doc.getElementById(id);
      if (card === null) continue;
      const words = squashed([...card.querySelectorAll(".trial p")].map((p) => p.textContent).join(" "));
      check(words === squashed(line.text), `${id}: not the trial's words`);
      check(card.querySelectorAll(".trial").length === 1, `${id}: words twice`);
      const under = [...card.querySelectorAll(".under q")].map((q) => squashed(q.textContent));
      const above = [...line.headings, ...line.lead_ins].map((position) => text.get(position));
      check(under.join("|") === above.join("|"), `${id}: stands under something else`);
      check(
        squashed(card.querySelector(".num p")!.textContent) === say(`list-people-${list}`),
        `${id}: list`,
      );
      check(card.querySelector(".card-notice") !== null, `${id}: no notice`);
      const link = card.querySelector("a.mark");
      check((link === null) === (line.says_none === true), `${id}: asked about, or not`);
      if (line.says_none) continue;
      check(link!.getAttribute("href") === `#ask-${id}`, `${id}: its link leads elsewhere`);
      chosen.push(`ask-${id}`);
      const item = doc.getElementById(`ask-${id}`);
      check(squashed(item?.querySelector(".q-words")?.textContent) === squashed(line.text), `${id}: asked`);
      check(item?.querySelector(".q-from a")?.getAttribute("href") === `#${id}`, `${id}: the way back`);
    }
  }
  const asked = [...doc.querySelectorAll(".questions li")].map((li) => li.id);
  check(asked.join() === chosen.join(), "the rules to ask about are not the page's, in order");
  // Every heading stands among the rules to ask about too, unless nothing under it can be asked.
  check(doc.querySelector(".gap, .not-applying") === null, "something is closed");
  return faults;
}

function pageFaults(trial: RawTrial, html: string): string[] {
  const study = studies.get(trial.nct_id)!;
  const { eligibilityCriteria: criteria } = study.eligibilityModule;
  // A window of its own, closed at the end: a page parsed by the test's own window is kept until the test is over, about
  // 3 MB each, and 622 of them brought the machine down (2026-12-28).
  const { window } = new JSDOM(html) as { window: Window & typeof globalThis };
  const doc = window.document;
  const faults: string[] = [];
  const check = (right: boolean, what: string) => right || faults.push(what);
  const count = (selector: string) => doc.querySelectorAll(selector).length;

  if (trial.lines !== null) faults.push(...rulesFaults(trial.lines, doc));
  else {
    const whole = [...doc.querySelectorAll('section[aria-labelledby="rules"] .whole p')];
    const words = whole.map((p) => p.textContent).join("");
    const written = criteria
      .replace(/<!--.*?-->/g, "")
      .replaceAll("&lt;", "<")
      .replaceAll("&gt;", ">");
    check(letters(words) === letters(written), "the whole text is not whole");
    check(count(".card, .questions, .on-page") === 0, "cards or questions on a page with no lists");
  }

  check(
    squashed(doc.querySelector("h1")!.textContent) === squashed(study.identificationModule.briefTitle),
    "title",
  );
  check(count("h1") === 1, "more than one main heading");
  const shown = squashed(doc.querySelector("main .notice")?.textContent);
  check(shown === notice.short, "the notice");
  check(doc.querySelector(".fresh")!.getAttribute("data-nct") === trial.nct_id, "asks about another trial");
  check(doc.querySelector(".fresh")!.getAttribute("data-sum") === sumOf(criteria), "the sum");
  check(count(".now[hidden] blockquote:empty") === 1, "no place for today's rules");
  check(count(".label, .by, .means, .tells, .reminder, .where") === 0, "holds a story's part");

  const here = study.contactsLocationsModule.locations.filter(({ country }) =>
    ["United States", "Puerto Rico"].includes(country),
  );
  const open = here.filter(({ status }) => status === "RECRUITING");
  const places = doc.querySelector('section[aria-labelledby="places"]')!;
  check(places.querySelectorAll(".states ul li").length === (open.length === 1 ? 0 : open.length), "places");
  check(
    open.every(({ facility }) => places.textContent!.includes(typeset(facility))),
    "a place's name",
  );

  const ids = [...doc.querySelectorAll("[id]")].map(({ id }) => id);
  check(new Set(ids).size === ids.length, "an id twice");
  const known = new Set(ids);
  for (const link of doc.querySelectorAll("a")) {
    const href = link.getAttribute("href")!;
    if (href.startsWith("#")) check(known.has(href.slice(1)), `leads to no ${href}`);
    check((link.getAttribute("aria-label") ?? link.textContent!).trim() !== "", `no words: ${href}`);
  }
  let last = 0;
  for (const heading of doc.querySelectorAll("h1, h2, h3, h4, h5, h6")) {
    const level = Number(heading.tagName[1]);
    check(level <= last + 1, `skips a heading level at ${heading.id || heading.textContent!.slice(0, 20)}`);
    last = level;
  }
  const scripts = [...doc.querySelectorAll("script")].map((s) => s.getAttribute("src"));
  const wanted = [ASSETS.script, ...(trial.lines === null ? [] : [ASSETS.pageScript]), ASSETS.finderScript];
  check(scripts.join() === wanted.join(), "scripts");
  for (const button of doc.querySelectorAll("button"))
    check(button.closest("[hidden]") !== null, "a button that does nothing without a script");
  window.close();
  return faults;
}

/** What is wrong with a page's words and marks as they are written, before a browser reads them. */
function writtenFaults(html: string, image: string): string[] {
  const madeUp = new RegExp(`beside (?:${STORIES.map(({ name }) => name).join("|")})|made-up`);
  const own = filesNamed(html).filter((file) => file.endsWith(".html"));
  return [
    ...(LABELS.some((label) => html.includes(typeset(label))) ? ["a label"] : []),
    ...(madeUp.test(html) ? ["a story"] : []),
    ...findPrivate(html).map(({ kind }) => kind),
    ...(/<style\b|<[^>]*\s(?:style|on[a-z]+)\s*=/i.test(html) ? ["something inline"] : []),
    ...(own.sort().join() === "about/index.html,help/index.html,index.html" ? [] : ["links to other pages"]),
    ...(image === "trial" && html.includes(previewPath("trial")) ? [] : ["the preview image"]),
  ];
}

export function checkQuarter(quarter: 0 | 1 | 2 | 3): void {
  const mine = files.filter((_, index) => index % 4 === quarter);
  const listed = loadFinder(ROOT);
  const names = new Set(mine.map(({ nct_id: nct }) => nct));
  const pages = new Map(
    renderFinder(
      { root: ROOT, build: { commit: "0".repeat(40), dirty: false }, assets: ASSETS },
      { ...listed, trials: listed.trials.filter(({ study }) => names.has(study.nct)) },
    ).map((page) => [page.path, page]),
  );

  it("there is a page for each trial, at its own address, and 55 of the 622 are whole", () => {
    expect([...pages.keys()].sort()).toEqual(mine.map(({ nct_id: nct }) => finderPath(nct)).sort());
    expect(files).toHaveLength(622);
    expect(files.filter(({ lines }) => lines === null)).toHaveLength(55);
  });

  // In parts, so that the memory of one is given back before the next.
  it.each([0, 1, 2, 3])(
    "every line and heading of a trial is on its page once, in its order: part %i of 4",
    async (part) => {
      const faults: string[] = [];
      for (const trial of mine.filter((_, index) => index % 4 === part)) {
        const { html, preview } = pages.get(finderPath(trial.nct_id))!;
        const found = [...pageFaults(trial, html), ...writtenFaults(html, preview.name)];
        faults.push(...found.map((fault) => `${trial.nct_id}: ${fault}`));
        // A closed page can only be given back between two turns of the event loop.
        await new Promise((next) => setTimeout(next));
      }
      expect(faults).toEqual([]);
    },
    60_000,
  );
}
