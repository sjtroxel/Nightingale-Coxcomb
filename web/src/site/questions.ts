/**
 * Every question of a trial's page, gathered (Phase 6 Part A IMPLEMENTATION doc section 8): in the trial's order, under its
 * own headings, each with the rules it came from. A pure function of the laid-out lists, so any trial can use it.
 *
 * - A question that repeats word for word within a list is shown once, where it first stands, with each of its rules.
 * - The rules with no explanation all ask the same thing, so each list has them once, at its end.
 * - A question is never picked, sorted or counted by its label.
 */
import type { Above, List } from "./read/records";
import { isNeverJudged, pathOf } from "./trial";
import type { Card, TrialList } from "./trial";
import { isWaiting } from "./waiting";

/** The model's own words, or one of the site's standing questions. */
export type Asked = { kind: "own"; text: string } | { kind: "waiting" } | { kind: "standing" };

export interface Question {
  asked: Asked;
  /** The rules it came from, in the trial's order. */
  cards: Card[];
}

export interface QuestionGroup {
  /** The trial's headings above the group, outermost first; empty when it stands under none. */
  headings: readonly Above[];
  questions: Question[];
}

export interface ListQuestions {
  list: List;
  groups: QuestionGroup[];
  /** The judged rules that show no explanation; null when the list has none. */
  unexplained: Question | null;
}

/** What one rule's card asks. A card with no explanation asks the standing question instead of one of its own. */
export function askedBy(nct: string, card: Card): Asked[] {
  const { line } = card;
  if (isNeverJudged(line)) return [];
  const asked: Asked[] = [];
  if (line.explanation === null) asked.push({ kind: "standing" });
  else if (line.explanation.ask !== "") asked.push({ kind: "own", text: line.explanation.ask });
  if (isWaiting(nct, line.position)) asked.push({ kind: "waiting" });
  return asked;
}

function gather(nct: string, { list, items, closed }: TrialList): ListQuestions {
  const open = items.flatMap((item) => (item.kind === "card" ? [item.card] : []));
  const cards = [...open, ...closed].sort((a, b) => a.number - b.number);
  const groups: QuestionGroup[] = [];
  const known = new Map<string, Question>();
  const unexplained: Card[] = [];
  let path: Above[] = [];
  let group: QuestionGroup | null = null;

  for (const card of cards) {
    const next = pathOf(card.line, path.length > 0);
    if (next.map((h) => h.position).join() !== path.map((h) => h.position).join()) group = null;
    path = next;
    for (const asked of askedBy(nct, card)) {
      if (asked.kind === "standing") {
        unexplained.push(card);
        continue;
      }
      const key = asked.kind === "own" ? `own ${asked.text}` : asked.kind;
      const same = known.get(key);
      if (same !== undefined) {
        same.cards.push(card);
        continue;
      }
      const question: Question = { asked, cards: [card] };
      known.set(key, question);
      if (group === null) {
        group = { headings: path, questions: [] };
        groups.push(group);
      }
      group.questions.push(question);
    }
  }
  return {
    list,
    groups,
    unexplained: unexplained.length === 0 ? null : { asked: { kind: "standing" }, cards: unexplained },
  };
}

/** The lists that have a question, in the trial's order. */
export function gatherQuestions(nct: string, lists: readonly TrialList[]): ListQuestions[] {
  return lists
    .map((laid) => gather(nct, laid))
    .filter(({ groups, unexplained }) => groups.length > 0 || unexplained !== null);
}
