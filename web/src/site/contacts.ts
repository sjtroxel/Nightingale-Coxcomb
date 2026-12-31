/**
 * The people a reader can reach (Phase 6 Part A IMPLEMENTATION doc section 6.4), in one place. Each phone number and email
 * address is also on the list in scripts/privacy.mjs, which is everything of this kind a page may show. All of it is checked
 * again within a week of launch (Phase 7).
 */

/** NCI's Cancer Information Service: cancer.gov/contact, read 2026-12-27. The letters spell 422-6237. */
export const NCI = {
  phone: "1-800-4-CANCER",
  digits: "1-800-422-6237",
  dial: "tel:+18004226237",
  chat: "https://livehelp.cancer.gov/",
  email: "NCIinfo@nih.gov",
} as const;

/** The 988 Suicide and Crisis Lifeline: 988lifeline.org, read 2026-12-31. Call or text, at any hour, free and confidential. */
export const CRISIS = { phone: "988", dial: "tel:988" } as const;

/** Emergency services, everywhere in the United States. 911.gov, read by him in a browser on 2026-12-31 (the site refuses automated readers). */
export const EMERGENCY = { phone: "911", dial: "tel:911" } as const;

/**
 * Alex's Lemonade Stand Foundation's Clinical Trials Navigation, read by him in a browser on 2026-12-26 (the site refuses
 * automated readers). The phone number is the foundation's main one, not a line for this service.
 */
export const ALSF = {
  page: "https://www.alexslemonade.org/childhood-cancer/for-families/clinical-trials",
  form: "https://www.alexslemonade.org/webform/clinical-trials-search-request-form",
  email: "ClinicalTrials@AlexsLemonade.org",
  phone: "866-333-1213",
  dial: "tel:+18663331213",
} as const;
