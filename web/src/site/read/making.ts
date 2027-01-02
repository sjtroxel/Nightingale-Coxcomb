/**
 * How the site's own words were made and checked, in numbers (Phase 6 Part B IMPLEMENTATION doc section 7), read from the
 * records the build already holds to the saved replies: the plain words beside the stories and in the search, the rehearsals
 * before them, the reading of the rules on new or returned cancer, and the measurement of the box for a reader's own words.
 *
 * None of these is a measure of how often the site is right. Nobody has written down the right answers.
 */
import { readdirSync } from "node:fs";
import { join } from "node:path";
import { names } from "../finder/rules";
import { titleSays } from "../finder/stage";
import type { Demo } from "./demo";
import type { Finder } from "./finder";
import { DataError, bool, field, int, isRecord, list, num, object, readJson, schema, str } from "./shape";
import type { At } from "./shape";
import { STAGE } from "./stage";

const FIGURES = "demo/figures.json";
const FINDER_FIGURES = "demo/finder/figures.json";
const ASKS = "demo/finder/asks-replaced.json";
const HELD = "demo/finder/held-back.json";
const REHEARSALS = "demo/finder/rehearsals";
const SITUATION = "demo/situation/result.json";
const TIMES = "demo/situation/preview-times.json";
const CASES = "demo/situation/cases";

/** One row of a bar that was written before anything was measured. */
export interface BarRow {
  key: string;
  bar: string;
  found: string;
  met: boolean;
}

interface Count {
  count: number;
  of: number;
}

/** What became of each line that was to have plain words in the search, in the order the page gives them. */
export const ENDS = ["shown", "reader", "called", "code", "planted", "last", "unread"] as const;
export type End = (typeof ENDS)[number];

/** The rows of the finder's rehearsal, by the names its file gives them. */
const REHEARSED = {
  "planted, turned round": "turned",
  "planted, other kinds": "other",
  "told backwards, past the reader": "backwards",
  "any serious fault, past the reader": "serious",
  "against their list or unclear, kept back": "odd",
  "true rules called something else": "miscalled",
  "lines lost to the code's checks": "lost",
  "whole calls lost": "calls",
  "money for the first two groups": "money",
} as const;

export interface Making {
  beside: {
    lines: number;
    judged: number;
    byCode: number;
    /** Lines that open or explain others, or say that there are no rules. */
    unlabeled: number;
    quoted: Count;
    absent: number;
    cited: Count;
    labeled: Count;
    made: number;
    /** What the code's checks let through, and so what the models read. */
    passed: number;
    third: number;
    wrongWords: number;
    wrongLabel: number;
    shown: number;
    smog: { atOrBelow: number; of: number; low: number; middle: number; high: number };
    fleschKincaid: { atOrBelow: number; of: number; middle: number };
  };
  draw: { drawn: number; left: number; leftOf: ReadonlyMap<string, number> };
  search: {
    cancers: number;
    pages: number;
    named: number;
    wider: number;
    whole: number;
    boxes: number;
    explained: number;
    lines: number;
    ends: Readonly<Record<End, number>>;
    backwards: number;
    orders: number;
    questions: number;
    instead: string;
  };
  rehearsals: readonly { number: number; met: boolean; rows: readonly BarRow[] }[];
  stage: {
    words: number;
    reasons: number;
    read: number;
    kept: number;
    dropped: number;
    title: number;
    rules: number;
    whole: number;
    none: number;
    /** One line that was dropped, and one that none of the words is in, in the trials' own words. */
    droppedLine: string;
    missedLine: string;
  };
  situation: {
    practice: number;
    measured: number;
    tries: readonly { met: boolean; rows: readonly BarRow[] }[];
    twice: Count;
    /** The rules said to have nothing beside them, of those drawn, when something was. */
    missed: Count;
    wait: { asked: number; within: number; later: number; middle: number; longest: number };
  };
}

const count = (value: unknown, at: At): Count => {
  if (!isRecord(value)) throw new DataError(at, "must be an object");
  return { count: int(value["count"], field(at, "count")), of: int(value["of"], field(at, "of")) };
};
/** A part of a file that holds more than the page needs; the Python that writes each file checks the whole of it. */
const part = (value: unknown, key: string, at: At): Record<string, unknown> => {
  const found = isRecord(value) ? value[key] : undefined;
  if (!isRecord(found)) throw new DataError(field(at, key), "must be an object");
  return found;
};

function besideOf(root: string): Making["beside"] {
  const at: At = { file: FIGURES };
  const { value } = readJson(root, FIGURES);
  if (!isRecord(value)) throw new DataError(at, "must be an object");
  schema(value["schema_version"], 1, at);
  const [explanations, judgments, lines, reading, reads] = (
    ["explanations", "judgments", "lines", "reading_level", "reads"] as const
  ).map((key) => part(value, key, at)) as [
    Record<string, unknown>,
    Record<string, unknown>,
    Record<string, unknown>,
    Record<string, unknown>,
    Record<string, unknown>,
  ];
  if (reads["explanations_shown_that_a_person_read"] !== 0)
    throw new DataError(field(at, "reads"), "says that a person read some, and the page says that none did");
  if (Object.keys(part(judgments, "changed_by_the_evidence_rule", at)).length > 0)
    throw new DataError(
      field(at, "judgments"),
      "has a label the evidence rule changed, and the page says none",
    );
  const role = (name: string) => int(part(lines, "by_role", at)[name], field(at, `lines.by_role.${name}`));
  const models = part(reads, "models", at);
  const withheld = part(reads, "withheld", at);
  const smog = part(reading, "smog_by_trial", at);
  const flesch = part(reading, "flesch_kincaid_by_explanation", at);
  const whole = (from: Record<string, unknown>, key: string) => int(from[key], field(at, key));
  const level = (from: Record<string, unknown>, key: string) => num(from[key], field(at, key));
  const out = {
    lines: whole(lines, "all"),
    judged: whole(lines, "judged_by_the_model"),
    byCode: whole(lines, "settled_in_code"),
    unlabeled: role("introduction") + role("note") + role("none"),
    quoted: count(judgments["quote_matches"], field(at, "quote_matches")),
    absent: whole(part(judgments, "failed_by_check", at), "position"),
    cited: count(
      judgments["nothing_in_the_way_with_a_cited_sentence"],
      field(at, "nothing_in_the_way_with_a_cited_sentence"),
    ),
    labeled: count(explanations["label_matches"], field(at, "label_matches")),
    made: whole(explanations, "made"),
    passed: count(explanations["passed_every_check"], field(at, "passed_every_check")).count,
    third: whole(models, "Gemini 4 Hydrogen"),
    wrongWords: whole(withheld, "a read found the explanation wrong"),
    wrongLabel: whole(withheld, "a read found the label wrong"),
    shown: count(explanations["shown"], field(at, "shown")).count,
    smog: {
      atOrBelow: whole(smog, "at_or_below_8"),
      of: whole(smog, "count"),
      low: level(smog, "lowest"),
      middle: level(smog, "median"),
      high: level(smog, "highest"),
    },
    fleschKincaid: {
      atOrBelow: whole(flesch, "at_or_below_8"),
      of: whole(flesch, "count"),
      middle: level(flesch, "median"),
    },
  };
  for (const model of ["Claude Opus 5.6", "GPT-6.2 Sol"])
    if (whole(models, model) !== out.passed)
      throw new DataError(field(at, "reads.models"), `does not have ${model} reading every one that passed`);
  if (
    out.judged + out.byCode + out.unlabeled !== out.lines ||
    out.quoted.of + out.absent !== out.judged ||
    out.passed - out.wrongWords - out.wrongLabel !== out.shown
  )
    throw new DataError(at, "has counts that do not add up the way the page says");
  return out;
}

function drawOf(root: string, demo: Demo): Making["draw"] {
  const leftOf = new Map<string, number>();
  let [drawn, left] = [0, 0];
  for (const [id, { sampled }] of demo.samples) {
    const file = `demo/first-draw/sample/${id}.json`;
    const first = readJson(root, file).value;
    const before = list(isRecord(first) ? first["sampled"] : null, str, { file, field: "sampled" });
    const gone = before.filter((nct) => !sampled.includes(nct)).length;
    if (before.length !== sampled.length) throw new DataError({ file }, "drew another number of trials");
    leftOf.set(id, gone);
    drawn += sampled.length;
    left += gone;
  }
  return { drawn, left, leftOf };
}

const BECAUSE: Readonly<Record<string, End>> = {
  shown: "shown",
  "a reader found something serious": "reader",
  "the writer called it something other than a rule": "called",
  "a check in code": "code",
  "a mistake was planted in it, so its own words were never read": "planted",
  "the last read found something serious": "last",
  "it was not read": "unread",
};

function searchOf(root: string, { cancers, trials }: Finder): Making["search"] {
  const at: At = { file: FINDER_FIGURES };
  const keys = [
    "by_run",
    "held_back_by_a_reader",
    "lines",
    "questions_replaced",
    "read_by_a_person",
  ] as const;
  const o = object(readJson(root, FINDER_FIGURES).value, [...keys, "schema_version", "trials"], at);
  schema(o.schema_version, 1, at);
  if (o.read_by_a_person !== 0)
    throw new DataError(at, "says that a person read some, and the page says that none did");
  const { in_all: inAll, ...rest } = part(o, "lines", at);
  const ends = Object.fromEntries(ENDS.map((end) => [end, 0])) as Record<End, number>;
  for (const [why, lines] of Object.entries(rest)) {
    const end = BECAUSE[why];
    if (end === undefined) throw new DataError(at, "held a line back for a reason the page does not give");
    ends[end] = int(lines, field(at, "lines"));
  }
  const lines = int(inAll, field(at, "lines.in_all"));
  if (ENDS.reduce((sum, end) => sum + ends[end], 0) !== lines)
    throw new DataError(at, "has lines that came to no end the page names");

  const held = object(readJson(root, HELD).value, ["lines", "schema_version"], { file: HELD });
  const faults = list(held.lines, (v, a) => str(isRecord(v) ? v["fault"] : null, a), { file: HELD });
  const asks = object(readJson(root, ASKS).value, ["instead", "lines", "schema_version"], { file: ASKS });
  const questions = list(asks.lines, (v) => v, { file: ASKS }).length;
  const explained = trials.filter((trial) => trial.explained).length;
  const named = trials.filter(({ study }) => cancers.cancers.some((cancer) => names(study, cancer))).length;
  const whole = trials.filter(({ rules }) => rules === null).length;
  if (
    faults.length !== ends.last ||
    questions !== o.questions_replaced ||
    explained !== part(o, "trials", at)["explained"]
  )
    throw new DataError(at, "does not agree with the files it was counted from");
  return {
    cancers: cancers.cancers.length,
    pages: trials.length,
    named,
    wider: trials.length - named,
    whole,
    boxes: trials.length - whole,
    explained,
    lines,
    ends,
    backwards: faults.filter((fault) => fault === "backwards").length,
    orders: faults.filter((fault) => fault === "tone").length,
    questions,
    instead: str(asks.instead, { file: ASKS, field: "instead" }),
  };
}

function rehearsalsOf(root: string): Making["rehearsals"] {
  const folders = readdirSync(join(root, REHEARSALS)).sort();
  if (folders.join() !== [1, 2, 3, 4, 5].map((n) => `rehearsal-${n}`).join())
    throw new DataError({ file: REHEARSALS }, "holds other than the five tries the page tells of");
  return folders.flatMap((folder, index) => {
    const files = readdirSync(join(root, REHEARSALS, folder));
    // The third and the fourth were stopped before the readers were asked, so they have no rows.
    if (files.includes("STOPPED.md")) return [];
    const at: At = { file: `${REHEARSALS}/${folder}/result.json` };
    const o = object(readJson(root, at.file).value, ["bar", "met", "run", "schema_version"], at);
    const rows = list(
      o.bar,
      (value, here): BarRow => {
        const row = object(value, ["bar", "found", "met", "what"], here);
        const key = REHEARSED[str(row.what, here) as keyof typeof REHEARSED];
        if (key === undefined) throw new DataError(here, "is a row the page does not name");
        return { key, bar: str(row.bar, here), found: str(row.found, here), met: bool(row.met, here) };
      },
      field(at, "bar"),
    );
    if (rows.length !== Object.keys(REHEARSED).length || rows.every(({ met }) => met) !== o.met)
      throw new DataError(at, "lacks a row, or is called met or missed against its rows");
    return [{ number: index + 1, met: bool(o.met, field(at, "met")), rows }];
  });
}

/** Two lines the page quotes, each with what makes it an example. */
const DROPPED = { nct: "NCT00900198", position: 23, why: "other" };
const MISSED = { nct: "NCT06533748", position: 5 };

function stageOf(root: string, { trials }: Finder): Making["stage"] {
  const at: At = { file: STAGE };
  const value = readJson(root, STAGE).value as {
    words: string[];
    reasons: Record<string, string>;
    trials: { nct_id: string; kept: number[]; dropped: Record<string, string> }[];
  };
  const kept = value.trials.reduce((sum, trial) => sum + trial.kept.length, 0);
  const dropped = value.trials.reduce((sum, trial) => sum + Object.keys(trial.dropped).length, 0);
  const groups = { title: 0, rules: 0, whole: 0, none: 0 };
  for (const { study, rules, stage } of trials)
    groups[
      titleSays(study).words.length > 0
        ? "title"
        : rules === null
          ? "whole"
          : stage.length > 0
            ? "rules"
            : "none"
    ] += 1;
  const lineOf = ({ nct, position }: { nct: string; position: number }) => {
    const found = trials
      .find(({ study }) => study.nct === nct)
      ?.rules?.lines.find((line) => line.position === position);
    if (found === undefined) throw new DataError({ ...at, trial: nct, position }, "is quoted and not there");
    return found.text;
  };
  const reading = value.trials.find(({ nct_id: nct }) => nct === DROPPED.nct);
  if (reading?.dropped[String(DROPPED.position)] !== DROPPED.why)
    throw new DataError({ ...at, trial: DROPPED.nct }, "no longer drops the line the page quotes");
  const missed = lineOf(MISSED);
  if (value.words.some((word) => missed.toLowerCase().includes(word)))
    throw new DataError({ ...at, trial: MISSED.nct }, "would not miss the line the page quotes");
  return {
    words: value.words.length,
    reasons: Object.keys(value.reasons).length,
    read: kept + dropped,
    kept,
    dropped,
    ...groups,
    droppedLine: lineOf(DROPPED),
    missedLine: missed,
  };
}

interface Timed {
  n: number;
  seconds: number;
  status: number;
}

function situationOf(root: string): Making["situation"] {
  const at: At = { file: SITUATION };
  const { value } = readJson(root, SITUATION);
  const tries = list(isRecord(value) ? value["tries"] : null, (v) => v, field(at, "tries")).map(
    (one, index) => {
      const here = field(at, `tries.${index}`);
      if (!isRecord(one)) throw new DataError(here, "must be an object");
      const rows = list(
        one["rows"],
        (row, where): BarRow => {
          const r = object(row, ["bar", "found", "met", "row", "what"], where);
          const key = str(r.row, where).replace(", ", "-");
          return { key, bar: str(r.bar, where), found: str(r.found, where), met: bool(r.met, where) };
        },
        field(here, "rows"),
      );
      return { met: bool(one["met"], here), rows, reported: part(one, "reported", here) };
    },
  );
  const last = tries[1];
  if (last === undefined || tries.length !== 2) throw new DataError(at, "holds other than two tries");
  const pair = (text: unknown): Count => {
    const found = /^(\d+) of (\d+)\b/.exec(str(text, at));
    if (found === null) throw new DataError(at, "has a count that cannot be read");
    return { count: Number(found[1]), of: Number(found[2]) };
  };
  const missed = tries.map(({ rows }) => rows.filter(({ met }) => !met).map(({ key }) => key));
  if (missed.map((keys) => keys.join("+")).join() !== "4+6,6")
    throw new DataError(at, "missed other rows than the page says");

  const cases = (set: string) => {
    const file = `${CASES}/${set}.json`;
    return list((readJson(root, file).value as { cases?: unknown }).cases, (v) => v, { file }).length;
  };

  const times = readJson(root, TIMES).value as { first_run: Timed[]; second_run: Timed[] };
  const answered = [...times.first_run, ...times.second_run].filter(({ status }) => status === 200);
  const later = times.first_run.filter(({ status }) => status === 429);
  const asked = times.first_run.length;
  const seconds = answered.map((one) => one.seconds).sort((a, b) => a - b);
  if (
    new Set(answered.map(({ n }) => n)).size !== asked ||
    answered.length !== asked ||
    later.map(({ n }) => n).join() !== times.second_run.map(({ n }) => n).join()
  )
    throw new DataError({ file: TIMES }, "does not have one answer for each reading");
  return {
    practice: cases("development"),
    measured: cases("b") + cases("reserve"),
    tries: tries.map(({ met, rows }) => ({ met, rows })),
    twice: pair(last.reported["the same pairs, asked twice"]),
    missed: pair(last.rows.find(({ key }) => key === "6")?.found),
    wait: {
      asked,
      within: seconds.filter((one) => one <= 20).length,
      later: later.length,
      middle: (seconds[asked / 2 - 1]! + seconds[asked / 2]!) / 2,
      longest: seconds.at(-1)!,
    },
  };
}

export function loadMaking(root: string, demo: Demo, finder: Finder): Making {
  return {
    beside: besideOf(root),
    draw: drawOf(root, demo),
    search: searchOf(root, finder),
    rehearsals: rehearsalsOf(root),
    stage: stageOf(root, finder),
    situation: situationOf(root),
  };
}
