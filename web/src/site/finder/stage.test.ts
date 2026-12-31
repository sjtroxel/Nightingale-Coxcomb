// What a trial says of a cancer just found or one that came back (Phase 6.5 IMPLEMENTATION doc section 13.10): the words of its
// titles, and the row of its page, held to demo/finder/stage.json as it is on disk.
import { readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";
import { loadFinder } from "../read/finder";
import { renderFinder } from "../render";
import { STAGE_ID, finderPath } from "../routes";
import { sayFrom } from "../words";
import { treats } from "./rules";
import { quoted, titleSays } from "./stage";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../../../..");
const say = sayFrom();
const all = loadFinder(ROOT);
const read = new Map(
  (
    JSON.parse(readFileSync(`${ROOT}/demo/finder/stage.json`, "utf8")) as {
      trials: { nct_id: string; kept: number[]; dropped: Record<string, string> }[];
    }
  ).trials.map((row) => [row.nct_id, row]),
);
const trialOf = (nct: string) => all.trials.find(({ study }) => study.nct === nct)!;

describe("the words of a title", () => {
  const says = (title: string, official: string | null = null) => titleSays({ title, official });
  it.each<[string, string[]]>([
    ["Drug A for Relapsed/Refractory Neuroblastoma", ["relapsed", "refractory"]],
    ["Drug A for Newly-Diagnosed Glioma", ["newly diagnosed"]],
    ["Drug A in First Relapse of B-ALL", ["relapse"]],
    ["Drug A for Previously Untreated APL", ["previously untreated"]],
    ["Drug A for Steroid-Refractory Graft Versus Host Disease", []],
    ["Steroid-Refractory Disease and Refractory Leukemia", ["refractory"]],
    ["Drug A for Solid Tumors at High Risk of Recurrence", []],
    ["Drug A to Prevent Progression or Recurrence", []],
    ["Prophylactic Cells for Leukemia Relapse After HCT", []],
    ["Drug A for Ewing Sarcoma", []],
  ])("%s", (title, words) => {
    expect(says(title)).toEqual({ words, full: false, both: false });
  });

  it("are from the full title only when the shown one says nothing, or only half of it", () => {
    const [none, back, both] = ["Drug A", "Drug A for Recurrent MB", "Newly Diagnosed HGG and Recurrent MB"];
    expect(says(none, back)).toEqual({ words: ["recurrent"], full: true, both: false });
    expect(says(back, none)).toEqual({ words: ["recurrent"], full: false, both: false });
    expect(says(back, "Relapsed MB")).toEqual({ words: ["recurrent"], full: false, both: false });
    expect(says(back, both)).toEqual({ words: ["newly diagnosed", "recurrent"], full: true, both: true });
    expect(says(both, back)).toEqual({ words: ["newly diagnosed", "recurrent"], full: false, both: true });
  });

  it("are quoted as a sentence would", () => {
    expect([[], ["a"], ["a", "b"], ["a", "b", "c"]].map(quoted)).toEqual([
      "",
      "\u201ca\u201d",
      "\u201ca\u201d and \u201cb\u201d",
      "\u201ca\u201d, \u201cb\u201d and \u201cc\u201d",
    ]);
  });

  it("are in 208 of the 622 titles, 10 of them of both kinds", () => {
    const said = all.trials.map(({ study }) => titleSays(study));
    expect(said).toHaveLength(622);
    expect(said.filter(({ words }) => words.length > 0)).toHaveLength(208);
    expect(said.filter(({ both }) => both)).toHaveLength(10);
  });
});

describe("the row of a trial's page", () => {
  const some = [
    "NCT06465199", // title and many rules
    "NCT03715933", // only a rule
    "NCT05033288", // a rule on each list
    "NCT04923126", // headings among them
    "NCT04744116", // "refractory", of something else
    "NCT05322850", // tests a treatment, and nothing was found
    ...all.trials.filter(({ rules }) => rules === null).map(({ study }) => study.nct),
    ...all.trials
      .filter(({ study, stage }) => !treats(study) && stage.length === 0)
      .map(({ study }) => study.nct),
  ];
  const pages = new Map(
    renderFinder(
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
      { ...all, trials: all.trials.filter(({ study }) => some.includes(study.nct)) },
    ).map(({ path, html }) => [path, html]),
  );
  const open = (nct: string) => {
    const doc = new DOMParser().parseFromString(pages.get(finderPath(nct))!, "text/html");
    const row = doc.getElementById(STAGE_ID);
    return { doc, row, words: row?.querySelector("dd")!.firstElementChild!.textContent };
  };
  /** The lines a page links to, by their place in the trial. */
  const linked = ({ doc, row }: ReturnType<typeof open>) =>
    [...row!.querySelectorAll("a")].map((a) =>
      Number(doc.getElementById(a.getAttribute("href")!.slice(1))!.dataset.line),
    );

  it("quotes the title and links to every rule that was kept, and to no other", () => {
    for (const nct of ["NCT06465199", "NCT03715933", "NCT05033288"])
      expect(linked(open(nct)).sort((a, b) => a - b)).toEqual(read.get(nct)!.kept);
    expect(open("NCT06465199").words).toBe(
      say("stage-full", { words: quoted(titleSays(trialOf("NCT06465199").study).words) }),
    );
    expect(open("NCT03715933").words).toBe(say("stage-silent"));
  });

  it("keeps the two lists apart, and says who picked the rules", () => {
    const { row } = open("NCT05033288");
    const text = row!.textContent!;
    const [looking, cannot] = ["inclusion", "exclusion"].map((list) =>
      text.indexOf(say(`stage-rules-${list}`)),
    );
    expect(looking).toBeGreaterThan(-1);
    expect(cannot).toBeGreaterThan(looking!);
    expect(text).toContain(say("stage-picked"));
    expect(row!.querySelector(".stage-rules")!.hasAttribute("data-ours")).toBe(true);
  });

  it("links to the first rule after a heading that was kept", () => {
    const { lines } = trialOf("NCT04923126").rules!;
    const known = lines.map(({ position }) => position);
    const wanted = read
      .get("NCT04923126")!
      .kept.map((p) => (known.includes(p) ? p : known.find((position) => position > p)!));
    expect(wanted).not.toEqual(read.get("NCT04923126")!.kept);
    expect(linked(open("NCT04923126"))).toEqual([...new Set(wanted)]);
  });

  it("says when nothing was found, only of a trial that tests a treatment", () => {
    expect(open("NCT05322850").words).toBe(say("stage-none"));
    for (const trial of all.trials.filter(({ rules }) => rules === null)) {
      const { row, words } = open(trial.study.nct);
      if (titleSays(trial.study).words.length > 0) expect(words).toContain("title says");
      else if (treats(trial.study)) expect(words).toBe(say("stage-whole"));
      else expect(row).toBeNull();
    }
    const quiet = all.trials.filter(
      ({ study, stage }) => !treats(study) && stage.length === 0 && titleSays(study).words.length === 0,
    );
    expect(quiet.length).toBeGreaterThan(100);
    for (const { study } of quiet) expect(open(study.nct).row).toBeNull();
  });
});
