/**
 * Who reads the parent's sentences beside the rules. The real one asks the model (Phase 6.6 step 3). This one is made up: it calls
 * nobody, so the function can be tried whole on a preview and in tests before any model is asked.
 */
import type { PackedTrial } from "./rules.js";
import { rulesOf } from "./rules.js";

export type Read =
  /** What the model wrote, exactly. Only `checkAnswer` may look at it. */
  | { text: string; tokens?: { in: number; out: number } }
  /** The month's maximum is met; or no answer came. */
  | { failed: "month" | "no-answer" };

export type Reader = (trial: PackedTrial, sentences: readonly string[], signal: AbortSignal) => Promise<Read>;

const wordsOf = (text: string) => new Set(text.toLowerCase().match(/[a-z]{5,}/g) ?? []);

/** Puts a sentence beside a rule when they share a word of five letters or more. It knows nothing of medicine. */
export const madeUpReader: Reader = async (trial, sentences) => {
  const said = sentences.map(wordsOf);
  const textOf = new Map(trial.lines.map(({ position, text }) => [position, text]));
  const rules = rulesOf(trial).map((rule) => {
    const words = wordsOf(textOf.get(rule)!);
    const own = said.flatMap((mine, index) => ([...mine].some((word) => words.has(word)) ? [index + 1] : []));
    return { rule, sentences: own };
  });
  return { text: JSON.stringify({ rules }) };
};
