/**
 * What the finder lists, the same for every reader (Phase 6.5 IMPLEMENTATION doc section 5.2), worked out on the reader's
 * own device. `src/nightingale_coxcomb/finder/rules.py` says the same, and rules.test.ts holds this file to its answers
 * for every study in both snapshots. Change both or neither.
 *
 * An age is a whole number of years: a child of 1 is anywhere from 1 to nearly 2, so a trial is set aside for age only
 * when no day of that year fits its limits. All of it is whole minutes (a year is 365.25 days), so that two languages
 * cannot round differently.
 */
import type { Cancer, Group } from "./cancers";

export const OLDEST = 21;
export const ADULT = 18;
const YEAR = 525_960;
const MINUTES: Readonly<Record<string, number>> = {
  Year: YEAR,
  Month: YEAR / 12,
  Week: 10_080,
  Day: 1_440,
  Hour: 60,
  Minute: 1,
};
/** ClinicalTrials.gov lists Puerto Rico as a country. */
const PUERTO_RICO = "Puerto Rico";

export interface Place {
  state: string | null;
  city: string | null;
  facility: string | null;
}

/** What the page reads of one record. */
export interface Study {
  nct: string;
  title: string;
  /** Its longer, official title, if it has one. */
  official: string | null;
  /** Its titles, conditions and keywords, as `plain` writes a text. */
  texts: readonly string[];
  /** Its conditions and keywords, as written. */
  conditions: readonly string[];
  /** Its age limits as written, for the page to show. */
  minimumAge: string | null;
  maximumAge: string | null;
  /** The lowest age taken, and the first minute past the highest, in minutes. */
  youngest: number | null;
  tooOld: number | null;
  /** The sites in the United States that are themselves recruiting. */
  places: readonly Place[];
  type: string | null;
  purpose: string | null;
}

/** A record that is not of the form it has always had, with its number if it has one. */
export class StudyError extends Error {
  readonly nct: string | null;
  constructor(message: string) {
    super(message);
    this.nct = /^NCT[0-9]{8}/.exec(message)?.[0] ?? null;
  }
}

type Json = Record<string, unknown>;

function table(parent: Json, key: string, nct: string): Json {
  const value = parent[key] ?? {};
  if (typeof value !== "object" || Array.isArray(value)) throw new StudyError(`${nct}: ${key}`);
  return value as Json;
}

function text(parent: Json, key: string, nct: string): string | null {
  const value = parent[key];
  if (value === undefined) return null;
  if (typeof value !== "string") throw new StudyError(`${nct}: ${key}`);
  return value;
}

function list<T>(parent: Json, key: string, nct: string, isOne: (item: unknown) => item is T): T[] {
  const value = parent[key] ?? [];
  if (!Array.isArray(value) || !value.every(isOne)) throw new StudyError(`${nct}: ${key}`);
  return value;
}

const isText = (item: unknown): item is string => typeof item === "string";
const isTable = (item: unknown): item is Json =>
  typeof item === "object" && item !== null && !Array.isArray(item);

/** Lower case, every run of anything but `a-z` and `0-9` one space, a space at each end. */
export const plain = (words: string): string =>
  ` ${words
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, " ")
    .trim()} `;

/** A text `plain` wrote holds the name as whole words, somewhere other than right after "non". */
export function says(words: string, name: string): boolean {
  const wanted = ` ${name} `;
  for (let at = words.indexOf(wanted); at !== -1; at = words.indexOf(wanted, at + 1))
    if (!words.slice(0, at).endsWith(" non")) return true;
  return false;
}

/** An age limit in minutes: where it starts, and the first minute past it. */
function limit(value: string | null, nct: string): { from: number; past: number } | null {
  if (value === null || value === "N/A") return null;
  const found = /^([0-9]+) (Year|Month|Week|Day|Hour|Minute)s?$/.exec(value);
  if (found === null) throw new StudyError(`${nct}: age`);
  const unit = MINUTES[found[2]!]!;
  return { from: Number(found[1]) * unit, past: (Number(found[1]) + 1) * unit };
}

export function readStudy(record: unknown): Study {
  if (!isTable(record)) throw new StudyError("a record is not an object");
  const protocol = table(record, "protocolSection", "a record");
  const about = table(protocol, "identificationModule", "a record");
  const nct = text(about, "nctId", "a record");
  if (nct === null || !/^NCT[0-9]{8}$/.test(nct)) throw new StudyError("a record has no NCT number");
  const title = text(about, "briefTitle", nct);
  if (!title) throw new StudyError(`${nct}: briefTitle`);

  const studied = table(protocol, "conditionsModule", nct);
  const conditions = [...list(studied, "conditions", nct, isText), ...list(studied, "keywords", nct, isText)];
  const official = text(about, "officialTitle", nct);

  const eligibility = table(protocol, "eligibilityModule", nct);
  const minimumAge = text(eligibility, "minimumAge", nct);
  const maximumAge = text(eligibility, "maximumAge", nct);
  const design = table(protocol, "designModule", nct);

  const places = list(table(protocol, "contactsLocationsModule", nct), "locations", nct, isTable)
    .filter(({ status }) => status === "RECRUITING")
    .filter(({ country }) => country === "United States" || country === PUERTO_RICO)
    .map((site) => ({
      state: site.country === PUERTO_RICO ? PUERTO_RICO : text(site, "state", nct),
      city: text(site, "city", nct),
      facility: text(site, "facility", nct),
    }));

  return {
    nct,
    title,
    official,
    texts: [title, ...(official === null ? [] : [official]), ...conditions].map(plain),
    conditions,
    minimumAge,
    maximumAge,
    youngest: limit(minimumAge, nct)?.from ?? null,
    tooOld: limit(maximumAge, nct)?.past ?? null,
    places,
    type: text(design, "studyType", nct),
    purpose: text(table(design, "designInfo", nct), "primaryPurpose", nct),
  };
}

const saysAny = (study: Study, phrases: readonly string[]) =>
  phrases.some((phrase) => study.texts.some((words) => says(words, phrase)));

/** The trial's own title, conditions or keywords name the cancer. */
export const names = (study: Study, cancer: Cancer): boolean =>
  saysAny(study, cancer.names) || study.conditions.some((words) => cancer.exact.includes(words.trim()));

/** They name the wider group. A trial that also names the cancer is in the first list, not this one. */
export const namesGroup = (study: Study, group: Group): boolean => saysAny(study, group.wide);

/** Some day of that year of life is within the trial's limits. A maximum of 17 years takes all of 17. */
export const takesAge = (study: Study, years: number): boolean =>
  (study.youngest === null || study.youngest < (years + 1) * YEAR) &&
  (study.tooOld === null || years * YEAR < study.tooOld);

/** Nobody under 18 is taken: listed from age 18, with no page here. */
export const adultsOnly = (study: Study): boolean =>
  study.youngest !== null && study.youngest >= ADULT * YEAR;

export const treats = (study: Study): boolean => study.purpose === "TREATMENT";

/** The states with a site that is recruiting, in alphabetical order. */
export const statesOf = (study: Study): string[] =>
  [...new Set(study.places.flatMap(({ state }) => (state === null ? [] : [state])))].sort();
