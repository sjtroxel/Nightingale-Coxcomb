import { CRISIS, NCI } from "../contacts";
import { PRIVACY } from "../routes";
import type { Say } from "../words";

export const SITUATION_ID = "situation";

/** Why there is no answer: the reasons of `situation/contract.ts` that have a sentence of their own, and one for the rest. */
const REASONS = ["off", "day", "month", "address", "old-page", "unreadable", "failed"] as const;

/** Who can help, with their numbers to press. The slots stand where the links go. */
function People({ say }: { say: Say }) {
  const words = say("own-people", { phone: "#nci#", crisis: "#crisis#" }).split("#");
  return (
    <p className="sit-small sit-people">
      {words.map((part) =>
        part === "nci" ? (
          <a key={part} href={NCI.dial}>
            {NCI.phone}
          </a>
        ) : part === "crisis" ? (
          <a key={part} href={CRISIS.dial}>
            {CRISIS.phone}
          </a>
        ) : (
          part
        ),
      )}
    </p>
  );
}

function Form({ say }: { say: Say }) {
  return (
    <form
      className="sit-form"
      autoComplete="off"
      noValidate
      tabIndex={-1}
      aria-labelledby={SITUATION_ID}
      hidden
    >
      <div className="sit-fields">
        <p>{say("own-helps")}</p>
        <p>
          <strong>{say("own-leave")}</strong>
        </p>
        <label className="sit-label" htmlFor="sit-text">
          {say("own-label")}
        </label>
        {/* Some browsers can send what is typed to a spelling service. */}
        <textarea id="sit-text" rows={9} autoComplete="off" spellCheck={false} aria-describedby="sit-kept" />
        <p className="sit-small sit-count" data-count={say("own-count", { count: "#" })} />
        <p className="sit-small" id="sit-kept">
          {say("own-kept")}
        </p>
        <p className="sit-wipe" hidden>
          <button type="button" className="button sit-clear">
            {say("own-clear")}
          </button>
        </p>
        <div className="sit-send">
          <h3>{say("own-sent-lead")}</h3>
          <p>{say("own-sent")}</p>
          <label className="sit-yes">
            <input type="checkbox" id="sit-yes" autoComplete="off" />
            <span>{say("own-consent")}</span>
          </label>
        </div>
        <div className="sit-need" role="alert">
          {(["words", "shorter", "consent"] as const).map((need) => (
            <p key={need} data-need={need} hidden>
              {say(`own-need-${need}`)}
            </p>
          ))}
        </div>
        <div className="sit-found" role="alert" tabIndex={-1} hidden>
          <p>{say("own-found")}</p>
          <ul />
          <p>{say("own-found-more")}</p>
          <button type="button" className="button sit-as-is">
            {say("own-as-is")}
          </button>
        </div>
        <button className="go sit-go" type="submit">
          {say("own-button")}
        </button>
      </div>
      <div className="sit-state" role="status" tabIndex={-1}>
        <p className="sit-wait" hidden>
          {say("own-wait")}
        </p>
        {REASONS.map((why) => (
          <p key={why} data-why={why} hidden>
            {say(`own-${why}`)}
          </p>
        ))}
        <p data-after="still" hidden>
          {say("own-still")}
        </p>
        <p data-after="works" hidden>
          {say("own-rest-works")}
        </p>
      </div>
      <button type="button" className="button sit-stop" hidden>
        {say("own-stop")}
      </button>
      <p className="sit-small">
        <a className="big-link" href={PRIVACY}>
          {say("own-privacy")}
        </a>
      </p>
      <People say={say} />
    </form>
  );
}

/**
 * Where a parent writes what is going on, and then sees their own sentences beside the rules they seem to be about (Phase 6.6
 * IMPLEMENTATION doc section 5). Everything it can say is written here; the page's script (finder/situation.ts) shows it, asks the
 * site's function and adds nothing but the reader's own words. Without the script it is `hidden`, for it could do nothing.
 *
 * `data-ours`: if the trial's rules have changed, it is put away with everything else made from the old ones.
 */
export function Situation({ say }: { say: Say }) {
  return (
    <section
      className="sit"
      aria-labelledby={SITUATION_ID}
      data-ours=""
      data-wrote={say("own-wrote")}
      data-none={say("own-none")}
      data-rest={say("own-rest")}
      data-rule={say("rule-number", { number: "#" })}
      hidden
    >
      <h2 id={SITUATION_ID} tabIndex={-1} data-done={say("own-done")}>
        {say("own-heading")}
      </h2>
      <div className="sit-intro">
        <p className="lead">{say("own-intro")}</p>
        <p className="sit-small">{say("own-who")}</p>
      </div>
      <p className="sit-start">
        <button type="button" className="go sit-open" data-again={say("own-open-again")}>
          {say("own-open")}
        </button>
      </p>
      <Form say={say} />
      <div className="sit-result" hidden>
        <div className="sit-some">
          <p>{say("own-about")}</p>
          <p>{say("own-verdict")}</p>
          <ul className="sit-list" />
        </div>
        <p className="sit-nothing" hidden>
          {say("own-nothing")}
        </p>
        <p className="sit-buttons">
          <button type="button" className="button sit-change">
            {say("own-change")}
          </button>
          <button type="button" className="button sit-clear">
            {say("own-clear")}
          </button>
        </p>
      </div>
    </section>
  );
}
