/**
 * Where to get help (Phase 6 Part A IMPLEMENTATION doc section 6.4): the care team, then NCI's service, then Alex's
 * Lemonade Stand Foundation's. Each way to reach someone is its own line, large enough to tap.
 */
import { ALSF, CRISIS, EMERGENCY, NCI } from "../contacts";
import { Notice } from "../parts/Notice";
import type { Say } from "../words";

function Ways({ ways }: { ways: readonly (readonly [href: string, words: string])[] }) {
  return (
    <ul className="ways">
      {ways.map(([href, words]) => (
        <li key={href}>
          <a className="big-link" href={href}>
            {words}
          </a>
        </li>
      ))}
    </ul>
  );
}

export function HelpPage({ say }: { say: Say }) {
  return (
    <>
      <h1>{say("heading-help")}</h1>
      <section aria-labelledby="team">
        <h2 id="team">{say("help-team")}</h2>
        <p>{say("talk-start")}</p>
        <p>{say("help-team-bring")}</p>
      </section>
      <section aria-labelledby="crisis">
        <h2 id="crisis">{say("help-crisis")}</h2>
        <p>{say("help-crisis-what", { emergency: EMERGENCY.phone, crisis: CRISIS.phone })}</p>
        <Ways ways={[[CRISIS.dial, say("help-crisis-call", { crisis: CRISIS.phone })]]} />
      </section>
      <section aria-labelledby="nci">
        <h2 id="nci">{say("help-nci")}</h2>
        <p>{say("help-nci-what")}</p>
        <p>{say("help-nci-hours")}</p>
        <Ways
          ways={[
            [NCI.dial, say("help-nci-call", { phone: NCI.phone, digits: NCI.digits })],
            [NCI.chat, say("help-nci-chat")],
            [`mailto:${NCI.email}`, say("help-email", { email: NCI.email })],
          ]}
        />
      </section>
      <section aria-labelledby="alsf">
        <h2 id="alsf">{say("help-alsf")}</h2>
        <p>{say("help-alsf-what")}</p>
        <p>{say("help-alsf-form")}</p>
        <Ways
          ways={[
            [ALSF.form, say("help-alsf-ask")],
            [`mailto:${ALSF.email}`, say("help-email", { email: ALSF.email })],
            [ALSF.dial, say("help-alsf-call", { phone: ALSF.phone })],
            [ALSF.page, say("help-alsf-page")],
          ]}
        />
      </section>
      <Notice say={say} />
    </>
  );
}
