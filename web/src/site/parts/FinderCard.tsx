import type { Definition } from "../definitions";
import type { List } from "../read/records";
import { cardId, isNeverJudged } from "../trial";
import type { Card as CardData } from "../trial";
import type { Say } from "../words";
import { Said } from "./Said";

/** The id of a rule's entry among the rules to ask about. */
export const askId = (list: List, number: number) => `ask-${cardId(list, number)}`;

export interface FinderCardProps {
  say: Say;
  nct: string;
  list: List;
  card: CardData;
  level: 3 | 4 | 5;
  words: readonly Definition[];
}

/**
 * One rule of a trial that is read beside no story: the trial's words, and beside them a way to ask about the rule. There
 * is no label, because a label would be about somebody's child. The link leads to the rule's entry at the end of the page;
 * the page's script makes its first press put the rule on the reader's list where they are.
 */
export function FinderCard({ say, nct, list, card, level, words }: FinderCardProps) {
  const { line, number } = card;
  const id = cardId(list, number);
  const asks = !isNeverJudged(line);
  const values = { number: String(number) };
  return (
    <article className={asks ? "card" : "card quiet"} id={id} aria-labelledby={`${id}-n`}>
      <Said
        say={say}
        nct={nct}
        list={list}
        listName={say(`list-people-${list}`)}
        card={card}
        level={level}
        words={words}
      />
      <div className="told">
        {asks && (
          <p>
            <a className="mark" href={`#${askId(list, number)}`} data-on={say("ask-rule-on", values)}>
              {say("ask-rule", values)}
            </a>
          </p>
        )}
        <p className="card-notice">{say("card-notice-own")}</p>
      </div>
    </article>
  );
}
