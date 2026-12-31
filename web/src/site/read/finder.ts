/**
 * The trials the finder has a page for (Phase 6.5 IMPLEMENTATION doc sections 4 and 6): each one's lines from
 * `demo/finder/trials/`, and everything else from the dated snapshot they were cut from. Held to each other here: one
 * snapshot, the very text each file was cut from, and a file for each trial the rules list and for no other.
 *
 * The plain words are in `demo/finder/words/`, for the trials that have any. Each file must name the hash of the very file
 * in `trials/` it was written for, and speak of every line it should and no other.
 */
import { readdirSync } from "node:fs";
import { join } from "node:path";
import type { Cancers } from "../finder/cancers";
import type { Form } from "../finder/handover";
import { adultsOnly, names, namesGroup, readStudy } from "../finder/rules";
import type { Study } from "../finder/rules";
import type { Loose } from "../trial";
import { looseOf } from "./loose";
import { LISTS } from "./records";
import type { Above, Line, Role } from "./records";
import type { Site } from "./selection";
import { DataError, bool, field, int, isRecord, list, nullable, object, oneOf, readJson } from "./shape";
import { schema, sha256, str } from "./shape";
import type { At } from "./shape";
import { STAGE, readStage } from "./stage";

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
  /** Whether an AI model put its rules in plain words. Even then, a line whose words were held back has none. */
  explained: boolean;
  /** The positions of its rules that speak of a cancer just found or one that came back. */
  stage: readonly number[];
}

/** How the trial's own page shows its rules. */
export const formOf = ({ rules, explained }: FinderTrial): Form =>
  rules === null ? "whole" : explained ? "words" : "rules";

export interface Finder {
  /** The cancers a reader can choose, and their wider groups. */
  cancers: Cancers;
  snapshot: { date: string; dataTimestamp: string };
  /** In NCT order. */
  trials: FinderTrial[];
}

const TRIALS = "demo/finder/trials";
const WORDS = "demo/finder/words";
const SNAPSHOTS = "demo/finder/snapshot";
const KINDS = ["section_heading", "heading", "lead_in", "rule"] as const;
/** What the model that wrote the plain words called a line. */
const CALLED = ["rule", "introduction", "note", "none", "against_list", "unclear"] as const;
/** The reasons of `finder/words.py`. */
const NOT_SHOWN = [
  "the writer called it something other than a rule",
  "a check in code",
  "a mistake was planted in it, so its own words were never read",
  "a reader found something serious",
  "it was not read",
  "the last read found something serious",
] as const;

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

interface Told {
  called: (typeof CALLED)[number] | null;
  words: { means: string; ask: string } | null;
  notShownBecause: string | null;
}
interface TrialWords {
  trialSha256: string;
  byPosition: Map<number, Told>;
}

function readTold(value: unknown, at: At): [number, Told] {
  const o = object(value, ["ask", "kind", "means", "not_shown_because", "position"], at);
  const position = int(o.position, field(at, "position"));
  const here: At = { ...at, position };
  const means = nullable(o.means, str, field(here, "means"));
  const ask = nullable(o.ask, str, field(here, "ask"));
  const notShownBecause = nullable(
    o.not_shown_because,
    (v, a) => oneOf(v, NOT_SHOWN, a),
    field(here, "not_shown_because"),
  );
  const told = {
    called: nullable(o.kind, (v, a) => oneOf(v, CALLED, a), field(here, "kind")),
    words: means && ask ? { means, ask } : null,
    notShownBecause,
  };
  // Words and a reason not to show them, half of the words, or neither words nor a reason.
  if (notShownBecause === null ? told.words === null : means !== null || ask !== null)
    throw new DataError(here, "must have plain words and a question, or a reason that it has none");
  return [position, told];
}

function readWords(root: string, file: string): [string, TrialWords] {
  const at: At = { file };
  const o = object(
    readJson(root, file).value,
    ["lines", "nct_id", "run", "schema_version", "trial_sha256"],
    at,
  );
  schema(o.schema_version, 1, at);
  const nct = str(o.nct_id, field(at, "nct_id"));
  if (`${WORDS}/${nct}.json` !== file) throw new DataError(field(at, "nct_id"), "does not name its file");
  str(o.run, field(at, "run"));
  const lines = list(o.lines, readTold, { file, trial: nct, field: "lines" });
  const byPosition = new Map(lines);
  if (byPosition.size !== lines.length) throw new DataError({ file, trial: nct }, "has a line twice");
  return [nct, { trialSha256: str(o.trial_sha256, field(at, "trial_sha256")), byPosition }];
}

/**
 * How the page treats a line. What the writer called it decides nothing by itself: it called some real rules a note, and
 * some real reasons to be turned away something the trial asks for (section 13.7). Only where the trial's own structure
 * says the same, that a line opens the ones under it, is it an introduction; and every one but "None" can be asked about.
 */
function roleOf(unit: RawUnit, told: Told | undefined): Role {
  if (unit.saysNone) return "none";
  return unit.kind === "lead_in" && told?.called === "introduction" ? "introduction" : "rule";
}

function rulesOf(
  units: readonly RawUnit[],
  words: TrialWords | undefined,
  at: At,
): { lines: Line[]; loose: Loose[] } {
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
    const told = words?.byPosition.get(unit.position);
    if (words !== undefined && (told === undefined) !== unit.saysNone)
      throw new DataError({ ...at, position: unit.position }, `is not as ${WORDS} has it`);
    lines.push({
      position: unit.position,
      list: unit.list!,
      kind: unit.kind,
      role: roleOf(unit, told),
      text: unit.text,
      headings: unit.headings.map(above),
      leadIns: unit.leadIns.map(above),
      section,
      label: null,
      sentences: [],
      // `story` is what an explanation says of a story, and there is none here.
      explanation: told?.words ? { ...told.words, story: "" } : null,
      notShownBecause: told?.notShownBecause ?? null,
    });
  }
  const known = new Set(lines.map(({ position }) => position));
  for (const position of words?.byPosition.keys() ?? [])
    if (!known.has(position)) throw new DataError({ ...at, position }, `is in ${WORDS}, and is no rule here`);

  const loose = looseOf(
    units.map((unit) => ({ ...unit, depth: unit.headings.length })),
    lines,
    at,
  );
  return { lines, loose };
}

function readTrial(root: string, file: string, allWords: ReadonlyMap<string, TrialWords>) {
  const { bytes, value } = readJson(root, file);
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
  const words = allWords.get(nct);
  if (words !== undefined && words.trialSha256 !== sha256(bytes))
    throw new DataError({ file, trial: nct }, `is not the file its words in ${WORDS} were written for`);
  const units = nullable(o.lines, (v, a) => list(v, readUnit, a), { file, trial: nct, field: "lines" });
  return {
    nct,
    date: str(o.snapshot_date, field({ file }, "snapshot_date")),
    criteriaSha256: str(o.criteria_sha256, field({ file }, "criteria_sha256")),
    rules: units === null ? null : rulesOf(units, words, { file, trial: nct }),
    explained: words !== undefined,
    known: new Set(units?.map(({ position }) => position)),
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
  const words = new Map(filesIn(root, WORDS, /\.json$/).map((name) => readWords(root, `${WORDS}/${name}`)));
  const cut = new Map(
    files.map((name) => readTrial(root, `${TRIALS}/${name}`, words)).map((t) => [t.nct, t]),
  );
  for (const nct of words.keys())
    if (!cut.get(nct)?.rules) throw new DataError({ file: WORDS, trial: nct }, "has no rules in two lists");
  const stage = readStage(root);
  for (const [nct, positions] of stage) {
    const known = cut.get(nct)?.known;
    if (!positions.every((position) => known?.has(position)))
      throw new DataError({ file: STAGE, trial: nct }, "names a line this trial does not have");
  }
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
        explained: mine.explained,
        stage: stage.get(study.nct) ?? [],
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
  return { cancers, snapshot: { date, dataTimestamp }, trials };
}
