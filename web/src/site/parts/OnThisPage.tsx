import type { TrialList } from "../trial";
import type { List } from "../read/records";
import type { Say } from "../words";
import { QUESTIONS_ID } from "./Questions";

export const PLACES_ID = "places";

interface OnThisPageProps {
  say: Say;
  lists: readonly TrialList[];
  /** What this kind of page calls each list, and its last section. */
  nameOf: (list: List) => string;
  questions: string;
}

/** The list of a trial page's sections. It never jumps to, sorts or counts rules by label. */
export function OnThisPage({ say, lists, nameOf, questions }: OnThisPageProps) {
  return (
    <nav className="on-page" aria-label={say("on-this-page")}>
      <details className="closed">
        <summary>
          <span>{say("on-this-page")}</span>
          {/* The page's script names the section being read here; without it, this stays empty. */}
          <span className="here" aria-hidden="true" />
        </summary>
        <ul>
          <li>
            <a href={`#${PLACES_ID}`}>{say("places-heading")}</a>
          </li>
          {lists.map(({ list, items }) => {
            const headings = items.flatMap((item) => (item.kind === "heading" ? [item] : []));
            return (
              <li key={list}>
                <a href={`#${list}`}>{nameOf(list)}</a>
                {headings.length > 0 && (
                  <ul>
                    {headings.map(({ heading, id }) => (
                      <li key={id}>
                        <a className="own" data-quoted="" href={`#${id}`}>
                          {heading.text}
                        </a>
                      </li>
                    ))}
                  </ul>
                )}
              </li>
            );
          })}
          <li>
            <a href={`#${QUESTIONS_ID}`}>{questions}</a>
          </li>
        </ul>
      </details>
    </nav>
  );
}
