import type { ListQuestions, Question } from "../questions";
import type { List } from "../read/records";
import { cardId } from "../trial";
import { typeset } from "../words";
import type { Say } from "../words";

export const QUESTIONS_ID = "questions";

function wordsOf(say: Say, { asked, cards }: Question): string {
  if (asked.kind === "own") return typeset(asked.text);
  if (asked.kind === "waiting") return say("waiting-question");
  return say(cards.length === 1 ? "standing-question" : "standing-question-many");
}

/**
 * One question: a box to check, its rules as links, and each rule in the trial's own words. Those words are hidden on the
 * screen, where the card is one tap away, and printed with the question: on paper, "this rule" would mean nothing alone.
 */
function Ask({ say, list, question }: { say: Say; list: List; question: Question }) {
  return (
    <li>
      <label>
        {/* A browser may keep a box checked over a reload; the page says the choices are not kept. */}
        <input type="checkbox" autoComplete="off" />
        <span>{wordsOf(say, question)}</span>
      </label>
      <p className="q-from">
        {question.cards.map(({ number }) => (
          <a key={number} href={`#${cardId(list, number)}`}>
            {say("rule-number", { number: String(number) })}
          </a>
        ))}
      </p>
      {question.cards.map(({ number, line, under }) => (
        <div className="q-rule" key={number}>
          <p>{say("rule-number", { number: String(number) })}</p>
          {under.map((above) => (
            <p key={above.number}>
              {say("listed-under-rule", { number: String(above.number) })} <q>{above.text}</q>
            </p>
          ))}
          <blockquote>{line.text}</blockquote>
        </div>
      ))}
    </li>
  );
}

export interface QuestionsProps {
  say: Say;
  /** The child's name in the story. */
  name: string;
  lists: readonly ListQuestions[];
}

/**
 * All of a page's questions, to choose from and print. The boxes work without the page's script (a checked one prints
 * checked); what needs the script, the line about choosing, the count and the two buttons, is `hidden` until it runs.
 */
export function Questions({ say, name, lists }: QuestionsProps) {
  const all = lists.flatMap(({ groups, unexplained }) => [
    ...groups.flatMap(({ questions }) => questions),
    ...(unexplained === null ? [] : [unexplained]),
  ]);
  if (all.length === 0) return null;
  const many = all.length > 1;
  return (
    <section className="questions" aria-labelledby={QUESTIONS_ID}>
      <h2 id={QUESTIONS_ID}>{say("questions-heading")}</h2>
      <p>
        {/* Not on the printed sheet, which has no rules above. */}
        {many && <span className="q-lead">{say("questions-lead")} </span>}
        {say(many ? "questions-about" : "questions-about-one", { name })}
      </p>
      {/* As on every card: a sheet handed to a care team must say who wrote it. The standing questions are the site's. */}
      {all.some(({ asked }) => asked.kind === "own") && <p className="by">{say("ai-line")}</p>}
      {many && (
        <p className="q-choose" hidden>
          {say("questions-choose")}
        </p>
      )}
      {lists.map(({ list, groups, unexplained }) => (
        <div className="q-list" key={list}>
          <h3>{say(`list-${list}`)}</h3>
          {groups.map(({ headings, questions }) => (
            <div className="q-group" key={questions[0]!.cards[0]!.number}>
              {headings.length > 0 && (
                <h4 data-quoted="">
                  {headings.map((heading) => (
                    <span key={heading.position}>{heading.text} </span>
                  ))}
                </h4>
              )}
              <ul>
                {questions.map((question) => (
                  <Ask key={wordsOf(say, question)} say={say} list={list} question={question} />
                ))}
              </ul>
            </div>
          ))}
          {unexplained !== null && (
            <div className="q-group">
              <h4 className="q-own">{say("questions-unexplained")}</h4>
              <ul>
                <Ask say={say} list={list} question={unexplained} />
              </ul>
            </div>
          )}
        </div>
      ))}
      <div className="q-print" hidden>
        {/* The page's script fills this in; "#" stands for the count. */}
        <p role="status" data-one={say("chosen-one")} data-many={say("chosen-many", { count: "#" })} />
        <button
          type="button"
          className="button"
          data-print="questions"
          data-all={say("print-questions")}
          data-chosen={say("print-chosen")}
        >
          {say("print-questions")}
        </button>
        <button type="button" className="button" data-print="page">
          {say("print-page")}
        </button>
      </div>
    </section>
  );
}
