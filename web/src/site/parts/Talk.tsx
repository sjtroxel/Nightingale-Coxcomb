import { NCI } from "../contacts";
import { HELP } from "../routes";
import type { Say } from "../words";

/** Who to talk to, on the home, story and trial pages: the care team first, then NCI's phone line, then the help page. */
export function Talk({ say }: { say: Say }) {
  return (
    <section aria-labelledby="talk">
      <h2 id="talk">{say("talk-heading")}</h2>
      <p>{say("talk-start")}</p>
      <p>{say("talk-nci")}</p>
      <p>
        <a className="big-link" href={NCI.dial}>
          {say("talk-call", { phone: NCI.phone })}
        </a>
      </p>
      <p>
        <a className="big-link" href={HELP}>
          {say("talk-more")}
        </a>
      </p>
    </section>
  );
}
