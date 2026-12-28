import type { ReactNode } from "react";
import type { Story } from "../read/stories";
import type { List } from "../read/records";
import { cardId, isNeverJudged } from "../trial";
import type { Card as CardData } from "../trial";
import { isWaiting } from "../waiting";
import { typeset } from "../words";
import type { Say } from "../words";
import type { Definition } from "../definitions";
import { Label } from "./Label";
import { Said } from "./Said";

export interface CardProps {
  say: Say;
  nct: string;
  list: List;
  card: CardData;
  /** The child's name in the story. */
  name: string;
  story: Story;
  /** The heading level of "Rule 14", one below the heading it stands under. */
  level: 3 | 4 | 5;
  /** The words used on this card first of all the page's cards, with NCI's definitions. */
  words: readonly Definition[];
}

function Ask({ say, children }: { say: Say; children: ReactNode }) {
  return (
    <div className="ask">
      <p className="ask-lead">{say("ask-lead")}</p>
      {children}
    </div>
  );
}

/** The whole story, with the sentences the label rests on lit, so a reader can check the model's work. */
function InTheStory({ say, name, story, card }: { say: Say; name: string; story: Story; card: CardData }) {
  const silent = card.line.label === "The story doesn't say. Ask the care team.";
  const lit = new Set(card.line.sentences);
  return (
    <details className="where">
      <summary>{say(silent ? "see-story-silent" : "see-story", { name })}</summary>
      <p className="story">
        {story.sentences.map((sentence, index) => {
          const words = typeset(sentence);
          return [
            index === 0 ? null : " ",
            lit.has(index) ? <mark key={index}>{words}</mark> : <span key={index}>{words}</span>,
          ];
        })}
      </p>
    </details>
  );
}

/**
 * One rule: the trial's words on the left, and beside them the label, the plain words and the question, like notes
 * someone made in the margin (his choice, Part A doc section 14.1). Each card can be cropped out of the page: it says
 * which list it is on, what it stands under, who wrote the plain words, and that it decides nothing.
 *
 * Four forms (section 7): label and explanation; label only; neither; and a line that was never judged, which shows the
 * trial's words alone. The reader of the records has already dropped what must not be shown.
 */
export function Card({ say, nct, list, card, name, story, level, words }: CardProps) {
  const { line, number } = card;
  const id = cardId(list, number);
  const never = isNeverJudged(line);
  const waiting = isWaiting(nct, line.position);
  const questions = [
    line.explanation === null ? say("standing-question") : typeset(line.explanation.ask),
    waiting ? say("waiting-question") : "",
  ].filter((question) => question !== "");

  return (
    <article className={never ? "card quiet" : "card"} id={id} aria-labelledby={`${id}-n`}>
      <Said
        say={say}
        nct={nct}
        list={list}
        listName={say(`list-${list}`)}
        card={card}
        level={level}
        words={words}
      />
      <div className="told">
        {line.label !== null && (
          <>
            <Label label={line.label} />
            <p className="by">{say("ai-line")}</p>
          </>
        )}
        {!never && (
          <div className="plain">
            {line.explanation === null ? (
              <p>{say("no-explanation")}</p>
            ) : (
              <>
                <p className="means">{typeset(line.explanation.means)}</p>
                <p className="tells">{typeset(line.explanation.story)}</p>
              </>
            )}
            {questions.length > 0 && (
              <Ask say={say}>
                {questions.map((question) => (
                  <p key={question}>{question}</p>
                ))}
              </Ask>
            )}
            {line.explanation !== null && <InTheStory say={say} name={name} story={story} card={card} />}
          </div>
        )}
        <p className="card-notice">{say("card-notice", { name })}</p>
      </div>
    </article>
  );
}
