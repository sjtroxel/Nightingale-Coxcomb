import type { Cancers } from "../finder/cancers";
import { OLDEST } from "../finder/rules";
import { ABROAD, OTHER, STATES } from "../finder/states";
import { FIND_ID, PRIVACY } from "../routes";
import type { Say } from "../words";

/** ClinicalTrials.gov's own search for childhood cancer: in the United States, for a reader without JavaScript, and everywhere. */
const LIVE = "https://clinicaltrials.gov/search?cond=childhood%20cancer";
const RECRUITING = "&aggFilters=status:rec,ages:child";

/**
 * The search (Phase 6.5 IMPLEMENTATION doc sections 4, 5.1 and 13.3): three boxes and a button. The form is `hidden` until its
 * script is there to answer it (finder/search.ts), and site.css keeps its place. The link to every country is not part of the
 * form, so it is there whatever happens to the script.
 */
export function Find({ say, cancers: { cancers, groups } }: { say: Say; cancers: Cancers }) {
  return (
    <section id={FIND_ID} className="find" aria-labelledby="find-h">
      <h2 id="find-h">{say("find-heading")}</h2>
      <form id="finder" autoComplete="off" hidden>
        <div>
          <label htmlFor="cancer">{say("find-cancer")}</label>
          <select id="cancer" required>
            <option value="">{say("find-choose-cancer")}</option>
            {groups.map((group) => (
              <optgroup key={group.id} label={group.name}>
                {cancers
                  .filter((cancer) => cancer.group === group.id)
                  .map(({ id, name }) => (
                    <option key={id} value={id}>
                      {name}
                    </option>
                  ))}
              </optgroup>
            ))}
            <option value={OTHER}>{say("find-other")}</option>
          </select>
        </div>
        <div>
          <label htmlFor="age">{say("find-age")}</label>
          <select id="age" required>
            <option value="">{say("find-choose-age")}</option>
            {Array.from({ length: OLDEST + 1 }, (_, years) => (
              <option key={years} value={years}>
                {years === 0 ? say("find-under-1") : years}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label htmlFor="state">{say("find-state")}</label>
          <select id="state">
            <option value="">{say("find-any-state")}</option>
            {STATES.map((state) => (
              <option key={state} value={state}>
                {state}
              </option>
            ))}
            <option value={ABROAD}>{say("find-abroad")}</option>
          </select>
        </div>
        <button type="submit" className="go">
          {say("find-button")}
        </button>
        <p className="soft">
          {say("find-sent")} <a href={PRIVACY}>{say("own-privacy")}</a>
        </p>
      </form>
      <noscript>
        <p>{say("find-no-script")}</p>
        <p>
          <a className="button" href={`${LIVE}&locn=United%20States${RECRUITING}`}>
            {say("trouble-live")}
          </a>
        </p>
      </noscript>
      <p className="soft">{say("find-where")}</p>
      <p className="soft world">
        <a className="big-link" href={`${LIVE}${RECRUITING}`}>
          {say("find-world")}
        </a>
      </p>
    </section>
  );
}
