/**
 * What each page holds, apart from the story and trial pages (StoryPage.tsx, TrialPage.tsx). Step 2 of Phase 6 Part A built the
 * frame: a main heading, the full notice and a line saying the page is not finished. Step 5 fills these in (the doc's section 14).
 */
import type { ReactNode } from "react";
import { HOME, STORIES_ID } from "../routes";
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
