/**
 * About (Phase 6 Part A IMPLEMENTATION doc sections 6.5 and 14.5): how each part was made, who checked it, and what it
 * can't do. Who made it is the footer's, on every page (his, 2026-12-27).
 */
import { Notice } from "../parts/Notice";
import { HELP, PRIVACY, SITE_METHODS } from "../routes";
import { longDate } from "../words";
import type { Say } from "../words";

interface AboutPageProps {
  say: Say;
  /** The days the trials were copied: the stories', then the search's. */
  copied: readonly [stories: string, search: string];
}

export function AboutPage({ say, copied: [stories, search] }: AboutPageProps) {
  return (
    <>
      <h1>{say("heading-about")}</h1>
      <Notice say={say} />
      <section aria-labelledby="how">
        <h2 id="how">{say("about-how")}</h2>
        <h3>{say("about-stories")}</h3>
        <p>{say("about-stories-words")}</p>
        <p>{say("about-names")}</p>
        <h3>{say("about-trials")}</h3>
        <p>{say("about-trials-words", { stories: longDate(stories), search: longDate(search) })}</p>
        <h3>{say("about-search")}</h3>
        <p>{say("about-search-sent")}</p>
        <p>{say("about-search-checks")}</p>
        <h3>{say("about-plain")}</h3>
        <p>{say("about-plain-words")}</p>
        <p>{say("about-plain-checks")}</p>
        <p>{say("about-plain-search")}</p>
        <p>{say("about-plain-nobody")}</p>
        <p>
          <a className="big-link" href={SITE_METHODS}>
            {say("about-full")}
          </a>
        </p>
      </section>
      <section aria-labelledby="limits">
        <h2 id="limits">{say("about-limits")}</h2>
        <p>{say("about-limits-words")}</p>
        <p>
          {say("about-private")} {say("about-own")} <a href={PRIVACY}>{say("own-privacy")}</a>
        </p>
        <p>
          <a className="big-link" href={HELP}>
            {say("heading-help")}
          </a>
        </p>
      </section>
    </>
  );
}
