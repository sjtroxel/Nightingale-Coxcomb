import raw from "./data/page.json";

/** The schema this page reads. `make score` writes `data/page.json` under it (Phase 1.5 IMPLEMENTATION doc section 11). */
export const PAGE_SCHEMA = "nightingale-coxcomb/page/v1";

export interface Interval {
  low: number;
  high: number;
  /** The confidence level, as a proportion (0.95). Shown by the slot {level}, so his gloss never types it. */
  level: number;
}

/** One figure: `count` of `of` judgments agreed, as a proportion `value`, with its interval. */
export interface Figure {
  count: number;
  of: number;
  value: number;
  interval: Interval;
}

/**
 * What the page uses of `data/page.json`, and only that. The file also holds the re-score after the exclusions, the
 * label file's revision and hash and the instrument's hashes; the page shows none of them (section 12.1), so the
 * reader does not read them.
 */
export interface Page {
  /** GPT-4's answers as NIH published them, scored on every one of the label file's judgments. */
  figure: Figure;
  /** The figure NIH published for the same answers, as a proportion to three places. */
  publishedAccuracy: number;
}

export class PageDataError extends Error {
  constructor(message: string) {
    super(`page.json: ${message}`);
    this.name = "PageDataError";
  }
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function record(value: unknown, path: string): Record<string, unknown> {
  if (value === undefined) throw new PageDataError(`"${path}" is missing`);
  if (!isRecord(value)) throw new PageDataError(`"${path}" must be an object`);
  return value;
}

function member(parent: Record<string, unknown>, key: string, path: string): unknown {
  if (!(key in parent)) throw new PageDataError(`"${path}" is missing`);
  return parent[key];
}

function count(value: unknown, path: string): number {
  if (typeof value !== "number" || !Number.isSafeInteger(value) || value < 0)
    throw new PageDataError(`"${path}" must be a non-negative integer`);
  return value;
}

function proportion(value: unknown, path: string): number {
  if (typeof value !== "number" || !Number.isFinite(value) || value < 0 || value > 1)
    throw new PageDataError(`"${path}" must be a number from 0 to 1`);
  return value;
}

function readFigure(value: unknown, path: string): Figure {
  const figure = record(value, path);
  const correct = count(member(figure, "count", `${path}.count`), `${path}.count`);
  const of = count(member(figure, "of", `${path}.of`), `${path}.of`);
  if (of === 0 || correct > of) throw new PageDataError(`"${path}" has count ${correct} of ${of}`);
  const estimate = proportion(member(figure, "value", `${path}.value`), `${path}.value`);
  // The figure is shown with its interval: the sentence around it says "(its interval)", so a null interval is a
  // refusal, not a shorter sentence. (A figure with no interval shown as its count alone is for Phase 6's many
  // figures, and is not built here.)
  const intervalValue = member(figure, "interval", `${path}.interval`);
  if (intervalValue === null)
    throw new PageDataError(`"${path}.interval" is null; the page needs a figure with its interval`);
  const interval = record(intervalValue, `${path}.interval`);
  const low = proportion(member(interval, "low", `${path}.interval.low`), `${path}.interval.low`);
  const high = proportion(member(interval, "high", `${path}.interval.high`), `${path}.interval.high`);
  if (low > high) throw new PageDataError(`"${path}.interval" has low ${low} above high ${high}`);
  const level = proportion(member(interval, "level", `${path}.interval.level`), `${path}.interval.level`);
  if (level === 0 || level === 1)
    throw new PageDataError(`"${path}.interval.level" must be between 0 and 1, not ${level}`);
  // The file rounds every float to six places, so the value is the count over the total to within half a millionth.
  if (Math.abs(estimate - correct / of) > 5e-7 + 1e-12)
    throw new PageDataError(`"${path}.value" ${estimate} is not ${correct} of ${of}`);
  return { count: correct, of, value: estimate, interval: { low, high, level } };
}

/** Reads the page's data, and refuses anything the page cannot show, naming the key. */
export function readPage(value: unknown): Page {
  const file = record(value, "(file)");
  const schema = member(file, "schema", "schema");
  if (schema !== PAGE_SCHEMA)
    throw new PageDataError(`"schema" is ${JSON.stringify(schema)}, expected "${PAGE_SCHEMA}"`);
  const figure = readFigure(member(file, "gpt4_all_judgments", "gpt4_all_judgments"), "gpt4_all_judgments");
  const publishedAccuracy = proportion(
    member(file, "published_accuracy", "published_accuracy"),
    "published_accuracy",
  );
  return { figure, publishedAccuracy };
}

export const page: Page = readPage(raw);
