import type { Study } from "../finder/rules";
import { treats } from "../finder/rules";
import { quoted, titleSays } from "../finder/stage";
import { LISTS } from "../read/records";
import type { List } from "../read/records";
import { cardId } from "../trial";
import type { Card, TrialList } from "../trial";
import { STAGE_ID } from "../routes";
import type { Say } from "../words";

/** More rules than this wait behind a count that opens. */
const RULES_SHOWN = 6;

/** The cards of these lines, by list. A heading has no number, so the first rule after it stands for it. */
function cardsOf(lists: readonly TrialList[], positions: readonly number[]): Map<List, Card[]> {
  return new Map(
    lists.map(({ list, items }) => {
      const cards = items.flatMap((item) => (item.kind === "card" ? [item.card] : []));
      const starts = new Map(
        items.flatMap((item) => (item.kind === "heading" ? [[item.heading.position, true] as const] : [])),
      );
      const wanted = positions.flatMap((position) => {
        const own = cards.find(({ line }) => line.position === position);
        return (
          own ?? (starts.has(position) ? cards.find(({ line }) => line.position > position) : null) ?? []
        );
      });
      return [list, [...new Set(wanted)].sort((a, b) => a.number - b.number)];
    }),
  );
}

function Links({ say, list, cards }: { say: Say; list: List; cards: readonly Card[] }) {
  return cards.map(({ number }) => (
    <a key={number} href={`#${cardId(list, number)}`}>
      {say("rule-number", { number: String(number) })}
    </a>
  ));
}

interface StageProps {
  say: Say;
  study: Study;
  /** Null when the trial's rules are shown whole. */
  lists: readonly TrialList[] | null;
  positions: readonly number[];
}

/**
 * A row of the page's facts: what the trial's title says of a cancer just found or one that came back, and which of its rules
 * speak of it. It quotes and it links. It never says whom the trial is for.
 */
export function Stage({ say, study, lists, positions }: StageProps) {
  const { words, full, both } = titleSays(study);
  const found = lists === null ? new Map<List, Card[]>() : cardsOf(lists, positions);
  const some = [...found.values()].some((cards) => cards.length > 0);
  // On a registry or a survey, that nothing was found is only noise.
  if (words.length === 0 && !some && !treats(study)) return null;
  const title =
    words.length > 0
      ? say(full ? "stage-full" : "stage-title", { words: quoted(words) })
      : say(some ? "stage-silent" : lists === null ? "stage-whole" : "stage-none");
  return (
    <div id={STAGE_ID}>
      <dt>{say("stage-heading")}</dt>
      <dd>
        <p>
          {title}
          {both && ` ${say("stage-both")}`}
        </p>
        {some && (
          <div className="stage-rules" data-ours="">
            {LISTS.map((list) => {
              const cards = found.get(list) ?? [];
              const more = cards.slice(RULES_SHOWN);
              return (
                cards.length > 0 && (
                  <div key={list}>
                    <p>{say(`stage-rules-${list}`)}</p>
                    <p className="numbers">
                      <Links say={say} list={list} cards={cards.slice(0, RULES_SHOWN)} />
                    </p>
                    {more.length > 0 && (
                      <details>
                        <summary>{say("fact-more", { count: String(more.length) })}</summary>
                        <p className="numbers">
                          <Links say={say} list={list} cards={more} />
                        </p>
                      </details>
                    )}
                  </div>
                )
              );
            })}
            <p className="soft">{say("stage-picked")}</p>
          </div>
        )}
      </dd>
    </div>
  );
}
