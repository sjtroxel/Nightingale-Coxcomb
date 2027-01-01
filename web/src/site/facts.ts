/**
 * Numbers that no results file holds, because a record says them in a sentence (Phase 6 Part B IMPLEMENTATION doc section 4). Each
 * names the file it was read in and the words there, and a test (facts.test.ts) finds those words, with the number in them.
 */
import raw from "./facts.json";

export type FactName = keyof typeof raw;

export const fact = (name: FactName): number => raw[name].value;
