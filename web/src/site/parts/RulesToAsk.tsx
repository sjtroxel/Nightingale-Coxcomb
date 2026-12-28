import { cardId, isNeverJudged } from "../trial";
import type { Card, TrialList } from "../trial";
import type { Above, List } from "../read/records";
import type { Say } from "../words";
import { askId } from "./FinderCard";
import { PrintBar } from "./PrintBar";
import { QUESTIONS_ID } from "./Questions";

/** One rule: a box to check, its own words (cut short on a screen, whole on paper) and what it stands under. */
function Rule({ say, list, card }: { say: Say; list: List; card: Card }) {
  const { line, number, under } = card;
  const name = say("rule-number", { number: String(number) });
  return (
    <li id={askId(list, number)}>
      <label>
        <input type="checkbox" autoComplete="off" />
        <span className="q-words" data-quoted="">
          {line.text}
        </span>
      </label>
      <p className="q-from">
        <a href={`#${cardId(list, number)}`}>{name}</a>
      </p>
      <div className="q-rule">
        <p>{name}</p>
        {under.map((above) => (
          <p key={above.number}>
            {say("listed-under-rule", { number: String(above.number) })} <q>{above.text}</q>
          </p>
        ))}
      </div>
    </li>
  );
}

interface Group {
  headings: Above[];
  cards: Card[];
}

/** The rules of a list under the trial's headings, in its order. A heading with no rule of its own stays with the next. */
function groupsOf({ items }: TrialList): Group[] {
  const groups: Group[] = [];
  let last: Group = { headings: [], cards: [] };
  for (const item of items) {
    if (item.kind === "heading") {
      if (last.cards.length > 0) last = { headings: [], cards: [] };
      last.headings.push(item.heading);
    }
    if (item.kind !== "card" || isNeverJudged(item.card.line)) continue;
    if (last.cards.length === 0) groups.push(last);
    last.cards.push(item.card);
  }
  return groups;
}

/**
 * The rules a reader wants to ask about, for a trial with no plain words: every rule once, to choose from and print. The
 * page's scripts add the count, the buttons and a space for a note under each rule that is checked (finder/trial.ts).
 */
export function RulesToAsk({ say, lists }: { say: Say; lists: readonly TrialList[] }) {
  const all = lists
    .map((laid) => ({ list: laid.list, groups: groupsOf(laid) }))
    .filter(({ groups }) => groups.length > 0);
  if (all.length === 0) return null;
  return (
    <section
      className="questions"
      aria-labelledby={QUESTIONS_ID}
      data-note={say("note-label")}
      data-note-printed={say("note-printed")}
    >
      <h2 id={QUESTIONS_ID}>{say("choose-heading")}</h2>
      <p>
        {/* Not on the printed sheet, where the choosing is done. */}
        <span className="q-lead">{say("choose-lead")} </span>
        {say("choose-ask")}
      </p>
      <p className="q-choose" hidden>
        {say("choose-keep")}
      </p>
      {all.map(({ list, groups }) => (
        <div className="q-list" key={list}>
          <h3>{say(`list-people-${list}`)}</h3>
          {groups.map(({ headings, cards }) => (
            <div className="q-group" key={cards[0]!.number}>
              {headings.length > 0 && (
                <h4 data-quoted="">
                  {headings.map((heading) => (
                    <span key={heading.position}>{heading.text} </span>
                  ))}
                </h4>
              )}
              <ul>
                {cards.map((card) => (
                  <Rule key={card.number} say={say} list={list} card={card} />
                ))}
              </ul>
            </div>
          ))}
        </div>
      ))}
      <PrintBar
        one={say("rules-chosen-one")}
        many={say("rules-chosen-many", { count: "#" })}
        all={say("print-rules")}
        chosen={say("print-rules-chosen")}
        page={say("print-page")}
      />
    </section>
  );
}
