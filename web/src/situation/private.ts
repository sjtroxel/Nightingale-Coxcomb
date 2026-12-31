/**
 * What the page looks for before anything is sent (Phase 6.6 IMPLEMENTATION doc section 6): a phone number, an email address, a whole
 * date, and a long number. It runs on the reader's device. It points and waits; the parent may change it or send it as it
 * is, because a platelet count can look like a record number. It can't find a name, and the page says so.
 */
import { findPrivate } from "../../scripts/privacy.mjs";

export interface Found {
  kind: "phone" | "email" | "date" | "number";
  /** The words as they were written. */
  words: string;
  /** Where they start in the text. */
  at: number;
}

const MONTH =
  "(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)";
const DAY = "(?:3[01]|[12]\\d|0?[1-9])";
const YEAR = "(?:(?:19|20)\\d\\d|['’]?\\d\\d)";

/** A date with its day, its month and its year. A month and a year is what the page asks for instead. */
const DATES = [
  // 3/14/2019, 14-3-19, 3.14.2019. The same sign twice, so that a list of small numbers isn't one.
  new RegExp(`(?<![\\w./-])${DAY}([/.-])${DAY}\\1${YEAR}(?![\\w/-]|\\.\\d)`, "g"),
  // 2019-03-14.
  new RegExp(`(?<![\\w./-])(?:19|20)\\d\\d([/.-])${DAY}\\1${DAY}(?![\\w/-]|\\.\\d)`, "g"),
  // March 14, 2019. Mar. 14th 2019.
  new RegExp(`(?<!\\w)${MONTH}\\.?\\s+${DAY}(?:st|nd|rd|th)?,?\\s+${YEAR}(?!\\w)`, "gi"),
  // 14 March 2019. The 14th of March, 2019.
  new RegExp(`(?<!\\w)${DAY}(?:st|nd|rd|th)?\\s+(?:of\\s+)?${MONTH}\\.?,?\\s+${YEAR}(?!\\w)`, "gi"),
];
/** A phone number with no area code, as a neighbor would say it: 555-0142. */
const PHONES = [/(?<![\w.-])\d{3}[-.]\d{4}(?![\w-]|\.\d)/g];
const NUMBERS = [
  // Seven digits or more, as in a record number.
  /\d{7,}/g,
  // The way a Social Security number is written.
  /(?<![\w-])\d{3}-\d{2}-\d{4}(?![\w-])/g,
  // Three groups or more with seven digits or more between them: 44-81-2093. Not an office's toll-free number.
  /(?<![\w.-])(?!(?:1-)?8(?:00|33|44|55|66|77|88)-\d{3}-\d{4}(?!\d))(?=(?:\d-?){7})\d+(?:-\d+){2,}(?![\w-])/g,
  // However short, if the writer says what it is: MRN 88213, chart number 4471.
  /(?<!\w)(?:MRN|(?:record|chart|patient|member|policy) (?:number|no\.?|id|#))(?:\s+(?:is|MRN))?[\s:#]*[A-Z]{0,3}-?\d[\dA-Z-]*/gi,
];

const every = (text: string, kind: Found["kind"], patterns: readonly RegExp[]): Found[] =>
  patterns.flatMap((pattern) =>
    [...text.matchAll(pattern)].map((match) => ({ kind, words: match[0], at: match.index })),
  );

/** A toll-free number is an office's, such as NCI's, and never a family's own. */
const TOLL_FREE = /^(?:tel:)?\+?(?:1[\s.-]?)?\(?8(?:00|33|44|55|66|77|88)\b/;

/** `findPrivate` says what it found and not where. */
function placed(text: string): Found[] {
  let from = 0;
  let before = "";
  const own = findPrivate(text).filter(({ found }) => !TOLL_FREE.test(found));
  return own.map(({ kind, found }) => {
    if (kind !== before) from = 0;
    before = kind;
    const next = text.indexOf(found, from);
    const at = next === -1 ? text.indexOf(found) : next;
    from = at + 1;
    return { kind: kind === "email address" ? "email" : "phone", words: found, at };
  });
}

/** Everything found, in the order it stands in the text, and nothing twice. */
export function lookFor(text: string): Found[] {
  const found = [
    ...placed(text),
    ...every(text, "phone", PHONES),
    ...every(text, "date", DATES),
    ...every(text, "number", NUMBERS),
  ];
  const shown: Found[] = [];
  for (const one of found.sort((a, b) => a.at - b.at || b.words.length - a.words.length)) {
    const last = shown.at(-1);
    if (last === undefined || one.at >= last.at + last.words.length) shown.push(one);
  }
  return shown;
}
