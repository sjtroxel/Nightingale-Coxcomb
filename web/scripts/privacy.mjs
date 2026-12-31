// Check 9 (Phase 6 Part A IMPLEMENTATION doc section 10): no email address or phone number in anything a reader is shown.
// One module, so that scripts/check-dist.mjs (over the built pages) and the Vitest tests (over the pages and every text
// the readers return) search the same way. Plain JavaScript, because check-dist.mjs reads no TypeScript.

/**
 * Addresses and numbers a page may show, exactly as written, each read on its owner's own site on the day given. A
 * link that dials is found twice, with its "tel:" and without.
 */
export const ALLOWED = [
  // NCI's Cancer Information Service, cancer.gov/contact, 2026-12-27.
  "1-800-4-CANCER",
  "tel:+18004226237",
  "+18004226237",
  "1-800-422-6237",
  "NCIinfo@nih.gov",
  // The 988 Lifeline, 988lifeline.org, 2026-12-31.
  "tel:988",
  // Emergency services in the United States, 911.gov, read in his browser, 2026-12-31.
  "tel:911",
  // Alex's Lemonade Stand Foundation, its Clinical Trials Navigation page, read in his browser, 2026-12-26.
  "ClinicalTrials@AlexsLemonade.org",
  "866-333-1213",
  "tel:+18663331213",
  "+18663331213",
];

const PATTERNS = [
  { kind: "email address", pattern: /[A-Z0-9._%+-]+@[A-Z0-9-]+(?:\.[A-Z0-9-]+)*\.[A-Z]{2,}/gi },
  // (573) 555-0100, 573-555-0100, 1.573.555.0100. The dates and number ranges in trial text do not take this shape.
  {
    kind: "phone number",
    pattern: /(?<![\w.-])(?:\+?1[\s.-]?)?(?:\(\d{3}\)\s?|\d{3}[\s.-])\d{3}[\s.-]\d{4}(?![\w-])/g,
  },
  // Toll-free numbers spelled partly in letters, such as 1-800-4-CANCER.
  {
    kind: "phone number",
    pattern: /(?<![\w.-])1[\s.-]?8(?:00|33|44|55|66|77|88)[\s.-][A-Z0-9][A-Z0-9 .-]{5,}/gi,
  },
  // A number written with its country code, and a link that dials one.
  { kind: "phone number", pattern: /\+\d{1,3}(?:[\s.-]?\(?\d{2,4}\)?){2,}[\s.-]?\d{3,4}(?![\w-])/g },
  { kind: "phone number", pattern: /\btel:[+\d][\d().\s-]*\d/gi },
];

/** Each email address or phone number in the text that is not on the list, as `{ kind, found }`. */
export function findPrivate(text) {
  return PATTERNS.flatMap(({ kind, pattern }) =>
    // A number spelled in letters is found with the space after it.
    [...text.matchAll(pattern)].map((match) => ({ kind, found: match[0].trim() })),
  ).filter(({ found }) => !ALLOWED.includes(found));
}
