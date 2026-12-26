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

/** Where the trial was recruiting in the United States on the day it was copied. The rest are counted, not named. */
export function Places({ say, sites, copied }: { say: Say; sites: readonly Site[]; copied: string }) {
  const open = sites.filter((site) => site.status === "RECRUITING");
  const others = sites.length - open.length;
  const [first] = open;
  return (
    <>
      {open.length === 1 && first !== undefined && <p data-quoted="">{`${where(first)}, ${first.state}`}</p>}
      {open.length > 1 && open.length <= PLACES_OPEN && <ByState sites={open} />}
      {open.length > PLACES_OPEN && (
        <details className="closed places">
          <summary>{say("places-count", { count: String(open.length) })}</summary>
          <ByState sites={open} />
        </details>
      )}
      {others > 0 && (
        <p className="soft">
          {say(others === 1 ? "places-other-one" : "places-other", { count: String(others), copied })}
        </p>
      )}
      <p className="soft">{say("places-more")}</p>
    </>
  );
}
