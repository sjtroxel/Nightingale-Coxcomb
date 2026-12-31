/**
 * Privacy (Phase 6.6 IMPLEMENTATION doc section 11): what the site sends, to whom and for how long. It says only what was tested here
 * or read on the owners' own pages on the day it gives, and `docs/DATA-LICENSES.md` holds their words.
 */
import { REPOSITORY } from "../../build";
import { Notice } from "../parts/Notice";
import { longDate } from "../words";
import type { Say } from "../words";

/** The day the pages below were read. They are read again in the week of the launch (Phase 7). */
const READ = "2026-12-31";
const SOURCES = [
  ["kept", "https://privacy.claude.com/en/articles/7996866-how-long-do-you-store-my-organization-s-data"],
  ["anthropic", "https://www.anthropic.com/legal/commercial-terms"],
  ["vercel", "https://vercel.com/legal/terms"],
] as const;

export function PrivacyPage({ say }: { say: Say }) {
  return (
    <>
      <h1>{say("heading-privacy")}</h1>
      <p>{say("privacy-short")}</p>
      <section aria-labelledby="look">
        <h2 id="look">{say("privacy-look")}</h2>
        <p>{say("about-search-sent")}</p>
        <p>{say("privacy-look-page")}</p>
        <p>{say("privacy-look-notes")}</p>
      </section>
      <section aria-labelledby="own">
        <h2 id="own">{say("privacy-own")}</h2>
        <p>{say("privacy-own-before")}</p>
        <p>{say("privacy-own-path")}</p>
        <p>{say("privacy-own-anthropic")}</p>
        <p>{say("privacy-own-vercel")}</p>
        <p>{say("privacy-own-address")}</p>
      </section>
      <section aria-labelledby="device">
        <h2 id="device">{say("privacy-device")}</h2>
        <p>{say("privacy-device-words")}</p>
        <p>{say("privacy-device-mode")}</p>
      </section>
      <section aria-labelledby="undo">
        <h2 id="undo">{say("privacy-undo")}</h2>
        <p>{say("privacy-undo-words")}</p>
      </section>
      <section aria-labelledby="ask">
        <h2 id="ask">{say("privacy-ask")}</h2>
        <p>{say("privacy-ask-words")}</p>
        <p>
          <a className="big-link" href={`${REPOSITORY}/issues/new`}>
            {say("privacy-ask-link")}
          </a>
        </p>
      </section>
      <section aria-labelledby="sources">
        <h2 id="sources">{say("privacy-sources")}</h2>
        <p>{say("privacy-sources-words", { read: longDate(READ) })}</p>
        <ul className="ways">
          {SOURCES.map(([id, address]) => (
            <li key={id}>
              <a className="big-link" href={address}>
                {say(`privacy-source-${id}`)}
              </a>
            </li>
          ))}
        </ul>
      </section>
      <Notice say={say} />
    </>
  );
}
