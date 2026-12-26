import type { Site } from "../read/selection";
import { curly } from "../words";
import type { Say } from "../words";

/** More places than this go in a section the reader opens (doc section 6.3 item 3): one trial has 153. */
export const PLACES_OPEN = 6;

const where = (site: Site) => curly(`${site.facility}, ${site.city}`);

function ByState({ sites }: { sites: readonly Site[] }) {
  const states = [...new Set(sites.map((site) => site.state))].sort();
  return (
    <ul className="states" data-quoted="">
      {states.map((state) => (
        <li key={state}>
          <strong>{state}</strong>
          <ul>
            {sites
              .filter((site) => site.state === state)
              .map((site) => (
                <li key={`${site.facility}, ${site.city}`}>{where(site)}</li>
              ))}
          </ul>
        </li>
      ))}
    </ul>
  );
}

interface PlacesProps {
  say: Say;
  sites: readonly Site[];
  copied: string;
  /** On a story page, where eight trials follow each other: more than one place is always a section to open. */
  brief?: boolean;
}

/** Where the trial was recruiting in the United States on the day it was copied. The rest are counted, not named. */
export function Places({ say, sites, copied, brief = false }: PlacesProps) {
  const open = sites.filter((site) => site.status === "RECRUITING");
  const others = sites.length - open.length;
  const [first] = open;
  const shown = brief ? 1 : PLACES_OPEN;
  const rest = others > 0 && (
    <p className="soft">
      {say(others === 1 ? "places-other-one" : "places-other", { count: String(others), copied })}
    </p>
  );
  return (
    <>
      {open.length === 1 && first !== undefined && <p data-quoted="">{`${where(first)}, ${first.state}`}</p>}
      {open.length > 1 && open.length <= shown && <ByState sites={open} />}
      {open.length > shown && (
        <details className={brief ? "places" : "closed places"}>
          <summary>{say("places-count", { count: String(open.length) })}</summary>
          <ByState sites={open} />
          {brief && rest}
        </details>
      )}
      {!(brief && open.length > shown) && rest}
      {!brief && <p className="soft">{say("places-more")}</p>}
    </>
  );
}
