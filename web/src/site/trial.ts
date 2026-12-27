/**
 * How a trial's lines are laid out on its page (Phase 6 Part A IMPLEMENTATION doc sections 6.3, 7 and 14.1). A pure
 * function of the record, so the tests can hold it to the record's own file:
 *
 * - each list keeps the trial's order, and a line's number is its place on its list;
 * - a rule that doesn't seem to apply goes to the closed section at the end of its list, and a line marks the gap;
 * - a note or an introduction goes where the rule it belongs to went, and the gap counts it;
 * - every heading of the trial stands in its place, even when all the rules under it are in the closed section.
 */
import { LISTS } from "./read/records";
import type { Above, Line, List, TrialRecord } from "./read/records";

export interface Card {
  line: Line;
  number: number;
  /** The numbers of the lead-ins above the line, outermost first, each on this same list. */
  under: { number: number; text: string }[];
}

export type Item =
  | { kind: "heading"; heading: Above; depth: number }
  | { kind: "card"; card: Card; depth: number }
  | { kind: "gap"; from: number; to: number };

export interface TrialList {
  list: List;
  items: Item[];
  closed: Card[];
}

/** Lines the model was never asked about: the trial's words are shown, with no label and no explanation. */
export const NEVER_JUDGED = ["introduction", "note", "none"] as const;

export function isNeverJudged(line: Line): boolean {
  return (NEVER_JUDGED as readonly string[]).includes(line.role);
}

/** True when the line belongs in the closed section. */
function isClosed(line: Line, byPosition: ReadonlyMap<number, Line>): boolean {
  if (line.label !== null) return line.label === "Doesn't seem to apply to this story";
  if (line.role !== "note" && line.role !== "introduction") return false;
  const parent = line.leadIns.at(-1);
  return parent !== undefined && isClosed(byPosition.get(parent.position)!, byPosition);
}

/** The headings above a line; a line back under none, after some, stands under the list's own title. */
export function pathOf(line: Line, afterHeadings: boolean): Above[] {
  if (line.headings.length > 0) return line.headings;
  return afterHeadings && line.section !== null ? [line.section] : [];
}

function layOut(list: List, lines: readonly Line[], byPosition: ReadonlyMap<number, Line>): TrialList {
  const numbers = new Map(lines.map((line, index) => [line.position, index + 1]));
  const items: Item[] = [];
  const closed: Card[] = [];
  let path: Above[] = [];
  let gap: { from: number; to: number } | null = null;
  const endGap = () => {
    if (gap !== null) items.push({ kind: "gap", ...gap });
    gap = null;
  };

  for (const line of lines) {
    const number = numbers.get(line.position)!;
    const next = pathOf(line, path.length > 0);
    const same = next.findIndex((heading, depth) => heading.position !== path[depth]?.position);
    if (same !== -1 || next.length < path.length) {
      endGap();
      const from = same === -1 ? next.length : same;
      next.slice(from).forEach((heading, index) => {
        items.push({ kind: "heading", heading, depth: from + index });
      });
      path = next;
    }
    const under = line.leadIns.map(({ position, text }) => {
      const above = numbers.get(position);
      if (above === undefined) throw new Error(`position ${line.position}: its lead-in is on another list`);
      return { number: above, text };
    });
    const card: Card = { line, number, under };
    if (isClosed(line, byPosition)) {
      closed.push(card);
      gap = { from: (gap as { from: number } | null)?.from ?? number, to: number };
    } else {
      endGap();
      items.push({ kind: "card", card, depth: path.length });
    }
  }
  endGap();
  return { list, items, closed };
}

export function layOutTrial(record: TrialRecord): TrialList[] {
  const lines = [...record.lines].sort((a, b) => a.position - b.position);
  const byPosition = new Map(lines.map((line) => [line.position, line]));
  return LISTS.map((list) =>
    layOut(
      list,
      lines.filter((line) => line.list === list),
      byPosition,
    ),
  );
}

/** The id of a rule's card, by its number on its list, and of a heading. */
export const cardId = (list: List, number: number) => `${list}-${number}`;
export const headingId = (position: number) => `heading-${position}`;
