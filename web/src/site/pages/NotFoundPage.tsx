import { Notice } from "../parts/Notice";
import { StoryLinks } from "../parts/StoryLinks";
import { HOME } from "../routes";
import type { Say } from "../words";

/** The page for an address the site does not have: one sentence, the way home, and the four stories. */
export function NotFoundPage({ say }: { say: Say }) {
  return (
    <>
      <h1>{say("heading-not-found")}</h1>
      <p>
        <a className="big-link" href={HOME}>
          {say("not-found")}
        </a>
      </p>
      <StoryLinks />
      <Notice say={say} />
    </>
  );
}
