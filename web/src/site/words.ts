/**
 * The site's own words, by key, from the `site` page of copy.json. This is the one place where the straight apostrophes
 * of the file become the curly ones a page shows. A trial's or a story's own words never pass through here.
 */
import { copy as fileCopy, entryOf, fillSlots } from "../copy";
import type { Copy } from "../copy";

export function curly(text: string): string {
  return text.replaceAll("'", "\u2019");
}

/** The site's own words: apostrophes, quotation marks and the dots that trail off. */
function ownWords(text: string): string {
  return typeset(text).replaceAll("...", "\u2026");
}

/** The model's plain words and a story's, with the quotation marks and apostrophes a book would have. */
export function typeset(text: string): string {
  return curly(
    text
      .replace(/(^|[\s(\[])"/g, "$1\u201c")
      .replaceAll('"', "\u201d")
      .replace(/(^|[\s(\[])'/g, "$1\u2018"),
  );
}

const MONTHS = [
  "January",
  "February",
  "March",
  "April",
  "May",
  "June",
  "July",
  "August",
  "September",
  "October",
  "November",
  "December",
];

/** `2026-12-21`, or a timestamp that starts with it, as "December 21, 2026". */
export function longDate(date: string): string {
  const match = /^(\d{4})-(\d{2})-(\d{2})(?:T|$)/.exec(date);
  const month = match === null ? undefined : MONTHS[Number(match[2]) - 1];
  if (match === null || month === undefined) throw new Error("a date is not in the form 2026-12-21");
  return `${month} ${Number(match[3])}, ${match[1]}`;
}

const SMALL = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"];

/** A small count as a word, inside a sentence or, with `first`, at the start of one. Ten and up stay a number. */
export function inWords(count: number, first = false): string {
  const word = SMALL[count] ?? String(count);
  return first ? word.charAt(0).toUpperCase() + word.slice(1) : word;
}

export type Say = (key: string, values?: Readonly<Record<string, string>>) => string;

/** The words of one page of copy.json; what every page shares is on the page `site`. */
export function sayFrom(copy: Copy = fileCopy, page = "site"): Say {
  return (key, values = {}) => ownWords(fillSlots(entryOf(copy, page, key), values));
}

/** An entry with its `{slots}` left in, for a script of the page to fill, or for a page that puts more than text in them. */
export function unfilledFrom(copy: Copy = fileCopy, page = "site"): Say {
  return (key) => ownWords(entryOf(copy, page, key).text);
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
