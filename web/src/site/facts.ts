/**
 * Numbers that no results file holds, because a record says them in a sentence (Phase 6 Part B IMPLEMENTATION doc section 4). Each
 * names the file it was read in and the words there, and a test (facts.test.ts) finds those words, with the number in them.
 */
import raw from "./facts.json";

type Raw = typeof raw;
/** The one fact that is a day, and not a number. */
export type FactName = Exclude<keyof Raw, "locked-on">;

export const fact = (name: FactName): number => raw[name].value;

/** The day the rules of the test were locked, as `2026-12-14`. */
export const LOCKED_ON: string = raw["locked-on"].value;
