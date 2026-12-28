/**
 * The headings of a trial that no rule names (Phase 6.5 IMPLEMENTATION doc section 13.5): the splitter names one heading a
 * level, so of two in a row the rules name only the second. A page shows them all, in their places.
 */
import type { Loose } from "../trial";
import type { Line, List } from "./records";
import { DataError } from "./shape";
import type { At } from "./shape";

interface HeadingUnit {
  position: number;
  kind: string;
  list: List | null;
  text: string;
  /** How many of the trial's headings stand above it. */
  depth: number;
}

/** "Inclusion Criteria:" and no more: the page's own heading for the list says it. */
const JUST_THE_LIST = /^\W*(?:inclusion|exclusion)s?(?:\s+criteria)?\W*$/i;

/** `units` are every line of the trial, in its order; `lines` are those with a card. */
export function looseOf(units: readonly HeadingUnit[], lines: readonly Line[], at: At): Loose[] {
  const named = new Set(lines.flatMap(({ headings }) => headings.map(({ position }) => position)));
  const titled = new Set<List>();
  const loose: Loose[] = [];
  units.forEach((unit, index) => {
    if (unit.kind !== "section_heading" && unit.kind !== "heading") return;
    // A heading above the trial's first list goes with the rules that come next.
    const on = unit.list ?? units.slice(index).find((next) => next.list !== null)?.list;
    if (on === undefined || on === null) throw new DataError(at, `position ${unit.position} is on no list`);
    const first = !titled.has(on);
    if (unit.kind === "section_heading") titled.add(on);
    if (named.has(unit.position)) return;
    if (first && unit.kind === "section_heading" && JUST_THE_LIST.test(unit.text)) return;
    loose.push({ position: unit.position, text: unit.text, list: on, depth: unit.depth });
  });
  return loose;
}
