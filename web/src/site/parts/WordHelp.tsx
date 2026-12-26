import { addressOf } from "../definitions";
import type { Definition } from "../definitions";
import type { Say } from "../words";

/**
 * NCI's definitions of the words a card uses first, in one section the reader can open where they are. It needs no
 * script. The words, and the terms themselves ("eligibility criteria" is NCI's title, not the site's), are quoted and credited, with a link to the whole entry, as NCI's reuse policy asks.
 */
export function WordHelp({ say, words }: { say: Say; words: readonly Definition[] }) {
  if (words.length === 0) return null;
  const names = words.map(({ term }) => term).join(", ");
  return (
    <details className="words">
      <summary>
        <span>
          {say(words.length === 1 ? "word-one" : "word-many")} <span data-quoted="">{names}</span>
        </span>
      </summary>
      {words.map((definition) => (
        <div className="word" key={definition.slug}>
          <p data-quoted="">
            <a href={addressOf(definition)}>{definition.term}</a>
          </p>
          <blockquote className="nci" cite={addressOf(definition)}>
            <p>{definition.quote}</p>
          </blockquote>
        </div>
      ))}
      <p className="credit">{say("word-source")}</p>
    </details>
  );
}
