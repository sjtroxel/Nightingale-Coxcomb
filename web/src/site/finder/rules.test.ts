// @vitest-environment node
import { readFileSync, readdirSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";
import type { Cancers } from "./cancers";
import {
  OLDEST,
  StudyError,
  adultsOnly,
  names,
  namesGroup,
  plain,
  readStudy,
  says,
  statesOf,
  takesAge,
  treats,
} from "./rules";

const DEMO = fileURLToPath(new URL("../../../../demo/", import.meta.url));
const json = <T>(path: string): T => JSON.parse(readFileSync(`${DEMO}${path}`, "utf8")) as T;

interface Said {
  named: string[];
  wide: string[];
  ages: string;
  adults_only: boolean;
  states: string[];
  sites: number;
  treats: boolean;
}
interface Expected {
  finder_snapshot: string;
  story_snapshot: string;
  finder: Record<string, Said>;
  story: Record<string, Said>;
}

const expected = json<Expected>("finder/expected.json");
const cancers = json<Cancers>("finder/cancers.json");

/** Every record of a snapshot's files, once each, as ClinicalTrials.gov served it. */
function records(folder: string, isPage: RegExp): Map<string, unknown> {
  const found = new Map<string, unknown>();
  for (const name of readdirSync(`${DEMO}${folder}`).filter((name) => isPage.test(name)))
    for (const study of json<{ studies: unknown[] }>(`${folder}/${name}`).studies)
      found.set(readStudy(study).nct, study);
  return found;
}

function saidOf(record: unknown): Said {
  const study = readStudy(record);
  const ages = Array.from({ length: OLDEST + 1 }, (_, years) => (takesAge(study, years) ? "1" : "0"));
  return {
    named: cancers.cancers.filter((cancer) => names(study, cancer)).map(({ id }) => id),
    wide: cancers.groups.filter((group) => namesGroup(study, group)).map(({ id }) => id),
    ages: ages.join(""),
    adults_only: adultsOnly(study),
    states: statesOf(study),
    sites: study.places.length,
    treats: treats(study),
  };
}

describe("two languages, one answer", () => {
  it.each([
    ["finder", `finder/snapshot/${expected.finder_snapshot}`, /^studies-\d+\.json$/, 700],
    ["story", `snapshot/${expected.story_snapshot}`, /^[a-z]+-\d+\.json$/, 700],
  ] as const)("for every study of the %s snapshot", (which, folder, isPage, least) => {
    const found = records(folder, isPage);
    expect([...found.keys()].sort()).toEqual(Object.keys(expected[which]));
    expect(found.size).toBeGreaterThan(least);
    const differ = [...found].filter(
      ([nct, record]) => JSON.stringify(saidOf(record)) !== JSON.stringify(expected[which][nct]),
    );
    expect(differ.map(([nct]) => nct)).toEqual([]);
  });

  it("over answers of both kinds, for every rule", () => {
    const all = [...Object.values(expected.finder), ...Object.values(expected.story)];
    for (const { id } of cancers.cancers) expect(all.some(({ named }) => named.includes(id))).toBe(true);
    for (const { id } of cancers.groups) expect(all.some(({ wide }) => wide.includes(id))).toBe(true);
    for (const has of [
      ({ named, wide }: Said) => named.length + wide.length > 0,
      ({ adults_only }: Said) => adults_only,
      ({ sites }: Said) => sites > 0,
      ({ treats }: Said) => treats,
      ({ ages }: Said) => ages[0] === "1",
      ({ ages }: Said) => ages[OLDEST] === "1",
    ])
      expect(new Set(all.map(has))).toEqual(new Set([true, false]));
  });
});

const study = (change: { conditions?: string[]; ages?: [string?, string?]; more?: object } = {}) => ({
  protocolSection: {
    identificationModule: { nctId: "NCT00000001", briefTitle: "An invented study" },
    conditionsModule: { conditions: change.conditions ?? [] },
    eligibilityModule: Object.fromEntries(
      [
        ["minimumAge", change.ages?.[0]],
        ["maximumAge", change.ages?.[1]],
      ].filter(([, value]) => value !== undefined),
    ),
    ...change.more,
  },
});
const cancer = (id: string) => cancers.cancers.find((one) => one.id === id)!;

describe("naming a cancer", () => {
  it.each([
    ["Non-Hodgkin Lymphoma", "nhl", true],
    ["Non-Hodgkin Lymphoma", "hodgkin", false],
    ["Hodgkin and Non-Hodgkin Lymphoma", "hodgkin", true],
    ["Non-Rhabdomyosarcoma Soft Tissue Sarcoma", "rms", false],
    ["ALL", "all", true],
    ["All", "all", false],
    ["Pediatric ALL", "all", false],
    ["B-Cell ALL", "all", true],
    ["Esthesioneuroblastoma", "nb", false],
    ["Embryonal Tumor With Multilayered Rosettes", "embryonal", true],
  ])("%s: %s is %s", (condition, id, is) => {
    expect(names(readStudy(study({ conditions: [condition] })), cancer(id))).toBe(is);
  });

  it("never joins two conditions into one name", () => {
    const apart = readStudy(study({ conditions: ["Ewing", "Acute", "Lymphoblastic", "Leukemia"] }));
    expect(names(apart, cancer("all"))).toBe(false);
  });

  it("looks past a first use after non", () => {
    expect(says(plain("non-Hodgkin or Hodgkin"), "hodgkin")).toBe(true);
    expect(says(plain("Xenon Hodgkin"), "hodgkin")).toBe(true);
  });
});

describe("a whole year of age", () => {
  const taken = (...ages: [string?, string?]) => {
    const read = readStudy(study({ ages }));
    return Array.from({ length: OLDEST + 1 }, (_, years) => years).filter((years) => takesAge(read, years));
  };
  it("is set aside only when no day of it fits", () => {
    expect(taken("18 Months", "3 Years")).toEqual([1, 2, 3]);
    expect(taken("12 Months", "17 Months")).toEqual([1]);
    expect(taken("365 Days", "1 Year")).toEqual([0, 1]); // a day short of 365.25
    expect(taken(undefined, "6 Months")).toEqual([0]);
    expect(taken("21 Years")).toEqual([21]);
    expect(taken("N/A", "N/A")).toHaveLength(OLDEST + 1);
    expect(taken("22 Years", "90 Years")).toEqual([]);
  });
  it("says who is only for adults", () => {
    expect(adultsOnly(readStudy(study({ ages: ["18 Years"] })))).toBe(true);
    expect(adultsOnly(readStudy(study({ ages: ["17 Years"] })))).toBe(false);
    expect(adultsOnly(readStudy(study()))).toBe(false);
  });
});

describe("a record that is not of the form it has always had", () => {
  it.each([
    ["no record", null],
    ["a list", []],
    ["no number", { protocolSection: { identificationModule: { briefTitle: "x" } } }],
    ["a number that leads elsewhere", { protocolSection: { identificationModule: { nctId: "../x" } } }],
    ["an age in words", study({ ages: ["Six Years"] })],
    ["conditions that are not words", study({ more: { conditionsModule: { conditions: [3] } } })],
    ["places that are not a list", study({ more: { contactsLocationsModule: { locations: {} } } })],
  ])("is refused, never guessed: %s", (_, record) => {
    expect(() => readStudy(record)).toThrow(StudyError);
  });
});
