import type { Cancers } from "../finder/cancers";
import { FOUND_WORDS, handOver } from "../finder/handover";
import type { Form } from "../finder/handover";
import type { Say } from "../words";

export interface ResultsProps {
  cancers: Cancers;
  /** The trials with a page here, by number, and how each page shows its rules. */
  forms: ReadonlyMap<string, Form>;
  /** Those with a rule that speaks of a cancer just found or one that came back. */
  speak: readonly string[];
  /** The words of an entry with its `{slots}` left in, for the script to fill. */
  unfilled: Say;
}

/**
 * Where the results go, and what the script makes them from (Phase 6.5 IMPLEMENTATION doc section 5.5). Its words stand in a
 * template, which no reader sees and every check of the site's words reads.
 */
export function Results({ cancers, forms, speak, unfilled }: ResultsProps) {
  return (
    <>
      <div className="band" hidden />
      <section
        id="results"
        aria-labelledby="results-h"
        data-finder={JSON.stringify(handOver(cancers, forms, speak))}
        hidden
      />
      <template id="found-words">
        {FOUND_WORDS.map((key) => (
          <p key={key} data-key={key}>
            {unfilled(key)}
          </p>
        ))}
      </template>
    </>
  );
}
