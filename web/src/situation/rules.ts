/**
 * The trials' rules as the function carries them (Phase 6.6 IMPLEMENTATION doc section 8). The build writes them once, from the
 * very trials the pages are made from (`scripts/prerender.mjs`), so a page and the function can't hold different rules.
 */
import { sumOf } from "../site/finder/text.js";

/** One line of a trial, in its own order: a heading, or a rule the model is asked about. */
export interface PackedLine {
  position: number;
  list: "inclusion" | "exclusion";
  /** Whether it has a card on the page, and so an answer from the model. */
  rule: boolean;
  text: string;
  /** The headings and rules it stands under, outermost first. */
  under: number[];
}

export interface PackedTrial {
  sum: string;
  title: string;
  conditions: string[];
  lines: PackedLine[];
}

export type Packed = Record<string, PackedTrial>;

/** What the pack needs of `read/finder.ts`'s trials, named here so that the function loads none of the site's code. */
interface Laid {
  study: { nct: string; title: string };
  conditions: readonly string[];
  criteria: string;
  rules: {
    lines: readonly {
      position: number;
      list: "inclusion" | "exclusion";
      role: string;
      text: string;
      headings: readonly { position: number; text: string }[];
      leadIns: readonly { position: number }[];
    }[];
    /** The headings that no rule names. The ones a rule does name are with the rule. */
    loose: readonly { position: number; list: "inclusion" | "exclusion"; text: string }[];
  } | null;
}

/** Every trial whose rules are on two lists. The others have no box, so the function doesn't know them. */
export function pack(trials: readonly Laid[]): Packed {
  const packed: Packed = {};
  for (const { study, conditions, criteria, rules } of trials) {
    if (rules === null) continue;
    const lines = new Map<number, PackedLine>();
    for (const { position, list, text } of rules.loose)
      lines.set(position, { position, list, rule: false, text, under: [] });
    for (const { position, list, role, text, headings, leadIns } of rules.lines) {
      // Of two headings, the outer comes first in the trial, so what stands above one is known when it is met.
      for (const [depth, heading] of headings.entries())
        if (!lines.has(heading.position))
          lines.set(heading.position, {
            position: heading.position,
            list,
            rule: false,
            text: heading.text,
            under: headings.slice(0, depth).map((above) => above.position),
          });
      const under = [...headings, ...leadIns].map((above) => above.position);
      lines.set(position, { position, list, rule: role !== "none", text, under });
    }
    packed[study.nct] = {
      sum: sumOf(criteria),
      title: study.title,
      conditions: [...conditions],
      lines: [...lines.values()].sort((a, b) => a.position - b.position),
    };
  }
  return packed;
}

/** The positions the model must answer for. */
export const rulesOf = (trial: PackedTrial): number[] =>
  trial.lines.filter(({ rule }) => rule).map(({ position }) => position);
