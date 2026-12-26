/**
 * The site's own words, by key, from the `site` page of copy.json. This is the one place where the straight apostrophes
 * of the file become the curly ones a page shows. A trial's or a story's own words never pass through here.
 */
import { copy as fileCopy, entryOf, fillSlots } from "../copy";
import type { Copy } from "../copy";

export function curly(text: string): string {
  return text.replaceAll("'", "\u2019");
}

export type Say = (key: string, values?: Readonly<Record<string, string>>) => string;

export function sayFrom(copy: Copy = fileCopy): Say {
  return (key, values = {}) => curly(fillSlots(entryOf(copy, "site", key), values));
}

/**
 * The notice, from one source in its two forms so they cannot drift: the short form is the start of the full one.
 * The full notice is on every page; the short one starts every page's description (planning/06 section 7).
 */
export function noticeParts(say: Say): { lead: string; advice: string; more: string; short: string } {
  const lead = say("notice-lead");
  const advice = say("notice-advice");
  return { lead, advice, more: say("notice-more"), short: `${lead} ${advice}` };
}
