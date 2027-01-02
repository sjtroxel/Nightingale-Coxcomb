/**
 * What the methods page says of the test that is not a result (Phase 6 Part B IMPLEMENTATION doc section 4): the settings that
 * were sent, the runs, the lock, the patients, what was left out and the money. Each is read from the file that is the
 * record of it, when the site is built.
 */
import { existsSync, readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";
import { DataError, field, int, isRecord, object, readJson, sha256, str } from "./shape";
import type { At } from "./shape";
import type { Results, ScoredId } from "./results";

const OFFICIAL = "benchmark/runs/official";
const DEVELOPMENT = "benchmark/runs/dev";
const TESTSET = "benchmark/testset/testset-v1.jsonl";
const ALIGNMENT = "benchmark/alignment/alignment-v1.jsonl";
const LOCK = "benchmark/lock.json";
const LEDGER = "docs/spend-ledger.csv";
const TRAINING = "docs/phases/evidence/phase-4/training/summary.json";
const LOSSES = "docs/phases/evidence/phase-4/training/losses.json";

/** Every official run, in the order they ran, with what it was. A folder that is not here is refused. */
export const RUNS = [
  ["eval-v1-base", "open-base"],
  ["eval-v1-probe", "probe"],
  ["eval-v1-haiku", "claude-haiku-5-5"],
  ["eval-v1-sonnet", "claude-sonnet-5-5"],
  ["eval-v1-opus", "claude-opus-5-5"],
  ["eval-v1-haiku-run2", "claude-haiku-5-5"],
  ["eval-v1-haiku-run3", "claude-haiku-5-5"],
  ["eval-v1-haiku-run4", "claude-haiku-5-5"],
  ["eval-v1-haiku-run5", "claude-haiku-5-5"],
  ["eval-v1-teacher", "teacher"],
  ["eval-v1-fine", "open-fine-tuned"],
] as const;

export interface Run {
  id: string;
  what: ScoredId | "probe";
  /** The day it started, as `2026-12-16`. */
  day: string;
  requests: number;
  replies: number;
}

/** What one setup was sent beside the two messages. */
export interface Setting {
  model: string;
  /** How hard a Claude model was asked to work, or null for a local one, whose thinking was off. */
  effort: string | null;
  /** The most tokens a reply could hold. */
  cap: number;
}

/** Why a judgment was left out, from the reason its record gives. */
export const LEFT_OUT = ["no-rule", "shared", "spans", "not-found"] as const;
export type LeftOut = (typeof LEFT_OUT)[number];

export interface TestRecord {
  runs: readonly Run[];
  /** Runs with other patients: trials and rehearsals of the test, and those the fifth setup's training took. */
  development: { trial: number; training: number };
  settings: Readonly<Record<Exclude<ScoredId, "gpt-4">, Setting>>;
  /** The whole body of a request, as JSON, with the words that change from one to the next in brackets. */
  bodies: { claude: string; local: string };
  children: { patients: number; youngestMonths: number; oldestYears: number; judgments: number };
  leftOut: Readonly<Record<LeftOut, number>>;
  /** Scored judgments about a piece of a numbered rule (rule B of the review). */
  pieces: number;
  lock: { files: number; sha256: string };
  training: {
    calls: number;
    kept: number;
    unreadable: number;
    cutOff: number;
    gap: number;
    held: number;
    /** Requests about a trial that is also in the test, with another patient, and how many trials those are. */
    shared: { requests: number; trials: number };
    epochs: number;
    chosen: number;
  };
  spend: { total: number; lines: ReadonlyMap<string, number>; through: string };
}

const text = (root: string, file: string): string => {
  const path = join(root, file);
  if (!existsSync(path)) throw new DataError({ file }, "cannot be read");
  return readFileSync(path, "utf8");
};
const lines = (root: string, file: string) =>
  text(root, file)
    .split("\n")
    .filter((line) => line !== "");

// --- the requests -----------------------------------------------------------

export const SYSTEM = "[the system message]";
export const USER = "[the user message]";
export const MODEL = "[the model]";

interface Exact {
  rawJSON(text: string): unknown;
}
/** JSON with each number as it was written: 0.0 is not 0 in the bytes that were hashed. */
export const exactly = (source: string): unknown =>
  JSON.parse(source, ((_key: string, value: unknown, context: { source: string }) =>
    typeof value === "number" ? (JSON as unknown as Exact).rawJSON(context.source) : value) as unknown as (
    key: string,
    value: unknown,
  ) => unknown);

/** A saved request's body with the two messages and the model's name taken out. */
function template(root: string, run: string): string {
  const folder = `${OFFICIAL}/${run}`;
  const first = readdirSync(join(root, folder))
    .filter((name) => name.endsWith(".request.json"))
    .sort()[0];
  if (first === undefined) throw new DataError({ file: folder }, "holds no request");
  const file = `${folder}/${first}`;
  const saved = exactly(text(root, file));
  const body = isRecord(saved) ? saved["body"] : undefined;
  if (!isRecord(body)) throw new DataError({ file, field: "body" }, "must be an object");
  const messages = body["messages"];
  if (!Array.isArray(messages)) throw new DataError({ file, field: "body.messages" }, "must be a list");
  const shown = {
    ...body,
    model: MODEL,
    ...("system" in body ? { system: SYSTEM } : {}),
    messages: messages.map((one: { role: string }) => ({
      ...one,
      content: one.role === "system" ? SYSTEM : USER,
    })),
  };
  return JSON.stringify(shown, null, 2);
}

function bodyOf(root: string, runs: readonly string[]): string {
  const [first, ...others] = runs.map((run) => template(root, run));
  if (first === undefined || others.some((one) => one !== first))
    throw new DataError({ file: OFFICIAL }, "holds runs whose requests differ in more than their words");
  return first;
}

function settingOf(root: string, run: string): Setting {
  const at: At = { file: `${OFFICIAL}/${run}/run.json`, field: "settings" };
  const settings = (readJson(root, at.file).value as { settings?: unknown }).settings;
  if (!isRecord(settings)) throw new DataError(at, "must be an object");
  const model = str(settings["model"], field(at, "model"));
  if ("effort" in settings)
    return {
      model,
      effort: str(settings["effort"], field(at, "effort")),
      cap: int(settings["max_tokens"], field(at, "max_tokens")),
    };
  if (settings["think"] !== false) throw new DataError(at, "has a local model with its thinking on");
  return { model, effort: null, cap: int(settings["num_predict"], field(at, "num_predict")) };
}

// --- the runs ---------------------------------------------------------------

function runsOf(root: string): Run[] {
  const folders = readdirSync(join(root, OFFICIAL)).sort();
  const named = RUNS.map(([id]) => id as string).sort();
  if (folders.join() !== named.join())
    throw new DataError({ file: OFFICIAL }, "holds a run the page does not name, or lacks one it does");
  return RUNS.map(([id, what]) => {
    const files = readdirSync(join(root, OFFICIAL, id));
    const probe = what === "probe";
    const ends = (end: string) => files.filter((name) => name.endsWith(end)).sort();
    const replies = ends(probe ? ".probe-reply.json" : ".reply.json");
    const started = replies.map((name) => {
      const file = `${OFFICIAL}/${id}/${name}`;
      const saved = readJson(root, file).value as { provenance?: { started_utc?: unknown } };
      return probe ? str(saved.provenance?.started_utc, { file, field: "started_utc" }) : "";
    });
    const made = probe
      ? started.sort()[0]!
      : str((readJson(root, `${OFFICIAL}/${id}/run.json`).value as { created_utc?: unknown }).created_utc, {
          file: `${OFFICIAL}/${id}/run.json`,
          field: "created_utc",
        });
    return {
      id,
      what,
      day: made.slice(0, 10),
      requests: ends(probe ? ".probe-request.json" : ".request.json").length,
      replies: replies.length,
    };
  });
}

// --- the patients -----------------------------------------------------------

/** The first age in a description's first sentence. One description is of a group of people, and gives none. */
const AGE = /(\d+)[ -]?(year|yo|month)/;

function childrenOf(root: string): TestRecord["children"] {
  const ages = new Map<string, { years: number; months: number | null } | null>();
  for (const line of lines(root, TESTSET)) {
    const { patient_id: patient, user } = JSON.parse(line) as { patient_id: string; user: string };
    const opening = /\n0\. ([^\n]*)/.exec(user)?.[1];
    if (opening === undefined) throw new DataError({ file: TESTSET }, `has no first sentence for ${patient}`);
    const found = AGE.exec(opening);
    const number = Number(found?.[1]);
    ages.set(
      patient,
      found === null
        ? null
        : found[2] === "month"
          ? { years: number / 12, months: number }
          : { years: number, months: null },
    );
  }
  if ([...ages.values()].filter((age) => age === null).length !== 1)
    throw new DataError({ file: TESTSET }, "has other than one description without an age");
  const young = new Map([...ages].filter(([, age]) => age !== null && age.years < 18));
  const months = [...young.values()].flatMap((age) => (age!.months === null ? [] : [age!.months]));
  if (months.length === 0) throw new DataError({ file: TESTSET }, "has no child under a year old");
  return {
    patients: young.size,
    youngestMonths: Math.min(...months),
    oldestYears: Math.max(...[...young.values()].map((age) => age!.years)),
    judgments: lines(root, ALIGNMENT).filter((line) =>
      young.has((JSON.parse(line) as { patient_id: string }).patient_id),
    ).length,
  };
}

// --- what was left out ------------------------------------------------------

const REASONS: readonly (readonly [RegExp, LeftOut])[] = [
  [/^the criterion text is (?:missing|the single word)/, "no-rule"],
  [/^rule E: |^criterion \d+ would carry/, "shared"],
  [/^spans criterion |^rule F: contains one or more whole numbered criteria/, "spans"],
  [/^rule F: (?:not found|in the trial's raw text)/, "not-found"],
];

export function leftOutOf(reasons: readonly string[]): Record<LeftOut, number> {
  const counts = Object.fromEntries(LEFT_OUT.map((kind) => [kind, 0])) as Record<LeftOut, number>;
  for (const reason of reasons) {
    const kind = REASONS.find(([pattern]) => pattern.test(reason))?.[1];
    if (kind === undefined)
      throw new DataError({ file: "the results" }, "left a judgment out for a reason the page does not give");
    counts[kind] += 1;
  }
  return counts;
}

// --- the lock, the training and the money -----------------------------------

function lockOf(root: string): TestRecord["lock"] {
  const at: At = { file: LOCK };
  const { bytes, value } = readJson(root, LOCK);
  const top = value as { files?: unknown; sets?: unknown };
  if (!isRecord(top.files) || !isRecord(top.sets)) throw new DataError(at, "holds no files");
  const inSets = Object.entries(top.sets).map(([name, set]) => {
    const { files } = object(set, ["files", "sha256"], field(at, `sets.${name}`));
    return Object.keys(files as object).length;
  });
  return {
    files: Object.keys(top.files).length + inSets.reduce((sum, one) => sum + one, 0),
    sha256: sha256(bytes),
  };
}

function trainingOf(root: string): TestRecord["training"] {
  const at: At = { file: TRAINING };
  const summary = readJson(root, TRAINING).value as {
    counts: Record<"training" | "validation", Record<string, unknown>>;
    runs: Record<string, { replies: unknown; split: string }>;
  };
  const count = (split: "training" | "validation", kind: string) =>
    int(summary.counts[split][kind], field(at, `${split}.${kind}`));
  const calls = int(summary.runs["arm5-teacher-training"]?.replies, field(at, "runs"));
  const kinds = ["kept", "unparseable", "cut off", "tokenizer gap"] as const;
  if (kinds.reduce((sum, kind) => sum + count("training", kind), 0) !== calls)
    throw new DataError(at, "dropped an answer for a reason the page does not give");
  const tested = new Set(
    lines(root, TESTSET).map((line) => (JSON.parse(line) as { nct_id: string; patient_id: string }).nct_id),
  );
  const patients = new Set(
    lines(root, TESTSET).map((line) => (JSON.parse(line) as { patient_id: string }).patient_id),
  );
  const asked = ["arm5-teacher-training", "arm5-teacher-validation"].flatMap((run) =>
    readdirSync(join(root, DEVELOPMENT, run))
      .filter((name) => name.endsWith(".request.json"))
      .map((name) => name.split("__") as [string, string, string]),
  );
  if (asked.some(([patient]) => patients.has(patient)))
    throw new DataError({ file: DEVELOPMENT }, "was trained on a patient of the test");
  const shared = asked.filter(([, nct]) => tested.has(nct));
  const losses = readJson(root, LOSSES).value as {
    validation: Record<string, number>;
    chosen_epoch: unknown;
  };
  const chosen = int(losses.chosen_epoch, { file: LOSSES, field: "chosen_epoch" });
  const least = Object.entries(losses.validation).sort(([, a], [, b]) => a - b)[0]?.[0];
  if (least !== String(chosen)) throw new DataError({ file: LOSSES }, "kept a pass that did not do best");
  return {
    calls,
    kept: count("training", "kept"),
    unreadable: count("training", "unparseable"),
    cutOff: count("training", "cut off"),
    gap: count("training", "tokenizer gap"),
    held: count("validation", "kept"),
    shared: { requests: shared.length, trials: new Set(shared.map(([, nct]) => nct)).size },
    epochs: Object.keys(losses.validation).length,
    chosen,
  };
}

/** The charges of the ledger, added up by budget line in whole cents. */
function spendOf(root: string): TestRecord["spend"] {
  const cents = new Map<string, number>();
  let through = "";
  lines(root, LEDGER).forEach((line, index) => {
    if (index === 0) {
      if (!line.startsWith("date,kind,provider,line,amount_usd,"))
        throw new DataError({ file: LEDGER }, "has other columns");
      return;
    }
    const [date, kind, , budget, amount] = line.split(",") as [string, string, string, string, string];
    if (kind !== "charge") return;
    if (!/^\d+(?:\.\d{1,2})?$/.test(amount) || !/^\d+$/.test(budget))
      throw new DataError({ file: LEDGER, position: index + 1 }, "has a charge that cannot be read");
    cents.set(budget, (cents.get(budget) ?? 0) + Math.round(Number(amount) * 100));
    through = date;
  });
  const total = [...cents.values()].reduce((sum, one) => sum + one, 0);
  return {
    total: total / 100,
    lines: new Map([...cents].map(([budget, one]) => [budget, one / 100])),
    through,
  };
}

export function loadRecord(root: string, results: Results): TestRecord {
  const development = readdirSync(join(root, DEVELOPMENT));
  const training = development.filter((name) => name.startsWith("arm5-")).length;
  const haiku = RUNS.filter(([, what]) => what === "claude-haiku-5-5").map(([id]) => id);
  const setting = (run: string) => settingOf(root, run);
  return {
    runs: runsOf(root),
    development: { trial: development.length - training, training },
    settings: {
      "claude-opus-5-5": setting("eval-v1-opus"),
      "claude-sonnet-5-5": setting("eval-v1-sonnet"),
      "claude-haiku-5-5": setting("eval-v1-haiku"),
      "open-fine-tuned": setting("eval-v1-fine"),
      "open-base": setting("eval-v1-base"),
      teacher: setting("eval-v1-teacher"),
    },
    bodies: {
      claude: bodyOf(root, ["eval-v1-opus", "eval-v1-sonnet", ...haiku]),
      local: bodyOf(root, ["eval-v1-base", "eval-v1-fine", "eval-v1-teacher"]),
    },
    children: childrenOf(root),
    leftOut: leftOutOf(results.excluded),
    pieces: lines(root, ALIGNMENT).filter((line) => (JSON.parse(line) as { rule: string }).rule === "B")
      .length,
    lock: lockOf(root),
    training: trainingOf(root),
    spend: spendOf(root),
  };
}
