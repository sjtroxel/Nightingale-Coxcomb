import type { Definition } from "../definitions";
import type { List } from "../read/records";
import { cardId } from "../trial";
import type { Card as CardData } from "../trial";
import { typeset } from "../words";
import type { Say } from "../words";
import { Ask } from "./Ask";
import { Said } from "./Said";

export interface FinderCardProps {
  say: Say;
  nct: string;
  list: List;
  card: CardData;
  level: 3 | 4 | 5;
  words: readonly Definition[];
  /** The id of the rule's entry among those to ask about; undefined when there is nothing to ask. */
  asked: string | undefined;
  /** Whether this trial's rules were put in plain words, so that a rule without any says so. */
  explained: boolean;
}

/** The model's plain words and question; or that there are none, and what to ask then. */
function Plain({ say, card: { line } }: { say: Say; card: CardData }) {
  if (line.explanation !== null)
    return (
      <>
        <p className="by">{say("ai-line")}</p>
        <p className="means">{typeset(line.explanation.means)}</p>
        {/* It was written for any child, so it can take a treatment for granted that this one never had. */}
        <Ask say={say} lead="ask-lead-any">
          <p>{typeset(line.explanation.ask)}</p>
        </Ask>
      </>
    );
  if (line.role === "introduction") return <p className="soft">{say("introduces")}</p>;
  return (
    <>
      <p>{say("no-explanation")}</p>
      <Ask say={say}>
        <p>{say("standing-question")}</p>
      </Ask>
    </>
  );
}

/**
 * One rule of a trial that is read beside no story: the trial's words, and beside them the plain words, if it has any, and
 * a way to ask about the rule. There is no label, because a label would be about somebody's child. The link leads to the
 * rule's entry at the end of the page; the page's script makes its first press put the rule on the reader's list where
 * they are.
 */
export function FinderCard({ say, nct, list, card, level, words, asked, explained }: FinderCardProps) {
  const { number } = card;
  const id = cardId(list, number);
  const values = { number: String(number) };
  return (
    <article
      className={asked ? "card" : "card quiet"}
      id={id}
      // The rule's place in the trial, which is how the site's function names it.
      data-line={asked && card.line.position}
      aria-labelledby={`${id}-n`}
    >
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
        {asked && explained && <Plain say={say} card={card} />}
        {asked && (
          <p>
            <a className="mark" href={`#${asked}`} data-on={say("ask-rule-on", values)}>
              {say("ask-rule", values)}
            </a>
          </p>
        )}
        <p className="card-notice">{say("card-notice-own")}</p>
      </div>
    </article>
  );
}
