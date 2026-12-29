import type { Entry, ListAsks } from "../finder/asks";
import { cardId } from "../trial";
import type { List } from "../read/records";
import { typeset } from "../words";
import type { Say } from "../words";
import { PrintBar } from "./PrintBar";
import { QUESTIONS_ID } from "./Questions";

/**
 * One thing to ask: a box to check, and the model's question or the rule's own words (cut short on a screen, whole on
 * paper). Under it are links to its rules and, for paper, what each rule says and stands under.
 */
function Item({ say, list, entry, explained }: { say: Say; list: List; entry: Entry; explained: boolean }) {
  const { id, ask, cards } = entry;
  const name = (number: number) => say("rule-number", { number: String(number) });
  const own = (
    <span className="q-words" data-quoted="">
      {cards[0]!.line.text}
    </span>
  );
  return (
    <li id={id}>
      <label>
        <input type="checkbox" autoComplete="off" />
        {ask !== null ? (
          <span>{typeset(ask)}</span>
        ) : explained ? (
          <span>
            {say("standing-question")} {own}
          </span>
        ) : (
          own
        )}
      </label>
      <p className="q-from">
        {cards.map(({ number }) => (
          <a key={number} href={`#${cardId(list, number)}`}>
            {name(number)}
          </a>
        ))}
      </p>
      {cards.map(({ number, line, under }) => (
        <div className="q-rule" key={number}>
          <p>{name(number)}</p>
          {under.map((above) => (
            <p key={above.number}>
              {say("listed-under-rule", { number: String(above.number) })} <q>{above.text}</q>
            </p>
          ))}
          {ask !== null && <blockquote>{line.text}</blockquote>}
        </div>
      ))}
    </li>
  );
}

export interface RulesToAskProps {
  say: Say;
  asks: readonly ListAsks[];
  /** Whether the trial's rules were put in plain words, so that most entries are questions. */
  explained: boolean;
}

/**
 * What a reader may want to ask about a trial that is read beside no story: every rule, to choose from and print. The
 * page's scripts add the count, the buttons and a space for a note under each one that is checked (finder/trial.ts).
 */
export function RulesToAsk({ say, asks, explained }: RulesToAskProps) {
  const all = asks.filter(({ groups }) => groups.length > 0);
  if (all.length === 0) return null;
  return (
    <section
      className="questions"
      aria-labelledby={QUESTIONS_ID}
      data-note={say("note-label")}
      data-note-printed={say("note-printed")}
    >
      <h2 id={QUESTIONS_ID}>{say(explained ? "questions-heading" : "choose-heading")}</h2>
      {explained ? (
        <>
          <p className="q-lead">{say("questions-lead")}</p>
          {/* As on every card: a sheet handed to a care team must say who wrote it. */}
          <p className="by">{say("ai-line")}</p>
        </>
      ) : (
        <p>
          {/* Not on the printed sheet, where the choosing is done. */}
          <span className="q-lead">{say("choose-lead")} </span>
          {say("choose-ask")}
        </p>
      )}
      <p className="q-choose" hidden>
        {say(explained ? "choose-keep-questions" : "choose-keep")}
      </p>
      {all.map(({ list, groups }) => (
        <div className="q-list" key={list}>
          <h3>{say(`list-people-${list}`)}</h3>
          {groups.map(({ headings, entries }) => (
            <div className="q-group" key={entries[0]!.id}>
              {headings.length > 0 && (
                <h4 data-quoted="">
                  {headings.map((heading) => (
                    <span key={heading.position}>{heading.text} </span>
                  ))}
                </h4>
              )}
              <ul>
                {entries.map((entry) => (
                  <Item key={entry.id} say={say} list={list} entry={entry} explained={explained} />
                ))}
              </ul>
            </div>
          ))}
        </div>
      ))}
      <PrintBar
        one={say(explained ? "chosen-one" : "rules-chosen-one")}
        many={say(explained ? "chosen-many" : "rules-chosen-many", { count: "#" })}
        all={say(explained ? "print-questions" : "print-rules")}
        chosen={say(explained ? "print-chosen" : "print-rules-chosen")}
        page={say("print-page")}
      />
    </section>
  );
}
