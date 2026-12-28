import type { List } from "../read/records";
import type { Definition } from "../definitions";
import { cardId } from "../trial";
import type { Card as CardData } from "../trial";
import type { Say } from "../words";
import { WordHelp } from "./WordHelp";

/** A quotation from the trial, with its own line breaks and not a character changed. */
function Words({ nct, text }: { nct: string; text: string }) {
  const paragraphs = text.split(/\n+/).filter((part) => part.trim() !== "");
  return (
    <blockquote className="trial" cite={`https://clinicaltrials.gov/study/${nct}`}>
      {paragraphs.map((part, index) => (
        <p key={index}>{part.trim()}</p>
      ))}
    </blockquote>
  );
}

export interface SaidProps {
  say: Say;
  nct: string;
  list: List;
  /** The list's name, as this kind of page says it. */
  listName: string;
  card: CardData;
  /** The heading level of "Rule 14", one below the heading it stands under. */
  level: 3 | 4 | 5;
  /** The words used on this card first of all the page's cards, with NCI's definitions. */
  words: readonly Definition[];
}

/** The trial's half of a card: which rule it is, what it stands under and its own words. */
export function Said({ say, nct, list, listName, card, level, words }: SaidProps) {
  const { line, number, under } = card;
  const Heading = `h${level}` as const;
  return (
    <div className="said">
      <div className="num">
        <Heading id={`${cardId(list, number)}-n`}>{say("rule-number", { number: String(number) })}</Heading>{" "}
        <p>{listName}</p>
      </div>
      {line.headings.map((heading) => (
        <p className="under" key={heading.position}>
          {say("listed-under")} <q>{heading.text}</q>
        </p>
      ))}
      {under.map((above) => (
        <p className="under" key={above.number}>
          {say("listed-under-rule", { number: String(above.number) })} <q>{above.text}</q>
        </p>
      ))}
      <Words nct={nct} text={line.text} />
      {line.role === "note" && <p className="aside">{say("note-lead")}</p>}
      {line.role === "none" && <p className="aside">{say("no-rules")}</p>}
      {line.role === "against_list" && <p className="aside">{say("against-list")}</p>}
      <WordHelp say={say} words={words} />
    </div>
  );
}
