/**
 * What a reader can ask about on the page of a trial the finder lists (Phase 6.5 IMPLEMENTATION doc sections 6 and 13.7): every
 * rule, under the trial's headings and in its order. A rule with plain words brings its own question, and one that
 * repeats word for word within a list is there once, where it first stands, with each of its rules.
 *
 * It differs from questions.ts, which gathers a story's page: there all the rules with no explanation share one question.
 * Here a reader marks single rules, and marking one must not put thirty on their list.
 */
import type { Above, Line, List } from "../read/records";
import { cardId } from "../trial";
import type { Card, TrialList } from "../trial";

export interface Entry {
  /** Its id on the page: that of its first rule. */
  id: string;
  /** The model's question, or null for a rule with no plain words. */
  ask: string | null;
  /** The rules it came from, in the trial's order. */
  cards: Card[];
}

export interface AskGroup {
  headings: Above[];
  entries: Entry[];
}

export interface ListAsks {
  list: List;
  groups: AskGroup[];
  /** The id of each rule's entry, by the rule's number. */
  idOf: ReadonlyMap<number, string>;
}

/** A line that only says there is no rule leaves nothing to ask. No other line loses its place, whatever a model called it. */
export const canAsk = (line: Line) => line.role !== "none";

/** A heading with nothing of its own to ask stays with the next. */
export function asksOf({ list, items }: TrialList): ListAsks {
  const groups: AskGroup[] = [];
  const idOf = new Map<number, string>();
  const known = new Map<string, Entry>();
  let last: AskGroup = { headings: [], entries: [] };
  for (const item of items) {
    if (item.kind === "heading") {
      if (last.entries.length > 0) last = { headings: [], entries: [] };
      last.headings.push(item.heading);
    }
    if (item.kind !== "card" || !canAsk(item.card.line)) continue;
    const { card } = item;
    const ask = card.line.explanation?.ask ?? null;
    let entry = ask === null ? undefined : known.get(ask);
    if (entry === undefined) {
      entry = { id: `ask-${cardId(list, card.number)}`, ask, cards: [] };
      if (ask !== null) known.set(ask, entry);
      if (last.entries.length === 0) groups.push(last);
      last.entries.push(entry);
    }
    entry.cards.push(card);
    idOf.set(card.number, entry.id);
  }
  return { list, groups, idOf };
}
