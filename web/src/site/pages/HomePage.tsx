/**
 * The home page (Phase 6 Part A IMPLEMENTATION doc sections 6.1 and 14.1; Phase 6.5's section 13.3), in the looks he picked, the
 * window and "two ways in": the opening paragraph, the search with an example beside it, the notice, the four stories in rows,
 * and who to talk to. The results of a search take the place of all of it (finder/search.ts). Its main heading is the site's name,
 * in the header. The door to the showcase comes with the showcase (Part C).
 */
import { Drawing } from "../Drawing";
import { Find } from "../parts/Find";
import { Framed } from "../parts/Framed";
import { Notice } from "../parts/Notice";
import { Results } from "../parts/Results";
import type { ResultsProps } from "../parts/Results";
import { Talk } from "../parts/Talk";
import type { Story } from "../read/stories";
import { RESULTS, STORIES, STORIES_ID, storyPath } from "../routes";
import type { StoryPage } from "../routes";
import { asShown, blurbOf } from "../story";
import { typeset } from "../words";
import type { Say } from "../words";

const EXAMPLE_ID = "example";

function StoryRow({ say, page, story }: { say: Say; page: StoryPage; story: Story }) {
  const { name, age, slug } = page;
  return (
    <li>
      <Framed page={page} />
      <div>
        <p className="made">{say("made-up-story")}</p>
        <h3>{`${name}, ${age}`}</h3>
        <p>{say(`story-line-${slug}`)}</p>
        <p className="blurb">
          <q>{typeset(blurbOf(page.id, asShown(page.id, story)))}</q>
        </p>
        {/* The link covers its whole row (site.css), and its own words are all a screen reader has to say. */}
        <a href={storyPath(slug)}>{say("read-story", { name })}</a>
      </div>
    </li>
  );
}

/** The other way in, for a reader with nothing to look up: one story. Its drawing is in the rows too, where it has its name. */
function Example({ say }: { say: Say }) {
  const [{ id, slug, name }] = STORIES as readonly [StoryPage];
  return (
    <section id={EXAMPLE_ID} className="example" aria-labelledby="example-h">
      <span className="drawn">
        <Drawing story={id} again />
      </span>
      <h2 id="example-h">{say("example-heading")}</h2>
      <p>{say("example-line")}</p>
      <p>
        <a className="big-link" href={storyPath(slug)}>
          {say("read-story", { name })}
        </a>
      </p>
    </section>
  );
}

interface HomePageProps extends ResultsProps {
  say: Say;
  stories: ReadonlyMap<string, Story>;
}

export function HomePage({ say, stories, cancers, forms, speak, unfilled }: HomePageProps) {
  return (
    <>
      <p className="opening">{say("lead")}</p>
      {/* On a phone the example is below the search (his preview, section 13.3 item 6). */}
      <p className="jump">
        <a className="big-link" href={`#${EXAMPLE_ID}`}>
          {say("example-heading")}
        </a>
      </p>
      <div className="two">
        <Find say={say} cancers={cancers} />
        <Example say={say} />
      </div>
      <Notice say={say} />
      <Results cancers={cancers} forms={forms} speak={speak} unfilled={unfilled} />
      <section id={STORIES_ID} aria-labelledby="four">
        <h2 id="four">{say("stories-heading")}</h2>
        <p>{say("stories-line")}</p>
        <ul className="rows">
          {STORIES.map((page) => (
            // loadDemo has read a story for each page of the site.
            <StoryRow key={page.id} say={say} page={page} story={stories.get(page.id)!} />
          ))}
        </ul>
      </section>
      <Talk say={say} />
      {/* For a reader who came for the measurement: no number here (planning/06 section 7), and last. */}
      <p className="soft home-test">
        {say("home-test")} <a href={RESULTS}>{say("test-link")}</a>
      </p>
    </>
  );
}
