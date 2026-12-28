import type { ReactNode } from "react";
import { sumOf } from "../finder/text";
import type { Say } from "../words";

interface FreshProps {
  say: Say;
  nct: string;
  criteria: string;
  copied: string;
}

/**
 * Whether the rules on the page are still the trial's (Phase 6.5 IMPLEMENTATION doc section 8). Everything it can say is
 * written here and `hidden`; the page's script (finder/trial.ts) asks ClinicalTrials.gov and shows what is true. The sum
 * is of the text this page was made from, by the same function the script uses.
 */
export function Fresh({ say, nct, criteria, copied }: FreshProps) {
  const record = (
    <a className="big-link" href={`https://clinicaltrials.gov/study/${nct}`}>
      {say("fresh-link")}
    </a>
  );
  const [before, after] = say("fresh-same", { today: "#" }).split("#");
  const line = (id: string, words: ReactNode, link = true) => (
    <p data-fresh={id} hidden>
      {words} {link && record}
    </p>
  );
  return (
    <div className="fresh" role="status" data-nct={nct} data-sum={sumOf(criteria)}>
      {line("asking", say("fresh-asking"), false)}
      {line(
        "same",
        <>
          {before}
          <span className="today" />
          {after}
        </>,
        false,
      )}
      {line("closed", say("fresh-closed"))}
      {line("changed", say("fresh-changed", { copied }))}
      {line("none", say("fresh-none", { copied }))}
      <noscript>
        <p>
          {say("fresh-script", { copied })} {record}
        </p>
      </noscript>
    </div>
  );
}
