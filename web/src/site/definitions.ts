/**
 * What medical and research words mean, in the National Cancer Institute's own words (planning/06 section 4.3; Phase 6 Part A
 * IMPLEMENTATION doc section 7). `definitions.json` holds each entry of NCI's Dictionary of Cancer Terms as it was on the
 * date it names; the page quotes its opening sentences and links to the whole. No definition here is written by an AI.
 *
 * Not defined, on purpose: "organ function" and "prior therapy", which NCI's dictionary does not have; "randomized", which
 * no rule uses; and words whose NCI entry would frighten or mislead beside a rule ("toxicity", "leptomeningeal").
 */
import raw from "./definitions.json";
import type { Card, TrialList } from "./trial";

export interface Definition {
  slug: string;
  term: string;
  /** The opening sentences of `full`, unchanged. */
  quote: string;
  full: string;
}

/** How each word looks in a trial's text or an explanation. */
const FOUND_AS: Record<string, RegExp> = {
  "eligibility-criteria": /\b(?:eligibility|inclusion|exclusion) criteria\b/i,
  "phase-1-clinical-trial": /\bphase (?:1|i)\b(?![/-])/i,
  "informed-consent": /\binformed consent\b/i,
  relapse: /\brelaps(?:e|es|ed|ing)\b/i,
  "recurrent-cancer": /\brecurren(?:t|ce|ces)\b/i,
  refractory: /\brefractory\b/i,
  remission: /\bremissions?\b/i,
  metastatic: /\bmetasta(?:tic|sis|ses)\b/i,
  "measurable-disease": /\bmeasurable disease\b/i,
  // Not an organ's transplant.
  "stem-cell-transplant":
    /\b(?:stem[ -]cell|bone marrow|marrow|cord blood|hematopoietic(?: progenitor)?(?: stem)?(?: cell)?|autologous|allogeneic) (?:\(\w+\) )?transplant(?:s|ation|ations)?\b|\b(?:HSCT|HCT|ASCT|SCT|BMT)\b/i,
  autologous: /\bautologous\b/i,
  allogeneic: /\ballogen(?:e)?ic\b/i,
  "graft-versus-host-disease": /\bgraft[ -](?:versus|vs\.?)[ -]host\b|\ba?c?GVHD\b/i,
  apheresis: /\b(?:leuk(?:o|a))?(?:a)?pheresis\b/i,
  "car-t-cell-therapy": /\bCAR[ -]?T\b|\bchimeric antigen receptor\b/i,
  immunotherapy: /\bimmunotherap(?:y|ies)\b/i,
  investigational: /\binvestigational\b/i,
  corticosteroid: /\b(?:cortico|gluco(?:cortico)?)?steroids?\b/i,
  "performance-status": /\b(?:lansky|karnofsky|ECOG)\b|\bperformance (?:score|status|level)\b/i,
  biopsy: /\bbiops(?:y|ies|ied)\b/i,
  histology: /\bhistolog(?:y|ic|ical|ically)\b/i,
  "central-nervous-system": /\bCNS\b|\bcentral nervous system\b/,
  "cerebrospinal-fluid": /\bCSF\b|\bcerebrospinal\b/,
  "absolute-neutrophil-count": /\bneutrophils?\b|\bANC\b/,
  platelet: /\bplatelets?\b/i,
  hemoglobin: /\bh(?:a)?emoglobin\b|\bHgb\b/i,
  creatinine: /\bcreatinine\b/i,
  bilirubin: /\bbilirubin\b/i,
  cohort: /\bcohorts?\b/i,
};

export const DEFINITIONS: readonly Definition[] = raw.entries;
export const RETRIEVED = raw.retrieved;
export const addressOf = (definition: Definition) => `${raw.address}${definition.slug}`;

/** Defined at the top of the page, where its first mention is. */
export const CLINICAL_TRIAL = DEFINITIONS.find(({ slug }) => slug === "clinical-trial")!;

for (const { slug } of DEFINITIONS) {
  if (slug !== CLINICAL_TRIAL.slug && !(slug in FOUND_AS))
    throw new Error(`definitions.json: nothing says how "${slug}" is found in a text`);
}

/** The defined words a text uses, in the order it uses them. */
export function wordsIn(text: string): Definition[] {
  return DEFINITIONS.map((definition) => ({
    definition,
    at: FOUND_AS[definition.slug] === undefined ? -1 : text.search(FOUND_AS[definition.slug]!),
  }))
    .filter(({ at }) => at !== -1)
    .sort((a, b) => a.at - b.at)
    .map(({ definition }) => definition);
}

/**
 * The words each card explains, by the line's position: a word goes with the first card that uses it. The cards in the
 * open come first, so that a word is not explained only in a section the reader may never open.
 */
export function firstUses(lists: readonly TrialList[]): Map<number, Definition[]> {
  const open = lists.flatMap(({ items }) =>
    items.flatMap((item) => (item.kind === "card" ? [item.card] : [])),
  );
  const seen = new Set<string>();
  const uses = new Map<number, Definition[]>();
  const visit = ({ line }: Card) => {
    const { explanation } = line;
    const told = explanation === null ? [] : [explanation.means, explanation.story, explanation.ask];
    const fresh = wordsIn([line.text, ...told].join("\n")).filter(({ slug }) => !seen.has(slug));
    if (fresh.length === 0) return;
    for (const { slug } of fresh) seen.add(slug);
    uses.set(line.position, fresh);
  };
  open.forEach(visit);
  lists.flatMap(({ closed }) => closed).forEach(visit);
  return uses;
}
