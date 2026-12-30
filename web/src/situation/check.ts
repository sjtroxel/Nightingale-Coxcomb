/**
 * The check on what the model answered (Phase 6.6 IMPLEMENTATION doc section 7). It is the only way from the model to the
 * page, and only numbers can pass it. The model must answer for every rule, even with no sentence: a rule it skipped would
 * otherwise read "nothing you wrote is about this", which nobody would have checked. One fault throws the whole answer away.
 */
import { MAX_BESIDE } from "./contract.js";
import type { Pair } from "./contract.js";

const isRecord = (value: unknown): value is Record<string, unknown> =>
  typeof value === "object" && value !== null && !Array.isArray(value);

const only = (value: Record<string, unknown>, keys: readonly string[]) =>
  Object.keys(value).sort().join() === [...keys].sort().join();

/**
 * The rules that have a sentence beside them, in the trial's order; null when the answer can't be used. `rules` are the
 * positions the model was asked about, and `sentences` how many the parent wrote.
 */
export function checkAnswer(text: string, rules: readonly number[], sentences: number): Pair[] | null {
  let value: unknown;
  try {
    value = JSON.parse(text);
  } catch {
    return null;
  }
  if (!isRecord(value) || !only(value, ["rules"]) || !Array.isArray(value["rules"])) return null;
  const answered = new Map<number, number[]>();
  for (const item of value["rules"] as unknown[]) {
    if (!isRecord(item) || !only(item, ["rule", "sentences"])) return null;
    const { rule, sentences: own } = item;
    if (typeof rule !== "number" || answered.has(rule) || !Array.isArray(own)) return null;
    for (const n of own as unknown[])
      if (typeof n !== "number" || !Number.isSafeInteger(n) || n < 1 || n > sentences) return null;
    answered.set(
      rule,
      [...new Set(own as number[])].slice(0, MAX_BESIDE).sort((a, b) => a - b),
    );
  }
  if (answered.size !== rules.length || !rules.every((rule) => answered.has(rule))) return null;
  return rules.map((rule): Pair => [rule, answered.get(rule)!]).filter(([, own]) => own.length > 0);
}
