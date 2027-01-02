/**
 * The benchmark's results (Phase 6 Part B IMPLEMENTATION doc section 4), from the files `make results-check` rebuilds from the
 * saved replies. `eval-v1-arm5.json` holds all five setups and the two references; the two extras files hold the five
 * Haiku runs, the tokens and the prices. Nothing is computed here but the sum of a setup's unusable answers: every
 * share, interval and wording is the file's own, and a share that is not its count over its total is refused.
 */
import { DataError, bool, field, int, list, num, object, oneOf, readJson, str } from "./shape";
import type { At } from "./shape";

const RESULTS = "benchmark/results/eval-v1-arm5.json";
const EXTRAS = "benchmark/results/eval-v1-extras.json";
const FINE_EXTRAS = "benchmark/results/eval-v1-arm5-extras.json";

/**
 * The five setups in the order every page shows them: the Claude models from the largest to the smallest, then the free
 * model fine-tuned and as published. The order was chosen for that, and not by score.
 */
export const SETUPS = [
  "claude-opus-5-5",
  "claude-sonnet-5-5",
  "claude-haiku-5-5",
  "open-fine-tuned",
  "open-base",
] as const;
export const REFERENCES = ["teacher", "gpt-4"] as const;
export type SetupId = (typeof SETUPS)[number];
export type ScoredId = SetupId | (typeof REFERENCES)[number];
const SCORED: readonly ScoredId[] = [...SETUPS, ...REFERENCES];

/** The kinds of answer that could not be used, in the order of `planning/07` section 6.1. */
export const UNUSABLE = [
  "unparseable",
  "missing",
  "invalid label",
  "cut off",
  "refused",
  "no reply",
] as const;
export type Unusable = (typeof UNUSABLE)[number];

export interface Interval {
  low: number;
  high: number;
  level: number;
}

export interface Share {
  count: number;
  of: number;
  value: number;
  interval: Interval;
}

export interface Cost {
  /** Dollars for 1,000 judgments. */
  batchPer1000: number;
  standardPer1000: number;
  batchTotal: number;
  /** The requests the setup was sent. */
  calls: number;
}

export type Time =
  | { kind: "batch"; seconds: readonly number[] }
  | { kind: "local"; device: string; perJudgment: number; perCall: number };

export interface Scored {
  id: ScoredId;
  accuracy: Share;
  inclusion: Share;
  exclusion: Share;
  parsedOnly: Share;
  /** Of the judgments the physicians called "not enough information", those the setup called the same. */
  notEnough: Share;
  /** How often the setup said "not enough information" at all, right or wrong: two columns of the file's own tables, added up. */
  notEnoughSaid: number;
  /** Of the judgments where the physicians said a rule keeps the patient out, those the setup caught. */
  keptOutFound: Share;
  /** Of the rules the setup said keep the patient out, those the physicians said the same of. */
  keptOutRight: Share;
  wrongLabel: Share;
  unusable: Readonly<Record<Unusable, Share>>;
  /** All kinds of unusable answers together. */
  unusableCount: number;
  cost: Cost | null;
  time: Time | null;
  /** What the setup cost once, in dollars, as the file writes it. */
  oneTimeUsd: string | null;
}

export interface Difference {
  a: ScoredId;
  b: ScoredId;
  /** `a` less `b`, as a proportion. */
  value: number;
  interval: Interval;
  countA: number;
  countB: number;
  of: number;
}

export interface Primary extends Difference {
  name: "P1" | "P2" | "P3";
  /** The rule's own words for what the interval shows (`planning/07` section 7.2). */
  wording: string;
  /** The smallest difference the benchmark could reliably see, as found after the runs. */
  detectable: number;
  /** The share of the judgments where one of the two was right and the other wrong, which that rests on. */
  differ: number;
  /** The judgments both setups' answers could be used on, and how many each had right. */
  both: { n: number; a: Share; b: Share };
}

export interface Tokens {
  mean: number;
  median: number;
}

export interface Results {
  n: number;
  patients: number;
  redraws: number;
  /** The number that the draws start from. */
  seed: number;
  floor: Share;
  scored: Readonly<Record<ScoredId, Scored>>;
  primaries: readonly Primary[];
  secondaries: readonly Difference[];
  /** The teacher less the free model, and whether the rule that had to hold before any training was paid for did. */
  teacherRule: Difference & { holds: boolean };
  /** As guessed before any run. */
  detectableBefore: number;
  /** What that guess took for the share of judgments where two setups would differ. */
  differBefore: number;
  /** How often a difference of that size would be found. */
  power: number;
  /** The five runs of Haiku, in the order they ran; the first is the official one. */
  haikuRuns: readonly Share[];
  haikuRange: number;
  haikuAllAgree: { count: number; of: number; value: number };
  /** The days the Claude models and the free model ran, and the fine-tuned one. */
  days: { first: string; fine: string };
  /** The day the prices were read. */
  pricesRead: string;
  /** Tokens a call: what a Claude model thought and wrote, and what a local one wrote with thinking off. */
  tokens: Readonly<Record<SetupId, { thinking: Tokens | null; written: Tokens }>>;
  probe: { probed: number; matched: number };
  excluded: readonly string[];
}

/** The file rounds to six places, so a share is its count over its total to within half a millionth. */
const near = (a: number, b: number) => Math.abs(a - b) <= 5e-7 + 1e-12;

function interval(value: unknown, at: At): Interval {
  const o = object(value, ["high", "level", "low"], at);
  const read = {
    low: num(o.low, field(at, "low")),
    high: num(o.high, field(at, "high")),
    level: num(o.level, field(at, "level")),
  };
  if (read.low > read.high) throw new DataError(at, "has its ends the wrong way round");
  if (read.level <= 0.5 || read.level >= 1) throw new DataError(at, "has a level that is not one");
  return read;
}

function share(value: unknown, at: At): Share {
  const o = object(value, ["count", "interval", "left_out", "of", "value"], at);
  const read = {
    count: int(o.count, field(at, "count")),
    of: int(o.of, field(at, "of")),
    value: num(o.value, field(at, "value")),
    interval: interval(o.interval, field(at, "interval")),
  };
  if (int(o.left_out, field(at, "left_out")) !== 0)
    throw new DataError(at, "left re-draws out, which the pages do not say");
  if (read.of <= 0 || !near(read.value, read.count / read.of))
    throw new DataError(at, "is not its count over its total");
  return read;
}

const dollars = (value: unknown, at: At): string => {
  const text = str(value, at);
  if (!/^\d+\.\d+$/.test(text)) throw new DataError(at, "is not a sum of money");
  return text;
};

function cost(value: unknown, n: number, at: At): Cost | null {
  if (value === null) return null;
  const o = object(value, ["batch", "standard"], at);
  const read = (kind: "batch" | "standard") => {
    const where = field(at, kind);
    const one = object(o[kind], ["calls", "n", "per_1000", "per_judgment", "total"], where);
    if (int(one.n, field(where, "n")) !== n) throw new DataError(where, "is over another count");
    return {
      per1000: Number(dollars(one.per_1000, field(where, "per_1000"))),
      total: Number(dollars(one.total, field(where, "total"))),
      calls: int(one.calls, field(where, "calls")),
    };
  };
  const [batch, standard] = [read("batch"), read("standard")];
  return {
    batchPer1000: batch.per1000,
    standardPer1000: standard.per1000,
    batchTotal: batch.total,
    calls: batch.calls,
  };
}

function time(value: unknown, at: At): Time | null {
  if (value === null) return null;
  const kind = (value as { kind?: unknown }).kind;
  if (kind === "batch") {
    const o = object(value, ["batch_seconds", "kind"], at);
    return { kind, seconds: list(o.batch_seconds, num, field(at, "batch_seconds")) };
  }
  const o = object(
    value,
    [
      "calls",
      "device",
      "kind",
      "load_seconds",
      "n",
      "per_call_seconds",
      "per_judgment_seconds",
      "total_seconds",
    ],
    at,
  );
  return {
    kind: oneOf(o.kind, ["local"], field(at, "kind")),
    device: str(o.device, field(at, "device")),
    perJudgment: num(o.per_judgment_seconds, field(at, "per_judgment_seconds")),
    perCall: num(o.per_call_seconds, field(at, "per_call_seconds")),
  };
}

const NOT_ENOUGH = "not enough information";

/** The setup's answers of one kind, over every answer the physicians gave. */
function said(value: unknown, answer: string, at: At): number {
  const tables = object(value, ["exclusion", "inclusion"], at);
  return Object.entries(tables).reduce((sum, [name, table]) => {
    const where = field(at, name);
    const { cells, columns } = object(table, ["cells", "columns", "rows"], where);
    const index = list(columns, str, field(where, "columns")).indexOf(answer);
    if (index < 0) throw new DataError(where, "has no column for an answer the page counts");
    const rows = list(cells, (row, place) => list(row, int, place), field(where, "cells"));
    return sum + rows.reduce((total, row) => total + row[index]!, 0);
  }, 0);
}

function scored(value: unknown, id: ScoredId, n: number, at: At): Scored {
  const o = object(value, ["cost", "figures", "gpt4_anchoring", "one_time_costs", "role", "time"], at);
  const role = (REFERENCES as readonly string[]).includes(id) ? "reference" : "arm";
  if (o.role !== role) throw new DataError(field(at, "role"), `is not "${role}"`);
  const within = field(at, "figures");
  const f = object(
    o.figures,
    [
      "accuracy",
      "confusion",
      "evidence",
      "exclusion",
      "inclusion",
      "n",
      "nei_recall",
      "parsed_only",
      "rates",
      "ruling_out_precision",
      "ruling_out_recall",
    ],
    within,
  );
  const rates = object(f.rates, [...UNUSABLE, "wrong label"], field(within, "rates"));
  const rate = (kind: Unusable | "wrong label") => share(rates[kind], field(within, `rates.${kind}`));
  const unusable = Object.fromEntries(UNUSABLE.map((kind) => [kind, rate(kind)])) as Record<Unusable, Share>;
  const read = (name: keyof typeof f) => share(f[name], field(within, name));
  const [accuracy, wrongLabel] = [read("accuracy"), rate("wrong label")];
  const unusableCount = UNUSABLE.reduce((sum, kind) => sum + unusable[kind].count, 0);
  if (accuracy.of !== n || accuracy.count + wrongLabel.count + unusableCount !== n)
    throw new DataError(within, "has answers that do not add up to the count");
  const once = o.one_time_costs;
  return {
    id,
    accuracy,
    inclusion: read("inclusion"),
    exclusion: read("exclusion"),
    parsedOnly: read("parsed_only"),
    notEnough: read("nei_recall"),
    notEnoughSaid: said(f.confusion, NOT_ENOUGH, field(within, "confusion")),
    keptOutFound: read("ruling_out_recall"),
    keptOutRight: read("ruling_out_precision"),
    wrongLabel,
    unusable,
    unusableCount,
    cost: cost(o.cost, n, field(at, "cost")),
    time: time(o.time, field(at, "time")),
    oneTimeUsd:
      once === null
        ? null
        : dollars(
            object(once, ["items", "total_usd"], field(at, "one_time_costs")).total_usd,
            field(at, "one_time_costs.total_usd"),
          ),
  };
}

function difference(
  value: unknown,
  ids: { a: unknown; b: unknown },
  all: Readonly<Record<ScoredId, Scored>>,
  n: number,
  at: At,
): Difference {
  const keys = [
    "denominator_a",
    "denominator_b",
    "interval",
    "left_out",
    "numerator_a",
    "numerator_b",
    "value",
  ] as const;
  const o = object(value, keys, at);
  const read = {
    a: oneOf(ids.a, SCORED, field(at, "a")),
    b: oneOf(ids.b, SCORED, field(at, "b")),
    value: num(o.value, field(at, "value")),
    interval: interval(o.interval, field(at, "interval")),
    countA: int(o.numerator_a, field(at, "numerator_a")),
    countB: int(o.numerator_b, field(at, "numerator_b")),
    of: int(o.denominator_a, field(at, "denominator_a")),
  };
  if (
    read.of !== n ||
    o.denominator_b !== n ||
    o.left_out !== 0 ||
    read.countA !== all[read.a].accuracy.count ||
    read.countB !== all[read.b].accuracy.count ||
    !near(read.value, (read.countA - read.countB) / n)
  )
    throw new DataError(at, "is not the difference of the two setups' own counts");
  return read;
}

function tokens(value: unknown, at: At): Tokens {
  const o = object(value, ["largest", "mean", "median", "replies"], at);
  return { mean: num(o.mean, field(at, "mean")), median: num(o.median, field(at, "median")) };
}

/** `root` is the repository's root. */
export function loadResults(root: string): Results {
  const at: At = { file: RESULTS };
  const top = object(
    readJson(root, RESULTS).value,
    [
      "comparisons",
      "excluded",
      "floor",
      "inputs",
      "instrument",
      "memorization",
      "n",
      "redraws",
      "results",
      "schema",
    ],
    at,
  );
  oneOf(top.schema, ["nightingale-coxcomb/results/v1"], field(at, "schema"));
  const n = int(top.n, field(at, "n"));
  const results = object(top.results, SCORED, field(at, "results"));
  const all = Object.fromEntries(
    SCORED.map((id) => [id, scored(results[id], id, n, field(at, `results.${id}`))]),
  ) as Record<ScoredId, Scored>;

  const within = field(at, "comparisons");
  const compared = object(
    top.comparisons,
    ["before_run", "n", "primaries", "secondaries", "teacher_rule"],
    within,
  );
  const before = object(
    compared.before_run,
    ["alpha", "d", "k", "line_only", "n", "power", "with_power"],
    within,
  );
  const primaries = list(
    compared.primaries,
    (value, where): Primary => {
      const o = object(value, ["a", "b", "missing", "name", "result"], where);
      const result = object(o.result, ["comparison", "detectable", "jointly_parsed", "wording"], where);
      const comparison = object(result.comparison, ["a", "b", "difference", "gpt4_anchoring"], where);
      const both = object(result.jointly_parsed, ["a", "b", "n"], field(where, "jointly_parsed"));
      const detectable = object(result.detectable, ["d", "k", "line_only", "with_power"], where);
      const read = difference(comparison.difference, { a: o.a, b: o.b }, all, n, where);
      const wording = oneOf(
        result.wording,
        ["distinguishable on this benchmark", "not distinguishable on this benchmark"],
        field(where, "wording"),
      );
      // The rule of `planning/07` section 7.2, held against the file's own words.
      if (!wording.startsWith("not ") !== (read.interval.low > 0 || read.interval.high < 0))
        throw new DataError(where, "has words that are not its interval's");
      return {
        ...read,
        name: oneOf(o.name, ["P1", "P2", "P3"], field(where, "name")),
        wording,
        detectable: num(detectable.with_power, field(where, "detectable")),
        differ: num(detectable.d, field(where, "detectable")),
        both: {
          n: int(both.n, field(where, "jointly_parsed.n")),
          a: share(both.a, field(where, "jointly_parsed.a")),
          b: share(both.b, field(where, "jointly_parsed.b")),
        },
      };
    },
    field(within, "primaries"),
  );
  if (primaries.map((one) => one.name).join() !== "P1,P2,P3")
    throw new DataError(within, "does not hold the three comparisons, in order");

  const ruleAt = field(within, "teacher_rule");
  const rule = object(compared.teacher_rule, ["comparison", "holds"], ruleAt);
  const ruled = object(rule.comparison, ["a", "b", "difference", "gpt4_anchoring"], ruleAt);
  const teacher = difference(ruled.difference, { a: ruled.a, b: ruled.b }, all, n, ruleAt);
  const holds = bool(rule.holds, ruleAt);
  if (holds !== teacher.interval.low > 0) throw new DataError(ruleAt, "does not follow from its interval");

  const extrasAt: At = { file: EXTRAS };
  const extras = object(
    readJson(root, EXTRAS).value,
    ["haiku_runs", "n", "probe_not_counted", "runs", "schema", "tokens"],
    extrasAt,
  );
  oneOf(extras.schema, ["nightingale-coxcomb/eval-v1-extras/1"], field(extrasAt, "schema"));
  const haikuAt = field(extrasAt, "haiku_runs");
  const haiku = object(extras.haiku_runs, ["all_agree", "range", "runs"], haikuAt);
  const agree = object(haiku.all_agree, ["count", "of", "value"], haikuAt);
  const haikuRuns = list(
    haiku.runs,
    (value, where) => share(object(value, ["accuracy", "run_id"], where).accuracy, where),
    field(haikuAt, "runs"),
  );
  if (haikuRuns[0]?.count !== all["claude-haiku-5-5"].accuracy.count)
    throw new DataError(haikuAt, "has a first run that is not the official one");
  const runs = extras.runs as Record<string, { prices: { date_read: unknown } | null }>;
  const days = new Set(
    Object.values(runs).flatMap(({ prices }) => (prices === null ? [] : [prices.date_read])),
  );
  if (days.size !== 1) throw new DataError(field(extrasAt, "runs"), "has prices of more than one day");

  const fineAt: At = { file: FINE_EXTRAS };
  const fine = object(readJson(root, FINE_EXTRAS).value, ["fine", "n", "schema", "teacher"], fineAt);
  const counted = extras.tokens as Record<string, Record<string, unknown>>;
  const fineTokens = (fine.fine as { tokens: Record<string, unknown> }).tokens;
  const written = Object.fromEntries(
    SETUPS.map((id) => {
      const where = field(extrasAt, `tokens.${id}`);
      if (id === "open-fine-tuned")
        return [id, { thinking: null, written: tokens(fineTokens["eval_count"], field(fineAt, "tokens")) }];
      const one = counted[id] ?? {};
      if (id === "open-base") return [id, { thinking: null, written: tokens(one["eval_count"], where) }];
      return [id, { thinking: tokens(one["thinking"], where), written: tokens(one["visible"], where) }];
    }),
  ) as Results["tokens"];

  const dayOf = (run: string): string => {
    const file = `benchmark/runs/official/${run}/run.json`;
    const made = (readJson(root, file).value as { created_utc?: unknown }).created_utc;
    return str(made, { file, field: "created_utc" }).slice(0, 10);
  };
  const first = new Set(["haiku", "sonnet", "opus", "base"].map((run) => dayOf(`eval-v1-${run}`)));
  if (first.size !== 1) throw new DataError(at, "has first runs of more than one day");

  const redraws = object(top.redraws, ["count", "patients", "seed"], field(at, "redraws"));
  const probe = object(
    top.memorization,
    ["entries", "matched", "not_probed", "probed"],
    field(at, "memorization"),
  );
  return {
    n,
    patients: int(redraws.patients, field(at, "redraws.patients")),
    redraws: int(redraws.count, field(at, "redraws.count")),
    seed: int(redraws.seed, field(at, "redraws.seed")),
    floor: share(top.floor, field(at, "floor")),
    scored: all,
    primaries,
    secondaries: list(
      compared.secondaries,
      (value, where) => {
        const o = object(value, ["a", "b", "difference", "gpt4_anchoring"], where);
        return difference(o.difference, { a: o.a, b: o.b }, all, n, where);
      },
      field(within, "secondaries"),
    ),
    teacherRule: { ...teacher, holds },
    detectableBefore: num(before.with_power, field(within, "before_run")),
    differBefore: num(before.d, field(within, "before_run")),
    power: num(before.power, field(within, "before_run")),
    haikuRuns,
    haikuRange: num(haiku.range, field(haikuAt, "range")),
    haikuAllAgree: {
      count: int(agree.count, haikuAt),
      of: int(agree.of, haikuAt),
      value: num(agree.value, haikuAt),
    },
    days: { first: [...first][0]!, fine: dayOf("eval-v1-fine") },
    pricesRead: str([...days][0], field(extrasAt, "runs")),
    tokens: written,
    probe: { probed: int(probe.probed, at), matched: int(probe.matched, at) },
    excluded: list(
      top.excluded,
      (value, where) =>
        str(
          object(value, ["annotation_id", "patient_id", "reason", "source", "trial_id"], where).reason,
          where,
        ),
      field(at, "excluded"),
    ),
  };
}
