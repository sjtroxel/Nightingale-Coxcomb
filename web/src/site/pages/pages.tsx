/**
 * What each page holds. Step 2 of Phase 6 Part A builds the frame: a main heading, the full notice and a line saying the
 * page is not finished. Steps 3 to 5 fill them in (the doc's section 14).
 */
import type { ReactNode } from "react";
import { HOME, STORIES_ID } from "../routes";
import type { StoryPage } from "../routes";
import type { Say } from "../words";
import { Notice } from "../parts/Notice";

function Unfinished({ say }: { say: Say }) {
  return <p className="soft">{say("unfinished")}</p>;
}

/** The home page's main heading is the site's name, in the header. */
export function HomePage({ say }: { say: Say }) {
  return (
    <>
      <Notice say={say} />
      {/* The header's "Stories" link points here; step 5 puts the four stories in it. */}
      <div id={STORIES_ID}>
        <Unfinished say={say} />
      </div>
    </>
  );
}

export function StoryPageBody({ say, story }: { say: Say; story: StoryPage }) {
  return (
    <>
      <header>
        <p className="made">{say("made-up-story")}</p>
        <h1>{`${story.name}, ${story.age}`}</h1>
      </header>
      <Notice say={say} />
      <Unfinished say={say} />
    </>
  );
}

/** `title` is the trial's own, from its record, whole and unchanged. */
export function TrialPage({ say, title }: { say: Say; title: string }) {
  return (
    <>
      <h1 className="trial-title">{title}</h1>
      <Notice say={say} />
      <Unfinished say={say} />
    </>
  );
}

export function PlainPage({ say, heading, children }: { say: Say; heading: string; children?: ReactNode }) {
  return (
    <>
      <h1>{say(heading)}</h1>
      <Notice say={say} />
      {children}
      <Unfinished say={say} />
    </>
  );
}

export function NotFoundPage({ say }: { say: Say }) {
  return (
    <PlainPage say={say} heading="heading-not-found">
      <p>
        <a className="big-link" href={HOME}>
          {say("not-found")}
        </a>
      </p>
    </PlainPage>
  );
}
