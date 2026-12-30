/**
 * What the page sends to the function and what it gets back (Phase 6.6 IMPLEMENTATION doc sections 7 and 8). Both sides read
 * it from here, so they can't disagree. The files in this folder that the function loads name each other with `.js`:
 * Node runs them one by one on the server, where a name without its ending is not found.
 */

/** With its last slash: the site sends every address without one through a redirect. */
export const ADDRESS = "/api/beside/";
export const VERSION = 1;

export const MAX_CHARACTERS = 3_000;
export const MAX_SENTENCES = 60;
/** More than three of a parent's sentences beside one rule are not shown. */
export const MAX_BESIDE = 3;
export const MAX_BODY_BYTES = 16 * 1024;

export interface Asked {
  version: typeof VERSION;
  /** The trial's number. It travels here and not in the address, so the host's log can't say which trial was read. */
  nct: string;
  /** The sum of the rules the page shows (`finder/text.ts`), so a page left open can't be answered from other rules. */
  sum: string;
  /** What the parent wrote, cut into sentences. Sentence 1 is the first. */
  sentences: string[];
  /** The box beside the button, checked for this send. */
  consent: true;
}

/** Why there is no answer. The page has a sentence for each. */
export const REASONS = [
  "off",
  "day",
  "month",
  "address",
  "old-page",
  "bad-request",
  "no-answer",
  "unreadable",
] as const;
export type Reason = (typeof REASONS)[number];

/** A rule's position in the trial, and the sentences beside it. A rule with none is not listed. */
export type Pair = [rule: number, sentences: number[]];

export type Answer =
  { version: typeof VERSION; beside: Pair[] } | { version: typeof VERSION; reason: Reason };
export type Opening = { version: typeof VERSION; open: true } | { version: typeof VERSION; reason: Reason };

const isRecord = (value: unknown): value is Record<string, unknown> =>
  typeof value === "object" && value !== null && !Array.isArray(value);

const has = (value: Record<string, unknown>, keys: readonly string[]) =>
  Object.keys(value).sort().join() === [...keys].sort().join();

const isWhole = (value: unknown): value is number => Number.isSafeInteger(value);

/** The request if it is exactly what the page sends, and null if it differs in anything. */
export function readAsked(value: unknown): Asked | null {
  if (!isRecord(value) || !has(value, ["version", "nct", "sum", "sentences", "consent"])) return null;
  const { version, nct, sum, sentences, consent } = value;
  if (version !== VERSION || consent !== true) return null;
  if (typeof nct !== "string" || !/^NCT\d{8}$/.test(nct)) return null;
  if (typeof sum !== "string" || !/^\d{1,7}-[0-9a-f]{1,8}$/.test(sum)) return null;
  if (!Array.isArray(sentences) || sentences.length < 1 || sentences.length > MAX_SENTENCES) return null;
  let characters = 0;
  for (const sentence of sentences as unknown[]) {
    if (typeof sentence !== "string" || sentence.trim() === "") return null;
    characters += sentence.length;
  }
  if (characters > MAX_CHARACTERS) return null;
  return { version, nct, sum, sentences: sentences as string[], consent };
}

/**
 * The function's reply as the page may use it: pairs that name rules this page shows and sentences the parent wrote, or a
 * reason. The function has checked all of it already; the page trusts nobody with what it puts beside a rule.
 */
export function readAnswer(
  value: unknown,
  rules: ReadonlySet<number>,
  sentences: number,
): { beside: Pair[] } | { reason: Reason } {
  const unreadable = { reason: "unreadable" } as const;
  if (!isRecord(value) || value["version"] !== VERSION) return unreadable;
  if (has(value, ["version", "reason"])) {
    const reason = REASONS.find((known) => known === value["reason"]);
    return reason === undefined ? unreadable : { reason };
  }
  if (!has(value, ["version", "beside"]) || !Array.isArray(value["beside"])) return unreadable;
  const beside: Pair[] = [];
  const seen = new Set<number>();
  for (const pair of value["beside"] as unknown[]) {
    if (!Array.isArray(pair) || pair.length !== 2) return unreadable;
    const [rule, own] = pair as [unknown, unknown];
    if (!isWhole(rule) || !rules.has(rule) || seen.has(rule)) return unreadable;
    if (!Array.isArray(own) || own.length < 1 || own.length > MAX_BESIDE) return unreadable;
    if (new Set(own).size !== own.length) return unreadable;
    if (!own.every((n) => isWhole(n) && n >= 1 && n <= sentences)) return unreadable;
    seen.add(rule);
    beside.push([rule, own as number[]]);
  }
  return { beside };
}
