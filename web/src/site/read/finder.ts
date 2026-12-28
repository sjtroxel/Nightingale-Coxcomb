/**
 * The trials the finder has a page for (Phase 6.5 IMPLEMENTATION doc sections 4 and 6): each one's lines from
 * `demo/finder/trials/`, and everything else from the dated snapshot they were cut from. Held to each other here: one
 * snapshot, the very text each file was cut from, and a file for each trial the rules list and for no other.
 */
import { readdirSync } from "node:fs";
import { join } from "node:path";
import type { Cancers } from "../finder/cancers";
import { adultsOnly, names, namesGroup, readStudy } from "../finder/rules";
import type { Study } from "../finder/rules";
import type { Loose } from "../trial";
import { looseOf } from "./loose";
import { LISTS } from "./records";
import type { Above, Line } from "./records";
import type { Site } from "./selection";
import { DataError, bool, field, int, isRecord, list, nullable, object, oneOf, readJson } from "./shape";
import { schema, sha256, str } from "./shape";
import type { At } from "./shape";

export interface FinderTrial {
  study: Study;
  /** What the trial says it studies, without its keywords. */
  conditions: string[];
  /** Every site in the United States, recruiting or not. */
  sites: Site[];
  /** Its rules exactly as ClinicalTrials.gov served them, which the reader's browser compares with today's. */
  criteria: string;
  /** Its rules on their two lists, or null when they cannot be told apart and the page shows them whole. */
  rules: { lines: Line[]; loose: Loose[] } | null;
}

export interface Finder {
  snapshot: { date: string; dataTimestamp: string };
  /** In NCT order. */
  trials: FinderTrial[];
}

const TRIALS = "demo/finder/trials";
const SNAPSHOTS = "demo/finder/snapshot";
const KINDS = ["section_heading", "heading", "lead_in", "rule"] as const;

function filesIn(root: string, folder: string, isOne: RegExp): string[] {
  try {
    return readdirSync(join(root, folder))
      .filter((name) => isOne.test(name))
      .sort();
  } catch {
    throw new DataError({ file: folder }, "cannot be read");
  }
}

interface RawUnit {
  position: number;
  kind: (typeof KINDS)[number];
  list: (typeof LISTS)[number] | null;
  headings: number[];
  leadIns: number[];
  text: string;
  saysNone: boolean;
}

function readUnit(value: unknown, at: At): RawUnit {
  const none = isRecord(value) && "says_none" in value;
  const keys = ["headings", "kind", "lead_ins", "list", "position", "text"] as const;
  const o = none ? object(value, [...keys, "says_none"], at) : object(value, keys, at);
  const unit = {
    position: int(o.position, field(at, "position")),
    kind: oneOf(o.kind, KINDS, field(at, "kind")),
    list: nullable(o.list, (v, a) => oneOf(v, LISTS, a), field(at, "list")),
    headings: list(o.headings, int, field(at, "headings")),
    leadIns: list(o.lead_ins, int, field(at, "lead_ins")),
    text: str(o.text, field(at, "text")),
    saysNone: none && bool((value as Record<string, unknown>)["says_none"], field(at, "says_none")),
  };
  if (unit.list === null && (unit.kind === "rule" || unit.kind === "lead_in"))
    throw new DataError(field(at, "list"), "is missing: a rule on neither list cannot be shown on one");
  return unit;
}

function rulesOf(units: readonly RawUnit[], at: At): { lines: Line[]; loose: Loose[] } {
  const byPosition = new Map(units.map((unit) => [unit.position, unit]));
  const above = (position: number): Above => {
    const unit = byPosition.get(position);
    if (unit === undefined) throw new DataError(at, `position ${position} is not a line of this trial`);
    return { position, text: unit.text };
  };
  const lines: Line[] = [];
  let section: Above | null = null;
  for (const unit of units) {
    if (unit.kind === "section_heading") section = above(unit.position);
    if (unit.kind === "section_heading" || unit.kind === "heading") continue;
    lines.push({
      position: unit.position,
      list: unit.list!,
      kind: unit.kind,
      // Nobody has read these lines yet, so one that opens a group is asked about like any other rule.
      role: unit.saysNone ? "none" : "rule",
      text: unit.text,
      headings: unit.headings.map(above),
      leadIns: unit.leadIns.map(above),
      section,
      label: null,
      sentences: [],
      explanation: null,
      notShownBecause: null,
    });
  }

  const loose = looseOf(
    units.map((unit) => ({ ...unit, depth: unit.headings.length })),
    lines,
    at,
  );
  return { lines, loose };
}

function readTrial(root: string, file: string) {
  const { value } = readJson(root, file);
  const o = object(
    value,
    ["criteria_sha256", "lines", "nct_id", "schema_version", "snapshot_date", "splitter_version"],
    { file },
  );
  schema(o.schema_version, 1, { file });
  const nct = str(o.nct_id, field({ file }, "nct_id"));
  if (`${TRIALS}/${nct}.json` !== file)
    throw new DataError({ file, field: "nct_id" }, "does not name its file");
  str(o.splitter_version, field({ file }, "splitter_version"));
  const units = nullable(o.lines, (v, a) => list(v, readUnit, a), { file, trial: nct, field: "lines" });
  return {
    nct,
    date: str(o.snapshot_date, field({ file }, "snapshot_date")),
    criteriaSha256: str(o.criteria_sha256, field({ file }, "criteria_sha256")),
    rules: units === null ? null : rulesOf(units, { file, trial: nct }),
  };
}

/** The part of a record the rules do not read, for the page: `readStudy` has already refused a malformed one. */
interface Served {
  protocolSection: {
    conditionsModule?: { conditions?: string[] };
    eligibilityModule: { eligibilityCriteria: string };
    contactsLocationsModule: { locations: Record<string, string | undefined>[] };
  };
}

function sitesOf(record: Served, at: At): Site[] {
  return record.protocolSection.contactsLocationsModule.locations
    .filter(({ country }) => country === "United States" || country === "Puerto Rico")
    .map((site) => ({
      facility: str(site["facility"], field(at, "facility")),
      city: str(site["city"], field(at, "city")),
      state: site["country"] === "Puerto Rico" ? "Puerto Rico" : str(site["state"], field(at, "state")),
      status: str(site["status"], field(at, "status")),
    }));
}

/** `root` is the repository's root. */
export function loadFinder(root: string): Finder {
  const files = filesIn(root, TRIALS, /\.json$/);
  const cut = new Map(files.map((name) => readTrial(root, `${TRIALS}/${name}`)).map((t) => [t.nct, t]));
  const dates = new Set([...cut.values()].map(({ date }) => date));
  const [date] = dates;
  if (date === undefined || dates.size !== 1)
    throw new DataError({ file: TRIALS }, "must hold trials, all from one snapshot");

  const folder = `${SNAPSHOTS}/${date}`;
  const cancers = readJson(root, "demo/finder/cancers.json").value as Cancers;
  const listed = (study: Study) =>
    study.places.length > 0 &&
    !adultsOnly(study) &&
    (cancers.cancers.some((cancer) => names(study, cancer)) ||
      cancers.groups.some((group) => namesGroup(study, group)));

  const trials: FinderTrial[] = [];
  for (const name of filesIn(root, folder, /^studies-\d+\.json$/)) {
    const file = `${folder}/${name}`;
    const { value } = readJson(root, file);
    for (const record of list(isRecord(value) ? value["studies"] : null, (v) => v, { file })) {
      const study = readStudy(record);
      if (!listed(study)) continue;
      const at: At = { file, trial: study.nct };
      const mine = cut.get(study.nct);
      if (mine === undefined) throw new DataError(at, `has no file in ${TRIALS}`);
      cut.delete(study.nct);
      const served = record as Served;
      const criteria = str(
        served.protocolSection.eligibilityModule.eligibilityCriteria,
        field(at, "criteria"),
      );
      if (sha256(Buffer.from(criteria, "utf8")) !== mine.criteriaSha256)
        throw new DataError(at, "is not the text its lines were cut from");
      trials.push({
        study,
        conditions: served.protocolSection.conditionsModule?.conditions ?? [],
        sites: sitesOf(served, at),
        criteria,
        rules: mine.rules,
      });
    }
  }
  for (const nct of cut.keys())
    throw new DataError({ file: TRIALS, trial: nct }, "is not a trial of the snapshot that the rules list");

  const versionFile = `${folder}/version.json`;
  const version = object(readJson(root, versionFile).value, ["apiVersion", "dataTimestamp"], {
    file: versionFile,
  });
  const dataTimestamp = str(version.dataTimestamp, field({ file: versionFile }, "dataTimestamp"));
  trials.sort((a, b) => (a.study.nct < b.study.nct ? -1 : 1));
  return { snapshot: { date, dataTimestamp }, trials };
}
